#!/usr/bin/env python3
"""Kurzmeldungs-Agent: Pressemitteilungen grosser Unternehmen -> kurze News (Markdown, typ: kurz).

Quellen
  1. SEC (USA, S&P 500): 8-K-Meldungen mit Pressemitteilung (Anlage EX-99). Die Liste der Unternehmen
     steht in data/universe.json und wird mit --update-universe aus der S&P-500-Liste erneuert.
  2. Unternehmens-Feeds (alle anderen Titel, etwa Europa und Asien): Eintraege aus data/news.json
     (siehe tools/fetch_news.py und data/feeds.json).

Ablauf: Kandidaten sammeln -> Gemini entscheidet, ob die Meldung fuer Anleger relevant ist, und schreibt
3 bis 5 Saetze -> Zahlen werden gegen den Originaltext geprueft -> Datei in content/magazin/.
Ist eine Zahl nicht im Original zu finden, wird der Satz automatisch entfernt (Meldungen gehen ohne Freigabe online).

Aufruf:
  python3 tools/kurzmeldungen.py --update-universe     # S&P-500-Liste holen (einmal pro Woche reicht)
  python3 tools/kurzmeldungen.py [--max 30] [--dry]    # Meldungen holen und schreiben
Test ohne Netz: KURZ_MOCK=antwort.json und --offline kandidaten.json
"""
import glob, argparse, csv, io, json, os, re, sys, time, urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ir_agent as ia
import kurz_ausbau as KA
import nsm

ROOT = ia.ROOT
UNIVERSE = os.path.join(ROOT, "data", "universe.json")
STATE = os.path.join(ROOT, "data", "kurz-state.json")
NEWS = os.path.join(ROOT, "data", "news.json")
OUT_DIR = os.path.join(ROOT, "content", "magazin")
import artikel as A
CONSTITUENTS = "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv"
WATCHLIST = os.path.join(ROOT, "data", "ir-watchlist.json")
MAX_LONG = int(os.environ.get("MAX_LONG", "4"))   # hoechstens so viele lange Artikel (IR-Agent) pro Lauf
# Auslaendische Konzerne mit US-Notierung (ADR): melden Pressemitteilungen als Formular 6-K bei der SEC.
# Kuerzel an der SEC -> Kuerzel in data/feeds.json (damit dieselbe Meldung nicht ueber zwei Wege kommt)
ADR = {"NVO": "NOVO-B.CO", "ASML": "ASML.AS", "SAP": "SAP.DE", "SHEL": "SHEL.L", "UL": "ULVR.L", "HSBC": "HSBA.L", "NVS": "NOVN.SW",
       "AZN": "AZN.L", "TM": "7203.T", "SONY": "6758.T", "TSM": "TSM", "BABA": "9988.HK", "BP": "BP.L", "SAN": "SAN.MC", "UBS": "UBSG.SW",
       "GSK": "GSK.L", "SNY": "SAN.PA", "TTE": "TTE.PA", "DEO": "DGE.L", "BTI": "BATS.L", "RIO": "RIO.L", "BHP": "BHP.AX", "HMC": "7267.T",
       "ING": "INGA.AS", "PHG": "PHIA.AS", "ERIC": "ERIC-B.ST", "NOK": "NOKIA.HE", "STLA": "STLAM.MI", "E": "ENI.MI", "BCS": "BARC.L",
       "LYG": "LLOY.L", "DB": "DBK.DE", "MUFG": "8306.T", "SMFG": "8316.T", "TEF": "TEF.MC", "BBVA": "BBVA.MC", "ABBNY": "ABBN.SW", "VOD": "VOD.L"}
CATEGORIES = ["Dividende", "Quartalszahlen", "Ausblick", "Aktienrückkauf", "Übernahme", "Management", "Geschäft", "Studien & Zulassungen", "Recht & Regulierung", "Sonstige Meldung"]
# Studien und Zulassungen melden US-Konzerne fast nie per 8-K, nur ueber ihren eigenen Presse-Feed. Diese Feed-Eintraege
# werden deshalb auch fuer S&P-500- und ADR-Titel genommen (andere Themen kommen dort weiter nur ueber die SEC, sonst doppelt).
STUDIE_RE = re.compile(r"\b(FDA|EMA|CHMP|European Commission|EU approval|approv\w*|authori[sz]ation|clearance|Phase\s*(2|3|II|III)|"
                       r"pivotal|trial|study|studies|data|survival|respons\w*|achiev\w*|efficacy|patients|progression|endpoint|topline|label expansion|breakthrough therapy|priority review|"
                       r"Zulassung|Studie)\b", re.I)
