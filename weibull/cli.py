"""Command line: fit, plot, calc."""
import argparse
import json
import os
import sys

from .data import InputError, read_csv
from .life import life_values
from .report import analyze, finding_lines, json_report, num, param_lines, r6, text_report
from .svg import write_plot


def build_parser():
    p = argparse.ArgumentParser(prog="weibull", description="Two-parameter Weibull fit for life data.")
    sub = p.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("fit", help="fit a CSV file with MRR and/or MLE")
    f.add_argument("file")
    f.add_argument("--method", choices=("mrr", "mle", "both"), default="both")
    f.add_argument("--regress", choices=("x", "y"), default="x")
    f.add_argument("--at", type=float, action="append", default=[])
    f.add_argument("--b", type=float, action="append", default=None)
    f.add_argument("--unit", default="h")
    f.add_argument("--format", choices=("text", "json"), default="text")
    f.add_argument("--svg")

    pl = sub.add_parser("plot", help="write the probability plot only")
    pl.add_argument("file")
    pl.add_argument("--out", required=True)
    pl.add_argument("--method", choices=("mrr", "mle", "both"), default="both")
    pl.add_argument("--regress", choices=("x", "y"), default="x")
    pl.add_argument("--unit", default="h")

    c = sub.add_parser("calc", help="life values for given beta and eta")
    c.add_argument("--beta", type=float, required=True)
    c.add_argument("--eta", type=float, required=True)
    c.add_argument("--at", type=float, action="append", default=[])
    c.add_argument("--b", type=float, action="append", default=None)
    c.add_argument("--unit", default="h")
    c.add_argument("--format", choices=("text", "json"), default="text")
    return p


def write_svg(path, records, fits, src, unit):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    write_plot(path, records, fits, "Weibull probability plot: " + os.path.basename(src), unit)


def run_fit(a):
    bs = a.b or [10.0]
    try:
        records = read_csv(a.file)
    except InputError as exc:
        records, fits, findings = None, {}, exc.findings
    else:
        fits, findings = analyze(records, a.method, a.regress)
    if a.format == "json":
        print(json_report(records, fits, findings, a.at, bs, a.unit))
    else:
        print(text_report(records, fits, findings, a.at, bs, a.unit))
    if not fits:
        return 2
    if a.svg:
        write_svg(a.svg, records, fits, a.file, a.unit)
        if a.format == "text":
            print(f"plot written: {a.svg}")
    return 0


def run_plot(a):
    try:
        records = read_csv(a.file)
    except InputError as exc:
        print("\n".join(finding_lines(exc.findings)), file=sys.stderr)
        return 2
    fits, findings = analyze(records, a.method, a.regress)
    if not fits:
        print("\n".join(finding_lines(findings)), file=sys.stderr)
        return 2
    write_svg(a.out, records, fits, a.file, a.unit)
    print(f"plot written: {a.out}")
    return 0


def run_calc(a):
    bs = a.b or [10.0]
    if a.beta <= 0 or a.eta <= 0:
        print("WB002 error: beta and eta must be > 0", file=sys.stderr)
        return 2
    if a.format == "json":
        v = life_values(a.beta, a.eta, a.at, bs)
        doc = {"beta": a.beta, "eta": a.eta, "unit": a.unit, "mean_life": r6(v["mean_life"]),
               "b_life": {num(p): r6(x) for p, x in v["b_life"].items()},
               "reliability": {num(t): r6(x) for t, x in v["reliability"].items()},
               "hazard": {num(t): r6(x) for t, x in v["hazard"].items()}}
        print(json.dumps(doc, sort_keys=True, indent=2))
    else:
        print("\n".join(param_lines({"beta": a.beta, "eta": a.eta}, a.at, bs, a.unit)))
    return 0


def main(argv=None):
    a = build_parser().parse_args(argv)
    return {"fit": run_fit, "plot": run_plot, "calc": run_calc}[a.cmd](a)
