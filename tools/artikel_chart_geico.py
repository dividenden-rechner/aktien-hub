"""Geico 2020 bis 2025: Praemien, Versicherungsgewinn und Schaden-Kosten-Quote fuer den Buffett-Artikel (Dez. 2026).
Quellen: Berkshire Hathaway 10-K 2021 bis 2023 (Praemien, Gewinn, Quoten), Jahresbericht 2025 (Gewinn 2024/2025, Wachstum, Quoten).
Praemien 2020, 2024, 2025 sind aus den Wachstumsraten berechnet (gerundet, 'ca.'); Quoten 2020/2021 aus den veroeffentlichten Veraenderungen.
Stil wie tools/artikel_charts_banken.py."""
import sys, os, importlib.util
import numpy as np
import matplotlib; matplotlib.use("Agg")
spec = importlib.util.spec_from_file_location("b", os.path.join(os.path.dirname(__file__), "artikel_charts_banken.py"))
src = open(spec.origin, encoding="utf-8").read().split("# 1) Investmentbanking")[0]
ns = {"__file__": spec.origin}; exec(compile(src, spec.origin, "exec"), ns)
T, GR, G, BL, GT = (ns[k] for k in ("T", "GR", "G", "BL", "GT")); fertig, base, de = ns["fertig"], ns["base"], ns["de"]
import matplotlib.pyplot as plt
J = ["2020", "2021", "2022", "2023", "2024", "2025"]
PR = [35.1, 37.7, 39.0, 39.3, 42.2, 44.5]            # Praemien verdient, Mrd. USD (2020, 2024, 2025 berechnet)
UW = [3.428, 1.259, -1.880, 3.635, 7.813, 6.824]     # Gewinn aus dem Versicherungsgeschaeft vor Steuern, Mrd. USD
CR = [90.2, 96.7, 104.8, 90.7, 81.5, 84.7]            # Schaden-Kosten-Quote in Prozent
FUSS = "Quelle: Berkshire Hathaway, Berichte 2021 bis 2025. Prämien 2020, 2024 und 2025 aus Wachstumsraten berechnet (gerundet)."

# 1) Praemien und Gewinn
fig, ax = base("Geico: Prämien und Gewinn aus dem Versicherungsgeschäft", "in Milliarden US-Dollar, Gewinn vor Steuern", FUSS)
x = np.arange(6); w = .36
ax.bar(x - w / 2, PR, w, color=G, label="Prämien (verdient)")
ax.bar(x + w / 2, UW, w, color=BL, label="Gewinn vor Steuern")
for i in range(6):
    ca = "ca. " if i in (0, 4, 5) else ""
    ax.text(x[i] - w / 2, PR[i] + .8, ca + de(PR[i], 1), ha="center", fontsize=11, color=GT, fontweight="bold")
    ax.text(x[i] + w / 2, (UW[i] + .8) if UW[i] >= 0 else (UW[i] - 2.6), de(UW[i], 1).replace("-", "−"), ha="center", fontsize=11.5, color=BL, fontweight="bold")
ax.axhline(0, color="#9aa5ae", lw=1.2); ax.set_xticks(x); ax.set_xticklabels(J); ax.set_yticks([]); ax.set_ylim(-5, 52)
ax.legend(loc="upper left", frameon=False, fontsize=12, ncol=2)
fertig(fig, "geico-praemien-gewinn-2020-2025.png")

# 2) Marge: Schaden-Kosten-Quote
fig, ax = base("Geico: Wie viel von jedem Prämiendollar bleibt hängen", "Schaden-Kosten-Quote in Prozent der Prämien; unter 100 verdient Geico mit dem Versicherungsgeschäft", FUSS.replace("Prämien 2020, 2024 und 2025 aus Wachstumsraten berechnet (gerundet).", "Dritte Quartale: 2025 84,3, 2026 91,4."))
ax.fill_between(x, CR, 100, where=[c <= 100 for c in CR], color=G, alpha=.55, lw=0, interpolate=True)
ax.fill_between(x, CR, 100, where=[c >= 100 for c in CR], color="#b4bcc4", alpha=.7, lw=0, interpolate=True)
ax.plot(x, CR, color=BL, lw=3.2, marker="o", ms=9, mec="white", mew=2, zorder=3)
ax.axhline(100, color="#9aa5ae", lw=1.4); ax.text(5.45, 100.6, "100 = Gewinnschwelle", ha="right", fontsize=11, color=GR)
for i, c in enumerate(CR):
    ax.text(x[i], c + (1.6 if c < 100 else 1.6), de(c, 1), ha="center", fontsize=12.5, color=BL, fontweight="bold")
ax.set_xticks(x); ax.set_xticklabels(J); ax.set_yticks([]); ax.set_ylim(76, 110); ax.set_xlim(-.4, 5.5)
fertig(fig, "geico-schaden-kosten-quote-2020-2025.png")
