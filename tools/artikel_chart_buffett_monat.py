"""Berkshire-Aktie im Dezember 2026: Einmonatschart vom Todestag Buffetts (1. Dez.) bis zum letzten Schlusskurs (30. Dez.).
Stil wie tools/artikel_charts_banken.py (Hub-Stil, Gruen, Seitenlogo oben rechts). Aufruf: python3 tools/artikel_chart_buffett_monat.py"""
import sys, os, json
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from artikel_charts_banken import base, fertig, de, marke, G, BL, GT, GR, T, OUT, ROOT

d = json.load(open(os.path.join(ROOT, "data", "firma-kurse", "BRK-B.json"), encoding="utf-8"))
k = [r for r in d["kurse"] if r[0] >= "2026-12-01"]
daten = [r[0] for r in k]; kurs = np.array([r[1] for r in k])
start, ende = kurs[0], kurs[-1]; veraend = (ende / start - 1) * 100

fig, ax = base("Berkshire-Aktie im Dezember 2026", "Schlusskurse in Euro, vom 1. bis zum 30. Dezember 2026",
               "Quelle: Kursdaten (aggregiert), Schlusskurse in Euro. Letzter Kurs vom 30. Dezember.")
x = np.arange(len(kurs))
ax.fill_between(x, kurs, kurs.min() - 5, color=G, alpha=.45, lw=0)
ax.plot(x, kurs, color=BL, lw=2.8, zorder=3)
ax.scatter([0, len(kurs) - 1], [start, ende], s=70, color=BL, zorder=4, edgecolor="white", linewidth=2)
ax.text(0, start - 4, f"1. Dez.: {de(start, 2)} €", fontsize=12.5, color=GT, fontweight="bold", ha="left", va="top")
ax.text(len(kurs) - 1, ende + 3, f"30. Dez.: {de(ende, 2)} €", fontsize=12.5, color=GT, fontweight="bold", ha="right", va="bottom")
ax.text(len(kurs) / 2, kurs.max() + 6, f"{'+' if veraend >= 0 else '−'}{de(abs(veraend), 1)} % im Monat", fontsize=13, color=GR, ha="center")
ticks = [i for i, t in enumerate(daten) if t.endswith(("-01", "-08", "-15", "-22", "-29"))] or [0, len(daten) - 1]
ax.set_xticks(ticks); ax.set_xticklabels([f"{int(daten[i][8:10])}. Dez." for i in ticks])
ax.set_yticks([]); ax.set_ylim(kurs.min() - 12, kurs.max() + 14); ax.set_xlim(-.5, len(kurs) - .5)
fertig(fig, "buffett-berkshire-kurs-dezember-2026.png")
p = OUT + "buffett-berkshire-kurs-dezember-2026.png"
im = marke(Image.open(p).convert("RGBA")); im.convert("RGB").save(p)
print("ok", round(veraend, 2), start, ende, len(kurs))
