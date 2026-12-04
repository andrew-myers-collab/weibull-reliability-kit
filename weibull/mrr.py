"""Median rank regression (rank regression on X or on Y)."""
import math

from .ranks import median_ranks


def fit_mrr(records, regress="x"):
    """Fit beta and eta from failure points. Raise ValueError if not possible."""
    pts = median_ranks(records)
    if len(pts) < 2 or len({t for t, _ in pts}) < 2:
        raise ValueError("need at least 2 failures at 2 different times")
    xs = [math.log(t) for t, _ in pts]
    ys = [math.log(-math.log(1 - f)) for _, f in pts]
    n = len(xs)
    xm, ym = sum(xs) / n, sum(ys) / n
    sxx = sum((x - xm) ** 2 for x in xs)
    syy = sum((y - ym) ** 2 for y in ys)
    sxy = sum((x - xm) * (y - ym) for x, y in zip(xs, ys))
    if regress == "x":
        b = sxy / syy
        a = xm - b * ym
        beta, eta = 1 / b, math.exp(a)
    elif regress == "y":
        d = sxy / sxx
        c = ym - d * xm
        beta, eta = d, math.exp(-c / d)
    else:
        raise ValueError("regress must be x or y")
    return {"beta": beta, "eta": eta, "r2": sxy * sxy / (sxx * syy), "regress": regress}
