"""Wirtschaftsdaten für den Aktien-Hub: holt Zeitreihen aus FRED und Meldungen aus den RSS-Feeds der Federal Reserve.

Ausgabe:
  data/wirtschaftsdaten/fred.json     Zeitreihen (Zinsen, Inflation, Arbeitsmarkt)
  data/wirtschaftsdaten/fed-meldungen.json  neueste Meldungen aus den Fed-Feeds

Schlüssel: Umgebungsvariable FRED_API_KEY (GitHub-Secret FRED_API_KEY). Ohne Schlüssel bleibt
die FRED-Datei unverändert, die Fed-Meldungen werden trotzdem geholt.
"""
import json, os, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, date
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "wirtschaftsdaten")
UA = "Mozilla/5.0 (compatible; aktien-hub-wirtschaftsdaten/1.0; +https://www.dividenden-rechner.de/)"

# FRED-Reihen: Kennung -> (Bezeichnung, Einheit)
FRED_REIHEN = {
    "DFEDTARU": ("Fed-Zielspanne, obere Grenze", "Prozent"),
    "DFEDTARL": ("Fed-Zielspanne, untere Grenze", "Prozent"),
    "DFF": ("Effektiver Tagesgeldsatz (täglich)", "Prozent"),
    "CPIAUCSL": ("Verbraucherpreisindex USA (Index)", "Indexpunkte"),
    "UNRATE": ("Arbeitslosenquote USA", "Prozent"),
    "ICSA": ("Erstanträge auf Arbeitslosengeld USA (wöchentlich)", "Anzahl"),
    "PAYEMS": ("Beschäftigte außerhalb der Landwirtschaft USA", "Tausend"),
    "CES0500000003": ("Durchschnittlicher Stundenlohn USA", "US-Dollar"),
    "ECBDFR": ("Einlagensatz der EZB", "Prozent"),
    "DGS10": ("Rendite zehnjähriger US-Staatsanleihen", "Prozent"),
    "IRLTLT01DEM156N": ("Rendite zehnjähriger Bundesanleihen", "Prozent"),
}

# Fed-Feeds: Quelle -> URL
FED_FEEDS = [
    ("Pressemitteilungen Geldpolitik", "https://www.federalreserve.gov/feeds/press_monetary.xml"),
    ("Anhörungen", "https://www.federalreserve.gov/feeds/testimony.xml"),
    ("Leitzinsen (Policy Rates)", "https://www.federalreserve.gov/feeds/prates.xml"),
    ("Rede: Kevin Warsh", "https://www.federalreserve.gov/feeds/s_t_warsh.xml"),
    ("Rede: Philip N. Jefferson", "https://www.federalreserve.gov/feeds/s_t_jefferson.xml"),
    ("Rede: Michelle W. Bowman", "https://www.federalreserve.gov/feeds/m_w_Bowman.xml"),
    ("Rede: Michael S. Barr", "https://www.federalreserve.gov/feeds/s_t_barr.xml"),
    ("Rede: Lisa D. Cook", "https://www.federalreserve.gov/feeds/s_t_cook.xml"),
    ("Rede: Jerome H. Powell", "https://www.federalreserve.gov/feeds/s_t_powell.xml"),
    ("Rede: Christopher J. Waller", "https://www.federalreserve.gov/feeds/s_t_waller.xml"),
]


def holen(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def schreiben(name, daten):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False, indent=1)


def fred_laden(schluessel):
    reihen = {}
    fehler = []
    for kennung, (name, einheit) in FRED_REIHEN.items():
        q = urllib.parse.urlencode({
            "series_id": kennung, "api_key": schluessel, "file_type": "json",
            "observation_start": "2015-01-01", "sort_order": "asc",
        })
        try:
            d = json.loads(holen("https://api.stlouisfed.org/fred/series/observations?" + q))
        except Exception as e:  # Netzfehler je Reihe nicht den ganzen Lauf abbrechen lassen
            fehler.append(f"{kennung}: {str(e).replace(schluessel, '***')}")
            continue
        werte = []
        for b in d.get("observations", []):
            v = b.get("value")
            if v in (None, ".", ""):
                continue
            werte.append([b["date"], float(v)])
        if werte:
            reihen[kennung] = {"name": name, "einheit": einheit, "werte": werte}
    if not reihen:
        raise SystemExit("FRED: keine Daten erhalten. " + "; ".join(fehler))
    if fehler:
        print("FRED-Warnungen:", "; ".join(fehler), file=sys.stderr)
    return {
        "quelle": "FRED, Federal Reserve Bank of St. Louis",
        "quelle_url": "https://fred.stlouisfed.org/",
        "stand": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "reihen": reihen,
    }


