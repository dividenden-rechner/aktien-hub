"""Trennt Sonderdividenden aus der Dividendenreihe der Firmendateien (Muse-Pakete: Australien, Singapur, Asien Top 50, Taiwan).

Beim Import der Muse-Pakete wurde die Sonderdividende in `dividende_je_aktie` hineingerechnet. Dadurch waren
Dividendenrendite und Dividendenwachstum überhöht (z. B. DBS 2025: 2,46 SGD regulär + 0,60 SGD Kapitalrückgabe
= 3,06 SGD, Wachstum +38 % statt +11 %). Regel seit 17.11.2026: Rendite nur auf die reguläre Dividende,
Sonderzahlungen getrennt.

Quelle: Staging-Dateien data/import/{australien,singapur}-paket-*.json (Spalten Dividende_je_Aktie und
Sonderdividende_je_Aktie je ISIN und Bilanzstichtag).
Ergebnis je Firmendatei: `dividende_je_aktie` = regulär, neue Reihe `dividende_sonder_je_aktie` (nur Jahre mit Sonderzahlung).
Aufruf: python3 tools/sonderdividenden_trennen.py
"""
import glob, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def zahl(x):
    try:
        return float(str(x).replace(",", "."))
    except (TypeError, ValueError):
        return None


def main():
    sonder = {}   # (ISIN, Stichtag) -> (regulär, sonder)
    for p in sorted(glob.glob(os.path.join(ROOT, "data", "import", "australien-paket-*.json"))
                    + glob.glob(os.path.join(ROOT, "data", "import", "singapur-paket-*.json"))
                    + glob.glob(os.path.join(ROOT, "data", "import", "asien-paket-*.json"))
                    + glob.glob(os.path.join(ROOT, "data", "import", "taiwan-paket-*.json"))):
        for z in json.load(open(p, encoding="utf-8"))["zeilen"]:
            s = zahl(z.get("Sonderdividende_je_Aktie"))
            if s:
                sonder[(z["ISIN"], z["Bilanzstichtag"][:10])] = (zahl(z.get("Dividende_je_Aktie")), s)
    geaendert = 0
    for p in sorted(glob.glob(os.path.join(ROOT, "data", "asien", "firma", "*.json"))):
        if os.path.basename(p).startswith("_"):
            continue
        f = json.load(open(p, encoding="utf-8"))
        if "dividende_sonder_je_aktie" in (f.get("k") or {}):
            continue   # schon getrennt
        k = f.get("k") or {}
        reihe = k.get("dividende_je_aktie") or []
        neu, sond = [], []
        for d, v in reihe:
            treffer = sonder.get((f.get("isin"), d[:10]))
            if treffer and v is not None:
                reg, s = treffer
                regulaer = reg if reg is not None else round(v - s, 6)
                if abs((regulaer + s) - v) < 0.011:   # nur trennen, wenn die Summe zur Reihe passt
                    neu.append([d, round(regulaer, 6)]); sond.append([d, s]); continue
            neu.append([d, v])
        if sond and neu != reihe:
            k["dividende_je_aktie"] = neu
            k["dividende_sonder_je_aktie"] = sond
            f["k"] = k
            with open(p, "w", encoding="utf-8") as fh:
                json.dump(f, fh, ensure_ascii=False, indent=2)
                fh.write("\n")
            geaendert += 1
            print(os.path.basename(p)[:-5], "Sonderdividende getrennt:", ", ".join(f"{d[:4]} {s}" for d, s in sond))
    print(f"{geaendert} Firmendateien angepasst")


if __name__ == "__main__":
    main()
