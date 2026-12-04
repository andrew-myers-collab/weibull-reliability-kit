"""Weibull probability plot as a static SVG (no script, same bytes every run)."""
import math
from xml.sax.saxutils import escape

from .ranks import median_ranks

W, H, M = 640, 480, 60
F_TICKS = (1, 2, 5, 10, 20, 30, 50, 63.2, 80, 90, 95, 99)
COLORS = {"mrr": "#1f5fa8", "mle": "#c0392b"}
LABELS = {"mrr": "MRR", "mle": "MLE"}


def wy(f):
    """Weibull plot ordinate for unreliability f (0..1)."""
    return math.log(-math.log(1 - f))


def plot(records, fits, title="Weibull probability plot", unit="h"):
    """Return the SVG text for the records and the fits."""
    times = [r.time for r in records]
    pts = median_ranks(records)
    d0 = math.floor(math.log10(min(times)))
    d1 = math.ceil(math.log10(max(times)))
    if d1 <= d0:
        d1 = d0 + 1
    ys = [wy(f) for _, f in pts]
    y0, y1 = min([wy(0.005)] + ys), max([wy(0.995)] + ys)

    def px(t):
        return M + (math.log10(t) - d0) / (d1 - d0) * (W - 2 * M)

    def py(y):
        return H - M - (y - y0) / (y1 - y0) * (H - 2 * M)

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         'font-family="sans-serif" font-size="11">',
         f'<rect x="0" y="0" width="{W}" height="{H}" fill="#ffffff"/>',
         f'<defs><clipPath id="area"><rect x="{M:.2f}" y="{M:.2f}" width="{W - 2 * M:.2f}" height="{H - 2 * M:.2f}"/>'
         '</clipPath></defs>',
         f'<text x="{W / 2:.2f}" y="{M / 2:.2f}" text-anchor="middle" font-size="14">{escape(title)}</text>']
    # Time grid: 1, 2, 5 per decade.
    for d in range(d0, d1 + 1):
        for k in (1, 2, 5):
            t = k * 10.0 ** d
            if math.log10(t) > d1 + 1e-9:
                continue
            x = px(t)
            o.append(f'<line x1="{x:.2f}" y1="{M:.2f}" x2="{x:.2f}" y2="{H - M:.2f}" stroke="#dddddd"/>')
            o.append(f'<text x="{x:.2f}" y="{H - M + 16:.2f}" text-anchor="middle">{t:g}</text>')
    # Unreliability grid.
    for f in F_TICKS:
        y = py(wy(f / 100))
        o.append(f'<line x1="{M:.2f}" y1="{y:.2f}" x2="{W - M:.2f}" y2="{y:.2f}" stroke="#dddddd"/>')
        o.append(f'<text x="{M - 6:.2f}" y="{y + 4:.2f}" text-anchor="end">{f:g}</text>')
    o.append(f'<rect x="{M:.2f}" y="{M:.2f}" width="{W - 2 * M:.2f}" height="{H - 2 * M:.2f}" fill="none" stroke="#333333"/>')
    o.append(f'<text x="{W / 2:.2f}" y="{H - 20:.2f}" text-anchor="middle">{escape("Time (" + unit + ")")}</text>')
    o.append(f'<text x="16.00" y="{H / 2:.2f}" text-anchor="middle" '
             f'transform="rotate(-90 16.00 {H / 2:.2f})">Unreliability F (%)</text>')
    # Fit lines from F = 0.5 % to 99.5 %.
    for name, fit in fits.items():
        b, e = fit["beta"], fit["eta"]
        ta, tb = e * (-math.log(0.995)) ** (1 / b), e * (-math.log(0.005)) ** (1 / b)
        o.append(f'<line x1="{px(ta):.2f}" y1="{py(wy(0.005)):.2f}" x2="{px(tb):.2f}" y2="{py(wy(0.995)):.2f}" '
                 f'stroke="{COLORS[name]}" stroke-width="1.5" clip-path="url(#area)"/>')
    # Failures as circles, suspensions as ticks on the x axis.
    for t, f in pts:
        o.append(f'<circle cx="{px(t):.2f}" cy="{py(wy(f)):.2f}" r="3.00" fill="none" stroke="#000000"/>')
    for r in records:
        if not r.failed:
            x = px(r.time)
            o.append(f'<line x1="{x:.2f}" y1="{H - M:.2f}" x2="{x:.2f}" y2="{H - M - 8:.2f}" stroke="#555555"/>')
    # Legend.
    ly = M + 14
    for name, fit in fits.items():
        o.append(f'<line x1="{M + 10:.2f}" y1="{ly - 4:.2f}" x2="{M + 30:.2f}" y2="{ly - 4:.2f}" '
                 f'stroke="{COLORS[name]}" stroke-width="1.5"/>')
        label = f"{LABELS[name]}: beta {fit['beta']:.2f}, eta {fit['eta']:.2f} {unit}"
        o.append(f'<text x="{M + 36:.2f}" y="{ly:.2f}">{escape(label)}</text>')
        ly += 16
    o.append("</svg>")
    return "\n".join(o) + "\n"


def write_plot(path, records, fits, title, unit="h"):
    text = plot(records, fits, title, unit)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
