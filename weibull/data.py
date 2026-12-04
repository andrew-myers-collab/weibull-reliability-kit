"""Read life data (failures and suspensions) from a CSV file."""
import csv
import math
from collections import namedtuple

Record = namedtuple("Record", "time failed")
Finding = namedtuple("Finding", "id level message")

REQUIRED = ("unit_id", "time", "status")


class InputError(Exception):
    """Carry the error findings that stop a fit."""

    def __init__(self, findings):
        super().__init__("; ".join(f"{f.id} {f.message}" for f in findings))
        self.findings = findings


def sort_records(records):
    # Sort by time; at equal time, failures come before suspensions.
    return sorted(records, key=lambda r: (r.time, not r.failed))


def read_csv(path):
    """Return sorted, expanded records or raise InputError."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            rows = list(csv.reader(fh))
    except OSError as exc:
        raise InputError([Finding("WB001", "error", f"cannot read file: {exc.strerror}")])
    if not rows:
        raise InputError([Finding("WB001", "error", "file is empty")])
    header = [h.strip().lower() for h in rows[0]]
    missing = [c for c in REQUIRED if c not in header]
    if missing:
        raise InputError([Finding("WB001", "error", "missing column(s): " + ", ".join(missing))])
    col = {name: header.index(name) for name in header}
    errors, records = [], []
    for line, row in enumerate(rows[1:], start=2):
        if not any(cell.strip() for cell in row):
            continue
        cell = lambda name: row[col[name]].strip() if name in col and col[name] < len(row) else ""
        try:
            time = float(cell("time"))
            if not math.isfinite(time):
                raise ValueError
        except ValueError:
            errors.append(Finding("WB001", "error", f"line {line}: bad time {cell('time')!r}"))
            continue
        status = cell("status").upper()
        if status not in ("F", "S"):
            errors.append(Finding("WB001", "error", f"line {line}: status {cell('status')!r} is not F or S"))
            continue
        try:
            count = int(cell("count")) if cell("count") else 1
        except ValueError:
            errors.append(Finding("WB001", "error", f"line {line}: bad count {cell('count')!r}"))
            continue
        if time <= 0:
            errors.append(Finding("WB002", "error", f"line {line}: time must be > 0"))
            continue
        if count < 1:
            errors.append(Finding("WB002", "error", f"line {line}: count must be >= 1"))
            continue
        records.extend([Record(time, status == "F")] * count)
    if errors:
        raise InputError(errors)
    return sort_records(records)


def check_fit_possible(records):
    """Return a WB003 finding if no fit is possible, else None."""
    times = {r.time for r in records if r.failed}
    failures = sum(r.failed for r in records)
    if failures < 2:
        return Finding("WB003", "error", f"fewer than 2 failures ({failures}); no fit")
    if len(times) < 2:
        return Finding("WB003", "error", "all failures at one time; no fit")
    return None
