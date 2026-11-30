#!/usr/bin/env python3
"""Hongkong: Kennzahlen aus den Jahresberichten (Annual Report, HKEXnews-Links aus asia-equity-hub/reports/sources).

Hinweis Rechte: Die HKEX-Nutzungsbedingungen untersagen automatisierte Abrufe ohne schriftliche Erlaubnis
(docs/rechte/RECHTE_GESAMT.md). Abruf auf Entscheidung des Betreibers, mit niedriger Rate (eine Datei je 6 Sekunden).

Ausgewertet werden (in dieser Rangfolge) die Fuenfjahresuebersicht ("Financial Summary", "Five-Year Financial Summary",
"Financial Highlights") und die Konzernabschluesse (Income Statement / Statement of Profit or Loss, Statement of
Financial Position, Cash Flows). Jahresspalten aus dem Tabellenkopf; je Zeile die letzten Zahlen (Anmerkungsnummern
fallen weg); Einheit aus dem Kopf (HK$/RMB/US$, '000 / million). Je Wert: Bericht-URL, SHA-256, Seite, Zeile.
Berichte 2025, 2023, 2021, 2019, 2017 -> mit zwei Jahren je Abschluss 2016-2025; neuere Berichte haben Vorrang.
Aufruf: python3 tools/hongkong_hkex.py [--max-minuten 160] [--nur-bauen] [--jahre 2025,2023,2021,2019,2017]"""
import argparse, hashlib, io, json, os, re, sys, time, urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROH = os.path.join(ROOT, "data", "asien", "roh_hk")
OUT = os.path.join(ROOT, "data", "asien", "firma")
UA = {"User-Agent": "Mozilla/5.0 (dividenden-rechner.de Datensammlung)"}
ZAHL = r"\(?-?[\d,]*\d(?:\.\d+)?\)?|—|–"

ZEILEN = {   # Feld -> Regex auf den Zeilenanfang (Englisch)
    "umsatz": r"(?:Total )?(?:Revenues?|Turnover|Insurance revenue|Total operating income|Operating income)\b",
    "gewinn": r"(?:(?:Net )?(?:Profit|Earnings|Income)(?: for the year)? )?attributable to (?:the )?(?:ordinary )?(?:equity holders|owners|shareholders)(?: of (?:the )?(?:Company|Bank|Group|[A-Z][\w&.\- ]+?Limited))?\b",
    "gewinn_ersatz": r"(?:Equity holders|Owners|Shareholders) of (?:the )?(?:Company|Bank|[A-Z][\w&.\- ]+?Limited)\b",
    "bilanzsumme": r"Total assets\b",
    "eigenkapital": r"(?:Total )?(?:equity|Equity) attributable to (?:the )?(?:ordinary )?(?:equity holders|owners|shareholders)(?: of (?:the )?(?:Company|Bank|[A-Z][\w&.\- ]+?Limited))?\b",
    "operativer_cf": r"Net cash (?:generated from|from|inflow from|\(used in\)/generated from|generated from/\(used in\)) operating activities\b",
    "eps_unv": r"(?:Basic(?: earnings per share)?|Earnings per share\s*[-–—]\s*basic)\b",
    "dividende_je_aktie": r"(?:Total )?[Dd]ividends? per (?:ordinary )?share\b",
}
JE_AKTIE = {"eps_unv", "dividende_je_aktie"}
EINHEIT = [(r"(?i)(HK\$|RMB|US\$|USD|HKD)\s*['’]?\s*(000|thousands?)", 1e3), (r"(?i)(HK\$|RMB|US\$|USD|HKD)\s*['’]?\s*(m\b|mn\b|million)", 1e6),
           (r"(?i)(HK\$|RMB|US\$|USD|HKD)\s*['’]?\s*(billion|bn\b)", 1e9)]


def get(url, timeout=300):
    for v in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return r.read()
        except Exception:
            if v == 2:
                raise
            time.sleep(15 * (v + 1))


def zahl(s):
    if s in ("—", "–"):
        return 0.0
    neg = s.startswith("(") and s.endswith(")")
    try:
        v = float(s.strip("()").replace(",", ""))
    except ValueError:
        return None
    return -v if neg else v


def waehrung_einheit(text):
    for rx, f in EINHEIT:
        m = re.search(rx, text)
        if m:
            w = m.group(1).upper().replace("$", "").replace("USD", "US").replace("HKD", "HK")
            return {"HK": "HKD", "US": "USD", "RMB": "CNY"}.get(w, w), f
    return None, 1


def jahreskopf(text):
    """Zeile mit Jahreszahlen (2 bis 6 Jahre) -> Liste der Jahre in Spaltenreihenfolge."""
    beste = []
    for z in text.splitlines():
        js = re.findall(r"\b(20[0-3]\d)\b", z)
        if 2 <= len(js) <= 6 and len(set(js)) == len(js) and len(re.sub(r"[\d\s,()*'’RMBHKUS$m\-–—Million]", "", z)) < 60:
            if len(js) > len(beste):
                beste = [int(j) for j in js]
    if not beste:   # Kopf auf mehrere Zeilen umgebrochen ("Year ended / 31 December / 2024"): Jahreszeilen am Seitenanfang
        js = [int(m.group(1)) for z in text.splitlines()[:40] for m in [re.fullmatch(r"\s*(20[0-3]\d)\s*", z)] if m]
        if 2 <= len(js) <= 6 and len(set(js)) == len(js):
            beste = js
    return beste


