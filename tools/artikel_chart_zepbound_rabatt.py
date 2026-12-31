"""Selbstzahler-Kosten der ersten drei Monate, Abnehmspritzen in den USA ab Januar 2027 (Lilly, Novo Nordisk). Eigene Rechnung.
Annahme Zepbound: Monat 1 mit 2,5 mg, Monat 2 und 3 mit 5 mg. Glemway: erste Packung 149 $, danach 299 $. Wegovy-Spritze: 349 $."""
import os, numpy as np
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "artikel_charts_banken.py")
ns = {"__file__": p}; exec(compile(open(p, encoding="utf-8").read().split("# 1) Investmentbanking")[0], p, "exec"), ns)
G, BL, GT = ns["G"], ns["BL"], ns["GT"]
fig, ax = ns["base"]("Was der Einstieg kostet: Abnehmspritzen für Selbstzahler", "Summe der ersten drei Monate in den USA, in Dollar",
                     "Quelle: Preise von Eli Lilly und Novo Nordisk, eigene Rechnung. Zepbound: 2,5 mg im ersten, 5 mg im zweiten und dritten Monat.")
n = ["Zepbound\nregulär", "Zepbound\nmit Rabatt", "Wegovy-Spritze", "Glemway"]
v = [299 + 399 + 399, 199 + 299 + 399, 3 * 349, 149 + 299 + 299]
ax.bar(range(4), v, .56, color=["#b4bcc4", G, BL, BL])
for i, w in enumerate(v):
    ax.text(i, w + 22, f"{w:,} $".replace(",", "."), ha="center", fontsize=14, fontweight="bold", color=[GT, GT, BL, BL][i])
ax.set_xticks(range(4)); ax.set_xticklabels(n); ax.set_yticks([]); ax.set_ylim(0, 1290); ax.axhline(0, color="#9aa5ae", lw=1.2)
ns["fertig"](fig, "zepbound-rabatt-preisvergleich-selbstzahler.png")
