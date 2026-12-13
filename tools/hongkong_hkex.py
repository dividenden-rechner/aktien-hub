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
    "bilanzsumme": r"Total assets\b(?!\s+less)",
    "eigenkapital": r"(?:Total )?(?:equity|Equity) attributable to (?:the )?(?:ordinary )?(?:equity holders|owners|shareholders)(?: of (?:the )?(?:Company|Bank|[A-Z][\w&.\- ]+?Limited))?\b",
    "operativer_cf": r"Net cash (?:generated from|from|inflow from|\(used in\)/generated from|generated from/\(used in\)) operating activities\b",
    "eps_unv": r"(?:Basic(?: and diluted)?(?: earnings per share)?|Earnings per share\s*[-–—]\s*basic|[-–—]\s*[Bb]asic(?: and diluted)?)\b",
    "dividende_je_aktie": r"(?:Total )?[Dd]ividends? per (?:ordinary )?share\b",
}
JE_AKTIE = {"eps_unv", "dividende_je_aktie"}
VERSION = 5   # 5: Bank-Dividenden je zehn Aktien, Gesamtdividende „full-year“; 4: Cent bei EPS/Dividende, „Revenue adjustment“; 3: Einheiten „millions of RMB“/„$m“, Umrechnungsspalte, „13,898, 471“, Geschäftsjahr Juni; 2: EPS „– basic“, Dividende aus dem Text, Strich = kein Wert; ältere Auswertungen werden neu gelesen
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
    if s in ("—", "–", "-"):
        return None   # Strich = kein Wert (nicht 0)
    neg = s.startswith("(") and s.endswith(")")
    try:
        v = float(s.strip("()").replace(",", ""))
    except ValueError:
        return None
    return -v if neg else v


EINHEIT += [(r"(?i)(?:in )?millions? of (RMB|HK\$|US\$|Renminbi|Hong Kong dollars)", 1e6),
            (r"(?i)(?:in )?thousands? of (RMB|HK\$|US\$|Renminbi|Hong Kong dollars)", 1e3),
            (r"(?i)(RMB|HK\$|US\$)\s*in millions", 1e6)]
NUR_DOLLAR = [(r"(?<![A-Za-z])\$\s*(m\b|million)", 1e6), (r"(?<![A-Za-z])\$\s*['’]?\s*000\b", 1e3)]


def waehrung_einheit(text):
    """Häufigste Währung/Einheit im Seitentext (Kopf mit US$-Umrechnungsspalte neben HK$ zählt so nicht); nur „$m“ = HK$."""
    treffer = {}
    for rx, f in EINHEIT:
        for m in re.finditer(rx, text):
            w = m.group(1).upper().replace("$", "").replace("USD", "US").replace("HKD", "HK")
            w = {"HK": "HKD", "US": "USD", "RMB": "CNY", "RENMINBI": "CNY", "HONG KONG DOLLARS": "HKD"}.get(w, w)
            treffer[(w, f)] = treffer.get((w, f), 0) + 1
    if treffer:
        return max(treffer, key=treffer.get)
    for rx, f in NUR_DOLLAR:
        if re.search(rx, text):
            return "HKD", f
    return None, 1


