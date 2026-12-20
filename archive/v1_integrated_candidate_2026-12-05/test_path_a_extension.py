import unittest
from path_a_extension import Candidate, PathAConfig, select_path_a, bounded_history, cap_invariant_proof, RuntimeContentionEstimator, lifetime_cap_invariant, eligible_regular_victims

class Tests(unittest.TestCase):
    def test_emergency_override_separately_marked(self):
        c=[Candidate(1,2,0,0,0),Candidate(2,2,0.1,0.1,0.1)]
        chosen=select_path_a(c,PathAConfig(victim_cap=2,emergency_override=True))
        self.assertIsNotNone(chosen)
        self.assertTrue(chosen.emergency_pending)
        self.assertEqual(chosen.victim_count,2) # regular cap counter is not reset/incremented
    def test_cap_protects(self):
        c=[Candidate(1,3,0,0,0),Candidate(2,2,0.1,0.1,0.1)]
        self.assertEqual(select_path_a(c,PathAConfig(victim_cap=3)).pid,2)
    def test_all_capped_returns_no_victim_without_reset(self):
        c=[Candidate(1,3,0,0,0),Candidate(2,3,0.1,0.1,0.1)]
        self.assertIsNone(select_path_a(c,PathAConfig(victim_cap=3, emergency_epoch_rollover=False, emergency_override=False)))
        self.assertEqual([x.victim_count for x in c],[3,3])
    def test_selection_count_cannot_exceed_lifetime_cap(self):
        cap=2
        c=[Candidate(1,0,0.1,0.1,0.1)]
        count=0
        for _ in range(10):
            chosen=select_path_a(c,PathAConfig(victim_cap=cap, emergency_epoch_rollover=False))
            if chosen is None: break
            chosen.victim_count += 1
            count += 1
        self.assertEqual(count,cap)
        self.assertEqual(c[0].victim_count,cap)

    def test_invariant_checker_accepts_and_rejects_bounds(self):
        self.assertTrue(lifetime_cap_invariant([Candidate(1,0,0,0,0), Candidate(2,3,0,0,0)],3))
        self.assertFalse(lifetime_cap_invariant([Candidate(1,4,0,0,0)],3))
        self.assertFalse(lifetime_cap_invariant([Candidate(1,-1,0,0,0)],3))

    def test_regular_eligibility_excludes_capped_and_ineligible(self):
        c=[Candidate(1,0,0,0,0), Candidate(2,3,0,0,0), Candidate(3,1,0,0,0,eligible=False)]
        self.assertEqual(eligible_regular_victims(c,3),[1])

    def test_emergency_override_does_not_claim_regular_invariant_progress(self):
        c=[Candidate(1,3,0,0,0)]
        chosen=select_path_a(c,PathAConfig(victim_cap=3,emergency_override=True))
        self.assertIsNotNone(chosen)
        self.assertTrue(chosen.emergency_pending)
        self.assertTrue(lifetime_cap_invariant(c,3))
        self.assertEqual(eligible_regular_victims(c,3),[])

    def test_history(self):
        self.assertEqual(bounded_history(3,3),1)
    def test_estimator(self):
        e=RuntimeContentionEstimator(alpha=0.5)
        self.assertAlmostEqual(e.update(1,1),1)
        self.assertAlmostEqual(e.update(0,0),0.5)
    def test_proof_text_mentions_lifetime_cap_and_limit(self):
        proof=cap_invariant_proof(3)
        self.assertIn('Lifetime-cap invariant',proof)
        self.assertIn('does not prove starvation freedom',proof)
        self.assertIn('every cycle member is capped',proof)
if __name__=='__main__': unittest.main()
