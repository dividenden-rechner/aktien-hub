#!/usr/bin/env python3
"""Probe: welche Rohstoff-Tageskurse sind von GitHub aus erreichbar?"""
import urllib.request, urllib.error, time
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
tests = [
 ("yahoo q1 5y", "https://query1.finance.yahoo.com/v8/finance/chart/CC=F?range=5y&interval=1d"),
 ("yahoo q2 1y", "https://query2.finance.yahoo.com/v8/finance/chart/CC=F?range=1y&interval=1d"),
 ("yahoo q1 5d", "https://query1.finance.yahoo.com/v8/finance/chart/CC=F?range=5d&interval=1d"),
 ("stooq kakao", "https://stooq.com/q/d/l/?s=cc.f&i=d"),
 ("stooq kaffee", "https://stooq.com/q/d/l/?s=kc.f&i=d"),
 ("stooq gold", "https://stooq.com/q/d/l/?s=gc.f&i=d"),
 ("stooq kupfer", "https://stooq.com/q/d/l/?s=hg.f&i=d"),
 ("stooq kakao https2", "https://stooq.pl/q/d/l/?s=cc.f&i=d"),
]
for n, u in tests:
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=40) as r:
            b = r.read().decode("utf-8", "replace")
        print("OK  ", n, len(b), b[:160].replace("\n", " | "))
    except urllib.error.HTTPError as e:
        print("FEHL", n, e.code)
    except Exception as e:
        print("FEHL", n, str(e)[:100])
    time.sleep(3)
