#!/usr/bin/env python3
"""Seite 'Energiemarkt' (aktien-hub/energie-markt/index.html) aus den eigenen Reihen in data/energie/*.json.
Kopf und Fuss kommen von einer bestehenden Seite (ranglisten/index.html), damit Menue und Stil gleich bleiben.
Seite liegt im Aktien-Hub: aktien-hub/energie-markt/."""
import datetime, glob, html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
BASE = "https://dividenden-rechner.github.io/aktien-hub/"
TITEL = "Energiemarkt: Öl, Gas und Strom in den USA und Europa"
BESCHR = "Aktuelle Zahlen zum Energiemarkt: Ölpreise, Lagerbestände, Gasspeicher, Strompreise und Stromerzeugung mit Verlauf, täglich aus den Datenreihen des Aktien-Hubs."
GRUPPEN = [
    ("USA", "Öl, Benzin, Gas und Strom in den USA", ["wti", "brent", "benzin", "diesel", "rohoel-lager", "rohoel-produktion", "raffinerie-auslastung",
                                                     "henry-hub", "erdgas-speicher", "strompreis", "kernkraft-ausfall", "prognose-brent", "prognose-henry-hub"]),
    ("Europa", "Gas und Strom in Europa", ["gasspeicher-eu", "gasspeicher-de", "strom-de", "strom-fr", "strom-es", "strom-it", "wind-de", "solar-de",
                                           "braunkohle-de", "erdgas-strom-de", "haushaltsstrom-de"]),
]
VOR = {"daily": "Vortag", "weekly": "Vorwoche", "monthly": "Vormonat", "semiannual": "Vorhalbjahr"}
N_SPARK = {"daily": 90, "weekly": 52, "monthly": 24, "semiannual": 10}


import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from energie_block import de, datum, spark, zeile as _zeile, CSS


def zeile(sid):
    return _zeile(sid)


LAENDER = [("strom-de", "Deutschland"), ("strom-fr", "Frankreich"), ("strom-es", "Spanien"), ("strom-it", "Italien (Norden)"), ("strom-nl", "Niederlande"),
           ("strom-be", "Belgien"), ("strom-at", "Österreich"), ("strom-pl", "Polen"), ("strom-ch", "Schweiz"), ("strom-dk", "Dänemark (West)"),
           ("strom-no", "Norwegen (Süd)"), ("strom-se", "Schweden (Mitte)"), ("strom-gb", "Großbritannien")]
FARBEN = ["#2f9e5b", "#3a6ea5", "#c8553d", "#8a6fb0", "#d09b1c", "#2a9db0", "#b5527b", "#6b7b3a", "#4b5563", "#e07b39", "#1f7a8c", "#9a3b3b", "#5b8def"]


def laendervergleich():
    serien = []
    for sid, land in LAENDER:
        p = f"data/energie/{sid}.json"
        if os.path.exists(p):
            d = json.load(open(p, encoding="utf-8"))
            serien.append((sid, land, d["punkte"]))
    if len(serien) < 2:
        return ""
    de_pts = dict(next((x[2] for x in serien if x[0] == "strom-de"), []))
    stand = max(x[2][-1][0] for x in serien)
    rows, daten = [], {}
    for i, (sid, land, pts) in enumerate(serien):
        v = [x[1] for x in pts]
        a = v[-1]
        m7 = sum(v[-7:]) / len(v[-7:])
        m30 = sum(v[-30:]) / len(v[-30:])
        de7 = [de_pts[k] for k, _ in pts[-7:] if k in de_pts]
        abst = (m7 - sum(de7) / len(de7)) if de7 else None
        rows.append((land, a, m7, m30, abst, pts[-1][0]))
        daten[sid] = {"n": land, "c": FARBEN[i % len(FARBEN)], "p": [[k, x] for k, x in pts[-120:]]}
    rows.sort(key=lambda r: r[1])
    t = ""
    for land, a, m7, m30, abst, st in rows:
        ab = "–" if abst is None else (("+" if abst > 0 else "−") + de(abs(abst), 1) if abs(abst) >= 0.05 else "±0")
        t += (f'<tr><td class="n"><b>{html.escape(land)}</b><span class="u">Stand {datum(st)}</span></td><td class="v" data-v="{a:.2f}">{de(a, 1)}</td>'
              f'<td class="v" data-v="{m7:.2f}">{de(m7, 1)}</td><td class="v" data-v="{m30:.2f}">{de(m30, 1)}</td>'
              f'<td class="v" data-v="{abst if abst is not None else 0:.2f}">{ab}</td></tr>')
    boxen = "".join(f'<label class="lb"><input type="checkbox" value="{sid}"{" checked" if sid in ("strom-de", "strom-fr", "strom-gb") else ""}><span class="dot" style="background:{daten[sid]["c"]}"></span>{html.escape(daten[sid]["n"])}</label>'
                    for sid, _, _ in serien)
    js = ('<script type="application/json" id="lv-data">' + json.dumps(daten, ensure_ascii=False, separators=(",", ":")) + '</script><script src="../../assets/energie-vergleich.js" defer></script>')
    css2 = ("<style>.lv .lb{display:inline-flex;align-items:center;gap:6px;margin:4px 14px 4px 0;font-size:.88rem;cursor:pointer}.lv .dot{width:10px;height:10px;border-radius:50%;display:inline-block}"
            ".lv svg#lv-svg{width:100%;height:auto;display:block;margin-top:8px}.lv .ax{font-size:.78rem;color:var(--mut,#5d6b78);margin:2px 0 0}.lv th[data-a=\"1\"]::after{content:\" ▲\"}</style>")
    return (f'<div class="lv">{css2}<h2>Ländervergleich: Strompreis im Großhandel</h2><p class="mt">Euro je Megawattstunde, Tagesmittel. Länder auswählen, die Linien zeigen die letzten 120 Tage. '
            f'Die Tabelle lässt sich über die Spaltenköpfe sortieren.</p><div id="lv-box">{boxen}</div>'
            f'<svg id="lv-svg" viewBox="0 0 640 240" role="img" aria-label="Strompreis im Ländervergleich"></svg><p class="ax" id="lv-ax"></p>'
            f'<table id="lv-tab"><thead><tr><th>Land</th><th>Aktuell</th><th>Ø 7 Tage</th><th>Ø 30 Tage</th><th>Abstand zu D (7 T.)</th></tr></thead><tbody>{t}</tbody></table>'
            f'<p class="qu">Abstand: Durchschnitt der letzten 7 Tage minus Deutschland, in Euro je Megawattstunde. Börsenpreise für den Folgetag (Day-Ahead) je Gebotszone: Italien Norden, Dänemark West, Norwegen Süd, Schweden Mitte. '
            f'Großbritannien: Market-Index-Preis von Elexon, mit EZB-Kursen von Pfund in Euro umgerechnet (kein Day-Ahead-Preis, daher nur bedingt mit den übrigen Ländern vergleichbar). Stand: {datum(stand)}.</p>{js}</div>')


