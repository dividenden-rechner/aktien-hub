#!/usr/bin/env python3
"""Universum China (Mitglieder des CSI 300; Kennung von CNINFO) und Hongkong (Aktien der HKEX-Wertpapierliste mit deutschem Kurs, Herkunft nach HKEX-Einteilung) plus Suche der
Jahresberichte je Firma (CNINFO-Ankuendigungen bzw. HKEXnews-Titelsuche, Funktionen aus asia-equity-hub/app).

Schreibt data/asien/universum_cn.json, data/asien/universum_hk.json (Ticker, Name, ISIN bei HK, Quelle, Abrufdatum)
und die Berichtslinks data/asien/berichte_cn.json / berichte_hk.json ({ticker: {"geprueft": datum, "jahre": {jahr: [..]}}}).
Inkrementell mit Zeitbudget; je Firma eine Suche (alle Jahre 2016-2025 in einer Abfrage), danach 90 Tage Ruhe.
Reihenfolge: Firmen mit deutschem Kurs zuerst, dann Hauptboersen, dann Wachstumssegmente.
Aufruf: python3 tools/cn_hk_universum.py [--markt CN,HK] [--max-minuten 60]"""
import argparse, io, json, os, re, sys, time, urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "asia-equity-hub"))
UA = {"User-Agent": "Mozilla/5.0 (dividenden-rechner.de Datensammlung)"}
CN_LISTE = "https://www.cninfo.com.cn/new/data/szse_stock.json"
# China: nur die Mitglieder des CSI 300 (wichtigster A-Aktien-Index, enthaelt SSE 50), Liste von China Securities Index
CSI300 = "https://oss-ch.csindex.com.cn/static/html/csindex/public/uploads/file/autofile/cons/000300cons.xls"
HK_LISTE = "https://www.hkex.com.hk/eng/services/trading/securities/securitieslists/ListOfSecurities.xlsx"
JAHRE = list(range(2016, 2026))
# Amtliche Einteilung der HKEX ("China Dimension"): H-Aktien, Red Chips, sonstige Festland-Unternehmen (Non-H-Share)
CHINA_DIMENSION = {"H-Aktie": "ListOfHShare", "Red Chip": "ListOfRedChip", "Festland-Privatunternehmen": "ListOfNonHShare"}
CD_URL = "https://www.hkex.com.hk/eng/stat/smstat/mthbull/rpt_data_ChinaDimension_{brett}_{liste}.json"
RUHE_TAGE = 90


def get(url, timeout=120):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def lade(p, leer=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return leer


def schreibe(p, obj, kompakt=True):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":") if kompakt else None, indent=None if kompakt else 1)
    os.replace(p + ".tmp", p)


def cn_ticker(code):
    if code[:1] == "6":
        return code + ".SS"
    if code[:1] in ("0", "3"):
        return code + ".SZ"
    return code + ".BJ"   # Beijing Stock Exchange (4xxxxx, 8xxxxx, 92xxxx)


def universum_cn(heute):
    """CSI-300-Mitglieder (Stichtag aus der Liste) mit CNINFO-Kennung (orgId) aus der A-Aktien-Liste."""
    import xlrd
    sh = xlrd.open_workbook(file_contents=get(CSI300)).sheet_by_index(0)
    cn = {x["code"]: x for x in json.loads(get(CN_LISTE)).get("stockList", []) if x.get("code")}
    out = []
    for i in range(1, sh.nrows):
        r = sh.row_values(i)
        code = str(r[4]).strip().split(".")[0].zfill(6)
        x = cn.get(code, {})
        out.append({"ticker": cn_ticker(code), "code": code, "name": str(r[6]).strip() or None, "name_lokal": str(r[5]).strip() or x.get("zwjc"),
                    "org_id": x.get("orgId"), "boerse": {"SS": "SSE", "SZ": "SZSE", "BJ": "BSE"}[cn_ticker(code)[-2:]], "isin": None,
                    "index": "CSI 300", "index_stichtag": str(r[0])[:4] + "-" + str(r[0])[4:6] + "-" + str(r[0])[6:8],
                    "quelle": "China Securities Index: 000300cons.xls; CNINFO szse_stock.json", "abgerufen": heute, "human_review": "pending"})
    return out


def china_dimension():
    """Boersenkuerzel (5-stellig) -> Typ der Festland-Firma laut HKEX (Hauptboerse und GEM)."""
    typ = {}
    for t, liste in CHINA_DIMENSION.items():
        for brett in ("MB", "GEM"):
            try:
                d = json.loads(get(CD_URL.format(brett=brett, liste=liste)))
            except Exception:
                continue
            for tab in d.get("tables", []):
                kopf = {h["col"]: h["text"] for h in tab.get("header", [])}
                spalte = next((c for c, x in kopf.items() if "Code" in x), None)
                for zelle in tab.get("body", []):
                    if zelle.get("col") == spalte:
                        for code in re.findall(r"\d{4,5}", zelle.get("text") or ""):
                            typ.setdefault(code.zfill(5), t)
    return typ


