#!/usr/bin/env python3
"""Einzelabruf einer US-Firma bei der SEC fuer einen Artikel: XBRL-Zahlen (Jahre und Quartale), Aktienzahl,
die letzten Meldungen und der Text der neuesten Pressemitteilungen (8-K, Anlage EX-99).
Gedacht auch fuer Firmen ohne Umsatz (Biotech): Verlust, Forschungskosten, Barmittel, operativer Cashflow.
Aufruf: python3 tools/sec_firma.py VKTX   -> data/sec-einzel/VKTX.json und data/sec-einzel/VKTX-meldungen.md
Laeuft in GitHub Actions (data.sec.gov ist im Sandbox-Netz gesperrt). Kontakt fuer die SEC per SEC_UA."""
import json, os, re, sys, time, urllib.request, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = os.environ.get("SEC_UA", "").strip() or "dividenden-rechner.de Aktien-Hub"
OUT = os.path.join(ROOT, "data", "sec-einzel")

KONZEPTE = {
    "umsatz": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"],
    "forschung": ["ResearchAndDevelopmentExpense", "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost"],
    "verwaltung": ["GeneralAndAdministrativeExpense", "SellingGeneralAndAdministrativeExpense"],
    "betriebskosten": ["OperatingExpenses", "CostsAndExpenses"],
    "operatives_ergebnis": ["OperatingIncomeLoss"],
    "zinsertrag": ["InvestmentIncomeInterest", "InterestIncomeOther", "InvestmentIncomeInterestAndDividend", "NonoperatingIncomeExpense"],
    "nettoergebnis": ["NetIncomeLoss"],
    "eps": ["EarningsPerShareBasicAndDiluted", "EarningsPerShareDiluted", "EarningsPerShareBasic"],
    "kasse": ["CashAndCashEquivalentsAtCarryingValue"],
    "kurzfr_anlagen": ["ShortTermInvestments", "AvailableForSaleSecuritiesDebtSecuritiesCurrent", "MarketableSecuritiesCurrent"],
    "langfr_anlagen": ["AvailableForSaleSecuritiesDebtSecuritiesNoncurrent", "LongTermInvestments", "MarketableSecuritiesNoncurrent"],
    "umlaufvermoegen": ["AssetsCurrent"],
    "bilanzsumme": ["Assets"],
    "verbindlichkeiten": ["Liabilities"],
    "eigenkapital": ["StockholdersEquity"],
    "operativer_cashflow": ["NetCashProvidedByUsedInOperatingActivities"],
    "aktienverguetung": ["ShareBasedCompensation", "AllocatedShareBasedCompensationExpense"],
    "kapitalerhoehung": ["ProceedsFromIssuanceOfCommonStock", "ProceedsFromIssuanceOrSaleOfEquity"],
    "aktien_gewichtet": ["WeightedAverageNumberOfSharesOutstandingBasic", "WeightedAverageNumberOfShareOutstandingBasicAndDiluted"],
}


def http(url, binary=False):
    for v in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
            with urllib.request.urlopen(req, timeout=60) as r:
                d = r.read()
            time.sleep(0.3)
            return d if binary else d.decode("utf-8", "replace")
        except Exception as e:
            if v == 3:
                raise
            time.sleep(2 + v * 3)


def text(h):
    h = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", h)
    h = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>|</li>|</h\d>", "\n", h)
    t = html.unescape(re.sub(r"<[^>]+>", " ", h)).replace("\xa0", " ")
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n\n", t).strip()


def reihen(facts):
    gaap = facts.get("facts", {}).get("us-gaap", {})
    out = {}
    for k, namen in KONZEPTE.items():
        jahre, quartale = {}, {}
        for n in namen:
            c = gaap.get(n)
            if not c:
                continue
            for einheit, werte in c.get("units", {}).items():
                for w in werte:
                    form, fp, ende = w.get("form", ""), w.get("fp", ""), w.get("end", "")
                    start = w.get("start")
                    tage = None
                    if start:
                        from datetime import date
                        a, b = date.fromisoformat(start), date.fromisoformat(ende)
                        tage = (b - a).days
                    eintrag = {"wert": w["val"], "ende": ende, "start": start, "form": form, "eingereicht": w.get("filed"), "konzept": n, "einheit": einheit}
                    # Bestandsgroessen (ohne start) und Jahreswerte aus 10-K
                    if form.startswith("10-K") and (tage is None or tage > 300):
                        alt = jahre.get(ende)
                        if not alt or eintrag["eingereicht"] > alt["eingereicht"]:
                            jahre[ende] = eintrag
                    if form.startswith(("10-Q", "10-K")) and (tage is None or 80 <= tage <= 100):
                        alt = quartale.get(ende)
                        if not alt or eintrag["eingereicht"] > alt["eingereicht"]:
                            quartale[ende] = eintrag
            if jahre or quartale:
                break
        out[k] = {"jahre": [jahre[e] for e in sorted(jahre)][-8:], "quartale": [quartale[e] for e in sorted(quartale)][-10:]}
    # Neun-Monats- und Halbjahreswerte (fuer Q4 = Jahr minus 9 Monate und laufendes Jahr)
    return out


