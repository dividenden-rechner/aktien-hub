#!/usr/bin/env python3
"""Übernimmt geprüfte Datenpakete (data/import/paket-NN.json, erzeugt von tools/import_paket.py) in das Firmenformat
data/de/firma/<Kürzel>.DE.json (gleiches Format wie tools/de_geschaeftsberichte.py). Danach laeuft tools/kennzahlen.py.
Nichts wird geschaetzt; leere Felder bleiben leer. Aufruf: python3 tools/import_live.py [NN ...]"""
import json, os, sys, glob
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "de", "firma")
KUERZEL = {"Fuchs SE": "FPE3"}          # Vorzugsaktie ist die gelistete Hauptgattung
STICHTAG = {"TKMS": "09-30", "STM": "09-30"}            # abweichendes Geschaeftsjahr (Ende September)
# (Spalte, Schluessel, Faktor) Geldbetraege in Mio. -> absolut
MAP = [("Umsatz", "umsatz", 1e6), ("EBIT", "operatives_ergebnis", 1e6), ("Konzernergebnis", "gewinn", 1e6),
       ("Operativer_Cashflow", "operativer_cf", 1e6), ("Capex", "capex", 1e6), ("Eigenkapital", "eigenkapital", 1e6),
       ("Liquide_Mittel", "liquide_mittel", 1e6), ("Finanzschulden", "schulden_lang", 1e6),
       ("Ausschüttung_gesamt", "dividenden_gezahlt", 1e6), ("Rückkäufe", "aktienrueckkauf", 1e6),
       ("Aktien_Mio", "aktien_verw", 1e6), ("EPS", "eps_verw", 1),
       ("FFO_I", "ffo_i", 1e6), ("AFFO", "affo", 1e6), ("EPRA_NTA_je_Aktie", "epra_nta_je_aktie", 1),
       ("Nettokaltmiete", "nettokaltmiete", 1e6)]
# bewusst nicht uebernommene Einzelwerte (Widerspruch ungeklaert): (Firma-Anfang, Jahr, Spalte)
AUSGENOMMEN = {("LEG", "2019", "Ausschüttung_gesamt")}

def num(s):
    s = (s or "").strip()
    try: return float(s) if s else None
    except ValueError: return None

def main():
    nn = sys.argv[1:] or [os.path.basename(p)[6:8] for p in sorted(glob.glob(os.path.join(ROOT, "data/import/paket-??.json")))]
    index = json.load(open(os.path.join(OUT, "_index.json"), encoding="utf-8")) if os.path.exists(os.path.join(OUT, "_index.json")) else {}
    neu = 0
    for n in nn:
        p = json.load(open(os.path.join(ROOT, f"data/import/paket-{n}.json"), encoding="utf-8"))
        je = {f["ISIN"]: f for f in p["firmen"]}
        by = {}
        for z in p["zeilen"]: by.setdefault(z["ISIN"], []).append(z)
        for isin, zs in by.items():
            f = je[isin]; name = f["Unternehmen"]
            kz = KUERZEL.get(name) or f["Kürzel"].split()[0]
            t = kz + ".DE"
            k, belege = {}, {}
            for z in sorted(zs, key=lambda z: z["Geschäftsjahr"]):
                y = z["Geschäftsjahr"]; ende = f"{y}-{STICHTAG.get(kz, '12-31')}"
                for col, key, fak in MAP:
                    if any(name.startswith(a) and y == yy and col == c for a, yy, c in AUSGENOMMEN): continue
                    v = num(z.get(col))
                    if v is None: continue
                    if key in ("capex", "aktienrueckkauf"): v = abs(v)
                    k.setdefault(key, []).append([ende, round(v * fak, 4) if fak == 1 else round(v * fak)])
                dv, sd = num(z.get("Dividende_je_Aktie")), num(z.get("Sonderdividende"))
                if dv is not None or sd is not None:
                    k.setdefault("dividende_je_aktie", []).append([ende, round((dv or 0) + (sd or 0), 4)])
            if not k.get("umsatz") and not k.get("gewinn"): continue
            gj = max(e for e, _ in (k.get("umsatz") or k.get("gewinn")))
            doc = {"n": name.replace(" AG & Co. KGaA", "").replace(" Group", "") if False else name, "isin": isin, "land": "DE", "sektor": "", "gj": gj,
                   "w": zs[0]["Währung"] or "EUR", "std": "IFRS", "quelle": "Geschäftsberichte der Firma (Mehrjahresreihe, gegen spätere Berichte geprüft)",
                   "url": "", "k": k, "belege": {}, "abgerufen": date.today().isoformat(), "human_review": "pending"}
            json.dump(doc, open(os.path.join(OUT, t + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
            index[t] = [name, isin, "DE", gj]; neu += 1
            print(t, name, gj, {a: len(b) for a, b in k.items() if a in ("umsatz", "gewinn", "dividende_je_aktie")})
    json.dump(index, open(os.path.join(OUT, "_index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(neu, "Firmen geschrieben")
main()
