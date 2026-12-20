"""Hand-checkable validation of the frozen legacy simulator (src/simulation.py).

Every expected value in this file was derived by hand from the model rules in the paper
(Section 3) and is documented in the comments, so a reader can re-derive it without running code.
"""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import simulation as sim  # noqa: E402


def blocked(pid, held, req_type, req_units, priority=3, work=0, victims=0, arrival=0):
    """A process in wait2: holds `held` (type -> units) and requests (req_type, req_units)."""
    first = next(iter(held)) if held else 0
    p = sim.Proc(pid, arrival, priority, first, 1, req_type, req_units, 2, 5)
    p.state, p.alloc, p.work_done, p.victims = "wait2", dict(held), work, victims
    return p


class WorkloadGeneration(unittest.TestCase):
    def test_deterministic_and_policy_independent(self):
        a = sim.make_workload(50, 5, 0.5, 7)
        b = sim.make_workload(50, 5, 0.5, 7)
        attrs = lambda p: (p.arrival, p.priority, p.r1, p.u1, p.r2, p.u2, p.d1, p.d2)
        self.assertEqual([attrs(p) for p in a], [attrs(p) for p in b])

    def test_parameter_ranges(self):
        for C in (0.2, 0.5, 0.8):
            for p in sim.make_workload(100, 3, C, 3):
                self.assertTrue(0 <= p.arrival < sim.ARRIVAL_WINDOW)
                self.assertIn(p.priority, range(1, 6))
                self.assertIn(p.u1, (1, 2))
                self.assertIn(p.d1, range(2, 6))
                if p.r2 is not None:
                    self.assertNotEqual(p.r2, p.r1)
                    self.assertIn(p.u2, (1, 2))
                    self.assertIn(p.d2, range(5, 16))
                else:
                    self.assertEqual((p.u2, p.d2), (0, 0))

    def test_second_request_probability_extremes(self):
        self.assertTrue(all(p.r2 is None for p in sim.make_workload(100, 5, 0.0, 1)))
        self.assertTrue(all(p.r2 is not None for p in sim.make_workload(100, 5, 1.0, 1)))


class Detection(unittest.TestCase):
    def test_two_process_cycle(self):
        # P0 holds 1 of type 0 and wants type 1; P1 holds 1 of type 1 and wants type 0; nothing free.
        p0, p1 = blocked(0, {0: 1}, 1, 1), blocked(1, {1: 1}, 0, 1)
        dead, work = sim.detect_deadlock([p0, p1], [0, 0])
        self.assertEqual({p.pid for p in dead}, {0, 1})
        self.assertEqual({p.pid for p in sim.cycle_members(dead, work)}, {0, 1})

    def test_multi_instance_free_unit_prevents_deadlock(self):
        # Same hold-and-wait pattern, but each type has a second, free unit -> both can proceed.
        p0, p1 = blocked(0, {0: 1}, 1, 1), blocked(1, {1: 1}, 0, 1)
        dead, work = sim.detect_deadlock([p0, p1], [1, 1])
        self.assertEqual(dead, [])
        self.assertEqual(work, [2, 2])

    def test_request_larger_than_free_units(self):
        # One free unit of type 1 but P0 needs two of them: P0 waits for P1, P1 for P0 -> deadlock.
        p0, p1 = blocked(0, {0: 1}, 1, 2), blocked(1, {1: 1}, 0, 1)
        dead, _ = sim.detect_deadlock([p0, p1], [0, 1])
        self.assertEqual({p.pid for p in dead}, {0, 1})

    def test_reduction_order(self):
        # P2 can finish only after P1 releases, and P1 only after P0 releases: no deadlock.
        p0 = blocked(0, {0: 1}, 2, 1)       # type 2 has one free unit -> P0 can finish
        p1 = blocked(1, {1: 2}, 0, 1)       # needs P0's unit of type 0
        p2 = blocked(2, {2: 1}, 1, 2)       # needs both units of type 1 held by P1
        dead, work = sim.detect_deadlock([p2, p1, p0], [0, 0, 1])
        self.assertEqual(dead, [])
        self.assertEqual(work, [1, 2, 2])

    def test_deadlocked_but_not_on_cycle(self):
        # P0 <-> P1 form a cycle; P2 waits for P1's type but nobody waits for P2.
        p0, p1 = blocked(0, {1: 1}, 0, 1), blocked(1, {0: 1}, 1, 1)
        p2 = blocked(2, {2: 1}, 1, 1)
        dead, work = sim.detect_deadlock([p0, p1, p2], [0, 0, 0])
        self.assertEqual({p.pid for p in dead}, {0, 1, 2})
        self.assertEqual({p.pid for p in sim.cycle_members(dead, work)}, {0, 1})

    def test_process_holding_nothing_is_never_deadlocked(self):
        p = blocked(0, {}, 0, 2)
        dead, _ = sim.detect_deadlock([p], [0])
        self.assertEqual(dead, [])

    def test_three_process_ring(self):
        ps = [blocked(i, {i: 2}, (i + 1) % 3, 1) for i in range(3)]
        dead, work = sim.detect_deadlock(ps, [0, 0, 0])
        self.assertEqual({p.pid for p in sim.cycle_members(dead, work)}, {0, 1, 2})