def main():
    tick = (sys.argv[1] if len(sys.argv) > 1 else "VKTX").upper()
    os.makedirs(OUT, exist_ok=True)
    tl = json.loads(http("https://www.sec.gov/files/company_tickers.json"))
    cik = next(int(v["cik_str"]) for v in tl.values() if v["ticker"].upper() == tick)
    sub = json.loads(http(f"https://data.sec.gov/submissions/CIK{cik:010d}.json"))
    facts = json.loads(http(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"))
    dei = facts.get("facts", {}).get("dei", {})
    aktien = [w for e in dei.get("EntityCommonStockSharesOutstanding", {}).get("units", {}).values() for w in e]
    aktien.sort(key=lambda w: w.get("end", ""))
    r = sub.get("filings", {}).get("recent", {})
    meldungen = [{"form": f, "datum": d, "nummer": a, "dokument": p, "beschreibung": b, "items": it}
                 for f, d, a, p, b, it in zip(r.get("form", []), r.get("filingDate", []), r.get("accessionNumber", []),
                                              r.get("primaryDocument", []), r.get("primaryDocDescription", []), r.get("items", []))][:60]
    daten = {"ticker": tick, "cik": cik, "name": sub.get("name"), "branche": sub.get("sicDescription"), "geschaeftsjahr_ende": sub.get("fiscalYearEnd"),
             "aktien_ausstehend": aktien[-3:], "kennzahlen": reihen(facts), "meldungen": meldungen,
             "alle_konzepte": sorted(facts.get("facts", {}).get("us-gaap", {}).keys())}
    json.dump(daten, open(os.path.join(OUT, tick + ".json"), "w"), ensure_ascii=False, indent=1)

    # Texte: neueste 8-K mit Pressemitteilung (bis zu 6) und die MD&A-Abschnitte des neuesten 10-Q/10-K (gekuerzt)
    md = [f"# {daten['name']} ({tick}) - SEC-Meldungen\n"]
    n8k = 0
    for m in meldungen:
        if m["form"] != "8-K" or n8k >= 6:
            continue
        basis = f"https://www.sec.gov/Archives/edgar/data/{cik}/{m['nummer'].replace('-', '')}/"
        try:
            idx = json.loads(http(basis + "index.json"))
        except Exception as e:
            md.append(f"\n## 8-K {m['datum']} (Index nicht abrufbar: {e})\n"); continue
        anl = [x["name"] for x in idx.get("directory", {}).get("item", []) if re.search(r"ex-?99", x["name"], re.I) and x["name"].lower().endswith((".htm", ".html", ".txt"))]
        md.append(f"\n## 8-K vom {m['datum']} (Items {m['items']})\nQuelle: {basis}{m['dokument']}\n")
        for a in anl[:2]:
            try:
                md.append(f"\n### Anlage {a}\nQuelle: {basis}{a}\n\n" + text(http(basis + a))[:15000] + "\n")
            except Exception as e:
                md.append(f"\n### Anlage {a}: nicht abrufbar ({e})\n")
        if not anl:
            try:
                md.append(text(http(basis + m["dokument"]))[:4000] + "\n")
            except Exception:
                pass
        n8k += 1
    q = next((m for m in meldungen if m["form"] in ("10-Q", "10-K")), None)
    if q:
        url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{q['nummer'].replace('-', '')}/{q['dokument']}"
        try:
            t = text(http(url))
            i = t.find("Management’s Discussion"); i = i if i >= 0 else t.find("Management's Discussion")
            j = t.find("Liquidity and Capital Resources", i if i >= 0 else 0)
            md.append(f"\n## {q['form']} vom {q['datum']}: Lagebericht (Auszug)\nQuelle: {url}\n\n" + (t[i:i + 20000] if i >= 0 else t[:12000]) + "\n")
            if j >= 0:
                md.append(f"\n### Liquiditaet (Auszug)\n\n" + t[j:j + 8000] + "\n")
        except Exception as e:
            md.append(f"\n## {q['form']}: nicht abrufbar ({e})\n")
    open(os.path.join(OUT, tick + "-meldungen.md"), "w", encoding="utf-8").write("\n".join(md))
    print(tick, cik, daten["name"], "| Meldungen:", len(meldungen), "| 8-K-Texte:", n8k)


if __name__ == "__main__":
    main()
