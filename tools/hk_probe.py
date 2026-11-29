"""Test: kommen Kurs und Dividenden fuer grosse Hongkong-Werte ueber den Yahoo-Chart-Endpunkt an?
Schreibt nur data/hk-probe.json, aendert sonst nichts."""
import json, time, urllib.parse, urllib.request
from datetime import datetime, timezone

TICKER = {"1398.HK": "ICBC", "0939.HK": "China Construction Bank", "3988.HK": "Bank of China",
          "1288.HK": "Agricultural Bank of China", "2318.HK": "Ping An Insurance", "0941.HK": "China Mobile",
          "0700.HK": "Tencent", "0883.HK": "CNOOC", "2628.HK": "China Life", "1088.HK": "China Shenhua",
          "0388.HK": "HKEX", "0005.HK": "HSBC Holdings", "0002.HK": "CLP Holdings", "0011.HK": "Hang Seng Bank",
          "0857.HK": "PetroChina", "0386.HK": "Sinopec"}
BASE = "https://query1.finance.yahoo.com/v8/finance/chart/"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"


def hole(t):
    url = BASE + urllib.parse.quote(t) + "?range=6y&interval=1mo&events=div"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for v in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code != 429 or v == 3:
                raise
            time.sleep(5 * (v + 1))


out = {}
for t, name in TICKER.items():
    try:
        res = hole(t)["chart"]["result"][0]
        m = res["meta"]
        divs = (res.get("events") or {}).get("dividends") or {}
        je_jahr = {}
        for d in divs.values():
            j = datetime.fromtimestamp(d["date"], timezone.utc).year
            je_jahr[j] = round(je_jahr.get(j, 0) + d["amount"], 4)
        out[t] = {"name": name, "kurs": m.get("regularMarketPrice"), "waehrung": m.get("currency"),
                  "boerse": m.get("exchangeName"), "dividenden_je_jahr": dict(sorted(je_jahr.items())),
                  "anzahl_dividenden": len(divs)}
    except Exception as e:
        out[t] = {"name": name, "fehler": str(e)[:200]}
    time.sleep(1.5)
json.dump({"stand": datetime.now(timezone.utc).isoformat(), "ergebnis": out}, open("data/hk-probe.json", "w"),
          ensure_ascii=False, indent=1)
ok = sum(1 for v in out.values() if "kurs" in v)
print(ok, "von", len(out), "mit Kurs")
