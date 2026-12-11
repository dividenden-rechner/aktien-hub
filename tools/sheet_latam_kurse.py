"""Liest die veroeffentlichte CSV der eigenen Brasilien-Liste (Google Sheets, GOOGLEFINANCE, B3)
und schreibt die Kurse in Reais nach data/latam-kurse-sheet.json  {"stand", "kurse": {"ABEV3.SA": {"kurs": 14.2}}}.
Spalten: Ticker (z. B. ABEV3.SA), Kurs (Zahl). Weitere Spalten werden ignoriert."""
import csv, io, json, os, sys, urllib.request
from datetime import datetime, timezone, timedelta

URL = os.environ.get("LATAM_SHEET_CSV", "")
if not URL and os.path.exists("data/latam-sheet-url.txt"):
    URL = open("data/latam-sheet-url.txt", encoding="utf-8").read().strip()
OUT = "data/latam-kurse-sheet.json"


def zahl(s):
    s = (s or "").strip()
    if not s or s.startswith("#") or s in ("–", "-"):
        return None
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def main():
    if not URL:
        print("Noch keine Sheet-Adresse (data/latam-sheet-url.txt), nichts zu tun"); return
    with urllib.request.urlopen(URL, timeout=60) as r:
        rows = list(csv.reader(io.StringIO(r.read().decode("utf-8", "replace"))))
    kopf = [c.strip() for c in rows[0]]
    if "Ticker" not in kopf or "Kurs" not in kopf:
        print("Spalten fehlen:", kopf, file=sys.stderr); sys.exit(1)
    it, ik = kopf.index("Ticker"), kopf.index("Kurs")
    i30 = kopf.index("Kurs30") if "Kurs30" in kopf else None   # optional: Schlusskurs vor 30 Tagen
    kurse = {}
    for r in rows[1:]:
        if len(r) <= max(it, ik):
            continue
        t, k = r[it].strip(), zahl(r[ik])
        if t and k and k > 0:
            kurse[t] = {"kurs": k}
            if i30 is not None and len(r) > i30 and zahl(r[i30]) and zahl(r[i30]) > 0:
                kurse[t]["kurs_30t"] = zahl(r[i30])
    if len(kurse) < 20:
        print("Zu wenige Kurse, nichts geschrieben:", len(kurse), file=sys.stderr); sys.exit(1)
    jetzt = datetime.now(timezone(timedelta(hours=1)))
    json.dump({"stand": jetzt.strftime("%d.%m.%Y %H:%M") + " (Berlin)", "quelle": "Eigene Brasilien-Liste (Google Sheets)",
               "waehrung": "BRL", "anzahl": len(kurse), "kurse": kurse}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(kurse), "Kurse nach", OUT)


if __name__ == "__main__":
    main()
