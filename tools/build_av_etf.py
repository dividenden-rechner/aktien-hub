#!/usr/bin/env python3
"""ETF-Suche im Altersvorsorgedepot: baut den Block zwischen <!--etf-start--> und <!--etf-end--> auf altersvorsorgedepot/index.html.

Quelle ist data/av-etf-angebot.json (je Anbieter die ETFs mit ISIN/WKN, Depottyp, Quelle und Stand).
Die Suche läuft im Browser über das eingebettete JSON. Stichworte (All-World, MSCI World, ACWI, S&P 500, Europe 600)
werden über Aliase erkannt. Es gibt keine Rangliste und keine Empfehlung: die Liste zeigt nur, welcher Anbieter einen
ETF im Altersvorsorgedepot laut Quelle anbietet.
"""
import html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "altersvorsorgedepot", "index.html")
DATA = os.path.join(ROOT, "data", "av-etf-angebot.json")
ANBIETER = os.path.join(ROOT, "data", "av-anbieter.json")
START, END = "<!--etf-start-->", "<!--etf-end-->"
esc = html.escape
sys.path.insert(0, os.path.join(ROOT, "tools"))

# Stichwort -> Suchbegriffe (nach Normalisierung: nur Kleinbuchstaben und Ziffern)
STICHWORTE = {
    "All-World": ["allworld", "allcountry"],
    "MSCI World": ["msciworld"],
    "ACWI": ["acwi", "acworld", "allcountry"],
    "S&P 500": ["sp500"],
    "Europe 600": ["europe600"],
}


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def domains():
    """Anbietername -> Domain für das Firmenlogo (aus data/av-anbieter.json)."""
    with open(ANBIETER, encoding="utf-8") as f:
        return {x["name"]: x.get("domain", "") for x in json.load(f)["anbieter"]}


def etf_zeilen(d):
    zeilen = []
    dom = domains()
    for a in d["anbieter"]:
        for e in a.get("etfs") or []:
            zeilen.append({
                "a": a["name"],
                "d": dom.get(a["name"], ""),
                "t": e.get("depottyp", ""),
                "n": e.get("etf_name", ""),
                "i": e.get("isin", ""),
                "w": e.get("wkn", ""),
                "m": e.get("anmerkung", ""),
                "q": e.get("quelle", ""),
                "s": e.get("stand", ""),
                "k": norm(e.get("etf_name", "")),
            })
    return zeilen


def block(d):
    """Abschnitt "Welche ETFs gibt es". Verhalten: tools/av_bausteine/seite.js, Aussehen: seite.css."""
    zeilen = etf_zeilen(d)
    stand = d.get("stand", "")
    daten = json.dumps({"zeilen": zeilen, "stichworte": STICHWORTE, "stand": stand}, ensure_ascii=False, separators=(",", ":"))
    daten = daten.replace("</", "<\\/")  # JSON darf kein </script> enthalten
    chips = "".join(
        f'<button type="button" class="etf-chip" data-stichwort="{esc(k)}" aria-pressed="false">{esc(k)}</button>' for k in STICHWORTE
    )
    mit = sum(1 for a in d["anbieter"] if a.get("etfs"))
    dmy = f"{stand[8:10]}.{stand[5:7]}.{stand[:4]}"
    return f"""{START}
<section id="etf-suche" class="av-sec" aria-labelledby="h-etf-suche">
<h2 id="h-etf-suche">Welche ETFs gibt es im Altersvorsorgedepot?</h2>
<p class="av-lead">Vor allem weltweite Aktien-ETFs auf All-World, ACWI und MSCI World, dazu Anleihen- und Geldmarkt-ETFs als sicherer Baustein. Die Auswahl ist von Anbieter zu Anbieter verschieden: Im Standarddepot sind es zwei feste ETFs, im freien Depot oft mehrere hundert.</p>
<label class="sr" for="etf-q">ETF suchen: Name, ISIN oder WKN</label>
<input id="etf-q" class="etf-feld" type="search" autocomplete="off" enterkeyhint="search" placeholder="ETF, ISIN oder WKN suchen">
<div class="etf-chips" role="group" aria-label="Beliebte Indizes">{chips}</div>
<p class="av-count" id="etf-info" aria-live="polite"></p>
<div class="av-list av-kurzl" id="etf-treffer"></div>
<button type="button" class="av-mehr" id="etf-mehr" hidden></button>
<p class="av-sub">Stand {dmy}. Ausgewertet sind {len(zeilen)} Einträge von {mit} Anbietern mit veröffentlichten ETF-Namen. * Zuordnung vom Anbieter noch nicht bestätigt.</p>
<script type="application/json" id="etf-data">{daten}</script>
</section>
{END}"""


if __name__ == "__main__":
    import build_av  # der Abschnitt gehört zur Seite und wird dort eingesetzt
    build_av.main()
