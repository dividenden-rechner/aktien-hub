#!/usr/bin/env python3
"""Seite /dividenden-news/: alle Dividenden-Meldungen zu Firmen im Aktien-Hub (Erhoehung, Kuerzung, Aussetzung, Sonderdividende ...).
Quelle: data/dividenden-news.json (tools/ereignis_radar.py). Gibt es zur Meldung schon eine eigene Kurzmeldung oder einen Artikel
(data/magazin.json), verlinkt die Zeile dorthin, sonst auf die Originalquelle.
Die Tabelle steht fest im HTML (fuer Google lesbar), Filter und Sortierung laufen im Browser.
Kopf und Fuss werden von news/index.html uebernommen, damit Menue und Stil gleich bleiben."""
import datetime, html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://dividenden-rechner.github.io/aktien-hub/"   # wird beim Live-Bau durch die echte Domain ersetzt
OUT = os.path.join(ROOT, "dividenden-news", "index.html")
TITEL = "Dividenden-News: Erhöhungen, Kürzungen und Sonderdividenden"
BESCHR = ("Aktuelle Dividenden-Meldungen zu Aktien aus aller Welt: Wer erhöht, wer kürzt, wer zahlt eine Sonderdividende. "
          "Laufend aktualisiert, mehrere Berichte zum selben Ereignis zusammengefasst.")
ARTEN = ["Erhöhung", "Kürzung", "Aussetzung", "Sonderdividende", "Erstmals", "Beschluss"]
EU = {"GB", "FR", "NL", "CH", "SE", "DK", "NO", "FI", "ES", "IT", "BE", "AT", "IE", "PT", "PL", "LU"}
AS = {"JP", "HK", "CN", "KR", "TW", "SG", "AU", "IN", "ID", "MY", "TH", "NZ"}


def esc(s):
    return html.escape(str(s or ""), quote=True)


def region(l):
    return "US" if l == "US" else "DE" if l == "DE" else "EU" if l in EU else "AS" if l in AS else "X"


def basis(s):
    return str(s or "").upper().split(".")[0]


def gleich(a, b):
    a, b = str(a or "").upper(), str(b or "").upper()
    return a == b or (basis(a) == basis(b) and ("." not in a or "." not in b))


def eigener_artikel(m, artikel):
    """Eigene Meldung zur selben Firma, Thema Dividende, hoechstens 3 Tage vom Ereignis entfernt."""
    try:
        t0 = datetime.datetime.fromisoformat(m["zuerst"].replace("Z", "+00:00"))
    except Exception:
        return None
    for a in artikel:
        if not gleich(a.get("sym"), m["sym"]) or not re.search(r"dividend|ausschüttung", a.get("title", ""), re.I):
            continue
        try:
            t = datetime.datetime.fromisoformat(a["date"])
        except Exception:
            continue
        if abs((t - t0).total_seconds()) <= 3 * 86400:
            return a
    return None


def rahmen():
    s = open(os.path.join(ROOT, "news", "index.html"), encoding="utf-8").read()
    kopf = s[s.find("<body>"):s.find("<main")]
    kopf = kopf.replace(' aria-current="page"', "")
    fuss = s[s.find("</main>") + len("</main>"):]
    css = re.search(r'<link rel="stylesheet" href="\.\./assets/site\.css[^"]*">', s)
    nav = re.search(r'<link rel="stylesheet" href="\.\./assets/navigation\.css[^"]*">', s)
    return kopf, fuss, (css.group(0) if css else '<link rel="stylesheet" href="../assets/site.css">'), (nav.group(0) if nav else "")


