#!/usr/bin/env python3
"""Prueflauf: Zahlungsstroeme (Investitionen, Leasing, Dividenden, Zinsen) aus dem jeweils letzten ESEF-Bericht je Firma, ungefiltert.
Nur lesend. Ausgabe data/pruefung/fcf-europa-roh.json {kuerzel: {"ende","url","w","posten":{konzept: wert}}}"""
import concurrent.futures as cf, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import esef_fundamentals as ef
MUSTER = re.compile(r"Purchas|Acqui|Payment|Invest|Addition|Capital(Exp|ised|ized)|Lease|Vessel|MultiClient|Develop|CashFlow|Dividend|InterestPaid|Expenditure|Proceeds", re.I)
sp = json.load(open("data/esef/speicher.json"))
letzte = {}
def merke(t, url, ende):
    if t not in letzte or ende > letzte[t][1]: letzte[t] = (url, ende)
lei_t = {}
for t, v in sp["lei"].items():
    if v: lei_t.setdefault(v[0], []).append(t)
for u, b in sp["berichte"].items():
    for t in lei_t.get(b["lei"], []): merke(t, u, b["ende"])
idx = {}
for p in glob.glob("data/esef/firma/*.json"):
    if os.path.basename(p).startswith("_"): continue
    d = json.load(open(p))
    if d.get("lei"): idx.setdefault(d["lei"], []).append(os.path.basename(p)[:-5])
for lei, ts in idx.items():
    q = f"data/esef/universum/{lei}.json"
    if os.path.exists(q):
        for u, b in json.load(open(q))["berichte"].items():
            for t in ts: merke(t, u, b["ende"])
print(len(letzte), "Firmen")
def eins(x):
    t, (url, ende) = x
    try: j = ef.get(ef.BASIS + url)
    except Exception as e: return t, {"fehler": str(e)[:100], "url": url}
    po = {}; w = {}
    for f in (j.get("facts") or {}).values():
        d = f.get("dimensions", {})
        if set(d) - {"concept", "entity", "period", "unit", "language"} or not str(d.get("unit", "")).startswith("iso4217:") or "/" in d["unit"]: continue
        try: a, e = ef.periode(d["period"]); v = float(f["value"])
        except Exception: continue
        if a is None or not 330 <= (e - a).days <= 380 or e.isoformat() != ende: continue
        n = d["concept"]
        if MUSTER.search(n): po[n] = v; w[d["unit"][8:]] = w.get(d["unit"][8:], 0) + 1
    return t, {"ende": ende, "url": url, "w": max(w, key=w.get) if w else None, "posten": po}
with cf.ThreadPoolExecutor(6) as ex: out = dict(ex.map(eins, letzte.items()))
os.makedirs("data/pruefung", exist_ok=True)
json.dump(out, open("data/pruefung/fcf-europa-roh.json", "w"), ensure_ascii=False, separators=(",", ":"), sort_keys=True)
print(len(out), "gelesen,", sum("fehler" in v for v in out.values()), "Fehler")
