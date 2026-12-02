#!/usr/bin/env python3
"""EIA-Datenlauf: holt Energie-Zahlen der U.S. Energy Information Administration (Open-Data-API v2)
und legt sie als eigene Datenreihen mit Historie ab: data/energie/<id>.json und data/energie/index.json.
Schluessel: Umgebungsvariable EIA_API_KEY. Laeuft nur in GitHub Actions (eia.gov ist aus der Sandbox gesperrt)."""
import os, json, time, urllib.request, urllib.parse, datetime

KEY = os.environ.get("EIA_API_KEY", "").strip()
BASE = "https://api.eia.gov/v2"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "energie")
QUELLE = "U.S. Energy Information Administration (EIA)"

# id, Name, Route, Frequenz, Datenspalte, Facetten, Einheit, Faktor, Nachkommastellen, Jahre Historie
SERIEN = [
    ("rohoel-lager", "Rohöllager USA (ohne strategische Reserve)", "petroleum/stoc/wstk", "weekly", "value", {"series": ["WCESTUS1"]}, "Mio. Barrel", 0.001, 1, 5),
    ("rohoel-produktion", "Rohölproduktion USA", "petroleum/sum/sndw", "weekly", "value", {"series": ["WCRFPUS2"]}, "Mio. Barrel pro Tag", 0.001, 2, 5),
    ("raffinerie-auslastung", "Raffinerieauslastung USA", "petroleum/sum/sndw", "weekly", "value", {"series": ["WPULEUS3"]}, "Prozent", 1, 1, 5),
    ("wti", "Ölpreis WTI", "petroleum/pri/spt", "daily", "value", {"series": ["RWTC"]}, "US-Dollar je Barrel", 1, 2, 3),
    ("brent", "Ölpreis Brent", "petroleum/pri/spt", "daily", "value", {"series": ["RBRTE"]}, "US-Dollar je Barrel", 1, 2, 3),
    ("erdgas-speicher", "Erdgasspeicher USA (Lower 48)", "natural-gas/stor/wkly", "weekly", "value", {"series": ["NW2_EPG0_SWO_R48_BCF"]}, "Mrd. Kubikfuß", 1, 0, 5),
    ("henry-hub", "Erdgaspreis Henry Hub", "natural-gas/pri/fut", "daily", "value", {"series": ["RNGWHHD"]}, "US-Dollar je Mio. BTU", 1, 2, 3),
    ("strompreis", "Strompreis USA (Endkunden, alle Sektoren)", "electricity/retail-sales", "monthly", "price", {"stateid": ["US"], "sectorid": ["ALL"]}, "US-Cent je Kilowattstunde", 1, 2, 10),
    ("haushaltsstrom-us", "Haushaltsstrompreis USA (Endkunden, Haushalte)", "electricity/retail-sales", "monthly", "price", {"stateid": ["US"], "sectorid": ["RES"]}, "US-Cent je Kilowattstunde", 1, 2, 5),
    ("kernkraft-ausfall", "Kernkraftwerke USA: Anteil der Leistung außer Betrieb", "nuclear-outages/us-nuclear-outages", "daily", "percentOutage", {}, "Prozent", 1, 1, 3),
    ("benzin", "Benzinpreis USA (Normalbenzin, Durchschnitt)", "petroleum/pri/gnd", "weekly", "value", {"series": ["EMM_EPMR_PTE_NUS_DPG"]}, "US-Dollar je Gallone", 1, 3, 5),
    ("diesel", "Dieselpreis USA (Durchschnitt)", "petroleum/pri/gnd", "weekly", "value", {"series": ["EMD_EPD2D_PTE_NUS_DPG"]}, "US-Dollar je Gallone", 1, 3, 5),
    ("prognose-brent", "Prognose Ölpreis Brent (EIA-Monatsprognose STEO)", "steo", "monthly", "value", {"seriesId": ["BREPUUS"]}, "US-Dollar je Barrel", 1, 2, 2),
    ("prognose-henry-hub", "Prognose Erdgaspreis Henry Hub (EIA-Monatsprognose STEO)", "steo", "monthly", "value", {"seriesId": ["NGHHUUS"]}, "US-Dollar je Mio. BTU", 1, 2, 2),
]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "aktien-hub-bot"})
    last = None
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as ex:
            last = ex; time.sleep(3 * (i + 1))
    raise last


def holen(sid, name, route, freq, col, fac, einheit, faktor, dez, jahre):
    heute = datetime.date.today()
    start = datetime.date(heute.year - jahre, heute.month, 1)
    start_s = start.strftime("%Y-%m") if freq == "monthly" else start.strftime("%Y-%m-%d")
    q = [("api_key", KEY), ("frequency", freq), ("data[0]", col), ("start", start_s),
         ("sort[0][column]", "period"), ("sort[0][direction]", "asc"), ("length", "5000")]
    for fk, vals in fac.items():
        for v in vals:
            q.append((f"facets[{fk}][]", v))
    rows = get(f"{BASE}/{route}/data/?" + urllib.parse.urlencode(q))["response"]["data"]
    punkte = []
    for r in rows:
        try:
            v = float(r[col])
        except (TypeError, ValueError, KeyError):
            continue
        w = v * faktor
        punkte.append([r["period"], round(w, dez) if dez else int(round(w))])
    if len(punkte) < 2:
        raise ValueError("zu wenige Werte")
    d = {"id": sid, "name": name, "einheit": einheit, "frequenz": freq, "quelle": QUELLE,
         "stand": punkte[-1][0], "letzter": punkte[-1][1], "vorher": punkte[-2][1], "punkte": punkte}
    if sid.startswith("prognose"):
        d["prognose_ab"] = (heute.replace(day=1) + datetime.timedelta(days=32)).strftime("%Y-%m")
    return d


def routen_entdecken():
    """Schreibt die Unterrouten von Kohle und Gesamtenergie, damit fehlende Reihen gezielt ergaenzt werden koennen."""
    res = {}
    for r in ("coal", "total-energy", "crude-oil-imports"):
        try:
            res[r] = [{"id": x.get("id"), "name": x.get("name")} for x in get(f"{BASE}/{r}?api_key={KEY}")["response"].get("routes", [])]
        except Exception as ex:
            res[r] = str(ex)[:200]
    json.dump(res, open(os.path.join(OUT, "_routen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def main():
    if not KEY:
        raise SystemExit("EIA_API_KEY fehlt")
    os.makedirs(OUT, exist_ok=True)
    index, fehler = {}, []
    for s in SERIEN:
        try:
            d = holen(*s)
            json.dump(d, open(os.path.join(OUT, d["id"] + ".json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
            index[d["id"]] = {k: d[k] for k in ("name", "einheit", "frequenz", "stand", "letzter", "vorher")}
            print("ok", s[0], d["stand"], d["letzter"])
        except Exception as ex:
            fehler.append(s[0]); print("FEHLER", s[0], str(ex)[:200])
            p = os.path.join(OUT, s[0] + ".json")
            if os.path.exists(p):   # alte Reihe bleibt stehen
                d = json.load(open(p, encoding="utf-8"))
                index[s[0]] = {k: d[k] for k in ("name", "einheit", "frequenz", "stand", "letzter", "vorher")}
        time.sleep(0.4)
    try:
        routen_entdecken()
    except Exception as ex:
        print("Routen:", ex)
    json.dump({"stand": datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"), "quelle": QUELLE, "fehler": fehler, "reihen": index},
              open(os.path.join(OUT, "index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if len(fehler) == len(SERIEN):
        raise SystemExit("keine Reihe geladen")


if __name__ == "__main__":
    main()
