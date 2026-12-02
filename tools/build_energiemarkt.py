#!/usr/bin/env python3
"""Seite 'Energiemarkt' (energiemarkt/index.html) aus den eigenen Reihen in data/energie/*.json.
Kopf und Fuss kommen von einer bestehenden Seite (ranglisten/index.html), damit Menue und Stil gleich bleiben.
Zunaechst nur Testseite: noindex, und der Ordner gehoert nicht auf Strato (tools/deploy_strato.py, SKIP_DIRS)."""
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


def de(v, dez=None):
    if dez is None:
        dez = 0 if abs(v) >= 1000 else (1 if abs(v) >= 100 else 2)
    s = f"{v:,.{dez}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def datum(p):
    if re.match(r"^\d{4}-S[12]$", p):
        return f"{p[-1]}. Halbjahr {p[:4]}"
    t = p.split("-")
    return ".".join(reversed(t))


def spark(pts, freq):
    v = [p[1] for p in pts[-N_SPARK.get(freq, 52):]]
    if len(v) < 2:
        return ""
    lo, hi = min(v), max(v)
    rng = (hi - lo) or 1
    xy = " ".join(f"{i * 100 / (len(v) - 1):.1f},{26 - (x - lo) * 24 / rng:.1f}" for i, x in enumerate(v))
    return (f'<svg class="sp" viewBox="0 0 100 28" preserveAspectRatio="none" role="img" aria-label="Verlauf"><polyline fill="none" stroke="#2f9e5b" stroke-width="2" '
            f'vector-effect="non-scaling-stroke" stroke-linejoin="round" stroke-linecap="round" points="{xy}"/></svg>')


def zeile(sid):
    p = f"data/energie/{sid}.json"
    if not os.path.exists(p):
        return ""
    d = json.load(open(p, encoding="utf-8"))
    a, b = d["letzter"], d["vorher"]
    delta = a - b
    pct = (delta / b * 100) if b else 0
    pfeil = "–" if abs(delta) < 1e-9 else ("▲" if delta > 0 else "▼")
    dez = 0 if abs(a) >= 1000 else (1 if abs(a) >= 100 or d["einheit"].startswith(("Prozent", "Gigawatt")) else 2)
    if sid in ("benzin", "diesel"):
        dez = 3
    aend = f'{pfeil} {de(abs(pct), 1)} %' if pfeil != "–" else "unverändert"
    prog = " (Prognose)" if sid.startswith("prognose") else ""
    return (f'<tr><td class="n"><b>{html.escape(d["name"])}</b><span class="u">{html.escape(d["einheit"])} · Stand {datum(d["stand"])}{prog}</span></td>'
            f'<td class="v">{de(a, dez)}</td><td class="c">{aend}</td><td class="s">{spark(d["punkte"], d["frequenz"])}</td></tr>')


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
            out.append((dt.group(0)[6:], f'<li><a href="../{"vorschau" if vor else "news"}/{slug}/">{html.escape(ti.group(1))}</a> <span class="mt">· {dt.group(3)}.{dt.group(2)}.{dt.group(1)}</span></li>'))
    return [o[1] for o in sorted(out, key=lambda x: x[0], reverse=True)[:8]]


def main():
    tpl = open("ranglisten/index.html", encoding="utf-8").read()
    kopf, rest = tpl.split('<main class="wrap">', 1)
    fuss = "<footer" + rest.split("<footer", 1)[1]
    kopf = re.sub(r"<title>.*?</title>", f"<title>{html.escape(TITEL)}</title>", kopf)
    kopf = re.sub(r'(<meta name="description" content=")[^"]*"', rf'\g<1>{html.escape(BESCHR)}"', kopf)
    kopf = re.sub(r'(<meta property="og:title" content=")[^"]*"', rf'\g<1>{html.escape(TITEL)}"', kopf)
    kopf = re.sub(r'(<meta property="og:description" content=")[^"]*"', rf'\g<1>{html.escape(BESCHR)}"', kopf)
    kopf = kopf.replace(BASE + "ranglisten/", BASE + "energiemarkt/")
    kopf = re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex,nofollow">', kopf)
    kopf = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', "", kopf, flags=re.S)
    idx = json.load(open("data/energie/index.json", encoding="utf-8"))
    stand = idx.get("stand", "")
    css = ("<style>.em h2{margin:28px 0 8px;font-size:1.15rem}.em table{width:100%;border-collapse:collapse;table-layout:fixed}"
           ".em th{font-size:.72rem;text-transform:uppercase;letter-spacing:.04em;color:var(--mut,#5d6b78);text-align:right;padding:6px 6px;border-bottom:1px solid var(--line,#dfe5ea)}"
           ".em th:first-child{text-align:left}.em td{padding:9px 6px;border-bottom:1px solid var(--line,#dfe5ea);vertical-align:middle;font-size:.92rem}"
           ".em td.n{width:47%;text-align:left}.em td.n b{display:block;font-weight:600;line-height:1.25}.em .u{display:block;font-size:.76rem;color:var(--mut,#5d6b78);margin-top:2px}"
           ".em td.v{text-align:right;font-weight:600;white-space:nowrap;width:16%}.em td.c{text-align:right;white-space:nowrap;font-size:.82rem;color:var(--mut,#5d6b78);width:16%}"
           ".em td.s{width:21%;padding-left:12px}.em svg.sp{width:100%;height:28px;display:block}.em .mt{color:var(--mut,#5d6b78);font-size:.85rem}"
           ".em ul{padding-left:18px}.em li{margin:6px 0}.em .qu{font-size:.82rem;color:var(--mut,#5d6b78);margin-top:22px}"
           "@media(max-width:560px){.em td.n{width:44%}.em td.s{width:18%}.em td.c{font-size:.74rem}.em td{font-size:.86rem;padding:8px 4px}}</style>")
    o = kopf + '<main class="wrap em">\n' + css + f'\n<nav class="crumbs" aria-label="Brotkrumen"><a href="../">Start</a> › <span aria-current="page">Energiemarkt</span></nav>\n'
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
    os.makedirs("energiemarkt", exist_ok=True)
    open("energiemarkt/index.html", "w", encoding="utf-8").write(o + fuss)
    print("Seite geschrieben: energiemarkt/index.html")


if __name__ == "__main__":
    main()
