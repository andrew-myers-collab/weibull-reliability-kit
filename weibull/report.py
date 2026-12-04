"""Run the fits, collect findings, and format text or JSON output."""
import json
import math

from .data import Finding, check_fit_possible
from .life import life_values
from .mle import fit_mle
from .mrr import fit_mrr

METHOD_NAMES = {"mrr": "mrr (rank regression on {axis})", "mle": "mle (maximum likelihood)"}


def analyze(records, method="both", regress="x"):
    """Return (fits, findings). fits maps 'mrr'/'mle' to a parameter dict."""
    fits, findings = {}, []
    stop = check_fit_possible(records)
    if stop:
        return fits, [stop]
    if method in ("mrr", "both"):
        fits["mrr"] = fit_mrr(records, regress)
    if method in ("mle", "both"):
        mle = fit_mle(records)
        if mle is None:
            findings.append(Finding("WB004", "warning", "MLE has no root in beta [0.01, 100]; MLE skipped"))
        else:
            fits["mle"] = mle
    failures = sum(r.failed for r in records)
    if failures < 6:
        findings.append(Finding("WB010", "warning", f"small sample; estimates are uncertain ({failures} failures)"))
    if "mrr" in fits and fits["mrr"]["r2"] < 0.90:
        findings.append(Finding("WB011", "warning",
                                f"poor straight-line fit (r^2 {fits['mrr']['r2']:.4f}); "
                                "check for mixed modes or a location parameter"))
    if "mrr" in fits and "mle" in fits:
        bm, bl = fits["mrr"]["beta"], fits["mle"]["beta"]
        if abs(bm - bl) > 0.2 * bl:
            findings.append(Finding("WB012", "info",
                                    f"beta from MRR ({bm:.3f}) and MLE ({bl:.3f}) differ by more than 20 %"))
    last_fail = max(r.time for r in records if r.failed)
    late = sum(1 for r in records if not r.failed and r.time > last_fail)
    if late > len(records) / 2:
        findings.append(Finding("WB013", "info",
                                f"heavy right censoring ({late} of {len(records)} units suspended after the "
                                "last failure); MLE is usually preferred"))
    for name, fit in fits.items():
        b = fit["beta"]
        if 0.9 <= b <= 1.1:
            text = "near-random failures"
        elif b < 1:
            text = "early life failures"
        elif b > 4:
            text = "rapid wear-out"
        else:
            continue
        findings.append(Finding("WB014", "info", f"{name} beta {b:.3f}: {text}"))
    return fits, findings


def sig(v, n=4):
    """Format v to n significant places without exponent notation."""
    if v == 0 or not math.isfinite(v):
        return f"{v:g}"
    d = n - 1 - math.floor(math.log10(abs(v)))
    return f"{round(v, d):.{max(d, 0)}f}"


def num(v):
    """Short label for a time or percent value (1000, 2.5)."""
    return f"{v:g}"


def summary(records):
    failures = sum(r.failed for r in records)
    return {"n": len(records), "failures": failures, "suspensions": len(records) - failures}


def method_block(name, fit, at, bs, unit):
    axis = "X" if fit.get("regress", "x") == "x" else "Y"
    lines = [f"method: {METHOD_NAMES[name].format(axis=axis)}"]
    lines += param_lines(fit, at, bs, unit, name)
    return lines


def param_lines(fit, at, bs, unit, name=None):
    beta, eta = fit["beta"], fit["eta"]
    v = life_values(beta, eta, at, bs)
    lines = [f"beta {beta:.3f}", f"eta {sig(eta)} {unit}"]
    if name == "mrr":
        lines.append(f"r^2 {fit['r2']:.4f}")
    elif name == "mle":
        lines.append(f"log-likelihood {fit['log_likelihood']:.2f}")
    lines.append(f"mean life (MTTF) {sig(v['mean_life'])} {unit}")
    lines += [f"B{num(p)} {sig(x)} {unit}" for p, x in v["b_life"].items()]
    for t in at:
        lines.append(f"R({num(t)} {unit}) {v['reliability'][t]:.4f}")
        lines.append(f"h({num(t)} {unit}) {sig(v['hazard'][t])} per {unit}")
    return lines


def finding_lines(findings):
    if not findings:
        return ["findings: none"]
    return ["findings:"] + [f"{f.id} {f.level}: {f.message}" for f in findings]


def text_report(records, fits, findings, at, bs, unit):
    out = []
    for name in ("mrr", "mle"):
        if name in fits:
            out += method_block(name, fits[name], at, bs, unit) + [""]
    out += finding_lines(findings)
    if records is not None:
        s = summary(records)
        out.append(f"data: n={s['n']}, failures={s['failures']}, suspensions={s['suspensions']}")
    return "\n".join(out)


def r6(v):
    """Round a float to 6 significant places."""
    return float(f"{v:.6g}")


def fit_json(fit, at, bs):
    v = life_values(fit["beta"], fit["eta"], at, bs)
    obj = {k: (r6(x) if isinstance(x, float) else x) for k, x in fit.items()}
    obj["mean_life"] = r6(v["mean_life"])
    obj["b_life"] = {num(p): r6(x) for p, x in v["b_life"].items()}
    obj["reliability"] = {num(t): r6(x) for t, x in v["reliability"].items()}
    obj["hazard"] = {num(t): r6(x) for t, x in v["hazard"].items()}
    return obj


def json_report(records, fits, findings, at, bs, unit):
    data = None if records is None else dict(summary(records), unit=unit)
    doc = {
        "data": data,
        "fits": {name: fit_json(fit, at, bs) for name, fit in fits.items()},
        "findings": [f._asdict() for f in findings],
    }
    return json.dumps(doc, sort_keys=True, indent=2)
