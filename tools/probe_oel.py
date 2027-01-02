import os,json,time,urllib.request,urllib.parse
K=os.environ["FMP_API_KEY"].strip()
def g(n,u,h=None,t=20):
    a=time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36",**(h or {})}),timeout=t) as r: b=r.read().decode("utf-8","replace")
        print("==",n,round(time.time()-a,1),len(b),b[:420].replace("\n"," | ").replace(K,"***"))
    except Exception as e: print("==",n,round(time.time()-a,1),"FEHLER",str(e)[:150].replace(K,"***"))
F="https://financialmodelingprep.com/stable/"
g("fmp quote",F+"quote?symbol=BZUSD&apikey="+K)
for p in("historical-price-eod/light","historical-price-eod/full"): g("fmp "+p,F+p+"?symbol=BZUSD&from=2026-12-15&apikey="+K)
g("fmp 2023",F+"historical-price-eod/light?symbol=BZUSD&from=2023-12-01&to=2023-12-20&apikey="+K)
for s in("CLUSD","NGUSD","GCUSD","SIUSD"): g("fmp hist "+s,F+"historical-price-eod/light?symbol="+s+"&from=2026-12-20&apikey="+K)
for h in("query1","query2"): g("yahoo "+h,f"https://{h}.finance.yahoo.com/v8/finance/chart/CL=F?range=1mo&interval=1d")
g("agsi",'https://agsi.gie.eu/api?country=DE&size=3',{"x-key":os.environ["AGSI_API_KEY"].strip()})
g("energy-charts","https://api.energy-charts.info/price?bzn=DE-LU&start=2026-12-30&end=2027-01-02",t=60)
g("smard","https://www.smard.de/app/chart_data/4067/DE/index_hour.json")
g("frankfurter","https://api.frankfurter.app/latest?from=USD&to=EUR")
g("elexon","https://data.elexon.co.uk/bmrs/api/v1/datasets/MID?from=2026-12-31T00:00Z&to=2027-01-01T23:59Z&format=json")
