#!/usr/bin/env python3
"""Firmen-Nachrichten (Google News, tools/firmennews.py) als Ausloeser fuer Kurzmeldungen.

Die Medienberichte selbst werden nie abgeschrieben. Sie zeigen nur, DASS bei einer Firma etwas passiert ist.
Ablauf je Ereignis:
  1. Ereignis aus dem Titel erkennen (Dividende, Zahlen, Ausblick, Rueckkauf, Uebernahme, Management, Recht).
     Titel ohne erkennbares Ereignis werden ignoriert.
  2. Doppelte Berichte zusammenfassen: dieselbe Firma + dieselbe Themengruppe = ein Ereignis, egal wie viele
     Portale es bringen (viele uebernehmen dieselbe IR-Meldung).
  3. Ueberspringen, wenn die Pressemitteilung schon ueber SEC/IR-Feed (data/news.json) hereingekommen ist
     oder es schon eine Meldung zur Firma und Themengruppe gibt.
  4. Original-Pressemitteilung per Websuche suchen, Seite holen und pruefen. Nur daraus wird geschrieben.
  5. Ohne Originalquelle: kein Artikel, Eintrag in data/themen-radar.json zum Anschauen.
"""
import glob, json, os, re
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FN_DIR = os.path.join(ROOT, "data", "firmennews")
NEWS = os.path.join(ROOT, "data", "news.json")
RADAR = os.path.join(ROOT, "data", "themen-radar.json")
MAX_TAGE = 2          # nur Berichte von heute und gestern
SPERRE_TAGE = 3       # dieselbe Firma + Themengruppe: so lange nur ein Ereignis

# Ereignis -> Kategorie des Kurzmeldungs-Agenten (CATEGORIES in kurzmeldungen.py)
EREIGNISSE = [
    ("Dividende", r"dividend|dividende|ausschüttung|ausschuettung"),
    ("Ausblick", r"(raises|lifts|lowers|cuts|reaffirms|hebt|senkt|bestätigt|bestaetigt|kappt)\b.{0,40}(guidance|outlook|prognose|ausblick|jahresziel)|"
                 r"(guidance|outlook|prognose|ausblick)\b.{0,30}(raised|lowered|cut|angehoben|gesenkt|bestätigt)|gewinnwarnung|profit warning"),
    ("Aktienrückkauf", r"(launch|announce|approve|authori[sz]e|new|neues?|startet|beschließt|beschliesst|kündigt).{0,40}(buyback|buy-back|repurchase|rückkauf|rueckkauf)|"
                       r"(buyback|repurchase|rückkauf|rueckkauf)(programm|program)"),
    ("Übernahme", r"to acquire|acquires|acquisition of|agrees to buy|to buy\b|takeover|merger|übernimmt|uebernimmt|übernahme von|uebernahme von|"
                  r"kauft\b|verkauft\b|to sell\b|sells\b|divest|abspaltung|spin-?off|fusion"),
    ("Management", r"\bappoint|names .{0,30}(ceo|cfo|chief)|new (ceo|cfo|chief executive)|steps down|to retire|resign|successor|"
                   r"ernennt|neuer (chef|ceo|vorstandschef|finanzchef)|tritt zurück|tritt zurueck|rücktritt|ruecktritt|nachfolger"),
    ("Quartalszahlen", r"(quarterly|quarter|q[1-4]|full-year|annual|third-quarter|second-quarter|fourth-quarter|first-quarter)\s+(results|profit|earnings|revenue|sales)|"
                       r"(results|earnings|profit|revenue)\s+(beat|miss|top|rise|fall|jump|drop|surge|slump)|beats estimates|misses estimates|"
                       r"quartalszahlen|quartal|halbjahr|jahreszahlen|umsatz|gewinn (steigt|sinkt|bricht)|verdient|rutscht ins minus"),
    ("Recht & Regulierung", r"lawsuit|klage|verklagt|\bfine[sd]?\b|strafe|bußgeld|bussgeld|ermittlung|investigation|kartell|antitrust|settlement|vergleich"),
]
# Spekulation, Analystenmeinung, Kursbewegung oder Sammelartikel: kein Firmenereignis
AUSSCHLUSS = re.compile(r"hopes?\b|rumou?r|gerücht|reportedly|could\b|may\b|might\b|considering|erwägt|erwaegt|says\b|sees\b|"
                        r"price target|kursziel|\btarget\b|analyst|upgrade|downgrade|stocks making|biggest moves|shares (soar|jump|fall|slide|surge)|"
                        r"surges|plunges|aktie (steigt|fällt|faellt)|files .{0,20}report|preview|vorschau|what to expect|ahead of", re.I)
