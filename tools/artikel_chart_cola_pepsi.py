"""Coca-Cola gegen PepsiCo: Nettogewinn und Nettomarge 2019-2025 aus den SEC-Jahresdaten (data/sec/fundamentals.json).
Stil wie tools/artikel_charts_banken.py."""
import os, json, importlib.util
import numpy as np
import matplotlib; matplotlib.use("Agg")
spec = importlib.util.spec_from_file_location("b", os.path.join(os.path.dirname(__file__), "artikel_charts_banken.py"))
src = open(spec.origin, encoding="utf-8").read().split("# 1) Investmentbanking")[0]
ns = {"__file__": spec.origin}; exec(compile(src, spec.origin, "exec"), ns)
T, GR, G, BL, GT, ROOT = (ns[k] for k in ("T", "GR", "G", "BL", "GT", "ROOT")); fertig, base, de, logo = ns["fertig"], ns["base"], ns["de"], ns["logo"]
F = json.load(open(os.path.join(ROOT, "data/sec/fundamentals.json")))["firmen"]
J = [str(y) for y in range(2019, 2026)]
def reihe(s, n): d = dict((a[:4], b) for a, b in F[s]["k"][n]); return [d[j] / 1e9 for j in J]
KG, PG, KU, PU = reihe("KO", "gewinn"), reihe("PEP", "gewinn"), reihe("KO", "umsatz"), reihe("PEP", "umsatz")
x = np.arange(len(J)); w = .38
FUSS = "Quelle: SEC-Jahresdaten, ausgewiesener Nettogewinn nach US-Rechnungslegung (GAAP), einschließlich Einmaleffekten."
fig, ax = base("Coca-Cola verdient mehr als PepsiCo, bei halbem Umsatz", "Nettogewinn in Milliarden US-Dollar", FUSS)
ax.bar(x - w / 2, KG, w, color=G); ax.bar(x + w / 2, PG, w, color=BL)
for i in range(len(J)):
    ax.text(x[i] - w / 2, KG[i] + .2, de(KG[i], 1), ha="center", fontsize=11.5, color=GT, fontweight="bold")
    ax.text(x[i] + w / 2, PG[i] + .2, de(PG[i], 1), ha="center", fontsize=11.5, color=BL, fontweight="bold")
ax.set_xticks(x); ax.set_xticklabels(J); ax.set_yticks([]); ax.set_ylim(0, 16.5)
logo(ax, "ko", (0.3, 15.2), px=40); ax.text(.62, 15.2, "Coca-Cola", fontsize=13, color=GT, fontweight="bold", va="center")
logo(ax, "pep", (2.5, 15.2), px=40); ax.text(2.82, 15.2, "PepsiCo", fontsize=13, color=BL, fontweight="bold", va="center")
fertig(fig, "cola-pepsi-nettogewinn-2019-2025.png")

KM = [g / u * 100 for g, u in zip(KG, KU)]; PM = [g / u * 100 for g, u in zip(PG, PU)]
fig, ax = base("Nettomarge: Coca-Cola behält dreimal so viel", "Nettogewinn in Prozent des Umsatzes", FUSS)
ax.plot(x, KM, color=GT, lw=3.2, marker="o", ms=9, mec="white", mew=2); ax.plot(x, PM, color=BL, lw=3.2, marker="o", ms=9, mec="white", mew=2)
for i in range(len(J)):
    ax.text(x[i], KM[i] + 1.4, de(KM[i], 1), ha="center", fontsize=12, color=GT, fontweight="bold")
    ax.text(x[i], PM[i] - 3.2, de(PM[i], 1), ha="center", fontsize=12, color=BL, fontweight="bold")
ax.set_xticks(x); ax.set_xticklabels(J); ax.set_yticks([]); ax.set_ylim(0, 34); ax.set_xlim(-.4, len(J) - 1 + 1.4)
logo(ax, "ko", (len(J) - 1 + .75, KM[-1]), px=42); logo(ax, "pep", (len(J) - 1 + .75, PM[-1]), px=42)
fertig(fig, "cola-pepsi-nettomarge-2019-2025.png")
