import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET

from weibull.cli import main
from weibull.data import read_csv
from weibull.report import analyze
from weibull.svg import plot

from tests.helpers import sample

NS = "{http://www.w3.org/2000/svg}"

# Expected beta and eta (3 decimal places) and finding IDs per sample file.
EXPECTED = {
    "exact.csv": ({"mrr": (2.000, 1000.000), "mle": (2.311, 988.151)}, []),
    "tiny.csv": ({"mrr": (1.641, 351.363), "mle": (2.294, 339.429)}, ["WB010", "WB012"]),
    "bearings.csv": ({"mrr": (2.585, 4838.896), "mle": (2.771, 4810.851)}, ["WB013"]),
    "fan_field.csv": ({"mrr": (0.733, 22302.517), "mle": (0.776, 22296.283)}, ["WB014", "WB014"]),
    "mixed_mode.csv": ({"mrr": (0.369, 1976.592), "mle": (0.397, 2132.388)}, ["WB011", "WB014", "WB014"]),
}


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        code = main(list(argv))
    return code, buf.getvalue()


class SvgCliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_plot_parses_one_circle_per_failure(self):
        records = read_csv(sample("bearings.csv"))
        fits, _ = analyze(records)
        out = os.path.join(self.tmp, "p.svg")
        code, text = run("plot", sample("bearings.csv"), "--out", out)
        self.assertEqual(code, 0)
        root = ET.parse(out).getroot()
        self.assertEqual(root.tag, NS + "svg")
        self.assertEqual(len(root.findall(NS + "circle")), sum(r.failed for r in records))
        labels = [t.text for t in root.iter(NS + "text")]
        for f in ("1", "10", "50", "63.2", "99"):
            self.assertIn(f, labels)
        self.assertTrue(any("MRR: beta" in (t or "") for t in labels))
        self.assertTrue(any("MLE: beta" in (t or "") for t in labels))
        self.assertNotIn("<script", plot(records, fits))

    def test_plot_byte_stable(self):
        a, b = os.path.join(self.tmp, "a.svg"), os.path.join(self.tmp, "b.svg")
        run("plot", sample("fan_field.csv"), "--out", a)
        run("plot", sample("fan_field.csv"), "--out", b)
        with open(a, "rb") as fa, open(b, "rb") as fb:
            self.assertEqual(fa.read(), fb.read())

    def test_exit_codes(self):
        out = os.path.join(self.tmp, "sub", "bearings.svg")
        code, text = run("fit", sample("bearings.csv"), "--at", "2000", "--b", "10", "--svg", out)
        self.assertEqual(code, 0)
        self.assertIn("method: mrr (rank regression on X)", text)
        self.assertIn("method: mle (maximum likelihood)", text)
        self.assertIn("plot written: " + out, text)
        self.assertTrue(os.path.exists(out))
        code, text = run("fit", sample("bad.csv"))
        self.assertEqual(code, 2)
        self.assertIn("WB001", text)
        self.assertIn("WB002", text)

    def test_json_sorted(self):
        code, text = run("fit", sample("tiny.csv"), "--at", "1000", "--format", "json")
        self.assertEqual(code, 0)
        doc = json.loads(text)
        self.assertEqual(text.strip(), json.dumps(doc, sort_keys=True, indent=2))
        self.assertEqual(doc["data"], {"n": 5, "failures": 5, "suspensions": 0, "unit": "h"})
        self.assertEqual(doc["fits"]["mrr"]["beta"], 1.64093)
        self.assertEqual(sorted(doc["fits"]["mrr"]["b_life"]), ["10"])

    def test_text_form(self):
        code, text = run("fit", sample("tiny.csv"), "--method", "mrr", "--at", "1000")
        for line in ("method: mrr (rank regression on X)", "beta 1.641", "eta 351.4 h", "r^2 0.9898",
                     "mean life (MTTF) 314.3 h", "B10 89.16 h", "R(1000 h) 0.0038",
                     "data: n=5, failures=5, suspensions=0"):
            self.assertIn(line, text.splitlines())

    def test_wb004_mle_only_exit2(self):
        path = os.path.join(self.tmp, "steep.csv")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("unit_id,time,status\nDEMO-1,1000,F\nDEMO-2,1001,F\n")
        code, text = run("fit", path, "--method", "mle")
        self.assertEqual(code, 2)
        self.assertIn("WB004", text)
        code, text = run("fit", path)
        self.assertEqual(code, 0)
        self.assertIn("WB004", text)

    def test_samples_expected(self):
        for name, (fits_want, ids_want) in EXPECTED.items():
            fits, findings = analyze(read_csv(sample(name)))
            for m, (beta, eta) in fits_want.items():
                self.assertEqual(round(fits[m]["beta"], 3), beta, (name, m))
                self.assertEqual(round(fits[m]["eta"], 3), eta, (name, m))
            self.assertEqual([f.id for f in findings], ids_want, name)

    def test_samples_text_mode_crlf_safe(self):
        # Samples read the same with LF or CRLF line ends.
        with open(sample("tiny.csv"), encoding="utf-8") as fh:
            text = fh.read()
        path = os.path.join(self.tmp, "crlf.csv")
        with open(path, "w", encoding="utf-8", newline="\r\n") as fh:
            fh.write(text)
        self.assertEqual(read_csv(path), read_csv(sample("tiny.csv")))


if __name__ == "__main__":
    unittest.main()
