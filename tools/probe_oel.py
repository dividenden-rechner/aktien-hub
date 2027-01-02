import os,json,time,re,io,urllib.request,urllib.parse
def raw(u,h=None,t=60):
    with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36",**(h or {})}),timeout=t) as r: return r.read()
def v(n,f):
    a=time.time()
    try: print("==",n,round(time.time()-a,1),str(f())[:900],"|",round(time.time()-a,1),"s",flush=True)
    except Exception as e: print("==",n,round(time.time()-a,1),"FEHLER",str(e)[:150],flush=True)
def sm(f,reg):
    i=json.loads(raw(f"https://www.smard.de/app/chart_data/{f}/{reg}/index_hour.json",t=20))["timestamps"]
    s=json.loads(raw(f"https://www.smard.de/app/chart_data/{f}/{reg}/{f}_{reg}_hour_{i[-1]}.json",t=20))["series"]
    s=[x for x in s if x[1] is not None];return len(i),len(s),time.strftime("%Y-%m-%d %H",time.gmtime(s[-1][0]/1000)),s[-1][1]
for f,n in((4169,"DE"),(254,"FR"),(256,"NL"),(4997,"BE"),(4170,"AT"),(257,"PL"),(259,"CH"),(252,"DK1"),(255,"IT"),(258,"258"),(260,"260"),(4996,"Anr"),(4998,"NO2"),(253,"DK2"),(261,"261"),(262,"262")):
    v(f"smard {f} {n}",lambda:sm(f,"DE"))
k=os.environ["AGSI_API_KEY"].strip()
v("agsi de",lambda:raw("https://agsi.gie.eu/api?country=DE&from=2026-12-20&to=2027-01-02&size=30",{"x-key":k},80)[:500])
v("agsi uebersicht",lambda:raw("https://agsi.gie.eu/api?date=2026-12-31",{"x-key":k},80)[:700])
def oil():
    h=raw("https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en").decode("utf-8","replace")
    l=re.findall(r'href="([^"]+\.xlsx[^"]*)"',h);return [x[-130:] for x in l]
v("oil links",oil)
def hist():
    import openpyxl
    h=raw("https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en").decode("utf-8","replace")
    l=[x for x in re.findall(r'href="([^"]+\.xlsx[^"]*)"',h) if re.search("2005|istory",x)]
    u=l[0].replace("&amp;","&");u=u if u.startswith("http") else "https://energy.ec.europa.eu"+u
    wb=openpyxl.load_workbook(io.BytesIO(raw(u,t=120)),read_only=True,data_only=True)
    out=[wb.sheetnames]
    for n in wb.sheetnames[:2]:
        rows=list(wb[n].iter_rows(values_only=True))[:8];kopf=rows[0];ix=[i for i,c in enumerate(kopf) if c and str(c).startswith("DE")]
        out.append((n,len(kopf),[kopf[i] for i in ix][:10],[[str(r[0])[:12]]+[r[i] for i in ix][:10] for r in rows[1:6]]))
    return out
v("oil hist",hist)
