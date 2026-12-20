"""Tests of the real-DBMS harness components that do not need a database server: the cycle finder and the
adapter that feeds PostgreSQL transactions to the simulator's victim-selection code."""
import random, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "realdb"))
import sim_general as sg  # noqa: E402

try:
    import resolver_bench as rb  # needs psycopg
except ImportError:  # pragma: no cover
    rb = None


@unittest.skipIf(rb is None, "psycopg not installed")
class RealDBComponents(unittest.TestCase):
    def test_tarjan_finds_cycles_only(self):
        g = {1: [2], 2: [3], 3: [1], 4: [1], 5: [6], 6: [5], 7: []}
        comps = sorted(sorted(c) for c in rb.tarjan(g) if len(c) >= 2)
        self.assertEqual(comps, [[1, 2, 3], [5, 6]])

    def test_tarjan_random_graphs_against_reachability(self):
        rng = random.Random(3)
        for _ in range(300):
            n = rng.randint(2, 9)
            g = {i: [j for j in range(n) if j != i and rng.random() < 0.25] for i in range(n)}
            comps = [set(c) for c in rb.tarjan(g)]
            def reach(a):
                seen, st = set(), [a]
                while st:
                    x = st.pop()
                    for y in g.get(x, ()):
                        if y not in seen:
                            seen.add(y); st.append(y)
                return seen
            on_cycle = {i for i in range(n) if i in reach(i)}
            self.assertEqual({i for c in comps if len(c) >= 2 for i in c}, on_cycle)

    def test_adapter_gives_same_victim_as_simulator_objects(self):
        rng = random.Random(11)
        for _ in range(500):
            k = rng.randint(2, 6)
            txs, procs = [], []
            for pid in range(k):
                t = rb.Txn(pid + 100, (pid, 1), rng.randint(1, 5), rng.random() * 100)
                t.victims, t.held, t.work = rng.randint(0, 4), rng.randint(1, 6), rng.uniform(0, 30)
                txs.append(t)
                p = sg.Proc(pid + 100, t.ts, t.priority, 0, 1, 1, 1, 2, 5)
                p.state, p.work_done, p.victims, p.alloc = "wait2", t.work, t.victims, {0: t.held}
                procs.append(p)
            cands = [rb.Cand(t) for t in txs]
            C = rng.random()
            for pol in ("Adaptive", "Fixed Weight", "Minimum Cost", "Lowest Priority", "Minimum History",
                        "Youngest First", rb.TUNED):
                self.assertEqual(sg.choose_victim(pol, cands, C, rb.MODEL).pid,
                                 sg.choose_victim(pol, procs, C, rb.MODEL).pid, pol)


if __name__ == "__main__":
    unittest.main()