def seite_auswerten(text, nr):
    """Eine Seite -> {feld: {jahr: wert}}, waehrung, faktor, jahre; nur wenn Kopf und Einheit erkennbar sind."""
    jahre = jahreskopf(text)
    w, f = waehrung_einheit(text)
    if len(jahre) < 2 or not w:
        return None
    out = {}
    zeilen = text.splitlines()
    for feld, rx in ZEILEN.items():
        for i, z in enumerate(zeilen):
            if not re.match(r"\s*" + rx, z):
                continue
            rest = z[re.match(r"\s*" + rx, z).end():]
            rest = re.sub(r"[+\-]?\(?[\d.,]+\)?\s*(%|pps|bps|ppts?|times|x)\b", " ", rest)   # Veraenderungen in % u. ae. weglassen
            rest = re.sub(r"\b\d+%", " ", rest)
            nums = [zahl(x) for x in re.findall(ZAHL, rest)]
            nums = [x for x in nums if x is not None]
            if len(nums) < len(jahre):
                continue
            werte = nums[-len(jahre):]
            faktor = 1 if feld in JE_AKTIE else f
            out[feld] = {"werte": {j: v * faktor for j, v in zip(jahre, werte)}, "zeile": z.strip()[:90], "seite": nr}
            break
    if "gewinn" not in out and "gewinn_ersatz" in out:
        out["gewinn"] = out.pop("gewinn_ersatz")
    out.pop("gewinn_ersatz", None)
    return {"felder": out, "waehrung": w, "faktor": f, "jahre": jahre} if out else None


UEBERSICHT = re.compile(r"(?i)(five[- ]year|financial summary|financial highlights|ten[- ]year|key figures)")
ABSCHLUSS = re.compile(r"(?i)(consolidated (income statement|statement of (profit or loss|comprehensive income|financial position|cash flows))|consolidated balance sheet)")


def bericht_auswerten(pdf_bytes):
    from pypdf import PdfReader
    r = PdfReader(io.BytesIO(pdf_bytes))
    texte = []
    for i, p in enumerate(r.pages):
        try:
            texte.append((i + 1, p.extract_text() or ""))
        except Exception:
            texte.append((i + 1, ""))
    ergebnis = {}
    # 1) Uebersicht (mehrere Jahre), 2) Abschluesse; spaetere Funde fuellen nur fehlende Felder
    for muster in (UEBERSICHT, ABSCHLUSS):
        for nr, t in texte:
            if not muster.search(t[:400]):
                continue
            s = seite_auswerten(t, nr)
            if not s:
                continue
            for feld, v in s["felder"].items():
                if feld not in ergebnis or len(v["werte"]) > len(ergebnis[feld]["werte"]):
                    ergebnis[feld] = dict(v, waehrung=s["waehrung"])
    return ergebnis


