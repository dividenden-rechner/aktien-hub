import json,os,urllib.request,urllib.parse,re,io,zipfile,datetime
K=os.environ.get("FMP_API_KEY","");F=os.environ.get("FRED_API_KEY","")
def g(u,b=False,h=None,t=30):
    r=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) Chrome/130","Accept":"*/*",**(h or {})}),timeout=t).read()
    return r if b else r.decode("utf-8","replace")
def p(n,f):
    try: print("BP",n,str(f())[:420].replace("\n"," ¶ "))
    except Exception as e: print("BP",n,"FEHLER",str(e).replace(K or "#","***").replace(F or "#","***")[:120])
for s in "^DJI ^RUT ^VIX ^GDAXI ^FCHI ^N225 ^HSI ^KS11 ^STOXX50E XIN9.FGI EURUSD".split():
    def q(s=s):
        x=json.loads(g("https://financialmodelingprep.com/stable/quote?"+urllib.parse.urlencode({"symbol":s,"apikey":K})))[0]
        return x["price"],x.get("changePercentage"),datetime.datetime.utcfromtimestamp(x["timestamp"])
    p("FMP "+s,q)
p("FMP treasury",lambda:g("https://financialmodelingprep.com/stable/treasury-rates?apikey="+K)[:400])
p("UST",lambda:re.findall(r"<d:(NEW_DATE|BC_1YEAR|BC_2YEAR|BC_10YEAR|BC_20YEAR|BC_30YEAR)[^>]*>([^<]+)",g("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value_month=202612"))[-12:])
p("MOF Japan",lambda:g("https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/jgbcme.csv")[-400:])
for m in ("01","05","10","20","30"):
    p("Buba DE "+m,lambda m=m:g(f"https://api.statistiken.bundesbank.de/rest/data/BBSIS/D.I.ZST.ZI.EUR.S1311.B.A604.R{m}XX.R.A.A._Z._Z.A?format=csv&lang=de&lastNObservations=2")[-130:])
p("Buba DE10 alt",lambda:g("https://api.statistiken.bundesbank.de/rest/data/BBSSY/D.REN.EUR.A630.000000WT1010.A?format=csv&lang=de&lastNObservations=2")[-130:])
p("BoE",lambda:g("https://www.bankofengland.co.uk/boeapps/database/_iadb-fromshowcolumns.asp?csv.x=yes&Datefrom=20/Dec/2026&Dateto=now&SeriesCodes=IUDSNPY,IUDMNPY,IUDLNPY&CSVF=TN&UsingCodes=Y&VPD=Y&VFD=N")[-260:])
def boe():
    z=zipfile.ZipFile(io.BytesIO(g("https://www.bankofengland.co.uk/-/media/boe/files/statistics/yield-curves/latest-yield-curve-data.zip",True)));return z.namelist()
p("BoE Kurve",boe)
p("FR BdF",lambda:g("https://www.banque-france.fr/en/statistics/rates/tec-10")[:200])
p("FR AFT",lambda:re.findall(r"(?:OAT|BTF|TEC)[^<]{0,60}",g("https://www.aft.gouv.fr/en"))[:12])
p("FR BdF Indikativ",lambda:re.sub(r"<[^>]+>"," ",g("https://www.banque-france.fr/en/monetary-strategy/markets/reference-rates-bonds"))[:300])
p("ECB FR",lambda:g("https://data-api.ecb.europa.eu/service/data/IRS/M.FR.L.L40.CI.0000.EUR.N.Z?format=csvdata&detail=dataonly&lastNObservations=2")[-120:])
p("MAS",lambda:g("https://eservices.mas.gov.sg/statistics/fdanet/BenchmarkPricesAndYields.aspx")[:200])
for s in "DJIA VIXCLS NIKKEI225 DGS1 DGS20".split():
    p("FRED "+s,lambda s=s:[(x["date"],x["value"]) for x in json.loads(g("https://api.stlouisfed.org/fred/series/observations?"+urllib.parse.urlencode(dict(series_id=s,api_key=F,file_type="json",sort_order="desc",limit=3))))["observations"]])
def hl(b): return json.loads(urllib.request.urlopen(urllib.request.Request("https://api.hyperliquid.xyz/info",data=json.dumps(b).encode(),headers={"Content-Type":"application/json"}),timeout=20).read())
def alle():
    o=[]
    for d in ("xyz","vntl","km","cash","mkts","io","para","abcd"):
        m,c=hl({"type":"metaAndAssetCtxs","dex":d})
        for u,x in zip(m["universe"],c):
            if re.search(r"DAX|DE40|GER|DJI|DOW|US30|RUS|RTY|US2000|IWM|VIX|HSI|HK50|CN50|A50|CAC|FR40|KR200|JP225|EUR$|STOXX|EU50|BUND|US10|TLT",u["name"].split(":")[1]) and not u.get("isDelisted"): o.append((u["name"],x["markPx"],round(float(x["dayNtlVlm"])/1e6,2)))
    return o
p("HL",alle)
