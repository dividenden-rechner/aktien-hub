"""Baut die Seite aktien-hub/wirtschaftsdaten/index.html aus data/wirtschaftsdaten/*.json.
Überblick, Texte und Tabellen stehen fertig im HTML, die Diagramme zeichnet assets/wirtschaft.js aus den mitgelieferten Werten.
Kopf und Fuß kommen von ranglisten/index.html, der Stil vom Energiemarkt."""
import datetime, html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_energiemarkt import EW_CSS, HANDY, MON

SEITE = os.path.join(ROOT, "aktien-hub", "wirtschaftsdaten", "index.html")
BASE = "https://dividenden-rechner.github.io/aktien-hub/"
TITEL = "Wirtschaftsdaten: Zinsen, Inflation und Arbeitsmarkt in den USA und im Euroraum"
BESCHREIBUNG = ("Leitzins der Fed und der EZB, Inflation und Arbeitslosenquote in den USA, im Euroraum und in Deutschland, "
                "Anleiherenditen und US-Arbeitsmarkt: aktuelle Zahlen mit Verlauf.")
USA, EA, DE_ = "#2563c9", "#8fb0e6", "#17693a"
CSS = """<style>
.wd h1{text-wrap:balance}.wd table.ub{width:100%;border-collapse:collapse;margin-top:12px;border-top:2px solid #14202b;table-layout:fixed;font-size:15px}
.wd .ub th,.wd .ub td{padding:11px 0 11px 8px;border-bottom:1px solid #dfe5ea;text-align:right;font-variant-numeric:tabular-nums;vertical-align:top;background:none}
.wd .ub th:first-child{text-align:left;padding-left:0;width:34%}.wd .ub thead th{font-size:13px;font-weight:400;color:#55635b;padding-top:8px;padding-bottom:8px;text-transform:none;letter-spacing:0}
.wd .ub tbody th{font-weight:600}.wd .ub td{font-weight:600}.wd .ub small{display:block;font-weight:400;font-size:13px;color:#55635b;margin-top:1px}
.wd .tabs{margin-top:6px}.wd .lg b{font-weight:600;font-variant-numeric:tabular-nums}.wd .tip{min-height:40px;margin-top:6px}
.wd .lg{margin-top:10px}.wd p.tx{margin:4px 0 0;max-width:680px;color:#35433b;line-height:1.5}
@media(max-width:600px){.wd table.ub{font-size:14px}.wd .ub th,.wd .ub td{padding-left:0}.wd .ub th:first-child{width:31%}}
</style>"""


