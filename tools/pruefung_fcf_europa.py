#!/usr/bin/env python3
"""Prueflauf Norwegen: ALLE Zahlen (ohne Segmente) des letzten Geschaeftsjahrs aus dem Originalbericht, einzeln und mit Wiederholung.
Nur lesend. Ausgabe data/pruefung/norwegen-roh.json {kuerzel: {"ende","url","groesse_mb","sek","posten":{konzept:[wert,einheit]}}}"""
import glob, json, os, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import esef_fundamentals as ef
W = json.load(open("data/kennzahlen.json"))["werte"]
NO = [t for t in W if W[t].get("land") == "NO"]
sp = json.load(open("data/esef/speicher.json")); lei = {t: v[0] for t, v in sp["lei"].items() if v and t in NO}
for t in NO:
    p = f"data/esef/firma/{t}.json"
    if t not in lei and os.path.exists(p): lei[t] = json.load(open(p)).get("lei")
START = time.time(); out = {}
os.makedirs("data/pruefung", exist_ok=True)
def sichern(): json.dump(out, open("data/pruefung/norwegen-roh.json", "w"), ensure_ascii=False, separators=(",", ":"), sort_keys=True)
offen = [t for t in NO if lei.get(t)]
print(len(NO), "Firmen,", len(offen), "mit LEI", flush=True)
for runde in range(4):
    rest = []
    for t in offen:
        if time.time() - START > 1500: rest.append(t); continue
        a0 = time.time()
        try:
            b = ef.berichte(lei[t])[-1]; url = b["json_url"]; ende = b["period_end"]
            roh = urllib.request.urlopen(urllib.request.Request(ef.BASIS + url, headers=ef.UA), timeout=90).read(); j = json.loads(roh)
        except Exception as e:
            print(runde, t, str(e)[:80], flush=True); rest.append(t); out.setdefault(t, {})["fehler"] = str(e)[:100]; time.sleep(4); continue
        po = {}
        for f in (j.get("facts") or {}).values():
            d = f.get("dimensions", {})
            if set(d) - {"concept", "entity", "period", "unit", "language"} or not d.get("unit"): continue
            try: a, e = ef.periode(d["period"]); v = float(f["value"])
            except Exception: continue
            if e.isoformat() != ende or (a is not None and not 330 <= (e - a).days <= 380): continue
            po[d["concept"] + ("" if a else "@Stichtag")] = [v, d["unit"].split(":")[-1]]
        out[t] = {"ende": ende, "url": url, "groesse_mb": round(len(roh) / 1e6, 1), "sek": round(time.time() - a0), "posten": po}
        print(runde, t, ende, len(po), out[t]["groesse_mb"], "MB", out[t]["sek"], "s", flush=True); sichern(); time.sleep(1.5)
    offen = rest
    if not offen: break
    time.sleep(20)
sichern(); print("fehlend:", offen)
