#!/usr/bin/env python3
"""Ereignis-Radar: sucht bei Google News nach Ereignissen statt nach Firmennamen.

Rund 30 Suchanfragen (deutsch und englisch, letzte 48 Stunden) wie "raises quarterly dividend", "Aktienrueckkauf",
"names new CEO". In den Treffern wird nach allen Firmen aus dem Aktien-Hub (data/kennzahlen.json) gesucht.
Treffer von Pressediensten (Business Wire, PR Newswire, GlobeNewswire, EQS ...) sind die Pressemitteilung selbst.

Schreibt zwei Dateien (veroeffentlicht selbst nichts; daraus entstehen Kurzmeldungen und die Seite /dividenden-news/):
  data/ereignis-radar.json   alle erkannten Ereignisse (je Firma und Thema eins, Berichte zusammengefasst)
  data/dividenden-news.json  nur Dividenden-Meldungen, mit Art (Erhoehung, Kuerzung, Aussetzung ...)
Aeltere Eintraege (14 Tage) bleiben erhalten, neue werden dazugemischt.

Aufruf: python3 tools/ereignis_radar.py [--offline datei.xml ...]   (offline: gespeicherte RSS-Antworten testen)
"""
import argparse, json, os, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KENN = os.path.join(ROOT, "data", "kennzahlen.json")
SLUGS = os.path.join(ROOT, "data", "firmen-slugs.json")
OUT = os.path.join(ROOT, "data", "ereignis-radar.json")
OUT_DIV = os.path.join(ROOT, "data", "dividenden-news.json")
UA = "Mozilla/5.0 (compatible; DividendenRechnerNewsBot/1.0; +https://www.dividenden-rechner.de)"
FENSTER = "2d"
HALTEN_TAGE = 14
PAUSE = 2

DE = {"hl": "de", "gl": "DE", "ceid": "DE:de"}
EN = {"hl": "en-US", "gl": "US", "ceid": "US:en"}
# (Kategorie, Sprache, Suchanfrage)
ABFRAGEN = [
    ("Dividende", EN, '"raises quarterly dividend" OR "increases quarterly dividend" OR "dividend increase"'),
    ("Dividende", EN, '"declares quarterly dividend" OR "declares dividend" OR "declares regular dividend"'),
    ("Dividende", EN, '"cuts dividend" OR "dividend cut" OR "suspends dividend" OR "reduces dividend" OR "eliminates dividend"'),
    ("Dividende", EN, '"special dividend" OR "initiates dividend" OR "first-ever dividend" OR "reinstates dividend"'),
    ("Dividende", EN, '"raises dividend" OR "hikes dividend" OR "boosts dividend" OR "dividend hike"'),
    ("Dividende", DE, 'Dividende erhöht OR "hebt Dividende" OR Dividendenerhöhung OR "höhere Dividende"'),
    ("Dividende", DE, 'Dividende gekürzt OR "kürzt Dividende" OR Dividendenkürzung OR "streicht Dividende" OR "setzt Dividende aus"'),
    ("Dividende", DE, 'Sonderdividende OR "Dividendenvorschlag" OR "schlägt Dividende vor" OR "Dividende von"'),
    ("Quartalszahlen", EN, '"reports third quarter" OR "reports fourth quarter" OR "reports second quarter" OR "reports first quarter"'),
    ("Quartalszahlen", EN, '"quarterly results" OR "fiscal results" OR "full-year results" OR "annual results"'),
    ("Quartalszahlen", DE, 'Quartalszahlen OR Quartalsergebnis OR Jahreszahlen OR Halbjahreszahlen'),
    ("Ausblick", EN, '"raises guidance" OR "lowers guidance" OR "cuts guidance" OR "raises outlook" OR "cuts outlook" OR "profit warning"'),
    ("Ausblick", DE, 'Prognose angehoben OR "hebt Prognose" OR "senkt Prognose" OR Gewinnwarnung OR "kappt Prognose"'),
    ("Aktienrückkauf", EN, '"share repurchase program" OR "share buyback" OR "buyback program" OR "repurchase authorization"'),
    ("Aktienrückkauf", DE, 'Aktienrückkauf OR Aktienrückkaufprogramm OR "eigene Aktien zurück"'),
    ("Übernahme", EN, '"to acquire" OR "agrees to buy" OR "definitive agreement" OR "completes acquisition"'),
    ("Übernahme", EN, '"merger agreement" OR "to sell its" OR "spin-off" OR "divestiture"'),
    ("Übernahme", DE, 'Übernahme OR "übernimmt" OR Abspaltung OR Fusion OR "verkauft Sparte"'),
    ("Management", EN, '"names new CEO" OR "appoints CEO" OR "chief executive officer" OR "to step down" OR "appoints chief financial officer"'),
    ("Management", DE, '"neuer Vorstandschef" OR "neuer Konzernchef" OR "neue Vorstandschefin" OR "tritt zurück" OR "neuer Finanzchef"'),
    ("Recht & Regulierung", EN, '"settles lawsuit" OR "agrees to pay" OR "antitrust" OR "fined" OR "class action"'),
    ("Recht & Regulierung", DE, 'Kartellamt OR Bußgeld OR "Vergleich" OR "verklagt" OR Strafe Konzern'),
]
PRESSEDIENSTE = re.compile(r"business ?wire|pr ?newswire|globe ?newswire|accesswire|newsfile|cision|eqs|dgap|pressetext|"
                           r"news ?direct|ots\b|presseportal|marketwired|investor relations|ir\.", re.I)