def main():
    d = json.load(open(os.path.join(ROOT, "data", "dividenden-news.json"), encoding="utf-8"))
    try:
        artikel = json.load(open(os.path.join(ROOT, "data", "magazin.json"), encoding="utf-8")).get("items", [])
    except Exception:
        artikel = []
    meld = [m for m in d.get("meldungen", []) if m.get("art") in ARTEN]
    meld.sort(key=lambda m: m["zuerst"], reverse=True)
    zeilen = []
    for m in meld:
        eigen = eigener_artikel(m, artikel)
        t = datetime.datetime.fromisoformat(m["zuerst"].replace("Z", "+00:00")).astimezone(datetime.timezone(datetime.timedelta(hours=1)))
        firma = (f'<a href="../aktien-hub/{esc(m["slug"])}/">{esc(m["name"])}</a>' if m.get("slug") else f"<span>{esc(m['name'])}</span>")
        if eigen:
            meldung = f'<a href="../news/{esc(eigen["slug"])}/">{esc(eigen["title"])}</a>'
            meta = '<span class="dn-pm">Unsere Meldung</span>'
        else:
            meldung = f'<a href="{esc(m["link"])}" target="_blank" rel="noopener nofollow">{esc(m["titel"])}</a>'
            meta = (('<span class="dn-pm">Pressemitteilung</span> · ' if m.get("original") else "") + esc(m.get("quelle")))
        n = m.get("anzahl_berichte") or 1
        if n > 1:
            meta += f" · {n - 1} weitere Bericht{'e' if n > 2 else ''}"
        zeilen.append(
            f'<tr data-art="{esc(m["art"])}" data-region="{region(m.get("land"))}" data-firma="{esc((m["name"] + " " + m["sym"]).lower())}" data-t="{esc(m["zuerst"])}">'
            f'<td class="dn-d"><time datetime="{esc(m["zuerst"])}">{t:%d.%m.%Y}</time></td>'
            f'<td><div class="dn-firma"><img src="../assets/logos/hub/{esc(m["sym"])}.png" alt="" width="26" height="26" loading="lazy" data-sym="{esc(m["sym"])}" data-ph="{esc((m["name"] or "?")[:1])}">{firma}</div></td>'
            f'<td><span class="dn-art {esc(m["art"])}">{esc(m["art"])}</span></td>'
            f'<td class="dn-titel">{meldung}<span class="dn-meta">{meta}</span></td></tr>')
    zahl = {a: sum(1 for m in meld if m["art"] == a) for a in ARTEN}
    stand = datetime.datetime.fromisoformat(d["stand"].replace("Z", "+00:00")).astimezone(datetime.timezone(datetime.timedelta(hours=1)))
    kopf, fuss, css, nav = rahmen()
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": TITEL, "description": BESCHR, "url": BASE + "dividenden-news/",
          "inLanguage": "de", "dateModified": d["stand"]}
    opts = "".join(f"<option>{a}</option>" for a in ARTEN)
    o = f'''<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(TITEL)}</title>
<meta name="description" content="{esc(BESCHR)}">
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
<link rel="canonical" href="{BASE}dividenden-news/">
<meta property="og:type" content="website">
<meta property="og:locale" content="de_DE">
<meta property="og:site_name" content="Dividenden-Rechner Aktien-Hub">
<meta property="og:title" content="{esc(TITEL)}">
<meta property="og:description" content="{esc(BESCHR)}">
<meta property="og:url" content="{BASE}dividenden-news/">
<meta name="theme-color" content="#ffffff">
{css}
{nav}
<link rel="icon" href="../favicon.ico" sizes="any">
<link rel="apple-touch-icon" href="../assets/apple-touch-icon.png">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>
  .dn-note{{color:#5d6b78;font-size:15px;margin:0 0 14px}}
  .dn-zahlen{{display:flex;flex-wrap:wrap;gap:4px 18px;font-size:14px;color:#5d6b78;margin:0 0 14px}}
  .dn-zahlen b{{color:#14202b}}
  .dn-bar{{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 12px;font-size:14px}}
  .dn-bar select,.dn-bar input{{font:inherit;font-size:14px;padding:6px 8px;border:1px solid #dfe5ea;border-radius:4px;background:#fff}}
  .dn-bar input{{flex:1;min-width:160px}}
  .dn-bar .dn-n{{color:#5d6b78;margin-left:auto}}
  table.dn{{width:100%;border-collapse:collapse;font-size:14.5px;table-layout:fixed}}
  table.dn th,table.dn td{{padding:9px 8px;border-bottom:1px solid #dfe5ea;text-align:left;vertical-align:top}}
  table.dn th{{font-size:12px;font-weight:600;color:#5d6b78;text-transform:uppercase;letter-spacing:.03em;cursor:pointer;user-select:none;white-space:nowrap}}
  table.dn th[aria-sort=ascending]::after{{content:" ▲"}}table.dn th[aria-sort=descending]::after{{content:" ▼"}}
  table.dn col.c-dat{{width:96px}}table.dn col.c-firma{{width:28%}}table.dn col.c-art{{width:130px}}
  .dn-firma{{display:flex;gap:8px;align-items:center;min-width:0}}
  .dn-firma img{{width:26px;height:26px;border-radius:5px;flex:none;object-fit:contain;background:#fff}}
  .dn-firma a,.dn-firma span{{color:#14202b;font-weight:600;text-decoration:none;overflow-wrap:anywhere}}
  .dn-firma a:hover,.dn-titel a:hover{{color:#1a7a45;text-decoration:underline}}
  .dn-art{{font-weight:600;font-size:13px}}
  .dn-art.Erhöhung,.dn-art.Erstmals,.dn-art.Sonderdividende{{color:#1a7a45}}
  .dn-art.Kürzung,.dn-art.Aussetzung{{color:#b3261e}}
  .dn-art.Beschluss{{color:#5d6b78}}
  .dn-titel a{{color:#14202b;text-decoration:none}}
  .dn-meta{{display:block;color:#5d6b78;font-size:12.5px;margin-top:2px}}
  .dn-pm{{color:#1a7a45;font-weight:600}}
  .dn-leer{{color:#5d6b78;padding:24px 0}}
  @media (max-width:700px){{
    table.dn thead{{display:none}}
    table.dn,table.dn tbody,table.dn tr,table.dn td{{display:block;width:100%}}
    table.dn tr{{border-bottom:1px solid #dfe5ea;padding:8px 0}}
    table.dn td{{border:0;padding:2px 0}}
    table.dn td.dn-d{{color:#5d6b78;font-size:12.5px}}
  }}
</style>
</head>
{kopf}<main class="wrap">
<h1>Dividenden-News</h1>
<p class="dn-note">Wer erhöht die Dividende, wer kürzt, wer zahlt eine Sonderdividende? Hier laufen die Dividenden-Meldungen zu den Aktien im Aktien-Hub zusammen, mehrere Berichte zum selben Ereignis stehen in einer Zeile. Gibt es eine eigene Meldung dazu, führt der Link zu unserer Kurzmeldung.</p>
<p class="dn-zahlen">{" ".join(f"<span>{a}: <b>{zahl[a]}</b></span>" for a in ARTEN if zahl[a])}</p>
<div class="dn-bar">
  <select id="art" aria-label="Art der Meldung"><option value="">Alle Arten</option>{opts}</select>
  <select id="region" aria-label="Region"><option value="">Alle Regionen</option><option value="US">USA</option><option value="DE">Deutschland</option><option value="EU">Europa ohne Deutschland</option><option value="AS">Asien und Pazifik</option><option value="X">Sonstige</option></select>
  <input type="search" id="q" placeholder="Firma suchen …" aria-label="Firma suchen">
  <span class="dn-n" id="n">{len(meld)} Meldungen</span>
</div>
<table class="dn">
<colgroup><col class="c-dat"><col class="c-firma"><col class="c-art"><col></colgroup>
<thead><tr><th data-k="t" aria-sort="descending">Datum</th><th data-k="firma">Firma</th><th data-k="art">Art</th><th>Meldung</th></tr></thead>
<tbody id="liste">
{chr(10).join(zeilen)}
</tbody>
</table>
<p class="dn-leer" id="leer"{"" if not meld else " hidden"}>Keine Meldungen für diese Auswahl.</p>
<p class="dn-note">Stand: {stand:%d.%m.%Y, %H:%M} Uhr · Meldungen der letzten 14 Tage · <a href="../news/">Alle News</a></p>
</main>
<script>
(function(){{
  var tb=document.getElementById("liste"),rows=[].slice.call(tb.rows),key="t",dir=-1;
  function f(){{
    var a=document.getElementById("art").value,r=document.getElementById("region").value,q=document.getElementById("q").value.toLowerCase().trim(),n=0;
    rows.forEach(function(tr){{var ok=(!a||tr.dataset.art===a)&&(!r||tr.dataset.region===r)&&(!q||tr.dataset.firma.indexOf(q)>=0);tr.hidden=!ok;if(ok)n++}});
    document.getElementById("n").textContent=n+" Meldungen";document.getElementById("leer").hidden=n>0;
  }}
  document.querySelectorAll("table.dn th[data-k]").forEach(function(th){{th.onclick=function(){{
    var k=th.dataset.k;if(k===key)dir=-dir;else{{key=k;dir=k==="t"?-1:1}}
    document.querySelectorAll("table.dn th").forEach(function(t){{t.removeAttribute("aria-sort")}});th.setAttribute("aria-sort",dir<0?"descending":"ascending");
    rows.sort(function(x,y){{var u=x.dataset[key]||"",v=y.dataset[key]||"";return(u<v?-1:u>v?1:0)*dir}});rows.forEach(function(tr){{tb.appendChild(tr)}});
  }}}});
  ["art","region"].forEach(function(id){{document.getElementById(id).onchange=f}});document.getElementById("q").oninput=f;
}})();
</script>
{fuss}'''
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(o)
    # Sitemap: Eintrag fuer die Seite mit aktuellem Datum
    sm = os.path.join(ROOT, "sitemap.xml")
    s = open(sm, encoding="utf-8").read()
    s = re.sub(r"<url><loc>%sdividenden-news/</loc>.*?</url>\n?" % re.escape(BASE), "", s)
    s = s.replace("</urlset>", f"<url><loc>{BASE}dividenden-news/</loc><lastmod>{stand:%Y-%m-%d}</lastmod><priority>0.8</priority></url>\n</urlset>")
    open(sm, "w", encoding="utf-8").write(s)
    print(f"dividenden-news/: {len(meld)} Meldungen, davon {sum(1 for r in zeilen if 'Unsere Meldung' in r)} mit eigener Meldung verlinkt")


if __name__ == "__main__":
    main()