_RE = [(k, re.compile(p, re.I)) for k, p in EREIGNISSE]
_ZAHLEN = {"Quartalszahlen", "Ausblick"}

# Medien und Aggregatoren: nie als "Originalquelle" akzeptieren
MEDIEN = re.compile(r"handelsblatt|faz\.net|wiwo|manager-magazin|spiegel|sueddeutsche|zeit\.de|welt\.de|tagesschau|n-tv|boersen-zeitung|nzz|"
                    r"reuters|bloomberg|wsj\.com|ft\.com|cnbc|barrons|economist|nytimes|washingtonpost|apnews|fortune|forbes|theguardian|bbc|"
                    r"finanzen\.net|finanzen\.ch|boerse\.de|onvista|ariva|wallstreet-online|deraktionaer|4investors|ad-hoc-news|finanznachrichten|"
                    r"marketscreener|seekingalpha|fool\.com|investing\.com|yahoo|marketwatch|benzinga|zacks|tipranks|msn\.com|google\.", re.I)


def gruppe(cat):
    return "zahlen" if cat in _ZAHLEN else cat


def ereignis(titel, streng=True):
    if streng and AUSSCHLUSS.search(titel or ""):
        return ""
    for k, r in _RE:
        if r.search(titel or ""):
            return k
    return ""


_RECHTSFORM = re.compile(r"\b(inc|corp|corporation|company|co|ltd|plc|n\.?v|s\.?a|se|ag|holdings?|group|the|und|and|&)\b\.?", re.I)


def nennt_firma(titel, name, sym):
    """Der Bericht muss die Firma im Titel nennen (sonst geht es meist um eine andere Firma)."""
    t = (titel or "").lower()
    worte = [w for w in re.split(r"[\s,.\-]+", _RECHTSFORM.sub(" ", name or "")) if len(w) >= 3]
    if any(re.search(r"(?<!\w)" + re.escape(w.lower()) + r"(?!\w)", t) for w in worte[:2]):
        return True
    kurz = (sym or "").split(".")[0]
    return len(kurz) >= 3 and re.search(r"(?<!\w)" + re.escape(kurz.lower()) + r"(?!\w)", t) is not None


def _load(p, d):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d


def _pm_vorhanden(sym, grp, news_items, cut):
    """Gibt es zu dieser Firma und Themengruppe schon eine Pressemitteilung in data/news.json (SEC/IR-Feed)?"""
    for it in news_items:
        if (it.get("sym") or "").upper() != sym.upper():
            continue
        try:
            d = datetime.fromisoformat((it.get("date") or "").replace("Z", "+00:00"))
        except Exception:
            continue
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        if d >= cut and gruppe(ereignis((it.get("title") or "") + " " + (it.get("text") or "")[:300], streng=False)) == grp:
            return True
    return False


def candidates(done, log):
    """Ein Kandidat je Firma und Themengruppe. Schluessel: gnews:<SYM>:<gruppe>:<datum>."""
    heute = datetime.now(timezone.utc).date()
    grenze = heute - timedelta(days=MAX_TAGE - 1)
    sperre = (heute - timedelta(days=SPERRE_TAGE)).isoformat()
    news_items = _load(NEWS, {"items": []}).get("items", [])
    cut_pm = datetime.now(timezone.utc) - timedelta(days=SPERRE_TAGE)
    gesperrt = set()
    for k, v in done.items():
        if k.startswith("gnews:") and v >= sperre:
            p = k.split(":")
            if len(p) >= 3:
                gesperrt.add((p[1], p[2]))
    ereignisse = {}
    for f in sorted(glob.glob(os.path.join(FN_DIR, "*.json"))):
        d = _load(f, {})
        sym, name = d.get("hub") or "", d.get("name") or ""
        for m in d.get("meldungen", []):
            if m.get("typ") == "pm":          # Pressemitteilungen laufen schon ueber data/news.json
                continue
            try:
                tag = datetime.strptime(m.get("datum", ""), "%Y-%m-%d").date()
            except ValueError:
                continue
            if tag < grenze:
                continue
            if not nennt_firma(m.get("titel", ""), name, sym):
                continue
            cat = ereignis(m.get("titel", ""))
            if not cat:
                continue
            key = (sym, gruppe(cat))
            e = ereignisse.setdefault(key, {"sym": sym, "name": name, "cat": cat, "tag": tag, "berichte": []})
            e["berichte"].append({"titel": m.get("titel", ""), "quelle": m.get("quelle", ""), "link": m.get("link", ""), "datum": m.get("datum", "")})
            if tag > e["tag"]:
                e["tag"] = tag
    out, uebersprungen = [], 0
    for (sym, grp), e in ereignisse.items():
        if (sym, grp) in gesperrt or _pm_vorhanden(sym, grp, news_items, cut_pm):
            uebersprungen += 1
            continue
        key = f"gnews:{sym}:{grp}:{e['tag'].isoformat()}"
        if key in done:
            continue
        e["berichte"].sort(key=lambda b: b["datum"], reverse=True)
        out.append({"key": key, "sym": sym, "name": e["name"], "title": e["berichte"][0]["titel"], "link": "", "text": "",
                    "when": e["tag"].isoformat(), "src": "gnews", "kat": e["cat"], "berichte": e["berichte"][:6]})
    log(f"Firmen-Nachrichten: {len(out)} Ereignisse neu, {uebersprungen} schon ueber Pressemitteilung/Meldung abgedeckt")
    return out


