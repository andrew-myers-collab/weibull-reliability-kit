import os
import tempfile

from weibull.data import Record, sort_records

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.join(ROOT, "samples")


def sample(name):
    return os.path.join(SAMPLES, name)


def recs(*pairs):
    """Build sorted records from (time, 'F' or 'S') pairs."""
    return sort_records([Record(float(t), s == "F") for t, s in pairs])


# Johnson example: failures 100, 200, 300; suspensions 150, 250.
JOHNSON = recs((100, "F"), (150, "S"), (200, "F"), (250, "S"), (300, "F"))
TINY = recs(*[(t, "F") for t in (100, 200, 300, 400, 500)])


def write_tmp(text):
    fd, path = tempfile.mkstemp(suffix=".csv")
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    return path
