import unittest
from paired_analysis import paired_bootstrap_ci, paired_signflip_p, holm_adjust
class AnalysisTests(unittest.TestCase):
 def test_ci_deterministic_and_contains_mean(self):
  d=[1,2,3,4,5]; lo,hi=paired_bootstrap_ci(d,draws=1000,seed=7)
  self.assertLessEqual(lo,3); self.assertGreaterEqual(hi,3)
  self.assertEqual((lo,hi),paired_bootstrap_ci(d,draws=1000,seed=7))
 def test_signflip_extreme(self): self.assertLess(paired_signflip_p([5]*12,draws=1000,seed=1),.05)
 def test_holm_monotonic(self):
  a=holm_adjust([.01,.04,.03]); self.assertEqual(a,[.03,.06,.06])
if __name__=='__main__': unittest.main()
