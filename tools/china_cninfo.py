#!/usr/bin/env python3
"""China A-Aktien: Kennzahlen aus den Jahresberichten (年度报告) bei CNINFO, der von der CSRC bestimmten Plattform.

Ausgewertet wird die vorgeschriebene Tabelle „近三年主要会计数据和财务指标“ (Hauptkennzahlen der letzten drei Jahre)
und der Gewinnverwendungsvorschlag („每10股派发现金红利X元“). Je Bericht 3 Jahre; Berichte 2025, 2022, 2019, 2016
ergeben 2014-2025 (neuere Berichte haben Vorrang, aeltere fuellen nur fehlende Jahre).
Je Wert: Bericht-URL, SHA-256 der PDF, Seite, Tabellenzeile. PDFs werden nicht gespeichert.
Pruefungen: Einheit (元/千元/万元/百万元) aus dem Tabellenkopf; Gewinn je Aktie x Aktienzahl ~ Gewinn (Hinweis, keine
Korrektur); angepasste Vorjahreswerte (调整后/调整前) -> nur das laufende Jahr. Alles human_review: pending.
Quelle der Berichtslinks: asia-equity-hub/reports/sources/annual_report_sources.json (CNINFO).
Aufruf: python3 tools/china_cninfo.py [--max-minuten 100] [--nur-bauen] [--jahre 2025,2022,2019,2016]"""
import argparse, hashlib, io, json, os, re, sys, tempfile, time, urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROH = os.path.join(ROOT, "data", "asien", "roh_cn")
OUT = os.path.join(ROOT, "data", "asien", "firma")
UA = {"User-Agent": "Mozilla/5.0 (dividenden-rechner.de Datensammlung)"}
SKALA = {"元": 1, "千元": 1e3, "万元": 1e4, "百万元": 1e6, "亿元": 1e8}
ZAHL = r"-?\(?[\d,]+(?:\.\d+)?\)?"

# Kennzahl -> Zeilenbeschriftung (Teile duerfen durch Zeilenumbrueche getrennt sein)
ZEILEN = {
    "umsatz": ["营业收入", "营业总收入"],
    "gewinn": ["归属于上市公司股东的净利润", "归属于母公司股东的净利润", "归属于本行股东的净利润", "归属于母公司所有者的净利润"],
    "operativer_cf": ["经营活动产生的现金流量净额"],
    "eigenkapital": ["归属于上市公司股东的净资产", "归属于母公司股东的净资产", "归属于本行股东的净资产", "归属于母公司所有者权益",
                     "归属于母公司股东权益", "归属于母公司股东的权益", "归属于本行股东权益"],
    "bilanzsumme": ["总资产", "资产总额", "资产总计"],
    "aktien_ausgegeben": ["股本", "总股本"],
    "eps_unv": ["基本每股收益"],
    "eps_verw": ["稀释每股收益"],
}
JE_AKTIE = {"eps_unv", "eps_verw"}


def get(url, timeout=300):
    for v in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return r.read()
        except Exception:
            if v == 2:
                raise
            time.sleep(10 * (v + 1))


def zahl(s):
    s = s.replace(",", "")
    neg = s.startswith("(") and s.endswith(")")
    try:
        v = float(s.strip("()"))
    except ValueError:
        return None
    return -v if neg else v


def label_regex(label):
    return r"\s*".join(re.escape(c) for c in label)


