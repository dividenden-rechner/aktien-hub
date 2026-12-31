"""Kupferzoll 31.12.2026: Aufschlag New York gegen London und US-Importe von raffiniertem Kupfer.
Quellen: Comex, LME, USGS, Reuters (siehe Quellenliste im Artikel). Stil wie tools/artikel_charts_banken.py."""
import os, importlib.util
import numpy as np
spec = importlib.util.spec_from_file_location("b", os.path.join(os.path.dirname(__file__), "artikel_charts_banken.py"))
src = open(spec.origin, encoding="utf-8").read().split("# 1) Investmentbanking")[0]
ns = {"__file__": spec.origin}; exec(compile(src, spec.origin, "exec"), ns)
GR, G, BL, GT = (ns[k] for k in ("GR", "G", "BL", "GT")); fertig, base, de = ns["fertig"], ns["base"], ns["de"]

fig, ax = base("Kupfer: Aufschlag in New York gegenüber London", "in Prozent des Londoner Preises, 2026",
               "Quelle: Comex, LME, eigene Berechnung. Juli und November: Monatsdurchschnitte. 31.12.: gegen 11.20 Uhr, gerundet.")
n = ["Juli", "November", "30.12.\nvor dem Beschluss", "31.12.\nfrüh morgens", "31.12.\nVormittag", "Voller Zoll\nab Januar"]
v = [2.7, -0.9, 0.6, 10.0, 7.0, 15.0]
x = np.arange(len(v))
ax.bar(x, v, .62, color=[G, "#b4bcc4", G, G, G, BL])
for i, w in enumerate(v):
    ax.text(i, w + .35 if w >= 0 else w - 1.15, ("−" if w < 0 else "") + de(abs(w), 0 if w in (10, 7, 15) else 1) + " %", ha="center", fontsize=13, fontweight="bold", color=BL if i == 5 else GT)
ax.axhline(0, color="#9aa5ae", lw=1.2); ax.set_xticks(x); ax.set_xticklabels(n); ax.set_yticks([]); ax.set_ylim(-3, 17.5)
fertig(fig, "kupferzoll-aufschlag-new-york-london.png")

fig, ax = base("USA: Importe von raffiniertem Kupfer", "in Millionen Tonnen",
               "Quelle: USGS (2024), US-Handelsdaten (2025 und 2026, einschließlich Legierungen).")
n, v = ["2024", "2025", "2026\nJanuar bis Oktober"], [.90, 1.64, 1.79]
ax.bar(range(3), v, .5, color=[G, G, BL])
for i, w in enumerate(v):
    ax.text(i, w + .04, de(w, 2), ha="center", fontsize=14, fontweight="bold", color=BL if i == 2 else GT)
ax.set_xticks(range(3)); ax.set_xticklabels(n); ax.set_yticks([]); ax.set_ylim(0, 2.1); ax.axhline(0, color="#9aa5ae", lw=1.2)
fertig(fig, "kupferzoll-us-importe.png")