def meldungen():
    out = []
    for f in sorted(glob.glob("content/magazin/*/*.md"), reverse=True):
        t = open(f, encoding="utf-8").read(2500)
        if 'quelle_name: "U.S. Energy Information' not in t or re.search(r"^draft:\s*true", t, re.M):
            continue
        ti = re.search(r'^title:\s*"(.*)"\s*$', t, re.M)
        dt = re.search(r"^date:\s*(\d{4})-(\d{2})-(\d{2})", t, re.M)
        slug = os.path.basename(f)[:-3].split("-", 1)[-1]
        vor = re.search(r"^vorschau:\s*(ja|true)", t, re.M)
        if ti and dt:
            out.append((dt.group(0)[6:], f'<li><a href="../../{"vorschau" if vor else "news"}/{slug}/">{html.escape(ti.group(1))}</a> <span class="mt">· {dt.group(3)}.{dt.group(2)}.{dt.group(1)}</span></li>'))
    return [o[1] for o in sorted(out, key=lambda x: x[0], reverse=True)[:8]]


def main():
    tpl = open("ranglisten/index.html", encoding="utf-8").read()
    kopf, rest = tpl.split('<main class="wrap">', 1)
    fuss = "<footer" + rest.split("<footer", 1)[1]
    kopf = re.sub(r"<title>.*?</title>", f"<title>{html.escape(TITEL)}</title>", kopf)
    kopf = re.sub(r'(<meta name="description" content=")[^"]*"', rf'\g<1>{html.escape(BESCHR)}"', kopf)
    kopf = re.sub(r'(<meta property="og:title" content=")[^"]*"', rf'\g<1>{html.escape(TITEL)}"', kopf)
    kopf = re.sub(r'(<meta property="og:description" content=")[^"]*"', rf'\g<1>{html.escape(BESCHR)}"', kopf)
    kopf = kopf.replace(BASE + "ranglisten/", BASE + "aktien-hub/energie-markt/")
    kopf = re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large,max-video-preview:-1">', kopf)
    kopf = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', "", kopf, flags=re.S)
    kopf = kopf.replace('="../', '="../../'); fuss = fuss.replace('="../', '="../../')
    idx = json.load(open("data/energie/index.json", encoding="utf-8"))
    stand = idx.get("stand", "")
    css = CSS
    o = kopf + '<main class="wrap em">\n' + css + f'\n<nav class="crumbs" aria-label="Brotkrumen"><a href="../../">Start</a> › <a href="../">Aktien-Hub</a> › <span aria-current="page">Energiemarkt</span></nav>\n'
    o += f"<h1>{html.escape(TITEL)}</h1>\n<p>Ölpreise, Lagerbestände, Gasspeicher, Strompreise und Stromerzeugung. Die Zahlen kommen aus eigenen Datenreihen, die der Aktien-Hub regelmäßig fortschreibt. Die Grafik zeigt jeweils den jüngsten Zeitraum.</p>\n"
    o += laendervergleich()
    for _, ueber, ids in GRUPPEN:
        rows = "".join(zeile(i) for i in ids)
        if rows:
            o += f'<h2>{html.escape(ueber)}</h2>\n<table><thead><tr><th>Reihe</th><th>Aktuell</th><th>Änderung</th><th>Verlauf</th></tr></thead><tbody>{rows}</tbody></table>\n'
    m = meldungen()
    if m:
        o += "<h2>Neueste Energie-Meldungen</h2>\n<ul>" + "".join(m) + "</ul>\n"
    o += ('<p class="qu">Änderung: Veränderung gegenüber dem vorherigen Wert der Reihe (Tag, Woche, Monat oder Halbjahr, je nach Reihe). '
          "Quellen: U.S. Energy Information Administration (EIA), Gas Infrastructure Europe (AGSI+), Energy-Charts (Fraunhofer ISE), Bundesnetzagentur (SMARD), Eurostat. "
          f"Datenstand des letzten Laufs: {html.escape(stand)}.</p>\n</main>\n")
    os.makedirs("aktien-hub/energie-markt", exist_ok=True)
    open("aktien-hub/energie-markt/index.html", "w", encoding="utf-8").write(o + fuss)
    print("Seite geschrieben: aktien-hub/energie-markt/index.html")


if __name__ == "__main__":
    main()
