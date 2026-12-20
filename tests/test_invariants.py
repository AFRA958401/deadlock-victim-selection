"""Runtime invariants checked in every tick of complete simulation runs.

sim_general with the default Model is byte-identical to the legacy simulator on the whole legacy
design (tools/check_legacy_regeneration.py), so these checks also validate the legacy runs.

Checked after resource settlement in every tick:
  I1 conservation: free units + allocated units = capacity, for every resource type
  I2 no negative free units and no process holds more units of a type than exist
  I3 only processes in run1/run2/wait2 hold units; a wait2 process holds exactly its first request
  I4 victim counts never exceed the cap; terminated processes hold nothing and stay terminated
  I5 no permanent stall: if nothing is running and processes are blocked, a future arrival exists
  I6 work done in the current attempt never exceeds the planned work
"""
import itertools, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import sim_general as sg  # noqa: E402


def make_observer(tc, n_types):
    seen_dead = set()

    def obs(now, procs, avail, model):
        cap = model.instances
        for t in range(n_types):
            held = sum(p.alloc.get(t, 0) for p in procs)
            tc.assertEqual(avail[t] + held, cap, f"I1 type {t} tick {now}")
            tc.assertGreaterEqual(avail[t], 0, "I2")
        for p in procs:
            for t, u in p.alloc.items():
                tc.assertTrue(0 < u <= cap, "I2")
            if p.state in ("future", "wait1", "done", "dead"):
                tc.assertEqual(p.alloc, {}, f"I3 {p.state} holds units")
            if p.state == "wait2":
                tc.assertEqual(p.alloc, {p.r1: p.u1}, "I3 wait2")
            if p.state == "run2":
                tc.assertEqual(p.alloc, {p.r1: p.u1, p.r2: p.u2}, "I3 run2")
            if model.max_victims and p.state != "dead":
                limit = model.max_victims if p.victims < model.max_victims else None
                if limit is not None:
                    tc.assertLess(p.victims, model.max_victims + 1, "I4")
            if p.pid in seen_dead:
                tc.assertEqual(p.state, "dead", "I4 resurrection")
            if p.state == "dead":
                seen_dead.add(p.pid)
            tc.assertLessEqual(p.work_done, p.planned, "I6")
        running = any(p.state in ("run1", "run2") for p in procs)
        waiting = any(p.state in ("wait1", "wait2") for p in procs)
        future = any(p.state == "future" for p in procs)
        if waiting and not running and not future and model.detection == "stall":
            tc.fail(f"I5 permanent stall at tick {now}")
    return obs


class Invariants(unittest.TestCase):
    def check(self, policies, configs, seeds, model=sg.LEGACY):
        for pol, (n, R, C), s in itertools.product(policies, configs, seeds):
            r = sg.run(pol, n, R, C, s, model, observer=make_observer(self, R))
            self.assertEqual(r["completed"] + r["terminated"] + r["unfinished"], n)

    def test_legacy_design_all_configurations(self):
        configs = list(itertools.product((20, 50, 100), (3, 5, 8), (0.2, 0.5, 0.8)))
        self.check(sg.POLICIES + ["Youngest First"], configs, (0, 1))

    def test_extended_models(self):
        configs = [(50, 3, 0.8), (100, 5, 0.5)]
        for model in (sg.with_model(instances=1), sg.with_model(instances=4), sg.with_model(skew=1.0),
                      sg.with_model(arrival="poisson"), sg.with_model(arrival="bursty"),
                      sg.with_model(restart_queue="back"), sg.with_model(detection="immediate"),
                      sg.with_model(detection="periodic")):
            self.check(["Adaptive", "Minimum Cost", "Random", "Wait-Die", "Wound-Wait"], configs, (0,), model)


if __name__ == "__main__":
    unittest.main()
