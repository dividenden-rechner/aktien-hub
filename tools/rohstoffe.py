#!/usr/bin/env python3
"""Rohstoffpreise nach data/rohstoffe/rohstoffe.json.
Hauptquelle: Tageskurse der Terminkontrakte mit naechster Faelligkeit ueber den Yahoo-Chart-Endpunkt (ohne Schluessel, inoffiziell).
Letztes Jahr taeglich, davor Wochenwerte bis zu zehn Jahre zurueck.
Faellt ein Rohstoff dort aus, springt der Lauf auf die bisherigen Quellen zurueck: Gold, Silber ueber Alpha Vantage (Monatsreihe + Spotpreis,
Gratis-Schluessel ca. 25 Aufrufe am Tag) und die uebrigen ueber FRED (IWF-Monatsdurchschnitte, etwa zwei Monate Verzug, Oel und Erdgas taeglich).
Fehlt auch das, bleibt der letzte Stand dieser Reihe erhalten."""
import os, sys, json, time, datetime, urllib.error, urllib.request, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "rohstoffe", "rohstoffe.json")
AV = os.environ.get("ALPHAVANTAGE_API_KEY", "").strip()
FRED = os.environ.get("FRED_API_KEY", "").strip()
START = "2014-01-01"

FRED_REIHEN = {
    "wti":       ("DCOILWTICO",   "WTI-Rohöl",   "USD je Barrel", "täglich"),
    "brent":     ("DCOILBRENTEU", "Brent-Rohöl", "USD je Barrel", "täglich"),
    "erdgas":    ("DHHNGSP",      "Erdgas (Henry Hub)", "USD je Million BTU", "täglich"),
    "kupfer":    ("PCOPPUSDM",    "Kupfer",      "USD je Tonne",  "monatlich"),
    "aluminium": ("PALUMUSDM",    "Aluminium",   "USD je Tonne",  "monatlich"),
    "weizen":    ("PWHEAMTUSDM",  "Weizen",      "USD je Tonne",  "monatlich"),
    "mais":      ("PMAIZMTUSDM",  "Mais",        "USD je Tonne",  "monatlich"),
    "zucker":    ("PSUGAISAUSDM", "Zucker",      "US-Cent je Pfund", "monatlich"),
    "kaffee":    ("PCOFFOTMUSDM", "Kaffee (Arabica)", "US-Cent je Pfund", "monatlich"),
    "baumwolle": ("PCOTTINDUSDM", "Baumwolle",   "US-Cent je Pfund", "monatlich"),
    "kakao":     ("PCOCOUSDM",    "Kakao",       "USD je Tonne",  "monatlich"),
}
AV_METALLE = {"gold": ("GOLD", "Gold", "USD je Feinunze"), "silber": ("SILVER", "Silber", "USD je Feinunze")}


UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
# Schluessel: (Yahoo-Ticker, Name, Einheit, Faktor)
YAHOO = {
    "gold":      ("GC=F",  "Gold",        "USD je Feinunze", 1),
    "silber":    ("SI=F",  "Silber",      "USD je Feinunze", 1),
    "platin":    ("PL=F",  "Platin",      "USD je Feinunze", 1),
    "palladium": ("PA=F",  "Palladium",   "USD je Feinunze", 1),
    "brent":     ("BZ=F",  "Brent-Rohöl", "USD je Barrel", 1),
    "wti":       ("CL=F",  "WTI-Rohöl",   "USD je Barrel", 1),
    "erdgas":    ("NG=F",  "Erdgas (Henry Hub)", "USD je Million BTU", 1),
    "kupfer":    ("HG=F",  "Kupfer",      "USD je Tonne", 2204.62),
    "aluminium": ("ALI=F", "Aluminium",   "USD je Tonne", 1),
    "weizen":    ("ZW=F",  "Weizen",      "US-Cent je Scheffel", 1),
    "mais":      ("ZC=F",  "Mais",        "US-Cent je Scheffel", 1),
    "zucker":    ("SB=F",  "Zucker",      "US-Cent je Pfund", 1),
    "kaffee":    ("KC=F",  "Kaffee (Arabica)", "US-Cent je Pfund", 1),
    "baumwolle": ("CT=F",  "Baumwolle",   "US-Cent je Pfund", 1),
    "kakao":     ("CC=F",  "Kakao",       "USD je Tonne", 1),
}