# Spekulation, Analystenmeinung, Kursbewegung oder Sammelartikel: kein Firmenereignis
AUSSCHLUSS = re.compile(r"\bhopes?\b|rumou?r|gerücht|reportedly|\bcould\b|\bmay\b|\bmight\b|considering|erwägt|"
                        r"price target|kursziel|analyst|upgrade|downgrade|stocks making|biggest moves|top \d+|\d+ (stocks|aktien)|"
                        r"best dividend|dividend stocks to|aktien mit|should you|buy now|kaufen\?|motley|zacks rank|preview|what to expect|"
                        r"ahead of|vorschau|ex-dividend date|ex-dividende|im überblick|wochenausblick|"
                        r"\?\s*$|\bfund\b|\bfd\b|\betf\b|closed-end|municipal|income trust|preferred shares|portfolio in|"
                        r"winners (&|and) losers|börse heute|heute:|dividendenbekanntmachungen|update:|roundup|reminds .{0,40}investors|"
                        r"investor alert|class action notice|deadline|vor (den )?quartalszahlen|vor (den )?zahlen|setzt auf|stuft|coverage|nennt .{0,20}hürde|"
                        r"dow jones|s&p 500|nasdaq 100|dax:|börse:|marktbericht", re.I)

# Art der Dividenden-Meldung
DIV_ART = [
    ("Sonderdividende", r"special dividend|sonderdividende|extra dividend|supplemental dividend"),
    ("Kürzung", r"\bcuts?\b|reduc|lowers|slash|kürz|gekürzt|senkt|gesenkt|niedriger|reduziert"),
    ("Aussetzung", r"suspend|eliminat|\bhalts?\b|omit|streicht|setzt .{0,30}aus|ausgesetzt|keine dividende"),
    ("Erstmals", r"initiat|first[- ]ever|inaugural|reinstat|erstmals|erste dividende|wieder aufgenommen|nimmt .{0,30}wieder auf"),
    ("Erhöhung", r"rais|increas|hike|boost|\blifts?\b|grow|erhöh|hebt|höhere|anheb|angehoben|steigt|legt .{0,10}drauf"),
    ("Beschluss", r"declar|maintain|affirm|regular|beschließt|bestätigt|unverändert|zahlt|schlägt .{0,40}vor|vorschlag|dividende von|to receive|beschlossen"),
]
_DIV_RE = [(k, re.compile(p, re.I)) for k, p in DIV_ART]

