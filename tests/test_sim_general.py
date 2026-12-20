"""Tests of the generalised simulator: equivalence with the legacy simulator, hand-traced variants,
and the properties of the added baselines and workload options."""
import itertools, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import simulation as sim  # noqa: E402
import sim_general as sg  # noqa: E402


def two_proc(n, R, C, seed, model=sg.LEGACY):
    # Same two-process workload as tests/test_legacy_simulator.FullRunTrace
    return [sg.Proc(0, 0, 1, 0, 2, 1, 2, 3, 5), sg.Proc(1, 0, 5, 1, 2, 0, 2, 3, 5)]


class Equivalence(unittest.TestCase):
    def test_default_model_matches_legacy_sample(self):
        pols = sim.POLICIES[:5] + sim.SUPPLEMENTARY[1:] + ["Youngest First"]
        for pol, n, R, C, s in itertools.product(pols, (20, 100), (3, 8), (0.2, 0.8), (0, 5)):
            self.assertEqual(sim.run(pol, n, R, C, s), sg.run(pol, n, R, C, s), (pol, n, R, C, s))

    def test_extended_metrics_do_not_change_outcomes(self):
        ext = sg.with_model(extended_metrics=True)
        for pol in ("Adaptive", "Minimum Cost", "Lowest Priority"):
            a, b = sg.run(pol, 100, 3, 0.8, 1), sg.run(pol, 100, 3, 0.8, 1, ext)
            self.assertEqual(a, {k: b[k] for k in a})


class HandTraces(unittest.TestCase):
    def setUp(self):
        self.orig = sg.make_workload
        sg.make_workload = two_proc

    def tearDown(self):
        sg.make_workload = self.orig

    def test_back_of_queue_restart(self):
        # t=3 deadlock, P0 victim (work lost 3). With strict back-of-queue restart P1 (waiting since 3)
        # is served first, runs 5 ticks and finishes at t=8; P0 runs 3+5 ticks and finishes at t=16.
        r = sg.run("Lowest Priority", 2, 2, 1.0, 0, sg.with_model(restart_queue="back", extended_metrics=True))
        self.assertEqual((r["restarts"], r["work_lost"], r["recovery_cost"]), (1, 3, 5))
        self.assertAlmostEqual(r["mean_turnaround"], 12.0)
        self.assertEqual(r["immediate_regrants"], 0)

    def test_legacy_restart_counts_one_regrant(self):
        r = sg.run("Lowest Priority", 2, 2, 1.0, 0, sg.with_model(extended_metrics=True))
        self.assertEqual((r["restarts"], r["work_lost"]), (2, 6))
        self.assertEqual(r["immediate_regrants"], 1)

    def test_victim_cap_of_one_terminates(self):
        # max_victims=1: the first victimisation terminates P0 (expected cost 3 + 5); P1 then finishes
        # at t=8. Recovery cost = 3 work lost + 5 termination penalty.
        r = sg.run("Lowest Priority", 2, 2, 1.0, 0, sg.with_model(max_victims=1))
        self.assertEqual((r["completed"], r["terminated"], r["restarts"], r["recovery_cost"]), (1, 1, 0, 8))

    def test_wait_die_and_wound_wait_trace(self):
        # Timestamps: P0 = (0,0) is older than P1 = (0,1). At t=3 both hold-and-wait.
        # Wait-Die: P1 (younger) requests type 0 held by older P0 -> P1 dies (work lost 3);
        #           P0 is granted type 1 and finishes at t=8. No deadlock is ever detected.
        # Wound-Wait: P0 (older) requests type 1 held by younger P1 -> P1 is wounded (work lost 3).
        for pol in ("Wait-Die", "Wound-Wait"):
            r = sg.run(pol, 2, 2, 1.0, 0, sg.with_model(extended_metrics=True))
            self.assertEqual(r["deadlocks_detected"], 0, pol)
            self.assertEqual((r["completed"], r["work_lost"]), (2, 3), pol)
            self.assertGreaterEqual(r["aborts"], 1, pol)