def kennzahlen_aus_text(seiten):
    """seiten: [(seitennr, text)] -> ({feld: {"werte", "seite", "zeile"}}, einheit, angepasst, prozentspalte)."""
    zeile_umsatz = re.compile(r"(营业收入|营业总收入)[^\n]{0,30}?\d{1,3}(,\d{3})+")
    start = next((i for i, (_, t) in enumerate(seiten)
                  if re.search(r"主要会计数据|财务数据|财务摘要|主要财务指标", t) and zeile_umsatz.search(t)), None)
    if start is None:
        return {}, None, False, True
    block = seiten[start:start + 3]
    text = "\n".join(t for _, t in block)
    m = (re.search(r"单位\s*[:：]\s*(?:人民币)?\s*(百万元|千元|万元|亿元|元)", text)
         or re.search(r"[（(]\s*人民币\s*(百万元|千元|万元|亿元|元)\s*[)）]", text))
    einheit = m.group(1) if m else "元"
    angepasst = "调整后" in text or "调整前" in text
    prozentspalte = bool(re.search(r"增减|变动|\(%\)|（%）", text[:600]))
    out = {}
    for feld, labels in ZEILEN.items():
        for lab in labels:
            # Zeile: Beschriftung(sanfang) ... Zahlen; Beschriftungsrest kann nach den Zahlen in der Folgezeile stehen
            for teil in range(len(lab), (1 if len(lab) <= 2 else 2), -1):   # kurze Beschriftungen (股本) ganz
                kopf, rest = lab[:teil], lab[teil:]
                rx = r"(?:^|\n)\s*" + label_regex(kopf) + r"[^\d\n\-（(]{0,25}?(?:[（(][^）)\n]{0,12}[）)])?\s*((?:" + ZAHL + r"\s+){1,7}" + ZAHL + r")" + (r"\s*\n?\s*" + label_regex(rest) if rest else "")
                mm = re.search(rx, text)
                if mm:
                    break
            else:
                continue
            nums = [zahl(x) for x in re.findall(ZAHL, mm.group(1))]
            nums = [x for x in nums if x is not None]
            if not nums:
                continue
            seite = next((n for n, t in block if kopf[:4] in t), block[0][0])
            out[feld] = {"werte": nums, "seite": seite, "zeile": lab}
            break
    return out, einheit, angepasst, prozentspalte


def prozentspalte_aus_zeilen(roh):
    """Spaltenlage aus der Umsatzzeile: 4+ Zahlen -> [lfd, Vorjahr, %, Vorvorjahr]; 3 Zahlen -> dritte ist Prozent, wenn sie
    gegenueber einem Umsatz in Mio./Mrd. winzig ist (< 1000), sonst Vorvorjahr (Tabellen ohne Prozentspalte, z. B. ICBC)."""
    z = (roh.get("umsatz") or roh.get("gewinn") or {}).get("werte") or []
    if len(z) >= 4:
        return True
    if len(z) == 3:
        return abs(z[2]) < 1000 and abs(z[0]) >= 1e5
    return True


def jahreswerte(roh, berichtsjahr, einheit, angepasst, prozentspalte=None):
    """Zahlen einer Zeile -> {jahr: wert}. Spalten: laufend, Vorjahr, [Veraenderung %], Vorvorjahr.
    Bei angepassten Vergleichswerten (调整前/调整后) nur das laufende Jahr und das Vorjahr (vor der Prozentspalte)."""
    s = SKALA.get(einheit, 1)
    prozent = prozentspalte_aus_zeilen(roh)
    out = {}
    for feld, z in roh.items():
        n = z["werte"]
        f = 1 if feld in JE_AKTIE else s
        if feld == "aktien_ausgegeben":
            f = 1 if einheit == "元" else s   # Grundkapital bei Nennwert 1 CNY = Aktienzahl
        werte = {berichtsjahr: n[0] * f}
        if len(n) >= 2:
            werte[berichtsjahr - 1] = n[1] * f
        if not angepasst:
            if prozent and len(n) >= 4:
                werte[berichtsjahr - 2] = n[3] * f
            elif len(n) == 3 and (not prozent or (feld == "aktien_ausgegeben" and abs(n[2]) >= 1000)):
                werte[berichtsjahr - 2] = n[2] * f   # ohne Prozentspalte; Grundkapital hat keine Prozentangabe
        out[feld] = werte
    return out


