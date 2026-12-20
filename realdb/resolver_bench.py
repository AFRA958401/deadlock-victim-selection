"""Real-DBMS evaluation of deadlock victim-selection policies on PostgreSQL.

Transactions run on a real PostgreSQL server; the server's lock manager produces the waits and the
deadlocks. For every policy except 'PostgreSQL native', the server's own deadlock detector is pushed out
of the way (session deadlock_timeout = 60 s) and an external resolver polls the real wait-for graph
(pg_blocking_pids) every --poll-ms milliseconds, finds deadlock cycles (strongly connected components
with at least two transactions), chooses a victim with the SAME policy code as the simulator
(src/sim_general.choose_victim) and aborts it with pg_cancel_backend. 'PostgreSQL native' uses the
server's built-in detector with deadlock_timeout = --poll-ms. Wait-Die and Wound-Wait are applied by the
resolver to every wait observed in pg_blocking_pids (in PostgreSQL a waiting transaction already holds a
tuple lock on the row it waits for, so it can block others even before its first update completes); a
wounded transaction that is not waiting aborts at its next statement boundary.

Workload (TPC-C New-Order-style stock updates, not a compliant TPC-C implementation): each client runs
transactions back to back; a transaction updates k distinct rows of a hot 'stock' table, in random order,
performing a computation step of 1-5 ms (drawn per step) after each update while holding its locks. A
transaction keeps its plan, priority (1-5) and age (timestamp of its first attempt) across restarts; it
is terminated after 5 victimisations (detection-and-recovery policies only), as in the simulator.

Factor mapping to the four-factor score: work = completed computation time of the current attempt (ms);
held = rows locked by the current attempt; requested = 1 row; history = victimisations of the
transaction; priority as above; restart / termination penalties 6 / 15 ms (2 / 5 mean steps).
Adaptive's contention input C is the measured blocked fraction of clients at the decision (the configured
second-request probability of the simulator does not exist in a DBMS).

Usage: python realdb/resolver_bench.py --policy Adaptive --clients 16 --hot 128 --k 6 --seed 1
       [--duration 15 --warmup 3 --poll-ms 10 --dsn "host=/tmp port=5544 user=postgres dbname=postgres"]
Prints one JSON object with the run's metrics.
"""
import argparse, json, random, statistics, sys, threading, time
from pathlib import Path
import psycopg
from psycopg import errors

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import sim_general as sg  # noqa: E402

DETECTION = ["Adaptive", "Fixed Weight", "Minimum Cost", "Lowest Priority", "Minimum History", "Youngest First",
             "Random", "Tuned Weight"]
PREVENTION = ["Wait-Die", "Wound-Wait"]
NATIVE = "PostgreSQL native"
TUNED = "W[0.0,0.0,0.1,0.9]"
MODEL = sg.with_model(restart_penalty=6, termination_penalty=15, max_victims=5)


class Wounded(Exception):
    pass


class Txn:
    """Per-transaction state shared between a client thread and the resolver (guarded by LOCK)."""
    def __init__(self, pid, lid, priority, ts):
        self.pid, self.lid, self.priority, self.ts = pid, lid, priority, ts
        self.victims, self.held, self.work, self.wounded, self.cancel_pending = 0, 0, 0.0, False, False
        self.cancel_at = 0.0


class Cand:
    """Adapter exposing a transaction to sim_general.choose_victim (same attributes as sim_general.Proc)."""
    def __init__(self, t):
        self.pid, self.work_done, self.victims, self.priority = t.pid, t.work, t.victims, t.priority
        self.arrival, self._held = t.ts, t.held

    def held_units(self):
        return max(self._held, 1)

    def request(self):
        return (0, 1)


LOCK = threading.Lock()


