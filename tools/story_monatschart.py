#!/usr/bin/env python3
"""Monatschart fuer Stories (Regel seit 09.12.2026): Kursverlauf der letzten 4 Wochen aus den eigenen Hub-Kursen.

Aufruf:  python3 tools/story_monatschart.py SYMBOL assets/magazin/<name>-monat.png [--name "Adobe"]
Daten:   data/firma-kurse/<SYMBOL>.json (Schlusskurse Deutsche Boerse, Euro)
Ergebnis: PNG im Stil der bisherigen Kursbilder (Name, letzter Kurs, Monatsveraenderung, Linie mit Flaeche).
Im Artikel als `story_chart: assets/magazin/<name>-monat.png` eintragen.
"""
import sys, json, argparse, datetime as dt
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

GRUEN, ROT, TEXT, GRAU, LINIE = "#2f9e5b", "#c62828", "#14202b", "#6a7783", "#e3e8ec"
MON = ["Jan.", "Feb.", "März", "Apr.", "Mai", "Juni", "Juli", "Aug.", "Sept.", "Okt.", "Nov.", "Dez."]


def de(v, n=2):
    return f"{v:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sym"); ap.add_argument("out"); ap.add_argument("--name", default="")
    ap.add_argument("--tage", type=int, default=31)
    ap.add_argument("--extra", default="", help="Zusatzpunkt DATUM:KURS (z. B. 2026-12-14:52.33) fuer den heutigen Stand")
    ap.add_argument("--note", default="", help="Hinweis unter dem Namen statt der Standardzeile")
    a = ap.parse_args()
    d = json.load(open(f"data/firma-kurse/{a.sym}.json", encoding="utf-8"))
    rows = [(dt.date.fromisoformat(t), float(v)) for t, v in d["kurse"] if v]
    if not rows:
        sys.exit("keine Kurse")
    if a.extra:
        ed, ev = a.extra.split(":"); rows.append((dt.date.fromisoformat(ed), float(ev)))
    ende = rows[-1][0]
    start = ende - dt.timedelta(days=a.tage)
    rows = [r for r in rows if r[0] >= start]
    xs = [r[0] for r in rows]; ys = [r[1] for r in rows]
    chg = (ys[-1] / ys[0] - 1) * 100
    farbe = GRUEN if chg >= 0 else ROT
    cur = "€" if d.get("waehrung", "EUR") == "EUR" else d.get("waehrung")

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 15})
    fig = plt.figure(figsize=(12.3, 9.6), dpi=100)
    fig.text(0.04, 0.945, a.name or a.sym, fontsize=27, fontweight="bold", color=TEXT)
    fig.text(0.04, 0.84, f"{de(ys[-1])} {cur}", fontsize=58, fontweight="bold", color=TEXT)
    vz = "+" if chg >= 0 else "−"
    fig.text(0.47, 0.855, f"{vz}{de(abs(chg))} % in einem Monat", fontsize=22, fontweight="bold", color=farbe)
    fig.text(0.04, 0.785, a.note or f"Kursdaten (aggregiert), Schlusskurse in Euro · {xs[0].day}. {MON[xs[0].month-1]} bis {ende.day}. {MON[ende.month-1]} {ende.year}",
             fontsize=15, color=GRAU)
    ax = fig.add_axes([0.04, 0.08, 0.84, 0.66])
    lo, hi = min(ys), max(ys); pad = (hi - lo) * 0.15 or hi * 0.02
    # Weiche Kurve (monoton, ohne Ueberschwinger) mit Farbverlauf unter der Linie
    import numpy as np
    from scipy.interpolate import PchipInterpolator
    from matplotlib.patches import Polygon
    xn = np.array([mdates.date2num(x) for x in xs]); yn = np.array(ys)
    if len(xn) > 2 and len(set(xn)) == len(xn):
        xf = np.linspace(xn[0], xn[-1], 400); yf = PchipInterpolator(xn, yn)(xf)
    else:
        xf, yf = xn, yn
    ax.set_xlim(xf[0], xf[-1] + (xf[-1] - xf[0]) * 0.045)
    ymin = lo - pad
    grad = np.linspace(1, 0, 256).reshape(-1, 1)
    im = ax.imshow(grad, extent=[xf[0], xf[-1], ymin, hi + pad], origin="upper", aspect="auto", cmap=matplotlib.colors.LinearSegmentedColormap.from_list("g", [(*matplotlib.colors.to_rgb(farbe), 0.0), (*matplotlib.colors.to_rgb(farbe), 0.30)]), zorder=1)
    poly = Polygon(np.column_stack([np.r_[xf, xf[-1], xf[0]], np.r_[yf, ymin, ymin]]), transform=ax.transData)
    im.set_clip_path(poly)
    ax.plot(xf, yf, color=farbe, linewidth=4.2, solid_capstyle="round", solid_joinstyle="round", zorder=3)
    ax.plot([xs[-1]], [ys[-1]], "o", color=farbe, markersize=30, alpha=0.18, zorder=3, clip_on=False)
    ax.plot([xs[-1]], [ys[-1]], "o", color=farbe, markersize=15, markeredgecolor="white", markeredgewidth=3, zorder=4, clip_on=False)
    ax.axhline(ys[0], color=GRAU, linewidth=1.2, linestyle=(0, (2, 5)), zorder=2)
    ax.set_ylim(lo - pad, hi + pad)
    ax.yaxis.tick_right()
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: de(v)))
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=0))
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: (lambda t: f"{t.day}. {MON[t.month-1]}")(mdates.num2date(v))))
    for s in ("top", "left", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(LINIE)
    ax.tick_params(colors=GRAU, length=0, labelsize=17)
    ax.grid(axis="y", color=LINIE, linewidth=1.2, linestyle=(0, (2, 4)))
    fig.canvas.draw()
    tl = ax.get_xticklabels()
    if tl: tl[0].set_horizontalalignment("left")
    fig.savefig(a.out, dpi=100, facecolor="white")
    print(a.out, f"{chg:+.2f} %")


if __name__ == "__main__":
    main()