def lade(p, leer=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return leer


def schreibe(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(p + ".tmp", p)


def bericht_waehlen(docs):
    for d in docs or []:
        t = (d.get("title") or "").lower()
        if "annual report" in t and "interim" not in t and "esg" not in t and "environmental" not in t:
            return d
    return (docs or [None])[0]


HERKUNFT = {}   # HKEX-Einteilung (5-stelliger Code -> Typ), beim Start aus data/asien/hk_herkunft.json


def firma_bauen(e, roh):
    reihen, belege, waehr = {}, {}, {}
    for jahr in sorted(roh["berichte"], key=int, reverse=True):
        b = roh["berichte"][jahr]
        for feld, v in (b.get("felder") or {}).items():
            for j, wert in v["werte"].items():
                j = int(j)
                eigen = j == int(jahr)
                if j not in reihen.setdefault(feld, {}) or (eigen and not belege.get(feld, {}).get(j, "").startswith(b["url"])):
                    if j in reihen[feld] and not eigen:
                        continue
                    reihen[feld][j] = wert
                    belege.setdefault(feld, {})[j] = f"{b['url']} S.{v['seite']} ({v['zeile']})"
                    waehr[v.get("waehrung")] = waehr.get(v.get("waehrung"), 0) + 1
    enden = sorted(set(reihen.get("umsatz", {})) | set(reihen.get("gewinn", {})))
    if not enden:
        return None
    w = max(waehr, key=waehr.get) if waehr else "HKD"
    k = {}
    for feld, r in reihen.items():
        ziel = {"eps_unv": "eps_ber"}.get(feld, feld)
        k[ziel] = [[f"{j}-12-31", r[j]] for j in sorted(r)]
    herk = HERKUNFT.get(str(e.get("ticker") or "").split(".")[0].zfill(5))
    land = e.get("land") or ("CN" if herk else "HK")
    return {"n": e.get("official_name") or e.get("requested_name"), "isin": (e.get("identifiers") or {}).get("isin"), "land": land,
            "herkunft": e.get("herkunft") or ("Festland-China" if herk else "Hongkong/sonstige"), "festland_typ": e.get("festland_typ") or herk,
            "boerse_heimat": "HKEX",
            "gj": f"{enden[-1]}-12-31", "w": w, "std": "HKFRS/IFRS", "quelle": "HKEXnews",
            "human_review": "pending", "verified": False, "k": k, "belege": belege,
            "hinweis": "Kennzahlen aus Fünfjahresübersicht bzw. Konzernabschluss der Jahresberichte (HKEXnews); Geschäftsjahresende vereinfacht als 31.12."}


def universum_firmen(markt, jahre_rest):
    """Firmen ausserhalb des Kern-Universums: aus data/asien/universum_<m>.json mit gefundenen Berichtslinks
    (data/asien/berichte_<m>.json). Gibt Eintraege im Format der Berichtsquellen zurueck; je Firma nur die Jahre jahre_rest."""
    m = markt.lower()
    uni = lade(os.path.join(ROOT, "data", "asien", f"universum_{m}.json"), []) or []
    ber = lade(os.path.join(ROOT, "data", "asien", f"berichte_{m}.json"), {}) or {}
    try:
        de = set(json.load(open(os.path.join(ROOT, "data/kurse/xetra-letzter.json")))["k"])
    except Exception:
        de = set()
    out = []
    for u in uni:
        b = (ber.get(u["ticker"]) or {}).get("jahre") or {}
        if not b:
            continue
        out.append({"id": None, "ticker": u["ticker"], "market": {"cn": "China", "hk": "Hongkong"}[m],
                    "requested_name": u.get("name") or u.get("name_lokal"), "official_name_local": u.get("name_lokal"),
                    "identifiers": {"isin": u.get("isin")}, "documents_by_year": {j: v for j, v in b.items() if j in jahre_rest},
                    "land": u.get("land"), "herkunft": u.get("herkunft"), "festland_typ": u.get("festland_typ"),
                    "_rang": (u.get("isin") not in de, u["ticker"][-2:] == "BJ", u["ticker"][:3] in ("300", "688") or u.get("segment") == "GEM", u["ticker"])})
    return [x for x in sorted(out, key=lambda x: x["_rang"])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-minuten", type=float, default=160)
    ap.add_argument("--nur-bauen", action="store_true")
    ap.add_argument("--jahre", default="2025,2023,2021,2019,2017")
    a = ap.parse_args()
    start = time.time()
    jahre = [j.strip() for j in a.jahre.split(",")]
    quellen = lade(os.path.join(ROOT, "asia-equity-hub/reports/sources/annual_report_sources.json"))["entries"]
    ident = {e["id"]: e for e in lade(os.path.join(ROOT, "asia-equity-hub/reports/universe/identity_map.json"))["entries"]}
    firmen = [q for q in quellen if q["market"] == "Hongkong" and q.get("ticker")]
    kern = {q["ticker"] for q in firmen}
    firmen += [u for u in universum_firmen("HK", jahre) if u["ticker"] not in kern]
    fehler, n = [], 0
    if not a.nur_bauen:
        for q in firmen:
            t = q["ticker"]
            p = os.path.join(ROH, f"{t}.json")
            roh = lade(p) or {"ticker": t, "berichte": {}}
            neu = False
            for j in jahre:
                if j in roh["berichte"] or time.time() - start > a.max_minuten * 60:
                    continue
                d = bericht_waehlen((q.get("documents_by_year") or {}).get(j))
                if not d:
                    continue
                try:
                    pdf = get(d["url"])
                    felder = bericht_auswerten(pdf)
                    roh["berichte"][j] = {"url": d["url"], "titel": d.get("title"), "sha256": hashlib.sha256(pdf).hexdigest(),
                                          "felder": felder, "abgerufen": date.today().isoformat()}
                    neu = True
                    n += 1
                    print(t, j, len(felder), "Felder", flush=True)
                except Exception as ex:  # noqa: BLE001
                    fehler.append(f"{t} {j}: {str(ex)[:100]}")
                time.sleep(6)
            if neu:
                schreibe(p, roh)
    HERKUNFT.update(lade(os.path.join(ROOT, "data", "asien", "hk_herkunft.json"), {}) or {})
    index_p = os.path.join(OUT, "_index.json")
    index = lade(index_p, {}) or {}
    gebaut = 0
    for q in firmen:
        roh = lade(os.path.join(ROH, f"{q['ticker']}.json"))
        if not roh:
            continue
        fa = firma_bauen(ident.get(q["id"], q) if q.get("id") else q, roh)
        if not fa:
            continue
        schreibe(os.path.join(OUT, f"{q['ticker']}.json"), fa)
        index[q["ticker"]] = [fa["n"], fa.get("isin"), fa["land"], fa["gj"]]
        gebaut += 1
    schreibe(index_p, dict(sorted(index.items())))
    print(f"Hongkong: {n} Berichte ausgewertet, {gebaut} Firmen gebaut, {len(fehler)} Fehler")
    for f in fehler[:20]:
        print("  ", f)


if __name__ == "__main__":
    main()