_RECHTSFORM = re.compile(r"\b(incorporated|inc|corporation|corp|company|co|limited|ltd|plc|n\.?v|s\.?a|s\.?p\.?a|se|ag|kgaa|ab|asa|oyj|"
                         r"holdings?|group|the|class [a-c]|reit|trust|& co|sa/nv|vz|pref|adr)\b\.?", re.I)
# Firmennamen, die als normales Wort zu oft vorkommen: nur mit Kuerzel oder Zusatz zaehlen
STOPP = {"target", "visa", "apple", "gap", "ball", "general", "national", "american", "first", "global", "united", "international",
         "energy", "capital", "power", "financial", "health", "equity", "realty", "royal", "standard", "progressive", "public",
         "southern", "eastern", "western", "northern", "central", "china", "japan", "india", "korea", "bank", "insurance",
         "intel", "oracle", "amazon", "shell", "total", "orange", "next", "sky", "meta", "block", "match", "fox", "news", "best",
         "dollar", "ross", "kellogg", "mosaic", "baker", "carrier", "ventas", "welltower", "america", "americas", "europe", "european",
         "asia", "pacific", "atlantic", "texas", "california", "florida", "canada", "canadian", "british", "deutsche", "waste",
         "oxford", "south", "north", "east", "west", "union", "federal", "home", "simon", "constellation", "universal", "super",
         "imperial", "regency", "pinnacle", "vista", "alpha", "evolution", "sumitomo", "mitsubishi", "mitsui", "hitachi", "china",
         "hong", "japan", "new", "old", "golden", "silver", "summit", "premier", "prime", "pioneer", "sun", "star", "eagle"}
ALIAS = {"apple": "Apple", "visa": "Visa", "target": "Target Corp", "intel": "Intel", "oracle": "Oracle", "amazon": "Amazon",
         "shell": "Shell", "meta": "Meta Platforms", "carrier": "Carrier Global", "welltower": "Welltower", "ventas": "Ventas"}


# Gebraeuchliche Namen, die in den Stammdaten anders stehen (Name -> Kuerzel)
EXTRA_NAMEN = {"BAC": ["Bank of America", "BofA"], "GOOGL": ["Google", "Alphabet"], "BRK-B": ["Berkshire Hathaway", "Berkshire"],
               "PG": ["Procter & Gamble", "P&G"], "JNJ": ["J&J"], "MBG.DE": ["Mercedes-Benz", "Mercedes"], "VOW3.DE": ["Volkswagen", "VW"],
               "DTE.DE": ["Telekom"], "MUV2.DE": ["Munich Re", "Münchener Rück"], "ENR.DE": ["Siemens Energy"], "MCD": ["McDonald's", "McDonalds"],
               "HD": ["Home Depot"], "T": ["AT&T"], "MMM": ["3M"], "KO": ["Coca-Cola"], "PEP": ["PepsiCo"], "LLY": ["Eli Lilly", "Lilly"],
               "NOVO-B.CO": ["Novo Nordisk"], "ULVR.L": ["Unilever"], "NESN.SW": ["Nestlé", "Nestle"], "OR.PA": ["L'Oréal", "LOreal"], "MC.PA": ["LVMH"]}


def sauber(name):
    n = (name or "").replace(",", " ").replace(".", " ").replace("-", " ")
    n = re.sub(r"\s+", " ", _RECHTSFORM.sub(" ", n)).strip()
    return re.sub(r"(\s*&)+$", "", n).strip()


def _norm(t):
    return re.sub(r"[’'`´]", "", t or "")