class VictimPolicies(unittest.TestCase):
    """Three cycle members; all expected scores computed by hand.
       A: pid 0, priority 2, work 6, victims 0, holds 1 unit,  requests 1 unit, arrival 10
       B: pid 1, priority 4, work 2, victims 1, holds 2 units, requests 2 units, arrival 30
       C: pid 2, priority 1, work 9, victims 3, holds 1 unit,  requests 1 unit, arrival 30
       expected cost = work + 2 (restart) -> A 8, B 4, C 11 (C: 3+1 < 5, so not the final one)
       c = cost/11 -> A .7273, B .3636, C 1 ; h = victims/5 -> 0, .2, .6 ; rho = .2667
       p = (priority-1)/4 -> .25, .75, 0 ; r = ((1-held/2) + req/2)/2 -> .5, .5, .5"""

    def cands(self):
        return [blocked(0, {0: 1}, 3, 1, priority=2, work=6, victims=0, arrival=10),
                blocked(1, {1: 2}, 3, 2, priority=4, work=2, victims=1, arrival=30),
                blocked(2, {2: 1}, 3, 1, priority=1, work=9, victims=3, arrival=30)]

    def test_adaptive_weights_formula(self):
        f = sim.adaptive_weights()
        for (C, rho), exp in {(0.5, 0.0): [0.40, 0.30, 0.15, 0.15],          # identical to Fixed Weight
                              (0.8, 0.4): [0.32, 0.44, 0.12, 0.12],
                              (0.0, 0.0): [0.40 / 0.875, 0.20, 0.15 / 0.875, 0.15 / 0.875],
                              (1.0, 1.0): [0.40 * 0.4 / 0.7, 0.60, 0.15 * 0.4 / 0.7, 0.15 * 0.4 / 0.7]}.items():
            w = f(C, rho)
            for a, b in zip(w, exp):
                self.assertAlmostEqual(a, b, places=12)
            self.assertAlmostEqual(sum(w), 1.0, places=12)

    def test_history_weight_clipping(self):
        f = sim.adaptive_weights()
        self.assertAlmostEqual(f(0.0, 0.0)[1], 0.20)
        self.assertAlmostEqual(f(1.0, 1.0)[1], 0.60)
        self.assertAlmostEqual(f(0.9, 0.9)[1], 0.56)

    def test_expected_cost_switches_to_termination_penalty(self):
        p = blocked(0, {0: 1}, 1, 1, work=4, victims=3)
        self.assertEqual(sim.expected_cost(p), 6)          # 4th victimisation: restart penalty 2
        p.victims = 4
        self.assertEqual(sim.expected_cost(p), 9)          # 5th victimisation terminates: penalty 5

    def test_simple_rules(self):
        c = self.cands()
        self.assertEqual(sim.choose_victim("Minimum Cost", c, 0.8).pid, 1)      # cost 4
        self.assertEqual(sim.choose_victim("Lowest Priority", c, 0.8).pid, 2)   # priority 1
        self.assertEqual(sim.choose_victim("Minimum History", c, 0.8).pid, 0)   # 0 victimisations
        self.assertEqual(sim.choose_victim("Youngest First", c, 0.8).pid, 1)    # arrival 30, lower pid

    def test_adaptive_vs_fixed_weight_hand_scores(self):
        # Adaptive at C=0.8: lh = .2 + .16 + .2*.2667 = .41333, w = [.33524, .41333, .12571, .12571]
        #   S_A = .33810, S_B = .36171, S_C = .64610 -> victim A
        # Fixed [.40, .30, .15, .15]: S_A = .40341, S_B = .39295, S_C = .65500 -> victim B
        c = self.cands()
        self.assertEqual(sim.choose_victim("Adaptive", c, 0.8).pid, 0)
        self.assertEqual(sim.choose_victim("Fixed Weight", c, 0.8).pid, 1)
        # At C=0.5 the adaptive history weight is .2 + .1 + .0533 = .3533 -> still A
        self.assertEqual(sim.choose_victim("Adaptive", c, 0.5).pid, 0)

    def test_ablation_renormalises(self):
        # Without history at C=0.8: w = [.5714, 0, .2143, .2143]; S_A=.5763, S_B=.4756, S_C=.6786 -> B
        f = sim.adaptive_weights(omit=1)
        w = f(0.8, 0.8 / 3)
        self.assertAlmostEqual(w[1], 0.0)
        self.assertAlmostEqual(sum(w), 1.0)
        self.assertEqual(sim.choose_victim("Ablation - history", self.cands(), 0.8).pid, 1)

    def test_ties_go_to_lower_pid(self):
        c = [blocked(i, {i: 1}, 5, 1, priority=3, work=2) for i in (4, 2, 7)]
        for pol in ("Minimum Cost", "Lowest Priority", "Minimum History", "Fixed Weight", "Adaptive"):
            self.assertEqual(sim.choose_victim(pol, c, 0.5).pid, 2, pol)

    def test_unknown_policy_rejected(self):
        with self.assertRaises(ValueError):
            sim.choose_victim("No Such Policy", self.cands(), 0.5)


