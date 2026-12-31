"""FS KKR Capital (FSK): Ausschuettung je Quartal gegen Nettoanlageertrag (NII), NAV je Aktie 2024-2026.
Quellen: Pressemitteilungen von FSK (Q4 2025 bis Q3 2026), data/kennzahlen.json (bdc.verlauf). Stil wie tools/artikel_charts_banken.py."""
import os, json, importlib.util
import numpy as np
import matplotlib; matplotlib.use("Agg")
spec = importlib.util.spec_from_file_location("b", os.path.join(os.path.dirname(__file__), "artikel_charts_banken.py"))
src = open(spec.origin, encoding="utf-8").read().split("# 1) Investmentbanking")[0]
ns = {"__file__": spec.origin}; exec(compile(src, spec.origin, "exec"), ns)
T, GR, G, BL, GT, ROOT = (ns[k] for k in ("T", "GR", "G", "BL", "GT", "ROOT")); fertig, base, de, logo = ns["fertig"], ns["base"], ns["de"], ns["logo"]
FUSS = "Quelle: Pressemitteilungen von FS KKR Capital Corp., Aktien-Hub. Betrag in US-Dollar je Aktie."
Q = ["4. Q. 2025", "1. Q. 2026", "2. Q. 2026", "3. Q. 2026", "4. Q. 2026"]
AUS = [0.70, 0.48, 0.42, 0.44, 0.44]
NII = [0.48, 0.41, 0.44, 0.46, None]
x = np.arange(len(Q)); w = .38
fig, ax = base("FS KKR Capital: Ausschüttung und Ertrag je Aktie", "Quartalsausschüttung gegen Nettoanlageertrag (NII), in US-Dollar", FUSS)
ax.bar(x - w / 2, AUS, w, color=G, label="Ausschüttung (regulär)")
ax.bar(x[:4] + w / 2, NII[:4], w, color=BL, label="Nettoanlageertrag")
ax.bar(x[4] - w / 2, .20, w, bottom=.44, color="#cfeedd", hatch="//", edgecolor=G, label="Sonderausschüttung")
for i in range(5):
    ax.text(x[i] - w / 2, AUS[i] + (.22 if i == 4 else .015), ("0,44 + 0,20" if i == 4 else de(AUS[i], 2)), ha="center", fontsize=12, color=GT, fontweight="bold")
    if NII[i] is not None: ax.text(x[i] + w / 2, NII[i] + .015, de(NII[i], 2), ha="center", fontsize=12, color=BL, fontweight="bold")
ax.text(x[4] + w / 2, .03, "offen", ha="center", fontsize=11, color=GR)
ax.set_xticks(x); ax.set_xticklabels(Q); ax.set_yticks([]); ax.set_ylim(0, 1.0)
ax.legend(loc="upper center", ncol=3, frameon=False, fontsize=11.5)
fertig(fig, "fsk-ausschuettung-nii-2025-2026.png")

k = json.load(open(os.path.join(ROOT, "data/kennzahlen.json")))
k = k.get("werte", k)["FSK"]["bdc"]["verlauf"]
k = [r for r in k if r[0] >= "2023-12-31"]
D = [r[0][2:4] + "/" + r[0][5:7] for r in k]; N = [r[1] for r in k]
fig, ax = base("FS KKR Capital: Substanzwert je Aktie", "Nettoinventarwert (NAV) je Aktie zum Quartalsende, in US-Dollar", "Quelle: Quartalsberichte von FS KKR Capital Corp., Aktien-Hub.")
xx = np.arange(len(N))
ax.plot(xx, N, color=BL, lw=3, marker="o"); ax.fill_between(xx, N, 14, color=G, alpha=.25)
for i in sorted({0, 4, 8, len(N) - 1}):
    ax.text(xx[i], N[i] + .6, de(N[i], 2), ha="center", fontsize=12, color=GT, fontweight="bold")
ax.set_xticks(xx[::2]); ax.set_xticklabels(D[::2]); ax.set_yticks([]); ax.set_ylim(14, 27)
fertig(fig, "fsk-nav-je-aktie-2023-2026.png")
