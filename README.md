# weibull-reliability-kit

[![ci](https://github.com/andrew-myers-collab/weibull-reliability-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/andrew-myers-collab/weibull-reliability-kit/actions/workflows/ci.yml)

## Problem

Life data from tests or from the field mixes failed units with units that are still running (suspensions). A fit that ignores the suspensions, or uses the wrong ranks, gives a life estimate that is too low. This tool fits a two-parameter Weibull distribution to failure and suspension data with median rank regression (MRR) and with maximum likelihood (MLE). It prints the shape and scale, mean life, B-life, reliability and hazard at given times, data warnings, and an SVG Weibull probability plot. It uses the Python standard library only.

## Quick start

Python 3.12 or later. No install step.

```
python -m weibull fit samples/bearings.csv --at 2000 --b 10 --svg out/bearings.svg
python -m weibull plot samples/fan_field.csv --out out/fan.svg
python -m weibull calc --beta 2 --eta 1000 --at 500 --b 10
python -m unittest discover -s tests -t .
```

Commands:

- `fit FILE.csv [--method mrr|mle|both] [--regress x|y] [--at T ...] [--b P ...] [--unit TEXT] [--format text|json] [--svg OUT.svg]`. Defaults: `both`, `x`, `--b 10`, `--unit h`. `--at` and `--b` repeat.
- `plot FILE.csv --out OUT.svg [--method mrr|mle|both] [--regress x|y]` writes the plot only.
- `calc --beta B --eta E [--at T ...] [--b P ...]` prints the life values for given parameters.

Exit codes: 0 = fit done (warnings allowed); 2 = input error or no fit possible.

## Input format

CSV with a header row. Columns: `unit_id` (text), `time` (number > 0, any unit), `status` (`F` = failure, `S` = suspension, any case), optional `count` (integer >= 1, default 1). A row with count k stands for k units with the same time and status.

```
unit_id,time,status,count
DEMO-U01,100,F,
DEMO-U02,150,S,
DEMO-U03,200,F,2
```

The tool sorts the units by time. At equal time, failures come before suspensions.

## Methods

**Johnson adjusted ranks.** N is the number of all units. For the unit at sorted position i (1-based), the reverse rank is N - i + 1. For each failure, the adjusted rank is

    j = j_prev + (N + 1 - j_prev) / (1 + reverse rank),   j_prev = 0 at the start

Suspensions change only the positions; they get no rank.

**Bernard median rank.** F = (j - 0.3) / (N + 0.4).

**Rank regression.** Each failure gives a point x = ln(t), y = ln(-ln(1 - F)). With Sxx, Syy, Sxy the centered sums of squares and products:

- Regression on X (default): x = a + b y, with b = Sxy / Syy. Then beta = 1 / b and eta = exp(a).
- Regression on Y: y = c + d x, with d = Sxy / Sxx. Then beta = d and eta = exp(-c / d).
- r^2 = Sxy^2 / (Sxx Syy). The fit needs at least 2 failures at 2 different times.

**Maximum likelihood (right-censored).** The MLE of beta is the root of the profile equation

    g(beta) = sum_all(t^beta ln t) / sum_all(t^beta) - 1/beta - (1/r) sum_fail(ln t) = 0

where r is the number of failures. g increases with beta. The tool solves g = 0 by bisection on [0.01, 100] until the interval is less than 1e-12 relative. Then

    eta   = (sum_all(t^beta) / r)^(1/beta)
    log L = sum_fail[ln beta - beta ln eta + (beta - 1) ln t - (t/eta)^beta] - sum_susp[(t/eta)^beta]

**Life values.**

- Reliability R(t) = exp(-(t/eta)^beta); unreliability F(t) = 1 - R(t).
- Hazard h(t) = (beta/eta) (t/eta)^(beta - 1).
- B-life for p %: B_p = eta (-ln(1 - p/100))^(1/beta).
- Mean life (MTTF) = eta Gamma(1 + 1/beta).

The mean life is the mean time to failure. It equals MTBF only for a non-repairable item, or when each failure is followed by a renewal (as-good-as-new repair).

## Which method when

- MRR on X is the usual choice for small complete samples (about 20 failures or fewer), and it gives a straight-line plot that engineers can check by eye (Abernethy, The New Weibull Handbook, 5th ed.).
- MLE uses the suspension times directly. It is usually preferred when there is heavy right censoring or a large sample (Abernethy; NIST/SEMATECH e-Handbook 8.4.1.3). For small samples, the MLE of beta has a bias to high values.
- IEC 61649:2008 (Edition 2.0) describes both methods and their terms.
- A large difference between the two betas (WB012) tells you to look at the data and the plot again.

## Findings

| ID | Level | Condition |
|----|-------|-----------|
| WB001 | error | File or column missing, bad number, status not F or S |
| WB002 | error | Time <= 0 or count < 1 |
| WB003 | error | Fewer than 2 failures, or all failures at one time (no fit) |
| WB004 | warning | MLE has no root in [0.01, 100]; MLE skipped, MRR may still run |
| WB010 | warning | Fewer than 6 failures: small sample; estimates are uncertain |
| WB011 | warning | MRR r^2 < 0.90: poor straight-line fit; check for mixed modes or a location parameter |
| WB012 | info | MRR beta and MLE beta differ by more than 20 % of the MLE value |
| WB013 | info | More than half of the units are suspensions above the last failure time (heavy right censoring; MLE is usually preferred) |
| WB014 | info | Per fit: beta between 0.9 and 1.1 (near-random), else beta < 1 (early life failures), or beta > 4 (rapid wear-out) |

## Sample output and plot

Real output of the demo command `python -m weibull fit samples/bearings.csv --at 2000 --b 10 --svg out/bearings.svg`:

```
method: mrr (rank regression on X)
beta 2.585
eta 4839 h
r^2 0.9760
mean life (MTTF) 4297 h
B10 2026 h
R(2000 h) 0.9032
h(2000 h) 0.0001317 per h

method: mle (maximum likelihood)
beta 2.771
eta 4811 h
log-likelihood -85.68
mean life (MTTF) 4282 h
B10 2136 h
R(2000 h) 0.9159
h(2000 h) 0.0001217 per h

findings:
WB013 info: heavy right censoring (11 of 20 units suspended after the last failure); MLE is usually preferred
data: n=20, failures=9, suspensions=11
plot written: out/bearings.svg
```

![Weibull probability plot of bearings.csv](docs/bearings.svg)

`docs/bearings.svg` is the file that the demo writes to `out/bearings.svg`. CI uploads `out/` as the `samples` artifact on Linux.

`--format json` gives the same values with sorted keys and 6 significant places:
`{"data": {...}, "fits": {"mrr": {"beta", "eta", "r2", "regress", "mean_life", "b_life", "reliability", "hazard"}, "mle": {... "log_likelihood" ...}}, "findings": [...]}`.

## Sample files and expected values

`tools/gen_samples.py` writes `samples/` with `random.Random(74)`. CI runs it again and checks that `samples/` does not change. The random samples use one draw per equal-probability stratum, which keeps a 20-unit or 30-unit sample close to its parent distribution.

| File | Content | MRR beta / eta | MLE beta / eta | Findings |
|------|---------|----------------|----------------|----------|
| exact.csv | 10 failures on the beta 2, eta 1000 line | 2.000 / 1000.000 | 2.311 / 988.151 | none |
| tiny.csv | failures 100, 200, 300, 400, 500 | 1.641 / 351.363 | 2.294 / 339.429 | WB010, WB012 |
| bearings.csv | 20 units, beta 2.5, eta 5000 h, test stopped at 4000 h | 2.585 / 4838.896 | 2.771 / 4810.851 | WB013 |
| fan_field.csv | 30 units, beta 0.8, eta 20000 h, random removals | 0.733 / 22302.517 | 0.776 / 22296.283 | WB014 (x2) |
| mixed_mode.csv | early-life population plus wear-out population | 0.369 / 1976.592 | 0.397 / 2132.388 | WB011, WB014 (x2) |
| bad.csv | one row with time 0, one row with status X | - | - | WB002, WB001 (exit 2) |

## Worked check values

The tests check these values (`tests/`):

- Johnson example (100 F, 150 S, 200 F, 250 S, 300 F): j = 1.0, 2.25, 4.125; F = 0.12963, 0.36111, 0.70833. RRX beta 1.9782, eta 280.13. MLE beta 3.0320, eta 263.56.
- tiny.csv: RRX beta 1.6409, eta 351.36, r^2 0.98978. RRY beta 1.6242, eta 352.45. MLE beta 2.2938, eta 339.43.
- exact.csv: MRR gives beta 2.000 and eta 1000 within 1e-3 relative, r^2 > 0.99999.
- beta 2, eta 1000: R(500) = 0.778801, B10 = 324.59, mean life = 886.23.
- MLE: g(beta_hat) within 1e-8 of 0; times near 1e9 do not overflow.

## Design notes

- No scipy or numpy. The profile equation has one unknown and g increases with beta, so bisection is short, safe, and needs no derivative. `math.gamma` gives the mean life.
- Overflow guard: inside the powers the tool uses t / t_max, so every term is at most 1. The scale factor cancels in the ratio of g and comes back in eta as t_max (sum (t/t_max)^beta / r)^(1/beta).
- Tie order: at equal time, failures come before suspensions. A suspension at the same time as a failure was known to survive to that time, so it must not change the rank of that failure.
- The SVG has no script and fixed number formats (`%.2f`), so two runs give the same bytes.
- Text output: shape to 3 decimals, times to 4 significant places, probabilities to 4 decimals.

## Limits

- Two-parameter Weibull only. No three-parameter fit (location t0).
- No confidence bounds yet (Fisher matrix, likelihood ratio, beta-binomial).
- Bernard approximation only; no exact (beta) median ranks.
- Right-censored data only. No interval, left, or grouped-interval censored data.
- No other distributions (lognormal, exponential, normal) and no distribution comparison.
- No mixed failure modes or mixture fits, no Weibayes, no reliability growth (Crow-AMSAA), no repairable-system analysis, no warranty (Nevada) data, no test planning.

## References

- IEC 61649:2008, Weibull analysis, Edition 2.0.
- Abernethy, R. B., The New Weibull Handbook, 5th edition, 2006.
- NIST/SEMATECH e-Handbook of Statistical Methods, sections 8.1.6.2 and 8.4.1.3.
- W3C Scalable Vector Graphics (SVG) 1.1 (Second Edition), 2011.

All data is synthetic. The tool fits the model; an engineer judges if the model fits the physics.

MIT License. See `LICENSE`.
