#!/usr/bin/env python3
"""Probe: Rohstoff- und Strom/Gas-Kurse ueber FMP (stable API). Ergebnis: data/fmp-rohstoffe-test.json"""
import os, json, urllib.request, urllib.parse
KEY = os.environ.get("FMP_API_KEY", "").strip()
B = "https://financialmodelingprep.com/stable/"
syms = ["BZUSD", "CLUSD", "NGUSD", "HOUSD", "RBUSD", "TTFUSD", "TTF", "BZ=F", "CL=F", "NG=F", "TTF=F"]
out = {}
def get(path, **q):
    q["apikey"] = KEY
    try:
        with urllib.request.urlopen(urllib.request.Request(B + path + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "aktien-hub-bot"}), timeout=40) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as ex:
        return {"fehler": str(ex)[:200]}
for s in syms:
    out["quote_" + s] = get("quote", symbol=s)
out["liste"] = get("commodities-list")
os.makedirs("data", exist_ok=True)
json.dump(out, open("data/fmp-rohstoffe-test.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k, v in out.items():
    print(k, str(v)[:230])
