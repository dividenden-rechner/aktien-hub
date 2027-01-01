"""Grafiken fuer den Tabak-Artikel (UK-Generationenverbot, Tabaksteuer in Deutschland; 1.1.2027).
Quellen: Bundesfinanzministerium / Gesetzesbegruendung (Durchschnittspreise je 20er-Packung, Prognose), Imperial Brands Annual Report 2025 (Anteil am Nettoumsatz Tabak und NGP).
Stil wie tools/artikel_charts_banken.py.  Aufruf: python3 tools/artikel_chart_tabak.py"""
import os, importlib.util
import numpy as np
import matplotlib; matplotlib.use("Agg")
spec = importlib.util.spec_from_file_location("b", os.path.join(os.path.dirname(__file__), "artikel_charts_banken.py"))
src = open(spec.origin, encoding="utf-8").read().split("# 1) Investmentbanking")[0]
ns = {"__file__": spec.origin}; exec(compile(src, spec.origin, "exec"), ns)
T, GR, G, BL, GT = (ns[k] for k in ("T", "GR", "G", "BL", "GT")); fertig, base, de, logo = ns["fertig"], ns["base"], ns["de"], ns["logo"]

# 1) Preis je Packung in Deutschland
J = ["2026", "2027", "2028", "2029", "2030"]
P = [8.05, 9.10, 9.91, 10.81, 11.78]
fig, ax = base("Die Schachtel Zigaretten wird bis 2030 um fast die Hälfte teurer", "Durchschnittspreis einer Packung mit 20 Zigaretten in Deutschland, in Euro; ab 2027 Prognose",
               "Quelle: Bundesfinanzministerium, Begründung zur Änderung des Tabaksteuergesetzes; Werte für 2027 bis 2029 gerundet.")
x = np.arange(5)
ax.bar(x, P, .58, color=[G] + [G] * 4)
ax.bar(x[0], P[0], .58, color="#b4bcc4")
for i, v in enumerate(P):
    ax.text(x[i], v + .25, de(v, 2) + " €", ha="center", fontsize=16, fontweight="bold", color=T)
    if i:
        ax.text(x[i], v / 2, f"+{de((v / P[0] - 1) * 100)} %", ha="center", fontsize=15, fontweight="bold", color=GT)
ax.text(x[0], P[0] / 2, "bisher", ha="center", fontsize=14, fontweight="bold", color="white")
ax.set_xticks(x); ax.set_xticklabels(J, fontsize=14, color=T); ax.set_yticks([]); ax.set_ylim(0, 13.6)
fertig(fig, "tabaksteuer-zigarettenpreis-2026-2030.png")

# 2) Imperial Brands: Umsatzanteile nach Laendern
L = [("USA", 35), ("Deutschland", 14), ("Großbritannien", 6), ("Spanien", 5), ("Australien", 2), ("übrige Märkte", 38)]
fig, ax = base("Großbritannien bringt Imperial nur sechs Prozent des Umsatzes", "Anteil am Nettoumsatz mit Tabak und Nikotinprodukten im Geschäftsjahr bis September 2025, in Prozent",
               "Quelle: Imperial Brands, Annual Report 2025 (fünf Schwerpunktmärkte); übrige Märkte als Rest zu 100 Prozent berechnet.", left=.22)
y = np.arange(len(L))[::-1]
cols = [G, G, BL, G, G, "#b4bcc4"]
ax.barh(y, [v for _, v in L], .58, color=cols)
for yy, (n, v) in zip(y, L):
    ax.text(v + .7, yy, f"{v} %", va="center", fontsize=16, fontweight="bold", color=BL if n == "Großbritannien" else T)
ax.set_yticks(y); ax.set_yticklabels([n for n, _ in L], fontsize=15, color=T); ax.set_xticks([]); ax.set_xlim(0, 44)
logo(ax, "imb-l", (.84, .40), 84, ("axes fraction", "axes fraction"))
fertig(fig, "tabak-imperial-umsatz-laender.png")
