import os
import unittest

from weibull.data import InputError, read_csv
from weibull.ranks import adjusted_ranks, bernard, median_ranks

from tests.helpers import JOHNSON, recs, write_tmp


class DataTest(unittest.TestCase):
    def read(self, text):
        path = write_tmp(text)
        try:
            return read_csv(path)
        finally:
            os.remove(path)

    def test_read(self):
        r = self.read("unit_id,time,status\nA,300,F\nB,100,S\nC,200,F\n")
        self.assertEqual([(x.time, x.failed) for x in r], [(100, False), (200, True), (300, True)])

    def test_counts_expand(self):
        r = self.read("unit_id,time,status,count\nA,100,F,\nB,150,S,\nC,200,F,2\n")
        self.assertEqual(len(r), 4)
        self.assertEqual(sum(x.failed for x in r), 3)

    def test_status_case(self):
        r = self.read("unit_id,time,status\nA,100,f\nB,200,s\n")
        self.assertEqual([x.failed for x in r], [True, False])

    def test_wb001(self):
        for text in ("unit_id,time\nA,100\n", "unit_id,time,status\nA,abc,F\n", "unit_id,time,status\nA,100,X\n"):
            with self.assertRaises(InputError) as cm:
                self.read(text)
            self.assertEqual(cm.exception.findings[0].id, "WB001")
        with self.assertRaises(InputError) as cm:
            read_csv("no_such_file.csv")
        self.assertEqual(cm.exception.findings[0].id, "WB001")

    def test_wb002(self):
        for text in ("unit_id,time,status\nA,0,F\n", "unit_id,time,status\nA,-5,F\n",
                     "unit_id,time,status,count\nA,10,F,0\n"):
            with self.assertRaises(InputError) as cm:
                self.read(text)
            self.assertEqual(cm.exception.findings[0].id, "WB002")


class RanksTest(unittest.TestCase):
    def test_complete_data(self):
        r = recs(*[(t, "F") for t in (5, 1, 3, 2, 4)])
        self.assertEqual([round(j, 12) for _, j in adjusted_ranks(r)], [1, 2, 3, 4, 5])

    def test_johnson_example(self):
        self.assertEqual([j for _, j in adjusted_ranks(JOHNSON)], [1.0, 2.25, 4.125])
        f = [x for _, x in median_ranks(JOHNSON)]
        for got, want in zip(f, (0.12963, 0.36111, 0.70833)):
            self.assertAlmostEqual(got, want, places=5)

    def test_tie_order_failure_first(self):
        r = recs((200, "S"), (200, "F"), (100, "F"))
        self.assertEqual([x.failed for x in r], [True, True, False])
        # The failure at 200 comes before the suspension, so its rank is not adjusted.
        self.assertEqual([j for _, j in adjusted_ranks(r)], [1.0, 2.0])

    def test_suspensions_after_last_failure(self):
        r = recs((100, "F"), (200, "F"), (300, "S"), (400, "S"))
        self.assertEqual([j for _, j in adjusted_ranks(r)], [1.0, 2.0])
        self.assertAlmostEqual(median_ranks(r)[1][1], 1.7 / 4.4)

    def test_bernard(self):
        self.assertAlmostEqual(bernard(1, 10), 0.7 / 10.4)
        self.assertAlmostEqual(bernard(5, 5), 4.7 / 5.4)


if __name__ == "__main__":
    unittest.main()
