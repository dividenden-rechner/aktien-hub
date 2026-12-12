"""Baut data/asien/firma/_index.json aus allen Firmendateien im Ordner neu: {Kürzel: [Name, ISIN, Land, Geschäftsjahr]}.

Läuft in den Asien-Bots nach dem Rebase, damit ein Bot-Lauf, der vor einem Daten-Merge (z. B. Australien, Singapur)
gestartet ist, dessen Einträge nicht wieder aus dem Index wirft.
Aufruf: python3 tools/asien_index.py
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "asien", "firma")


def bauen():
    index = {}
    for dn in sorted(os.listdir(OUT)):
        if not dn.endswith(".json") or dn.startswith("_"):
            continue
        try:
            x = json.load(open(os.path.join(OUT, dn), encoding="utf-8"))
        except Exception:
            continue
        if isinstance(x, dict) and isinstance(x.get("k"), dict):
            index[dn[:-5]] = [x.get("n"), x.get("isin"), x.get("land"), x.get("gj")]
    p = os.path.join(OUT, "_index.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Asien-Index: {len(index)} Firmen")


if __name__ == "__main__":
    bauen()
