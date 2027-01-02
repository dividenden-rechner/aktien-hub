#!/usr/bin/env python3
"""Brent, Gold und Silber als Terminkontrakt (Tagesschluss plus laufender Kurs) ueber FMP, mit dem kostenlosen Schluessel.
Schreibt data/energie/brent-termin.json und stellt reihe() fuer tools/rohstoffe.py bereit. WTI und Erdgas sind dort kostenpflichtig.
Der Terminkurs ist der in den Nachrichten genannte Oelpreis. Die EIA-Reihe 'brent' ist der Kassapreis und kommt Tage spaeter;
beide duerfen nicht in einer Reihe stehen (am 29.12.2026: Termin 89,37, Kasse 88,09)."""
import datetime, json, os, sys, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = os.environ.get("FMP_API_KEY", "").strip()
B = "https://financialmodelingprep.com/stable/"
SYMBOLE = {"brent": "BZUSD", "gold": "GCUSD", "silber": "SIUSD"}


def hole(pfad, **q):
    q["apikey"] = KEY
    try:
        with urllib.request.urlopen(urllib.request.Request(B + pfad + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "aktien-hub-bot"}), timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as ex:
        raise RuntimeError(str(ex).replace(KEY, "***")) from None


def handelstag(ts):
    """Handelstag eines Terminkurses: Der elektronische Handel beginnt am Vorabend um 18 Uhr New York, Sonntagabend zaehlt zum Montag."""
    from zoneinfo import ZoneInfo
    t = datetime.datetime.fromtimestamp(ts, ZoneInfo("America/New_York"))
    d = t.date() + datetime.timedelta(days=1 if t.hour >= 18 else 0)
    while d.weekday() > 4:
        d += datetime.timedelta(days=1)
    return d.isoformat()


def reihe(k, seit="2021-01-01"):
    """-> [[Tag, Schlusskurs], ...] mit dem laufenden Kurs als letztem Punkt, wenn gerade gehandelt wird."""
    if not KEY:
        raise RuntimeError("FMP_API_KEY fehlt")
    pkt, von = {}, datetime.date.fromisoformat(seit)
    while von <= datetime.date.today():
        bis = min(von + datetime.timedelta(days=1500), datetime.date.today())
        for x in hole("historical-price-eod/light", symbol=SYMBOLE[k], **{"from": von.isoformat(), "to": bis.isoformat()}):
            if x.get("price"):
                pkt[x["date"]] = round(float(x["price"]), 2)
        von = bis + datetime.timedelta(days=1)
    pkt = {d: v for d, v in pkt.items() if datetime.date.fromisoformat(d).weekday() < 5}
    if len(pkt) < 30:
        raise RuntimeError("zu wenige Werte")
    try:
        q = hole("quote", symbol=SYMBOLE[k])[0]
        tag = handelstag(q["timestamp"])
        if q.get("price") and tag > max(pkt) and abs(q["price"] / pkt[max(pkt)] - 1) < .4:
            pkt[tag] = round(float(q["price"]), 2)
    except Exception as ex:
        print("HINWEIS laufender Kurs", k, str(ex)[:100])
    return [[d, pkt[d]] for d in sorted(pkt)]


def main():
    p = os.path.join(ROOT, "data", "energie", "brent-termin.json")
    try:
        w = reihe("brent")
    except Exception as ex:
        print("FEHLER Brent:", str(ex)[:200]); return 0 if os.path.exists(p) else 1
    try:
        alt = {a: b for a, b in json.load(open(p, encoding="utf-8"))["punkte"]}
    except (OSError, ValueError, KeyError):
        alt = {}
    alt.update(dict(map(tuple, w)))
    w = [[d, alt[d]] for d in sorted(alt)]
    d = {"id": "brent-termin", "name": "Ölpreis Brent", "einheit": "US-Dollar je Barrel", "frequenz": "daily", "quelle": "Terminkontrakt mit nächster Fälligkeit",
         "stand": w[-1][0], "letzter": w[-1][1], "vorher": w[-2][1], "punkte": w}
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("Brent", w[-2], w[-1], len(w), "Tage ab", w[0][0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
