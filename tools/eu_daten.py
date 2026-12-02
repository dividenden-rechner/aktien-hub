#!/usr/bin/env python3
"""Europa-Datenlauf: Gasspeicher (AGSI+), Strompreise (Energy-Charts), deutsche Stromerzeugung (SMARD), Haushaltsstrom (Eurostat).
Schreibt Reihen im selben Format wie eia_daten.py nach data/energie/<id>.json und ergaenzt data/energie/index.json.
Schluessel: AGSI_API_KEY (Gasspeicher). Alle anderen Quellen sind offen."""
import os, json, re, time, datetime, urllib.request, urllib.parse
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "energie")
UA = {"User-Agent": "Mozilla/5.0 aktien-hub-bot"}
AGSI_KEY = os.environ.get("AGSI_API_KEY", "").strip()
HEUTE = datetime.date.today()


def get(url, headers=None, binary=False):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    last = None
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                b = r.read()
                return b if binary else json.loads(b.decode("utf-8"))
        except Exception as ex:
            last = ex; time.sleep(25 * (i + 1) if '429' in str(ex) else 3 * (i + 1))
    raise last


def alt_punkte(sid):
    p = os.path.join(OUT, sid + ".json")
    try:
        return json.load(open(p, encoding="utf-8")).get("punkte", [])
    except Exception:
        return []


