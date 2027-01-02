#!/usr/bin/env python3
"""Seite 'Rohstoffe' (aktien-hub/rohstoffe/index.html) aus data/rohstoffe/rohstoffe.json.
Kopf und Fuss kommen von ranglisten/index.html, Tabellenstil wie beim Energiemarkt."""
import datetime, html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from energie_block import de, spark, CSS
from build_energiemarkt import EW_CSS, HANDY, LIVE_JS, live_block

BASE = "https://dividenden-rechner.github.io/aktien-hub/"
TITEL = "Rohstoffpreise: Gold, Silber, Öl, Kupfer, Kakao und mehr"
BESCHR = "Aktuelle Rohstoffpreise im Überblick: Gold, Silber, Öl, Erdgas, Kupfer, Aluminium, Weizen, Mais, Zucker, Kaffee, Baumwolle und Kakao mit Verlauf und Veränderung zum Vormonat und Vorjahr."
GRUPPEN = [
    ("Edelmetalle", ["gold", "silber", "platin", "palladium"]),
    ("Energie", ["brent", "wti", "erdgas"]),
    ("Industriemetalle", ["kupfer", "aluminium"]),
    ("Agrarrohstoffe", ["weizen", "mais", "zucker", "kaffee", "baumwolle", "kakao"]),
]
EXTRA = ("<style>.em tr.rz{cursor:pointer}.em tr.rz:hover td{background:#f6faf7}.em tr.rz:focus-visible{outline:2px solid #2f9e5b;outline-offset:-2px}.em .chev{color:#9aa6b1;font-weight:400;margin-left:6px;display:inline-block;transition:transform .15s}.em tr.rz[aria-expanded=true] .chev{transform:rotate(90deg)}"
         ".em tr.cr>td{padding:0 0 14px;border-bottom:1px solid var(--line,#dfe5ea)}.rc .bt{display:flex;flex-wrap:wrap;gap:2px 16px;margin:10px 0 4px}"
         ".rc .bt button{font:inherit;font-size:13px;font-weight:400;color:#5d6b78;background:none;border:0;border-bottom:2px solid transparent;padding:5px 0;cursor:pointer}.rc .bt button:hover{color:#1a7a45}.rc .bt button.on{color:#1a7a45;font-weight:600;border-bottom-color:#2f9e5b}"
         ".rc .zf{font-size:.8rem;color:var(--mut,#5d6b78);margin:4px 0 2px}.rc svg{width:100%;height:auto;display:block;touch-action:pan-y}.rc .hint{font-size:.78rem;color:var(--mut,#5d6b78)}"
         ".rc .tip{font-size:.85rem;min-height:1.3em;color:#14202b;font-variant-numeric:tabular-nums}</style>"
         "<style>.em td.n{width:34%}.em td.v{width:15%}.em td.c{width:13%}.em td.s{width:20%}.em td.c.vj{width:13%}.em h1{font-size:24px;line-height:1.2;margin:10px 0 8px}.em h2{font-size:18px;margin:40px 0 10px}.em .rc .bt{gap:0 20px;border-bottom:1px solid #dfe5ea}.em .rc .bt button{height:44px;font-size:14px;color:#14202b;border-bottom-width:3px}.em .rc .bt button.on{border-bottom-color:#17693a}"
         "@media(max-width:600px){.em td.c::after{content:' Monat'}.em td.c.vj::after{content:' Jahr'}.em .rc .bt{gap:0 14px}.em .rc .bt button{font-size:13px}}</style><style>" + HANDY + "</style>")


def dat(s):
    return ".".join(reversed(s[:10].split("-")))


def nahe(werte, zieltag, tol):
    z = datetime.date.fromisoformat(zieltag)
    best = min(werte, key=lambda p: abs((datetime.date.fromisoformat(p[0]) - z).days))
    return best[1] if abs((datetime.date.fromisoformat(best[0]) - z).days) <= tol else None


def aend(a, b):
    if not b:
        return "–"
    p = (a / b - 1) * 100
    if abs(p) < 0.05:
        return "unverändert"
    return f"{'▲' if p > 0 else '▼'} {de(abs(p), 1)} %"


