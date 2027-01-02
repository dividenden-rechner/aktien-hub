import re
#!/usr/bin/env python3
"""Taegliche Kennzahlen je Aktie (ab 11.11.2026): Xetra-Schlusskurs (Deutsche Boerse, verzoegert, kostenlos) +
SEC-Jahreszahlen + EZB-Referenzkurse. Schreibt data/kennzahlen.json.
Alle Bewertungskennzahlen beziehen sich auf das letzte abgeschlossene Geschaeftsjahr (kein TTM).
Der Kurs wird mit dem EZB-Referenzkurs des Handelstags in die Berichtswaehrung umgerechnet."""
import glob, json, os, re, urllib.request, xml.etree.ElementTree as ET

import skala_pruefung
import dividenden_reihen as DR

EZB = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml"


def asien_werte(out, rate, tag):
    """Japan und Korea: Kurs aus der eigenen Asien-Liste (Sheet), Gewinn und Dividende aus data/asien-fundamente.json.
    Kein ISIN in dieser Pipeline; der Eintrag ist mit isin=None angelegt (wie die BDCs)."""
    try:
        fund = {f["ticker"]: f for f in json.load(open("data/asien-fundamente.json", encoding="utf-8"))["firmen"]}
        kurse = json.load(open("data/asien-kurse-sheet.json", encoding="utf-8"))["firmen"]
    except Exception:
        return
    try:
        OVERRIDE = json.load(open("data/asien-kurse-heimat.json", encoding="utf-8")).get("kurse", {})
    except Exception:
        OVERRIDE = {}
    try:
        BRANCHEN = json.load(open("data/asien-branchen.json", encoding="utf-8")).get("firmen", {})
    except Exception:
        BRANCHEN = {}
    # Stand des Sheets (z. B. "15.11.2026 15:25 (Berlin)") als ISO-Datum fuer die Eintraege
    m = re.match(r"(\d{2})\.(\d{2})\.(\d{4})", str(json.load(open("data/asien-kurse-sheet.json", encoding="utf-8")).get("stand", "")))
    stand_iso = f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else tag
    for t, k in kurse.items():
        if (out.get(t) or {}).get("isin") and (out.get(t) or {}).get("gj"):
            continue   # Firma mit vollständigen Jahreszahlen (data/asien/firma) und Xetra-Kurs: nicht mit der Sheet-Zeile überschreiben
        f = fund.get(t)
        heimat = k.get("kurs_heimat")
        ov = OVERRIDE.get(t)
        if ov and ov.get("kurs_jpy"):
            heimat = ov["kurs_jpy"]   # eigene Tokioter Kurse (data/asien-kurse-heimat.json) haben Vorrang vor der ADR-Umrechnung
        # Heimatwaehrung nach Land: Japan = JPY, Korea = KRW (die Sheet-Spalte Waehrung zeigt fuer Japan USD)
        w = {"Japan": "JPY", "Südkorea": "KRW", "Korea": "KRW"}.get(k.get("land") or (f or {}).get("land"))
        if not f or not heimat or w not in rate:
            continue
        eur = heimat / rate[w]
        eps = f.get("eps_ttm") or f.get("eps_jahr")
        dps = f.get("dps_jahr")
        land = {"JP": "JP", "KR": "KR"}.get(w and {"JPY": "JP", "KRW": "KR"}[w])
        usd = rate.get("USD")
        zuo = BRANCHEN.get(t, {})
        b = k.get("bilanz") or {}
        M = 1e6
        ums, gew, ek = (b.get("umsatz") or 0) * M, (b.get("gewinn") or 0) * M, (b.get("eigenkapital") or 0) * M
        schuld, liq, ocf = (b.get("schulden") or 0) * M, (b.get("liquide") or 0) * M, (b.get("ocf") or 0) * M
        aktien = (b.get("aktien") or 0) * M
        usd_je = rate["USD"] / rate[w] if w in rate and "USD" in rate else None   # USD je Einheit Heimatwaehrung
        bilanz_werte = {
            "roe": r2(gew / ek * 100, 1) if gew and ek > 0 else None,
            "nettomarge": r2(gew / ums * 100, 1) if gew and ums > 0 else None,
            "schulden_ek": r2(schuld / ek, 2) if schuld and ek > 0 else None,
            "kbv": r2(heimat * aktien / ek, 2) if aktien and ek > 0 else None,
            "umsatz_usd": round(ums * usd_je) if ums and usd_je else None,
            "gewinn_usd": round(gew * usd_je) if gew and usd_je else None,
            "ek_usd": round(ek * usd_je) if ek and usd_je else None,
            "schulden_ges_usd": round(schuld * usd_je) if schuld and usd_je else None,
            "cash_usd": round(liq * usd_je) if liq and usd_je else None,
            "ocf_usd": round(ocf * usd_je) if ocf and usd_je else None,
        }
        bilanz_werte = {a: v for a, v in bilanz_werte.items() if v is not None}
        # Stopp: Stimmen USD-Kurs und Yen-Kurs aus dem Sheet nicht überein (mehr als 10 %), ist die Rendite nicht belastbar
        if ov and ov.get("kurs_jpy"):
            kurs_ok = True
        else:
            usd_kurs = k.get("kurs")
            if w == "KRW" and usd_kurs and usd_kurs == k.get("kurs_heimat"):
                kurs_ok = True      # Südkorea: das Sheet liefert den Won-Kurs in beiden Spalten, ein USD-Vergleich entfällt
            else:
                kurs_ok = bool(usd_kurs and usd_je and usd_kurs > 0 and 0.9 <= (heimat * usd_je) / usd_kurs <= 1.1)
        rendite_asien = r2(dps / heimat * 100) if dps and heimat and kurs_ok else None
        out[t] = {"isin": None, "name": k.get("name") or f.get("name"), "sektor": zuo.get("sektor") or "Asien",
                  "branche": zuo.get("branche"), "land": land,
                  "waehrung": w, "kurs_heimat": heimat, "kurs_eur": round(eur, 4), "kurs_usd": round(eur * usd, 2) if usd else None,
                  "boerse": {"JP": "Tokio", "KR": "Seoul"}.get("JP" if w == "JPY" else "KR"), "veraenderung": None,
                  "datum": stand_iso, "fx": rate[w], "gj": str(f.get("stichtag_jahr") or "")[:4] or None,
                  "boersenwert_eur": round(k["marktkap_mrd"] * 1e9 / rate["USD"]) if k.get("marktkap_mrd") and "USD" in rate else None,
                  "boersenwert_usd": round(k["marktkap_mrd"] * 1e9) if k.get("marktkap_mrd") else None,
                  "dividende": dps, "rendite": rendite_asien,
                  "kurs_pruefung": None if kurs_ok else "Kurse in USD und Yen weichen ab, Rendite ausgesetzt",
                  "kgv": r2(heimat / eps, 1) if eps and eps > 0 else None,
                  "ausschuettung": r2(dps / eps * 100, 0) if dps and eps and eps > 0 else None,
                  "dividende_berechnet": False, "quelle": f.get("quelle"), **bilanz_werte}


def idx_werte(out, rate, tag):
    """Indonesien (IDX): Kurs aus der Tagesübersicht der Börse (data/idx/kurse.json), Jahreszahlen aus den
    Prüfberichten (data/idx/fundamentals.json). Schlüssel: Kürzel + .JK. Die Dividende je Aktie ist nicht
    gemeldet, sie wird aus den gezahlten Dividenden und der Aktienzahl (Gewinn / EPS) geschätzt
    (dividende_berechnet = True)."""
    try:
        fund = json.load(open("data/idx/fundamentals.json", encoding="utf-8"))["firmen"]
        kurse = json.load(open("data/idx/kurse.json", encoding="utf-8"))["kurse"]
    except Exception:
        return
    if "IDR" not in rate:
        return
    for kode, f in fund.items():
        k = kurse.get(kode) or {}
        heimat = k.get("schluss")
        if not heimat:
            continue
        def letzt(name):
            reihe = f["k"].get(name) or []
            return reihe[-1] if reihe else None
        # jüngstes Geschäftsjahr mit plausiblem Gewinn je Aktie (>= 1 IDR) und Dividende; Einzeljahre mit
        # Zuordnungsfehlern (EPS nahe null) werden übersprungen
        jahre = [d for d, _ in (f["k"].get("eps_verw") or [])]
        gj_ok = None
        for d in reversed(jahre):
            e = dict(f["k"].get("eps_verw") or []).get(d)
            g_ = dict(f["k"].get("gewinn") or []).get(d)
            dv = dict(f["k"].get("dividenden_gezahlt") or []).get(d)
            if e and e >= 1 and g_ and g_ > 0 and dv and dv > 0:
                gj_ok = (d, e, g_, dv)
                break
        if not gj_ok:
            continue
        g = [gj_ok[0], gj_ok[2]]
        eps = [gj_ok[0], gj_ok[1]]
        div = [gj_ok[0], gj_ok[3]]
        ek, ums = letzt("eigenkapital"), letzt("umsatz")
        if ek and ek[0] != g[0]:
            ek = dict(f["k"].get("eigenkapital") or []).get(g[0]) and [g[0], dict(f["k"]["eigenkapital"])[g[0]]]
        if ums and ums[0] != g[0]:
            ums = dict(f["k"].get("umsatz") or []).get(g[0]) and [g[0], dict(f["k"]["umsatz"])[g[0]]]
        aktien = g[1] / eps[1]
        dps = round(div[1] / aktien, 2)
        if dps < 1 or not (1 <= heimat * aktien / g[1] <= 200):   # KGV und Dividende müssen plausibel sein
            continue
        eur = heimat / rate["IDR"]
        usd = rate.get("USD")
        usd_je = usd / rate["IDR"] if usd else None   # USD je IDR
        bilanz = {
            "roe": r2(g[1] / ek[1] * 100, 1) if ek and ek[1] and ek[1] > 0 else None,
            "nettomarge": r2(g[1] / ums[1] * 100, 1) if ums and ums[1] and ums[1] > 0 else None,
            "kbv": r2(heimat * aktien / ek[1], 2) if ek and ek[1] and ek[1] > 0 else None,
            "umsatz_usd": round(ums[1] * usd_je) if ums and usd_je else None,
            "gewinn_usd": round(g[1] * usd_je) if usd_je else None,
            "ek_usd": round(ek[1] * usd_je) if ek and usd_je else None,
        }
        out[f"{kode}.JK"] = {"isin": None, "name": f.get("n") or k.get("name"), "sektor": "Indonesien", "branche": None,
                             "land": "ID", "waehrung": "IDR", "kurs_heimat": heimat, "kurs_eur": round(eur, 4),
                             "kurs_usd": round(eur * usd, 2) if usd else None, "boerse": "IDX (Jakarta)",
                             "veraenderung": None, "datum": k.get("datum") or tag, "fx": rate["IDR"],
                             "gj": str(g[0])[:4], "boersenwert_eur": round(heimat * aktien),   # Landeswährung (IDR); bw() rechnet um
                             "boersenwert_usd": round(heimat * aktien * usd_je) if usd_je else None,
                             "dividende": dps, "rendite": r2(dps / heimat * 100),
                             "kgv": r2(heimat / eps[1], 1), "ausschuettung": r2(div[1] / g[1] * 100, 0),
                             "dividende_berechnet": True, "quelle": "IDX-Prüfberichte und Tagesübersicht",
                             **{a: v for a, v in bilanz.items() if v is not None}}


