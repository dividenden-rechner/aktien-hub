"""Test: kommen Kurs und Dividenden fuer grosse Hongkong-Werte ueber den Yahoo-Chart-Endpunkt an?
Schreibt nur data/hk-probe.json, aendert sonst nichts."""
import json, time, urllib.parse, urllib.request
from datetime import datetime, timezone

TICKER = {"1398.HK": "ICBC", "0939.HK": "China Construction Bank", "3988.HK": "Bank of China",
          "1288.HK": "Agricultural Bank of China", "2318.HK": "Ping An Insurance", "0941.HK": "China Mobile",
          "0700.HK": "Tencent", "0883.HK": "CNOOC", "2628.HK": "China Life", "1088.HK": "China Shenhua",
          "0388.HK": "HKEX", "0005.HK": "HSBC Holdings", "0002.HK": "CLP Holdings", "0011.HK": "Hang Seng Bank",
          "0857.HK": "PetroChina", "0386.HK": "Sinopec"}
import os, urllib.error
KEY = os.environ.get("FMP_API_KEY", "")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:200]
    except Exception as e:
        return 0, str(e)[:200]


def fmp(pfad, **p):
    p["apikey"] = KEY
    st, body = get("https://financialmodelingprep.com/stable/" + pfad + "?" + urllib.parse.urlencode(p))
    try:
        return st, json.loads(body)
    except Exception:
        return st, body[:200]


out = {}
for t, name in TICKER.items():
    e = {"name": name}
    st, q = fmp("quote", symbol=t)
    e["fmp_quote"] = {"status": st, "daten": (q[0] if isinstance(q, list) and q else q)}
    st, d = fmp("dividends", symbol=t)
    if isinstance(d, list):
        je = {}
        for x in d:
            j = str(x.get("date", ""))[:4]; je[j] = round(je.get(j, 0) + (x.get("adjDividend") or x.get("dividend") or 0), 4)
        e["fmp_dividenden"] = {"status": st, "anzahl": len(d), "je_jahr": dict(sorted(je.items()))}
    else:
        e["fmp_dividenden"] = {"status": st, "daten": d}
    st, k = get("https://stooq.com/q/l/?s=" + t.lower().lstrip("0") .replace(".hk", ".hk") + "&f=sd2t2ohlcv&h&e=csv")
    e["stooq"] = {"status": st, "daten": k[:200]}
    out[t] = e
    time.sleep(1)
json.dump({"stand": datetime.now(timezone.utc).isoformat(), "ergebnis": out}, open("data/hk-probe.json", "w"),
          ensure_ascii=False, indent=1)
ok = sum(1 for v in out.values() if isinstance(v["fmp_quote"]["daten"], dict))
print(ok, "von", len(out), "mit FMP-Kurs")
