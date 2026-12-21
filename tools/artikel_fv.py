"""Regel (Divi, 21.12.): in Artikeln immer das KGV-Modell (fan_kgv) und die Tabelle (KGV 15). Kein FCF-Fächer, zu kompliziert.
Bausteine für Artikel: Fair-Value-Fächer (PNG) und Vergleichstabelle mit Logos.
Aufruf: python3 tools/artikel_fv.py <SYM> <ausgabe.png> <Anzeigename>   (Fächer)
        python3 tools/artikel_fv.py tabelle <SYM1> <SYM2> ...           (Markdown-Tabelle)
Zahlen kommen aus data/kennzahlen.json und data/firma-kurse/<SYM>.json (Kursdaten, aggregiert)."""
import datetime as dt, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T, GR, G, GOLD = "#14202b", "#6a7783", "#2f9e5b", "#c9a227"


def de(x, n=2):
    return f"{x:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def kenn(sym):
    return json.load(open(os.path.join(ROOT, "data", "kennzahlen.json"), encoding="utf-8"))["werte"][sym]


def werte(sym):
    v = kenn(sym)
    kp, bw = v["kurs_usd"], v["boersenwert_usd"]
    fcf = v["fcf_usd"] / (bw / kp) if v.get("fcf_usd") and v["fcf_usd"] > 0 else None
    eps = kp / v["kgv"] if v.get("kgv") and v["kgv"] > 0 else None
    fv5 = fcf / 0.05 if fcf else None
    fvk = eps * 15 if eps else None
    teile = [x for x in (fv5, fvk) if x]
    mitte = sum(teile) / len(teile) if teile else None
    return dict(kurs=kp, fcf=fcf, eps=eps, fv5=fv5, fvk=fvk, mitte=mitte, v=v)


def urteil(kurs, fv):
    a = kurs / fv - 1
    if a > 0.10: return f"{de(a*100,0)} % teuer"
    if a < -0.10: return f"{de(-a*100,0)} % günstig"
    return "fair bewertet"


def fan(sym, out, name):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt, matplotlib.dates as md
    w = werte(sym); v = w["v"]
    j = json.load(open(os.path.join(ROOT, "data", "firma-kurse", sym + ".json"), encoding="utf-8"))["kurse"]
    letzt = dt.date.fromisoformat(j[-1][0]); ab = (letzt - dt.timedelta(days=28)).isoformat()
    fx = v["kurs_usd"] / v["kurs_eur"]
    pts = [(dt.date.fromisoformat(d), c * fx) for d, c in j if d >= ab]
    pts[-1] = (pts[-1][0], v["kurs_usd"])
    fig, ax = plt.subplots(figsize=(12, 6.2), dpi=100)
    ax.plot([a for a, _ in pts], [b for _, b in pts], color=T, lw=3, zorder=5)
    x1 = pts[-1][0] + dt.timedelta(days=1)
    ys = []
    for z in (7, 6, 5, 4):
        fv = w["fcf"] / (z / 100); ys.append(fv)
        ax.axhline(fv, color=G, lw=2 if z == 5 else 1.2, ls="-" if z == 5 else "--", zorder=2)
        ax.text(pts[0][0], fv, f" {z} % Zielrendite: {de(fv)} $", va="bottom", fontsize=12, color=G, fontweight="bold" if z == 5 else "normal")
    ax.text(x1, pts[-1][1], f"Kurs {de(v['kurs_usd'])} $", va="center", fontsize=13, color=T, fontweight="bold")
    allv = ys + [p for _, p in pts]
    ax.set_ylim(min(allv) * 0.9, max(allv) * 1.08); ax.set_xlim(pts[0][0], pts[-1][0] + dt.timedelta(days=3))
    ax.grid(axis="y", color="#e8ecef"); ax.set_axisbelow(True)
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0, labelsize=12, colors=GR); ax.xaxis.set_major_formatter(md.DateFormatter("%d.%m."))
    fig.text(0.04, 0.93, f"{name}: Fair Value aus dem Free Cashflow", fontsize=22, fontweight="bold", color=T)
    fig.text(0.04, 0.875, f"Kurs der letzten vier Wochen in US-Dollar, Free Cashflow je Aktie {de(w['fcf'])} $ durch die Zielrendite", fontsize=13, color=GR)
    fig.text(0.04, 0.02, "Eigene Berechnung auf Basis der letzten vier Quartale, Kursdaten (aggregiert). Keine Anlageempfehlung.", fontsize=11, color=GR)
    fig.subplots_adjust(left=.06, right=.93, top=.82, bottom=.1); fig.savefig(out, facecolor="white"); plt.close()
    return w


