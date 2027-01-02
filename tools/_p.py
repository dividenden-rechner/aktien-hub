import json,urllib.request,time,datetime
def q(b):
    return json.loads(urllib.request.urlopen(urllib.request.Request("https://api.hyperliquid.xyz/info",data=json.dumps(b).encode(),headers={"Content-Type":"application/json"}),timeout=20).read())
dx=[d["name"] for d in q({"type":"perpDexs"}) if d];print("HL dexs",dx)
for d in dx:
    try:
        m,c=q({"type":"metaAndAssetCtxs","dex":d})
        for u,x in zip(m["universe"],c):
            if any(k in u["name"].upper() for k in ("OIL","BRENT","WTI",":CL","GOLD","NATGAS")): print("HL",u["name"],u.get("isDelisted"),{k:x.get(k) for k in("markPx","oraclePx","midPx","prevDayPx","dayNtlVlm","openInterest")})
    except Exception as e: print("HL",d,str(e)[:80])
now=int(time.time()*1000)
for c in("xyz:BRENTOIL","xyz:CL"):
    try:
        for k in q({"type":"candleSnapshot","req":{"coin":c,"interval":"1d","startTime":now-9*864e5,"endTime":now}}): print("HL",c,datetime.datetime.utcfromtimestamp(k["t"]/1000).date(),k["o"],k["c"],k["v"])
    except Exception as e: print("HL",c,str(e)[:80])
