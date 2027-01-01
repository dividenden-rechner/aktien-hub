"""Eigenes Kursarchiv aus den Google-Sheet-Listen (Brasilien/Kanada/Mexiko, Asien).

Dateien je Monat: data/kurse/<ordner>/JJJJ-MM.json
  {"quelle", "waehrung": {ticker: "BRL"}, "tage": {"2026-12-11": {ticker: kurs}}}
Kurse in Landeswaehrung der jeweiligen Zeile. Der Kurs von heute ueberschreibt, Historienwerte
(Spalte "Historie" im Sheet, letzte rund 35 Tage) fuellen nur Luecken. So entsteht die Kurshistorie
fuer Firmen ohne deutsche Notierung und bleibt auch bei Ausfaellen einzelner Tage vollstaendig.
"""
import json
import os
import re
from datetime import date, timedelta


def zahl(s):
    s = (s or "").strip()
    if not s:
        return None
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        v = float(s)
    except ValueError:
        return None
    return v if v > 0 else None


def boersentag(jetzt):
    """Handelstag, zu dem ein abgerufener Kurs gehört: vor 9 Uhr der Vortag, am Wochenende der Freitag, an Neujahr und Weihnachten der Tag davor."""
    t = jetzt.date() - timedelta(days=1 if jetzt.hour < 9 else 0)
    while t.weekday() > 4 or (t.month, t.day) in ((1, 1), (12, 25)):
        t -= timedelta(days=1)
    return t


def historie(text):
    """'2026-11-09=24.15 2026-11-10=24,08' -> {datum: kurs}"""
    out = {}
    for teil in (text or "").split():
        m = re.match(r"^(\d{4}-\d{2}-\d{2})=(.+)$", teil)
        if m and zahl(m.group(2)):
            out[m.group(1)] = zahl(m.group(2))
    return out


def schreiben(ordner, quelle, heute, eintraege):
    """eintraege: {ticker: {"w": waehrung, "heute": kurs oder None, "hist": {datum: kurs}}}"""
    dateien = {}

    def datei(datum):
        pfad = f"data/kurse/{ordner}/{datum[:7]}.json"
        if pfad not in dateien:
            try:
                a = json.load(open(pfad, encoding="utf-8"))
            except (OSError, ValueError):
                a = {}
            a.setdefault("quelle", quelle)
            a.setdefault("waehrung", {})
            a.setdefault("tage", {})
            dateien[pfad] = a
        return dateien[pfad]

    for t, e in eintraege.items():
        w = e.get("w")
        werte = [(d, k, False) for d, k in sorted((e.get("hist") or {}).items()) if d < heute]
        if e.get("heute") and date.fromisoformat(heute).weekday() < 5:   # am Wochenende kein neuer Tag
            werte.append((heute, e["heute"], True))
        for datum, k, ueber in werte:
            a = datei(datum)
            tag = a["tage"].setdefault(datum, {})
            if ueber or t not in tag:
                tag[t] = round(k, 4)
                if w:
                    a["waehrung"][t] = w
    os.makedirs(f"data/kurse/{ordner}", exist_ok=True)
    for pfad, a in dateien.items():
        a["tage"] = dict(sorted(a["tage"].items()))
        json.dump(a, open(pfad, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    return len(dateien)
