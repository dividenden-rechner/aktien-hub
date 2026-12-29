"""PROBE: Lassen sich Beteiligungsgewinne (Bewertungsgewinne aus Anteilen) in den SEC-XBRL-Daten finden?
Ausgabe: data/sec-beteiligung-probe.json"""
import json, time, urllib.request, re
UA = "dividenden-rechner.de Datensammlung (https://www.dividenden-rechner.de/impressum/)"
SYM = ["GOOGL", "MSFT", "META", "AMZN"]
KEY = ["NetIncomeLoss", "OperatingIncomeLoss", "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
       "IncomeTaxExpenseBenefit", "NonoperatingIncomeExpense", "OtherNonoperatingIncomeExpense"]
SUCHE = re.compile(r"(Equity|Securities|Investment|Nonoperating|Unrealized|Realized).*(Gain|Loss|Income|Adjust)", re.I)
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
        return json.loads(r.read())
tick = get("https://www.sec.gov/files/company_tickers.json")
cik = {v["ticker"].upper(): v["cik_str"] for v in tick.values()}
def letzte(tag, gaap):
    out = []
    for unit in (gaap.get(tag, {}).get("units", {}) or {}).values():
        for x in unit:
            if x.get("form") in ("10-K", "10-Q") and x.get("start") and x.get("end"):
                d = (int(x["end"][:4]) - int(x["start"][:4])) * 365 + (int(x["end"][5:7]) - int(x["start"][5:7])) * 30
                if x["end"] >= "2024-09-30": out.append([x["start"], x["end"], x["val"], x["form"]])
    return sorted(out, key=lambda r: (r[1], r[0]))[-14:]
erg = {}
for s in SYM:
    try:
        facts = get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik[s]):010d}.json"); time.sleep(0.3)
        gaap = facts["facts"]["us-gaap"]
        kand = sorted(t for t in gaap if SUCHE.search(t) and any(x.get("end", "") >= "2025-09-30" for u in gaap[t].get("units", {}).values() for x in u))
        erg[s] = {"schluessel": {t: letzte(t, gaap) for t in KEY if t in gaap}, "kandidaten": kand, "kandidaten_werte": {t: letzte(t, gaap) for t in kand if re.search(r"(Equity|Unrealized|Realized|Gain)", t)}}
    except Exception as e:
        erg[s] = {"fehler": str(e)}
json.dump(erg, open("data/sec-beteiligung-probe.json", "w"), ensure_ascii=False, indent=1)