def universum_hk(heute, nur_mit_kurs=True):
    """Alle Aktien der HKEX-Wertpapierliste mit deutschem Kurs; Herkunft nach HKEX-Einteilung (Festland vs. Hongkong).
    Ohne Werte, deren ISIN schon im Hub vorkommt (keine Dopplungen)."""
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(get(HK_LISTE, timeout=180)))
    rows = list(wb.worksheets[0].iter_rows(values_only=True))
    stand = next((str(r[0]) for r in rows[:3] if r and r[0] and "Updated" in str(r[0])), None)
    try:
        de = set(json.load(open(os.path.join(ROOT, "data/kurse/xetra-letzter.json")))["k"])
    except Exception:
        de = set()
    schon = set()
    for p in ("data/kennzahlen.json",):
        try:
            schon |= {v.get("isin") for k, v in json.load(open(os.path.join(ROOT, p)))["werte"].items() if v.get("isin") and not k.endswith(".HK")}
        except Exception:
            pass
    typ = china_dimension()
    if typ:
        schreibe(os.path.join(ROOT, "data", "asien", "hk_herkunft.json"), dict(sorted(typ.items())))
    out = []
    for r in rows[3:]:
        if not r or not r[0]:
            continue
        kat, sub = r[2], r[3] or ""
        if not ((kat == "Equity" and ("Equity Securities" in sub or "Investment Companies" in sub)) or kat == "Real Estate Investment Trusts"):
            continue
        isin = (r[5] or "").strip() or None
        if nur_mit_kurs and isin not in de:
            continue
        if isin in schon:
            continue
        code = str(r[0]).strip().zfill(5)
        t = typ.get(code)
        out.append({"ticker": f"{int(code):04d}.HK", "code": code, "name": (r[1] or "").strip(), "isin": isin,
                    "segment": "REIT" if kat == "Real Estate Investment Trusts" else sub.replace("Equity Securities ", "").strip("()") or sub,
                    "herkunft": "Festland-China" if t else "Hongkong/sonstige", "festland_typ": t,
                    "land": "CN" if t else "HK", "boerse": "HKEX",
                    "quelle": f"HKEX List of Securities ({stand}); HKEX China Dimension", "abgerufen": heute, "human_review": "pending"})
    return out


def faellig(eintrag, heute):
    if not eintrag:
        return True
    return (date.fromisoformat(heute) - date.fromisoformat(eintrag["geprueft"])).days >= RUHE_TAGE


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--markt", default="CN,HK")
    ap.add_argument("--max-minuten", type=float, default=60)
    a = ap.parse_args()
    start, heute = time.time(), date.today().isoformat()
    import httpx
    from app.asia_discovery import discover_cninfo_years
    from app.hkex import discover_hkex_years
    try:
        de = set(json.load(open(os.path.join(ROOT, "data/kurse/xetra-letzter.json")))["k"])
    except Exception:
        de = set()
    kern = {e["ticker"] for e in lade(os.path.join(ROOT, "asia-equity-hub/reports/sources/annual_report_sources.json"), {"entries": []})["entries"] if e.get("ticker")}
    client = httpx.Client(timeout=60, headers=UA, follow_redirects=False)
    for markt in [m.strip() for m in a.markt.split(",") if m.strip()]:
        kz = markt.lower()
        try:
            uni = universum_cn(heute) if markt == "CN" else universum_hk(heute)
            schreibe(os.path.join(ROOT, "data", "asien", f"universum_{kz}.json"), uni, kompakt=False)
        except Exception as ex:  # noqa: BLE001
            print(markt, "Liste nicht ladbar:", str(ex)[:100])
            uni = lade(os.path.join(ROOT, "data", "asien", f"universum_{kz}.json"), []) or []
        bp = os.path.join(ROOT, "data", "asien", f"berichte_{kz}.json")
        ber = lade(bp, {}) or {}
        def rang(u):
            t = u["ticker"]
            return (t not in kern and u.get("isin") not in de,
                    {"SS": 0, "SZ": 1, "HK": 0, "BJ": 3}.get(t[-2:], 2) + (1 if u.get("segment") == "GEM" or u["code"][:3] in ("300", "688") else 0), t)
        offen = [u for u in sorted(uni, key=rang) if u["ticker"] not in kern and faellig(ber.get(u["ticker"]), heute)]
        n = 0
        for u in offen:
            if time.time() - start > a.max_minuten * 60:
                break
            t = u["ticker"]
            try:
                r = discover_cninfo_years(t, JAHRE, client) if markt == "CN" else discover_hkex_years(t, JAHRE, client)
                jahre = {}
                for y, kand in (r.get("by_year") or {}).items():
                    k = [{"url": c.get("url"), "title": c.get("title")} for c in kand if c.get("url")]
                    if k:
                        jahre[str(y)] = k
                ber[t] = {"geprueft": heute, "jahre": jahre}
            except Exception as ex:  # noqa: BLE001
                ber[t] = {"geprueft": heute, "jahre": {}, "fehler": str(ex)[:120]}
            n += 1
            if n % 50 == 0:
                schreibe(bp, ber)
                print(f"  {markt}: {n} Firmen gesucht", flush=True)
            time.sleep(1.5 if markt == "CN" else 3)
        schreibe(bp, ber)
        mit = sum(1 for v in ber.values() if v.get("jahre"))
        print(f"{markt}: Universum {len(uni)}, Berichtssuche {len(ber)} Firmen (mit Berichten {mit}), in diesem Lauf {n}")


if __name__ == "__main__":
    main()