def universum():
    k = json.load(open(KENN, encoding="utf-8"))["werte"]
    firmen = []
    for sym, v in k.items():
        n = sauber(_norm(v.get("name") or ""))
        if not n:
            continue
        if n.isupper() and len(n) > 4:      # AGILENT TECHNOLOGIES -> Agilent Technologies, Kuerzel wie BMW, IBM bleiben
            n = " ".join(w if (len(w) <= 3 and w not in ("OLD", "NEW", "THE", "AND", "FOR", "ONE", "TWO", "SUN", "AIR", "OIL", "GAS", "BIG", "TOP", "WEST", "EAST"))
                         or re.search(r"[\d&]", w) else w.capitalize() for w in n.split())
        worte = n.split()
        regs = []                            # (Regex, voller Name?)
        ende = r"(?![\w]|-(?!aktie|Aktie|AKTIE))"
        def ci(m): return re.compile(r"(?<![\w-])" + re.escape(m).replace(r"\ ", r"[\s-]+") + ende, re.I)
        def cs(m): return re.compile(r"(?<![\w-])" + re.escape(m) + ende)
        if len(worte) == 1 and worte[0].lower() in STOPP:
            if worte[0].lower() in ALIAS:
                regs.append((cs(worte[0]), True))            # Apple, Visa: nur gross geschrieben
        elif re.fullmatch(r"[A-Z0-9&]{2,4}", n):
            regs.append((cs(n), True))                       # BMW, SAP, 3M, AT&T: Gross-/Kleinschreibung beachten
        elif len(n) >= 4:
            regs.append((ci(n), True))
            if len(worte) >= 3 and len(" ".join(worte[:2])) >= 8:
                regs.append((ci(" ".join(worte[:2])), False))   # "Pinnacle West" fuer Pinnacle West Capital
            if len(worte) >= 2 and len(worte[0]) >= 5 and worte[0].lower() not in STOPP:
                regs.append((ci(worte[0]), False))           # "Agilent" reicht, zaehlt aber schwaecher
        for x in EXTRA_NAMEN.get(sym, []):
            x = _norm(x)
            regs.insert(0, (cs(x) if re.fullmatch(r"[A-Z0-9&]{2,4}", x) else ci(x), True))
            if len(x) > len(n): n = x
        if regs:
            firmen.append({"sym": sym, "name": n, "regs": regs, "land": v.get("land", ""), "wert": v.get("boersenwert_eur") or 0})
    return firmen


TICKER = re.compile(r"\((?:(NYSE American|NYSE|NASDAQ|Nasdaq|TSX|TSXV|LSE|ASX|XETRA|Xetra|ETR|OTC\w*|CSE)\s*:\s*)?([A-Z][A-Z0-9]{0,5}(?:[.\-][A-Z])?)\.?\)")
BOERSE = {None: "", "NYSE": "", "NYSE American": "", "NASDAQ": "", "Nasdaq": "", "TSX": ".TO", "LSE": ".L", "ASX": ".AX", "XETRA": ".DE", "Xetra": ".DE", "ETR": ".DE"}
# Nach einem Teilnamen (z. B. "Marriott") muss ein Verb oder Zusatz folgen, kein weiterer Namensteil ("Marriott Vacations")
OK_DANACH = {"raises", "increases", "declares", "announces", "reports", "hikes", "boosts", "cuts", "suspends", "names", "appoints", "to", "agrees",
             "completes", "sets", "pays", "posts", "launches", "lifts", "lowers", "reaffirms", "says", "shares", "stock", "aktie", "aktien", "inc",
             "corp", "ag", "se", "plc", "ceo", "cfo", "board", "beats", "misses", "tops", "sells", "buys", "acquires", "unveils", "expects",
             "will", "has", "is", "in", "on", "after", "and", "&", "settles", "faces", "wins", "loses", "confirms", "approves", "plans", "q1", "q2",
             "q3", "q4", "fy", "results", "earnings", "dividend", "dividende", "news"}
FONDSWORT = re.compile(r"^(fund|fd|trust|income|opportunities|emerging|municipal|etf|closed|premier|credit|debt|vacations?|health)\b", re.I)


def _kontext_ok(t, m, voll):
    rest = t[m.end():]
    if re.match(r"\s*[,:;|–—(]", rest) or re.match(r"-[Aa]ktie", rest):
        return True
    nach = re.sub(r"^(['’]s)?\s*", "", rest)
    nxt = (re.match(r"[\w&]+", nach) or [""])[0]
    if FONDSWORT.match(nxt):
        return False
    if voll:
        return True
    if nxt and nxt[0].isupper() and nxt.lower() not in OK_DANACH:
        return False
    vor = t[:m.start()].rstrip()
    if vor and not re.search(r"[:\-–—|„\"(,]$", vor):
        prev = re.findall(r"[\w&]+", vor)[-1:] or [""]
        if prev[0][:1].isupper():          # "Old Republic": davor steht ein weiterer Namensteil
            return False
    return True