PHARMA_ADR = {"NOVO-B.CO", "NOVN.SW", "AZN.L", "GSK.L", "SAN.PA"}   # europaeische Pharmawerte mit US-Notierung
SKIP_ITEMS = {"5.07", "5.03", "9.01", "3.03", "2.04", "5.08"}   # Abstimmungsergebnisse, Satzung, nur Anlagen usw.
MAX_AGE_H = 40
SCHEMA = {
    "type": "OBJECT",
    "required": ["relevant", "reason"],
    "properties": {
        "relevant": {"type": "BOOLEAN", "description": "Ist die Meldung fuer Privatanleger in Dividendenwerte relevant?"},
        "reason": {"type": "STRING", "description": "Kurze Begruendung, warum relevant oder nicht"},
        "winkel_kandidaten": {"type": "ARRAY", "items": {"type": "STRING"}, "description": "Vier bis sechs moegliche Nachrichtenwinkel dieser Meldung, jeweils mit der konkreten Zahl aus dem Text (nicht nur Umsatz)"},
        "winkel": {"type": "STRING", "description": "Der Winkel mit dem hoechsten Nachrichtenwert fuer Anleger, den die Ueberschrift aufgreift"},
        "category": {"type": "STRING", "enum": CATEGORIES},
        "title": {"type": "STRING", "description": "Sachlicher deutscher Titel, hoechstens 90 Zeichen, Kernzahl nennen"},
        "description": {"type": "STRING", "description": "Ein bis zwei Saetze, hoechstens 200 Zeichen"},
        "body_markdown": {"type": "STRING", "description": "Vier bis sieben Saetze Fliesstext auf Deutsch, 80 bis 160 Woerter"},
        "slug": {"type": "STRING", "description": "kurze URL-Kennung in Kleinbuchstaben, z. B. altria-dividende-q4-2026"},
        "foto_person": {"type": "STRING", "description": "Voller Name einer Person, die im Mittelpunkt der Meldung steht (neuer CEO, neuer Finanzchef, Ruecktritt), sonst leer"},
        "ist": {"type": "OBJECT", "description": "Nur bei Meldungen mit Quartals-, Halbjahres- oder Jahreszahlen: Ist-Zahlen des Berichtszeitraums exakt wie im Text, sonst weglassen",
                "properties": {"eps": {"type": "NUMBER", "description": "Gewinn je Aktie (bereinigt, wenn ausgewiesen)"}, "eps_basis": {"type": "STRING", "description": "bereinigt oder berichtet"},
                               "revenue": {"type": "NUMBER"}, "unit": {"type": "STRING", "description": "Mrd oder Mio, passend zu revenue"}, "currency": {"type": "STRING"}}},
        "termine": {"type": "ARRAY", "description": "Termine, die woertlich in der Meldung genannt werden (auch wenn die Meldung sonst nicht relevant ist); leer, wenn keine",
                    "items": {"type": "OBJECT", "required": ["art", "datum"], "properties": {
                        "art": {"type": "STRING", "enum": ["ergebnis", "dividende_exdatum", "dividende_zahltag"], "description": "ergebnis = Veroeffentlichung von Quartals- oder Jahreszahlen"},
                        "datum": {"type": "STRING", "description": "YYYY-MM-DD, nur wenn Tag, Monat und Jahr im Text stehen"},
                        "betrag": {"type": "STRING", "description": "Dividende je Aktie als Zahl wie im Text (zum Beispiel 1.02), sonst leer"},
                        "waehrung": {"type": "STRING", "description": "Waehrungskuerzel (USD, JPY, HKD ...), sonst leer"}}}},
    },
}
CTX_SCHEMA = {
    "type": "OBJECT",
    "required": ["einordnung_titel", "einordnung_markdown"],
    "properties": {
        "einordnung_titel": {"type": "STRING", "description": "Kurze, konkrete Zwischenueberschrift (3 bis 8 Woerter), die den Kern der Einordnung benennt; nicht 'Einordnung'"},
        "einordnung_markdown": {"type": "STRING", "description": "Ein bis zwei Absaetze, zusammen 70 bis 140 Woerter; bei Studien- und Zulassungsmeldungen bis zu drei Absaetze und 180 Woerter"},
    },
}
CTX_PROMPT = """Schreibe die Einordnung zu dieser Kurzmeldung fuer ein deutsches Finanzportal fuer Privatanleger.
Sie soll zeigen, wie diese Meldung zur AKTUELLEN, INDIVIDUELLEN Lage genau dieses Unternehmens passt. Es ist keine Checkliste und kein Schema:
Entscheide anhand von PRESSEMITTEILUNG und HINTERGRUND, was fuer dieses Unternehmen JETZT wirklich zaehlt, und schreibe darueber.
Moegliche Blickwinkel, von denen du nur die ein bis drei nimmst, die hier den Unterschied machen: Stellung gegenueber den konkreten Wettbewerbern
oder der Branche in dieser Phase; die Entwicklung der letzten Quartale und Jahre (Trend, Wendepunkt oder Ausreisser); die Themen, die das Unternehmen
gerade bewegen (Strategie, Fuehrung, Rechtsstreit, Regulierung, Zoelle, Uebernahmen, Produktzyklus); die Finanzlage (Schulden, Cashflow, Dividendendeckung).
Regeln:
- Beginne mit dem Punkt, der die Lage dieses Unternehmens heute am besten beschreibt, nicht mit Allgemeinplaetzen.
- Die Zwischenueberschrift benennt diese konkrete Lage (Firma, Thema, Zahl oder Konflikt), nicht das Wort 'Einordnung' und keine Formel,
  die auf jedes Unternehmen passen wuerde. Uebernimm keine Beispiele aus diesem Auftrag.
- Nutze nur Fakten aus PRESSEMITTEILUNG und HINTERGRUND. Zahlen aus dem HINTERGRUND mit Zeitbezug und als Einordnung
  ('im Vorjahr', 'laut Medienberichten'), wenige Zahlen. Nichts erfinden, keine Kaufempfehlung, keine Kursprognose.
- Gibt der HINTERGRUND wenig her, schreibe kurz und bleibe beim Belegten. Sachlich, Kritisches nennen. Deutsch."""
PROMPT = """Du schreibst Kurzmeldungen fuer ein deutsches Finanzportal fuer Privatanleger (Schwerpunkt Dividenden).
Unten steht eine Pressemitteilung. Entscheide zuerst, ob sie fuer Anleger relevant ist.

RELEVANT: Dividendenbeschluss oder -aenderung, Quartals- und Jahreszahlen, Prognoseaenderung, Aktienrueckkauf, Uebernahmen und
Verkaeufe, Wechsel in der Fuehrung, grosse Auftraege oder Vertraege, wesentliche Rechtsfragen, Kapitalmassnahmen.
Bei Pharma, Biotech und Medizintechnik ausserdem: Zulassungen und Zulassungsempfehlungen (FDA, EU-Kommission, CHMP, Japan, China),
Ergebnisse von Phase-2- und Phase-3-Studien (auch Ausfaelle und Rueckschlaege), Studienabbrueche, Rueckrufe, Lizenz- und Kooperationsvertraege.
Studienmeldungen sind auch dann relevant, wenn sie fuer sich genommen klein wirken (neue Auswertungen, Langzeitdaten, Phase-1-Ergebnisse,
Zulassungsantraege, Zulassungen in weiteren Laendern oder Indikationen): sie zeigen, wie die Pipeline vorankommt.
Dort NICHT RELEVANT: reine Einladungen zu Kongressen oder Investorenveranstaltungen ohne neue Daten.
Bei Studien und Zulassungen: Wirkstoff und Krankheit verstaendlich auf Deutsch nennen, die wichtigste Studienzahl (z. B. Ansprechrate, Risikosenkung) exakt aus dem Text.
NICHT RELEVANT: Produktwerbung, Veranstaltungs- und Webinar-Einladungen, Nachhaltigkeits- und Imagemeldungen, Preise und Auszeichnungen,
Routine (Hauptversammlungs-Einladung, Abstimmungsergebnisse, Satzungsaenderung, kleine Anleiheemissionen), Meldungen ohne Zahlen oder Folgen.

Wenn relevant, schreibe:
- Titel, Beschreibung und 4 bis 7 Saetze Text auf Deutsch, sachlich und ohne Wertung, Kaufempfehlung oder Prognose.
- Nenne nur Fakten und Zahlen, die woertlich im Text stehen. Zahlen exakt uebernehmen, Waehrung und Zeitraum nennen
  (zum Beispiel '1,02 US-Dollar je Aktie', 'im dritten Quartal 2026'). Nichts hinzuerfinden, nichts umrechnen.
- Erster Satz: Was ist passiert? Danach die wichtigsten Zahlen, zuletzt ein Satz mit dem naechsten Termin (zum Beispiel Zahltag), falls genannt.
- Ausschliesslich deutsche Sprache und deutsche Zahlenschreibweise (Dezimalkomma, Punkt als Tausendertrenner, 'US-Dollar' statt '$', 'Millionen' statt 'million'); keine englischen Fachbegriffe wie 'underlying profit', sondern 'zugrunde liegender Gewinn'.
- Betraege ab 1.000 Millionen immer in Milliarden (Mrd.) mit hoechstens zwei Nachkommastellen: 'rund 1,85 Mrd. Euro' statt '1.857 Mio. Euro' (Titel und Text).
- Vorgehen fuer die Ueberschrift: Lies besonders die erste Seite, dort stehen die Kernzahlen. Sammle zuerst vier bis sechs moegliche Nachrichtenwinkel (winkel_kandidaten)
  aus den Daten: Gewinn oder Gewinn je Aktie gegenueber Vorjahr oder Erwartung, Marge, operativer Gewinn, Free Cashflow, Prognose angehoben oder gesenkt oder bestaetigt,
  Dividende oder Rueckkauf, Schulden, ein starkes oder schwaches Segment oder eine Region, Sonderposten oder Abschreibung, Kosten, Auftragsbestand, Mengen gegen Preise,
  Aussagen des Managements zu Zukunft oder Risiken. Waehle dann den Winkel mit dem hoechsten Nachrichtenwert fuer Anleger (winkel) und baue die Ueberschrift darauf.
  Der Umsatz ist nur dann Aufhaenger, wenn er wirklich die Nachricht ist (zum Beispiel Rekord, deutlicher Einbruch, grosse Abweichung). Sonst kommt er hoechstens im Text vor.
- Titel abwechslungsreich: Nenne die eigentliche Nachricht dieser Meldung, nicht immer den Umsatz. Waehle, was bei diesem Unternehmen heute auffaellt
  (Gewinn, Marge, Prognose, Dividende, Rueckkauf, Schulden, ein Segment, Rekord oder Einbruch, Abweichung zum Vorjahr). Die Formel 'X steigert Umsatz auf Y'
  ist verboten, ebenso 'legt Zahlen vor'. Variiere Verben und Satzbau (zum Beispiel 'verdient', 'wächst', 'rutscht ins Minus', 'hebt Prognose', 'Gewinn je Aktie',
  'bricht ein', 'übertrifft'). Der Titel darf nicht wie eine der unten genannten juengsten Ueberschriften beginnen oder gebaut sein.
- Keine woertlichen Zitate, keine Ueberschriften, keine Aufzaehlungen.
- Der Firmenname steht im Titel.
- ist: nur bei Quartals-, Halbjahres- oder Jahreszahlen: Gewinn je Aktie (eps, bereinigt wenn ausgewiesen) und Umsatz (revenue, unit Mrd oder Mio) des Berichtszeitraums, exakt wie im Text; sonst leer lassen.
- termine: Veroeffentlichungstermine von Zahlen, Ex-Dividenden-Tage und Zahltage, die mit Tag, Monat und Jahr im Text stehen (auch bei nicht relevanten Meldungen). Nichts schaetzen.
- foto_person: nur setzen, wenn eine einzelne Person im Mittelpunkt steht (zum Beispiel Ernennung eines neuen Vorstandschefs), sonst leer."""