def dividende_aus_text(seiten):
    """Dividende je Aktie in CNY -> (wert, seite, zitat, art) oder None. Rangfolge:
    1) Jahresdividende ('全年股息/现金红利 ... 每股 X元'), 2) vorgeschlagene Dividende ('每10股 ... X元' -> X/10, 'Schlussdividende'),
    Zwischendividenden (中期, bis 6月30日) werden ausgeschlossen."""
    def zwischen(tt, pos):
        return bool(re.search(r"中期|6月30日|半年度", tt[max(0, pos - 80):pos]))
    kand = []
    for n, t in seiten[:30]:
        tt = re.sub(r"\s+", "", t)
        for m in re.finditer(r"全年(?:现金)?(?:股息|红利|分红)(?:为|合计)?每股(?:现金)?(?:人民币)?([\d\.]+)元", tt):
            kand.append((0, float(m.group(1)), n, m.group(0), "Jahresdividende"))
        for m in re.finditer(r"每10股(?:普通股)?(?:派(?:发|送)?)?(?:年度|末期)?(?:现金)?(?:红利|股利|股息)?(?:人民币)?([\d\.]+)元", tt):
            if not zwischen(tt, m.start()):
                kand.append((1, round(float(m.group(1)) / 10, 6), n, m.group(0), "vorgeschlagene Dividende"))
        for m in re.finditer(r"(?:派发|派)(?:\d{4}年)?(?:年度|末期)?(?:现金)?(?:股息|红利|股利)每股(?:现金)?(?:人民币)?([\d\.]+)元", tt):
            if not zwischen(tt, m.start()):
                kand.append((1, float(m.group(1)), n, m.group(0), "vorgeschlagene Dividende"))
    if not kand:
        return None
    kand.sort(key=lambda x: (x[0], x[2]))
    _, wert, seite, zitat, art = kand[0]
    return wert, seite, zitat, art


def bericht_auswerten(pdf_bytes, max_seiten=45):
    import pdfplumber
    seiten = []
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for i, p in enumerate(pdf.pages[:max_seiten]):
            seiten.append((i + 1, p.extract_text() or ""))
    roh, einheit, angepasst, prozent = kennzahlen_aus_text(seiten)
    return roh, einheit, angepasst, prozent, dividende_aus_text(seiten)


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


def chinesische_fassung(docs):
    for d in docs or []:
        t = d.get("title", "")
        if "英文" not in t and "摘要" not in t and "English" not in t:
            return d
    return None


