#!/usr/bin/env python3
"""Rohstoffpreise nach data/rohstoffe/rohstoffe.json.
Gold, Silber: Alpha Vantage (Monatsreihe + Spotpreis, 2 + 2 Aufrufe je Lauf, Gratis-Schluessel ca. 25 Aufrufe am Tag, geteilt mit anderen Laeufen).
Oel, Erdgas (taeglich) und Kupfer, Aluminium, Weizen, Mais, Zucker, Kaffee, Baumwolle, Kakao (monatlich, IWF): FRED.
Fehlt eine Quelle, bleibt der letzte Stand dieser Reihe erhalten."""
import os, sys, json, time, datetime, urllib.request, urllib.parse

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
    if FRED:
        for k, (sid, name, einheit, freq) in FRED_REIHEN.items():
            try:
                w = fred(sid)
                if w:
                    reihen[k] = {"name": name, "einheit": einheit, "frequenz": freq, "quelle": f"FRED {sid}", "werte": w}
            except Exception as ex:
                meldungen.append(f"{k}: {str(ex)[:120]}")
    else:
        meldungen.append("FRED_API_KEY fehlt")
    if AV:
        for k, (sym, name, einheit) in AV_METALLE.items():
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
    else:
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