def jahreskopf(text):
    """Zeile mit Jahreszahlen (2 bis 6 Jahre) -> Liste der Jahre in Spaltenreihenfolge."""
    beste = []
    for z in text.splitlines():
        js = re.findall(r"\b(20[0-3]\d)\b", z)
        if len(js) != len(set(js)) and len(js) - len(set(js)) == 1 and js[0] in js[1:]:
            js = js[1:]   # Umrechnungsspalte (US$) mit demselben Jahr vorne: weglassen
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
    aend_spalte = []
    text = re.sub(r"(\d),\s+(\d{3})(?!\d)", r"\1,\2", text)               # „13,898, 471“ -> „13,898,471“
    zeilen = [re.sub(r"^\s*\(?[\d,]+(?:\.\d+)?\)?\s+(?=[A-Z][a-z])", "", z) for z in text.splitlines()]   # Umrechnungsspalte vor der Bezeichnung
    for feld, rx in ZEILEN.items():
        for i, z in enumerate(zeilen):
            if not re.match(r"\s*" + rx, z):
                continue
            rest = z[re.match(r"\s*" + rx, z).end():]
            if feld == "umsatz" and re.match(r"(?i)\s+(adjustment|reserve|deferred|recogni|tax|grant|related|received|in advance)", rest):
                continue   # „Revenue adjustment for …“ u. ä. ist keine Umsatzzeile
            rest = re.sub(r"[+\-]?\(?[\d.,]+\)?\s*(%|pps|bps|ppts?|times|x)\b", " ", rest)   # Veraenderungen in % u. ae. weglassen
            rest = re.sub(r"\b\d+%", " ", rest)
            nums = [zahl(x) for x in re.findall(ZAHL, rest)]
            nums = [x for x in nums if x is not None]
            if feld not in JE_AKTIE and sum(abs(x) >= 1000 for x in nums) >= len(jahre):
                weg = [i_ for i_, x in enumerate(nums) if not (abs(x) >= 1000 or x == int(x) and abs(x) >= 100)]
                if len(nums) == len(jahre) + 1 and len(weg) == 1:
                    aend_spalte.append(weg[0])   # Position der Spalte „Veränderung“ merken (auch für Je-Aktie-Zeilen)
                nums = [x for i_, x in enumerate(nums) if i_ not in weg]   # Veränderung ohne %-Zeichen („1.69“) weglassen
            elif feld in JE_AKTIE and len(nums) == len(jahre) + 1 and aend_spalte:
                nums = [x for i_, x in enumerate(nums) if i_ != max(set(aend_spalte), key=aend_spalte.count)]
            if len(nums) < len(jahre):
                continue
            werte = nums[-len(jahre):]
            n_j = len(jahre)
            for k_ in (3, 2):   # Spaltengruppen je Jahr (fortgeführt / aufgegeben / gesamt): je Gruppe die Summe am Ende
                if len(nums) == k_ * n_j:
                    gr = [nums[i * k_:(i + 1) * k_] for i in range(n_j)]
                    if all(abs(g[-1]) >= max(abs(x) for x in g) * 0.99 for g in gr):
                        werte = [g[-1] for g in gr]
                    break
            faktor = 1 if feld in JE_AKTIE else f
            if feld in JE_AKTIE and re.search(r"(?i)\bcents\b", " ".join(zeilen[max(0, i - 4):i + 1])):
                faktor = 0.01   # Gewinn/Dividende je Aktie in (HK-/US-)Cent
            out[feld] = {"werte": {j: v * faktor for j, v in zip(jahre, werte)}, "zeile": z.strip()[:90], "seite": nr}
            break
    if "gewinn" not in out and "gewinn_ersatz" in out:
        out["gewinn"] = out.pop("gewinn_ersatz")
    out.pop("gewinn_ersatz", None)
    return {"felder": out, "waehrung": w, "faktor": f, "jahre": jahre} if out else None


UEBERSICHT = re.compile(r"(?i)(five[- ]year|financial summary|financial highlights|ten[- ]year|key figures)")
ABSCHLUSS = re.compile(r"(?i)(consolidated (income statement|statement of (profit or loss|comprehensive income|financial position|cash flows))|consolidated balance sheet)")


WAEHR_TXT = r"(HK\$|HKD|RMB|US\$|USD)"
CENT_TXT = re.compile(r"(?i)\b(final|interim|special)\s+dividends?\s+(?:of\s+)?([\d]+(?:\.\d+)?)\s*(Hong Kong|HK|US|U\.S\.)\s*cents\s+per\s+(?:ordinary\s+)?share"
                      r"(?:[^()]{0,80}?\((\d{4})\s*:\s*([\d]+(?:\.\d+)?))?")
DIV_TXT = re.compile(r"(?i)\b(final|interim|special)\s+dividends?\s+(?:of\s+)?" + WAEHR_TXT + r"\s?([\d]+(?:\.\d+)?)\s*(?:cents\s*)?per\s+(?:ordinary\s+)?share"
                     r"(?:[^()]{0,80}?\((\d{4})\s*:\s*" + WAEHR_TXT + r"?\s?([\d]+(?:\.\d+)?))?")
JAHR_TXT = re.compile(r"(?i)(?:for the year|financial year|year) ended 31 December (\d{4})")


BERICHTSJAHR = {}