UA_HDR = ia.UA


def log(*a):
    print(*a, flush=True)


def load_json(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default


# ---------------------------------------------------------------- Unternehmensliste
def update_universe():
    raw = ia.http(CONSTITUENTS)
    rows = list(csv.DictReader(io.StringIO(raw)))
    out = []
    for r in rows:
        try:
            cik = int(r["CIK"])
        except Exception:
            continue
        out.append({"sym": r["Symbol"].strip().replace(".", "-"), "name": r["Security"].strip(), "cik": cik, "sektor": r.get("GICS Sector", "")})
    try:
        tick = json.loads(ia.http("https://www.sec.gov/files/company_tickers.json", ua=UA_HDR))
        by = {v["ticker"].upper(): v for v in tick.values()}
        for t in ADR:
            v = by.get(t)
            if v:
                out.append({"sym": t, "name": v["title"].title() if v["title"].isupper() else v["title"], "cik": int(v["cik_str"]), "sektor": "", "fpi": True})
            else:
                log(f"Hinweis: {t} nicht in der SEC-Liste")
    except Exception as e:
        log("Hinweis: ADR-Liste nicht ladbar:", str(e)[:100])
    if len(out) < 300:
        ia.fail(f"S&P-500-Liste unplausibel kurz ({len(out)}), nichts gespeichert.")
    json.dump({"updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "quelle": CONSTITUENTS, "firmen": out},
              open(UNIVERSE, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    log(f"{len(out)} Unternehmen gespeichert")


# ---------------------------------------------------------------- Kandidaten
def _parse_dt(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def edgar_candidates(firmen, done):
    """Neue 8-K-Meldungen der S&P-500-Firmen (pro Firma ein Abruf der letzten Einreichungen)."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=MAX_AGE_H)
    found = []
    for i, f in enumerate(firmen):
        try:
            sub = json.loads(ia.http(f"https://data.sec.gov/submissions/CIK{f['cik']:010d}.json", ua=UA_HDR, timeout=30))
            rec = sub["filings"]["recent"]
        except Exception as e:
            if i < 3 or i % 100 == 0:
                log(f"Hinweis: {f['sym']} nicht abrufbar ({str(e)[:80]})")
            time.sleep(0.15); continue
        for j, form in enumerate(rec.get("form", [])[:40]):
            if form != ("6-K" if f.get("fpi") else "8-K"):
                continue
            acc = rec["accessionNumber"][j]
            acc_dt = _parse_dt(rec["acceptanceDateTime"][j]) if rec.get("acceptanceDateTime") else None
            if acc_dt and acc_dt < cutoff:
                continue
            key = "sec:" + acc
            if key in done:
                continue
            items = {x.strip() for x in (rec.get("items", [""] * 999)[j] or "").split(",") if x.strip()}
            if items and items <= SKIP_ITEMS:
                continue
            found.append({"key": key, "sym": f["sym"], "name": f["name"], "acc": acc, "cik": f["cik"], "items": sorted(items),
                          "when": acc_dt.isoformat() if acc_dt else "", "src": "sec",
                          "primary": (rec.get("primaryDocument") or [""] * 999)[j], "fpi": bool(f.get("fpi"))})
        time.sleep(0.12)   # SEC erlaubt hoechstens 10 Abrufe pro Sekunde
    found.sort(key=lambda x: x["when"])
    return found


def edgar_press_release(c):
    """Findet in der 8-K die Pressemitteilung (EX-99) und liefert (text, url) oder None."""
    nodash = c["acc"].replace("-", "")
    base = f"https://www.sec.gov/Archives/edgar/data/{c['cik']}/{nodash}/"
    files = [x["name"] for x in json.loads(ia.http(base + "index.json", ua=UA_HDR))["directory"]["item"]]
    cand = [f for f in files if re.search(r"\.(htm|html|txt)$", f, re.I) and not re.search(r"(-index|^R\d+\.|xbrl|\.xml)", f, re.I)]
    ex = [f for f in cand if re.search(r"(^|[^0-9])99[-_.]?0?[1-9]?", f)]
    ex = [f for f in ex if re.search(r"99", f)]
    if not ex and c.get("fpi") and c.get("primary") and re.search(r"\.(htm|html|txt)$", c["primary"], re.I):
        ex = [c["primary"]]          # 6-K ohne eigene Anlage: Das Hauptdokument ist die Meldung
    if not ex:
        return None
    ex.sort(key=lambda f: (0 if re.search(r"99[-_.]?0?1", f) else 1, f))
    raw = ia.http(base + ex[0], ua=UA_HDR)
    txt = raw if ex[0].lower().endswith(".txt") else ia.html_to_text(raw)
    time.sleep(0.12)
    return txt, base + ex[0]


MARKT_FEED_SYM = "BFSE"  # Börse Frankfurt: Marktnews, nur mit Firmenbezug


def company_names():
    """Firmennamen aus Kennzahlen und Indexlisten, klein geschrieben."""
    names = set()
    kz = load_json(os.path.join(ROOT, "data", "kennzahlen.json"), {"werte": {}})
    for v in (kz.get("werte") or {}).values():
        if isinstance(v, dict) and v.get("name"):
            names.add(v["name"].lower())
    for fn in ("mdax.csv", "sdax.csv", "dax.csv"):
        p = os.path.join(ROOT, "data", "indizes", fn)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                for line in f.read().splitlines()[1:]:
                    first = line.split(";", 1)[0].strip()
                    if first:
                        names.add(first.lower())
    return {n for n in names if len(n) >= 4}


MARKT_THEMEN = ["anleihe", "anleihen", "bundesanleihe", "rohstoff", "rohstoffe", "gold", "silber", "kupfer",
                "öl", "rohöl", "brent", "erdgas", "weizen", "mais", "platin"]


def mentions_company(it, names):
    text = (it.get("title", "") + " " + it.get("text", "")).lower()
    return any(re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", text) for n in names)


def mentions_theme(it):
    text = (it.get("title", "") + " " + it.get("text", "")).lower()
    return any(re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", text) for t in MARKT_THEMEN)


def feed_candidates(sp_syms, done, gesundheit=()):
    sp_syms = set(sp_syms) | set(ADR.values())
    """Eintraege aus data/news.json fuer Titel, die nicht ueber die SEC laufen (Europa, Asien, ...), dazu Studien- und Zulassungsmeldungen aller Titel."""
    d = load_json(NEWS, {"items": []})
    cutoff = datetime.now(timezone.utc) - timedelta(hours=MAX_AGE_H)
    out = []
    names = None
    for it in d.get("items", []):
        sym = it.get("sym", "")
        if not sym:
            continue
        if sym in sp_syms and not ((sym in gesundheit or sym in PHARMA_ADR) and STUDIE_RE.search(it.get("title", ""))):
            continue
        if sym == MARKT_FEED_SYM:
            if names is None:
                names = company_names()
            if not (mentions_company(it, names) or mentions_theme(it)):
                continue
        dt = _parse_dt(it.get("date", ""))
        if dt and dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        if dt and dt < cutoff:
            continue
        key = "feed:" + (it.get("link") or it.get("title", ""))
        if key in done or not it.get("link"):
            continue
        out.append({"key": key, "sym": sym, "name": it.get("name") or sym, "title": it.get("title", ""), "link": it["link"],
                    "text": it.get("text", ""), "when": dt.isoformat() if dt else "", "src": "feed"})
    out.sort(key=lambda x: x["when"])
    return out


def feed_text(c):
    txt = c.get("text") or ""
    if len(txt) < 400:
        try:
            txt = ia.html_to_text(ia.http(c["link"], ua="Mozilla/5.0 (compatible; dividenden-rechner.de)"))
        except Exception as e:
            log(f"  Seite nicht abrufbar: {str(e)[:80]}")
    return txt, c["link"]



# ---------------------------------------------------------------- Websuche fuer Firmen ohne Feed (Asien)
def web_candidates(state, done, feed_syms, asien_ok, log):
    """Einmal pro Tag: Gemini sucht im Web nach Meldungen der letzten 24 Stunden bei den Asien-Firmen ohne eigenen Feed.
    Es zaehlt nur, was mit Quelle und Datum gefunden wird; die Seite der Quelle wird spaeter geholt und gegen den Text geprueft."""
    from zoneinfo import ZoneInfo
    now = datetime.now(ZoneInfo("Europe/Berlin"))
    if now.hour < 10 or state.get("websuche_tag") == now.strftime("%Y-%m-%d"):
        return []
    names = {}
    for line in open(os.path.join(ROOT, "data", "asia-seed.txt"), encoding="utf-8"):
        p = line.strip().split("|")
        if len(p) >= 2 and not line.startswith("#"):
            names[p[0]] = p[1]
    firmen = [(sym, names.get(sym, sym)) for sym in sorted(asien_ok) if sym not in feed_syms]
    gruppen = {}
    for sym, name in firmen:
        gruppen.setdefault(sym.rsplit(".", 1)[-1] if "." in sym else "X", []).append((sym, name))
    batches = []
    for suf in sorted(gruppen):
        g = gruppen[suf]
        batches += [g[i:i + 9] for i in range(0, len(g), 9)]
    key = ia.api_key(); found = []; ok_all = True
    heute = now.date(); gestern = heute - timedelta(days=1)
    for b in batches:
        liste = "; ".join(f"{sym} ({name})" for sym, name in b)
        prompt = ("Suche mit der Websuche nach Meldungen der letzten 24 Stunden von diesen boersennotierten Unternehmen: " + liste + ". "
                  "Gesucht sind nur Pressemitteilungen oder Boersenmitteilungen mit Geschaeftszahlen, Dividende, Aktienrueckkauf, Prognose, Uebernahme oder Fuehrungswechsel. "
                  "Gib pro gefundener Meldung genau eine Zeile aus im Format: SYMBOL | Datum (TT.MM.JJJJ) | Kernaussage in einem Satz | URL der Originalquelle "
                  "(bevorzugt Pressemitteilung oder Boersenportal, sonst Nachrichtenagentur). Gibt es bei einem Unternehmen nichts Neues, lass es weg. "
                  "Gibt es bei keinem etwas, antworte nur mit: KEINE. Erfinde nichts, keine Meldungen, die aelter als 24 Stunden sind.")
        text, srcs = ia.ground(prompt, key)
        if not text:
            ok_all = False; log("  Websuche: keine Antwort (Kontingent?)"); break
        for ln in text.splitlines():
            parts = [x.strip() for x in ln.strip().lstrip("-* ").split("|")]
            if len(parts) < 4 or parts[0] not in dict(b):
                continue
            sym, dat, kern, link = parts[0], parts[1], parts[2], parts[3]
            m = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", dat)
            m2 = re.search(r"https?://\S+", link)
            if not m or not m2:
                continue
            try:
                d = datetime(int(m.group(3)), int(m.group(2)), int(m.group(1))).date()
            except ValueError:
                continue
            if d not in (heute, gestern):
                continue
            k = "web:" + sym + ":" + re.sub(r"\W+", "", kern.lower())[:40]
            if k in done:
                continue
            found.append({"key": k, "sym": sym, "name": dict(b)[sym], "title": kern, "link": m2.group(0).rstrip(").,"), "text": "", "when": now.isoformat(), "src": "web"})
    if ok_all:
        state["websuche_tag"] = now.strftime("%Y-%m-%d")
    log(f"Websuche Asien: {len(batches)} Suchen, {len(found)} Treffer")
    return found

# ---------------------------------------------------------------- Schreiben
def recent_titles(n=25):
    fs = A.all_md()[:n]
    out = []
    for f in fs:
        m = re.search(r'^title:\s*"?(.*?)"?\s*$', open(f, encoding="utf-8").read(1500), re.M)
        if m: out.append("- " + m.group(1)[:110])
    return "\n".join(out)


BORING = re.compile(r"(steigert|erhöht|erhoeht|verbessert|steigt|wächst|waechst|legt zu|sinkt|senkt|verringert)\s+(\w+\s+){0,3}(Quartals|Jahres|Halbjahres|Netto)?[-]?(Umsatz|Erlös|Erloes)|Umsatz\s+(steigt|wächst|waechst|sinkt|legt|klettert|fällt|faellt)|\blegt Zahlen vor\b|veröffentlicht (Finanz)?(ergebnisse|zahlen)|Quartalszahlen Q\d", re.I)


def generate(c, text):
    mock = os.environ.get("KURZ_MOCK")
    if mock:
        d = json.load(open(mock, encoding="utf-8"))
        return d.get(c["key"]) or d.get("*")
    prompt = f"{PROMPT}\n\nJUENGSTE UEBERSCHRIFTEN (nicht nachahmen):\n{recent_titles()}\n\nUNTERNEHMEN: {c['name']} ({c['sym']})\n\nPRESSEMITTEILUNG:\n{text[:60000]}"
    out = ia._generate([{"text": prompt}], SCHEMA, ia.api_key())
    if out and out.get("relevant") and BORING.search(out.get("title", "")):
        print("  Ueberschrift zu uebliche Formel, zweiter Versuch:", out["title"])
        hint = (f"\n\nDEIN ERSTER TITEL WAR ZU UEBLICH: '{out['title']}'. Winkel zur Auswahl waren: {'; '.join(out.get('winkel_kandidaten') or [])}. "
                "Schreibe die Ueberschrift neu auf Basis eines anderen Winkels als dem Umsatz (zum Beispiel Gewinn, Marge, Prognose, Segment, Dividende, Rueckkauf), "
                "ohne 'Umsatz steigt', 'steigert Umsatz' oder 'legt Zahlen vor'. Titel und Beschreibung entsprechend anpassen, Text nur wenn noetig.")
        try:
            out2 = ia._generate([{"text": prompt + hint}], SCHEMA, ia.api_key())
            if out2 and out2.get("title") and not BORING.search(out2["title"]):
                return out2
            if out2 and out2.get("title"):
                out["title"] = out2["title"]; out["description"] = out2.get("description") or out["description"]
        except SystemExit:
            pass
    return out


PHARMA_BG = ("Es geht um eine Studien- oder Zulassungsmeldung. Recherchiere dazu gezielt, mit Zahlen und Zeitangaben: "
             "(1) Pipeline: In welcher Phase steht der Wirkstoff, welche naechsten Schritte und Termine (Daten, Zulassungsantrag, Entscheidung) sind angekuendigt, "
             "welche weiteren Indikationen laufen, wie wichtig ist der Wirkstoff fuer das Unternehmen (z. B. als Ersatz fuer Umsaetze mit auslaufendem Patentschutz). "
             "(2) Markt: Krankheit verstaendlich erklaert, Zahl der Patienten, bisherige Standardtherapie, konkurrierende Mittel und Firmen mit deren Stand, "
             "Marktgroesse oder erwartete Spitzenumsaetze laut Unternehmen oder Analysten (mit Quelle). "
             "(3) Chancen und Risiken: Was die Daten zeigen und was noch fehlt (Studiendesign, Vergleich mit Konkurrenzdaten, Nebenwirkungen), "
             "typische Erfolgswahrscheinlichkeit in dieser Phase, offene Fragen zu Preis und Erstattung. ")


def background(c, text, pharma=False):
    """Websuche (Gemini) mit Hintergrund zu Peers, Vergangenheit, aktuellen Themen und Finanzlage. Liefert (Text, Quellen)."""
    if os.environ.get("KURZ_MOCK"):
        m = json.load(open(os.environ["KURZ_MOCK"], encoding="utf-8")).get("_hintergrund", "")
        return m, []
    prompt = (f"Recherchiere mit der Websuche knappen Hintergrund zu {c['name']} ({c['sym']}) zu dieser Meldung: {text[:1500]}\n\n"
              + (PHARMA_BG if pharma else "") +
              "Finde zuerst heraus, was fuer dieses Unternehmen gerade die entscheidenden Themen sind, und liefere dazu Stichpunkte auf Deutsch mit Zahlen und Zeitangaben. Beruecksichtige, soweit sie jetzt wichtig sind: Vergleich mit den konkreten Wettbewerbern und der Branche, Entwicklung der letzten Quartale und Jahre, aktuelle Unternehmensthemen (Strategie, Fuehrungswechsel, Rechtsstreit, Regulierung, Zoelle, Uebernahmen) und Finanzlage (Schulden, Cashflow, Rating, Dividendenhistorie). Die Gewichtung richtet sich nach der aktuellen Lage dieses Unternehmens, nicht nach einem festen Schema. Berichte sachlich und kritisch. Nenne zu jeder Zahl Jahr oder Quartal. Erfinde nichts; was du nicht findest, laesst du weg.")
    return ia.ground(prompt, ia.api_key())


CTX_PHARMA = """
DIES IST EINE STUDIEN- ODER ZULASSUNGSMELDUNG. Die Einordnung beantwortet dann immer drei Fragen, in eigenen Worten und ohne Aufzaehlungszeichen:
Wo steht der Wirkstoff in der Pipeline und was kommt als Naechstes? Wie gross ist der Markt, wer sind die Konkurrenten und wie schlaegt sich das Mittel im Vergleich?
Wie stehen die Chancen, und was ist noch offen oder riskant? Bei diesen Meldungen darf die Einordnung bis 180 Woerter lang sein.
Zahlen zu Markt und Spitzenumsatz nur aus dem HINTERGRUND und mit Quelle im Satz ('laut Unternehmen', 'Analysten erwarten'); Unbelegtes weglassen."""


def context_part(c, text, out, bg):
    """Zweiter Modellaufruf: Einordnung aus Pressemitteilung und Hintergrund."""
    mock = os.environ.get("KURZ_MOCK")
    if mock:
        d = json.load(open(mock, encoding="utf-8")).get("_einordnung")
        return d
    pharma = out.get("category") == "Studien & Zulassungen"
    prompt = (f"{CTX_PROMPT}{CTX_PHARMA if pharma else ''}\n\nUNTERNEHMEN: {c['name']} ({c['sym']})\n\nKURZMELDUNG (bereits geschrieben):\n{out['body_markdown']}\n\n"
              f"PRESSEMITTEILUNG (Auszug):\n{text[:8000]}\n\nHINTERGRUND (per Websuche):\n{bg[:8000] or '(keiner verfuegbar)'}")
    return ia._generate([{"text": prompt}], CTX_SCHEMA, ia.api_key())


def ausbau(c, text, out, bg):
    """Kurzmeldung zum vollstaendigen Artikel ausbauen (tools/kurz_ausbau.py). Liefert (Text, ok)."""
    if os.environ.get("KURZ_MOCK"):
        m = json.load(open(os.environ["KURZ_MOCK"], encoding="utf-8")).get("_ausbau")
        gen = lambda p, sch: m
    else:
        gen = lambda p, sch: ia._generate([{"text": p}], sch, ia.api_key())
    body, _, ok = KA.ausbauen(c, text, out, bg, gen, strip=strip_unverified)
    return body, ok


def person_photo(c, person, slug):
    """Portraet der genannten Person von Wikimedia Commons (freie Lizenz); None, wenn keins eindeutig passt."""
    import urllib.parse
    from io import BytesIO
    from PIL import Image
    if os.environ.get("KURZ_MOCK"):
        return None
    ua = "dividenden-rechner.de Magazin-Agent (https://www.dividenden-rechner.de)"
    seen = {}
    for term in (person, f"{person} {c['name']}"):
        q = urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search", "gsrsearch": term, "gsrnamespace": 6, "gsrlimit": 15,
                                    "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 900})
        try:
            data = json.loads(ia.http("https://commons.wikimedia.org/w/api.php?" + q, ua=ua))
        except Exception as e:
            log("  Commons nicht erreichbar:", str(e)[:80]); continue
        for pg in (data.get("query", {}).get("pages", {}) or {}).values():
            ii = (pg.get("imageinfo") or [{}])[0]; md = ii.get("extmetadata", {})
            title = pg.get("title", ""); lic = ia._strip(md.get("LicenseShortName", {}).get("value", ""))
            if (ii.get("mime") != "image/jpeg" or ii.get("width", 0) < 500 or ia.BAD_TITLE.search(title) or not ia.OK_LIC.search(lic)
                    or re.search(r"-(NC|ND)", lic) or ia._strip(md.get("Restrictions", {}).get("value", "")) or not ii.get("thumburl")):
                continue
            seen[title] = {"title": title, "thumb": ii["thumburl"], "page": ii.get("descriptionurl", ""), "lic": lic,
                           "artist": ia._strip(md.get("Artist", {}).get("value", "")) or "Unbekannt",
                           "desc": ia._strip(md.get("ImageDescription", {}).get("value", ""))[:200],
                           "date": ia._strip(md.get("DateTimeOriginal", {}).get("value", ""))[:10]}
    cands = list(seen.values())[:20]
    log(f"  Foto-Kandidaten fuer {person}: {len(cands)}")
    if not cands:
        return None
    listing = "\n".join(f"{i}: {x['title']} | {x['desc']} | {x['date']}" for i, x in enumerate(cands))
    prompt = (f"Welches Foto zeigt eindeutig {person} ({c['name']})? Der Name muss im Dateititel oder in der Beschreibung stehen, "
              "das Foto soll die Person allein oder klar erkennbar im Mittelpunkt zeigen und nicht stark veraltet sein. "
              "Wenn keins sicher passt, antworte -1.\n\n" + listing)
    try:
        idx = ia._generate([{"text": prompt}], {"type": "OBJECT", "required": ["index"], "properties": {"index": {"type": "INTEGER"}}}, ia.api_key())["index"]
    except SystemExit:
        return None
    if not (isinstance(idx, int) and 0 <= idx < len(cands)):
        return None
    ph = cands[idx]
    try:
        im = Image.open(BytesIO(ia.http(ph["thumb"], binary=True, ua=ua))).convert("RGB")
        im.thumbnail((900, 900))
        rel = f"assets/magazin/{slug}-foto.jpg"
        os.makedirs(os.path.join(ROOT, "assets", "magazin"), exist_ok=True)
        im.save(os.path.join(ROOT, rel), "JPEG", quality=85, optimize=True)
    except Exception as e:
        log("  Foto nicht speicherbar:", str(e)[:80]); return None
    return {"rel": rel, "alt": f"Foto von {person}", "credit": ia.photo_credit(ph), "source": ph["page"]}


def _nums(t):
    return [re.sub(r"[.,]", "", x) for x in re.findall(r"\d[\d.,]*\d|\d", t)]


def _mrd_ok(d, have, tok=""):
    """'1,85 Mrd.' ist eine zulaessige Umrechnung, wenn im Original eine Zahl >= 1.000 (Millionen) mit diesen fuehrenden Ziffern steht."""
    for h in have:
        if len(h) >= 4 and h[0] != "0":
            parts = re.split(r"[.,]", tok)
            ints = len(parts[0]) if len(parts) > 1 and len(parts[-1]) <= 2 else len(d)
            if tok and ints != len(h) - 3:
                continue
            for n in (2, 3):
                if len(d) == n and len(h) >= n and (d == h[:n] or d == str(int(h[:n]) + (1 if int(h[n]) >= 5 else 0))):
                    return True
    return False


def unverified_numbers(body, source):
    """Zahlen im Text, die nicht als eigene Zahl im Original vorkommen (Trennzeichen werden ignoriert).
    Erlaubt: Millionen -> Milliarden (Mrd.), wenn der Wert aus einer Zahl im Original gerundet wurde."""
    have = set(_nums(source))
    have |= {h.rstrip("0") for h in have if h.rstrip("0")}
    bad = []
    for m in re.finditer(r"\d[\d.,]*\d|\d", body):
        tok = m.group(0)
        d = re.sub(r"[.,]", "", tok)
        if len(d) <= 1:
            continue
        if d in have or d.rstrip("0") in have:
            continue
        if re.match(r"\s*(Mrd|Milliarden)", body[m.end():m.end() + 14]) and _mrd_ok(d.rstrip("0") or d, have, tok):
            continue
        bad.append(tok)
    return bad


_ABK = ["Mrd.", "Mio.", "Bio.", "ca.", "rd.", "Nr.", "z. B.", "d. h.", "u. a.", "bzw.", "vs.", "Dr.", "Inc.", "Corp.", "Co.", "Ltd.", "U.S.", "St."]


def _sentences(par):
    """Zerlegt einen Absatz in Saetze, ohne bei Abkuerzungen wie 'Mrd.' zu trennen."""
    t = par
    for i, a in enumerate(_ABK):
        t = t.replace(a, a.replace(".", "\u2024"))
    parts = re.split(r"(?<=[.!?])\s+(?=[A-ZÄÖÜ\"„(\[*])", t)
    return [x.replace("\u2024", ".") for x in parts if x.strip()]


def strip_unverified(md, source):
    """Entfernt Saetze und Listenpunkte mit Zahlen, die nicht im Original (source) stehen.
    Liefert (bereinigter Text, entfernte Zahlen)."""
    removed, out = [], []
    for par in md.strip().split("\n\n"):
        lines = par.split("\n")
        if all(re.match(r"\s*([-*]|\d+\.)\s", l) for l in lines if l.strip()):
            keep = []
            for l in lines:
                b = unverified_numbers(l, source)
                if b: removed += b
                else: keep.append(l)
            if keep: out.append("\n".join(keep))
            continue
        if par.lstrip().startswith(("#", "|", "!", "<!--")):
            b = unverified_numbers(par, source)
            if b and not par.lstrip().startswith("#"):
                removed += b; continue
            out.append(par); continue
        keep = []
        for sent in _sentences(par):
            b = unverified_numbers(sent, source)
            if b: removed += b
            else: keep.append(sent)
        if keep: out.append(" ".join(keep))
    return "\n\n".join(out).strip(), removed


TERMINE = os.path.join(ia.ROOT, "data", "termine.json")


def save_termine(c, termine, text, url):
    """Termine aus der Meldung in data/termine.json (Earnings-Seite). Nur, wenn Jahr, Tag und Betrag im Original stehen."""
    nums = {str(int(x)) for x in re.findall(r"\d+", text)}; allnums = set(_nums(text))
    d = load_json(TERMINE, {"termine": []})
    have = {(t["sym"], t["art"], t["datum"]) for t in d["termine"]}
    new = 0
    for t in termine:
        m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", (t.get("datum") or "").strip())
        if not m or str(int(m.group(1))) not in nums or str(int(m.group(3))) not in nums:
            continue
        b = (t.get("betrag") or "").strip()
        if b and re.sub(r"[.,]", "", b) not in allnums and re.sub(r"[.,]", "", b).rstrip("0") not in allnums:
            b = ""
        key = (c["sym"], t["art"], t["datum"])
        if key in have:
            continue
        d["termine"].append({"sym": c["sym"], "name": c.get("name", c["sym"]), "art": t["art"], "datum": t["datum"],
                             "betrag": b, "waehrung": (t.get("waehrung") or "").strip()[:4], "quelle": url})
        have.add(key); new += 1
    cut = (datetime.now(timezone.utc) - timedelta(days=14)).strftime("%Y-%m-%d")
    d["termine"] = sorted([t for t in d["termine"] if t["datum"] >= cut], key=lambda t: (t["datum"], t["sym"]))
    json.dump(d, open(TERMINE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if new:
        log(f"  {new} Termin(e) gespeichert")


def slugify(s):
    s = s.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:70] or "meldung"


def esc_yaml(s):
    return str(s).replace("\\", " ").replace('"', "'").replace("\n", " ").strip()


def write_post(c, out, url, bad, ctx=None, srcs=None, photo=None, slides=None, body=None, entwurf=""):
    now = datetime.now(ZoneInfo("Europe/Berlin"))
    slug = slugify(out.get("slug") or out["title"])
    existing = A.find(slug)
    if existing:
        log("  gibt es schon:", os.path.basename(existing)); return None
    stamp = now.strftime("%Y-%m-%d-%H%M")
    path = A.path_for(stamp, slug)
    name = "Pressemitteilung " + c["name"] + (" (SEC-Meldung)" if c["src"] == "sec" else "")
    head = ["---", f'title: "{esc_yaml(out["title"])}"', f'description: "{esc_yaml(out["description"])}"', f"date: {now.strftime('%Y-%m-%d %H:%M')}",
            f'author: "{ia.CFG["author"]}"', f'author_bio: "{esc_yaml(ia.CFG["author_bio"])}"', f'category: {out.get("category") or "Sonstige Meldung"}',
            "typ: kurz", f'quelle_url: {url}', f'quelle_name: "{esc_yaml(name)}"', f'logo_symbol: {c["sym"]}', f'logo_name: "{esc_yaml(c["name"])}"']
    if photo:
        head += [f'image: {photo["rel"]}', f'image_alt: "{esc_yaml(photo["alt"])}"', f'image_credit: "{esc_yaml(photo["credit"])}"', f'image_source: {photo["source"]}']
    if bad or entwurf:
        head.append("draft: true")
    head.append("---")
    fertig = body is not None
    body = (body if fertig else out["body_markdown"]).strip()
    if slides:
        first, _, rest = body.partition("\n\n")
        figs = "".join(f"\n\n![{esc_yaml(sl['alt'])}](/{sl['rel']})\n*Folie aus der Ergebnispraesentation von {c['name']} (Quelle: Unternehmen)*" for sl in slides)
        body = first + figs + ("\n\n" + rest if rest else "")
    if ctx and not fertig:
        body += f"\n\n## {ctx['einordnung_titel'].strip()}\n\n{ctx['einordnung_markdown'].strip()}"
    if (ctx or fertig) and srcs:
        if True:
            body += "\n\nWeitere Quellen zum Hintergrund: " + " · ".join(f"[{(ti or u)[:60]}]({u})" for ti, u in srcs[:5])
    if entwurf:
        body = f"<!-- PRÜFEN: {entwurf} -->\n\n" + body
    if bad:
        body = f"<!-- PRÜFEN: Diese Zahlen stehen nicht im Originaltext: {', '.join(bad)}. Bitte pruefen, dann 'draft: true' loeschen. -->\n\n" + body
    from umlaut_fix import fix_artikel   # ASCII-Umschreibungen (Geschaeft, waehrend, Fuer) reparieren
    open(path, "w", encoding="utf-8").write(fix_artikel("\n".join(head) + "\n" + body + "\n"))
    return path


def has_recent_article(sym, days=3):
    """True, wenn es zu dieser Firma in den letzten Tagen schon einen langen Artikel (oder Entwurf) gibt."""
    cut = datetime.now() - timedelta(days=days)
    for f in A.rel_all():
        if not f.endswith(".md") or f.startswith(("_", "README")):
            continue
        try:
            t = open(os.path.join(OUT_DIR, f), encoding="utf-8").read(2500)
        except Exception:
            continue
        if re.search(rf"^logo_symbol:\s*\"?{re.escape(sym)}\"?\s*$", t, re.M) and not re.search(r"^typ:\s*kurz", t, re.M):
            m = re.search(r"^date:\s*(\d{4}-\d{2}-\d{2})", t, re.M)
            if m and datetime.strptime(m.group(1), "%Y-%m-%d") >= cut:
                return True
    return False


_ZAHLEN = {"Quartalszahlen", "Zahlen", "Jahresbericht", "Halbjahreszahlen", "Ausblick"}


def cat_group(cat):
    return "zahlen" if cat in _ZAHLEN else cat


def sec_nummer(url):
    """Einreichungsnummer (accession) aus einer SEC-Adresse, sonst ''."""
    m = re.search(r"edgar/data/\d+/(\d{18})", url or "")
    return m.group(1) if m else ""


def gleiche_einreichung(url, days=5):
    """Datei einer Meldung aus derselben SEC-Einreichung (gleiches Ereignis, nur andere Anlage oder Fassung), sonst ''."""
    acc = sec_nummer(url)
    if not acc:
        return ""
    cut = datetime.now() - timedelta(days=days)
    for f in A.rel_all():
        if not f.endswith(".md") or f.startswith(("_", "README")):
            continue
        try:
            t = open(os.path.join(OUT_DIR, f), encoding="utf-8").read(3000)
        except Exception:
            continue
        mq = re.search(r"^quelle_url:\s*(\S+)", t, re.M)
        md = re.search(r"^date:\s*(\d{4}-\d{2}-\d{2})", t, re.M)
        if mq and sec_nummer(mq.group(1)) == acc and md and datetime.strptime(md.group(1), "%Y-%m-%d") >= cut:
            return f
    return ""


def duplicate_of(sym, category, days=3):
    """Dateiname eines Artikels (lang, kurz oder Entwurf) zur selben Firma und Themengruppe in den letzten Tagen, sonst ''.
    Verhindert mehrere Meldungen zum selben Ereignis (zum Beispiel 6-K, Anlagen und Feed-Eintraege zum selben Quartalsbericht)."""
    cut = datetime.now() - timedelta(days=days)
    for f in A.rel_all():
        if not f.endswith(".md") or f.startswith(("_", "README")):
            continue
        try:
            t = open(os.path.join(OUT_DIR, f), encoding="utf-8").read(3000)
        except Exception:
            continue
        if not re.search(rf"^logo_symbol:\s*\"?{re.escape(sym)}\"?\s*$", t, re.M):
            continue
        mc = re.search(r"^category:\s*\"?([^\"\n]+?)\"?\s*$", t, re.M)
        md = re.search(r"^date:\s*(\d{4}-\d{2}-\d{2})", t, re.M)
        if mc and md and cat_group(mc.group(1).strip()) == cat_group(category) and datetime.strptime(md.group(1), "%Y-%m-%d") >= cut:
            return f
    return ""


SLIDE_SCHEMA = {"type": "OBJECT", "required": ["folien"], "properties": {"folien": {"type": "ARRAY", "description": "Hoechstens zwei geeignete Folien, sonst leer", "items": {
    "type": "OBJECT", "required": ["index", "alt"], "properties": {
        "index": {"type": "INTEGER", "description": "Nummer des Bildes (ab 0)"},
        "alt": {"type": "STRING", "description": "Sachliche Bildbeschreibung auf Deutsch, ein Satz, ohne Zahlen"}}}}}}


def edgar_slide_images(c, limit=12):
    """Folien aus Anlagen EX-99.2 ff. der 8-K/6-K: Bilder in HTML-Anlagen oder Seiten einer PDF-Anlage. Liefert [(name, PIL-Bild)]."""
    import io, subprocess, tempfile
    from PIL import Image
    nodash = c["acc"].replace("-", "")
    base = f"https://www.sec.gov/Archives/edgar/data/{c['cik']}/{nodash}/"
    files = [x["name"] for x in json.loads(ia.http(base + "index.json", ua=UA_HDR))["directory"]["item"]]
    ex = [f for f in files if re.search(r"99[-_.]?0?[2-9]", f) and re.search(r"\.(htm|html|pdf)$", f, re.I)]
    out = []
    for f in ex[:3]:
        try:
            if f.lower().endswith(".pdf"):
                with tempfile.TemporaryDirectory() as td:
                    pdf = os.path.join(td, "d.pdf"); open(pdf, "wb").write(ia.http(base + f, binary=True, ua=UA_HDR))
                    subprocess.run(["pdftoppm", "-r", "80", "-f", "1", "-l", "14", "-png", pdf, os.path.join(td, "p")], check=True, capture_output=True, timeout=120)
                    for pg in sorted(glob.glob(os.path.join(td, "p*.png"))):
                        out.append((f, Image.open(pg).convert("RGB").copy()))
            else:
                htm = ia.http(base + f, ua=UA_HDR)
                for src in re.findall(r"<img[^>]+src=[\"']([^\"']+)", htm, re.I)[:40]:
                    if not re.search(r"\.(jpe?g|png|gif)$", src, re.I) or src.startswith("http"):
                        continue
                    data = ia.http(base + src, binary=True, ua=UA_HDR); time.sleep(0.12)
                    if len(data) < 30000:
                        continue
                    im = Image.open(io.BytesIO(data)).convert("RGB")
                    if im.width >= 600 and 1.2 <= im.width / max(im.height, 1) <= 2.2:
                        out.append((src, im))
        except Exception as e:
            log("  Folien-Anlage nicht lesbar:", f, str(e)[:80])
        if len(out) >= limit:
            break
    return out[:limit]


def slides_for(c, slug):
    """Waehlt per Gemini (Bilder) ein bis zwei aussagekraeftige Folien, speichert sie unter assets/magazin/ und liefert [{rel, alt}]."""
    import io, base64
    imgs = edgar_slide_images(c)
    if len(imgs) < 3:
        return []
    parts = [{"text": f"Das sind {len(imgs)} Folien (Nummer 0 bis {len(imgs) - 1}) aus der Ergebnispraesentation von {c['name']}. Waehle hoechstens zwei Folien, die ein "
                      "aussagekraeftiges Diagramm oder eine Tabelle mit Kernzahlen zeigen (Umsatz, Gewinn, Segmente, Prognose, Kapitalrueckfluss). Nicht geeignet: Titelfolie, "
                      "Haftungsausschluss, Agenda, Portraets, reine Fotos, Textwuesten. Wenn keine geeignet ist, gib eine leere Liste zurueck."}]
    for i, (_, im) in enumerate(imgs):
        t = im.copy(); t.thumbnail((900, 900)); b = io.BytesIO(); t.save(b, "JPEG", quality=70)
        parts += [{"text": f"Folie {i}:"}, {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(b.getvalue()).decode()}}]
    sel = ia._generate(parts, SLIDE_SCHEMA, ia.api_key()) or {}
    res = []
    for n, f in enumerate((sel.get("folien") or [])[:2], 1):
        i = f.get("index")
        if not isinstance(i, int) or not (0 <= i < len(imgs)):
            continue
        im = imgs[i][1]; im.thumbnail((1600, 1600))
        rel = f"assets/magazin/{slug}-folie{n}.jpg"
        os.makedirs(os.path.join(ia.ROOT, "assets", "magazin"), exist_ok=True)
        im.save(os.path.join(ia.ROOT, rel), "JPEG", quality=85)
        res.append({"rel": rel, "alt": (f.get("alt") or "Folie aus der Ergebnispraesentation").strip()})
    return res


def long_article(c, state):
    """Bei Quartalszahlen einer Firma aus der Beobachtungsliste: IR-Agent starten (langer Artikel als Entwurf)."""
    import subprocess
    done = state["done"]; fails = state.setdefault("fails", {})
    key = "ir:" + c["acc"]
    if has_recent_article(c["sym"]):
        done[key] = datetime.now(timezone.utc).strftime("%Y-%m-%d"); log(f"  {c['sym']}: es gibt schon einen aktuellen Artikel"); return False
    if key in done or fails.get(key, 0) >= 3:
        return False
    cmd = [sys.executable, os.path.join(ROOT, "tools", "ir_agent.py"), "--ticker", c["sym"], "--art", "ergebnisse"]
    log(f"  IR-Agent startet fuer {c['sym']} (Entwurf)")
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=900, cwd=ROOT)
    except Exception as e:
        fails[key] = fails.get(key, 0) + 1; log("  IR-Agent Fehler:", str(e)[:100]); return False
    tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
    if r.returncode == 0:
        done[key] = datetime.now(timezone.utc).strftime("%Y-%m-%d"); log("  IR-Agent fertig:", " | ".join(tail)[:200]); return True
    msg = " ".join(tail)
    if "gibt es schon" in msg or "Es gibt schon einen Artikel" in msg:
        done[key] = datetime.now(timezone.utc).strftime("%Y-%m-%d"); log("  Artikel gibt es schon"); return False
    fails[key] = fails.get(key, 0) + 1; log("  IR-Agent gescheitert:", msg[:200]); return False


DAILY_CALLS = int(os.environ.get("KURZ_DAILY_CALLS", "400"))   # Gemini-Aufrufe pro Tag, die der Agent insgesamt einplant
DAY_SHARE = float(os.environ.get("KURZ_DAY_SHARE", "0.5"))      # Anteil, der tagsueber (Berlin 6 bis 20 Uhr) verbraucht werden darf; Rest bleibt fuer den Abend
CALLS_PER_POST = 3                                              # Auswahl und Text, Hintergrundrecherche, Ausbau (Kontext, Kennzahlen, Einordnung)


def budget_day():
    """Google zaehlt die Tageskontingente ab Mitternacht US-Westkueste (PT)."""
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo("America/Los_Angeles")).strftime("%Y-%m-%d")


def budget_allowed():
    from zoneinfo import ZoneInfo
    h = datetime.now(ZoneInfo("Europe/Berlin")).hour
    return int(DAILY_CALLS * (DAY_SHARE if 6 <= h < 20 else 1.0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--update-universe", action="store_true")
    ap.add_argument("--max", type=int, default=30)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--offline", help="JSON-Liste fertiger Kandidaten (key, sym, name, src, text, link) statt Netzabruf")
    a = ap.parse_args()
    if a.update_universe:
        return update_universe()
    state = load_json(STATE, {"done": {}})
    done = state["done"]
    done.update(load_json(os.path.join(ROOT, "data", "kurz-schnell-state.json"), {}).get("done", {}))   # vom Schnell-Workflow schon behandelt
    if a.offline:
        cands = json.load(open(a.offline, encoding="utf-8"))
    else:
        uni = load_json(UNIVERSE, None)
        if not uni:
            ia.fail("data/universe.json fehlt: erst --update-universe ausfuehren.")
        firmen = uni["firmen"]
        cands = edgar_candidates(firmen, done) + feed_candidates({f["sym"] for f in firmen}, done, {f["sym"] for f in firmen if f.get("sektor") == "Health Care"}) + nsm.candidates(MAX_AGE_H, done, log)
    watch = set(load_json(WATCHLIST, {}).get("tickers", []))
    big = {f["sym"] for f in load_json(os.path.join(ia.ROOT, "data", "feeds.json"), {"feeds": []})["feeds"]}
    if not a.offline and not a.dry and not os.environ.get("KURZ_MOCK"):
        prio0 = load_json(os.path.join(ROOT, "data", "kurz-prioritaet.json"), {})
        try:
            cands += web_candidates(state, done, big, set(prio0.get("asien_behalten", [])), log)
        except Exception as e:
            log(f"Websuche Asien fehlgeschlagen: {str(e)[:120]}")
    cands.sort(key=lambda c: str(c.get("when") or ""), reverse=True)   # Neueste zuerst: bei knappem Kontingent kommen aktuelle Meldungen vor liegengebliebenen
    prio = load_json(os.path.join(ROOT, "data", "kurz-prioritaet.json"), {})
    ki = set(prio.get("ki", [])); asien_ok = set(prio.get("asien_behalten", []))
    def tier(c):
        sym = c["sym"]
        if sym in watch or sym in ki: return 0
        if sym in big or c.get("src") == "web": return 1
        return 2
    def asien_unbekannt(c):
        sym = c["sym"]
        return sym.rsplit(".", 1)[-1] in ("T", "KS", "NS", "HK", "TW", "AX", "JK", "SI") and sym not in asien_ok and sym not in watch and sym not in ki
    vorher = len(cands)
    cands = [c for c in cands if not asien_unbekannt(c)]
    if vorher != len(cands): log(f"{vorher - len(cands)} Meldungen unbekannter asiatischer Firmen uebersprungen")
    cands.sort(key=tier)   # Wichtige Firmen zuerst (stabil: neueste vorn)
    bud = state.setdefault("budget", {"day": "", "n": 0})
    if bud["day"] != budget_day():
        bud.update(day=budget_day(), n=0)
    log(f"{len(cands)} neue Kandidaten, Budget heute {bud['n']}/{budget_allowed()} Aufrufe")
    made = 0; longs = 0; fails = 0
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    for c in cands:
        if made >= a.max:
            log("Obergrenze erreicht, Rest beim naechsten Lauf."); break
        if not os.environ.get("KURZ_MOCK") and bud["n"] + CALLS_PER_POST > budget_allowed():
            log(f"Tagesbudget fuer diese Tageszeit erreicht ({bud['n']}/{budget_allowed()}), Rest spaeter."); break
        if tier(c) == 2 and not os.environ.get("KURZ_MOCK") and bud["n"] >= prio.get("stufe3_anteil", 0.4) * budget_allowed():
            continue   # uebrige Firmen nur, solange das Tagesbudget noch reichlich ist
        if fails >= 2:
            log("Modelle liefern nichts mehr (Kontingent?), Lauf wird beendet."); break
        log(f"- {c['sym']} {c['key']}")
        try:
            if c.get("text"):
                text, url = c["text"], c.get("link") or c.get("url", "")
            elif c["src"] == "sec":
                r = edgar_press_release(c)
                if not r:
                    log("  keine Pressemitteilung in der Meldung"); done[c["key"]] = now_iso; continue
                text, url = r
            elif c["src"] == "nsm":
                text, url = nsm.fetch_text(c["link"], ia.html_to_text, ia.http), c["link"]
            else:
                text, url = feed_text(c)
            if len(text) < 300:
                log("  zu wenig Text"); done[c["key"]] = now_iso; continue
            bud["n"] += 1
            out = generate(c, text)
            fails = 0
        except SystemExit:
            fails += 1
            log("  Modell-Fehler, spaeter erneut"); continue
        except Exception as e:
            log(f"  Fehler: {str(e)[:120]}"); continue
        done[c["key"]] = now_iso
        if (c.get("src") == "sec" and "2.02" in c.get("items", []) and c["sym"] in watch and longs < MAX_LONG and not a.dry
                and not os.environ.get("KURZ_MOCK")):
            if long_article(c, state): longs += 1
        if out and out.get("termine") and not a.dry:
            save_termine(c, out["termine"], text, url)
        if out and out.get("ist") and not a.dry:
            ia.save_ist(c["sym"], c.get("name", c["sym"]), (c.get("when") or "")[:10] or now_iso, out["ist"], text, url)
        if not out or not out.get("relevant"):
            log("  nicht relevant:", (out or {}).get("reason", "")[:100]); continue
        if not (out.get("title") and out.get("body_markdown") and out.get("description")):
            log("  Antwort unvollstaendig"); continue
        dup = duplicate_of(c["sym"], out.get("category", "")) or gleiche_einreichung(url)
        if dup:
            log("  schon behandelt in:", dup); continue
        slides = []
        if (c.get("src") == "sec" and cat_group(out.get("category", "")) == "zahlen" and (c["sym"] in watch or c["sym"] in big)
                and not a.dry and not os.environ.get("KURZ_MOCK") and bud["n"] + 1 <= budget_allowed()):
            try:
                bud["n"] += 1
                slides = slides_for(c, slugify(out.get("slug") or out["title"]))
                if slides:
                    log(f"  {len(slides)} Folie(n) uebernommen")
            except SystemExit:
                log("  Folienauswahl: Modell-Fehler")
            except Exception as e:
                log("  Folien nicht moeglich:", str(e)[:100])
        # Automatische Pruefung: Zahlen ohne Beleg im Original werden entfernt, nie veroeffentlicht.
        if unverified_numbers(out["title"], text):
            log("  Zahl in der Ueberschrift nicht belegt, verworfen:", out["title"]); continue
        body_clean, rem_body = strip_unverified(out["body_markdown"], text)
        if len(_sentences(body_clean.replace("\n", " "))) < 2 or len(body_clean) < 200:
            log("  nach Zahlenpruefung zu wenig Text, verworfen. Entfernt:", rem_body); continue
        out["body_markdown"] = body_clean
        if unverified_numbers(out["description"], text):
            out["description"] = (_sentences(body_clean.replace("\n", " "))[0])[:240]
        removed_log = list(rem_body)
        bg, srcs = "", []
        try:
            bud["n"] += 2
            bg, srcs = background(c, text, out.get("category") == "Studien & Zulassungen")
        except SystemExit:
            log("  Hintergrund: Modell-Fehler")
        if removed_log:
            log("  Unbelegte Zahlen entfernt:", removed_log)
        out["_slug"] = slugify(out.get("slug") or out["title"])
        voll, ok = ausbau(c, text, out, bg) if not a.dry else (None, True)
        entwurf = "" if ok else f"Artikel hat weniger als {KA.MIN_WOERTER} Woerter und geht so nicht online."
        if not ok:
            log("  unter", KA.MIN_WOERTER, "Woertern, nur als Entwurf")
        ctx = None
        bad = []
        slug_guess = slugify(out.get("slug") or out["title"])
        photo = person_photo(c, out["foto_person"].strip(), slug_guess) if (out.get("foto_person") or "").strip() and not a.dry else None
        if a.dry:
            log("  [dry]", out["title"], "| ungeprueft:", bad); continue
        p = write_post(c, out, url, bad, ctx, srcs, photo, slides, body=voll, entwurf=entwurf)
        if p:
            made += 1; log("  geschrieben:", os.path.basename(p), "(Entwurf)" if bad else "")
    cut = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%d")
    state["done"] = {k: v for k, v in done.items() if v >= cut}
    if not a.dry:
        json.dump(state, open(STATE, "w", encoding="utf-8"), indent=0)
    log(f"{made} Kurzmeldungen, {longs} lange Entwuerfe erstellt")


if __name__ == "__main__":
    main()