def originalquelle(c, ia, log):
    """Sucht die Original-Pressemitteilung zum Ereignis. Liefert (Text, URL) oder (None, None)."""
    titel = "; ".join(f'"{b["titel"]}" ({b["quelle"]}, {b["datum"]})' for b in c["berichte"][:3])
    prompt = (f"Finde die Original-Pressemitteilung oder Boersenmitteilung des Unternehmens {c['name']} zu diesem Ereignis, "
              f"ueber das Medien berichten: {titel}. "
              "Gesucht ist ausschliesslich die Mitteilung des Unternehmens selbst: Investor-Relations-Seite oder Newsroom des Unternehmens, "
              "SEC-Meldung, Business Wire, PR Newswire, GlobeNewswire, EQS/DGAP oder die Seite der Boerse. Keine Zeitungs- oder Portalartikel. "
              "Antworte mit genau einer Zeile: URL der Originalmitteilung. Gibt es keine Originalmitteilung, antworte nur: KEINE. Erfinde keine URL.")
    text, srcs = ia.ground(prompt, ia.api_key())
    if not text or "KEINE" in text.upper()[:20]:
        return None, None
    urls = [u.rstrip(").,;\"'") for u in re.findall(r"https?://\S+", text)]
    for url in urls[:3]:
        if MEDIEN.search(url):
            log(f"  {url[:80]} ist ein Medienbericht, keine Originalquelle"); continue
        try:
            seite = ia.html_to_text(ia.http(url, ua="Mozilla/5.0 (compatible; dividenden-rechner.de)"))
        except Exception as e:
            log(f"  Originalquelle nicht abrufbar: {str(e)[:80]}"); continue
        kern = re.sub(r"[^\w]", "", (c["name"].split() or [""])[0]).lower()
        if len(seite) < 300 or (kern and kern not in re.sub(r"[^\w]", "", seite[:6000].lower())):
            log(f"  {url[:80]}: Firma nicht im Text, verworfen"); continue
        if not ereignis(seite[:4000], streng=False):
            log(f"  {url[:80]}: Ereignis nicht im Text, verworfen"); continue
        return seite, url
    return None, None


def radar_eintrag(c, grund):
    """Ereignisse ohne Originalquelle: zum Anschauen sammeln (letzte 14 Tage), keine Veroeffentlichung."""
    d = _load(RADAR, {"hinweis": "Ereignisse aus den Firmen-Nachrichten ohne gefundene Original-Pressemitteilung. Werden nicht automatisch veroeffentlicht.", "items": []})
    cut = (datetime.now(timezone.utc) - timedelta(days=14)).date().isoformat()
    items = [x for x in d.get("items", []) if x.get("datum", "") >= cut and x.get("key") != c["key"]]
    items.insert(0, {"key": c["key"], "sym": c["sym"], "name": c["name"], "kategorie": c["kat"], "datum": c["when"], "grund": grund, "berichte": c["berichte"]})
    d["items"] = items[:200]
    d["stand"] = datetime.now(timezone.utc).isoformat(timespec="minutes")
    json.dump(d, open(RADAR, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