def ezb_kurse():
    x = ET.fromstring(urllib.request.urlopen(urllib.request.Request(EZB, headers={"User-Agent": "dividenden-rechner.de"}), timeout=60).read())
    tage = {}
    for c in x.iter():
        if c.get("time"):
            tage[c.get("time")] = {k.get("currency"): float(k.get("rate")) for k in c if k.get("currency")}
    return tage


def letzter(f, k):
    r = f["k"].get(k)
    return (r[-1][0], r[-1][1]) if r else (None, None)


def wert_am(f, k, ende):
    for e, v in f["k"].get(k, []):
        if e == ende:
            return v
    return None


def cagr(reihe, jahre):
    if not reihe or len(reihe) <= jahre:
        return None
    a, b = reihe[-1 - jahre][1], reihe[-1][1]
    return round(((b / a) ** (1 / jahre) - 1) * 100, 1) if a and b and a > 0 and b > 0 else None


def cagr_best(reihe, jahre=5):
    """Wachstum ueber 5 Jahre, sonst ueber den laengsten vorhandenen Zeitraum (mind. 2 Jahre). Liefert (Prozent, Jahre)."""
    for j in range(min(jahre, len(reihe or []) - 1), 1, -1):
        c = cagr(reihe, j)
        if c is not None:
            return c, j
    return None, None


def sinnvoll(w):
    """Extremes Dividendenwachstum (Neustart nach Ausfall, Sonderdividende) sagt nichts aus und wird nicht gezeigt."""
    return w if w is not None and -40 <= w <= 60 else None


def r2(v, n=2):
    return None if v is None else round(v, n)


# GICS-Sektoren aus der S&P-500-Liste, auf die Sektornamen des Screeners abgebildet
GICS = {"Information Technology": "Technology", "Health Care": "Healthcare", "Financials": "Financial Services",
        "Consumer Discretionary": "Consumer Cyclical", "Consumer Staples": "Consumer Defensive", "Materials": "Basic Materials"}
SEKTOR = {}
# Firmen, bei denen Kurs (Partizipationsschein) und Je-Aktie-Werte (Namenaktie) nicht zusammenpassen: keine Kennzahlen, bis geklaert
AUSGENOMMEN = {"LISN.SW"}
# Branchen ausserhalb der S&P-500-Liste (data/branchen.json, deutsch) auf die Sektornamen des Screeners abgebildet
BRANCHE_DE = {"Technologie": "Technology", "Gesundheit": "Healthcare", "Finanzen": "Financial Services", "Zyklischer Konsum": "Consumer Cyclical",
              "Basiskonsum": "Consumer Defensive", "Rohstoffe": "Basic Materials", "Industrie": "Industrials", "Energie": "Energy",
              "Versorger": "Utilities", "Immobilien": "Real Estate", "Kommunikation": "Communication Services"}


def land_aus_isin(isin, f):
    """Land aus der ISIN; US-ISIN bei ausländischen SEC-Firmen (Zertifikat) bleibt offen."""
    l = (isin or "")[:2]
    if l == "US" and (f.get("w") not in (None, "USD") or f.get("std") == "IFRS"):
        return None
    return l or None


def aktienzahl(gemeldet, gewinn, eps):
    """Aktienzahl, gegengeprüft an Gewinn / Gewinn je Aktie (Berichte nennen sie teils in Tausend oder Millionen). Widerspruch ohne klare Ursache: None."""
    aus_eps = gewinn / eps if gewinn and eps and abs(eps) >= 0.02 and gewinn / eps > 0 else None
    if not gemeldet or gemeldet <= 0:
        return aus_eps
    if not aus_eps:
        return gemeldet if gemeldet >= 1e6 else None
    for f in (1, 1e3, 1e6):
        if 0.6 < gemeldet * f / aus_eps < 1.7:
            return gemeldet * f
    return None


# Zwei Gattungen oder Notierungen mit getrennten Aktienzahlen: Kurs x Aktienzahl ergibt hier nicht den Wert der ganzen Firma
OHNE_BOERSENWERT = {"0019.HK", "RIO.AX"}


def boersenwert_pruefen(out):
    """Unplausible Börsenwerte entfernen: unter 1 Mio. USD oder unter 3 % des Eigenkapitals (Aktienzahl in Tausend oder Millionen gemeldet);
    in China, wo die Aktienzahl aus dem Gewinn je Aktie folgt, schon unter 25 %."""
    weg = []
    for t, v in out.items():
        b, ek = v.get("boersenwert_usd"), v.get("ek_usd") or 0
        if not b:
            continue
        if t in OHNE_BOERSENWERT or b < 1e6 or (ek > 0 and b < ek * (0.25 if v.get("land") == "CN" else 0.03)):
            v["boersenwert_usd"] = v["boersenwert_eur"] = v["ev_usd"] = None
            weg.append(t)
        elif v.get("ev_usd") is not None and v["ev_usd"] <= 0:
            v["ev_usd"] = None
    print(len(weg), "unplausible Börsenwerte entfernt:", ", ".join(weg[:40]))


def finanzwerte_markieren(out):
    """Banken, Versicherer und BDCs: Schulden gehören dort zum Geschäft, ein Unternehmenswert (EV) sagt nichts aus."""
    try:
        d = json.load(open("data/firmen-branchen.json", encoding="utf-8"))
        fin = {t for t, b in d["firmen"].items() if (d["branchen"].get(b) or {}).get("sektor") == "Finanzen"}
    except (OSError, ValueError, KeyError, AttributeError):
        fin = set()
    name = re.compile(r"\b(BANK|BANCO|BANCORP|BANKSHARES|BANC|INSURANCE|ASSURANCE|SEGUROS|SEGURIDADE|LIFECO|REINSURANCE|VERSICHERUNG|FINANCIAL|FINANCEIRA|SECURITIES|CAPITAL MARKETS|B3)\b", re.I)
    for t, v in out.items():
        if t in fin or name.search(str(v.get("name") or "")) or str(v.get("sektor")) in ("Financial Services", "BDC", "Finanzen", "Financials", "Banks", "Insurance"):
            v["finanzwert"] = True


def boersenwert_normalisieren(out):
    """Boersenwert in Landeswaehrung (Won, Yen, Rupiah) in Euro und US-Dollar umrechnen.
    Bei Wechselkurs ueber 20 je Euro und einem Wert ueber 1 Billion gilt der Wert als Landeswaehrung."""
    n = 0
    for t, v in out.items():
        b, fx = v.get("boersenwert_eur"), v.get("fx") or 1
        if not b or fx <= 20 or b <= 1e12:
            continue
        u = v.get("boersenwert_usd")
        if u and abs(u / b - 1.0957) < 0.25:
            v["boersenwert_usd"] = round(u / fx)    # USD-Wert war ebenfalls in Landeswaehrung
        v["boersenwert_eur"] = round(b / fx)
        n += 1
    print(n, "Boersenwerte aus Landeswaehrung umgerechnet")


