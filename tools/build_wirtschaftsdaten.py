"""Baut die Seite aktien-hub/wirtschaftsdaten/index.html aus data/wirtschaftsdaten/*.json.

Die Diagramme entstehen als SVG direkt im HTML (ohne JavaScript), damit sie auch ohne Skript erscheinen.
Kopf und Fuß stammen von der Methodik-Seite, damit die Seite gleich aussieht wie der Rest.
"""
import html, json, os, re
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEITE = os.path.join(ROOT, "aktien-hub", "wirtschaftsdaten", "index.html")
VORLAGE = os.path.join(ROOT, "ueber-uns", "methodik", "index.html")
GRUEN = "#1f7a4d"
GRAU = "#7a8b99"
ROT = "#b42318"
TITEL = "Wirtschaftsdaten: Zinsen, Inflation und Arbeitsmarkt in den USA"
BESCHREIBUNG = ("Leitzins der Fed, Inflation, Arbeitslosenquote und die neuesten Mitteilungen der US-Notenbank, "
                "mit Diagrammen aus FRED und den Fed-Feeds.")
KANONISCH = "https://dividenden-rechner.github.io/aktien-hub/wirtschaftsdaten/"


def lade(name):
    try:
        with open(os.path.join(ROOT, "data", "wirtschaftsdaten", name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def de(zahl, nk=2):
    s = f"{zahl:,.{nk}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def datum_de(iso):
    try:
        y, m, d = iso[:10].split("-")
        return f"{d}.{m}.{y}"
    except ValueError:
        return iso


MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]


def monat_de(iso):
    try:
        y, m = iso[:7].split("-")
        return f"{MONATE[int(m) - 1]} {y}"
    except (ValueError, IndexError):
        return iso


def yoy(werte):
    """Veränderung zum Vorjahresmonat in Prozent, bei Monatsreihen (12 Schritte zurück)."""
    out = []
    for i in range(12, len(werte)):
        d, v = werte[i]
        v0 = werte[i - 12][1]
        if v0:
            out.append([d, (v / v0 - 1) * 100])
    return out


def svg(linien, titel_y, nachkomma=1, jahre_schritt=2, hoehe=260):
    """linien: Liste aus (name, farbe, [[datum, wert], ...]). Gibt ein SVG-Diagramm zurück."""
    alle = [w for _, _, reihe in linien for _, w in reihe]
    if not alle:
        return ""
    lo, hi = min(alle), max(alle)
    if hi == lo:
        hi, lo = hi + 1, lo - 1
    pad = (hi - lo) * 0.08
    lo, hi = lo - pad, hi + pad
    breite, links, rechts, oben, unten = 720, 52, 14, 14, 34
    datums = sorted({d for _, _, reihe in linien for d, _ in reihe})
    t0 = date.fromisoformat(datums[0][:10]).toordinal()
    t1 = date.fromisoformat(datums[-1][:10]).toordinal()
    span = max(t1 - t0, 1)

    def x(d):
        return links + (date.fromisoformat(d[:10]).toordinal() - t0) / span * (breite - links - rechts)

    def y(v):
        return oben + (1 - (v - lo) / (hi - lo)) * (hoehe - oben - unten)

    teile = [f'<svg class="wd-chart" viewBox="0 0 {breite} {hoehe}" role="img" aria-label="{html.escape(titel_y)}" '
             f'preserveAspectRatio="xMidYMid meet" style="width:100%;height:auto;display:block">']
    for k in range(5):
        wert = lo + (hi - lo) * k / 4
        yy = y(wert)
        teile.append(f'<line x1="{links}" x2="{breite - rechts}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="currentColor" stroke-opacity=".15"/>')
        teile.append(f'<text x="{links - 6}" y="{yy + 4:.1f}" text-anchor="end" font-size="11" fill="currentColor" fill-opacity=".7">{de(wert, nachkomma)}</text>')
    jahre = sorted({d[:4] for d in datums})
    for j in jahre:
        if int(j) % jahre_schritt:
            continue
        xx = x(f"{j}-01-01") if f"{j}-01-01" >= datums[0] else None
        if xx is None:
            continue
        teile.append(f'<text x="{xx:.1f}" y="{hoehe - 10}" text-anchor="middle" font-size="11" fill="currentColor" fill-opacity=".7">{j}</text>')
    for name, farbe, reihe in linien:
        if not reihe:
            continue
        pfad = " ".join(("M" if i == 0 else "L") + f"{x(d):.1f},{y(w):.1f}" for i, (d, w) in enumerate(reihe))
        teile.append(f'<path d="{pfad}" fill="none" stroke="{farbe}" stroke-width="2" stroke-linejoin="round"/>')
    teile.append("</svg>")
    return "".join(teile)


def balken(werte, titel_y, hoehe=260):
    """Säulendiagramm für Monatswerte [[datum, wert], ...]; negative Werte rot."""
    if not werte:
        return ""
    alle = [w for _, w in werte] + [0]
    lo, hi = min(alle), max(alle)
    pad = (hi - lo) * 0.08 or 1
    lo, hi = lo - pad, hi + pad
    breite, links, rechts, oben, unten = 720, 52, 14, 14, 34
    n = len(werte)
    feld = (breite - links - rechts) / n

    def y(v):
        return oben + (1 - (v - lo) / (hi - lo)) * (hoehe - oben - unten)

    teile = [f'<svg class="wd-chart" viewBox="0 0 {breite} {hoehe}" role="img" aria-label="{html.escape(titel_y)}" '
             f'preserveAspectRatio="xMidYMid meet" style="width:100%;height:auto;display:block">']
    for k in range(5):
        wert = lo + (hi - lo) * k / 4
        yy = y(wert)
        teile.append(f'<line x1="{links}" x2="{breite - rechts}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="currentColor" stroke-opacity=".15"/>')
        teile.append(f'<text x="{links - 6}" y="{yy + 4:.1f}" text-anchor="end" font-size="11" fill="currentColor" fill-opacity=".7">{de(wert, 0)}</text>')
    y0 = y(0)
    for i, (d, w) in enumerate(werte):
        xx = links + i * feld + feld * 0.15
        top, h = (y(w), y0 - y(w)) if w >= 0 else (y0, y(w) - y0)
        farbe = GRUEN if w >= 0 else ROT
        teile.append(f'<rect x="{xx:.1f}" y="{top:.1f}" width="{feld * 0.7:.1f}" height="{max(h, 0.5):.1f}" fill="{farbe}">'
                     f'<title>{monat_de(d)}: {de(w, 0)} Tsd.</title></rect>')
        if d[5:7] in ("01", "07"):
            teile.append(f'<text x="{xx + feld * 0.35:.1f}" y="{hoehe - 10}" text-anchor="middle" font-size="11" fill="currentColor" fill-opacity=".7">'
                         f'{MONATE[int(d[5:7]) - 1][:3]} {d[2:4]}</text>')
    teile.append(f'<line x1="{links}" x2="{breite - rechts}" y1="{y0:.1f}" y2="{y0:.1f}" stroke="currentColor" stroke-opacity=".5"/>')
    teile.append("</svg>")
    return "".join(teile)


def legende(linien):
    return ('<p class="wd-legende" style="font-size:.85em;margin:.25em 0 .75em">' +
            " &nbsp; ".join(f'<span style="color:{f}">&#9632;</span> {html.escape(n)}' for n, f, _ in linien) + "</p>")


def reihe(fred, kennung):
    r = (fred or {}).get("reihen", {}).get(kennung)
    return r["werte"] if r else []


def letzter(werte):
    return werte[-1] if werte else None


def abschnitt(titel, inhalt, idn):
    return f'<section id="{idn}"><h2>{html.escape(titel)}</h2>{inhalt}</section>'


def kopf_und_fuss():
    with open(VORLAGE, encoding="utf-8") as f:
        t = f.read()
    kopf, _, rest = t.partition("<main class=\"wrap\"><article>")
    fuss = "</article></main>" + rest.split("</article></main>", 1)[1]
    kopf = re.sub(r"<title>.*?</title>", f"<title>{html.escape(TITEL)}</title>", kopf, count=1)
    kopf = re.sub(r'<meta name="description" content="[^"]*">',
                  f'<meta name="description" content="{html.escape(BESCHREIBUNG)}">', kopf, count=1)
    kopf = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{KANONISCH}">', kopf, count=1)
    kopf = re.sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{html.escape(TITEL)}">', kopf, count=1)
    kopf = re.sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{html.escape(BESCHREIBUNG)}">', kopf, count=1)
    kopf = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{KANONISCH}">', kopf, count=1)
    return kopf, fuss


def main():
    fred = lade("fred.json")
    meld = lade("fed-meldungen.json") or {"meldungen": []}
    stand = (fred or {}).get("stand") or (meld or {}).get("stand") or ""

    zins_o, zins_u, zins_f = reihe(fred, "DFEDTARU"), reihe(fred, "DFEDTARL"), reihe(fred, "DFF")
    inflation = yoy(reihe(fred, "CPIAUCSL"))
    arbeitslos = reihe(fred, "UNRATE")
    erst = reihe(fred, "ICSA")[-104:]
    beschaeftigte = reihe(fred, "PAYEMS")
    stellen = [[beschaeftigte[i][0], beschaeftigte[i][1] - beschaeftigte[i - 1][1]] for i in range(1, len(beschaeftigte))][-24:]
    lohn = yoy(reihe(fred, "CES0500000003"))

    teile = []
    teile.append('<nav class="crumbs" aria-label="Brotkrumen"><a href="../../">Start</a> › '
                 '<a href="../">Aktien-Hub</a> › <span aria-current="page">Wirtschaftsdaten</span></nav>')
    teile.append(f"<h1>{html.escape(TITEL)}</h1>")
    if stand:
        teile.append(f'<p class="wd-stand" style="font-size:.9em;opacity:.8">Stand: {datum_de(stand)}</p>')
    teile.append("<p>Diese Seite sammelt die Daten, auf die wir uns bei Zins- und Konjunkturthemen stützen: "
                 "den Leitzins der US-Notenbank, die Inflation, den Arbeitsmarkt und die neuesten Mitteilungen der Fed. "
                 "Die Diagramme werden bei jedem Datenlauf neu gebaut.</p>")

    if not fred:
        teile.append('<p class="note">Die FRED-Daten sind noch nicht geladen. Sobald der Datenlauf mit dem FRED-Schlüssel gelaufen ist, erscheinen die Diagramme hier.</p>')

    # Zinsen
    zins_inhalt = ""
    if zins_o and zins_u:
        linien = [("Obere Grenze", GRUEN, zins_o), ("Untere Grenze", GRAU, zins_u)]
        if zins_f:
            linien.append(("Effektiver Tagesgeldsatz", "#c2410c", zins_f))
        o, u = letzter(zins_o), letzter(zins_u)
        zins_inhalt = (f"<p>Die Zielspanne der Fed liegt laut FRED derzeit bei {de(u[1])} bis {de(o[1])} Prozent "
                       f"(Stand {datum_de(o[0])}). Die Grenzen ändern sich nur an den Entscheidungstagen der Notenbank.</p>"
                       + svg(linien, "Zielspanne des Leitzinses der Fed in Prozent") + legende(linien))
    teile.append(abschnitt("Leitzins der Fed", zins_inhalt or "<p>Keine Daten.</p>", "zinsen"))

    # Inflation
    inf_inhalt = ""
    if inflation:
        l = letzter(inflation)
        inf_inhalt = (f"<p>Die Verbraucherpreise in den USA lagen im Vergleich zum Vorjahresmonat um {de(l[1])} Prozent höher "
                      f"(Stand {monat_de(l[0])}).</p>"
                      + svg([("Inflation zum Vorjahresmonat", GRUEN, inflation)], "Inflation USA in Prozent zum Vorjahresmonat")
                      + legende([("Inflation zum Vorjahresmonat", GRUEN, inflation)]))
    teile.append(abschnitt("Inflation", inf_inhalt or "<p>Keine Daten.</p>", "inflation"))

    # Arbeitsmarkt
    arb_inhalt = ""
    if stellen:
        l = letzter(stellen)
        schnitt = sum(w for _, w in stellen[-3:]) / len(stellen[-3:])
        verb = (f"kamen {de(l[1], 0)} Tausend Stellen hinzu" if l[1] > 0 else
                f"gingen {de(-l[1], 0)} Tausend Stellen verloren" if l[1] < 0 else "blieb die Zahl der Stellen gleich")
        arb_inhalt += (f"<p>Im {monat_de(l[0])} {verb} (Beschäftigte außerhalb der Landwirtschaft, erste Schätzung des "
                       f"Bureau of Labor Statistics). Im Schnitt der letzten drei Monate waren es {de(schnitt, 0)} Tausend pro Monat. "
                       "Die Vormonate werden oft noch korrigiert.</p>"
                       + balken(stellen, "Neue Stellen pro Monat in Tausend (USA)")
                       + legende([("Stellenaufbau (Tausend)", GRUEN, stellen), ("Stellenabbau (Tausend)", ROT, stellen)]))
    if arbeitslos:
        l = letzter(arbeitslos)
        arb_inhalt += (f"<p>Die Arbeitslosenquote in den USA liegt bei {de(l[1], 1)} Prozent (Stand {monat_de(l[0])}).</p>"
                       + svg([("Arbeitslosenquote", GRUEN, arbeitslos)], "Arbeitslosenquote USA in Prozent")
                       + legende([("Arbeitslosenquote", GRUEN, arbeitslos)]))
    if erst:
        l = letzter(erst)
        arb_inhalt += (f"<p>Die Erstanträge auf Arbeitslosengeld lagen in der letzten Woche bei {de(l[1] / 1000, 0)} Tausend "
                       f"(Stand {datum_de(l[0])}).</p>"
                       + svg([("Erstanträge (Tausend)", GRAU, [[d, w / 1000] for d, w in erst])], "Erstanträge auf Arbeitslosengeld in Tausend", nachkomma=0, jahre_schritt=1)
                       + legende([("Erstanträge (Tausend)", GRAU, erst)]))
    if lohn:
        l = letzter(lohn)
        lohn_roh = letzter(reihe(fred, "CES0500000003"))
        linien = [("Stundenlohn zum Vorjahresmonat", GRUEN, lohn)]
        if inflation:
            linien.append(("Inflation zum Vorjahresmonat", GRAU, [p for p in inflation if p[0] >= lohn[0][0]]))
        arb_inhalt += (f"<p>Der durchschnittliche Stundenlohn lag bei {de(lohn_roh[1])} US-Dollar, {de(l[1], 1)} Prozent mehr "
                       f"als ein Jahr zuvor (Stand {monat_de(l[0])}). Liegt die Linie über der Inflation, steigen die Löhne real.</p>"
                       + svg(linien, "Stundenlohn und Inflation USA in Prozent zum Vorjahresmonat")
                       + legende(linien))
    teile.append(abschnitt("Arbeitsmarkt", arb_inhalt or "<p>Keine Daten.</p>", "arbeitsmarkt"))

    # Fed-Meldungen
    liste = (meld or {}).get("meldungen", [])[:25]
    if liste:
        zeilen = "".join(
            f'<li><span style="opacity:.75">{datum_de(m["datum"])}</span> · <span style="font-size:.85em">{html.escape(m["quelle"])}</span><br>'
            f'<a href="{html.escape(m["link"])}" rel="noopener" target="_blank">{html.escape(m["titel"])}</a></li>'
            for m in liste)
        meld_inhalt = f'<ul class="wd-meldungen" style="list-style:none;padding:0">{zeilen}</ul>'
    else:
        meld_inhalt = "<p>Noch keine Meldungen geladen.</p>"
    teile.append(abschnitt("Neueste Mitteilungen der Fed", meld_inhalt, "fed-meldungen"))

    teile.append('<details class="wd-quellen" style="font-size:.85em;color:' + GRUEN + ';margin-top:1.5em">'
                 '<summary>Quellen</summary>'
                 '<ul><li>FRED, Federal Reserve Bank of St. Louis: <a href="https://fred.stlouisfed.org/" rel="noopener">fred.stlouisfed.org</a> '
                 '(Zielspanne DFEDTARU/DFEDTARL, Tagesgeldsatz DFF, Verbraucherpreise CPIAUCSL, Arbeitslosenquote UNRATE, Erstanträge ICSA, Beschäftigte PAYEMS, Stundenlohn CES0500000003)</li>'
                 '<li>Board of Governors der Federal Reserve: <a href="https://www.federalreserve.gov/feeds/feeds.htm" rel="noopener">RSS-Feeds</a></li></ul>'
                 '<p>Inflation ist die Veränderung zum Vorjahresmonat, berechnet aus dem Verbraucherpreisindex. Der Stellenaufbau ist die Veränderung der Beschäftigtenzahl zum Vormonat.</p></details>')
    teile.append('<p class="note"><strong>Hinweis:</strong> Diese Seite dient der allgemeinen Information und ist keine Anlage-, Steuer- oder Rechtsberatung.</p>')

    kopf, fuss = kopf_und_fuss()
    seite = kopf + '<main class="wrap"><article>' + "\n".join(teile) + fuss
    os.makedirs(os.path.dirname(SEITE), exist_ok=True)
    with open(SEITE, "w", encoding="utf-8") as f:
        f.write(seite)
    print("Wirtschaftsdaten-Seite geschrieben:", os.path.relpath(SEITE, ROOT))


if __name__ == "__main__":
    main()
