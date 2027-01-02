#!/usr/bin/env python3
"""Ölpreise aus dem außerbörslichen Handel, solange die Terminbörsen geschlossen sind (Wochenende, einzelne Feiertage).
Schreibt data/wochenendkurs.json; bei offener Börse oder unplausiblen Werten ist die Datei leer ({}).
Die Werte werden nie in die Kursreihen gemischt. Sie sind nur der Rückfall im HTML: Den laufenden Kurs holt assets/live-kurse.js
beim Öffnen der Seite über den Zwischenserver (worker/fmp-proxy.js, Pfad /live), auch unter der Woche."""
import datetime, json, os, sys, urllib.request
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIEL = os.path.join(ROOT, "data", "wochenendkurs.json")
NY = ZoneInfo("America/New_York")
COINS = {"brent": "xyz:BRENTOIL", "wti": "xyz:CL"}


def karfreitag(j):
    a, b, c = j % 19, j // 100, j % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    l = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * l) // 451
    return datetime.date(j, (h + l - 7 * m + 114) // 31, (h + l - 7 * m + 114) % 31 + 1) - datetime.timedelta(days=2)


def offen(t):
    """Handel läuft? Ein Handelstag beginnt am Vorabend um 18 Uhr New York und endet um 17 Uhr; die tägliche Stunde Pause zählt als offen."""
    t = t.astimezone(NY)
    d = t.date() + datetime.timedelta(days=1 if t.hour >= 18 else 0)
    return d.weekday() < 5 and (d.month, d.day) not in ((1, 1), (12, 25)) and d != karfreitag(d.year)


def grenze(t, schritt):
    """Nächste Öffnung (schritt=1) bzw. letzter Schluss (schritt=-1) zur vollen Stunde."""
    t = t.replace(minute=0, second=0, microsecond=0)
    while not offen(t):
        t += datetime.timedelta(hours=schritt)
    return t


def schluss(t):
    """Ende des letzten vollen Handelstags (17 Uhr New York)."""
    t = t.replace(minute=0, second=0, microsecond=0)
    while not (t.astimezone(NY).hour == 17 and offen(t)):
        t -= datetime.timedelta(hours=1)
    return t


def frage(b):
    r = urllib.request.Request("https://api.hyperliquid.xyz/info", data=json.dumps(b).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=20) as a:
        return json.loads(a.read())


def holen(jetzt, schluss_brent):
    ende = schluss(jetzt)
    mitte = frage({"type": "allMids", "dex": "xyz"})
    out = {}
    for k, c in COINS.items():
        preis = float(mitte[c])
        ms = int(ende.timestamp() * 1000)
        kerze = frage({"type": "candleSnapshot", "req": {"coin": c, "interval": "1h", "startTime": ms - 4 * 3600000, "endTime": ms - 1}})
        vorher = float(kerze[-1]["c"])      # eigener Kurs bei Börsenschluss
        if k == "brent" and abs(vorher / schluss_brent - 1) > .03:
            raise ValueError(f"Kurs bei Börsenschluss passt nicht: {vorher} statt {schluss_brent}")
        if not .7 < preis / vorher < 1.4:
            raise ValueError(f"{k}: unplausibel {preis} / {vorher}")
        out[k] = {"preis": round(preis, 2), "aenderung": round((preis / (schluss_brent if k == "brent" else vorher) - 1) * 100, 1)}
    return {"zeit": jetzt.isoformat(timespec="minutes"), "bis": grenze(jetzt, 1).astimezone(datetime.timezone.utc).isoformat(timespec="minutes"), **out}


def main():
    jetzt = datetime.datetime.now(datetime.timezone.utc)
    d = {}
    if not offen(jetzt):
        try:
            d = holen(jetzt, json.load(open(os.path.join(ROOT, "data", "energie", "brent-termin.json"), encoding="utf-8"))["letzter"])
        except Exception as e:
            print("HINWEIS kein Wochenendkurs:", str(e)[:200])
            try:      # kurzer Ausfall: letzten Wert mit seiner Uhrzeit stehen lassen
                alt = json.load(open(ZIEL, encoding="utf-8"))
                if alt and jetzt < datetime.datetime.fromisoformat(alt["bis"]) and (jetzt - datetime.datetime.fromisoformat(alt["zeit"])).total_seconds() < 12 * 3600:
                    d = alt
            except (OSError, ValueError, KeyError):
                pass
    json.dump(d, open(ZIEL, "w", encoding="utf-8"))
    print("Wochenendkurs", d or "keiner (Börse offen oder kein Wert)")


if __name__ == "__main__":
    main()
