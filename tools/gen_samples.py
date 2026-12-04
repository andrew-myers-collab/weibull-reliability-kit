"""Write the synthetic sample files in samples/ (deterministic)."""
import csv
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "samples")


def write(name, rows):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["unit_id", "time", "status", "count"])
        w.writerows(rows)


def strat(rng, n, eta, beta):
    """Draw n Weibull lives, one per equal-probability stratum (less spread than plain draws)."""
    return [eta * (-math.log(1 - (i + rng.random()) / n)) ** (1 / beta) for i in range(n)]


def main():
    rng = random.Random(74)
    os.makedirs(OUT, exist_ok=True)

    # exact.csv: times on the beta 2, eta 1000 line at Bernard ranks.
    n = 10
    rows = []
    for i in range(1, n + 1):
        f = (i - 0.3) / (n + 0.4)
        rows.append([f"DEMO-E{i:02d}", f"{1000 * (-math.log(1 - f)) ** 0.5:.4f}", "F", ""])
    write("exact.csv", rows)

    # bearings.csv: 20 units, beta 2.5, eta 5000 h, test stopped at 4000 h.
    lives = sorted(strat(rng, 20, 5000, 2.5))
    rows = [[f"DEMO-B{i:02d}", f"{t:.1f}", "F", ""] for i, t in enumerate(lives, 1) if t <= 4000]
    left = sum(t > 4000 for t in lives)
    if left:
        rows.append([f"DEMO-B{len(rows) + 1:02d}", "4000", "S", str(left)])
    write("bearings.csv", rows)

    # fan_field.csv: 30 units, beta 0.8, eta 20000 h, random removal times.
    rows = []
    for i, life in enumerate(strat(rng, 30, 20000, 0.8), 1):
        stop = rng.uniform(2000, 40000)
        t, s = (life, "F") if life <= stop else (stop, "S")
        rows.append([f"DEMO-FAN{i:02d}", f"{t:.1f}", s, ""])
    write("fan_field.csv", rows)

    write("tiny.csv", [[f"DEMO-T{i}", str(100 * i), "F", ""] for i in range(1, 6)])

    # mixed_mode.csv: early failures plus wear-out failures.
    lives = strat(rng, 10, 50, 0.6) + strat(rng, 10, 10000, 6.0)
    write("mixed_mode.csv", [[f"DEMO-M{i:02d}", f"{t:.1f}", "F", ""] for i, t in enumerate(lives, 1)])

    write("bad.csv", [["DEMO-X01", "100", "F", ""], ["DEMO-X02", "0", "F", ""],
                      ["DEMO-X03", "250", "X", ""], ["DEMO-X04", "300", "S", ""]])


if __name__ == "__main__":
    main()
