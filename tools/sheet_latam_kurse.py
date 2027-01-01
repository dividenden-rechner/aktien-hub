"""Liest die veroeffentlichte CSV der eigenen Brasilien-Liste (Google Sheets, GOOGLEFINANCE, B3)
und schreibt die Kurse in Reais nach data/latam-kurse-sheet.json  {"stand", "kurse": {"ABEV3.SA": {"kurs": 14.2}}}.
Spalten: Ticker (z. B. ABEV3.SA), Kurs (Zahl). Weitere Spalten werden ignoriert."""
import csv, io, json, os, sys, urllib.request
import kursarchiv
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
    iw = kopf.index("Währung") if "Währung" in kopf else None       # optional: Waehrung der Zeile (CAD, MXN ...)
    ih = kopf.index("Historie") if "Historie" in kopf else None     # optional: "JJJJ-MM-TT=kurs ..." der letzten Wochen
    kurse, eintraege = {}, {}
    for r in rows[1:]:
        if len(r) <= max(it, ik):
            continue
        t, k = r[it].strip(), zahl(r[ik])
        if not t or not k or k <= 0:
            continue
        w = (r[iw].strip() if iw is not None and len(r) > iw else "") or ("BRL" if t.endswith(".SA") else "USD")
        kurse[t] = {"kurs": k, "waehrung": w}
        eintraege[t] = {"w": w, "heute": k, "hist": kursarchiv.historie(r[ih]) if ih is not None and len(r) > ih else {}}
    if len(kurse) < 20:
        print("Zu wenige Kurse, nichts geschrieben:", len(kurse), file=sys.stderr); sys.exit(1)
    jetzt = datetime.now(timezone(timedelta(hours=1)))
    n = kursarchiv.schreiben("latam", "Eigene Amerika-Liste (Google Sheets)", kursarchiv.boersentag(jetzt).isoformat(), eintraege)
    print("Archiv:", n, "Monatsdateien")
    json.dump({"stand": kursarchiv.boersentag(jetzt).strftime("%d.%m.%Y"), "quelle": "Eigene Amerika-Liste (Google Sheets)", "anzahl": len(kurse), "kurse": kurse}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(kurse), "Kurse nach", OUT)


if __name__ == "__main__":
    main()
