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


LV_CSS = ("<style>.lv .wrap-t{overflow-x:auto;-webkit-overflow-scrolling:touch;border:1px solid var(--line,#dfe5ea);border-radius:6px}.lv table{table-layout:auto;min-width:100%;border-collapse:separate;border-spacing:0}"
          ".lv th{font-size:.76rem;text-transform:none;letter-spacing:0;padding:8px 8px;color:var(--ink,#14202b);font-weight:600}.lv thead th{background:#f1f7f3;text-align:right;position:sticky;top:0;white-space:nowrap}"
          ".lv th.lh,.lv thead th:first-child{position:sticky;left:0;background:#fff;text-align:left;white-space:normal;z-index:2;min-width:108px;border-right:1px solid var(--line,#dfe5ea);font-weight:500}"
          ".lv thead th:first-child{background:#f1f7f3;font-weight:600}.lv td.v{text-align:right;white-space:nowrap;padding:8px 8px;font-variant-numeric:tabular-nums;font-size:.86rem;border-bottom:1px solid var(--line,#dfe5ea)}"
          ".lv th.lh{border-bottom:1px solid var(--line,#dfe5ea)}.lv td.na{color:#b0b9c1}.lv tr.gh th{background:#fafcfb;text-align:left;position:static;font-size:.8rem;border-bottom:1px solid var(--line,#dfe5ea)}"
          ".lv tr.gh .u{font-weight:400;color:var(--mut,#5d6b78);margin-left:6px}.lv .ctl{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 10px}"
          ".lv .ctl button,.lv .bt button{font:600 .76rem/1 inherit;border:1px solid var(--acc,#2f9e5b);background:#fff;color:var(--acc,#2f9e5b);border-radius:4px;padding:7px 10px;cursor:pointer}"
          ".lv .ctl button.on,.lv .bt button.on{background:var(--acc,#2f9e5b);color:#fff}.lv #lv-chart{margin-top:12px;padding:12px;border:1px solid var(--line,#dfe5ea);border-radius:6px;background:#fafcfb}"
          ".lv #lv-chart h3{margin:0 0 6px;font-size:1rem}.lv .chart svg{width:100%;height:auto;display:block}.lv .lg{display:flex;flex-wrap:wrap;gap:4px 14px;margin-top:6px;font-size:.8rem}"
          ".lv .lg i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px}.lv .ft{font-size:.8rem;color:var(--mut,#5d6b78);margin:4px 0 8px}"
          ".lv th.kk{cursor:pointer;text-decoration:underline dotted}.lv td.v.sel,.lv th.sel{background:#e6f3ea}.lv .hint{font-size:.78rem;color:var(--mut,#5d6b78);margin:6px 0 0}"
          ".lv td.n1{font-weight:600}</style>")
SPALTEN = [("DE", "Deutschland"), ("US", "USA"), ("GB", "Großbritannien"), ("FR", "Frankreich"), ("ES", "Spanien"), ("IT", "Italien"), ("NL", "Niederlande"),
           ("BE", "Belgien"), ("AT", "Österreich"), ("PL", "Polen"), ("CH", "Schweiz"), ("DK", "Dänemark"), ("NO", "Norwegen"), ("SE", "Schweden"), ("EU", "EU gesamt")]
FARBEN = {"DE": "#2f9e5b", "US": "#3a6ea5", "GB": "#c8553d", "FR": "#8a6fb0", "ES": "#d09b1c", "IT": "#2a9db0", "NL": "#b5527b", "BE": "#6b7b3a",
          "AT": "#e07b39", "PL": "#9a3b3b", "CH": "#1f7a8c", "DK": "#4b5563", "NO": "#5b8def", "SE": "#a3a33a", "EU": "#14202b"}
def _nahe(pts, tage):
    """Wert, der dem Stichtag (letzter Stand minus tage) am naechsten liegt (Tagesreihen)."""
    z = datetime.date.fromisoformat(pts[-1][0]) - datetime.timedelta(days=tage)
    best = min(pts, key=lambda p: abs((datetime.date.fromisoformat(p[0]) - z).days))
    return best[1] if abs((datetime.date.fromisoformat(best[0]) - z).days) <= 4 else None


