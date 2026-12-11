#!/usr/bin/env python3
"""Polnische Firmen (WSE, Kürzel .WA) aus der Fundamentaldaten-CSV in data/polen/firma/<SYM>.json (Format wie data/asien/firma).

- Werte bleiben in PLN (Originalwährung). Umrechnung in EUR erst bei der Anzeige, mit dem EZB-Kurs des Geschäftsjahres
  (Jahresdurchschnitt für GuV/Cashflow/Dividende je Aktie, Jahresendkurs für Bilanzwerte; data/wechselkurse-historie.json, ab 2019).
- Belege (Quelle, Seite) je Wert und Jahr bleiben erhalten.
- Ältere Kurs-Umrechnung entfällt: die Datei hält nur Originalwerte.
Aufruf: python3 tools/polen_fundamente.py <csv>
"""
import csv, json, os, sys, collections
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST = os.path.join(ROOT, "data", "wechselkurse-historie.json")
OUT = os.path.join(ROOT, "data", "polen", "firma")
BILANZ = {"bilanzsumme", "eigenkapital", "liquide_mittel", "schulden_lang", "schulden_kurz", "umlaufvermoegen", "kurzfr_verbindl", "verbindlichkeiten", "gewinnruecklagen"}
FLUSS_STUECK = {"dividende_je_aktie", "eps_verw", "eps_ber", "aktien_verw"}
SERIEN = {"umsatz", "gewinn", "eps_verw", "operativer_cf", "capex", "eigenkapital", "aktien_verw", "dividende_je_aktie",
          "dividenden_gezahlt", "liquide_mittel", "bilanzsumme", "abschreibungen", "steuern", "bruttogewinn",
          "operatives_ergebnis", "zinsaufwand", "ebitda", "schulden_lang", "schulden_kurz", "aktienrueckkaeufe", "capex_sachanlagen", "capex_immateriell"}


def kurs_fuer(jahr, bilanz):
    p = json.load(open(HIST, encoding="utf-8"))["kurse"]["PLN"]
    tage = sorted(k for k in p if k.startswith(f"{jahr}-"))
    if not tage:
        return None
    if bilanz:
        return p[tage[-1]]            # Jahresendkurs
    return sum(p[t] for t in tage) / len(tage)   # Jahresdurchschnitt


def main(csv_pfad):
    zeilen = list(csv.DictReader(open(csv_pfad, encoding="utf-8")))
    firmen = collections.OrderedDict()
    for z in zeilen:
        if z["kennzahl"] not in SERIEN:
            continue
        f = firmen.setdefault(z["sym"], {"isin": z["isin"], "k": collections.defaultdict(dict), "belege": collections.defaultdict(dict), "uebersprungen": set()})
        jahr = z["geschaeftsjahr"][:4]
        kz = z["kennzahl"]
        try:
            wert = float(z["wert"])
        except ValueError:
            continue
        if z["einheit"] == "Mio":
            wert *= 1e6
        if z["einheit"] == "Stk":
            pass
        f["k"][kz][f"{jahr}-12-31"] = round(wert, 4 if kz in FLUSS_STUECK or kz == "dividende_je_aktie" else 0)
        f["belege"][kz][jahr] = f"{z['quelle']} {z['seite']} ({z['hinweis'][:120]})"
    os.makedirs(OUT, exist_ok=True)
    for sym, f in firmen.items():
        k = {kz: sorted([d, v] for d, v in werte.items()) for kz, werte in f["k"].items() if werte}
        daten = {"sym": sym, "isin": f["isin"], "land": "PL", "w": "PLN",
                 "quelle": "Geschäftsberichte je Wert (siehe belege)",
                 "human_review": "pending", "verified": False,
                 "belege": {kz: dict(sorted(j.items())) for kz, j in f["belege"].items()},
                 "k": k, "hinweis": "Werte in PLN. Umrechnung in EUR bei der Anzeige mit EZB-Kurs (Jahresdurchschnitt bzw. Jahresende)."}
        with open(os.path.join(OUT, f"{sym}.json"), "w", encoding="utf-8") as fh:
            json.dump(daten, fh, ensure_ascii=False, indent=1)
    print(f"{len(firmen)} Firmen geschrieben nach {OUT}")


if __name__ == "__main__":
    main(sys.argv[1])