def europa_laden(alt):
    """Inflation und Arbeitslosenquote für den Euroraum und Deutschland (Eurostat). Fällt eine Abfrage aus, bleibt der alte Stand."""
    basis = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
    abfragen = {"inflation": "prc_hicp_minr?unit=RCH_A&coicop18=TOTAL&geo=EA&geo=DE",
                "arbeitslos": "une_rt_m?s_adj=SA&age=TOTAL&unit=PC_ACT&sex=T&geo=EA21&geo=DE"}
    out = dict((alt or {}).get("reihen", {}))
    for name, q in abfragen.items():
        try:
            d = json.loads(holen(basis + q + "&format=JSON&lang=EN&sinceTimePeriod=2015-01"))
            zeit, geo = d["dimension"]["time"]["category"]["index"], d["dimension"]["geo"]["category"]["index"]
            neu = {}
            for g, gi in geo.items():
                w = [[m + "-01", d["value"][str(gi * len(zeit) + ti)]] for m, ti in sorted(zeit.items()) if d["value"].get(str(gi * len(zeit) + ti)) is not None]
                if len(w) < 24:
                    raise ValueError(f"{g}: zu wenige Werte")
                neu[name + ("_de" if g == "DE" else "_ea")] = w
            out.update(neu)
            print("Eurostat", name, {k: v[-1] for k, v in neu.items()})
        except Exception as e:
            print("WARNUNG Eurostat", name, e, file=sys.stderr)
    return {"quelle": "Eurostat", "stand": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "reihen": out}


def termine_laden(schluessel):
    """Nächste Veröffentlichungstage der US-Berichte."""
    out = []
    for rid, name in ((50, "US-Arbeitsmarktbericht"), (10, "US-Inflation")):
        q = urllib.parse.urlencode({"release_id": rid, "api_key": schluessel, "file_type": "json", "include_release_dates_with_no_data": "true",
                                    "sort_order": "desc", "limit": 40})
        try:
            out += [[x["date"], name] for x in json.loads(holen("https://api.stlouisfed.org/fred/release/dates?" + q))["release_dates"] if x["date"] >= date.today().isoformat()]
        except Exception as e:
            print("WARNUNG Termine", name, str(e).replace(schluessel, "***"), file=sys.stderr)
    return sorted(out)


def _text(el, tag):
    t = el.find(tag)
    return (t.text or "").strip() if t is not None and t.text else ""


def fed_laden():
    meldungen = []
    for quelle, url in FED_FEEDS:
        try:
            wurzel = ET.fromstring(holen(url))
        except Exception as e:
            print(f"Fed-Feed übersprungen ({quelle}): {e}", file=sys.stderr)
            continue
        for item in wurzel.iter("item"):
            titel = _text(item, "title")
            link = _text(item, "link")
            roh = _text(item, "pubDate")
            if not titel or not link:
                continue
            try:
                dt = parsedate_to_datetime(roh).astimezone(timezone.utc)
                datum = dt.strftime("%Y-%m-%d")
                zeit = dt.astimezone(ZoneInfo("Europe/Berlin")).strftime("%Y-%m-%d %H:%M")
            except (TypeError, ValueError):
                datum, zeit = "", ""
            meldungen.append({"quelle": quelle, "titel": titel, "link": link, "datum": datum, "datum_zeit_berlin": zeit})
    # Doppelte Links entfernen (ein Dokument kann in mehreren Feeds stehen), neueste zuerst
    gesehen, liste = set(), []
    for m in sorted(meldungen, key=lambda m: m["datum"], reverse=True):
        if m["link"] in gesehen:
            continue
        gesehen.add(m["link"])
        liste.append(m)
    return {
        "quelle": "Board of Governors of the Federal Reserve System (RSS)",
        "stand": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "meldungen": liste[:60],
    }


def main():
    schluessel = os.environ.get("FRED_API_KEY", "").strip()
    if schluessel:
        neu = fred_laden(schluessel)
        try:      # fällt eine Reihe aus, bleibt ihr letzter Stand
            with open(os.path.join(OUT, "fred.json"), encoding="utf-8") as f:
                neu["reihen"] = {**json.load(f)["reihen"], **neu["reihen"]}
        except (OSError, ValueError, KeyError):
            pass
        schreiben("fred.json", neu)
        print("FRED geschrieben")
        t = termine_laden(schluessel)
        if t:
            schreiben("termine.json", {"termine": t}); print("Termine", t)
    else:
        print("Kein FRED_API_KEY gesetzt, fred.json bleibt unverändert", file=sys.stderr)
    try:
        with open(os.path.join(OUT, "europa.json"), encoding="utf-8") as f:
            alt = json.load(f)
    except (OSError, ValueError):
        alt = None
    schreiben("europa.json", europa_laden(alt))
    schreiben("fed-meldungen.json", fed_laden())
    print("Fed-Meldungen geschrieben")


if __name__ == "__main__":
    main()