def main():
    CFG = {f["sym"]: f for f in (json.load(open("data/dividendenseiten.json", encoding="utf-8")).get("firmen") or [])}
    ZM = (json.load(open("data/zahlmonate.json", encoding="utf-8")).get("firmen") or {}) if os.path.exists("data/zahlmonate.json") else {}
    try:
        for x in json.load(open("data/universe.json"))["firmen"]:
            SEKTOR[x["sym"].upper()] = GICS.get(x.get("sektor"), x.get("sektor"))
    except Exception:
        pass
    try:
        for s, b in json.load(open("data/branchen.json", encoding="utf-8"))["branchen"].items():
            if b in BRANCHE_DE:
                SEKTOR.setdefault(s.upper(), BRANCHE_DE[b])
    except Exception:
        pass
    sec = json.load(open("data/sec/fundamentals.json"))
    try:
        TTM = json.load(open("data/sec/ttm.json", encoding="utf-8")).get("firmen", {})   # US: Summe der letzten vier Quartale
    except Exception:
        TTM = {}
    try:
        import sec_manuell; sec_manuell.ttm(TTM)          # handgepflegte TTM-Werte (data/sec/manuell.json)
    except Exception:
        pass
    try:
        PFLEGE = json.load(open("data/reit-pflege.json", encoding="utf-8")).get("firmen", {})   # manuelle Werte fuer einzelne REITs
    except Exception:
        PFLEGE = {}
    try:
        IRP = json.load(open("data/ir-pflege.json", encoding="utf-8")).get("firmen", {})   # Cashflow aus Investor-Relations-Unterlagen, bis die SEC-Daten den Zeitraum haben
    except Exception:
        IRP = {}
    IRPRUEF = {}   # Vergleich IR gegen SEC, wenn beide denselben Zeitraum haben
    kurse = json.load(open("data/kurse/xetra-letzter.json"))
    isin = json.load(open("data/kurse/isin-zuordnung.json"))
    fx = ezb_kurse()
    try:
        PROG = json.load(open("data/prognosen.json", encoding="utf-8")).get("firmen", {})
    except Exception:
        PROG = {}
    tag = kurse["datum"]
    fx_tag = max((d for d in fx if d <= tag), default=max(fx))
    rate = dict(fx[fx_tag])
    try:   # Währungen ohne EZB-Referenzkurs (z. B. TWD) aus der eigenen Asien-Liste
        for _w, _v in (json.load(open("data/asien-kurse-sheet.json", encoding="utf-8")).get("fx_je_eur") or {}).items():
            if _v and _w not in rate:
                rate[_w] = _v
    except Exception:
        pass
    out = {}
    BDX = {}
    try:
        BDX = json.load(open("data/boerse-de/fundamentals.json", encoding="utf-8"))["firmen"]
    except Exception:
        pass
    alle = dict(sec["firmen"])
    try:   # Europa aus den ESEF-Jahresberichten (gleiches Format, ISIN steht direkt dabei)
        try:
            BD = json.load(open("data/boerse-de/fundamentals.json", encoding="utf-8"))["firmen"]
        except Exception:
            BD = {}
        for t, f in json.load(open("data/esef/fundamentals.json", encoding="utf-8"))["firmen"].items():
            if t in BD and BD[t].get("gj") and f.get("gj") and int(str(BD[t]["gj"])[:4]) - int(str(f["gj"])[:4]) >= 2:
                continue   # ESEF-Bericht zwei oder mehr Jahre aelter als die boerse.de-Reihe: die neuere nehmen
            if t not in alle and f.get("isin"):
                alle[t] = f
    except Exception:
        pass
    try:   # Deutschland: Mehrjahresübersichten der Geschäftsberichte (tools/de_geschaeftsberichte.py); fehlende Reihen aus boerse.de
        for pf in sorted(glob.glob("data/de/firma/*.json")):
            t = os.path.basename(pf)[:-5]
            if t.startswith("_") or t in alle:
                continue
            f = json.load(open(pf, encoding="utf-8"))
            if t in BD:
                k = dict(f["k"])
                for kz, r in (BD[t].get("k") or {}).items():
                    if kz not in k:
                        k[kz] = r
                    else:   # fehlende Jahre ergänzen
                        da = {e[:4] for e, _ in k[kz]}
                        k[kz] = sorted(k[kz] + [x for x in r if x[0][:4] not in da])
                gj = max(str(f.get("gj") or ""), str(BD[t].get("gj") or ""))   # neueres Geschäftsjahr aus boerse.de, wenn der Bericht älter ist
                if gj != str(f.get("gj") or "") and gj not in {e for e, _ in k.get("umsatz", [])}:
                    gj = str(f.get("gj") or "")   # boerse.de setzt bei abweichendem Geschäftsjahr (z. B. September) den 31.12.: kein Umsatz zu diesem Datum, dann bliebe alles leer (thyssenkrupp)
                f = dict(f, k=k, gj=gj, quelle=f.get("quelle", "") + "; ergänzt: boerse.de")
            if f.get("isin"):
                alle[t] = f
    except Exception:
        pass
    try:   # Vorrangliste (data/de/firma/_vorrang.json, wie auf den Firmenseiten): eigene Firmendatei gewinnt, ESEF fuellt nur fehlende Reihen
        for t in [str(x).upper() for x in json.load(open("data/de/firma/_vorrang.json", encoding="utf-8"))]:
            pf = f"data/de/firma/{t}.json"
            if not os.path.exists(pf):
                continue
            f = json.load(open(pf, encoding="utf-8"))
            if not f.get("isin") or not f.get("k"):
                continue
            alt = alle.get(t)
            if alt and alt.get("isin") == f["isin"]:
                k = dict(f["k"])
                for kz, r in (alt.get("k") or {}).items():
                    if kz not in k:
                        k[kz] = r
                f = dict(f, k=k)
            alle[t] = f
    except Exception:
        pass
    try:   # ganzes Europa-Universum (tools/esef_universum.py), Japan/Korea (tools/asien_jpkr.py), Kanada (americas-equity-hub): eine Datei je Firma;
        # SEC, feste ESEF-Liste und Asien-Geschäftsberichte gehen vor
        for pf in sorted(glob.glob("data/esef/firma/*.json")) + sorted(glob.glob("data/asien/firma/*.json")) + sorted(glob.glob("data/americas/firma/*.json")):
            t = os.path.basename(pf)[:-5]
            if t.startswith("_") or t in alle:
                continue
            f = json.load(open(pf, encoding="utf-8"))
            if t in BD and BD[t].get("gj") and f.get("gj") and int(str(BD[t]["gj"])[:4]) - int(str(f["gj"])[:4]) >= 2:
                continue
            if f.get("isin"):
                alle[t] = f
        for pf in sorted(glob.glob("data/polen/firma/*.json")):   # Polen (WSE): Jahreszahlen in PLN, neuer als die ESEF-Zeilen mit gleicher ISIN
            t = os.path.basename(pf)[:-5]
            f = json.load(open(pf, encoding="utf-8"))
            if f.get("isin") and f.get("k"):
                if not f.get("gj"):
                    jahre = [d for d, _ in f["k"].get("gewinn", [])]
                    if not jahre:
                        continue
                    f["gj"] = max(jahre)
                alt_namen = []
                for alt in [x for x, v in alle.items() if v.get("isin") == f["isin"] and x != t]:
                    alt_namen.append(alle[alt].get("n") or alle[alt].get("name") or "")
                    del alle[alt]
                if not f.get("n"):
                    nm = (alt_namen[0] if alt_namen else t)
                    nm = re.sub(r"\s+(SPÓŁKA AKCYJNA|SPOLKA AKCYJNA|S\.A\.|SA)$", "", nm.strip(), flags=re.I)
                    f["n"] = nm.title() if nm.isupper() else nm
                alle[t] = f
        try:   # Griechenland: ISIN-Zeilen mit griechischen Namen -> Athener Kuerzel und lateinischer Name (data/griechenland.json)
            for g in json.load(open("data/griechenland.json", encoding="utf-8"))["firmen"]:
                for alt in [x for x, v in alle.items() if v.get("isin") == g["isin"]]:
                    f = alle.pop(alt)
                    f["n"] = g["name"]
                    alle[g["sym"]] = f
        except Exception:
            pass
    except Exception:
        pass
    try:   # Asien aus Geschäftsberichten (asia-equity-hub, data/asien/fundamentals.json); Kurs über die deutsche ISIN
        for t, f in json.load(open("data/asien/fundamentals.json", encoding="utf-8"))["firmen"].items():
            if t not in alle and f.get("isin"):
                alle[t] = f
    except Exception:
        pass
    try:   # DAX, CAC 40, FTSE 100 aus boerse.de (nur Jahresabschluss-Kernzahlen, ohne Cashflow); ESEF und SEC haben Vorrang
        for t, f in json.load(open("data/boerse-de/fundamentals.json", encoding="utf-8"))["firmen"].items():
            if t not in alle and f.get("isin"):
                alle[t] = f
    except Exception:
        pass
    for t, f in alle.items():
        skala_pruefung.pruefe(f, t)      # Aktienzahl in Tausend/Millionen, Cent statt Euro
        DR.anwenden(f, t)                # recherchierte Dividendenreihen (nur Teilzahlung oder falsch berechnet)
        if t in AUSGENOMMEN:
            continue
        z = isin.get(t) or ({"isin": f["isin"]} if f.get("isin") else None)
        if not isinstance(z, dict) or not z or z["isin"] not in kurse["k"]:
            continue
        k_eur, veraend, kw = kurse["k"][z["isin"]][:3]
        boerse = kurse["k"][z["isin"]][3] if len(kurse["k"][z["isin"]]) > 3 else "DETR"
        if kw != "EUR":
            continue
        w = f.get("w", "USD")
        if w != "EUR" and w not in rate:
            continue
        kurs = k_eur * (rate[w] if w != "EUR" else 1.0)   # Kurs in Berichtswaehrung
        gj = f["gj"]
        dps_r = f["k"].get("dividende_je_aktie") or f["k"].get("dividende_je_aktie_ber") or []
        dps_serie = dps_r   # Zählung der Erhöhungen: alle Jahre
        if f.get("quelle") == "ESEF":   # Europa: Lücken der gemeldeten Reihe aus der gezahlten Summe, aber nie fürs Wachstum mischen (Telenor, KPN)
            ber, gem = f["k"].get("dividende_je_aktie_ber") or [], f["k"].get("dividende_je_aktie") or []
            dps_serie = [list(x) for x in sorted({**dict(ber), **dict(gem)}.items())]
            dps_r = DR.reine_reihe(gem, ber)
        dps = wert_am(f, "dividende_je_aktie", gj) or wert_am(f, "dividende_je_aktie_ber", gj)
        dw = f.get("dps_w")   # Dividende in anderer Waehrung als der Bericht (ESEF, z. B. AB InBev): in Berichtswaehrung umrechnen
        if dw and dw != w and dps:
            if (dw == "EUR" or dw in rate) and (w == "EUR" or w in rate):
                dps = dps * (rate[w] if w != "EUR" else 1.0) / (rate[dw] if dw != "EUR" else 1.0)
            else:
                dps = None
        if dps and kurs and dps / kurs > 0.3:   # unplausibel (ESEF liefert teils Cent statt Euro): boerse.de-Wert versuchen, sonst leer
            alt = BDX.get(t)
            dps = wert_am(alt, "dividende_je_aktie", alt["gj"]) if alt else None
            if dps and dps / kurs > 0.3:
                dps = None
        eps = wert_am(f, "eps_verw", gj) or wert_am(f, "eps_ber", gj)
        tt = TTM.get(t, {}).get("ttm", {}) if w == "USD" and t in TTM else {}
        if tt.get("eps_verw") and tt["eps_verw"] > 0: eps = tt["eps_verw"]          # KGV und Gewinnrendite aus den letzten vier Quartalen
        if tt.get("dividende_je_aktie") and tt["dividende_je_aktie"] > 0: dps = tt["dividende_je_aktie"]
        aktien = wert_am(f, "aktien_verw", gj)
        # Einmalkosten für zugekaufte Forschungsprojekte (SEC: ResearchAndDevelopmentAssetAcquired..., z. B. Merck/Cidara 2026)
        # verzerren das KGV. Für KGV und Gewinnrendite werden sie herausgerechnet; sie sind steuerlich meist nicht absetzbar.
        einmal = tt.get("einmal_forschungskauf") if tt.get("eps_verw") else wert_am(f, "einmal_forschungskauf", gj)
        eps_kgv = eps
        if einmal and einmal > 0 and aktien and eps is not None:
            eps_kgv = eps + einmal / aktien
        ek = wert_am(f, "eigenkapital", gj)
        ocf, cx = wert_am(f, "operativer_cf", gj), wert_am(f, "capex", gj)
        cf_basis = str(gj)[:4]   # Geschaeftsjahr, wenn kein TTM-Cashflow vorliegt
        if tt.get("operativer_cf") is not None and tt.get("capex") is not None:
            ocf, cx = tt["operativer_cf"], abs(tt["capex"])   # Cashflow der letzten vier Quartale, gleiche Periode wie Gewinn
            cf_basis = "ttm"
        ir = IRP.get(t)
        if ir and w == "USD":
            sec_ende = TTM.get(t, {}).get("letztes_quartal") or ""
            if sec_ende > ir["periode_ende"]:   # SEC hat den Zeitraum inzwischen: IR-Wert ersetzt, Vergleich festhalten
                IRPRUEF[t] = {"periode": ir["periode_ende"], "status": "durch SEC ersetzt", "sec_periode": sec_ende}
            elif sec_ende == ir["periode_ende"] and tt.get("operativer_cf") is not None:
                s_ocf, s_cx = tt["operativer_cf"], abs(tt["capex"])
                ab = round(((s_ocf - ir["ocf_mio"] * 1e6) / (ir["ocf_mio"] * 1e6)) * 100, 2) if ir["ocf_mio"] else None
                ab_cx = round(((s_cx - ir["capex_mio"] * 1e6) / (ir["capex_mio"] * 1e6)) * 100, 2) if ir["capex_mio"] else None
                ok = ab is not None and abs(ab) <= 1 and ab_cx is not None and abs(ab_cx) <= 1
                IRPRUEF[t] = {"periode": ir["periode_ende"], "status": "bestaetigt" if ok else "abweichung",
                              "ocf_sec_mio": round(s_ocf / 1e6), "ocf_ir_mio": ir["ocf_mio"], "ocf_abweichung_proz": ab,
                              "capex_sec_mio": round(s_cx / 1e6), "capex_ir_mio": ir["capex_mio"], "capex_abweichung_proz": ab_cx}
                if ok:
                    ocf, cx = s_ocf, s_cx          # SEC bestaetigt: SEC bleibt Quelle
                    cf_basis = "ttm"
                    IRPRUEF[t]["quelle"] = "SEC"
                    ir = None
            if ir and (sec_ende < ir["periode_ende"] or IRPRUEF.get(t, {}).get("status") == "abweichung"):   # SEC noch nicht so weit oder abweichend: IR-Wert verwenden
                ocf, cx = ir["ocf_mio"] * 1e6, ir["capex_mio"] * 1e6
                cf_basis = "ir"
                IRPRUEF.setdefault(t, {"periode": ir["periode_ende"], "status": "nur IR (SEC noch ohne diesen Zeitraum)", "sec_periode": sec_ende})
                IRPRUEF[t]["quelle"] = ir.get("quelle", "")
        fcf = ocf - abs(cx) if ocf is not None and cx is not None else None
        bw = kurs * aktien if aktien else None
        o = {"isin": z["isin"], "kurs_eur": k_eur, "boerse": {"DETR": "Xetra", "DGAT": "Tradegate", "DFRA": "Frankfurt"}.get(boerse, boerse), "veraenderung": veraend, "datum": kurse["k"][z["isin"]][4] if len(kurse["k"][z["isin"]]) > 4 else tag,   # 5. Feld: letzter Handelstag, wenn zuletzt nicht gehandelt
             "waehrung": w, "fx": 1.0 if w == "EUR" else rate[w], "gj": gj[:4],
             "boersenwert_eur": round(k_eur * aktien) if aktien else None,
             "dividende": r2(dps, 4), "rendite": r2(dps / kurs * 100) if dps and kurs else None,
             "kgv": r2(kurs / eps_kgv, 1) if eps_kgv and eps_kgv > 0 else None,
             "kbv": r2(bw / ek, 2) if bw and ek and ek > 0 else None,
             "ausschuettung": r2(dps / eps * 100, 0) if dps and eps and eps > 0 else None,
             "fcf_rendite": r2(fcf / bw * 100) if fcf is not None and bw else None,
             "div_wachstum_5j": sinnvoll(DR.wachstum(dps_r)[0]), "div_wachstum_jahre": DR.wachstum(dps_r)[1], "div_wachstum_10j": sinnvoll(DR.wachstum(dps_r, 9, 9)[0]),
             "dividende_berechnet": "dividende_je_aktie" not in f["k"], "cf_basis": cf_basis}
        # Erweiterte Werte fuer den Screener (Geldbetraege zusaetzlich in USD, damit sie vergleichbar sind)
        usd = (rate["USD"] / rate[w]) if w != "EUR" and w in rate else rate.get("USD", 1.0)   # 1 Einheit Berichtswaehrung in USD
        if w == "USD":
            usd = 1.0
        def g(k, e=gj):
            return wert_am(f, k, e)
        ends = [e for e, _ in f["k"].get("umsatz", [])]
        def vj(k, n=1):   # Wert n Jahre vor dem letzten Geschaeftsjahr
            r = f["k"].get(k) or []
            return r[-1 - n][1] if len(r) > n and r[-1][0] == gj else None
        def wachs(a, b, n=1):
            return round(((a / b) ** (1 / n) - 1) * 100, 1) if a is not None and b and b > 0 and a > 0 else None
        ums, gew, dg, sch, cash = g("umsatz"), g("gewinn"), g("dividenden_gezahlt"), g("schulden_lang"), g("liquide_mittel")
        if cf_basis == "ttm" and tt.get("dividenden_gezahlt") is not None:
            dg = -abs(tt["dividenden_gezahlt"])   # Dividenden der letzten vier Quartale
        eps_a = vj("eps_verw")
        fcf_a = (vj("operativer_cf") - abs(vj("capex"))) if vj("operativer_cf") is not None and vj("capex") is not None else None
        streak = 0
        for (e1, a), (e2, b) in zip(reversed(dps_serie[:-1]), reversed(dps_serie[1:])):
            if b > a * 1.001:
                streak += 1
            else:
                break
        U = lambda v: None if v is None else round(v * usd)
        o.update({
            "name": f["n"], "sektor": SEKTOR.get(t) or f.get("sektor"), "land": f.get("land") or land_aus_isin(z["isin"], f), "kurs_usd": r2(k_eur * rate.get("USD", 1.0)),
            "boersenwert_usd": round(k_eur * rate.get("USD", 1.0) * aktien) if aktien else None,
            "umsatz_usd": U(ums), "gewinn_usd": U(gew), "ocf_usd": U(ocf), "fcf_usd": U(fcf), "capex_usd": U(abs(cx) if cx is not None else None),
            "dividenden_usd": U(abs(dg) if dg is not None else None), "schulden_usd": U(sch), "cash_usd": U(cash),
            "nettoschulden_usd": U(sch - cash) if sch is not None and cash is not None else None, "ek_usd": U(ek),
            "kuv": r2(bw / ums, 2) if bw and ums and ums > 0 else None,
            "kcv": r2(bw / ocf, 1) if bw and ocf and ocf > 0 else None,
            "kfcf": r2(bw / fcf, 1) if bw and fcf and fcf > 0 else None,
            "gewinnrendite": r2(eps_kgv / kurs * 100) if eps_kgv and kurs else None,
            "kgv_ohne_einmal_usd": U(einmal) if einmal and einmal > 0 and eps_kgv != eps else None,
            "nettomarge": r2(gew / ums * 100, 1) if gew is not None and ums and ums > 0 else None,
            "roe": r2(gew / ek * 100, 1) if gew is not None and ek and ek > 0 else None,
            "schulden_ek": r2(sch / ek, 2) if sch is not None and ek and ek > 0 else None,
            "fcf_ausschuettung": r2(abs(dg) / fcf * 100, 0) if dg and fcf and fcf > 0 else None,
            "ocf_ausschuettung": r2(abs(dg) / ocf * 100, 0) if dg and ocf and ocf > 0 else None,
            "capex_umsatz": r2(abs(cx) / ums * 100, 1) if cx is not None and ums and ums > 0 else None,
            "capex_ocf": r2(abs(cx) / ocf * 100, 1) if cx is not None and ocf and ocf > 0 else None,
            "umsatz_wachstum": wachs(ums, vj("umsatz")), "umsatz_wachstum_3j": wachs(ums, vj("umsatz", 3), 3), "umsatz_wachstum_5j": wachs(ums, vj("umsatz", 5), 5),
            "gewinn_wachstum": wachs(gew, vj("gewinn")), "gewinn_wachstum_5j": wachs(gew, vj("gewinn", 5), 5),
            "eps_wachstum": wachs(eps, eps_a), "fcf_wachstum": wachs(fcf, fcf_a) if cf_basis != "ttm" else None,
            "div_wachstum_1j": DR.wachstum(dps_r, 1, 1)[0],
            # Ganze Datenreihe (bis 10 Jahre) durchgehend erhoeht: die echte Serie ist vermutlich laenger -> 99 = "9+"
            # Recherchierte Serie aus der Aristokraten-/Dividend-Kings-Liste (dividendenseiten.json) hat Vorrang vor der Zählung aus SEC-Daten
            "dividendenserie": ((CFG.get(t) or {}).get("serie") or {}).get("jahre") if ((CFG.get(t) or {}).get("serie") or {}).get("jahre") is not None else ((99 if dps_serie and streak >= len(dps_serie) - 1 and streak >= 9 else streak) if dps_serie else None),
            # Zahlweise: Zahlungen pro Jahr und die Monate, in denen gezahlt wird (Monate noch zu recherchieren, siehe zahlmonate)
            "zahlweise": {4: "vierteljährlich", 12: "monatlich", 2: "halbjährlich", 1: "jährlich"}.get((CFG.get(t) or {}).get("rhythmus")),
            "zahlmonate": (CFG.get(t) or {}).get("zahlmonate") or ZM.get(t),
            "nav_je_aktie": r2(ek / aktien, 2) if ek and aktien else None,
        })
        # Margen, EBITDA, Unternehmenswert, Bilanz, Altman-Z und Piotroski (SEC-Bilanz und GuV)
        bg, op, da, zins = g("bruttogewinn"), g("operatives_ergebnis"), g("abschreibungen"), g("zinsaufwand")
        st = g("steuern")
        op_ber = False
        if op is None and gew is not None and st is not None and zins is not None:
            op, op_ber = gew + st + abs(zins), True   # EBIT naeherungsweise: Gewinn + Steuern + Zinsaufwand
        A, ca, cl, L, inv, re_, sk = g("bilanzsumme"), g("umlaufvermoegen"), g("kurzfr_verbindl"), g("verbindlichkeiten"), g("vorraete"), g("gewinnruecklagen"), g("schulden_kurz")
        ebitda = op + abs(da) if op is not None and da is not None else None
        schulden_ges = (sch or 0) + (sk or 0) if sch is not None or sk is not None else None
        ev = bw + schulden_ges - (cash or 0) if bw and schulden_ges is not None else None
        ffo = gew + abs(da) if gew is not None and da is not None else None
        pf = PFLEGE.get(t, {})   # manuelle Werte gehen vor der Naeherung
        if pf.get("ffo_je_aktie") is not None and aktien:
            ffo = pf["ffo_je_aktie"] * aktien
        if pf.get("dividenden_gezahlt_mio") is not None:
            dg = -pf["dividenden_gezahlt_mio"] * 1e6
        P = lambda a, b, n=1: r2(a / b * 100, n) if a is not None and b else None
        X = lambda a, b, n=2: r2(a / b, n) if a is not None and b and b > 0 else None
        alt = None
        if all(v is not None for v in (ca, cl, re_, op, ums, L)) and A and L and bw:
            alt = r2(1.2 * (ca - cl) / A + 1.4 * re_ / A + 3.3 * op / A + 0.6 * bw / L + 1.0 * ums / A, 2)
        # Piotroski-F-Score: 9 Pruefungen gegen das Vorjahr
        pio = None
        e1 = (f["k"].get("umsatz") or [[None]])[-2][0] if len(f["k"].get("umsatz") or []) > 1 else None
        if e1 and A and gew is not None and ocf is not None:
            A1, n1, o1 = wert_am(f, "bilanzsumme", e1), wert_am(f, "gewinn", e1), wert_am(f, "operativer_cf", e1)
            if A1 and n1 is not None:
                lt1, ca1, cl1, sh1 = wert_am(f, "schulden_lang", e1), wert_am(f, "umlaufvermoegen", e1), wert_am(f, "kurzfr_verbindl", e1), wert_am(f, "aktien_verw", e1)
                bg1, u1 = wert_am(f, "bruttogewinn", e1), wert_am(f, "umsatz", e1)
                tests = [gew > 0, ocf > 0, gew / A > n1 / A1, ocf > gew,
                         (sch or 0) / A < (lt1 or 0) / A1 if lt1 is not None or sch is not None else None,
                         (ca / cl > ca1 / cl1) if ca and cl and ca1 and cl1 else None,
                         (aktien <= sh1 * 1.005) if aktien and sh1 else None,
                         (bg / ums > bg1 / u1) if bg and ums and bg1 and u1 else None,
                         (ums / A > u1 / A1) if ums and u1 else None]
                if sum(t is not None for t in tests) >= 7:
                    pio = sum(1 for t in tests if t)
        epsg5 = wachs(eps, vj("eps_verw", 5), 5)
        o.update({
            "bruttomarge": P(bg, ums, 1) if ums and ums > 0 else None, "operative_marge": P(op, ums, 1) if ums and ums > 0 else None,
            "ebitda_marge": P(ebitda, ums, 1) if ums and ums > 0 else None, "ebitda_usd": U(ebitda), "ev_usd": U(ev),
            "ev_ebitda": X(ev, ebitda, 1), "ev_umsatz": X(ev, ums, 2), "ev_fcf": X(ev, fcf, 1),
            "nettoschulden_ebitda": r2((schulden_ges - (cash or 0)) / ebitda, 2) if schulden_ges is not None and ebitda and ebitda > 0 else None,
            "zinsdeckung": X(op, abs(zins) if zins else None, 1), "zinsaufwand_usd": U(abs(zins) if zins is not None else None),
            "zins_ebitda": P(abs(zins) if zins is not None else None, ebitda) if ebitda and ebitda > 0 else None,
            "roa": P(gew, A), "roce": P(op, (A - cl) if A and cl is not None else None),
            "roic": P(op * 0.79 if op is not None else None, (schulden_ges or 0) + ek if ek else None),
            "schulden_bilanz": X(schulden_ges, A), "current_ratio": X(ca, cl), "quick_ratio": X((ca - (inv or 0)) if ca is not None else None, cl),
            "schulden_ges_usd": U(schulden_ges), "op_wachstum": wachs(op, vj("operatives_ergebnis")),
            "peg": r2((kurs / eps) / epsg5, 2) if eps and eps > 0 and epsg5 and epsg5 > 0 else None,
            "ffo_usd": U(ffo), "ffo_je_aktie": r2(ffo / aktien, 2) if ffo is not None and aktien else None,
            "kurs_ffo": X(kurs, ffo / aktien if ffo and aktien else None, 1),
            "ffo_ausschuettung": P(abs(dg) if dg else None, ffo, 0) if ffo and ffo > 0 else None,
            "altman_z": alt, "piotroski": pio, "ebit_berechnet": op_ber, "eps": r2(eps, 2),
        })
        # Ausblick der Firma (Prognose aus der Ergebnismeldung): Forward-KGV, erwartetes Wachstum, erwartete Dividendenrendite
        pr = PROG.get(t)
        if pr:
            gjj = int(gj[:4])
            def wahl(*arten):
                for a in arten:
                    c = [x for x in pr["prognosen"] if x["kennzahl"] == a and int(x["geschaeftsjahr"]) >= gjj]
                    if c:
                        return min(c, key=lambda x: int(x["geschaeftsjahr"]))
                return None
            pe_ = wahl("eps_bereinigt", "eps_gaap")
            # Manche Firmen (z. B. ADP) nennen nur das erwartete Wachstum des Gewinns je Aktie in Prozent:
            # dann den Gewinn je Aktie aus dem letzten Jahreswert hochrechnen, statt Prozent als Dollar zu lesen.
            if pe_ and str(pe_.get("einheit", "")).lower().startswith("proz"):
                if eps and eps > 0:
                    pe_ = dict(pe_, von=r2(eps * (1 + pe_["von"] / 100), 2), bis=r2(eps * (1 + pe_["bis"] / 100), 2),
                               kennzahl="eps_wachstum", wachstum=(pe_["von"], pe_["bis"]))
                else:
                    pe_ = None
            um_ = wahl("umsatz")
            uw_ = wahl("umsatzwachstum_proz", "organisches_wachstum_proz")
            dv_ = wahl("dividende_je_aktie")
            mid = lambda x: (x["von"] + x["bis"]) / 2
            fwd = {"datum": pr["datum"], "quelle": pr["quelle"]}
            if pe_ and mid(pe_) > 0:
                fwd.update({"eps_jahr": pe_["geschaeftsjahr"], "eps_von": pe_["von"], "eps_bis": pe_["bis"], "eps_art": ("hochgerechnet aus erwartetem Wachstum von %s bis %s %%" % pe_["wachstum"]) if pe_["kennzahl"] == "eps_wachstum" else ("bereinigt" if pe_["kennzahl"] == "eps_bereinigt" else "GAAP"),
                            "kgv_forward": r2(kurs / mid(pe_), 1), "eps_veraendert": pe_["veraendert"],
                            "eps_wachstum_erwartet": r2((mid(pe_) / eps - 1) * 100, 1) if eps and eps > 0 and pe_["kennzahl"] == "eps_gaap" else None})
            if um_ and ums:
                fwd.update({"umsatz_jahr": um_["geschaeftsjahr"], "umsatz_von": um_["von"], "umsatz_bis": um_["bis"],
                            "umsatz_wachstum_erwartet": r2((mid(um_) / ums - 1) * 100, 1)})
            elif uw_:
                fwd.update({"umsatz_jahr": uw_["geschaeftsjahr"], "umsatz_wachstum_von": uw_["von"], "umsatz_wachstum_bis": uw_["bis"]})
            if dv_ and kurs:
                fwd.update({"dividende_jahr": dv_["geschaeftsjahr"], "dividende_erwartet": mid(dv_), "rendite_erwartet": r2(mid(dv_) / kurs * 100, 2)})
            if len(fwd) > 2:
                o["prognose"] = fwd
        out[t] = o
    # BDCs: Quartalszahlen aus data/bdc.json + Kurs -> Kurs/NAV, NII-Rendite, Dividendendeckung
    try:
        BDC = json.load(open("data/bdc.json", encoding="utf-8")).get("firmen", {})
    except Exception:
        BDC = {}
    try:
        FMPK = json.load(open("data/bdc-kurse-fmp.json", encoding="utf-8")).get("kurse", {})
    except Exception:
        FMPK = {}
    # Ersatz: eigene BDC-Liste (Google Sheet), nur wenn FMP fuer den Ticker keinen Kurs liefert
    try:
        SHEETK = json.load(open("data/bdc-kurse-sheet.json", encoding="utf-8")).get("kurse", {})
    except Exception:
        SHEETK = {}
    for t, b in BDC.items():
        qs = [q for q in b.get("quartale", []) if q.get("nav_je_aktie")]
        z = isin.get(t)
        if not qs:
            continue
        fk = None
        if isinstance(z, dict) and z["isin"] in kurse["k"]:
            k_eur, veraend, kw = kurse["k"][z["isin"]][:3]
            if kw != "EUR" or "USD" not in rate:
                continue
            boerse = kurse["k"][z["isin"]][3] if len(kurse["k"][z["isin"]]) > 3 else "DETR"
            kusd = k_eur * rate["USD"]
        else:
            # Nur US-Listung: Kurs aus dem FMP-Abruf (USD); Aktienzahl, Dividenden und NAV kommen aus den SEC-Daten
            fk = FMPK.get(t)
            if fk and fk.get("kurs"):
                boerse = fk.get("boerse") or "US"
            else:
                fk = SHEETK.get(t)
                boerse = "Eigene Liste"
            if not fk or not fk.get("kurs") or "USD" not in rate:
                continue
            kusd = float(fk["kurs"]); k_eur = kusd / rate["USD"]; veraend = None
        q = qs[-1]
        nav = q["nav_je_aktie"]
        nii = q.get("nii_bereinigt_je_aktie") or q.get("nii_je_aktie")
        reg, zus = q.get("dividende_regulaer") or 0, q.get("dividende_zusatz") or 0
        alt = next((x for x in reversed(qs[:-1]) if x["periode_ende"] <= str(int(q["periode_ende"][:4]) - 1) + q["periode_ende"][4:]), None)
        o = out.setdefault(t, {"isin": z["isin"] if isinstance(z, dict) else None, "name": b.get("name", t), "sektor": "BDC", "waehrung": "USD", "datum": tag,
                               "kurs_eur": round(k_eur, 4), "veraenderung": veraend, "kurs_usd": r2(kusd),
                               "boerse": {"DETR": "Xetra", "DGAT": "Tradegate", "DFRA": "Frankfurt"}.get(boerse, boerse)})
        o["sektor"] = "BDC"
        if b.get("aktien") and not o.get("boersenwert_usd"):
            o["boersenwert_usd"] = round(kusd * b["aktien"]); o["boersenwert_eur"] = round(k_eur * b["aktien"])
        o["bdc"] = {
            "quartal": q["periode_ende"], "nav": nav, "kurs_nav": r2(kusd / nav, 2),
            "nii": nii, "nii_rendite": r2(nii * 4 / kusd * 100, 2) if nii else None,
            "dividende_regulaer": reg or None, "dividende_zusatz": zus or None,
            "rendite": r2(reg * 4 / kusd * 100, 2) if reg else None, "rendite_inkl_zusatz": r2((reg + zus) * 4 / kusd * 100, 2) if reg or zus else None,
            "deckung": r2(nii / reg * 100, 0) if nii and reg else None,
            "nav_1j": r2((nav / alt["nav_je_aktie"] - 1) * 100, 1) if alt and alt.get("nav_je_aktie") else None,
            "non_accrual": q.get("non_accrual_fv_proz") or None, "verschuldung": q.get("verschuldung_netto") or None,
            "portfolio_mio": q.get("portfolio_mio") or None, "quelle": q.get("quelle"),
            "verlauf": [[x["periode_ende"], x.get("nav_je_aktie"), x.get("nii_bereinigt_je_aktie") or x.get("nii_je_aktie"), x.get("dividende_regulaer")] for x in qs]}
        # Fuer den Screener: allgemeine Felder mit BDC-Werten fuellen
        if not o["bdc"]["rendite"] and kusd:
            # Letzte bekannte Quartalsdividende x 4, wenn das aktuelle Quartal noch nicht erfasst ist
            letzte = [x[3] for x in o["bdc"]["verlauf"] if x[3]]
            if letzte:
                o["bdc"]["rendite"] = r2(letzte[-1] * 4 / kusd * 100, 2)
                o["bdc"]["rendite_geschaetzt"] = True
        o["rendite"] = o.get("rendite") or o["bdc"]["rendite"]
        o["kbv"] = o["bdc"]["kurs_nav"]
        o["nav_je_aktie"] = nav
        o["schulden_ek"] = o["bdc"]["verschuldung"] or o.get("schulden_ek")
    asien_werte(out, rate, tag)
    idx_werte(out, rate, tag)
    dividenden_korrektur(out)
    zahlungen_zwoelf_monate(out, alle)
    modellwerte(out)
    ohne_kurs(out, rate)
    boersenwert_normalisieren(out)
    finanzwerte_markieren(out)
    boersenwert_pruefen(out)
    json.dump({"stand": tag, "hinweis": "Vergleich der Investor-Relations-Cashflow-Werte mit den SEC-Daten, sobald beide denselben Zeitraum haben. Bei Abweichung gilt der IR-Wert.", "firmen": IRPRUEF},
              open("data/ir-pruefung.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    import umbenennung  # Anzeigenamen umbenannter Firmen (Omterra)
    for _t, _v in out.items():
        if isinstance(_v, dict) and _v.get("name"):
            _v["name"] = umbenennung.name_fuer(_t, _v["name"])
    json.dump({"stand": tag, "ezb_kurs_vom": fx_tag,
               "hinweis": "Kurs: Xetra-Schluss (Deutsche Börse, 15 Min. verzögert). Kennzahlen: letztes Geschäftsjahr laut SEC-Bericht; Kurs per EZB-Referenzkurs in die Berichtswährung umgerechnet.",
               "werte": out}, open("data/kennzahlen.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print(len(out), "Aktien mit Kennzahlen, Stand", tag)
    for t in ("KO", "MSFT", "O", "SAP", "JNJ", "ASML"):
        print(t, out.get(t))


def ohne_kurs(out, rate):
    """Firmen mit Jahreszahlen, aber ohne deutschen Boersenkurs (Brasilien/CVM, Kanada/Mexiko/SEC, Korea/DART ...):
    nur kursunabhaengige Kennzahlen aus dem letzten Geschaeftsjahr; Kurs, Boersenwert, KGV, Rendite bleiben leer.
    USD-Betraege mit EZB-Referenzkurs umgerechnet (fx_quelle). Markiert mit ohne_kurs=True."""
    import datetime
    def w(f, k, e):
        return wert_am(f, k, e)
    try:
        _l = json.load(open("data/latam-kurse-sheet.json", encoding="utf-8"))
        LATAM = _l.get("kurse") or {}
        _m = re.match(r"(\d{2})\.(\d{2})\.(\d{4})", str(_l.get("stand", "")))
        LATAM_STAND = f"{_m.group(3)}-{_m.group(2)}-{_m.group(1)}" if _m else None
    except Exception:
        LATAM, LATAM_STAND = {}, None
    try:   # Kurse aus der eigenen Asien-Liste (Taiwan u. a.) für Firmen ohne Kurs an einer deutschen Börse
        _a = json.load(open("data/asien-kurse-sheet.json", encoding="utf-8"))
        ASIA = _a.get("firmen") or {}
        _m = re.match(r"(\d{2})\.(\d{2})\.(\d{4})", str(_a.get("stand", "")))
        ASIA_STAND = f"{_m.group(3)}-{_m.group(2)}-{_m.group(1)}" if _m else None
    except Exception:
        ASIA, ASIA_STAND = {}, None
    _isins_out = {v.get("isin") for v in out.values() if v.get("isin")}
    for pf in sorted(glob.glob("data/americas/firma/*.json")) + sorted(glob.glob("data/asien/firma/*.json")) + sorted(glob.glob("data/esef/firma/*.json")):
        t = os.path.basename(pf)[:-5]
        if t.startswith("_") or t in out:
            continue
        try:
            f = json.load(open(pf, encoding="utf-8"))
        except Exception:
            continue
        if f.get("isin") and f["isin"] in _isins_out:
            continue   # gleiche Firma ist schon mit Kurs und neueren Zahlen drin (z. B. Polen: Kuerzel .WA statt ISIN)
        gj = f.get("gj")
        if not gj or not f.get("k"):
            continue
        wae = f.get("w") or "USD"
        usd = 1.0 if wae == "USD" else ((rate["USD"] / rate[wae]) if wae in rate else (rate.get("USD") if wae == "EUR" else None))
        U = lambda v: None if v is None or usd is None else round(v * usd)
        ums, gew, ek = w(f, "umsatz", gj), w(f, "gewinn", gj), w(f, "eigenkapital", gj)
        ocf, cx, bs = w(f, "operativer_cf", gj), w(f, "capex", gj), w(f, "bilanzsumme", gj)
        op, dg = w(f, "operatives_ergebnis", gj), w(f, "dividenden_gezahlt", gj)
        sk, sl = w(f, "schulden_kurz", gj), w(f, "schulden_lang", gj)
        uv, kv = w(f, "umlaufvermoegen", gj), w(f, "kurzfr_verbindl", gj)
        eps = w(f, "eps_verw", gj) or w(f, "eps_ber", gj)
        dps = w(f, "dividende_je_aktie", gj) or w(f, "dividende_je_aktie_ber", gj)
        fcf = ocf - abs(cx) if ocf is not None and cx is not None else None
        schulden = (sk or 0) + (sl or 0) if sk is not None or sl is not None else None
        r = f["k"].get("umsatz") or []
        def wachs(reihe, n):
            if len(reihe) > n and reihe[-1][0] == gj and reihe[-1 - n][1] and reihe[-1][1] and reihe[-1 - n][1] > 0 and reihe[-1][1] > 0:
                return round(((reihe[-1][1] / reihe[-1 - n][1]) ** (1 / n) - 1) * 100, 1)
            return None
        g = f["k"].get("gewinn") or []
        e_r = f["k"].get("eps_verw") or []
        o = {"isin": f.get("isin"), "kurs_eur": None, "boerse": None, "datum": None, "waehrung": wae, "gj": gj[:4],
             "name": f.get("n") or t, "sektor": f.get("sektor") or None, "land": f.get("land"), "ohne_kurs": True,
             "quelle_jahreszahlen": f.get("quelle"), "fx_quelle": "EZB-Referenzkurs" if wae != "USD" else None,
             "eps": r2(eps, 4), "dividende": r2(dps, 4),
             "ausschuettung": r2(dps / eps * 100, 0) if dps and eps and eps > 0 else (r2(abs(dg) / gew * 100, 0) if dg and gew and gew > 0 else None),
             "nettomarge": r2(gew / ums * 100, 1) if gew is not None and ums else None,
             "operative_marge": r2(op / ums * 100, 1) if op is not None and ums else None,
             "roe": r2(gew / ek * 100, 1) if gew is not None and ek and ek > 0 else None,
             "roa": r2(gew / bs * 100, 1) if gew is not None and bs else None,
             "schulden_ek": r2(schulden / ek, 2) if schulden is not None and ek and ek > 0 else None,
             "current_ratio": r2(uv / kv, 2) if uv and kv else None,
             "capex_umsatz": r2(abs(cx) / ums * 100, 1) if cx is not None and ums else None,
             "fcf_ausschuettung": r2(abs(dg) / fcf * 100, 0) if dg and fcf and fcf > 0 else None,
             "umsatz_wachstum": wachs(r, 1), "umsatz_wachstum_3j": wachs(r, 3), "umsatz_wachstum_5j": wachs(r, 5),
             "gewinn_wachstum": wachs(g, 1), "gewinn_wachstum_5j": wachs(g, 5), "eps_wachstum": wachs(e_r, 1),
             "umsatz_usd": U(ums), "gewinn_usd": U(gew), "ocf_usd": U(ocf), "fcf_usd": U(fcf), "capex_usd": U(abs(cx) if cx is not None else None),
             "ek_usd": U(ek), "dividenden_usd": U(abs(dg) if dg is not None else None), "schulden_ges_usd": U(schulden)}
        if f.get("land") == "BR" and f["k"].get("jcp_gezahlt"):
            o["jcp_usd"] = U(w(f, "jcp_gezahlt", gj))
        # Brasilien (Kurs in BRL, B3) und Kanada (US-Notierung in USD): Kurs aus der eigenen Liste (Google Sheet, data/latam-kurse-sheet.json)
        kb = LATAM.get(t)
        pc = (kb or {}).get("waehrung") or ("BRL" if t.endswith(".SA") else ("USD" if f.get("land") == "CA" else None))
        ka = ASIA.get(t)
        if not (kb and pc) and ka and ka.get("kurs") and (ka.get("waehrung") or "") in ("TWD", "HKD", "CNY", "KRW", "JPY", "SGD", "AUD"):
            kb, pc = {"kurs": ka["kurs"]}, ka["waehrung"]   # Heimatbörsen-Kurs aus der Asien-Liste
        if kb and pc and kb.get("kurs") and kb["kurs"] > 0 and pc in rate and wae in rate:
            k_eur = kb["kurs"] / rate[pc]
            k = k_eur * rate[wae]      # Kurs in der Waehrung der Jahreszahlen (Dividende und Gewinn je Aktie)
            o["kurs_eur"] = r2(k_eur, 2); o["kurs_heimat"] = kb["kurs"]
            o["datum"] = LATAM_STAND if t in LATAM else ASIA_STAND
            o["boerse"] = {"BRL": "B3", "USD": "US-Börse", "CAD": "Toronto", "MXN": "Mexiko-Stadt"}.get(pc, "Heimatbörse") if t in LATAM else "Heimatbörse"
            o["ohne_kurs"] = False
            if eps and eps > 0:
                o["kgv"] = r2(k / eps, 1) if k / eps < 200 else None
                if gew and gew > 0:
                    o["boersenwert_eur"] = round(k_eur * (gew / eps))
            n = aktienzahl(w(f, "aktien_verw", gj), gew, eps)
            if n and not t.endswith("11.SA"):      # Brasilien: Kürzel mit 11 sind Pakete aus mehreren Aktien
                o["boersenwert_eur"] = round(k_eur * n)
            elif t.endswith("11.SA"):
                o.pop("boersenwert_eur", None)
            if o.get("boersenwert_eur"):
                o["boersenwert_usd"] = round(o["boersenwert_eur"] * rate["USD"])
                cash = w(f, "liquide_mittel", gj)
                if schulden is not None:
                    o["cash_usd"] = U(cash)
                    o["ev_usd"] = o["boersenwert_usd"] + U(schulden) - (U(cash) or 0)
            # Rendite: Dividende je Aktie, sonst aus Ausschuettungsquote x EPS (Dividenden und JCP des letzten Geschaeftsjahrs)
            d = dps or (eps * o["ausschuettung"] / 100 if eps and eps > 0 and o.get("ausschuettung") else None)
            if d and d > 0 and int(gj[:4]) >= DR.aeltestes_jahr(datetime.date.today()):
                rd = r2(d / k * 100, 2)
                if 0 < rd <= 15:
                    o["rendite"] = rd; o["rendite_basis"] = "letztes Geschäftsjahr" + (" (Dividende je Aktie)" if dps else " (Dividenden und Zinsen auf Eigenkapital, brutto)")
        out[t] = o


def dividenden_korrektur(out):
    """Ab 17.11.2026: Dividendenrendite auf Basis der aktuellen REGULAEREN Dividende x Zahlungen pro Jahr.
    Sonder- und Zusatzdividenden stehen getrennt (dividende_sonder, rendite_sonder) und zaehlen nicht zur Rendite.
    Quellen in dieser Reihenfolge: 1. data/dividenden-korrekturen.json (recherchiert: Kuerzungen, Aussetzungen, Zusatzdividenden),
    2. beschlossene Dividende aus den Pressemitteilungen (data/dividenden-termine.json, hoechstens 400 Tage alt),
    3. recherchierter Betrag je Zahlung aus data/dividendenseiten.json (serie.betrag).
    Danach Plausibilitaet: veraltete Geschaeftsjahre (aelter als zwei Jahre) und Renditen ueber 15 % (ausser BDCs) fallen weg."""
    import datetime as _dt
    heute = _dt.date.today()
    def lade(p, k):
        try:
            return json.load(open(p, encoding="utf-8")).get(k, {})
        except Exception:
            return {}
    KORR = lade("data/dividenden-korrekturen.json", "firmen")
    TER = lade("data/dividenden-termine.json", "firmen")
    CFG = {f["sym"]: f for f in (lade("data/dividendenseiten.json", "firmen") or [])}
    QUARTAL = lade("data/sec/quartal.json", "firmen")
    def alter(d):
        try:
            return (heute - _dt.date.fromisoformat(str(d)[:10])).days
        except ValueError:
            return 9999
    def rhythmus_aus(liste):
        tage = sorted(t["zahltag"] for t in liste if t.get("zahltag"))
        if len(tage) < 2:
            return None
        ab = [(_dt.date.fromisoformat(b) - _dt.date.fromisoformat(a)).days for a, b in zip(tage, tage[1:])]
        m = sorted(ab)[len(ab) // 2]
        return 12 if m < 45 else 4 if m < 135 else 2 if m < 270 else 1
    zahl = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    for t, o in out.items():
        kurs = o.get("kurs_usd") if o.get("waehrung") == "USD" else None
        reg = rh = sonder = None; quelle = None
        ko, cf = KORR.get(t), CFG.get(t)
        if ko and not ko.get("regulaer") and not ko.get("ausgesetzt"):   # reiner Hinweis (z. B. fcf_hinweis) darf die aktuelle Dividende nicht blockieren
            for feld, wert in (ko.get("felder") or {}).items():
                o[feld] = wert
            ko = None
        for feld, wert in ((ko or {}).get("felder") or {}).items():   # belegte Einzelkorrekturen, z. B. Wachstum ohne Corona-Basisjahr, auch bei Nicht-USD-Werten
            o[feld] = wert
        ter = [x for x in TER.get(t, []) if x.get("waehrung", "USD") == "USD"]
        regs = sorted([x for x in ter if x.get("art") == "regulaer"], key=lambda x: x.get("meldung") or x.get("ex_tag") or "")
        sond = [x for x in ter if x.get("art") == "sonder" and alter(x.get("meldung") or x.get("ex_tag")) <= 365]
        if ko:
            reg, rh, sonder, quelle = ko.get("regulaer"), ko.get("rhythmus"), ko.get("sonder_jahr"), "korrektur"
            if ko.get("ausgesetzt"):
                o.update({"dividende": 0, "rendite": 0, "dividende_basis": "ausgesetzt", "dividende_hinweis": ko.get("text"), "ausschuettung": 0})
                continue
        elif regs and alter(regs[-1].get("meldung") or regs[-1].get("ex_tag")) <= 400:
            reg, rh = DR.beschluss_waehlen([x for x in regs if alter(x.get("meldung") or x.get("ex_tag")) <= 400], (cf or {}).get("rhythmus") or rhythmus_aus(regs), o.get("dividende")); quelle = "beschluss"
            if not reg:
                print(f"  {t}: Dividendenbeschluss {regs[-1]['betrag']} passt nicht zum letzten Geschäftsjahr, nicht verwendet")
        elif cf and (cf.get("serie") or {}).get("betrag"):
            reg, rh, quelle = cf["serie"]["betrag"], cf.get("rhythmus"), "recherche"
        elif kurs and not o.get("bdc") and zahl(o.get("dividende")):   # alle übrigen US-Werte: letzte Quartalsdividende aus dem SEC-Bericht x 4
            j = DR.jahresbetrag_aus_quartalen(((QUARTAL.get(t) or {}).get("quartale") or {}).get("dividende_je_aktie"), o["dividende"], heute)
            if j:
                reg, rh, quelle = j / 4, 4, "quartalsbericht"
        if sonder is None and sond:
            sonder = sum(x["betrag"] for x in sond)
        if sonder is None and cf and (cf.get("sonder") or {}).get("betrag_jahr"):
            sonder = cf["sonder"]["betrag_jahr"]
        if reg and rh and kurs:
            dps = reg * rh
            eps = kurs / o["kgv"] if zahl(o.get("kgv")) and o["kgv"] > 0 else None
            o.update({"dividende": round(dps, 4), "rendite": r2(dps / kurs * 100), "dividende_basis": "aktuell", "dividende_quelle": quelle})
            if eps:
                o["ausschuettung"] = r2(dps / eps * 100, 0)
            if ko and ko.get("text"):
                o["dividende_hinweis"] = ko["text"]
            if ko and isinstance(ko.get("balken"), dict):   # angekündigte Jahresdividenden als eigene Balken im Diagramm
                o["dividende_balken"] = {str(j): v for j, v in sorted(ko["balken"].items())}
            if ko:   # Kürzung/Erhöhung: FCF-Ausschüttung auf die aktuelle Dividende, Wachstum aus der Recherche
                st = o.get("boersenwert_usd") / kurs if zahl(o.get("boersenwert_usd")) else None
                if st and zahl(o.get("fcf_usd")) and o["fcf_usd"] > 0:
                    o["fcf_ausschuettung"] = r2(dps * st / o["fcf_usd"] * 100, 0)
                if zahl(ko.get("div_wachstum_5j")):
                    o["div_wachstum_5j"] = ko["div_wachstum_5j"]
            b = o.get("bdc")
            if b and not b.get("dividende_regulaer"):   # BDC-Auslesung ohne regulaere Dividende (z. B. Monatszahler): ergaenzen
                q = reg * rh / 4
                b.update({"dividende_regulaer": round(q, 4), "rendite": r2(dps / kurs * 100, 2), "rendite_geschaetzt": False})
                if b.get("nii"):
                    b["deckung"] = r2(b["nii"] / q * 100, 0)
        if sonder and kurs:
            o["dividende_sonder"] = round(sonder, 4)
            o["rendite_sonder"] = r2(sonder / kurs * 100)
            if o.get("bdc") and not o["bdc"].get("dividende_zusatz"):
                o["bdc"]["dividende_zusatz"] = round(sonder / 4, 4)
                o["bdc"]["rendite_inkl_zusatz"] = r2((o["dividende"] + sonder) / kurs * 100, 2) if zahl(o.get("dividende")) else None
        # Plausibilitaet
        if o.get("dividende_basis") != "aktuell":
            gj = str(o.get("gj") or "")
            if gj[:4].isdigit() and int(gj[:4]) < DR.aeltestes_jahr(heute) and zahl(o.get("rendite")):
                print(f"  {t}: Dividende aus Geschaeftsjahr {gj} veraltet, ausgeblendet")
                o.update({"dividende": None, "rendite": None, "ausschuettung": None})
            elif zahl(o.get("rendite")) and o["rendite"] > 15 and not o.get("bdc") and o.get("sektor") != "BDC":
                print(f"  {t}: Rendite {o['rendite']} % unplausibel, ausgeblendet")
                o.update({"dividende": None, "rendite": None})
            elif zahl(o.get("rendite")) and o["rendite"] > 10 and o.get("waehrung") in ("JPY", "KRW"):
                print(f"  {t}: Rendite {o['rendite']} % unplausibel (Asien), ausgeblendet")
                o.update({"dividende": None, "rendite": None})
            elif o.get("bdc") and o["bdc"].get("rendite"):
                o["rendite"] = o["bdc"]["rendite"]   # BDCs: regulaere Quartalsdividende statt SEC-Summe mit Zusatzdividenden


def zahlungen_zwoelf_monate(out, alle):
    """Verschobene Zahltage ausgleichen: sonst stehen fünf oder drei Quartalszahlungen gegen zwölf Monate Cashflow."""
    n = []
    for t, o in out.items():
        if o.get("dividende_basis") != "aktuell" or o.get("dividende_sonder"):   # nur mit belegter laufender Dividende
            continue
        if o.get("cf_basis") != "ttm" or o.get("waehrung") != "USD" or not o.get("dividenden_usd") or not o.get("dividende") or not o.get("boersenwert_usd") or not o.get("kurs_usd"):
            continue
        jahr = ((alle.get(t) or {}).get("k", {}).get("dividenden_gezahlt") or [[None, None]])[-1][1]
        neu = DR.zahlungen_glaetten(o["dividenden_usd"], o["dividende"] * o["boersenwert_usd"] / o["kurs_usd"], jahr)
        if neu == abs(o["dividenden_usd"]):
            continue
        o["dividenden_usd"], o["dividenden_geglaettet"] = round(neu), True
        for feld, basis in (("fcf_ausschuettung", "fcf_usd"), ("ocf_ausschuettung", "ocf_usd"), ("ffo_ausschuettung", "ffo_usd")):
            if o.get(feld) is not None and o.get(basis) and o[basis] > 0:
                o[feld] = r2(neu / o[basis] * 100, 0)
        n.append(t)
    print(len(n), "Firmen mit verschobenen Dividendenzahlungen ausgeglichen:", " ".join(n))


def modellwerte(out):
    """Modellwert-Spanne je Aktie in USD aus bis zu fuenf einfachen Modellen (eigene Berechnung, kein Kursziel).
    Nur Modelle mit vorhandenen Daten; mindestens zwei noetig, Ausreisser (ueber 3x Kurs) fallen weg."""
    ZINS, G2, JAHRE = 0.08, 0.025, 5
    de = lambda s: re.sub(r"(\d)\.(\d)", r"\1,\2", s)
    ohne_fcf = ("Financial Services", "Real Estate", "BDC")
    for k in out.values():
        for z in ("modellwert_usd", "modellwert_min_usd", "modellwert_max_usd", "modellwert_potenzial", "fair_quote", "modellwert_anzahl", "modellwert_modelle", "erw_rendite"):
            k.pop(z, None)
        kurs = k.get("kurs_usd")
        zahl = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
        if not zahl(kurs) or kurs <= 0:
            continue
        sek = k.get("sektor") or ""
        bdc = bool(k.get("bdc")) or sek == "BDC"
        # Erwartete Jahresrendite bei gleichbleibendem KGV: Dividendenrendite + Gewinnwachstum (5 Jahre), ohne Bewertungsaenderung
        if zahl(k.get("rendite")) and zahl(k.get("gewinn_wachstum_5j")) and not bdc and sek not in ("Real Estate", "Financial Services"):
            k["erw_rendite"] = round(k["rendite"] + k["gewinn_wachstum_5j"], 1)
        po = k.get("ffo_ausschuettung") if sek == "Real Estate" and zahl(k.get("ffo_ausschuettung")) else k.get("ausschuettung")
        if sek == "Real Estate" and zahl(k.get("ffo_ausschuettung")):   # REITs: Ausschüttung auf FFO statt auf Gewinn
            k["ausschuettung"] = k["ffo_ausschuettung"]
            k["ausschuettung_basis"] = "FFO"
        elif bdc and zahl((k.get("bdc") or {}).get("deckung")) and k["bdc"]["deckung"] > 0:   # BDCs: Ausschuettung auf das Nettoanlageergebnis (NII) statt auf den Gewinn
            k["ausschuettung"] = r2(10000 / k["bdc"]["deckung"], 0)
            k["ausschuettung_basis"] = "NII"
        m = []
        eps = kurs / k["kgv"] if zahl(k.get("kgv")) and k["kgv"] > 0 else None       # Gewinn je Aktie in USD
        nav = kurs / k["kbv"] if zahl(k.get("kbv")) and k["kbv"] > 0 else None       # Buchwert je Aktie in USD
        dps = k["rendite"] / 100 * kurs if zahl(k.get("rendite")) and k["rendite"] > 0 else None
        # 1) Dividenden-Diskontierung, zweistufig (5 Jahre Wachstum der letzten 5 Jahre, maximal 10 %, danach 2,5 %)
        if dps and zahl(k.get("div_wachstum_5j")) and not (zahl(po) and po > 100):
            g = min(max(k["div_wachstum_5j"], 0), 10) / 100
            v = sum(dps * (1 + g) ** i / (1 + ZINS) ** i for i in range(1, JAHRE + 1))
            v += dps * (1 + g) ** JAHRE * (1 + G2) / (ZINS - G2) / (1 + ZINS) ** JAHRE
            m.append(("Dividenden-Diskontierung", v, de("Dividende %.2f USD, Wachstum %.1f %% pro Jahr für 5 Jahre, danach 2,5 %%, Zins 8 %%" % (dps, g * 100))))
        # 2) Graham-Zahl
        if eps and nav and sek not in ("Real Estate",) and not bdc and eps > 0:
            m.append(("Graham-Zahl", (22.5 * eps * nav) ** 0.5, de("Wurzel aus 22,5 x Gewinn %.2f USD x Buchwert %.2f USD je Aktie" % (eps, nav))))
        # 3) Free-Cashflow-Rendite 5 %
        if sek not in ohne_fcf and not bdc and zahl(k.get("fcf_usd")) and k["fcf_usd"] > 0 and zahl(k.get("boersenwert_usd")) and k["boersenwert_usd"] > 0:
            fps = k["fcf_usd"] / (k["boersenwert_usd"] / kurs)
            m.append(("Free-Cashflow-Rendite", fps / 0.05, de("Free Cashflow %.2f USD je Aktie bei 5 %% Zielrendite" % fps)))
        # 4) Gewinnwachstum (Lynch): faires KGV = Gewinnwachstum 5 Jahre, begrenzt auf 8 bis 25
        if eps and zahl(k.get("gewinn_wachstum_5j")) and not bdc and sek != "Real Estate":
            fk = min(max(k["gewinn_wachstum_5j"], 8), 25)
            m.append(("Gewinnwachstum", eps * fk, de("Gewinn %.2f USD x faires KGV %.1f (Gewinnwachstum 5 Jahre, begrenzt 8 bis 25)" % (eps, fk))))
        # 5) Immobilien: FFO x 16, BDC: Substanzwert (NAV)
        if sek == "Real Estate" and zahl(k.get("ffo_je_aktie")) and k["ffo_je_aktie"] > 0:
            m.append(("FFO-Multiplikator", k["ffo_je_aktie"] * 16, de("FFO %.2f USD je Aktie x 16" % k["ffo_je_aktie"])))
        if bdc and nav:
            m.append(("Substanzwert", nav, de("NAV je Aktie %.2f USD (Faktor 1,0)" % nav)))
        m = [x for x in m if 0 < x[1] <= 3 * kurs]
        if len(m) < 2:
            continue
        w = sorted(x[1] for x in m)
        mitte = (w[len(w) // 2] if len(w) % 2 else (w[len(w) // 2 - 1] + w[len(w) // 2]) / 2)
        k.update({"modellwert_usd": round(mitte, 2), "modellwert_min_usd": round(w[0], 2), "modellwert_max_usd": round(w[-1], 2),
                  "modellwert_potenzial": round((mitte / kurs - 1) * 100, 1), "fair_quote": round(kurs / mitte * 100, 1), "modellwert_anzahl": len(m),
                  "modellwert_modelle": [[a, round(b, 2), c] for a, b, c in m]})


if __name__ == "__main__":
    main()
# Stand 12.11.2026: DAX-Zusatzdaten (Cashflow, Bilanz) eingebunden
