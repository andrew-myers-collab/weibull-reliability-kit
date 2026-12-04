import contextlib
import io
import json
import math
import unittest

from weibull.cli import main
from weibull.data import read_csv
from weibull.life import b_life, hazard, mean_life, reliability, unreliability
from weibull.report import analyze

from tests.helpers import TINY, recs, sample


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = main(list(argv))
    return code, buf.getvalue()


def on_line(beta, eta, n=10):
    """Failures that sit exactly on a Weibull line at Bernard ranks."""
    return recs(*[(eta * (-math.log(1 - (i - 0.3) / (n + 0.4))) ** (1 / beta), "F") for i in range(1, n + 1)])


def ids(findings):
    return [f.id for f in findings]


class LifeTest(unittest.TestCase):
    def test_reliability(self):
        self.assertAlmostEqual(reliability(500, 2, 1000), 0.778801, places=6)
        self.assertAlmostEqual(unreliability(500, 2, 1000), 1 - 0.778801, places=6)

    def test_b10(self):
        self.assertAlmostEqual(b_life(10, 2, 1000), 324.59, places=2)

    def test_mean(self):
        self.assertAlmostEqual(mean_life(2, 1000), 886.23, places=2)

    def test_beta1_mean_is_eta(self):
        self.assertAlmostEqual(mean_life(1, 1234.5), 1234.5, places=9)

    def test_beta1_hazard_constant(self):
        values = [hazard(t, 1, 500) for t in (1, 10, 100, 1000, 1e5)]
        for v in values:
            self.assertAlmostEqual(v, 1 / 500, places=12)

    def test_calc_matches_fit(self):
        code, out = run("fit", sample("tiny.csv"), "--method", "mrr", "--at", "1000", "--b", "10",
                        "--b", "50", "--format", "json")
        self.assertEqual(code, 0)
        fit = json.loads(out)["fits"]["mrr"]
        beta, eta = fit["beta"], fit["eta"]
        code, out = run("calc", "--beta", str(beta), "--eta", str(eta), "--at", "1000", "--b", "10",
                        "--b", "50", "--format", "json")
        self.assertEqual(code, 0)
        calc = json.loads(out)
        for key in ("10", "50"):
            self.assertAlmostEqual(calc["b_life"][key] / fit["b_life"][key], 1, places=4)
        self.assertAlmostEqual(calc["mean_life"] / fit["mean_life"], 1, places=4)
        self.assertAlmostEqual(calc["reliability"]["1000"], fit["reliability"]["1000"], places=5)
        code, text = run("calc", "--beta", "2", "--eta", "1000", "--at", "500")
        self.assertIn("R(500 h) 0.7788", text)
        self.assertIn("B10 324.6 h", text)
        self.assertIn("mean life (MTTF) 886.2 h", text)


class FindingsTest(unittest.TestCase):
    def test_wb010(self):
        self.assertIn("WB010", ids(analyze(TINY)[1]))
        self.assertNotIn("WB010", ids(analyze(on_line(2, 1000))[1]))

    def test_wb011(self):
        self.assertIn("WB011", ids(analyze(read_csv(sample("mixed_mode.csv")))[1]))
        self.assertNotIn("WB011", ids(analyze(on_line(2, 1000))[1]))

    def test_wb012(self):
        self.assertIn("WB012", ids(analyze(TINY)[1]))
        self.assertNotIn("WB012", ids(analyze(TINY, method="mrr")[1]))

    def test_wb013(self):
        self.assertIn("WB013", ids(analyze(read_csv(sample("bearings.csv")))[1]))
        self.assertNotIn("WB013", ids(analyze(TINY)[1]))

    def test_wb014(self):
        def msgs(r):
            return [f.message for f in analyze(r, method="mrr")[1] if f.id == "WB014"]
        self.assertEqual(len(msgs(on_line(0.6, 1000))), 1)
        self.assertIn("early life", msgs(on_line(0.6, 1000))[0])
        self.assertIn("near-random", msgs(on_line(1.0, 1000))[0])
        self.assertIn("wear-out", msgs(on_line(5.0, 1000))[0])
        self.assertEqual(msgs(on_line(2.0, 1000)), [])
        fan = analyze(read_csv(sample("fan_field.csv")))[1]
        self.assertTrue(all("early life" in f.message for f in fan if f.id == "WB014"))
        self.assertEqual(ids(fan).count("WB014"), 2)


if __name__ == "__main__":
    unittest.main()