def fan_kgv(sym, out, name, kgvs=(12, 15, 18, 21), basis=15):
    """Fächer für das Modell Gewinn je Aktie mal KGV."""
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt, matplotlib.dates as md
    w = werte(sym); v = w["v"]
    j = json.load(open(os.path.join(ROOT, "data", "firma-kurse", sym + ".json"), encoding="utf-8"))["kurse"]
    letzt = dt.date.fromisoformat(j[-1][0]); ab = (letzt - dt.timedelta(days=28)).isoformat()
    fx = v["kurs_usd"] / v["kurs_eur"]
    pts = [(dt.date.fromisoformat(d), c * fx) for d, c in j if d >= ab]
    pts[-1] = (pts[-1][0], v["kurs_usd"])
    fig, ax = plt.subplots(figsize=(12, 6.2), dpi=100)
    ax.plot([a for a, _ in pts], [b for _, b in pts], color=T, lw=3, zorder=5)
    ys = []
    for k in kgvs:
        fv = w["eps"] * k; ys.append(fv)
        ax.axhline(fv, color=G, lw=2 if k == basis else 1.2, ls="-" if k == basis else "--", zorder=2)
        ax.text(pts[0][0], fv, f" KGV {k}: {de(fv)} $", va="bottom", fontsize=12, color=G, fontweight="bold" if k == basis else "normal")
    ax.text(pts[-1][0] + dt.timedelta(days=1), pts[-1][1], f"Kurs {de(v['kurs_usd'])} $", va="center", fontsize=13, color=T, fontweight="bold")
    allv = ys + [p for _, p in pts]
    ax.set_ylim(min(allv) * 0.9, max(allv) * 1.08); ax.set_xlim(pts[0][0], pts[-1][0] + dt.timedelta(days=3))
    ax.grid(axis="y", color="#e8ecef"); ax.set_axisbelow(True)
    for s_ in ax.spines.values(): s_.set_visible(False)
    ax.tick_params(length=0, labelsize=12, colors=GR); ax.xaxis.set_major_formatter(md.DateFormatter("%d.%m."))
    fig.text(0.04, 0.93, f"{name}: Fair Value aus Gewinn mal KGV", fontsize=22, fontweight="bold", color=T)
    fig.text(0.04, 0.875, f"Kurs der letzten vier Wochen in US-Dollar, Gewinn je Aktie {de(w['eps'])} $ mal faires KGV (aktuell {de(v['kgv'],1)})", fontsize=13, color=GR)
    fig.text(0.04, 0.02, "Eigene Berechnung auf Basis der letzten vier Quartale, Kursdaten (aggregiert). Keine Anlageempfehlung.", fontsize=11, color=GR)
    fig.subplots_adjust(left=.06, right=.93, top=.82, bottom=.1); fig.savefig(out, facecolor="white"); plt.close()
    return w


def tabelle(syms):
    sl = json.load(open(os.path.join(ROOT, "data", "firmen-slugs.json")))
    zeilen = ["| Unternehmen | KGV | Dividendenrendite | Ausschüttung vom Free Cashflow | Fair Value (KGV 15) |", "|---|---|---|---|---|"]
    for s in syms:
        w = werte(s); v = w["v"]
        logo = s.lower().replace(".", "-")
        if not os.path.exists(os.path.join(ROOT, "assets", "logos", logo + ".png")):
            logo = s.split(".")[0].lower()
        fvt = f"{de(w['fvk'],0)} $ ({urteil(w['kurs'], w['fvk'])})" if w["fvk"] else "–"
        zeilen.append(f"| {{{{logo:{logo}}}}}[{v['name']}](/aktien-hub/{sl[s]}/) | {de(v['kgv'],1) if v.get('kgv') else '–'} | {de(v['rendite'])} % | {de(v['fcf_ausschuettung'],0) if v.get('fcf_ausschuettung') is not None else '–'} % | {fvt} |")
    return "\n".join(zeilen)


if __name__ == "__main__":
    if sys.argv[1] == "tabelle": print(tabelle(sys.argv[2:]))
    else:
        w = fan(sys.argv[1], sys.argv[2], sys.argv[3])
        print({k: (round(x, 2) if isinstance(x, float) else x) for k, x in w.items() if k != "v"}, urteil(w["kurs"], w["fv5"]), urteil(w["kurs"], w["fvk"]), urteil(w["kurs"], w["mitte"]))
