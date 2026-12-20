"""Tests of the shared statistics module."""
import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))
import stats_utils as su  # noqa: E402


class Stats(unittest.TestCase):
    def test_vectorised_bootstrap_is_bit_identical(self):
        rng = np.random.default_rng(3)
        arrays = [rng.normal(size=30) for _ in range(27)]
        a = su.two_stage_bootstrap(arrays, np.random.default_rng(20261123), 500)
        b = su.two_stage_bootstrap_loop(arrays, np.random.default_rng(20261123), 500)
        self.assertTrue(np.array_equal(a, b))

    def test_holm_matches_definition(self):
        p = [0.01, 0.04, 0.03, 0.5]
        # sorted: .01*4=.04, .03*3=.09, .04*2=.08 -> running max .09, .5*1=.5
        self.assertTrue(np.allclose(su.holm(p), [0.04, 0.09, 0.09, 0.5]))

    def test_rank_biserial_extremes(self):
        self.assertEqual(su.rank_biserial([1, 2, 3]), 1.0)
        self.assertEqual(su.rank_biserial([-1, -2]), -1.0)
        self.assertEqual(su.rank_biserial([0, 0]), 0.0)

    def test_tost_detects_equivalence_and_difference(self):
        rng = np.random.default_rng(0)
        self.assertLess(su.tost_paired(rng.normal(0, 0.5, 27), 3.0), 0.05)
        self.assertGreater(su.tost_paired(rng.normal(5, 0.5, 27), 3.0), 0.05)


if __name__ == "__main__":
    unittest.main()