def dividenden_aus_text(texte):
    """Dividende je Aktie aus dem Text („final dividend of HKD5.30 per Share (2024: HKD4.50 per Share)“).
    Jahr: aus der Vorjahresklammer (+1) oder „for the year ended 31 December JJJJ“ im selben Satz. Final + Interim
    (+ Sonderdividende) je Jahr summiert; jede Art je Jahr nur einmal. Währung wird mitgeführt (oft anders als der Bericht)."""
    arten = {}
    for nr, t in texte:
        flach = re.sub(r"\s+", " ", t)
        for m in DIV_TXT.finditer(flach):
            art, cur, wert, vj, cur2, vwert = m.groups()
            cur = cur.upper().replace("$", "").replace("HKD", "HK").replace("USD", "US")
            faktor = 0.01 if "CENTS" in cur else 1
            w = {"HK": "HKD", "US": "USD", "RMB": "CNY", "US CENTS": "USD", "HK CENTS": "HKD"}.get(cur, cur)
            jahr = int(vj) + 1 if vj else None
            if not jahr:
                mj = JAHR_TXT.search(flach[m.end():m.end() + 160]) or JAHR_TXT.search(flach[max(0, m.start() - 160):m.start()])
                jahr = int(mj.group(1)) if mj else None
            if not jahr:
                continue
            arten.setdefault((jahr, art.lower()), (float(wert) * faktor, w, nr))
            if vj and vwert:
                arten.setdefault((int(vj), art.lower()), (float(vwert) * faktor, w, nr))
        for m in CENT_TXT.finditer(flach):
            art, wert, land, vj, vwert = m.groups()
            w = "USD" if land.upper().startswith(("US", "U.S")) else "HKD"
            jahr = int(vj) + 1 if vj else None
            if not jahr:
                mj = JAHR_TXT.search(flach[m.end():m.end() + 160]) or JAHR_TXT.search(flach[max(0, m.start() - 160):m.start()])
                jahr = int(mj.group(1)) if mj else None
            if not jahr:
                continue
            arten.setdefault((jahr, art.lower()), (float(wert) / 100, w, nr))
            if vj and vwert:
                arten.setdefault((int(vj), art.lower()), (float(vwert) / 100, w, nr))
        # „total dividend for 2025 to 193.08 Hong Kong cents per share“ bzw. „total dividend for the year of HK$2.53 per share“
        for m in re.finditer(r"(?i)total (?:dividends?|distribution) (?:for|of) (?:the year )?(\d{4})?\s*(?:to|of|amounts? to|is|was)?\s*"
                             r"(?:" + WAEHR_TXT + r"\s?)?(\d+\.\d+)\s*(Hong Kong cents|HK cents|US cents|cents)?\s+per\s+(?:ordinary\s+)?share", flach):
            jahr_s, cur, wert, cents = m.groups()
            jahr = int(jahr_s) if jahr_s else (lambda mj: int(mj.group(1)) if mj else None)(JAHR_TXT.search(flach[max(0, m.start() - 160):m.end() + 160]))
            if not jahr or not (cur or cents):
                continue
            w = "USD" if (cents or cur or "").upper().startswith(("US", "U.S")) else "CNY" if (cur or "").upper() == "RMB" else "HKD"
            arten.setdefault((jahr, "gesamt"), (float(wert) / (100 if cents else 1), w, nr))
        # Banken: „RMB3.103 per ten shares (pre-tax) for the whole year“, „cash dividend per ten shares … for 2025 will be RMB3.887“,
        # „2025 interim cash dividends … RMB1.414 per ten shares“, „final cash dividend of RMB2.029 per ten shares … for 2025“
        for m in re.finditer(r"(?i)RMB\s?(\d+\.\d+) per (?:ten|10) shares[^.]{0,40}?for the whole year", flach):
            arten.setdefault((None, "gesamt"), (float(m.group(1)) / 10, "CNY", nr))
        for m in re.finditer(r"(?i)dividends? per (?:ten|10) shares[^.]{0,40}?for (\d{4}) will (?:be|reach) RMB\s?(\d+\.\d+)", flach):
            arten.setdefault((int(m.group(1)), "gesamt"), (float(m.group(2)) / 10, "CNY", nr))
        for m in re.finditer(r"(?i)(?:(\d{4}) )?(interim|year-end|final) cash dividends?[^.]{0,120}?RMB\s?(\d+\.\d+) per (?:ten|10) shares"
                             r"(?:[^.]{0,40}?for (\d{4}))?", flach):
            j1, art, wert, j2 = m.groups()
            jahr = int(j1 or j2) if (j1 or j2) else None
            arten.setdefault((jahr, "final" if art.lower() in ("year-end", "final") else "interim"), (float(wert) / 10, "CNY", nr))
        # „Full-year cash dividend will be RMB2.70 per share“ / „total dividend for the year of HK$x per share“
        for m in re.finditer(r"(?i)(?:full[- ]year|total|annual) (?:cash )?dividends? (?:for (\d{4}) )?(?:will be|is|was|of|amounts? to)\s*" + WAEHR_TXT + r"\s?(\d+\.\d+) per (?:ordinary )?share", flach):
            j, cur, wert = m.groups()
            w = {"HK$": "HKD", "HKD": "HKD", "RMB": "CNY", "US$": "USD", "USD": "USD"}.get(cur.upper(), "HKD")
            arten.setdefault((int(j) if j else None, "gesamt"), (float(wert), w, nr))
        # ohne Jahresangabe: „has recommended a final dividend of …“ = Dividende für das Berichtsjahr
        for m in re.finditer(r"(?i)recommended (?:the payment of )?a final dividend of ([\d]+\.\d+)\s*(Hong Kong|HK|US) cents per share", flach):
            arten.setdefault((None, "final"), (float(m.group(1)) / 100, "USD" if m.group(2).upper().startswith("US") else "HKD", nr))
    je_jahr = {}
    if any(j is None for j, _ in arten):
        berichtsjahr = max((j for j, _ in arten if j), default=None) or BERICHTSJAHR.get("j")
        for (j, art), v in list(arten.items()):
            if j is None:
                arten.pop((j, art))
                if berichtsjahr:
                    arten.setdefault((berichtsjahr, art), v)
    for jahr in {j for j, a in arten if a == "gesamt"}:   # Gesamtdividende geht vor der Summe der Teile
        for key in [k for k in arten if k[0] == jahr and k[1] != "gesamt"]:
            arten.pop(key)
    for (jahr, art), (v, w, nr) in arten.items():
        e = je_jahr.setdefault(jahr, {"wert": 0.0, "w": w, "seite": nr, "arten": []})
        if e["w"] == w:
            e["wert"] = round(e["wert"] + v, 4)
            e["arten"].append(art)
    return je_jahr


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
    gj_juni = sum(len(re.findall(r"(?i)year ended 30 June", t)) for _, t in texte[:60])
    gj_dez = sum(len(re.findall(r"(?i)year ended 31 December", t)) for _, t in texte[:60])
    if gj_juni > gj_dez:
        ergebnis["_gj_ende"] = "06-30"
    if "dividende_je_aktie" not in ergebnis:
        BERICHTSJAHR["j"] = max((j for k_, v in ergebnis.items() if not k_.startswith("_") for j in v["werte"]), default=None)
        dt = dividenden_aus_text(texte)
        if dt:
            w = max({d["w"] for d in dt.values()}, key=lambda x: sum(d["w"] == x for d in dt.values()))
            ergebnis["dividende_je_aktie"] = {"werte": {j: d["wert"] for j, d in dt.items() if d["w"] == w},
                                              "zeile": "Text: " + ", ".join(sorted({a for d in dt.values() for a in d["arten"]})) + " dividend",
                                              "seite": min(d["seite"] for d in dt.values()), "waehrung": w, "aus_text": True}
    return ergebnis


