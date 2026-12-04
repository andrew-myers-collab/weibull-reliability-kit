"""Johnson adjusted ranks and Bernard median ranks."""


def adjusted_ranks(records):
    """Return (time, adjusted rank) for each failure. Records must be sorted."""
    n = len(records)
    j, out = 0.0, []
    for i, rec in enumerate(records, start=1):
        if rec.failed:
            reverse = n - i + 1
            j += (n + 1 - j) / (1 + reverse)
            out.append((rec.time, j))
    return out


def bernard(j, n):
    """Bernard approximation of the median rank."""
    return (j - 0.3) / (n + 0.4)


def median_ranks(records):
    """Return (time, F) for each failure."""
    n = len(records)
    return [(t, bernard(j, n)) for t, j in adjusted_ranks(records)]
