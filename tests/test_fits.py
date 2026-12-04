import math
import unittest

from weibull.data import read_csv, check_fit_possible
from weibull.mle import fit_mle, log_likelihood, profile_g
from weibull.mrr import fit_mrr

from tests.helpers import JOHNSON, TINY, recs, sample


def rel(a, b):
    return abs(a - b) / abs(b)


class MrrTest(unittest.TestCase):
    def test_exact_recovery(self):
        fit = fit_mrr(read_csv(sample("exact.csv")))
        self.assertLess(rel(fit["beta"], 2.0), 1e-3)
        self.assertLess(rel(fit["eta"], 1000.0), 1e-3)
        self.assertGreater(fit["r2"], 0.99999)

    def test_tiny_rrx(self):
        fit = fit_mrr(TINY, "x")
        self.assertAlmostEqual(fit["beta"], 1.6409, places=4)
        self.assertAlmostEqual(fit["eta"], 351.36, places=2)
        self.assertAlmostEqual(fit["r2"], 0.98978, places=5)

    def test_tiny_rry(self):
        fit = fit_mrr(TINY, "y")
        self.assertAlmostEqual(fit["beta"], 1.6242, places=4)
        self.assertAlmostEqual(fit["eta"], 352.45, places=2)

    def test_johnson_rrx(self):
        fit = fit_mrr(JOHNSON)
        self.assertAlmostEqual(fit["beta"], 1.9782, places=4)
        self.assertAlmostEqual(fit["eta"], 280.13, places=2)

    def test_wb003_one_failure(self):
        r = recs((100, "F"), (200, "S"))
        self.assertEqual(check_fit_possible(r).id, "WB003")
        with self.assertRaises(ValueError):
            fit_mrr(r)

    def test_wb003_equal_times(self):
        r = recs((100, "F"), (100, "F"), (300, "S"))
        self.assertEqual(check_fit_possible(r).id, "WB003")
        with self.assertRaises(ValueError):
            fit_mrr(r)


class MleTest(unittest.TestCase):
    def test_tiny(self):
        fit = fit_mle(TINY)
        self.assertLess(rel(fit["beta"], 2.2938), 1e-3)
        self.assertLess(rel(fit["eta"], 339.43), 1e-3)

    def test_johnson(self):
        fit = fit_mle(JOHNSON)
        self.assertLess(rel(fit["beta"], 3.0320), 1e-3)
        self.assertLess(rel(fit["eta"], 263.56), 1e-3)

    def test_profile_root(self):
        for r in (TINY, JOHNSON):
            self.assertLess(abs(profile_g(fit_mle(r)["beta"], r)), 1e-8)

    def test_large_times(self):
        big = recs(*[(t * 1e7, "F") for t in (100, 200, 300, 400, 500)])
        fit = fit_mle(big)
        self.assertLess(rel(fit["beta"], 2.2938), 1e-3)
        self.assertLess(rel(fit["eta"], 339.43e7), 1e-3)
        self.assertTrue(math.isfinite(fit["log_likelihood"]))

    def test_loglik_finite(self):
        fit = fit_mle(JOHNSON)
        ll = log_likelihood(fit["beta"], fit["eta"], JOHNSON)
        self.assertTrue(math.isfinite(ll))
        self.assertAlmostEqual(ll, fit["log_likelihood"])
        # The MLE is a maximum: a nearby beta gives a lower value.
        self.assertGreater(ll, log_likelihood(fit["beta"] * 1.05, fit["eta"], JOHNSON))

    def test_bearings_near_truth(self):
        fit = fit_mle(read_csv(sample("bearings.csv")))
        self.assertLess(rel(fit["beta"], 2.5), 0.20)
        self.assertLess(rel(fit["eta"], 5000), 0.20)

    def test_wb004_no_root(self):
        # Two failures 0.1 % apart need beta far above 100.
        self.assertIsNone(fit_mle(recs((1000, "F"), (1001, "F"))))
        # All failures at one time: g < 0 for every beta.
        self.assertIsNone(fit_mle(recs((500, "F"), (500, "F"), (500, "F"))))


if __name__ == "__main__":
    unittest.main()
