#!/usr/bin/env python3
"""Europäische Firmen aus data/kennzahlen.json, die noch keine eigene Seite haben, für die Seitenbauer vormerken.

- Hat dieselbe ISIN schon eine Seite (z. B. TTE als ADR, TotalEnergies als TTE.PA) oder steht die ISIN auf der Seite
  mit dem passenden Namen, bekommt das Kürzel nur einen Verweis in data/firmen-slugs.json (keine doppelte Seite).
- Sonst: neuer Slug aus dem Firmennamen, Eintrag in data/firmen-lean.json (nur vorhandene Werte). Danach baut
  tools/build_firma_lean.py die schlanke Firmenseite und tools/build_dividende_alle.py die Dividendenseite
  (nur Dividendenzahler mit Rendite > 0).
Umsatz und Gewinn stehen in kennzahlen.json in US-Dollar; sie werden mit den EZB-Kursen in die Währung der
Dividende umgerechnet (ohne passenden EZB-Kurs bleiben sie weg).
Aufruf: python3 tools/europa_seiten_anlegen.py
"""
import json, os, sys, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_firmenseiten import sauber, slugify  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EUROPA = {"FR", "GB", "SE", "NL", "ES", "IT", "NO", "BE", "DK", "FI", "AT", "PL", "GR", "PT", "LU", "IE", "DE", "CH", "JE",
          "SI", "GG", "IM", "CY", "HU", "RO", "CZ", "HR", "LT", "EE", "LV", "BG", "SK", "MT", "IS"}


def lade(p, leer=None):
    try:
        with open(os.path.join(ROOT, p), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return leer


def seite_hat_isin(slug, isin):
    p = os.path.join(ROOT, "aktien-hub", slug, "index.html")
    try:
        return bool(isin) and isin in open(p, encoding="utf-8").read()
    except OSError:
        return False


def main():
    werte = lade("data/kennzahlen.json")["werte"]
    slugs = lade("data/firmen-slugs.json", {})
    lean = lade("data/firmen-lean.json", {"firmen": []})
    je_eur = (lade("data/wechselkurse-ezb.json", {}) or {}).get("je_eur", {})
    usd = je_eur.get("USD")
    vorhanden = {d for d in os.listdir(os.path.join(ROOT, "aktien-hub")) if os.path.isdir(os.path.join(ROOT, "aktien-hub", d))}
    belegt = vorhanden | set(slugs.values()) | {f["slug"] for f in lean["firmen"]}
    isin_slug = {}
    for t, v in werte.items():
        s = slugs.get(t)
        if s and v.get("isin") and s in vorhanden:
            isin_slug.setdefault(v["isin"], s)
    lean_sym = {f["sym"] for f in lean["firmen"]}
    esef = set((lade("data/esef/fundamentals.json", {}) or {}).get("firmen", {}))   # ESEF-Firmen außerhalb Europas (z. B. Jardine)
    esef |= set(lade("data/esef/firma/_index.json", {}) or {})                     # ESEF-Universum (z. B. Bermuda, Singapur)
    nachgetragen = 0
    for f in lean["firmen"]:   # schlanke Seiten, deren Kürzel in der Slug-Liste fehlt (dann fehlte auch die Dividendenseite)
        if f.get("slug") and not slugs.get(f["sym"]) and os.path.isdir(os.path.join(ROOT, "aktien-hub", f["slug"])):
            slugs[f["sym"]] = f["slug"]; nachgetragen += 1
    verweis, neu = 0, 0
    for t, v in sorted(werte.items()):
        if (v.get("land") not in EUROPA and t not in esef) or slugs.get(t) or t in lean_sym or not v.get("name"):
            continue
        isin = v.get("isin")
        name = sauber(v["name"])
        basis = slugify(unicodedata.normalize("NFKD", name.replace("ß", "ss").replace("ø", "o").replace("Ø", "O").replace("æ", "ae")
                                              .replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")).encode("ascii", "ignore").decode())
        if not basis:
            continue
        if isin in isin_slug:
            slugs[t] = isin_slug[isin]; verweis += 1
            continue
        if basis in vorhanden and seite_hat_isin(basis, isin):
            slugs[t] = basis; isin_slug[isin] = basis; verweis += 1
            continue
        slug = basis
        if slug in belegt:
            slug = f"{basis}-{t.split('.')[0].lower()}"[:70].strip("-")
        if slug in belegt:
            continue
        w = v.get("waehrung") or "EUR"
        kurs_w = 1.0 if w == "EUR" else je_eur.get(w)
        def umr(x):
            if x is None or not usd or not kurs_w:
                return None
            return round(x / usd * kurs_w)
        lean["firmen"].append({
            "sym": t, "name": name, "land": v.get("land"), "waehrung": w, "isin": isin, "sektor": v.get("sektor"),
            "kurs": bool(v.get("kurs_eur")), "div": v.get("dividende"), "rend": v.get("rendite"),
            "umsatz": umr(v.get("umsatz_usd")), "gewinn": umr(v.get("gewinn_usd")), "kgv": v.get("kgv"),
            "boerse": v.get("boerse"), "slug": slug, "quelle": "kennzahlen.json (ESEF/Deutsche Börse), automatisch"})
        slugs[t] = slug; belegt.add(slug); isin_slug[isin] = slug; neu += 1
    json.dump(lean, open(os.path.join(ROOT, "data", "firmen-lean.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(slugs, open(os.path.join(ROOT, "data", "firmen-slugs.json"), "w", encoding="utf-8"), ensure_ascii=False, sort_keys=True)
    print(f"Europa: {neu} neue Firmen vorgemerkt, {verweis} Kürzel auf bestehende Seiten verwiesen, "
          f"{nachgetragen} schlanke Seiten in der Slug-Liste nachgetragen")


if __name__ == "__main__":
    main()
