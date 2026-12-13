"""Dividende je Aktie in die Berichtswaehrung umrechnen, wenn die Firma die Dividende in einer anderen Waehrung festlegt.

Beispiel: China Mobile berichtet in Renminbi (CNY), legt die Dividende aber in Hongkong-Dollar fest (2025: 5,27 HKD).
Im Datenpaket steht der HKD-Betrag in der CNY-Reihe; Rendite und Ausschuettungsquote waeren dann zu hoch.
Umrechnung je Geschaeftsjahr mit dem EZB-Referenzkurs am Bilanzstichtag (data/wechselkurse-historie.json,
davor feste Jahresendkurse). Die Datei bekommt den Vermerk "dividende_umgerechnet"; ein zweiter Lauf aendert nichts.
"""
import json
import os
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Firma -> Waehrung, in der die Dividende festgelegt wird (Berichtswaehrung steht in "w" der Firmendatei)
FESTGELEGT = {
    "0941.HK": "HKD",   # China Mobile
    "0883.HK": "HKD",   # CNOOC
    "0700.HK": "HKD",   # Tencent
    "9988.HK": "USD",   # Alibaba (je Stammaktie, 1 ADS = 8 Aktien)
    "9999.HK": "USD",   # NetEase (je Stammaktie, 1 ADS = 5 Aktien)
}
# CNY je Einheit zum Jahresende, fuer Jahre vor der EZB-Historie
FEST = {"HKD": {2015: 0.837, 2016: 0.894, 2017: 0.836, 2018: 0.877},
        "USD": {2015: 6.49, 2016: 6.94, 2017: 6.51, 2018: 6.88}}


def main():
    ecb = json.load(open(os.path.join(ROOT, "data", "wechselkurse-historie.json"), encoding="utf-8"))["kurse"]

    def je_eur(w, tag):
        if w == "EUR":
            return 1.0
        reihe = ecb.get(w) or {}
        t = date.fromisoformat(tag)
        for i in range(10):
            k = (t - timedelta(days=i)).isoformat()
            if k in reihe:
                return reihe[k]
        return None

    for sym, von in FESTGELEGT.items():
        pfad = os.path.join(ROOT, "data", "asien", "firma", sym + ".json")
        if not os.path.exists(pfad):
            continue
        roh = open(pfad, encoding="utf-8").read()
        einzug = 1 if roh.startswith("{\n \"") else 2   # Einrueckung der Datei beibehalten
        d = json.loads(roh)
        nach = d.get("w")
        if d.get("dividende_umgerechnet") or not nach or nach == von:
            continue
        kurse = {}
        for feld in ("dividende_je_aktie", "dividende_sonder_je_aktie"):
            neu = []
            for tag, v in d["k"].get(feld) or []:
                a, b = je_eur(von, tag), je_eur(nach, tag)
                r = b / a if a and b else FEST.get(von, {}).get(int(tag[:4]))
                if r is None:
                    raise SystemExit(f"{sym}: kein Kurs {von}->{nach} fuer {tag}")
                kurse[tag] = round(r, 4)
                neu.append([tag, round(v * r, 4) if v else v])
            if neu:
                d["k"][feld] = neu
        d["dividende_umgerechnet"] = {"von": von, "nach": nach, "kurs_je_jahr": dict(sorted(kurse.items())),
                                      "hinweis": f"Dividende in {von} festgelegt, umgerechnet mit EZB-Referenzkurs am Bilanzstichtag"}
        json.dump(d, open(pfad, "w", encoding="utf-8"), ensure_ascii=False, indent=einzug)
        print(sym, von, "->", nach, d["k"]["dividende_je_aktie"][-3:])


if __name__ == "__main__":
    main()
