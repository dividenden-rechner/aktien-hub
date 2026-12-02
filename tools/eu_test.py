#!/usr/bin/env python3
"""Probe: welche europaeischen Energie-Datenquellen sind erreichbar und liefern aktuelle Werte? Ergebnis: data/eu-test.json"""
import os, json, re, time, datetime, urllib.request
UA = {"User-Agent": "Mozilla/5.0 aktien-hub-bot"}

def get(url, headers=None, timeout=40):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def probe(name, fn):
    e = {"name": name}
    try:
        e.update(fn()); e["ok"] = True
    except Exception as ex:
        e["ok"] = False; e["fehler"] = str(ex)[:300]
    return e

def smard(filter_id, titel):
    def f():
        idx = json.loads(get(f"https://www.smard.de/app/chart_data/{filter_id}/DE/index_hour.json"))
        ts = idx["timestamps"][-1]
        d = json.loads(get(f"https://www.smard.de/app/chart_data/{filter_id}/DE/{filter_id}_DE_hour_{ts}.json"))
        pts = [p for p in d["series"] if p[1] is not None]
        return {"letzte": [[datetime.datetime.utcfromtimestamp(p[0] / 1000).strftime("%Y-%m-%d %H:%M"), p[1]] for p in pts[-3:]], "anzahl": len(pts)}
    return probe(titel, f)

def agsi():
    key = os.environ.get("AGSI_API_KEY", "").strip()
    if not key:
        return {"name": "AGSI+ Gasspeicher EU", "ok": False, "fehler": "AGSI_API_KEY fehlt (kostenlos auf agsi.gie.eu)"}
    def f():
        d = json.loads(get("https://agsi.gie.eu/api?type=eu&size=5", {"x-key": key}))
        return {"letzte": d.get("data", [])[:3]}
    return probe("AGSI+ Gasspeicher EU", f)

def entsoe():
    key = os.environ.get("ENTSOE_TOKEN", "").strip()
    if not key:
        return {"name": "ENTSO-E Strompreise", "ok": False, "fehler": "ENTSOE_TOKEN fehlt (kostenlos auf transparency.entsoe.eu)"}
    def f():
        t = datetime.datetime.utcnow().replace(minute=0, second=0, microsecond=0)
        a, b = (t - datetime.timedelta(days=2)).strftime("%Y%m%d%H%M"), t.strftime("%Y%m%d%H%M")
        x = get(f"https://web-api.tp.entsoe.eu/api?securityToken={key}&documentType=A44&in_Domain=10Y1001A1001A82H&out_Domain=10Y1001A1001A82H&periodStart={a}&periodEnd={b}").decode()
        return {"preise": re.findall(r"<price.amount>([\d.]+)</price.amount>", x)[:5], "laenge": len(x)}
    return probe("ENTSO-E Strompreise Deutschland", f)

def oilbulletin():
    def f():
        h = get("https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en").decode("utf-8", "replace")
        links = sorted(set(re.findall(r'href="([^"]+\.(?:xlsx|xls|csv)[^"]*)"', h)))
        return {"links": links[:8]}
    return probe("EU Weekly Oil Bulletin (Seite)", f)

def eurostat():
    def f():
        d = json.loads(get("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_pc_204?format=JSON&lang=EN&geo=DE&currency=EUR&unit=KWH&tax=I_TAX&nrg_cons=KWH2500-4999&lastTimePeriod=2"))
        return {"werte": d.get("value"), "zeit": list(d["dimension"]["time"]["category"]["index"])}
    return probe("Eurostat Haushaltsstrompreis Deutschland", f)

def energycharts(land, bzn):
    time.sleep(6)
    def f():
        d = json.loads(get(f"https://api.energy-charts.info/price?bzn={bzn}"))
        ts, pr = d["unix_seconds"], d["price"]
        pts = [[datetime.datetime.utcfromtimestamp(t).strftime("%Y-%m-%d %H:%M"), v] for t, v in zip(ts, pr) if v is not None]
        return {"letzte": pts[-2:], "anzahl": len(pts)}
    return probe(f"Energy-Charts Strompreis {land}", f)

def elexon():
    def f():
        b = datetime.datetime.utcnow().replace(second=0, microsecond=0)
        a = (b - datetime.timedelta(days=2)).strftime("%Y-%m-%dT%H:%MZ"); b = b.strftime("%Y-%m-%dT%H:%MZ")
        d = json.loads(get(f"https://data.elexon.co.uk/bmrs/api/v1/datasets/MID?from={a}&to={b}&format=json"))
        rows = [r for r in d.get("data", []) if r.get("dataProvider") == "APXMIDP"] or d.get("data", [])
        return {"anzahl": len(rows), "letzte": [[r.get("settlementDate"), r.get("settlementPeriod"), r.get("price")] for r in rows[-3:]]}
    return probe("Elexon Großhandelspreis Strom Großbritannien (MID)", f)

def carbon():
    def f():
        d = json.loads(get("https://api.carbonintensity.org.uk/generation"))
        return {"mix": d["data"]["generationmix"]}
    return probe("Carbon Intensity API Erzeugungsmix Großbritannien", f)

def main():
    res = [smard(4169, "SMARD Großhandelspreis Strom DE-LU (Stunde)"), smard(1223, "SMARD Erzeugung Braunkohle (Stunde)"),
           smard(4067, "SMARD Erzeugung Wind Onshore (Stunde)"), agsi(), entsoe(), energycharts('Frankreich','FR'), energycharts('Spanien','ES'), energycharts('Italien Nord','IT-North'), energycharts('Großbritannien','GB'), energycharts('Niederlande','NL'), energycharts('Belgien','BE'), energycharts('Österreich','AT'), energycharts('Polen','PL'), energycharts('Schweiz','CH'), energycharts('Dänemark','DK1'), energycharts('Norwegen','NO2'), energycharts('Schweden','SE3'), elexon(), carbon(), oilbulletin(), eurostat()]
    out = {"stand": datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"), "tests": res}
    json.dump(out, open("data/eu-test.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in res: print(r["name"], "OK" if r["ok"] else "FEHLER " + r.get("fehler", ""))

if __name__ == "__main__":
    main()
