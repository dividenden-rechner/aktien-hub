#!/usr/bin/env python3
"""Fair-Value-Fächer je Firma: data/fair-value/<SYMBOL>.json

Die Modelle kommen aus data/kennzahlen.json (Feld modellwert_modelle, berechnet in tools/kennzahlen.py):
Dividenden-Diskontierung, Graham-Zahl, Free-Cashflow-Rendite (5 %), Gewinnwachstum, FFO-Multiplikator, Substanzwert.
Keine Kursprognose; die Modelle rechnen ohne Gewähr.

Verlauf: Schlusskurse der letzten 4 Wochen aus data/firma-kurse (Euro), umgerechnet mit dem
Verhältnis Kurs USD / Kurs EUR aus data/kennzahlen.json.

Eine Datei entsteht nur, wenn mindestens ein Modellwert vorhanden ist. Der Kursverlauf fehlt, wenn weniger als 10 Kurstage da sind.
Aufruf: python3 tools/fair_value.py
"""
import json, os, datetime as dt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAGE = 28


ERKL = {
    "Dividenden-Diskontierung": "Dividende mit Wachstum und Abzinsung",
    "Graham-Zahl": "Wurzel aus 22,5 × Gewinn × Buchwert je Aktie",
    "Free-Cashflow-Rendite": "Free Cashflow je Aktie bei 5 % Zielrendite",
    "Gewinnwachstum": "Gewinn je Aktie × faires KGV aus dem Gewinnwachstum",
    "FFO-Multiplikator": "FFO je Aktie × 16, für REITs",
    "Substanzwert": "Buchwert je Aktie (NAV), für Banken und Versicherer",
}


def lade(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return json.load(f)


def main():
    werte = lade("data/kennzahlen.json")["werte"]
    ziel = os.path.join(ROOT, "data", "fair-value")
    os.makedirs(ziel, exist_ok=True)
    gebaut, uebersprungen = 0, 0
    for sym, w in werte.items():
        kurs_usd, kurs_eur = w.get("kurs_usd"), w.get("kurs_eur")
        pfad = os.path.join(ROOT, "data", "firma-kurse", f"{sym}.json")
        modelle = w.get("modellwert_modelle") or []
        if not (kurs_usd and modelle):
            uebersprungen += 1
            continue
        kurse = lade(f"data/firma-kurse/{sym}.json").get("kurse", []) if os.path.exists(pfad) else []
        verlauf = []
        if len(kurse) >= 10 and kurs_eur:
            fx = kurs_usd / kurs_eur
            ende = dt.date.fromisoformat(kurse[-1][0])
            ab = (ende - dt.timedelta(days=TAGE)).isoformat()
            verlauf = [[d, round(v * fx, 2)] for d, v in kurse if d >= ab and v]
        out = {
            "sym": sym,
            "name": w.get("name", sym),
            "stand": w.get("datum"),
            "waehrung": "USD",
            "kurs": round(kurs_usd, 2),
            "modelle": [{"name": n, "wert": v, "erklaerung": ERKL.get(n, t)} for n, v, t in modelle],
            "verlauf": verlauf,
            "hinweis": "Modelle ohne Gewähr, keine Kursprognose. Kursdaten (aggregiert).",
        }
        with open(os.path.join(ziel, f"{sym}.json"), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        gebaut += 1
    print(f"gebaut: {gebaut}, übersprungen: {uebersprungen}")


if __name__ == "__main__":
    main()