def lade(name):
    try:
        with open(os.path.join(ROOT, "data", "wirtschaftsdaten", name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def de(z, nk=1):
    return f"{z:,.{nk}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def monat(iso):
    return f"{MON[int(iso[5:7]) - 1]} {iso[:4]}"


def tag(iso, jahr=True):
    return f"{int(iso[8:10])}. {MON[int(iso[5:7]) - 1]}" + (f" {iso[:4]}" if jahr else "")


def yoy(werte):
    """Veränderung zum selben Monat des Vorjahres. Nach Datum statt nach Position, weil einzelne Monate fehlen können (Oktober 2025)."""
    w = dict((d[:7], v) for d, v in werte)
    out = []
    for d, v in werte:
        v0 = w.get(f"{int(d[:4]) - 1}{d[4:7]}")
        if v0:
            out.append([d, round((v / v0 - 1) * 100, 2)])
    return out


def stufen(w):
    """Nur die Tage, an denen sich der Zins ändert, plus der letzte."""
    o = [x for i, x in enumerate(w) if i == 0 or x[1] != w[i - 1][1]]
    return o if not w or o[-1] == w[-1] else o + [w[-1]]


def duenn(w):
    """Tagesreihe auf einen Wert je Woche ausdünnen, der letzte bleibt."""
    o = {}
    for d, v in w:
        o[datetime.date.fromisoformat(d).isocalendar()[:2]] = [d, v]
    return list(o.values())


def bewegung(w):
    """Letzte Zinsänderung: (Tag, alter Wert, neuer Wert)."""
    for i in range(len(w) - 1, 0, -1):
        if w[i][1] != w[i - 1][1]:
            return w[i][0], w[i - 1][1], w[i][1]
    return None


def kopf_und_fuss():
    t = open(os.path.join(ROOT, "ranglisten", "index.html"), encoding="utf-8").read()
    kopf, rest = t.split('<main class="wrap">', 1)
    fuss = "<footer" + rest.split("<footer", 1)[1]
    T, B = html.escape(TITEL), html.escape(BESCHREIBUNG)
    kopf = re.sub(r"<title>.*?</title>", f"<title>{T}</title>", kopf)
    for muster, neu in ((r'(<meta name="description" content=")[^"]*"', B), (r'(<meta property="og:title" content=")[^"]*"', T), (r'(<meta property="og:description" content=")[^"]*"', B)):
        kopf = re.sub(muster, rf'\g<1>{neu}"', kopf)
    kopf = kopf.replace(BASE + "ranglisten/", BASE + "aktien-hub/wirtschaftsdaten/")
    kopf = re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large,max-video-preview:-1">', kopf)
    kopf = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', "", kopf, flags=re.S)
    return kopf.replace('="../', '="../../'), fuss.replace('="../', '="../../')


def fed_titel(t):
    """Wiederkehrende Fed-Titel auf Deutsch, Reden behalten ihren Originaltitel."""
    m = re.match(r"Minutes of the Federal Open Market Committee, (\w+) (\d+)(?:-(\d+))?, (\d{4})", t)
    en = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    if m and m[1] in en:
        return f"Protokoll der Zinssitzung vom {m[2]}." + (f" und {m[3]}." if m[3] else "") + f" {MON[en.index(m[1])]} {m[4]}"
    if "issues FOMC statement" in t:
        return "Zinsentscheidung der Fed: die Erklärung im Wortlaut"
    if "economic projections" in t:
        return "Wirtschaftsprognosen der Notenbanker zur Zinssitzung"
    return re.sub(r"^[A-Z][a-z]+, ", "", t)


def main():
    F = lade("fred.json"); fred = {k: v["werte"] for k, v in F.get("reihen", {}).items()}
    eu = lade("europa.json").get("reihen", {})
    if not fred.get("DFEDTARU"):
        raise SystemExit("Keine Zinsdaten, Seite bleibt unverändert")
    fo, fu, ez = fred["DFEDTARU"], fred["DFEDTARL"], fred.get("ECBDFR", [])
    infl = yoy(fred["CPIAUCSL"])
    iea, ide = eu.get("inflation_ea", []), eu.get("inflation_de", [])
    al, aea, ade = fred["UNRATE"], eu.get("arbeitslos_ea", []), eu.get("arbeitslos_de", [])
    us10, de10 = fred.get("DGS10", []), fred.get("IRLTLT01DEM156N", [])
    js = []

    def diagramm(idn, linien, **k):
        linien = [x for x in linien if x[2]]
        js.append(dict(id=idn, l=linien, **k))
        lg = "".join(f'<span><i style="background:{f}"></i>{html.escape(n)}</span>' for n, f, _ in linien)
        return (f'<div class="tabs" data-fuer="{idn}" role="group" aria-label="Zeitraum"></div><div class="chart" id="{idn}"></div>'
                + (f'<div class="lg">{lg}</div>' if len(linien) > 1 else "") + f'<div class="tip" id="{idn}-tip" aria-live="polite"></div>')

    def zelle(w, nk=1, art="Monat"):
        if not w:
            return "<td>–</td>"
        v = next((x[1] for x in reversed(w[:-1]) if x[0][:7] != w[-1][0][:7]), None) if art == "Monat" else None
        return f"<td>{de(w[-1][1], nk)} %" + (f"<small>zuvor {de(v, nk)}</small>" if v is not None else "") + "</td>"

    kopf, fuss = kopf_und_fuss()
    o = [kopf + '<main class="wrap em ew wd">\n' + EW_CSS.replace("<style>" + HANDY + "</style>", "") + CSS,
         '<nav class="crumbs" aria-label="Brotkrumen"><a href="../../">Start</a> › <a href="../">Aktien-Hub</a> › <span aria-current="page">Wirtschaftsdaten</span></nav>',
         f"<h1>{html.escape(TITEL)}</h1>"]
    satz = f"Der Leitzins liegt in den USA bei {de(fu[-1][1], 2)} bis {de(fo[-1][1], 2)} Prozent" + (f" und im Euroraum bei {de(ez[-1][1], 2)} Prozent." if ez else ".")
    satz += f" Die Preise steigen in den USA um {de(infl[-1][1])} Prozent im Jahr"
    satz += (f", im Euroraum um {de(iea[-1][1])} und in Deutschland um {de(ide[-1][1])} Prozent." if iea and ide else ".")
    o.append(f'<p class="lead">{satz}</p>')
    # Überblick
    o.append('<section style="margin-top:28px"><h2>Das Wichtigste auf einen Blick</h2><table class="ub"><thead><tr><th scope="col"><span hidden>Kennzahl</span></th><th scope="col">USA</th><th scope="col">Euroraum</th><th scope="col">Deutschland</th></tr></thead><tbody>'
             f'<tr><th scope="row">Leitzins</th><td>{de(fo[-1][1], 2)} %<small>Fed</small></td>' + (f"<td>{de(ez[-1][1], 2)} %<small>EZB</small></td><td>{de(ez[-1][1], 2)} %<small>EZB</small></td>" if ez else "<td>–</td><td>–</td>") + "</tr>"
             f'<tr><th scope="row">Inflation</th>{zelle(infl)}{zelle(iea)}{zelle(ide)}</tr><tr><th scope="row">Arbeitslose</th>{zelle(al)}{zelle(aea)}{zelle(ade)}</tr>'
             f'<tr><th scope="row">Staatsanleihen<small>10 Jahre</small></th>{zelle(us10, 2, "")}<td>–</td>{zelle(de10, 2, "")}</tr></tbody></table></section>')
    # Termine
    heute = datetime.date.today().isoformat()
    naechste = {}
    for d, n in lade("termine.json").get("termine", []):
        if d >= heute:
            naechste.setdefault(n, d)
    if naechste:
        o.append('<section><h2>Nächste Termine</h2><div style="margin-top:12px">' + "".join(
            f'<div class="zl{" k" if i == 0 else ""}"><div class="n">{html.escape(n)}</div><div class="w">{tag(d, False)}</div></div>' for i, (n, d) in enumerate(sorted(naechste.items(), key=lambda x: x[1]))) + "</div></section>")
    # Zinsen
    t = []
    for name, w in (("Die Fed", fo), ("Die EZB", ez)):
        b = bewegung(w)
        if b:
            t.append(f"{name} hat zuletzt um {de(abs(b[2] - b[1]), 2)} Prozentpunkte {'erhöht' if b[2] > b[1] else 'gesenkt'}, gültig seit {tag(b[0])}.")
    o.append(f'<section id="zinsen"><h2>Leitzinsen von Fed und EZB</h2><p class="tx">{" ".join(t)}</p>'
             + diagramm("zins", [["Fed (obere Grenze)", USA, stufen(fo)], ["EZB (Einlagensatz)", DE_, stufen(ez)]], n=2, e="\u00a0%", stufe=1) + "</section>")
    o.append(f'<section id="inflation"><h2>Inflation</h2><p class="tx">Veränderung der Verbraucherpreise zum Vorjahresmonat, Stand {monat(infl[-1][0])}. Die Notenbanken streben 2 Prozent an.</p>'
             + diagramm("infl", [["USA", USA, infl], ["Euroraum", EA, iea], ["Deutschland", DE_, ide]], n=1, e="\u00a0%", ziel=2) + "</section>")
    if us10 and de10:
        o.append(f'<section id="anleihen"><h2>Was Staatsanleihen abwerfen</h2><p class="tx">Rendite mit zehn Jahren Laufzeit. Sie ist der Maßstab, an dem sich Dividendenrenditen messen lassen. USA vom {tag(us10[-1][0])}, Deutschland als Monatsschnitt {monat(de10[-1][0])}.</p>'
                 + diagramm("anl", [["USA", USA, duenn(us10)], ["Deutschland", DE_, de10]], n=2, e="\u00a0%") + "</section>")
    o.append('<section id="arbeitsmarkt"><h2>Arbeitslosenquote</h2><p class="tx">In Prozent der Erwerbspersonen, international vergleichbar gerechnet. Die deutsche Quote liegt deshalb unter der Zahl der Bundesagentur.</p>'
             + diagramm("alq", [["USA", USA, al], ["Euroraum", EA, aea], ["Deutschland", DE_, ade]], n=1, e="\u00a0%") + "</section>")
    pay = fred["PAYEMS"]
    st = [[pay[i][0], round(pay[i][1] - pay[i - 1][1])] for i in range(1, len(pay))]
    l, sch = st[-1], round(sum(x[1] for x in st[-3:]) / 3)
    verb = f"kamen {de(l[1] * 1000, 0)} Stellen hinzu" if l[1] > 0 else f"gingen {de(-l[1] * 1000, 0)} Stellen verloren" if l[1] < 0 else "blieb die Zahl der Stellen gleich"
    o.append(f'<section><h2>Neue Stellen in den USA</h2><p class="tx">Im {monat(l[0])} {verb}. Im Schnitt der letzten drei Monate waren es {"plus" if sch >= 0 else "minus"} {de(abs(sch) * 1000, 0)} pro Monat. Vormonate werden oft noch korrigiert.</p>'
             + diagramm("jobs", [["Neue Stellen in Tausend", DE_, st[-60:]]], n=0, e="\u00a0Tsd.", balken=1, z=[["1 Jahr", 1], ["2 Jahre", 2]], an=2) + "</section>")
    lohn = yoy(fred["CES0500000003"]); roh = fred["CES0500000003"][-1]
    inl = dict((d, v) for d, v in infl).get(lohn[-1][0])
    real = "" if inl is None else f" Weil die Preise um {de(inl)} Prozent stiegen, " + ("bleibt Beschäftigten real mehr." if lohn[-1][1] > inl + .05 else "schrumpft die Kaufkraft." if lohn[-1][1] < inl - .05 else "blieb die Kaufkraft gleich.")
    o.append(f'<section><h2>Löhne und Preise in den USA</h2><p class="tx">Der Stundenlohn liegt im Schnitt bei {de(roh[1], 2)} Dollar, {de(lohn[-1][1])} Prozent mehr als vor einem Jahr.{real}</p>'
             + diagramm("lohn", [["Stundenlohn", DE_, lohn], ["Inflation", USA, infl]], n=1, e="\u00a0%") + "</section>")
    er = fred["ICSA"]
    o.append(f'<section><h2>Erstanträge auf Arbeitslosengeld in den USA</h2><p class="tx">{de(er[-1][1], 0)} Anträge in der Woche bis zum {tag(er[-1][0])}. Der Wert gilt als Frühwarnzeichen für den Arbeitsmarkt.</p>'
             + diagramm("erst", [["Erstanträge in Tausend", DE_, [[d, v / 1000] for d, v in er]]], n=0, e="\u00a0Tsd.", z=[["1 Jahr", 1], ["3 Jahre", 3]], an=3) + "</section>")
    m = lade("fed-meldungen.json").get("meldungen", [])[:25]
    if m:
        def li(x):
            rede = x["quelle"].startswith("Rede")
            art = x["quelle"].replace("Pressemitteilungen Geldpolitik", "Geldpolitik")
            return f'<li><a href="{html.escape(x["link"])}" rel="noopener" target="_blank"{" lang=en" if rede else ""}>{html.escape(fed_titel(x["titel"]))}</a><span class="mt">{tag(x["datum"])} · {html.escape(art)}</span></li>'
        o.append('<section id="fed-meldungen"><h2>Neueste Mitteilungen der Fed</h2><p class="s">Die verlinkten Originale sind auf Englisch.</p><ul class="m">' + "".join(map(li, m[:6])) + "</ul>"
                 + (f'<details><summary>Ältere Mitteilungen</summary><ul class="m" style="border-top:0;margin:0">{"".join(map(li, m[6:]))}</ul></details>' if m[6:] else "") + "</section>")
    o.append('<section><details><summary>Quellen</summary><p class="qu">Federal Reserve Bank of St. Louis (FRED): Leitzinsen, US-Preise, US-Arbeitsmarkt, Anleiherenditen. Eurostat: Inflation (HVPI) und Arbeitslosenquote im Euroraum und in Deutschland. Federal Reserve: Mitteilungen. '
             "Inflation und Lohnzuwachs sind Veränderungen zum Vorjahresmonat. " + f'Datenstand des letzten Laufs: {tag(F.get("stand", heute))}.</p></details></section>')
    o.append('<script type="application/json" id="wd-daten">' + json.dumps(js, ensure_ascii=False, separators=(",", ":")) + '</script><script src="../../assets/wirtschaft.js?v=20270102a" defer></script>\n</main>\n')
    os.makedirs(os.path.dirname(SEITE), exist_ok=True)
    with open(SEITE, "w", encoding="utf-8") as f:
        f.write("\n".join(o) + fuss)
    print("Wirtschaftsdaten-Seite geschrieben")


if __name__ == "__main__":
    main()
