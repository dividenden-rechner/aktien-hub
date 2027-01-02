"""Chart Tesla-Auslieferungen je Quartal 2025 und 2026 (Hub-Stil, Vorlage tools/artikel_charts_banken.py).
Quellen: Tesla-Quartalsmitteilungen zu Produktion, Auslieferungen und Einsatz (Q1 2025 bis Q4 2026)."""
import os
import numpy as np
import matplotlib; matplotlib.use("Agg")
src = open(os.path.join(os.path.dirname(__file__), "artikel_charts_banken.py"), encoding="utf-8").read().split("# 1) Investmentbanking")[0]
ns = {"__file__": os.path.join(os.path.dirname(__file__), "artikel_charts_banken.py")}; exec(compile(src, ns["__file__"], "exec"), ns)
T, G, BL = ns["T"], ns["G"], ns["BL"]; fertig, base, de, logo = ns["fertig"], ns["base"], ns["de"], ns["logo"]

Q = [("Q1\n2025", 336681), ("Q2\n2025", 384122), ("Q3\n2025", 497099), ("Q4\n2025", 418227),
     ("Q1\n2026", 358023), ("Q2\n2026", 480126), ("Q3\n2026", 486532), ("Q4\n2026", 511037)]
fig, ax = base("Tesla liefert im Schlussquartal so viele Autos aus wie nie zuvor", "Ausgelieferte Fahrzeuge je Quartal, in Tausend",
               "Quelle: Tesla, Quartalsmitteilungen zu Produktion und Auslieferungen. Auslieferungen ohne Fahrzeuge im Robotaxi-Netz.", left=.06)
x = np.arange(len(Q)); v = [n / 1000 for _, n in Q]
ax.bar(x, v, .62, color=[BL] * 4 + [G] * 4)
for xx, n in zip(x, v):
    ax.text(xx, n + 8, de(n, 0) if False else f"{n:,.0f}".replace(",", "."), ha="center", fontsize=14, fontweight="bold", color=T)
ax.set_xticks(x); ax.set_xticklabels([q for q, _ in Q], fontsize=13, color=T); ax.set_yticks([]); ax.set_ylim(0, 580)
ax.text(1.5, 545, "2025", ha="center", fontsize=15, color=BL, fontweight="bold"); ax.text(5.5, 545, "2026", ha="center", fontsize=15, color="#2e7d4f", fontweight="bold")
if os.path.exists("assets/logos/tsla.png"): logo(ax, "tsla", (.05, .90), 60, ("axes fraction", "axes fraction"))
fig.subplots_adjust(bottom=.22)
fertig(fig, "tesla-auslieferungen-quartale-2025-2026.png")