class PreventionProperties(unittest.TestCase):
    MODELS = [sg.LEGACY, sg.with_model(instances=1), sg.with_model(instances=4), sg.with_model(skew=1.0),
              sg.with_model(arrival="poisson"), sg.with_model(arrival="bursty")]

    def test_never_deadlocks_and_waits_respect_timestamps(self):
        for pol, model in itertools.product(sg.PREVENTION, self.MODELS):
            m = sg.with_model(**{**model.__dict__, "extended_metrics": True})

            def make_obs():
                original_ts = {}

                def obs(now, procs, avail, mdl):
                    for p in procs:
                        original_ts.setdefault(p.pid, p.ts)
                        self.assertEqual(p.ts, original_ts[p.pid])          # timestamp kept on restart
                        if p.state == "wait2" and p.alloc:
                            rt, ru = p.request()
                            if avail[rt] >= ru:
                                continue
                            holders = [q for q in procs if q is not p and q.alloc.get(rt, 0) > 0]
                            if pol == "Wait-Die":
                                self.assertTrue(all(q.ts > p.ts for q in holders))   # waits for younger only
                            else:
                                self.assertTrue(all(q.ts < p.ts for q in holders))   # waits for older only
                return obs
            for n, R, C, s in ((50, 3, 0.8, 0), (100, 5, 0.5, 1), (100, 3, 0.8, 2)):
                r = sg.run(pol, n, R, C, s, m, observer=make_obs())
                self.assertEqual(r["deadlocks_detected"], 0)
                self.assertEqual(r["terminated"], 0)


class WorkloadOptions(unittest.TestCase):
    def attrs(self, p):
        return (p.priority, p.u1, p.d1, p.d2, p.r2 is None)

    def test_arrival_variants_keep_demands_paired(self):
        base = sg.make_workload(100, 5, 0.5, 3)
        for mode in ("poisson", "bursty"):
            w = sg.make_workload(100, 5, 0.5, 3, sg.with_model(arrival=mode))
            self.assertEqual([self.attrs(p) for p in base], [self.attrs(p) for p in w])
            self.assertTrue(all(0 <= p.arrival < 500 for p in w))
            self.assertNotEqual([p.arrival for p in base], [p.arrival for p in w])
        bursty = sorted(p.arrival for p in sg.make_workload(100, 5, 0.5, 3, sg.with_model(arrival="bursty")))
        self.assertLessEqual(len(set(bursty)), 20)            # 4 bursts x 5 ticks

    def test_skew_concentrates_demand(self):
        w = sg.make_workload(2000, 8, 0.5, 1, sg.with_model(skew=1.0))
        share0 = sum(p.r1 == 0 for p in w) / len(w)
        self.assertGreater(share0, 0.25)                      # uniform would give 0.125

    def test_single_instance_caps_requests(self):
        w = sg.make_workload(200, 5, 0.8, 2, sg.with_model(instances=1))
        self.assertTrue(all(p.u1 == 1 and (p.r2 is None or p.u2 == 1) for p in w))


class DetectionTriggers(unittest.TestCase):
    def setUp(self):
        self.orig = sg.make_workload
        # P0/P1 deadlock at t=3 while P2 runs on type 2 until t=50.
        sg.make_workload = lambda n, R, C, seed, model=sg.LEGACY: [
            sg.Proc(0, 0, 1, 0, 2, 1, 2, 3, 5), sg.Proc(1, 0, 5, 1, 2, 0, 2, 3, 5), sg.Proc(2, 0, 3, 2, 1, None, 0, 50, 0)]

    def tearDown(self):
        sg.make_workload = self.orig

    def test_partial_deadlock_found_only_by_running_detector(self):
        stall = sg.run("Lowest Priority", 3, 3, 1.0, 0, sg.with_model(extended_metrics=True))
        imm = sg.run("Lowest Priority", 3, 3, 1.0, 0, sg.with_model(detection="immediate", extended_metrics=True))
        per = sg.run("Lowest Priority", 3, 3, 1.0, 0, sg.with_model(detection="periodic", extended_metrics=True))
        self.assertGreaterEqual(stall["deadlocked_process_ticks"], 2 * 45)   # waits until P2 finishes
        self.assertLessEqual(imm["deadlocked_process_ticks"], 2 * 2)
        self.assertLess(per["deadlocked_process_ticks"], stall["deadlocked_process_ticks"])
        for r in (stall, imm, per):
            self.assertEqual(r["completed"], 3)


if __name__ == "__main__":
    unittest.main()
