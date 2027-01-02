import json,os,urllib.request,urllib.parse
K=os.environ["FRED_API_KEY"]
def g(u):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0","Accept":"application/json"}),timeout=25).read())
for s in "ECBDFR DGS10 IRLTLT01DEM156N CP0000EZ19M086NEST CP0000DEM086NEST LRHUTTTTEZM156S LRHUTTTTDEM156S".split():
    try:
        o=[x for x in g("https://api.stlouisfed.org/fred/series/observations?"+urllib.parse.urlencode(dict(series_id=s,api_key=K,file_type="json",sort_order="desc",limit=5)))["observations"] if x["value"]!="."][:2];print("FRED",s,[(x["date"],x["value"]) for x in o])
    except Exception as e: print("FRED",s,str(e).replace(K,"***")[:80])
B="https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
for q in ["prc_hicp_manr?coicop=CP00&geo=EA&geo=DE","prc_hicp_minr?unit=RCH_A&coicop18=TOTAL&geo=EA&geo=DE","prc_hicp_minr?unit=RCH_A&coicop18=CP00&geo=EA&geo=DE","une_rt_m?s_adj=SA&age=TOTAL&unit=PC_ACT&sex=T&geo=EA21&geo=EA20&geo=DE"]:
    try:
        d=g(B+q+"&format=JSON&lang=EN&lastTimePeriod=3");print("ES",q[:40],d["id"],d["size"],list(d["dimension"]["time"]["category"]["index"]),list(d["dimension"]["geo"]["category"]["index"]),d["value"])
    except Exception as e: print("ES",q[:40],str(e)[:90])
for k in ["FM/D.U2.EUR.4F.KR.DFR.LEV","ICP/M.U2.N.000000.4.ANR","HICP/M.U2.N.000000.4D0.ANR","ICP/M.DE.N.000000.4.ANR","YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_10Y"]:
    try:
        r=urllib.request.urlopen(urllib.request.Request("https://data-api.ecb.europa.eu/service/data/"+k+"?format=csvdata&detail=dataonly&lastNObservations=2",headers={"User-Agent":"Mozilla/5.0"}),timeout=25).read().decode();print("ECB",k,[l[-40:] for l in r.strip().split("\n")[1:]])
    except Exception as e: print("ECB",k,str(e)[:80])
