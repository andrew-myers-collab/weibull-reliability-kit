"""Maximum likelihood fit for right-censored data (profile equation in beta)."""
import math

LO, HI = 0.01, 100.0


def profile_g(beta, records):
    """Profile equation g(beta); the MLE is its root. Powers use t / t_max."""
    tmax = max(r.time for r in records)
    lf = [math.log(r.time) for r in records if r.failed]
    w = [(r.time / tmax) ** beta for r in records]
    sw = sum(w)
    swl = sum(wi * math.log(r.time) for wi, r in zip(w, records))
    return swl / sw - 1 / beta - sum(lf) / len(lf)


def log_likelihood(beta, eta, records):
    total = 0.0
    for r in records:
        z = (r.time / eta) ** beta
        if r.failed:
            total += math.log(beta) - beta * math.log(eta) + (beta - 1) * math.log(r.time) - z
        else:
            total -= z
    return total


def fit_mle(records):
    """Return the MLE fit, or None when g has no root in [0.01, 100]."""
    r = sum(rec.failed for rec in records)
    if r < 1:
        return None
    lo, hi = LO, HI
    if not (profile_g(lo, records) < 0 < profile_g(hi, records)):
        return None
    # g increases with beta, so bisection keeps the sign change.
    for _ in range(500):
        if hi - lo < 1e-12 * hi:
            break
        mid = (lo + hi) / 2
        if profile_g(mid, records) < 0:
            lo = mid
        else:
            hi = mid
    beta = (lo + hi) / 2
    tmax = max(rec.time for rec in records)
    s = sum((rec.time / tmax) ** beta for rec in records)
    eta = tmax * (s / r) ** (1 / beta)
    return {"beta": beta, "eta": eta, "log_likelihood": log_likelihood(beta, eta, records)}
