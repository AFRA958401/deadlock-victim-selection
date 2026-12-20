"""Independent cross-checks of deadlock detection and cycle membership on random system states.

Detection oracle: exhaustive search over every ordering of the blocked processes (k <= 6). A process
finishes in an ordering if it holds nothing or its request fits the units freed so far; the largest
set finished by any ordering is the finishable set, and its complement is the deadlocked set. This
uses no code from the simulator.

Cycle oracle: strongly connected components of the wait-for graph (scipy's csgraph), a different
algorithm from the simulator's depth-first reachability search.
"""
import itertools, random, sys, unittest
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import simulation as sim  # noqa: E402
import sim_general as sg  # noqa: E402


def random_state(rng):
    R = rng.randint(1, 4)
    cap = [rng.randint(1, 3) for _ in range(R)]
    free = list(cap)
    k = rng.randint(2, 6)
    procs = []
    for pid in range(k):
        held = {}
        for t in range(R):
            if free[t] and rng.random() < 0.45:
                u = rng.randint(1, free[t]); held[t] = u; free[t] -= u
        rt = rng.randrange(R)
        ru = rng.randint(1, cap[rt])
        p = sim.Proc(pid, 0, 1, 0, 1, rt, ru, 1, 1)
        p.state, p.alloc = "wait2", held
        procs.append(p)
    return procs, free


def brute_force_dead(procs, avail):
    best = set()
    for order in itertools.permutations(procs):
        work, fin = list(avail), set()
        for p in order:
            rt, ru = p.r2, p.u2
            if sum(p.alloc.values()) == 0 or ru <= work[rt]:
                fin.add(p.pid)
                for t, u in p.alloc.items():
                    work[t] += u
        if len(fin) > len(best):
            best = fin
    return {p.pid for p in procs} - best


def scc_cycle_members(dead):
    idx = {p.pid: i for i, p in enumerate(dead)}
    rows, cols = [], []
    for p in dead:
        for q in dead:
            if q.pid != p.pid and q.alloc.get(p.r2, 0) > 0:
                rows.append(idx[p.pid]); cols.append(idx[q.pid])
    if not dead:
        return set()
    g = csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(dead), len(dead)))
    _, labels = connected_components(g, directed=True, connection="strong")
    sizes = np.bincount(labels)
    return {p.pid for p in dead if sizes[labels[idx[p.pid]]] >= 2}


class OracleCrossCheck(unittest.TestCase):
    N_STATES = 4000

    def test_detection_and_cycles_match_oracles(self):
        rng = random.Random(20261213)
        n_dead = n_cyc = 0
        for _ in range(self.N_STATES):
            procs, avail = random_state(rng)
            for module in (sim, sg):
                dead, work = module.detect_deadlock(procs, avail)
                self.assertEqual({p.pid for p in dead}, brute_force_dead(procs, avail))
                members = {p.pid for p in module.cycle_members(dead, work)}
                self.assertEqual(members, scc_cycle_members(dead))
            n_dead += bool(dead); n_cyc += bool(members)
        # the generator must actually exercise deadlocked states
        self.assertGreater(n_dead, self.N_STATES // 10)
        self.assertGreater(n_cyc, self.N_STATES // 10)

    def test_every_deadlock_in_the_model_has_a_cycle(self):
        # In the paper's model a blocked process never requests a type it already holds, so every
        # deadlocked process waits for another deadlocked process and the candidate set is non-empty.
        rng = random.Random(7)
        checked = 0
        for _ in range(self.N_STATES):
            procs, avail = random_state(rng)
            if any(len(p.alloc) == len(avail) for p in procs):
                continue                                   # no type left that it does not hold
            for p in procs:                                 # re-draw requests for types not held
                while p.r2 in p.alloc:
                    p.r2 = rng.randrange(len(avail))
                p.u2 = min(p.u2, avail[p.r2] + sum(q.alloc.get(p.r2, 0) for q in procs))
                p.u2 = max(p.u2, 1)
            dead, work = sim.detect_deadlock(procs, avail)
            checked += bool(dead)
            if dead:
                self.assertTrue(sim.cycle_members(dead, work))
        self.assertGreater(checked, 100)


if __name__ == "__main__":
    unittest.main()
