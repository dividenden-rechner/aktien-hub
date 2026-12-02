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
