"""Starbucks: Umsatz/Gewinn 2019-2026, Gewinn gegen Dividendensumme, operative Marge im Schlussquartal 2026.
Quellen: data/sec/fundamentals.json (SEC-Jahresdaten, Geschaeftsjahre bis September), Pressemitteilung Q4 FY2026 (29.10.2026).
Stil wie tools/artikel_charts_banken.py."""
import os, json, importlib.util
import numpy as np
import matplotlib; matplotlib.use("Agg")
spec = importlib.util.spec_from_file_location("b", os.path.join(os.path.dirname(__file__), "artikel_charts_banken.py"))
src = open(spec.origin, encoding="utf-8").read().split("# 1) Investmentbanking")[0]
ns = {"__file__": spec.origin}; exec(compile(src, spec.origin, "exec"), ns)
T, GR, G, BL, GT, ROOT = (ns[k] for k in ("T", "GR", "G", "BL", "GT", "ROOT")); fertig, base, de, logo = ns["fertig"], ns["base"], ns["de"], ns["logo"]
import matplotlib.pyplot as plt
k = json.load(open(os.path.join(ROOT, "data/sec/fundamentals.json")))["firmen"]["SBUX"]["k"]
J = ["2019", "2020", "2021", "2022", "2023", "2024", "2025", "2026"]
def reihe(n): return [dict((a[:4], b) for a, b in k[n])[j] / 1e9 for j in J]
UM, GW, DV = reihe("umsatz"), reihe("gewinn"), reihe("dividenden_gezahlt")
x = np.arange(len(J)); FUSS = "Quelle: SEC-Jahresdaten, Geschäftsjahre jeweils bis Ende September. Nettogewinn nach US-Rechnungslegung (GAAP)."

# 1) Umsatz und Nettogewinn
fig, ax = base("Starbucks: Umsatz und Nettogewinn", "in Milliarden US-Dollar, Geschäftsjahre bis September", FUSS)
w = .38
ax.bar(x - w / 2, UM, w, color=G, label="Umsatz")
ax.bar(x + w / 2, GW, w, color=BL, label="Nettogewinn")
for i in range(len(J)):
    ax.text(x[i] - w / 2, UM[i] + .6, de(UM[i], 1), ha="center", fontsize=11.5, color=GT, fontweight="bold")
    ax.text(x[i] + w / 2, GW[i] + .6, de(GW[i], 1), ha="center", fontsize=11.5, color=BL, fontweight="bold")
    ax.text(x[i], -3.6, f"Marge {de(GW[i] / UM[i] * 100, 1)} %", ha="center", fontsize=10.5, color=GR)
ax.set_xticks(x); ax.set_xticklabels(J); ax.set_yticks([]); ax.set_ylim(-5, 45); ax.axhline(0, color="#9aa5ae", lw=1.2)
ax.legend(loc="upper left", frameon=False, fontsize=12, ncol=2)
fertig(fig, "starbucks-umsatz-gewinn-2019-2026.png")

# 2) Gewinn gegen Dividendensumme
fig, ax = base("Starbucks: Gewinn gegen Dividendenzahlung", "in Milliarden US-Dollar; die Dividende übersteigt den Gewinn in den grau markierten Jahren", FUSS.replace("Nettogewinn nach US-Rechnungslegung (GAAP).", "Dividende: gezahlte Summe."))
for i in range(len(J)):
    if DV[i] > GW[i]: ax.axvspan(i - .5, i + .5, color="#eef1f4", zorder=0)
ax.bar(x - w / 2, GW, w, color=BL, label="Nettogewinn", zorder=2)
ax.bar(x + w / 2, DV, w, color=G, label="Gezahlte Dividende", zorder=2)
for i in range(len(J)):
    ax.text(x[i] - w / 2, GW[i] + .08, de(GW[i], 1), ha="center", fontsize=11.5, color=BL, fontweight="bold")
    ax.text(x[i] + w / 2, DV[i] + .08, de(DV[i], 1), ha="center", fontsize=11.5, color=GT, fontweight="bold")
ax.set_xticks(x); ax.set_xticklabels(J); ax.set_yticks([]); ax.set_ylim(0, 5.2); ax.set_xlim(-.6, len(J) - .4)
ax.legend(loc="upper left", frameon=False, fontsize=12, ncol=2)
fertig(fig, "starbucks-gewinn-dividende-2019-2026.png")

# 3) Operative Marge im Schlussquartal
fig, ax = base("Starbucks: Operative Marge im Schlussquartal", "in Prozent des Umsatzes, Juli bis September 2026 gegenüber Vorjahr (GAAP)", "Quelle: Starbucks, Pressemitteilung zum vierten Quartal und Geschäftsjahr 2026 (29. Oktober 2026).")
names = ["Konzern", "Nordamerika", "International"]; vor = [2.9, 4.5, 10.8]; jetzt = [10.8, 12.3, 19.7]
xx = np.arange(3); w = .36
ax.bar(xx - w / 2, vor, w, color="#b4bcc4", label="Q4 2025"); ax.bar(xx + w / 2, jetzt, w, color=G, label="Q4 2026")
for i in range(3):
    ax.text(xx[i] - w / 2, vor[i] + .4, de(vor[i], 1), ha="center", fontsize=12.5, color=GR, fontweight="bold")
    ax.text(xx[i] + w / 2, jetzt[i] + .4, de(jetzt[i], 1), ha="center", fontsize=12.5, color=GT, fontweight="bold")
ax.set_xticks(xx); ax.set_xticklabels(names); ax.set_yticks([]); ax.set_ylim(0, 23)
ax.legend(loc="upper left", frameon=False, fontsize=12, ncol=2)
fertig(fig, "starbucks-operative-marge-q4-2026.png")