def firma_bauen(e, roh):
    reihen, belege, hinweise = {}, {}, []
    for jahr in sorted(roh["berichte"], key=int, reverse=True):   # neuester Bericht zuerst
        b = roh["berichte"][jahr]
        if not b.get("roh"):
            continue
        jw = jahreswerte(b["roh"], int(jahr), b.get("einheit") or "元", b.get("angepasst"), b.get("prozentspalte", True))
        for feld, werte in jw.items():
            for j, v in sorted(werte.items(), key=lambda x: x[0] != int(jahr)):   # Wert aus dem eigenen Jahresbericht zuerst
                if j == int(jahr) and feld in reihen and j in reihen[feld] and not belege.get(feld, {}).get(j, "").startswith(b["url"]):
                    reihen[feld][j] = v   # eigener Bericht schlaegt Vergleichsspalte eines spaeteren Berichts
                    belege.setdefault(feld, {})[j] = f"{b['url']} S.{b['roh'][feld]['seite']} ({b['roh'][feld]['zeile']})"
                    continue
                if j not in reihen.setdefault(feld, {}):
                    reihen[feld][j] = v
                    belege.setdefault(feld, {})[j] = f"{b['url']} S.{b['roh'][feld]['seite']} ({b['roh'][feld]['zeile']})"
        if b.get("dps"):
            reihen.setdefault("dividende_je_aktie", {}).setdefault(int(jahr), b["dps"][0])
    enden = sorted(set(reihen.get("umsatz", {})) | set(reihen.get("gewinn", {})))
    if not enden:
        return None
    k = {}
    def ende(j):
        return f"{j}-12-31"
    for feld, r in reihen.items():
        ziel = {"eps_unv": "eps_ber", "aktien_ausgegeben": "aktien_verw"}.get(feld, feld)
        k[ziel] = [[ende(j), r[j]] for j in sorted(r)]
    # Pruefung: Gewinn / EPS ~ Aktienzahl
    g, e_, a = reihen.get("gewinn", {}), reihen.get("eps_unv", {}), reihen.get("aktien_ausgegeben", {})
    for j in g:
        if e_.get(j) and a.get(j):
            q = g[j] / e_[j] / a[j]
            if not 0.8 < q < 1.25:
                hinweise.append(f"{j}: Gewinn/EPS weicht von der Aktienzahl ab (Faktor {q:.2f})")
    return {"n": e.get("official_name") or e.get("requested_name"), "n_lokal": e.get("official_name_local"), "isin": None,
            "land": "CN", "gj": ende(enden[-1]), "w": "CNY", "std": "CAS (China Accounting Standards)", "quelle": "CNINFO",
            "human_review": "pending", "verified": False, "k": k, "belege": belege, "pruefhinweise": hinweise or None,
            "hinweis": "Kennzahlen aus der Pflichttabelle 主要会计数据和财务指标 der Jahresberichte (CNINFO); Dividende = vorgeschlagene Jahresdividende laut Gewinnverwendung."}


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
                    "_rang": (u.get("isin") not in de, u["ticker"][-2:] == "BJ", u["ticker"][:3] in ("300", "688") or u.get("segment") == "GEM", u["ticker"])})
    return [x for x in sorted(out, key=lambda x: x["_rang"])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-minuten", type=float, default=100)
    ap.add_argument("--nur-bauen", action="store_true")
    ap.add_argument("--jahre", default="2025,2024,2023,2022,2021,2020,2019,2018,2017,2016")
    a = ap.parse_args()
    start = time.time()
    jahre = [j.strip() for j in a.jahre.split(",")]
    quellen = lade(os.path.join(ROOT, "asia-equity-hub/reports/sources/annual_report_sources.json"))["entries"]
    ident = {e["id"]: e for e in lade(os.path.join(ROOT, "asia-equity-hub/reports/universe/identity_map.json"))["entries"]}
    firmen = [q for q in quellen if q["market"] == "China"]
    kern = {q["ticker"] for q in firmen}
    firmen += [u for u in universum_firmen("CN", ["2025", "2022", "2019", "2016"]) if u["ticker"] not in kern]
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
                d = chinesische_fassung((q.get("documents_by_year") or {}).get(j))
                if not d:
                    continue
                try:
                    pdf = get(d["url"])
                    r, einheit, angepasst, prozent, dps = bericht_auswerten(pdf)
                    roh["berichte"][j] = {"url": d["url"], "titel": d.get("title"), "sha256": hashlib.sha256(pdf).hexdigest(),
                                          "einheit": einheit, "angepasst": angepasst, "prozentspalte": prozent, "roh": r,
                                          "dps": list(dps) if dps else None,
                                          "abgerufen": date.today().isoformat()}
                    neu = True
                    n += 1
                    print(t, j, len(r), "Felder", "DPS" if dps else "", flush=True)
                except Exception as ex:  # noqa: BLE001
                    fehler.append(f"{t} {j}: {str(ex)[:100]}")
                time.sleep(2)
            if neu:
                schreibe(p, roh)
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
        index[q["ticker"]] = [fa["n"], None, "CN", fa["gj"]]
        gebaut += 1
    schreibe(index_p, dict(sorted(index.items())))
    print(f"China: {n} Berichte ausgewertet, {gebaut} Firmen gebaut, {len(fehler)} Fehler")
    for f in fehler[:20]:
        print("  ", f)


if __name__ == "__main__":
    main()