def _pct(a, b):
    return None if (a is None or not b) else (a / b - 1) * 100


# Gruppen: (Kennung, Titel, Einheit, Reihen-Kuerzel je Land, Nachkommastellen, Spalten: (Kennung, Titel, Format, Funktion(punkte, k)))
GRUPPEN_V = [
    ("strom-gh", "Strompreis Großhandel", "Euro je Megawattstunde, Tagesmittel", lambda c: f"strom-{c.lower()}" if c not in ("US", "EU") else None, 1, [
        ("akt", "Aktuell", "num", lambda p, k: p[-1][1]),
        ("m7", "Ø 7 Tage", "num", lambda p, k: sum(x[1] for x in p[-7:]) / len(p[-7:])),
        ("m30", "Ø 30 Tage", "num", lambda p, k: sum(x[1] for x in p[-30:]) / len(p[-30:])),
        ("c30", "Änderung zu vor 30 Tagen", "pct", lambda p, k: _pct(p[-1][1], _nahe(p, 30)) if len(p) > 35 else None)]),
    ("strom-hh", "Strompreis Haushalte", "Cent je Kilowattstunde, inkl. Steuern", lambda c: (f"haushaltsstrom-{c.lower()}" if c not in ("GB", "EU") else None), 1, [
        ("akt", "Aktuell", "num", lambda p, k: p[-1][1]),
        ("vj", "Vor einem Jahr", "num", lambda p, k: p[-3][1] if (k == "semi" and len(p) >= 3) else (p[-13][1] if len(p) >= 13 else None)),
        ("cvj", "Änderung zum Vorjahr", "pct", lambda p, k: _pct(p[-1][1], p[-3][1] if (k == "semi" and len(p) >= 3) else (p[-13][1] if len(p) >= 13 else None)))]),
    ("gas", "Gasspeicher Füllstand", "Prozent der Kapazität", lambda c: {"EU": "gasspeicher-eu"}.get(c, f"gasspeicher-{c.lower()}" if c not in ("US", "GB", "CH", "NO", "SE") else None), 1, [
        ("akt", "Aktuell", "num", lambda p, k: p[-1][1]),
        ("v30", "Vor 30 Tagen", "num", lambda p, k: _nahe(p, 30) if len(p) > 35 else None),
        ("d30", "Änderung seit 30 Tagen (Prozentpunkte)", "pp", lambda p, k: (p[-1][1] - _nahe(p, 30)) if (len(p) > 35 and _nahe(p, 30) is not None) else None),
        ("vj", "Vor einem Jahr", "num", lambda p, k: _nahe(p, 365) if len(p) > 370 else None),
        ("dvj", "Abstand zum Vorjahr (Prozentpunkte)", "pp", lambda p, k: (p[-1][1] - _nahe(p, 365)) if (len(p) > 370 and _nahe(p, 365) is not None) else None)]),
]


def fmt_zelle(v, f, dez):
    if v is None:
        return None
    if f == "pct":
        return ("+" if v > 0.05 else ("−" if v < -0.05 else "±")) + (de(abs(v), 1) + " %" if abs(v) >= 0.05 else "0 %")
    if f == "pp":
        return ("+" if v > 0.05 else ("−" if v < -0.05 else "±")) + (de(abs(v), 1) if abs(v) >= 0.05 else "0")
    return de(v, dez)


