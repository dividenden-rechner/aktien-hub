#!/usr/bin/env python3
"""Staging-Import der Muse-Datenpakete (data/import/paket-NN.json) mit Plausibilitaetspruefung.
Aufruf: python3 tools/import_paket.py <finanzdaten.csv> <unternehmen.csv> <NN>
Schreibt NICHTS in die Live-Daten, nur data/import/paket-NN.json und paket-NN-bericht.md."""
import csv, json, sys, os, re
from collections import defaultdict

def num(s):
    s = (s or "").strip()
    if not s: return None
    try: return float(s.replace(",", "."))
    except ValueError: return None

def pruefen(r):
    f = []
    g = lambda k: num(r.get(k))
    ko, eps, ak = g("Konzernergebnis"), g("EPS"), g("Aktien_Mio")
    if None not in (ko, eps, ak) and ak and abs(ko) > 1:
        calc = eps * ak
        if abs(calc - ko) > 0.08 * abs(ko) + 2: f.append(f"EPS x Aktien = {calc:.1f} vs. Ergebnis {ko:.1f}")
    dv, sd, au = g("Dividende_je_Aktie"), g("Sonderdividende"), g("Ausschüttung_gesamt")
    if au is not None and ak and (dv is not None or sd is not None):
        calc = ((dv or 0) + (sd or 0)) * ak
        if abs(calc - au) > 0.08 * max(calc, au) + 1: f.append(f"Dividende x Aktien = {calc:.1f} vs. Ausschuettung {au:.1f}")
    ocf, cx = g("Operativer_Cashflow"), g("Capex"); fcf = g("Freier_Cashflow_berechnet") if "Freier_Cashflow_berechnet" in r else g("Freier_Cashflow")
    if None not in (ocf, cx, fcf) and abs((ocf - cx) - fcf) > (0.15 if "Freier_Cashflow_berechnet" in r else 1.5) and "ausgewiesen" not in (r.get("Hinweis","").lower()):
        f.append(f"{'' if 'Freier_Cashflow_berechnet' in r else 'Hinweis: '} OCF-Capex = {ocf-cx:.1f}, FCF {fcf:.1f} (Unternehmensdefinition)")
    fs, lm, nv = g("Finanzschulden"), g("Liquide_Mittel"), g("Nettoverschuldung")
    if None not in (fs, lm, nv) and abs((fs - lm) - nv) > 1.5 and "leasing" not in r.get("Hinweis","").lower():
        f.append(f"Finanzschulden-Liquide = {fs-lm:.1f} vs. Netto {nv:.1f}")
    if dv is not None and eps is not None and eps > 0 and dv > 1.5 * eps and not sd:
        f.append(f"Dividende {dv} > 1,5 x EPS {eps}")
    if not r.get("Quelle","").strip(): f.append("Quelle fehlt")
    if re.search(r"companiesmarketcap|finanzen\.|boersennews|stockanalysis|ariva|marketscreener", r.get("Quelle",""), re.I): f.append("Hinweis Quelle: Datenportal" + (" (Spiegel-PDF des Geschaeftsberichts)" if re.search(r"annual-reports|\\.pdf", r.get("Quelle",""), re.I) else ""))
    return f

def main():
    fin, unt, nn = sys.argv[1:4]
    raw = list(csv.reader(open(fin, encoding="utf-8-sig"), delimiter=";"))
    ALIAS = {"Aktien_Umlauf_Mio": "Aktien_Mio", "Eigenkapital_Aktionäre": "Eigenkapital", "Nettoverschuldung_ohne_Leasing": "Nettoverschuldung",
             "Konzernergebnis_Aktionäre": "Konzernergebnis", "EPS_unverwässert": "EPS", "Finanzschulden_ohne_Leasing": "Finanzschulden",
             "Freier_Cashflow_ausgewiesen": "Freier_Cashflow", "Sonderdividende_je_Aktie": "Sonderdividende"}   # Paket 4 Spaltennamen
    H = [ALIAS.get(h, h) for h in raw[0]]; rows = []; repariert = []
    for v in raw[1:]:
        if not v: continue
        iN, iE, iA = H.index("Nettoverschuldung"), H.index("Eigenkapital"), H.index("Aktien_Mio")
        # Bekannter Fehler: Nettoverschuldung doppelt, Sonderdividende fehlt -> Spalten ab Eigenkapital verrutscht
        if len(v) == len(H) and v[iN] and v[iN] == v[iE] and (num(v[iA]) or 0) > 1000:
            del v[iE]; v.insert(H.index("Sonderdividende"), "")
            repariert.append(f"{v[0]} {v[2]}")
        rows.append(dict(zip(H, v)))
    firms = list(csv.DictReader(open(unt, encoding="utf-8-sig"), delimiter=";"))
    out = {"repariert": repariert, "paket": nn, "firmen": firms, "zeilen": []}
    probs = defaultdict(list); jahre = defaultdict(list)
    seen = set()
    for r in rows:
        key = (r["ISIN"], r["Geschäftsjahr"])
        if key in seen: probs[r["Unternehmen"]].append(f"{r['Geschäftsjahr']}: doppelte Zeile")
        seen.add(key)
        f = pruefen(r); r["_pruefung"] = f
        for x in f: probs[r["Unternehmen"]].append(f"{r['Geschäftsjahr']}: {x}")
        jahre[r["Unternehmen"]].append(r["Geschäftsjahr"])
        out["zeilen"].append(r)
    os.makedirs("data/import", exist_ok=True)
    json.dump(out, open(f"data/import/paket-{nn}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    L = [f"# Paket {nn}: Importbericht", f"{len(rows)} Zeilen, {len(firms)} Firmen, {sum(1 for v in probs.values() for x in v if 'Hinweis' not in x)} Auffaelligkeiten (ohne Hinweise), repariert: {', '.join(repariert) or 'nichts'}\n"]
    for f in firms:
        n = f["Unternehmen"]; L.append(f"## {n} ({', '.join(sorted(jahre[n])) or 'keine Zeilen'})")
        L += [f"- {p}" for p in probs[n]] or ["- keine Auffaelligkeiten"]
    open(f"data/import/paket-{nn}-bericht.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))
main()