class FullRunTrace(unittest.TestCase):
    """Two processes that deadlock at t=3 (hand trace):
       P0: arrival 0, priority 1, needs 2 units of type 0 for 3 ticks, then 2 of type 1 for 5 ticks
       P1: arrival 0, priority 5, needs 2 units of type 1 for 3 ticks, then 2 of type 0 for 5 ticks
       t=0  both granted their first request; t=3 both blocked on the other's type -> deadlock.
       Lowest Priority picks P0 (work lost 3). P0 restarts with wait_since=3, the same as P1's
       wait_since, so the pid tie-break re-grants type 0 to P0 (the legacy restart behaviour).
       t=6  same deadlock; P0 is victim again (work lost 3, total 6); now P1 (waiting since 3) is
       first in line, gets type 0, runs 5 ticks and finishes at t=11. P0 then runs 3 + 5 ticks and
       finishes at t=19.  Totals: completed 2, restarts 2, work lost 6, recovery cost 6 + 2*2 = 10,
       turnaround 11 and 19 (mean 15)."""

    def setUp(self):
        self.orig = sim.make_workload
        sim.make_workload = lambda n, R, C, seed: [sim.Proc(0, 0, 1, 0, 2, 1, 2, 3, 5),
                                                   sim.Proc(1, 0, 5, 1, 2, 0, 2, 3, 5)]

    def tearDown(self):
        sim.make_workload = self.orig

    def test_lowest_priority_trace(self):
        r = sim.run("Lowest Priority", 2, 2, 1.0, 0)
        self.assertEqual((r["completed"], r["terminated"], r["unfinished"]), (2, 0, 0))
        self.assertEqual((r["restarts"], r["work_lost"], r["recovery_cost"], r["recovery_time"]), (2, 6, 10, 2))
        self.assertEqual(r["max_victimisations"], 2)
        self.assertAlmostEqual(r["mean_turnaround"], 15.0)
        self.assertAlmostEqual(r["throughput"], 2 / 500)
        self.assertAlmostEqual(r["jain"], 1.0)


class AccountingIdentities(unittest.TestCase):
    def test_identities_on_sample_of_design(self):
        for pol in sim.POLICIES[:5] + ["Youngest First"]:
            for n, R, C in ((20, 3, 0.8), (50, 5, 0.5), (100, 3, 0.8), (100, 8, 0.2)):
                for seed in (0, 1):
                    r = sim.run(pol, n, R, C, seed)
                    self.assertEqual(r["completed"] + r["terminated"] + r["unfinished"], n)
                    self.assertEqual(r["recovery_cost"], r["work_lost"] + 2 * r["restarts"] + 5 * r["terminated"])
                    self.assertEqual(r["recovery_time"], r["restarts"] + r["terminated"])
                    self.assertLessEqual(r["max_victimisations"], sim.MAX_VICTIMS)
                    self.assertEqual(r["unresolved_deadlocks"], 0)
                    self.assertTrue(0 < r["jain"] <= 1.0 + 1e-12)

    def test_determinism(self):
        self.assertEqual(repr(sim.run("Adaptive", 50, 5, 0.5, 3)), repr(sim.run("Adaptive", 50, 5, 0.5, 3)))


if __name__ == "__main__":
    unittest.main()