def yahoo(ticker, faktor):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/" + urllib.parse.quote(ticker) + "?range=10y&interval=1d"
    for versuch in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                d = json.loads(r.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as e:
            raise
    res = d["chart"]["result"][0]
    zeiten, kurse = res["timestamp"], res["indicators"]["quote"][0]["close"]
    tage = {}
    for t, c in zip(zeiten, kurse):
        if c is not None:
            tage[datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%d")] = round(c * faktor, 4)
    punkte = sorted(tage.items())
    grenze = (datetime.date.today() - datetime.timedelta(days=400)).isoformat()
    jung = [[d_, v] for d_, v in punkte if d_ >= grenze]
    woche = {}
    for d_, v in punkte:
        if d_ < grenze:
            iso = datetime.date.fromisoformat(d_).isocalendar()
            woche[(iso[0], iso[1])] = [d_, v]       # letzter Handelstag der Woche
    return [woche[k] for k in sorted(woche)] + jung


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "dividenden-rechner"}), timeout=60) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def fred(serie):
    q = {"series_id": serie, "api_key": FRED, "file_type": "json", "observation_start": START}
    d = get("https://api.stlouisfed.org/fred/series/observations?" + urllib.parse.urlencode(q))
    return [[o["date"], float(o["value"])] for o in d["observations"] if o["value"] not in (".", "")]


def av(function, **p):
    q = {"function": function, "datatype": "json", "apikey": AV, **p}
    return get("https://www.alphavantage.co/query?" + urllib.parse.urlencode(q))


def main():
    alt = {}
    if os.path.exists(OUT):
        alt = json.load(open(OUT, encoding="utf-8")).get("reihen", {})
    reihen = dict(alt)
    meldungen = []
    gelungen = set()
    gesperrt = False
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import fmp_rohstoffe
    for k in fmp_rohstoffe.SYMBOLE:      # Terminkurse mit eigenem Schluessel, verlaesslicher als Yahoo
        try:
            w = fmp_rohstoffe.reihe(k)
            _, name, einheit, _f = YAHOO[k]
            frueher = [x for x in alt.get(k, {}).get("werte", []) if x[0] < w[0][0]]   # aeltere Jahre bleiben (Kassapreis bzw. Monatswerte)
            reihen[k] = {"name": name, "einheit": einheit, "frequenz": "täglich", "quelle": "Terminkontrakt " + fmp_rohstoffe.SYMBOLE[k], "werte": frueher + w}
            gelungen.add(k)
        except Exception as ex:
            meldungen.append(f"fmp {k}: {str(ex)[:120]}")
    for k, (tk, name, einheit, faktor) in YAHOO.items():
        if gesperrt:
            break
        if k in gelungen:
            continue
        try:
            w = yahoo(tk, faktor)
            if len(w) > 30:
                reihen[k] = {"name": name, "einheit": einheit, "frequenz": "täglich", "quelle": "Terminkontrakt " + tk, "werte": w}
                gelungen.add(k)
        except Exception as ex:
            meldungen.append(f"yahoo {k}: {str(ex)[:120]}")
            if "429" in str(ex):      # Adresse gesperrt: nicht weiter versuchen, die uebrigen Quellen uebernehmen
                gesperrt = True
        time.sleep(1)
    if FRED:
        for k, (sid, name, einheit, freq) in FRED_REIHEN.items():
            if k in gelungen:
                continue
            try:
                w = fred(sid)
                if w:
                    reihen[k] = {"name": name, "einheit": einheit, "frequenz": freq, "quelle": f"FRED {sid}", "werte": w}
            except Exception as ex:
                meldungen.append(f"{k}: {str(ex)[:120]}")
    elif len(gelungen) < len(YAHOO):
        meldungen.append("FRED_API_KEY fehlt")
    if AV and not {"gold", "silber"} <= gelungen:
        for k, (sym, name, einheit) in AV_METALLE.items():
            if k in gelungen:
                continue
            try:
                time.sleep(13)
                h = av("GOLD_SILVER_HISTORY", symbol=sym, interval="monthly")
                w = sorted([x["date"], round(float(x["price"]), 2)] for x in h["data"] if x["date"] >= START)
                time.sleep(13)
                s = av("GOLD_SILVER_SPOT", symbol=sym)
                spot = {"preis": round(float(s["price"]), 2), "zeit": s["timestamp"]}
                if w:
                    reihen[k] = {"name": name, "einheit": einheit, "frequenz": "monatlich", "quelle": "Alpha Vantage", "werte": w, "aktuell": spot}
            except Exception as ex:
                meldungen.append(f"{k}: {str(ex)[:120]}")
    elif not {"gold", "silber"} <= gelungen:
        meldungen.append("ALPHAVANTAGE_API_KEY fehlt")
    for m in meldungen:
        print("HINWEIS", m)
    for k, r in reihen.items():
        print(k, r["werte"][-1], r.get("aktuell", ""))
    out = {"stand": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "reihen": reihen}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    if not reihen:
        sys.exit(1)


if __name__ == "__main__":
    main()