def zeile(r):
    w = r["werte"]
    tag = r.get("aktuell", {}).get("zeit", w[-1][0])[:10]
    a = r.get("aktuell", {}).get("preis", w[-1][1])
    d = datetime.date.fromisoformat(tag)
    tol = 4 if r["frequenz"] == "täglich" else 20
    vm = nahe(w, (d - datetime.timedelta(days=30)).isoformat(), tol)
    vj = nahe(w, (d - datetime.timedelta(days=365)).isoformat(), tol)
    dez = 0 if a >= 1000 else (1 if a >= 100 else 2)
    stand = dat(tag) if r["frequenz"] == "täglich" or "aktuell" in r else ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"][d.month - 1] + f" {d.year}"
    pts = w[-(90 if r["frequenz"] == "täglich" else 24):]
    return (f'<tr class="rz" data-id="{r["id"]}" tabindex="0" role="button" aria-expanded="false" aria-label="{html.escape(r["name"])}: Verlauf anzeigen"><td class="n"><b>{html.escape(r["name"])}<span class="chev" aria-hidden="true">›</span></b><span class="u">{html.escape(r["einheit"])} · {"Stand" if "aktuell" in r or r["frequenz"] == "täglich" else "Monatsdurchschnitt"} {stand}</span></td>'
            f'<td class="v">{de(a, dez)}</td><td class="c">{aend(a, vm)}</td><td class="c vj">{aend(a, vj)}</td><td class="s">{spark(pts, "daily")}</td></tr>')


def main():
    dd = json.load(open("data/rohstoffe/rohstoffe.json", encoding="utf-8"))
    reihen = dd["reihen"]
    os.makedirs("aktien-hub/rohstoffe/daten", exist_ok=True)
    for k, r in reihen.items():
        r["id"] = k
        dez = 4 if r["werte"][-1][1] < 10 else 2
        json.dump({"name": r["name"], "einheit": r["einheit"], "d": [[a, round(b, dez)] for a, b in r["werte"]]},
                  open(f"aktien-hub/rohstoffe/daten/{k}.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    tpl = open("ranglisten/index.html", encoding="utf-8").read()
    kopf, rest = tpl.split('<main class="wrap">', 1)
    fuss = "<footer" + rest.split("<footer", 1)[1]
    kopf = re.sub(r"<title>.*?</title>", f"<title>{html.escape(TITEL)}</title>", kopf)
    kopf = re.sub(r'(<meta name="description" content=")[^"]*"', rf'\g<1>{html.escape(BESCHR)}"', kopf)
    kopf = re.sub(r'(<meta property="og:title" content=")[^"]*"', rf'\g<1>{html.escape(TITEL)}"', kopf)
    kopf = re.sub(r'(<meta property="og:description" content=")[^"]*"', rf'\g<1>{html.escape(BESCHR)}"', kopf)
    kopf = kopf.replace(BASE + "ranglisten/", BASE + "aktien-hub/rohstoffe/")
    kopf = re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large,max-video-preview:-1">', kopf)
    kopf = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', "", kopf, flags=re.S)
    kopf = kopf.replace('="../', '="../../'); fuss = fuss.replace('="../', '="../../')
    o = kopf + '<main class="wrap em">\n' + CSS + EXTRA + '\n<nav class="crumbs" aria-label="Brotkrumen"><a href="../../">Start</a> › <a href="../">Aktien-Hub</a> › <span aria-current="page">Rohstoffe</span></nav>\n'
    o += f"<h1>{html.escape(TITEL)}</h1>\n<p>Preise der wichtigsten Rohstoffe in US-Dollar, mit Veränderung zum Vormonat und zum Vorjahr. Antippen öffnet den Verlauf bis zu zehn Jahre zurück.</p>\n"
    o += EW_CSS.replace("<style>" + HANDY + "</style>", "") + '<div class="ew">' + live_block(["brent", "wti", "erdgas", "gold", "silber", "platin", "kupfer"]) + "</div>\n"
    for titel, ids in GRUPPEN:
        rows = "".join(zeile(reihen[i]) for i in ids if i in reihen)
        if rows:
            o += f'<h2>{html.escape(titel)}</h2>\n<table><thead><tr><th>Rohstoff</th><th>Aktuell</th><th>Vormonat</th><th>Vorjahr</th><th>Verlauf</th></tr></thead><tbody>{rows}</tbody></table>\n'
    o += ('<p class="qu">Änderung: Veränderung gegenüber dem Wert vor 30 Tagen (Vormonat) und vor einem Jahr. Verlauf in der Tabelle: letzte 90 Tage. '
          "Preise: Tageskurse der Terminkontrakte mit nächster Fälligkeit an den großen Terminbörsen; beim Wechsel des Kontrakts kann der Verlauf kleine Sprünge zeigen. Fällt ein Preis aus, steht zuletzt der Monatsdurchschnitt des Internationalen Währungsfonds. "
          f"Datenstand des letzten Laufs: {html.escape(dd.get('stand', ''))}. Weitere Zahlen zu Öl, Gas und Strom finden sich im <a href=\"../energie-markt/\">Energiemarkt</a>.</p>\n<script src=\"../../assets/rohstoffe.js?v=20270102a\" defer></script>" + LIVE_JS + "</main>\n")
    os.makedirs("aktien-hub/rohstoffe", exist_ok=True)
    open("aktien-hub/rohstoffe/index.html", "w", encoding="utf-8").write(o + fuss)
    print("Seite geschrieben: aktien-hub/rohstoffe/index.html")


if __name__ == "__main__":
    main()