def speichern(sid, name, einheit, freq, quelle, punkte, extra=None):
    """Neue Werte werden mit der vorhandenen Historie zusammengefuehrt (neue ueberschreiben alte)."""
    m = {p[0]: p[1] for p in alt_punkte(sid)}
    m.update({p[0]: p[1] for p in punkte})
    punkte = sorted(([k, v] for k, v in m.items()), key=lambda p: p[0])
    if len(punkte) < 2:
        raise ValueError("zu wenige Werte")
    d = {"id": sid, "name": name, "einheit": einheit, "frequenz": freq, "quelle": quelle, "stand": punkte[-1][0],
         "letzter": punkte[-1][1], "vorher": punkte[-2][1], "punkte": punkte}
    d.update(extra or {})
    json.dump(d, open(os.path.join(OUT, sid + ".json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    return d


def agsi(sid, name, params):
    if not AGSI_KEY:
        raise ValueError("AGSI_API_KEY fehlt")
    start = HEUTE - datetime.timedelta(days=365 * 3)
    pts, page, last = [], 1, 1
    while page <= last and page < 12:
        q = dict(params, **{"from": start.isoformat(), "to": HEUTE.isoformat(), "size": 300, "page": page})
        d = get("https://agsi.gie.eu/api?" + urllib.parse.urlencode(q), {"x-key": AGSI_KEY})
        last = int(d.get("last_page", 1))
        for r in d.get("data", []):
            try:
                pts.append([r["gasDayStart"], round(float(r["full"]), 1)])
            except (TypeError, ValueError, KeyError):
                pass
        page += 1; time.sleep(0.5)
    return speichern(sid, name, "Prozent gefüllt", "daily", "Gas Infrastructure Europe (AGSI+)", pts)


def strompreis(sid, name, bzn):
    tage = defaultdict(list)
    alt = alt_punkte(sid)
    start = HEUTE - datetime.timedelta(days=730)
    if alt:
        start = max(start, datetime.date.fromisoformat(alt[-1][0]) - datetime.timedelta(days=10))
    a = start
    while a <= HEUTE:
        b = min(datetime.date(a.year, 12, 31), HEUTE)
        d = get(f"https://api.energy-charts.info/price?bzn={bzn}&start={a.isoformat()}&end={b.isoformat()}")
        for t, v in zip(d["unix_seconds"], d["price"]):
            if v is not None:
                tage[datetime.datetime.utcfromtimestamp(t).strftime("%Y-%m-%d")].append(v)
        a = b + datetime.timedelta(days=1)
        time.sleep(6)
    pts = [[k, round(sum(v) / len(v), 2)] for k, v in tage.items() if len(v) >= 20]
    return speichern(sid, name, "Euro je Megawattstunde (Tagesmittel)", "daily", "Energy-Charts (Fraunhofer ISE), Börsenstrompreis Day-Ahead", pts)


def strom_gb(sid, name):
    """Grossbritannien: Market-Index-Preis (Elexon), Tagesmittel in Pfund, mit EZB-Kursen (Frankfurter) in Euro."""
    alt = alt_punkte(sid)
    start = HEUTE - datetime.timedelta(days=150)
    if alt:
        start = max(start, datetime.date.fromisoformat(alt[-1][0]) - datetime.timedelta(days=5))
    fx = get(f"https://api.frankfurter.app/{(start - datetime.timedelta(days=7)).isoformat()}..{HEUTE.isoformat()}?from=GBP&to=EUR")["rates"]
    kurse = sorted((k, v["EUR"]) for k, v in fx.items())

    def kurs(tag):
        c = [v for k, v in kurse if k <= tag]
        return c[-1] if c else kurse[0][1]
    tage = defaultdict(list)
    a = start
    while a <= HEUTE:
        b = min(a + datetime.timedelta(days=6), HEUTE)
        u = (f"https://data.elexon.co.uk/bmrs/api/v1/datasets/MID?from={a.isoformat()}T00:00Z&to={b.isoformat()}T23:59Z&format=json")
        for r in get(u).get("data", []):
            if r.get("dataProvider") == "APXMIDP" and r.get("price") is not None and r.get("volume", 1):
                tage[r["settlementDate"]].append(float(r["price"]))
        a = b + datetime.timedelta(days=1)
        time.sleep(1)
    pts = [[k, round(sum(v) / len(v) * kurs(k), 2)] for k, v in tage.items() if len(v) >= 20]
    return speichern(sid, name, "Euro je Megawattstunde (Tagesmittel)", "daily", "Elexon (Market Index, Pfund) mit EZB-Kursen in Euro", pts)


def smard(sid, name, filt):
    idx = get(f"https://www.smard.de/app/chart_data/{filt}/DE/index_hour.json")["timestamps"][-56:]
    tage = defaultdict(list)
    for ts in idx:
        d = get(f"https://www.smard.de/app/chart_data/{filt}/DE/{filt}_DE_hour_{ts}.json")
        for t, v in d["series"]:
            if v is not None:
                tage[datetime.datetime.utcfromtimestamp(t / 1000).strftime("%Y-%m-%d")].append(v)
        time.sleep(0.2)
    pts = [[k, round(sum(v) / len(v) / 1000, 1)] for k, v in tage.items() if len(v) >= 20 and k <= HEUTE.isoformat()]
    return speichern(sid, name, "Gigawatt (Tagesmittel)", "daily", "Bundesnetzagentur (SMARD)", pts)


def eurostat():
    u = ("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_pc_204?format=JSON&lang=EN&geo=DE&currency=EUR&unit=KWH"
         "&tax=I_TAX&nrg_cons=KWH2500-4999&lastTimePeriod=14")
    d = get(u)
    zeiten = sorted(d["dimension"]["time"]["category"]["index"].items(), key=lambda x: x[1])
    pts = []
    for z, i in zeiten:
        v = d["value"].get(str(i))
        if v is not None:
            pts.append([z, round(v * 100, 2)])
    return speichern("haushaltsstrom-de", "Haushaltsstrompreis Deutschland (inkl. Steuern, 2.500 bis 5.000 kWh Jahresverbrauch)", "Cent je Kilowattstunde",
                     "semiannual", "Eurostat", pts)


def oilbulletin():
    """Vorerkundung: laedt die neueste Preisdatei (mit Steuern) und legt den Kopf der Tabelle ab, damit die Reihen gezielt gebaut werden koennen."""
    h = get("https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en", binary=True).decode("utf-8", "replace")
    links = re.findall(r'href="([^"]+\.xlsx[^"]*)"', h)
    cand = [l for l in links if "with%20Taxes" in l or "with Taxes" in l]
    if not cand:
        raise ValueError("keine Datei mit Steuern gefunden")
    link = sorted(cand, key=lambda l: re.findall(r"\d{4}-\d{2}-\d{2}", l)[-1:] or [""])[-1]
    url = link if link.startswith("http") else "https://energy.ec.europa.eu" + link.replace("&amp;", "&")
    data = get(url, binary=True)
    import io, openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    res = {"datei": url, "blaetter": wb.sheetnames, "kopf": {}}
    for n in wb.sheetnames[:3]:
        res["kopf"][n] = [[str(c)[:40] if c is not None else None for c in r[:12]] for r in list(wb[n].iter_rows(values_only=True))[:14]]
    json.dump(res, open(os.path.join(OUT, "_oilbulletin.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def main():
    os.makedirs(OUT, exist_ok=True)
    jobs = [
        ("gasspeicher-eu", lambda: agsi("gasspeicher-eu", "Gasspeicher EU: Füllstand", {"type": "eu"})),
        ("gasspeicher-de", lambda: agsi("gasspeicher-de", "Gasspeicher Deutschland: Füllstand", {"country": "DE"})),
        ("strom-de", lambda: strompreis("strom-de", "Strompreis Großhandel Deutschland", "DE-LU")),
        ("strom-fr", lambda: strompreis("strom-fr", "Strompreis Großhandel Frankreich", "FR")),
        ("strom-es", lambda: strompreis("strom-es", "Strompreis Großhandel Spanien", "ES")),
        ("strom-it", lambda: strompreis("strom-it", "Strompreis Großhandel Italien (Norden)", "IT-North")),
        ("strom-nl", lambda: strompreis("strom-nl", "Strompreis Großhandel Niederlande", "NL")),
        ("strom-be", lambda: strompreis("strom-be", "Strompreis Großhandel Belgien", "BE")),
        ("strom-at", lambda: strompreis("strom-at", "Strompreis Großhandel Österreich", "AT")),
        ("strom-pl", lambda: strompreis("strom-pl", "Strompreis Großhandel Polen", "PL")),
        ("strom-ch", lambda: strompreis("strom-ch", "Strompreis Großhandel Schweiz", "CH")),
        ("strom-dk", lambda: strompreis("strom-dk", "Strompreis Großhandel Dänemark (West)", "DK1")),
        ("strom-no", lambda: strompreis("strom-no", "Strompreis Großhandel Norwegen (Süd)", "NO2")),
        ("strom-se", lambda: strompreis("strom-se", "Strompreis Großhandel Schweden (Mitte)", "SE3")),
        ("strom-gb", lambda: strom_gb("strom-gb", "Strompreis Großhandel Großbritannien")),
        ("wind-de", lambda: smard("wind-de", "Stromerzeugung Deutschland: Windkraft an Land", 4067)),
        ("solar-de", lambda: smard("solar-de", "Stromerzeugung Deutschland: Photovoltaik", 4068)),
        ("braunkohle-de", lambda: smard("braunkohle-de", "Stromerzeugung Deutschland: Braunkohle", 1223)),
        ("erdgas-strom-de", lambda: smard("erdgas-strom-de", "Stromerzeugung Deutschland: Erdgas", 4071)),
        ("haushaltsstrom-de", eurostat),
    ]
    ip = os.path.join(OUT, "index.json")
    idx = json.load(open(ip, encoding="utf-8")) if os.path.exists(ip) else {"reihen": {}, "fehler": []}
    fehler = [f for f in idx.get("fehler", []) if f not in {j[0] for j in jobs}]
    for sid, fn in jobs:
        try:
            d = fn()
            print("ok", sid, d["stand"], d["letzter"])
        except Exception as ex:
            fehler.append(sid); print("FEHLER", sid, str(ex)[:200])
            p = os.path.join(OUT, sid + ".json")
            d = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None
        if d:
            idx["reihen"][sid] = {k: d[k] for k in ("name", "einheit", "frequenz", "stand", "letzter", "vorher")}
    try:
        oilbulletin(); print("ok Oil Bulletin (Erkundung)")
    except Exception as ex:
        print("Oil Bulletin:", str(ex)[:200])
    idx["fehler"] = fehler
    json.dump(idx, open(ip, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
