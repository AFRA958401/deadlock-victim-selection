import unittest
from extended_simulator import Config, graph, cycle_nodes, run, POLICY_NAMES

class ExpandedTests(unittest.TestCase):
    def test_cycle_detection(self):
        self.assertEqual(set(cycle_nodes({1:{2},2:{1},3:{2}})),{1,2})
    def test_smoke_all_policy_outputs(self):
        cfg=Config(n_jobs=12,n_resources=3,instances=1,load=2.0,cycle_length=3,horizon=80,seed=9)
        for p in POLICY_NAMES:
            out=run(p,cfg)
            self.assertIn('wasted_work',out); self.assertGreaterEqual(out['completed'],0)
    def test_timeout_handles_zero_wait_start(self):
        from extended_simulator import Job, detection_due
        j=Job(1,0,1,[(0,1,1)],state='waiting',wait_started=0)
        cfg=Config(detection='timeout',detect_timeout=3)
        self.assertFalse(detection_due(cfg,2,[j]))
        self.assertTrue(detection_due(cfg,3,[j]))
    def test_configured_cycle_pattern(self):
        from extended_simulator import workload
        jobs=workload(Config(n_jobs=3,n_resources=3,cycle_length=3,seed=1))
        self.assertEqual([j.requests[0][0] for j in jobs],[0,1,2])
        self.assertEqual([j.requests[1][0] for j in jobs],[1,2,0])
    def test_cycle_length_validation(self):
        with self.assertRaises(ValueError):
            from extended_simulator import workload
            workload(Config(n_resources=2, cycle_length=3))
    def test_graph_includes_running_holders(self):
        from extended_simulator import Job
        holder=Job(1,0,1,[(0,1,5)],state='running',alloc={0:1})
        waiter=Job(2,0,1,[(0,1,5)],state='waiting')
        self.assertEqual(graph([holder,waiter],[1],0),{2:{1}})
    def test_deterministic(self):
        cfg=Config(n_jobs=20,n_resources=3,instances=1,load=2.5,cycle_length=3,horizon=100,seed=12)
        self.assertEqual(run('random',cfg),run('random',cfg))
    def test_path_a_cap_and_emergency_override_are_real(self):
        from extended_simulator import Job, choose_victim
        cfg=Config(victim_cap=2,path_a_epoch_rollover=False,path_a_emergency_override=True)
        jobs=[Job(1,0,1,[(0,1,1)],victims=4,victim_epoch_count=2),
              Job(2,0,2,[(1,1,1)],victims=5,victim_epoch_count=2)]
        chosen=choose_victim('path-a',[1,2],jobs,cfg,0.0,__import__('random').Random(1))
        self.assertIsNotNone(chosen)
        self.assertEqual([j.victim_epoch_count for j in jobs],[2,2])
        self.assertTrue(chosen.emergency_pending)
        chosen.emergency_victims += 1; chosen.emergency_pending=False
        self.assertEqual(chosen.victim_epoch_count,cfg.victim_cap)

    def test_path_a_emergency_fallback_can_be_disabled(self):
        from extended_simulator import Job, choose_victim
        cfg=Config(victim_cap=1,path_a_epoch_rollover=False,path_a_emergency_override=False)
        jobs=[Job(1,0,1,[(0,1,1)],victims=3,victim_epoch_count=1),
              Job(2,0,2,[(1,1,1)],victims=3,victim_epoch_count=1)]
        self.assertIsNone(choose_victim('path-a',[1,2],jobs,cfg,0.0,__import__('random').Random(1)))

    def test_lifetime_bound_with_rollover_disabled(self):
        cfg=Config(n_jobs=40,n_resources=4,instances=1,load=3,cycle_length=4,horizon=160,seed=7,victim_cap=2,path_a_epoch_rollover=False)
        out=run('path-a',cfg)
        # Every individual process is limited to cap over the full simulation.
        self.assertLessEqual(out['max_regular_victimisations_per_process'],cfg.victim_cap)

    def test_custom_weight_policy_accepts_normalized_weights(self):
        cfg=Config(n_jobs=15,n_resources=3,instances=1,load=1.0,cycle_length=3,horizon=80,seed=21,custom_weights=(0.0,0.8,0.0,0.2))
        out=run('tuned-weight',cfg)
        self.assertIn('wasted_work',out)

    def test_custom_weight_policy_rejects_invalid_sum(self):
        cfg=Config(n_jobs=15,n_resources=3,instances=1,load=1.0,cycle_length=3,horizon=80,seed=21,custom_weights=(0.1,0.1,0.1,0.1))
        with self.assertRaises(ValueError): run('tuned-weight',cfg)

    def test_kaplan_meier_p99_is_none_when_not_reached(self):
        from extended_simulator import kaplan_meier_quantile
        self.assertIsNone(kaplan_meier_quantile([(1, True), (2, False), (3, False)], .99))

    def test_kaplan_meier_quantile_with_complete_events(self):
        from extended_simulator import kaplan_meier_quantile
        self.assertEqual(kaplan_meier_quantile([(float(i), True) for i in range(1,101)], .99),99.0)

    def test_kaplan_meier_rejects_invalid_quantile(self):
        from extended_simulator import kaplan_meier_quantile
        with self.assertRaises(ValueError): kaplan_meier_quantile([(1,True)],1.0)

    def test_no_hidden_termination_threshold(self):
        cfg=Config(n_jobs=25,n_resources=3,instances=1,load=2,cycle_length=3,horizon=90,seed=4)
        out=run('path-a',cfg)
        self.assertEqual(out['terminated'],0)
        self.assertIsNone(out['max_victimisations_config'])