def tarjan(graph):
    index, low, stack, on, out, i = {}, {}, [], set(), [], [0]

    def strong(v):
        index[v] = low[v] = i[0]; i[0] += 1; stack.append(v); on.add(v)
        for w in graph.get(v, ()):
            if w not in index:
                strong(w); low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop(); on.discard(w); comp.append(w)
                if w == v:
                    break
            out.append(comp)
    for v in list(graph):
        if v not in index:
            strong(v)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", required=True)
    ap.add_argument("--clients", type=int, default=16)
    ap.add_argument("--hot", type=int, default=128)
    ap.add_argument("--k", type=int, default=6)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--duration", type=float, default=15.0)
    ap.add_argument("--warmup", type=float, default=3.0)
    ap.add_argument("--poll-ms", type=float, default=10.0)
    ap.add_argument("--dsn", default="host=/tmp port=5544 user=postgres dbname=postgres")
    a = ap.parse_args()
    pol = a.policy
    if pol not in DETECTION + PREVENTION + [NATIVE]:
        raise SystemExit(f"unknown policy {pol}")
    sim_policy = TUNED if pol == "Tuned Weight" else pol

    with psycopg.connect(a.dsn, autocommit=True) as c:
        c.execute("DROP TABLE IF EXISTS stock")
        c.execute("CREATE TABLE stock (id int PRIMARY KEY, qty int NOT NULL) WITH (fillfactor = 50)")
        c.execute("INSERT INTO stock SELECT g, 1000000 FROM generate_series(1, %s) g", (a.hot,))
        c.execute("VACUUM ANALYZE stock")

    txns = {}                 # pid -> Txn (current transaction of that client)
    stop = threading.Event()
    t0 = [None]
    ev = []                   # (time, kind, value) for events inside the measurement window
    stats = dict(recancels=0, decisions=0, cand_sizes=[], agree_fixed=0, agree_mincost=0, cancels=0, wounds=0, dies=0,
                 native_deadlocks=0, poll_errors=0, polls=0, blocked_frac=[])
    errs = []

    def in_window(t):
        return t0[0] is not None and a.warmup <= t - t0[0] < a.warmup + a.duration

    def client(ci):
        rng = random.Random(f"client-{a.seed}-{a.clients}-{a.hot}-{a.k}-{ci}")
        try:
            conn = psycopg.connect(a.dsn, autocommit=False)
            cur = conn.cursor()
            dt = f"{int(a.poll_ms)}ms" if pol == NATIVE else "60s"
            cur.execute(f"SET deadlock_timeout = '{dt}'")
            pid = cur.execute("SELECT pg_backend_pid()").fetchone()[0]
            conn.commit()
            lid = 0
            while not stop.is_set():
                lid += 1
                rows = rng.sample(range(1, a.hot + 1), a.k)
                steps = [rng.uniform(1.0, 5.0) for _ in rows]
                prio = rng.randint(1, 5)
                ts = time.monotonic()
                t = Txn(pid, (ci, lid), prio, ts)
                with LOCK:
                    txns[pid] = t
                while not stop.is_set():
                    with LOCK:
                        t.held, t.work, t.wounded, t.cancel_pending, t.cancel_at = 0, 0.0, False, False, 0.0
                    try:
                        for r, d in zip(rows, steps):
                            if t.wounded:
                                raise Wounded()
                            cur.execute("UPDATE stock SET qty = qty - 1 WHERE id = %s", (r,))
                            with LOCK:
                                t.held += 1
                            time.sleep(d / 1000.0)
                            with LOCK:
                                t.work += d
                        if t.wounded:
                            raise Wounded()
                        conn.commit()
                        now = time.monotonic()
                        if in_window(now):
                            ev.append((now, "commit", (now - ts) * 1000.0, t.priority, t.victims))
                        break
                    except (errors.QueryCanceled, errors.DeadlockDetected, Wounded) as e:
                        conn.rollback()
                        now = time.monotonic()
                        with LOCK:
                            t.victims += 1
                            lost, v = t.work, t.victims
                            t.held, t.work = 0, 0.0
                        if isinstance(e, errors.DeadlockDetected):
                            stats["native_deadlocks"] += 1
                        if in_window(now):
                            ev.append((now, "abort", lost, t.priority, v))
                        if pol not in PREVENTION and v >= MODEL.max_victims:
                            if in_window(now):
                                ev.append((now, "terminated", 0, t.priority, v))
                            break
            conn.close()
        except Exception as e:  # pragma: no cover - reported in output
            errs.append(repr(e))

    def resolver():
        rc = psycopg.connect(a.dsn, autocommit=True)
        vrng = random.Random(f"victim-{pol}-{a.seed}-{a.clients}-{a.hot}-{a.k}")
        while not stop.is_set():
            time.sleep(a.poll_ms / 1000.0)
            with LOCK:
                pids = list(txns)
            try:
                rows = rc.execute("SELECT pid, pg_blocking_pids(pid) FROM pg_stat_activity "
                                  "WHERE wait_event_type = 'Lock' AND pid = ANY(%s)", (pids,)).fetchall()
            except Exception:
                stats["poll_errors"] += 1
                continue
            stats["polls"] += 1
            ours = set(pids)
            graph = {p: [b for b in bl if b in ours] for p, bl in rows}
            waiting = set(graph)
            frac = len(waiting) / max(1, len(pids))
            if in_window(time.monotonic()):
                stats["blocked_frac"].append(frac)
            now_ = time.monotonic()
            # a cancel that has not taken effect after 5 polls (e.g. it reached the backend between two
            # statements) is re-sent to the same transaction if it is waiting again
            with LOCK:
                stale = [p for p in waiting if p in txns and txns[p].cancel_pending
                         and now_ - txns[p].cancel_at > 5 * a.poll_ms / 1000.0]
                for p in stale:
                    txns[p].cancel_at = now_
            for p in stale:
                rc.execute("SELECT pg_cancel_backend(%s)", (p,))
                stats["recancels"] += 1
            if pol in DETECTION:
                for comp in tarjan(graph):
                    if len(comp) < 2:
                        continue
                    with LOCK:
                        ts_ = [txns[p] for p in comp if p in txns]
                        if len(ts_) < 2 or any(t.cancel_pending for t in ts_):
                            continue
                        cands = [Cand(t) for t in ts_]
                        v = sg.choose_victim(sim_policy, cands, frac, MODEL, vrng)
                        txns[v.pid].cancel_pending = True
                        txns[v.pid].cancel_at = now_
                        if pol == "Adaptive":
                            stats["agree_fixed"] += sg.choose_victim("Fixed Weight", cands, frac, MODEL).pid == v.pid
                            stats["agree_mincost"] += sg.choose_victim("Minimum Cost", cands, frac, MODEL).pid == v.pid
                    stats["decisions"] += 1
                    stats["cand_sizes"].append(len(cands))
                    rc.execute("SELECT pg_cancel_backend(%s)", (v.pid,))
                    stats["cancels"] += 1
            elif pol in PREVENTION:
                with LOCK:
                    snap = {p: txns[p] for p in pids if p in txns}
                acts = []
                for w, bl in graph.items():
                    tw = snap.get(w)
                    if tw is None or tw.cancel_pending:
                        continue
                    for b in bl:
                        tb = snap.get(b)
                        if tb is None or tb.cancel_pending:
                            continue
                        if pol == "Wait-Die" and (tb.ts, tb.lid) < (tw.ts, tw.lid):
                            acts.append(("die", w)); break
                        if pol == "Wound-Wait" and (tw.ts, tw.lid) < (tb.ts, tb.lid):
                            acts.append(("wound", b))
                for kind, p in acts:
                    with LOCK:
                        t = snap[p]
                        if t.cancel_pending:
                            continue
                        t.cancel_pending = True
                        t.cancel_at = now_
                        t.wounded = True
                    stats["dies" if kind == "die" else "wounds"] += 1
                    if p in waiting:
                        rc.execute("SELECT pg_cancel_backend(%s)", (p,))
                        stats["cancels"] += 1
        rc.close()

    threads = [threading.Thread(target=client, args=(i,), daemon=True) for i in range(a.clients)]
    res = threading.Thread(target=resolver, daemon=True)
    t0[0] = time.monotonic()
    for th in threads:
        th.start()
    if pol != NATIVE:
        res.start()
    time.sleep(a.warmup + a.duration)
    stop.set()
    # unblock anything still waiting so threads can exit
    with psycopg.connect(a.dsn, autocommit=True) as c:
        c.execute("SELECT pg_cancel_backend(pid) FROM pg_stat_activity WHERE pid = ANY(%s)", (list(txns),))
    for th in threads:
        th.join(timeout=10)
    res.join(timeout=5) if pol != NATIVE else None

    commits = [e for e in ev if e[1] == "commit"]
    aborts = [e for e in ev if e[1] == "abort"]
    term = [e for e in ev if e[1] == "terminated"]
    lat = sorted(e[2] for e in commits)
    q = lambda p: lat[min(len(lat) - 1, int(p * len(lat)))] if lat else float("nan")
    out = dict(policy=pol, clients=a.clients, hot=a.hot, k=a.k, seed=a.seed, duration_s=a.duration,
               poll_ms=a.poll_ms, commits=len(commits), throughput=len(commits) / a.duration,
               aborts=len(aborts), aborts_per_1000_commits=1000 * len(aborts) / max(1, len(commits)),
               terminated=len(term), high_priority_terminated=sum(1 for e in term if e[3] >= 4),
               work_lost_ms=sum(e[2] for e in aborts), lat_mean_ms=statistics.fmean(lat) if lat else float("nan"),
               lat_p50_ms=q(0.50), lat_p95_ms=q(0.95), lat_p99_ms=q(0.99),
               max_victimisations=max([e[4] for e in ev if e[1] in ("abort", "commit")] or [0]),
               decisions=stats["decisions"], mean_candidates=statistics.fmean(stats["cand_sizes"]) if stats["cand_sizes"] else 0,
               adaptive_agree_fixed=stats["agree_fixed"], adaptive_agree_mincost=stats["agree_mincost"],
               cancels=stats["cancels"], recancels=stats["recancels"], wounds=stats["wounds"], dies=stats["dies"],
               native_deadlocks=stats["native_deadlocks"], polls=stats["polls"], poll_errors=stats["poll_errors"],
               measured_blocked_fraction=statistics.fmean(stats["blocked_frac"]) if stats["blocked_frac"] else 0.0,
               errors=len(errs), first_error=errs[0] if errs else "")
    print(json.dumps(out))


if __name__ == "__main__":
    main()
