"""Chart fuer den Top-Picks-Artikel 2027: Wie viele der sieben Banken nennen die Aktie auf ihrer Favoritenliste.
Zaehlung aus den im Artikel ausgewerteten Listen (Stand 31.12.2026). Stil wie tools/artikel_charts_banken.py."""
import os, importlib.util
import numpy as np
import matplotlib; matplotlib.use("Agg")
spec = importlib.util.spec_from_file_location("b", os.path.join(os.path.dirname(__file__), "artikel_charts_banken.py"))
src = open(spec.origin, encoding="utf-8").read().split("# 1) Investmentbanking")[0]
ns = {"__file__": spec.origin}; exec(compile(src, spec.origin, "exec"), ns)
T, GR, G, BL, GT = (ns[k] for k in ("T", "GR", "G", "BL", "GT")); fertig, base, de, logo = ns["fertig"], ns["base"], ns["de"], ns["logo"]

L = [("Broadcom", "avgo", 6), ("Amazon", "amzn", 5), ("Alphabet", "googl", 4), ("United Airlines", "ual", 4), ("Meta Platforms", "meta", 3),
     ("Microsoft", "msft", 2), ("Palantir", "pltr", 2), ("Arista Networks", "anet", 2), ("Delta Air Lines", "dal", 2)]
fig, ax = base("Broadcom steht bei sechs von sieben Banken auf der Liste", "Anzahl der sieben Banken, die die Aktie auf ihre Favoritenliste für 2027 gesetzt haben",
               "Banken: Goldman Sachs, JPMorgan, Morgan Stanley, Bank of America, UBS, Citi, Deutsche Bank. Quelle: Favoritenlisten (Dezember 2026), eigene Auswertung.", left=.27)
y = np.arange(len(L))[::-1]
ax.barh(y, [n for _, _, n in L], .6, color=[G if n >= 4 else BL for _, _, n in L])
for yy, (nm, k, n) in zip(y, L):
    ax.text(n + .12, yy, str(n), va="center", fontsize=17, fontweight="bold", color=T)
    logo(ax, k, (-.30, (yy + .5) / len(L)), 30, ("axes fraction", "axes fraction"))
ax.set_yticks(y); ax.set_yticklabels([nm for nm, _, _ in L], fontsize=15, color=T); ax.set_xticks([]); ax.set_xlim(0, 7); ax.set_ylim(-.5, len(L) - .5)
fertig(fig, "top-picks-2027-banken-nennungen.png")
