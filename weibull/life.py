"""Life values of a two-parameter Weibull distribution."""
import math


def reliability(t, beta, eta):
    return math.exp(-((t / eta) ** beta))


def unreliability(t, beta, eta):
    return 1 - reliability(t, beta, eta)


def hazard(t, beta, eta):
    return (beta / eta) * (t / eta) ** (beta - 1)


def b_life(p, beta, eta):
    """Time by which p percent of units fail."""
    return eta * (-math.log(1 - p / 100)) ** (1 / beta)


def mean_life(beta, eta):
    """Mean life (MTTF) = eta * Gamma(1 + 1/beta)."""
    return eta * math.gamma(1 + 1 / beta)


def life_values(beta, eta, at, bs):
    """Return a dict of mean life, B-lives, reliability and hazard."""
    return {
        "mean_life": mean_life(beta, eta),
        "b_life": {p: b_life(p, beta, eta) for p in bs},
        "reliability": {t: reliability(t, beta, eta) for t in at},
        "hazard": {t: hazard(t, beta, eta) for t in at},
    }
