"""PepsiCo nach Sparten, Januar bis September 2026 (Quartalsberichte Q1–Q3 2026): operativer Kerngewinn, Quartalsveränderung,
Menge und Preis in Nordamerika, Einmonatschart. Stil wie tools/artikel_charts_banken.py. Aufruf: python3 tools/artikel_chart_pepsico_segmente.py"""
import sys, os, json
import numpy as np
import matplotlib; matplotlib.use("Agg")
sys.path.insert(0, os.path.dirname(__file__))
from artikel_charts_banken import base, fertig, de, logo, G, BL, GT, GR, T, ROOT

FUSS = "Quelle: PepsiCo, Quartalsberichte Q1 bis Q3 2026. Operativer Kerngewinn ohne Sondereffekte."
# 1) Kerngewinn nach Bereichen, Jan.–Sep. 2025 gegen 2026 (Mrd. $): PFNA, PBNA, International (IB Franchise, EMEA, LatAm, APAC)
b = [("Snacks Nordamerika", 4.633, 4.256), ("Getränke Nordamerika", 2.564, 2.643), ("Ausland (Snacks und Getränke)", 1.328 + 1.698 + 1.419 + 0.410, 1.530 + 2.008 + 1.677 + 0.531)]
fig, ax = base("Das Ausland trägt PepsiCo, Snacks in Nordamerika schwächeln", "Operativer Kerngewinn Januar bis September in Milliarden US-Dollar", FUSS, bot=.16)
x = np.arange(3); w = .36
ax.bar(x - w / 2, [v[1] for v in b], w, color="#cfd6dc", label="2025"); ax.bar(x + w / 2, [v[2] for v in b], w, color=G, label="2026")
for i, (n, a, c) in enumerate(b):
    ax.text(i - w / 2, a + .08, de(a, 2), ha="center", fontsize=12.5, color=GR, fontweight="bold")
    ax.text(i + w / 2, c + .08, de(c, 2), ha="center", fontsize=12.5, color=GT, fontweight="bold")
    p = (c / a - 1) * 100; ax.text(i, max(a, c) + .55, f"{'+' if p >= 0 else '−'}{de(abs(p), 0)} %", ha="center", fontsize=17, fontweight="bold", color=GT if p >= 0 else "#c0392b")
ax.set_xticks(x); ax.set_xticklabels([v[0] for v in b], fontsize=13.5, color=T); ax.set_yticks([]); ax.set_ylim(0, 7.2)
ax.legend(frameon=False, fontsize=13, loc="upper left"); logo(ax, "pep", (.965, .93), 52, "axes fraction")
fertig(fig, "pepsico-sparten-kerngewinn-2026.png")

# 2) Veränderung des Kerngewinns in Nordamerika je Quartal
q = ["Q1 2026", "Q2 2026", "Q3 2026"]; sn = [-4, -8, -12]; gt = [7, 0, 4]
fig, ax = base("Snacks verlieren in jedem Quartal, Getränke halten sich", "Veränderung des operativen Kerngewinns in Nordamerika gegenüber dem Vorjahresquartal in Prozent", FUSS, bot=.14)
x = np.arange(3); w = .34
ax.bar(x - w / 2, sn, w, color=G, label="Snacks Nordamerika"); ax.bar(x + w / 2, gt, w, color=BL, label="Getränke Nordamerika")
for i in range(3):
    ax.text(i - w / 2, sn[i] - 1.1, f"−{abs(sn[i])} %", ha="center", fontsize=14, fontweight="bold", color=GT, va="top")
    ax.text(i + w / 2, gt[i] + .5 if gt[i] > 0 else .5, (f"+{gt[i]} %" if gt[i] else "±0 %"), ha="center", fontsize=14, fontweight="bold", color=BL)