def vergleichsmatrix():
    fx = {}
    if os.path.exists("data/energie/fx.json"):
        fx = json.load(open("data/energie/fx.json", encoding="utf-8"))
    gruppen = []
    for gid, titel, einh, f, dez, spalten in GRUPPEN_V:
        hist, stand, cols = {}, {}, [{"id": c[0], "t": c[1], "f": c[2], "v": {}, "s": {}} for c in spalten]
        for cc, _ in SPALTEN:
            sid = "haushaltsstrom-us" if (cc == "US" and gid == "strom-hh") else f(cc)
            if not sid or not os.path.exists(f"data/energie/{sid}.json"):
                continue
            d = json.load(open(f"data/energie/{sid}.json", encoding="utf-8"))
            k = fx.get("USD_EUR", 0) if (cc == "US" and gid == "strom-hh") else 1
            if not k:
                continue
            pts = [[x[0], x[1] * k] for x in d["punkte"]]
            art = "semi" if d["frequenz"] == "semiannual" else d["frequenz"]
            hist[cc] = [[x[0], round(x[1], 2)] for x in (pts[-120:] if d["frequenz"] == "daily" else pts[-10:])]
            for col, sp in zip(cols, spalten):
                try:
                    v = sp[3](pts, art)
                except Exception:
                    v = None
                if v is not None:
                    col["v"][cc] = round(v, 3)
                    col["s"][cc] = d["stand"]
        gruppen.append({"id": gid, "t": titel, "u": einh, "d": dez, "cols": cols, "h": hist})
    daten = {"g": gruppen, "sp": [[c, n, FARBEN[c]] for c, n in SPALTEN]}
    # Server-Ausgabe (ohne JavaScript): Kennzahlen links, Laender oben
    kopf = "".join(f'<th scope="col">{html.escape(n)}</th>' for _, n in SPALTEN)
    tab = ""
    for g in gruppen:
        tab += f'<tr class="gh"><th colspan="{len(SPALTEN) + 1}">{html.escape(g["t"])} <span class="u">{html.escape(g["u"])}</span></th></tr>'
        for col in g["cols"]:
            cells = "".join((f'<td class="v" title="Stand {datum(col["s"][cc])}">{fmt_zelle(col["v"][cc], col["f"], g["d"])}</td>' if cc in col["v"] else '<td class="v na">–</td>') for cc, _ in SPALTEN)
            tab += f'<tr><th scope="row" class="lh">{html.escape(col["t"])}</th>{cells}</tr>'
    js = ('<script type="application/json" id="lv-data">' + json.dumps(daten, ensure_ascii=False, separators=(",", ":")) +
          '</script><script src="../../assets/energie-vergleich.js" defer></script>')
    fn = ((f'USA: Haushaltsstrom in US-Cent, mit dem EZB-Kurs {de(fx.get("USD_EUR", 0), 4)} (Stand {datum(fx.get("stand", ""))}) in Euro-Cent umgerechnet. ') if fx.get("USD_EUR") else "") + (
          "Großbritannien: Großhandel nach Market-Index-Preis (Elexon) in Euro umgerechnet; Eurostat liefert für Großbritannien keine Haushaltspreise. "
          "Italien, Dänemark, Norwegen und Schweden: eine Gebotszone (Norden, West, Süd, Mitte). Haushaltsstrom wird halbjährlich gemeldet. "
          "Gasspeicher: für die USA, Großbritannien, Schweiz, Norwegen und Schweden liegt keine vergleichbare Reihe vor. „–“: keine Reihe vorhanden.")
    return (f'<div class="lv"><h2>Länder im Vergleich</h2><noscript><p class="ft">Mit JavaScript lässt sich die Tabelle drehen und als Grafik anzeigen.</p></noscript>'
            f'<div id="lv-ctl" class="ctl" hidden></div><div class="wrap-t"><table id="lv-tab"><thead><tr><th scope="col">Kennzahl</th>{kopf}</tr></thead><tbody>{tab}</tbody></table></div>'
            f'<div id="lv-chart" hidden><h3 id="lv-ct"></h3><div class="chart"></div></div><p class="qu">{fn}</p>{js}</div>')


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
    css = CSS + LV_CSS
    o = kopf + '<main class="wrap em">\n' + css + f'\n<nav class="crumbs" aria-label="Brotkrumen"><a href="../../">Start</a> › <a href="../">Aktien-Hub</a> › <span aria-current="page">Energiemarkt</span></nav>\n'
    o += f"<h1>{html.escape(TITEL)}</h1>\n<p>Ölpreise, Lagerbestände, Gasspeicher, Strompreise und Stromerzeugung. Die Zahlen kommen aus eigenen Datenreihen, die der Aktien-Hub regelmäßig fortschreibt. Die Grafik zeigt jeweils den jüngsten Zeitraum.</p>\n"
    o += vergleichsmatrix()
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