def finde_firma(titel, firmen, nach_sym=None):
    t = _norm(titel)
    m = TICKER.search(t)
    if m and (m.group(1) in BOERSE):
        sym = m.group(2).replace(".", "-") if not BOERSE[m.group(1)] else m.group(2).split(".")[0] + BOERSE[m.group(1)]
        f = (nach_sym or {}).get(sym) or (nach_sym or {}).get(m.group(2))
        return f                            # Kuerzel im Titel: entweder genau diese Firma oder keine aus dem Aktien-Hub
    if m and m.group(1):                    # TSXV, OTC usw.: Kleinwerte ausserhalb des Aktien-Hubs
        return None
    best = None
    for f in firmen:
        for r, ist_voll in f["regs"]:
            mm = r.search(t)
            if mm and _kontext_ok(t, mm, ist_voll):
                k = (0 if ist_voll else 1, mm.start(), -len(f["name"]), -f["wert"])
                if best is None or k < best[0]:
                    best = (k, f)
                break
    return best[1] if best else None


def dividenden_art(titel):
    for k, r in _DIV_RE:
        if r.search(titel):
            return k
    return "Meldung"


def abrufen(q, par):
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": f"({q}) when:{FENSTER}", **par})
    raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=25).read()
    return ET.fromstring(raw)