ax.axhline(0, color="#b4bcc4", lw=1.2); ax.set_xticks(x); ax.set_xticklabels(q, fontsize=13.5, color=T); ax.set_yticks([]); ax.set_ylim(-16, 11)
ax.legend(frameon=False, fontsize=13, loc="upper right"); logo(ax, "pep", (.04, .93), 52, "axes fraction")
fertig(fig, "pepsico-nordamerika-quartale-2026.png")

# 3) Menge und Preis, Januar bis September (organisch, ohne Zukäufe)
fig, ax = base("Chips billiger und mehr verkauft, Getränke teurer und weniger", "Januar bis September 2026 gegenüber Vorjahr, Beitrag zum organischen Umsatzwachstum in Prozentpunkten", FUSS.replace("Operativer Kerngewinn ohne Sondereffekte.", "Organisch, ohne Zukäufe und Währungseffekte."), bot=.14)
gruppen = ["Snacks Nordamerika", "Getränke Nordamerika"]; menge = [1, -3]; preis = [-1, 4]
x = np.arange(2); w = .3
ax.bar(x - w / 2, menge, w, color=G, label="Menge"); ax.bar(x + w / 2, preis, w, color=BL, label="Preis")
for i in range(2):
    for dx, v, col in [(-w / 2, menge[i], GT), (w / 2, preis[i], BL)]:
        ax.text(i + dx, v + (.25 if v > 0 else -.25), f"{'+' if v > 0 else '−'}{abs(v)}", ha="center", va="bottom" if v > 0 else "top", fontsize=15, fontweight="bold", color=col)
ax.axhline(0, color="#b4bcc4", lw=1.2); ax.set_xticks(x); ax.set_xticklabels(gruppen, fontsize=14, color=T); ax.set_yticks([]); ax.set_ylim(-5, 6); ax.set_xlim(-.6, 1.6)
ax.legend(frameon=False, fontsize=13, loc="upper left"); logo(ax, "pep", (.965, .93), 52, "axes fraction")
fertig(fig, "pepsico-menge-preis-2026.png")

# 4) Einmonatschart
d = json.load(open(os.path.join(ROOT, "data", "firma-kurse", "PEP.json")))["kurse"][-21:]
daten = [r[0] for r in d]; kurs = np.array([r[1] for r in d]); ch = (kurs[-1] / kurs[0] - 1) * 100
fig, ax = base("PepsiCo-Aktie im letzten Monat", f"Schlusskurse in Euro, {int(daten[0][8:])}.{daten[0][5:7]}. bis {int(daten[-1][8:])}.{daten[-1][5:7]}.{daten[-1][:4]}",
               "Quelle: Kursdaten (aggregiert), Schlusskurse in Euro.")
x = np.arange(len(kurs)); ax.fill_between(x, kurs, kurs.min() - 3, color=G, alpha=.45, lw=0); ax.plot(x, kurs, color=BL, lw=2.8)
ax.scatter([0, len(kurs) - 1], [kurs[0], kurs[-1]], s=70, color=BL, zorder=4, edgecolor="white", linewidth=2)
ax.text(0, kurs[0] - 1.2, f"{de(kurs[0], 2)} €", fontsize=12.5, color=GT, fontweight="bold", va="top")
ax.text(len(kurs) - 1, kurs[-1] + .8, f"{de(kurs[-1], 2)} €", fontsize=12.5, color=GT, fontweight="bold", ha="right", va="bottom")
ax.text(len(kurs) / 2, kurs.max() + 2, f"{'+' if ch >= 0 else '−'}{de(abs(ch), 1)} % im Monat", fontsize=13, color=GR, ha="center")
tk = list(range(0, len(daten), 5)); ax.set_xticks(tk); ax.set_xticklabels([f"{int(daten[i][8:])}.{daten[i][5:7]}." for i in tk])
ax.set_yticks([]); ax.set_ylim(kurs.min() - 5, kurs.max() + 5); logo(ax, "pep", (.04, .93), 52, "axes fraction")
fertig(fig, "pepsico-kurs-monat-2027-01-01.png"); print("Monat", round(ch, 1), kurs[0], kurs[-1])
