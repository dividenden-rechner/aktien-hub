#!/usr/bin/env python3
"""EIA-Test: prueft, ob die Open-Data-API (v2) erreichbar ist und welche Reihen aktuelle Werte liefern.
Schluessel: Umgebungsvariable EIA_API_KEY (kostenlos auf eia.gov/opendata). Ergebnis: data/eia-test.json"""
import os, json, time, urllib.request, urllib.parse, datetime
KEY = os.environ.get("EIA_API_KEY", "").strip()
BASE = "https://api.eia.gov/v2"
# (Name, Route, Frequenz, Datenspalte, Facetten)
TESTS = [
    ("Rohöllager USA ohne strategische Reserve (wöchentlich)", "petroleum/stoc/wstk", "weekly", "value", {"series": ["WCESTUS1"]}),
    ("Rohölproduktion USA (wöchentlich)", "petroleum/sum/sndw", "weekly", "value", {"series": ["WCRFPUS2"]}),
    ("Raffinerieauslastung USA (wöchentlich)", "petroleum/sum/sndw", "weekly", "value", {"series": ["WPULEUS3"]}),
    ("WTI Spotpreis (täglich)", "petroleum/pri/spt", "daily", "value", {"series": ["RWTC"]}),
    ("Brent Spotpreis (täglich)", "petroleum/pri/spt", "daily", "value", {"series": ["RBRTE"]}),
    ("Erdgasspeicher Lower 48 (wöchentlich)", "natural-gas/stor/wkly", "weekly", "value", {"series": ["NW2_EPG0_SWO_R48_BCF"]}),
    ("Henry Hub Erdgas Spotpreis (täglich)", "natural-gas/pri/fut", "daily", "value", {"series": ["RNGWHHD"]}),
    ("Strompreis und Absatz USA, alle Sektoren (monatlich)", "electricity/retail-sales", "monthly", "price", {"stateid": ["US"], "sectorid": ["ALL"]}),
    ("Prognose STEO Brent (monatlich)", "steo", "monthly", "value", {"seriesId": ["BREPUUS"]}),
    ("Kernkraft-Ausfälle USA (täglich)", "nuclear-outages/us-nuclear-outages", "daily", "percentOutage", {}),
    ("Kohle: Förderung USA (wöchentlich)", "coal/production/weekly", "weekly", "value", {}),
]

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "aktien-hub-bot"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))

RSS = {
    "Today in Energy": "https://www.eia.gov/rss/todayinenergy.xml",
    "Pressemitteilungen": "https://www.eia.gov/rss/press_rss.xml",
    "Benzin- und Dieselpreise (wöchentlich)": "https://www.eia.gov/petroleum/gasdiesel/includes/gas_diesel_rss.xml",
}

def rss_test():
    import re
    res = []
    for name, url in RSS.items():
        e = {"name": name, "url": url}
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 aktien-hub-bot"})
            with urllib.request.urlopen(req, timeout=40) as r:
                x = r.read().decode("utf-8", "replace")
            items = re.findall(r"<item>(.*?)</item>", x, re.S)
            def tag(t, b):
                m = re.search(r"<%s[^>]*>(.*?)</%s>" % (t, t), b, re.S)
                return re.sub(r"<!\[CDATA\[|\]\]>", "", m.group(1)).strip() if m else ""
            e["ok"] = bool(items); e["anzahl"] = len(items)
            e["eintraege"] = [{"titel": tag("title", i)[:200], "datum": tag("pubDate", i), "link": tag("link", i), "text": re.sub(r"<[^>]+>", " ", tag("description", i))[:600]} for i in items[:5]]
        except Exception as ex:
            e["ok"] = False; e["fehler"] = str(ex)[:300]
        res.append(e)
    return res

def main():
    out = {"stand": datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"), "schluessel_vorhanden": bool(KEY), "tests": []}
    if not KEY:
        out["fehler"] = "EIA_API_KEY fehlt (GitHub: Settings, Secrets and variables, Actions)"
    for name, route, freq, col, fac in TESTS if KEY else []:
        e = {"name": name, "route": route}
        try:
            meta = get(f"{BASE}/{route}?api_key={KEY}")["response"]
            e["meta"] = {"frequenzen": [f.get("id") for f in meta.get("frequency", [])], "spalten": list((meta.get("data") or {}).keys()), "start": meta.get("startPeriod"), "ende": meta.get("endPeriod")}
        except Exception as ex:
            e["meta_fehler"] = str(ex)[:200]
        q = [("api_key", KEY), ("frequency", freq), ("data[0]", col), ("sort[0][column]", "period"), ("sort[0][direction]", "desc"), ("length", "5")]
        for fk, vals in fac.items():
            for v in vals: q.append((f"facets[{fk}][]", v))
        try:
            rows = get(f"{BASE}/{route}/data/?" + urllib.parse.urlencode(q))["response"]["data"]
            e["zeilen"] = rows[:5]; e["ok"] = bool(rows)
        except Exception as ex:
            e["ok"] = False; e["fehler"] = str(ex)[:300]
        out["tests"].append(e); time.sleep(0.5)
    out["rss"] = rss_test()
    os.makedirs("data", exist_ok=True)
    json.dump(out, open("data/eia-test.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"ok": [t["name"] for t in out["tests"] if t.get("ok")], "fehler": [t["name"] for t in out["tests"] if not t.get("ok")]}, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
