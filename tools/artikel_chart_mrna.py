"""Kursvergleich Moderna, Pfizer, BioNTech (vier Wochen, Start = 100) fuer den mRNA-Artikel vom 29.12.2026.
Stil wie tools/artikel_charts_banken.py (Hub-Gruen, Blau als Zweitfarbe, Seitenlogo mit Schriftzug, Firmenlogos am Item).
Kursdaten: Tagesschlusskurse in US-Dollar (JSON {SYM: {datum: kurs}}), Aufruf: python3 tools/artikel_chart_mrna.py <kurse.json>"""
import sys, os, json, importlib.util, datetime as dt
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.argv_backup = sys.argv
spec = importlib.util.spec_from_file_location("b", os.path.join(os.path.dirname(__file__), "artikel_charts_banken.py"))
# Helfer aus der Bankenvorlage nutzen, ohne deren Charts neu zu zeichnen
src = open(spec.origin, encoding="utf-8").read().split("# 1) Investmentbanking")[0]
ns = {"__file__": spec.origin}; exec(compile(src, spec.origin, "exec"), ns)
T, GR, G, BL, GT, ROOT, OUT = (ns[k] for k in ("T", "GR", "G", "BL", "GT", "ROOT", "OUT"))
logo, fertig, base, de = ns["logo"], ns["fertig"], ns["base"], ns["de"]
S = json.load(open(sys.argv[1]))
start, ende = "2026-12-01", "2026-12-29"
HEUTE = {"MRNA": 251.15, "PFE": 26.65, "BNTX": 82.00}  # 29.12.2026, 12:35 Uhr New York (Kurse von Divi)
for k, v in HEUTE.items(): S[k][ende] = v
reihen = [("Moderna", "mrna", "MRNA", "#2e7d4f", "#2e7d4f"), ("Pfizer", "pfe", "PFE", BL, BL), ("BioNTech", "bntx", "BNTX", "#6a7783", "#6a7783")]
fig, ax = base("mRNA-Aktien im Dezember", "Kurs in US-Dollar, 1. Dezember 2026 = 100", "Quelle: Aktien-Hub, Kursdaten (aggregiert). Tagesschlusskurse, letzter Punkt: Kurs vom 29. Dezember 2026, 18:35 Uhr deutscher Zeit.", left=.07, bot=.12)
ends = []
for name, k, sym, col, _ in reihen:
    d = {a: b for a, b in S[sym].items() if start <= a <= ende}
    ds = sorted(d); x = [dt.date.fromisoformat(a) for a in ds]; y = [d[a] / d[ds[0]] * 100 for a in ds]
    import numpy as np
    from scipy.interpolate import PchipInterpolator
    import matplotlib.dates as mdd; xn = mdd.date2num(x); xs = np.linspace(xn[0], xn[-1], 400)
    ys = PchipInterpolator(xn, y)(xs); xd = mdd.num2date(xs)
    ax.plot(xd, ys, color=col, lw=3.4 if sym == "MRNA" else 2.6, solid_capstyle="round", zorder=3)
    ax.fill_between(xd, ys, 70, color=col, alpha=.10 if sym == "MRNA" else .06, lw=0, zorder=1)
    ax.plot([x[-1]], [y[-1]], "o", color=col, ms=8, mec="white", mew=2, zorder=4)
    ends.append((y[-1], name, k, x[-1], col))
ymin, ymax = ax.get_ylim(); ax.set_ylim(84, max(ymax, 112))
ax.axhline(100, color="#dfe5ea", lw=1.2, zorder=0)
ax.set_xlim(dt.date(2026, 12, 1), dt.date(2027, 1, 12))
import matplotlib.dates as md
ax.set_xticks([dt.date(2026,12,d) for d in (1,8,15,22,29)]); ax.xaxis.set_major_formatter(md.DateFormatter("%d.%m."))
ax.yaxis.tick_right(); ax.grid(axis="y", color="#eef1f4", lw=1)
# Endbeschriftung mit Abstand, damit sich nichts ueberlagert
ends.sort(key=lambda e: e[0]); last = -1e9; pos = []
lo, hi = ax.get_ylim(); mind = (hi - lo) * .085
for y, *r in ends:
    yy = max(y, last + mind); pos.append((y, yy, *r)); last = yy
for y, yy, name, k, x, col in pos:
    ax.annotate(f"{name} {de(y - 100, 1).replace('-', '−') if y < 100 else '+' + de(y - 100, 1)} %", xy=(x, y), xytext=(dt.date(2027, 1, 2), yy), fontsize=13, fontweight="bold", color=col, va="center", annotation_clip=False)
    if os.path.exists(os.path.join(ROOT, "assets", "logos", k + ".png")):
        logo(ax, k, (dt.date(2026, 12, 31), yy), px=34)
fertig(fig, "mrna-aktien-dezember-vergleich.png")
