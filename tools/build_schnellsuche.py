"""Suchindex für den Schnellrechner auf der Startseite (assets/schnellsuche.json).

Jede Firma mit Slug (data/firmen-slugs.json) und Kennzahlen bekommt einen Eintrag: Name, Slug der Firmenseite,
Dividendenrendite (%) und Dividendenwachstum über 5 Jahre (%) aus data/kennzahlen.json.
Fehlt ein Wert, bleibt er leer, und der Rechner zeigt dann einen Hinweis statt einer Zahl.
Wird vom Dividenden-Build aufgerufen, damit der Index bei jedem Datenlauf aktuell ist.
"""
import datetime
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _lade(pfad):
    with open(os.path.join(ROOT, pfad), encoding="utf-8") as f:
        return json.load(f)


def _zahl(x):
    return round(float(x), 2) if isinstance(x, (int, float)) else None


def _eintrag(sym, name, slug, kz):
    return {
        "s": sym,
        "n": name or sym,
        "u": slug,
        "r": _zahl(kz.get("rendite")),
        "g": _zahl(kz.get("div_wachstum_5j")),
        "l": kz.get("land") or None,
        "g1": _zahl(kz.get("div_wachstum_1j")),
        "g10": _zahl(kz.get("div_wachstum_10j")),
        "k": _zahl(kz.get("kurs_eur")),
    }


def schreiben(firmen=None):
    """firmen: Liste aus build_firmenseiten.lade_firmen nach vergeben() (mit slug). Ohne Liste nur die Slug-Datei.
    Nur Firmen, deren Firmenseite im Repo liegt, damit keine Treffer ins Leere führen."""
    werte = _lade("data/kennzahlen.json").get("werte", {})
    eintraege = {}
    for f in firmen or []:
        if f.get("skip") or not f.get("slug"):
            continue
        eintraege[f["sym"]] = _eintrag(f["sym"], f.get("name"), f["slug"], f.get("v") or {})
    belegt = {e["u"] for e in eintraege.values()}   # gleicher Slug = gleiche Firmenseite, z. B. verworfener ADR
    for sym, slug in _lade("data/firmen-slugs.json").items():
        if sym in eintraege or not slug or sym not in werte or slug in belegt:
            continue
        if not os.path.isdir(os.path.join(ROOT, "aktien-hub", slug)):
            continue
        eintraege[sym] = _eintrag(sym, werte[sym].get("name"), slug, werte[sym])
    eintraege = sorted(eintraege.values(), key=lambda e: e["n"].lower())
    ausgabe = {"stand": datetime.date.today().isoformat(), "firmen": eintraege}
    pfad = os.path.join(ROOT, "assets", "schnellsuche.json")
    with open(pfad, "w", encoding="utf-8") as f:
        json.dump(ausgabe, f, ensure_ascii=False, separators=(",", ":"))
    return len(eintraege)


if __name__ == "__main__":
    print(schreiben(), "Firmen im Suchindex")