def eintraege(root):
    for it in root.iter("item"):
        titel = (it.findtext("title") or "").strip()
        q_el = it.find("source")
        quelle = (q_el.text or "").strip() if q_el is not None else ""
        quelle_url = q_el.get("url", "") if q_el is not None else ""
        if quelle and titel.endswith(" - " + quelle):
            titel = titel[: -len(quelle) - 3]
        try:
            d = parsedate_to_datetime(it.findtext("pubDate") or "").astimezone(timezone.utc)
        except Exception:
            continue
        yield {"titel": titel, "quelle": quelle, "quelle_url": quelle_url, "link": (it.findtext("link") or "").strip(), "zeit": d}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", nargs="*", help="gespeicherte RSS-Antworten (Format: KATEGORIE=datei.xml)")
    a = ap.parse_args()
    firmen = universum()
    nach_sym = {f["sym"]: f for f in firmen}
    print(f"{len(firmen)} Firmen im Abgleich")
    jetzt = datetime.now(timezone.utc)
    stat, roh = [], []
    quellen = []
    if a.offline:
        for x in a.offline:
            kat, p = x.split("=", 1)
            quellen.append((kat, "offline", lambda p=p: ET.parse(p).getroot()))
    else:
        for kat, par, q in ABFRAGEN:
            quellen.append((kat, q, lambda q=q, par=par: abrufen(q, par)))
    for i, (kat, q, hol) in enumerate(quellen):
        try:
            root = hol()
        except Exception as e:
            stat.append({"abfrage": q, "kategorie": kat, "fehler": str(e)[:100]}); print("FEHLER", q[:60], e); continue
        n = treffer = 0
        for e in eintraege(root):
            n += 1
            if AUSSCHLUSS.search(e["titel"]):
                continue
            if kat == "Dividende" and not re.search(r"dividend|dividende|ausschüttung", e["titel"], re.I):
                continue
            f = finde_firma(e["titel"], firmen, nach_sym)
            if not f:
                continue
            treffer += 1
            roh.append({**e, "kat": kat, "sym": f["sym"], "name": f["name"], "land": f["land"]})
        stat.append({"abfrage": q, "kategorie": kat, "artikel": n, "mit_firma": treffer})
        print(f"{kat:20} {n:4} Artikel, {treffer:3} mit Firma | {q[:70]}")
        if not a.offline and i < len(quellen) - 1:
            time.sleep(PAUSE)

    # Zusammenfassen: eine Firma + ein Thema = ein Ereignis (viele Portale uebernehmen dieselbe Meldung)
    alt = {}
    try:
        for x in json.load(open(OUT, encoding="utf-8")).get("ereignisse", []):
            alt[x["id"]] = x
    except Exception:
        pass
    neu = {}
    for e in sorted(roh, key=lambda x: x["zeit"]):
        original = bool(PRESSEDIENSTE.search(e["quelle"] + " " + e["quelle_url"]))
        # Ereignis-Kennung: Firma + Thema + Woche des ersten Berichts; vorhandene Ereignisse der letzten 3 Tage weiterfuehren
        kandidat = None
        for ev in list(neu.values()) + list(alt.values()):
            if ev["sym"] == e["sym"] and ev["kategorie"] == e["kat"]:
                t0 = datetime.fromisoformat(ev["zuerst"])
                if abs((e["zeit"] - t0).total_seconds()) <= 3 * 86400:
                    kandidat = ev; break
        if kandidat is None:
            kandidat = {"id": f'{e["sym"]}:{e["kat"]}:{e["zeit"].date().isoformat()}', "sym": e["sym"], "name": e["name"], "land": e["land"],
                        "kategorie": e["kat"], "zuerst": e["zeit"].isoformat(timespec="minutes"), "titel": e["titel"],
                        "quelle": e["quelle"], "link": e["link"], "original": None, "berichte": []}
        neu[kandidat["id"]] = kandidat
        if any(b["link"] == e["link"] or b["titel"] == e["titel"] for b in kandidat["berichte"]):
            continue
        kandidat["berichte"].append({"titel": e["titel"], "quelle": e["quelle"], "link": e["link"], "zeit": e["zeit"].isoformat(timespec="minutes"), "original": original})
        if original and not kandidat.get("original"):
            kandidat["original"] = {"titel": e["titel"], "quelle": e["quelle"], "link": e["link"]}
            kandidat["titel"], kandidat["quelle"], kandidat["link"] = e["titel"], e["quelle"], e["link"]
    for ev in neu.values():
        ev["anzahl_berichte"] = len(ev["berichte"])
        ev["berichte"] = ev["berichte"][-8:]
        ev["zuletzt"] = max(b["zeit"] for b in ev["berichte"])
        if ev["kategorie"] == "Dividende":
            ev["art"] = dividenden_art(ev["titel"])
    alle = {**alt, **neu}
    grenze = (jetzt - timedelta(days=HALTEN_TAGE)).isoformat()
    liste = sorted([x for x in alle.values() if x.get("zuletzt", x["zuerst"]) >= grenze], key=lambda x: x["zuerst"], reverse=True)

    try:
        slugs = json.load(open(SLUGS, encoding="utf-8"))
    except Exception:
        slugs = {}
    for x in liste:
        x["slug"] = slugs.get(x["sym"], "")

    stand = jetzt.isoformat(timespec="minutes")
    json.dump({"stand": stand, "hinweis": "Ereignis-Radar aus Google News; Grundlage fuer Kurzmeldungen (tools/gnews_kurz.py) und /dividenden-news/.", "abfragen": stat,
               "anzahl": len(liste), "ereignisse": liste}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    div = [{k: x.get(k) for k in ("id", "sym", "name", "land", "slug", "art", "titel", "quelle", "link", "zuerst", "anzahl_berichte", "original")}
           for x in liste if x["kategorie"] == "Dividende" and x.get("art") not in (None, "Meldung")]
    json.dump({"stand": stand, "anzahl": len(div), "meldungen": div}, open(OUT_DIV, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    from collections import Counter
    print(f"\n{len(neu)} Ereignisse in diesem Lauf, {len(liste)} insgesamt (14 Tage), davon {len(div)} Dividenden-Meldungen")
    print("Nach Thema:", dict(Counter(x["kategorie"] for x in neu.values())))
    print("Mit Original-Pressemitteilung:", sum(1 for x in neu.values() if x.get("original")))
    print("Dividenden nach Art:", dict(Counter(x.get("art") for x in neu.values() if x["kategorie"] == "Dividende")))


if __name__ == "__main__":
    main()