def lade(p, leer=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return leer


def schreibe(p, obj):
    # Geprüfte Firmendateien (z. B. Muse-Pakete) nie überschreiben: eine Firmendatei, deren Quelle nicht dieser Bot ist,
    # bleibt stehen (sonst fielen am 11.12.2026 34 geprüfte Asien-Dateien auf die Maschinenwerte zurück)
    if isinstance(obj, dict) and isinstance(obj.get("k"), dict) and obj.get("quelle") and os.path.exists(p):
        try:
            alt = json.load(open(p, encoding="utf-8"))
        except Exception:
            alt = {}
        if alt.get("quelle") and alt.get("quelle") != obj.get("quelle"):
            return False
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


def plausibel(reihen):
    """Unplausible Werte entfernen statt anzeigen: Umsatz/Bilanzsumme nicht positiv, Bilanzsumme/Eigenkapital/Umsatz mehr als
    Faktor 5 vom Median der Reihe entfernt (Seite einer Tochter oder der Muttergesellschaft erwischt), und gleiche Werte in zwei
    aufeinanderfolgenden Jahren (Spalten verrutscht: der ältere fällt weg)."""
    for feld in ("umsatz", "bilanzsumme", "eigenkapital", "gewinn", "operativer_cf"):
        r = reihen.get(feld)
        if not r:
            continue
        if feld in ("umsatz", "bilanzsumme"):
            r = {j: v for j, v in r.items() if v and v > 0}
        if feld in ("umsatz", "bilanzsumme", "eigenkapital") and len(r) >= 3:
            m = sorted(abs(v) for v in r.values())[len(r) // 2]
            r = {j: v for j, v in r.items() if m and m / 5 <= abs(v) <= m * 5}
        js = sorted(r)
        for a, b in zip(js, js[1:]):
            if b == a + 1 and r.get(a) is not None and r.get(a) == r.get(b) and abs(r[a]) > 1e6:
                r.pop(a, None)
        reihen[feld] = r
    return reihen


def firma_bauen(e, roh):
    reihen, belege, waehr = {}, {}, {}
    for jahr in sorted(roh["berichte"], key=int, reverse=True):
        b = roh["berichte"][jahr]
        for feld, v in (b.get("felder") or {}).items():
            if feld.startswith("_"):
                continue
            for j, wert in v["werte"].items():
                j = int(j)
                eigen = j == int(jahr)
                if j not in reihen.setdefault(feld, {}) or (eigen and not belege.get(feld, {}).get(j, "").startswith(b["url"])):
                    if j in reihen[feld] and not eigen:
                        continue
                    reihen[feld][j] = wert
                    belege.setdefault(feld, {})[j] = f"{b['url']} S.{v['seite']} ({v['zeile']})"
                    if feld != "dividende_je_aktie":   # Berichtswährung nur aus den Beträgen, nicht aus der Dividende
                        waehr[v.get("waehrung")] = waehr.get(v.get("waehrung"), 0) + 1
    dps_w = None
    for jahr in sorted(roh["berichte"], key=int, reverse=True):
        v = (roh["berichte"][jahr].get("felder") or {}).get("dividende_je_aktie")
        if v and v.get("waehrung"):
            dps_w = v["waehrung"]; break
    reihen = plausibel(reihen)
    enden = sorted(set(reihen.get("umsatz", {})) | set(reihen.get("gewinn", {})))
    if not enden:
        return None
    w = max(waehr, key=waehr.get) if waehr else "HKD"
    k = {}
    ende = next(((b.get("felder") or {}).get("_gj_ende") for _, b in sorted(roh["berichte"].items(), reverse=True)
                 if (b.get("felder") or {}).get("_gj_ende")), None) or "12-31"
    for feld, r in reihen.items():
        ziel = {"eps_unv": "eps_ber"}.get(feld, feld)
        k[ziel] = [[f"{j}-{ende}", r[j]] for j in sorted(r)]
    if "dividende_je_aktie" in k and dps_w and dps_w != w:
        k["_dps_w"] = dps_w
    herk = HERKUNFT.get(str(e.get("ticker") or "").split(".")[0].zfill(5))
    land = e.get("land") or ("CN" if herk else "HK")
    return {"n": e.get("official_name") or e.get("requested_name"), "isin": (e.get("identifiers") or {}).get("isin"), "land": land,
            "herkunft": e.get("herkunft") or ("Festland-China" if herk else "Hongkong/sonstige"), "festland_typ": e.get("festland_typ") or herk,
            "boerse_heimat": "HKEX",
            "gj": f"{enden[-1]}-{ende}", "w": w, "std": "HKFRS/IFRS", "quelle": "HKEXnews",
            "human_review": "pending", "verified": False, "k": {a: b for a, b in k.items() if not a.startswith("_")}, "belege": belege,
            **({"dps_w": k["_dps_w"]} if "_dps_w" in k else {}),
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
    ap.add_argument("--nur", default="", help="nur diese Kürzel neu lesen (Komma-getrennt)")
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
    nur = {x.strip() for x in a.nur.split(",") if x.strip()}
    lesen = [q for q in firmen if not nur or q["ticker"] in nur]
    if not a.nur_bauen:
        # Jahrgang für Jahrgang (erst überall den neuesten Bericht, dann ältere), damit aktuelle Kennzahlen zuerst kommen
        roh_alle = {}
        for j in jahre:
            for q in lesen:
                if time.time() - start > a.max_minuten * 60:
                    break
                t = q["ticker"]
                p = os.path.join(ROH, f"{t}.json")
                roh = roh_alle.get(t) or lade(p) or {"ticker": t, "berichte": {}}
                roh_alle[t] = roh
                if j in roh["berichte"] and roh["berichte"][j].get("version", 1) >= VERSION:
                    continue
                d = bericht_waehlen((q.get("documents_by_year") or {}).get(j))
                if not d:
                    continue
                try:
                    pdf = get(d["url"])
                    felder = bericht_auswerten(pdf)
                    roh["berichte"][j] = {"url": d["url"], "titel": d.get("title"), "sha256": hashlib.sha256(pdf).hexdigest(),
                                          "felder": felder, "abgerufen": date.today().isoformat(), "version": VERSION}
                    schreibe(p, roh)
                    n += 1
                    print(t, j, len(felder), "Felder", flush=True)
                except Exception as ex:  # noqa: BLE001
                    fehler.append(f"{t} {j}: {str(ex)[:100]}")
                time.sleep(6)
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