if __name__=='__main__': unittest.main()

class PathAEpochTests(unittest.TestCase):
    def test_path_a_emergency_selects_when_all_regular_candidates_capped(self):
        from extended_simulator import Job, choose_victim
        cfg=Config(victim_cap=1,path_a_epoch_rollover=False,path_a_emergency_override=True)
        jobs=[Job(1,0,1,[(0,1,1)],victims=1,victim_epoch_count=1),
              Job(2,0,2,[(1,1,1)],victims=1,victim_epoch_count=1)]
        selected=choose_victim('path-a',[1,2],jobs,cfg,0.0,__import__('random').Random(1))
        self.assertIsNotNone(selected)
        self.assertTrue(selected.emergency_pending)
        self.assertEqual([j.victim_epoch_count for j in jobs],[1,1])

    def test_small_oracle_selects_cycle_breaker(self):
        from extended_simulator import Job, choose_victim
        jobs=[Job(i,0,1,[(i,1,1),((i+1)%3,1,1)],idx=1,state='waiting',alloc={i:1},work=float(i)) for i in range(3)]
        cfg=Config(n_resources=3,instances=1)
        selected=choose_victim('small-case-oracle',[0,1,2],jobs,cfg,0.0,__import__('random').Random(1))
        self.assertIsNotNone(selected)
        self.assertIn(selected.jid,[0,1,2])

    def test_ring_request_graph_is_cycle(self):
        from extended_simulator import Job
        js=[Job(i,0,1,[(i,1,1),((i+1)%3,1,1)],idx=1,state='waiting',alloc={i:1}) for i in range(3)]
        e=graph(js,[1,1,1],0)
        self.assertEqual(set(cycle_nodes(e)),{0,1,2})

class PathABoundedTests(unittest.TestCase):
    def test_bounded_policy_is_registered_and_smokes(self):
        cfg=Config(n_jobs=30,n_resources=3,instances=1,load=2.5,cycle_length=3,horizon=140,seed=77,victim_cap=2)
        out=run('path-a-bounded',cfg)
        self.assertTrue(out['path_a_hard_cap'])
        self.assertLessEqual(out['max_victimisations'],cfg.victim_cap)
        self.assertEqual(out['max_emergency_victimisations'],0)

    def test_bounded_selector_excludes_lifetime_capped_process(self):
        from extended_simulator import Job, choose_victim
        cfg=Config(victim_cap=2)
        jobs=[Job(1,0,1,[(0,1,1)],victims=2),Job(2,0,2,[(1,1,1)],victims=1)]
        chosen=choose_victim('path-a-bounded',[1,2],jobs,cfg,0.0,__import__('random').Random(1))
        self.assertEqual(chosen.jid,2)

class Q1MethodologyCorrectionTests(unittest.TestCase):
    def test_runtime_pressure_uses_resource_demand_not_constant_request_size(self):
        from extended_simulator import Job, observed_resource_pressure
        jobs = [Job(1, 0, 1, [(0, 1, 1)], state='waiting'),
                Job(2, 0, 1, [(0, 1, 1)], state='waiting')]
        self.assertEqual(observed_resource_pressure(jobs, 2, 2), 1.0)
        jobs = [Job(1, 0, 1, [(0, 1, 1)], state='waiting')]
        self.assertEqual(observed_resource_pressure(jobs, 2, 2), 0.5)

    def test_competing_risk_quantile_counts_termination_as_competing_event(self):
        from extended_simulator import aalen_johansen_completion_quantile
        # With half the cohort terminated, successful-completion CIF cannot reach .99.
        obs = [(1, 1), (2, 2)]
        self.assertIsNone(aalen_johansen_completion_quantile(obs, .99))
        # Complete cohort reaches the requested quantile.
        obs = [(float(i), 1) for i in range(1, 101)]
        self.assertEqual(aalen_johansen_completion_quantile(obs, .99), 99.0)

    def test_competing_risk_rejects_invalid_cause(self):
        from extended_simulator import aalen_johansen_completion_quantile
        with self.assertRaises(ValueError):
            aalen_johansen_completion_quantile([(1, 3)], .99)

    def test_path_a_bounded_selection_cost_includes_cap_termination_penalty(self):
        from extended_simulator import Job, choose_victim
        cfg = Config(victim_cap=2, restart_penalty=2, termination_penalty=50)
        # Job 1 is one selection away from forced termination; job 2 is not.
        jobs = [Job(1, 0, 1, [(0, 1, 1)], victims=1, work=1),
                Job(2, 0, 1, [(1, 1, 1)], victims=0, work=10)]
        selected = choose_victim('path-a-bounded', [1, 2], jobs, cfg, .5, __import__('random').Random(1))
        self.assertEqual(selected.jid, 2)

    def test_terminated_jobs_are_not_counted_as_right_censored(self):
        cfg = Config(n_jobs=30, n_resources=3, instances=1, load=2.5,
                     cycle_length=3, horizon=140, seed=77, victim_cap=1)
        out = run('path-a-bounded', cfg)
        self.assertIsNone(out['p99_latency_kaplan_meier'])
        self.assertIn('p99_successful_completion_cif', out)
        self.assertEqual(out['high_priority_arrived'],
                         out['high_priority_completed'] + out['high_priority_unfinished'] + out['high_priority_terminated'])
