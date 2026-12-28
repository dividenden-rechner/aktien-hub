"""Ranglisten fuer den Newsletter (typ: evergreen), erzeugt aus den Hub-Daten (data/kennzahlen.json).

Jede Liste: Top 10 nach einer Kennzahl in einer Region (USA, Europa, einzelne Laender, Japan). Je Firma ein eigener Text mit
Geschaeftsmodell (data/firma-profile.json und data/firma-profile-ranglisten.json), letztem Jahr und fuenf Jahren.
Aufruf: python3 tools/build_ranglisten.py ; danach tools/build_magazin.py (baut /ranglisten/<slug>/ und die Uebersicht).
Indonesien und Brasilien sind ausgeschlossen, ebenso Kleinfirmen (Mindest-Boersenwert je Region).
"""
import datetime, glob, hashlib, json, os, random, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_evergreen as E
from build_evergreen import mrd, firma_zelle, tabelle, einmalig, EUROPA, MONATE, ZM

_orig_anzeige = E.anzeige_name
_SUFFIX = re.compile(r"[,\s]+(co\.?,?\s*ltd\.?|ltd\.?|limited|inc\.?|incorporated|corporation|corp\.?|plc|p\.l\.c\.|ag|se|s\.a\.|sa|n\.v\.|nv|asa|ab|aktiebolag|s\.p\.a\.|a/s|company|holdings?|\(publ\)|group)$", re.I)


def anzeige_name(n):
    n = _orig_anzeige(n or "")
    n = re.sub(r"\s+", " ", n.replace("\xa0", " ")).strip()
    n = re.sub(r"\s*/[a-z]{2}/?$", "", n, flags=re.I)
    for _ in range(3):
        m = _SUFFIX.search(n)
        if m and len(n[:m.start()]) >= 2:
            n = n[:m.start()].rstrip(", ")
    return n


E.anzeige_name = anzeige_name


def de(v, n=1):
    return "–" if v is None else E.de(v, n)


ROOT = E.ROOT
os.chdir(ROOT)
HEUTE = datetime.date.today()
MONATE_LANG = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]
STAND = f"{MONATE_LANG[HEUTE.month - 1]} {HEUTE.year}"
ORDNER = f"content/magazin/9200_{HEUTE.isoformat()}"

LAND = {"US": "den USA", "DE": "Deutschland", "FR": "Frankreich", "GB": "Großbritannien", "CH": "der Schweiz", "NL": "den Niederlanden",
        "SE": "Schweden", "ES": "Spanien", "IT": "Italien", "JP": "Japan", "NO": "Norwegen", "DK": "Dänemark", "FI": "Finnland",
        "BE": "Belgien", "AT": "Österreich", "IE": "Irland", "LU": "Luxemburg", "PT": "Portugal", "KR": "Südkorea", "PL": "Polen", "GR": "Griechenland"}
LAND_N = {"US": "USA", "DE": "Deutschland", "FR": "Frankreich", "GB": "Großbritannien", "CH": "Schweiz", "NL": "Niederlande", "SE": "Schweden",
          "ES": "Spanien", "IT": "Italien", "JP": "Japan", "NO": "Norwegen", "DK": "Dänemark", "FI": "Finnland", "BE": "Belgien", "AT": "Österreich",
          "IE": "Irland", "LU": "Luxemburg", "PT": "Portugal", "KR": "Südkorea", "PL": "Polen", "GR": "Griechenland"}
NORD = {"SE", "NO", "DK", "FI"}
# Region: key -> (Name im Titel, Laender, Mindest-Boersenwert in Euro, Text "aus ...", Gruppe)
REGION = {
    "welt": ("weltweit", EUROPA | {"US", "JP"}, 10e9, "aus den USA, Europa und Japan"),
    "usa": ("USA", {"US"}, 10e9, "aus den USA"),
    "europa": ("Europa", EUROPA, 5e9, "aus Europa"),
    "de": ("Deutschland", {"DE"}, 3e9, "aus Deutschland"),
    "fr": ("Frankreich", {"FR"}, 3e9, "aus Frankreich"),
    "gb": ("Großbritannien", {"GB"}, 3e9, "aus Großbritannien"),
    "ch": ("Schweiz", {"CH"}, 3e9, "aus der Schweiz"),
    "nl": ("Niederlande", {"NL"}, 3e9, "aus den Niederlanden"),
    "se": ("Schweden", {"SE"}, 3e9, "aus Schweden"),
    "es": ("Spanien", {"ES"}, 3e9, "aus Spanien"),
    "it": ("Italien", {"IT"}, 3e9, "aus Italien"),
    "nord": ("Skandinavien", NORD, 3e9, "aus Schweden, Norwegen, Dänemark und Finnland"),
    "jp": ("Japan", {"JP"}, 5e9, "aus Japan"),
}

P = {}
for f in ("data/firma-profile.json", "data/firma-profile-ranglisten.json"):
    if os.path.exists(f):
        for k, v in json.load(open(f, encoding="utf-8")).get("firmen", {}).items():
            if v.get("text"):
                P[k] = v["text"]
BR = json.load(open("data/firmen-branchen.json", encoding="utf-8")).get("firmen", {})
FEHLT = set()


def zm_info(s, r):
    return E._zahlmonate_n(s, r) if hasattr(E, "_zahlmonate_n") else (None, [])


def lade(mit_bdc=False):
    """Die Firmen für die Ranglisten. mit_bdc: BDCs ohne Jahresdividende zulassen (nur für die BDC-Liste)."""
    W = json.load(open("data/kennzahlen.json", encoding="utf-8"))["werte"]
    bdc_daten(W)
    out = {}
    for s, r in W.items():
        if r.get("name") and ((r.get("dividende") or 0) > 0 or (mit_bdc and r.get("bdc"))) and r.get("land") in (EUROPA | {"US", "JP"}) and (r.get("rendite") or 0) > 0 \
                and (r.get("boersenwert_eur") or 0) > 0 and r.get("kurs_eur"):
            out[s] = r
    import umbenennung as _umb
    for s_, r_ in out.items():
        r_["name"] = _umb.name_fuer(s_, r_.get("name"))
    # Doppellistungen mit gleicher ISIN: nur die groesste Notierung bleibt
    beste = {}
    for s, r in out.items():
        isin = r.get("isin")
        if isin and (isin not in beste or r["boersenwert_eur"] > out[beste[isin]]["boersenwert_eur"]):
            beste[isin] = s
    return {s: r for s, r in out.items() if not r.get("isin") or beste.get(r["isin"]) == s}


def vorzeichen(x):
    return "stieg" if x >= 0 else "sank"


# ---------- Kennzahl-Definitionen ----------
_KUERZ = None
_KOR = None
def _kor():
    global _KOR
    if _KOR is None:
        _KOR = json.load(open("data/serien-korrekturen.json", encoding="utf-8"))["firmen"] if os.path.exists("data/serien-korrekturen.json") else {}
    return _KOR


def kuerzungen_je_firma():
    """Zahl der Kuerzungsjahre im Datenfenster je Firma (aus der Dividendenreihe je Aktie). Manuelle Korrekturen gelten vor."""
    global _KUERZ
    if _KUERZ is not None:
        return _KUERZ
    _KUERZ = {}
    for quelle in ("sec", "esef"):
        try:
            F = json.load(open(f"data/{quelle}/fundamentals.json", encoding="utf-8"))["firmen"]
        except FileNotFoundError:
            continue
        for sym, v in F.items():
            dps = {}
            for dt, val in (v.get("k", {}).get("dividende_je_aktie") or []):
                if val is not None:
                    dps[int(str(dt)[:4])] = val
            jahre = sorted(dps)
            cuts = [b for a, b in zip(jahre, jahre[1:]) if b - a == 1 and dps[b] < dps[a] * 0.999]
            _KUERZ.setdefault(sym, cuts)
    try:
        kor = json.load(open("data/serien-korrekturen.json", encoding="utf-8"))["firmen"]
    except FileNotFoundError:
        kor = {}
    for sym, k in kor.items():
        if "kuerzungen" in k:
            _KUERZ[sym] = [c["jahr"] for c in k["kuerzungen"]]
    return _KUERZ


BESTE_SERIE_MIN = 5   # Standard fuer Branchen-/Laenderlisten; f_beste probiert zuerst 10


def serie_ok(r, mind=10):
    """99 steht in den Kennzahlen fuer 'steigt im ganzen Datenfenster' (mindestens 10 Jahre), keine echte Jahreszahl."""
    v = r.get("dividendenserie") or 0
    return v == 99 or v >= mind


def serie_zahl(r):
    """Echte Zahl der Erhoehungsjahre (Korrekturen aus Unternehmensmeldungen) oder None, wenn nur 'mindestens 10 Jahre' bekannt ist."""
    v = r.get("dividendenserie")
    return None if v in (None, 99) else v


def serie_text(r):
    z = serie_zahl(r)
    return "10+ Jahre" if z is None and (r.get("dividendenserie") == 99) else (f"{z} Jahre" if z else "–")


def beste_ausschluss(s, r):
    """Gruende, warum eine Firma nicht in die Liste 'Beste Dividendenaktien' darf (leer = zulaessig)."""
    kor = _kor()
    grund = []
    if r.get("sektor") in ("Financial Services", "Real Estate", "BDC") or re.search(
            r"bank|banc|financ|insur|assur|versicher|credit|kredit|sumitomo mitsui|mitsubishi ufj|mizuho|sompo|tokio marine|dai-ichi|ms&ad|t&d|securit|propert|realty|reit\b|estate|immobil", str(r.get("name", "")), re.I):
        grund.append("Bank, Versicherung oder Immobilien: Ausschüttung nicht über den freien Cashflow")
    if kor.get(s, {}).get("ausschluss"):
        grund.append("manuell ausgeschlossen")
    if not E.plausibel(r):
        grund.append("Datenfehler")
    if len(kuerzungen_je_firma().get(s, [])) >= 1:
        grund.append("Dividende gekürzt")
    if r.get("rendite") is None or not (2 <= r["rendite"] <= 7):
        grund.append("Rendite außerhalb 2 bis 7 %")
    if r.get("roe") is not None and r["roe"] < 8:
        grund.append("Eigenkapitalrendite unter 8 %")
    if not serie_ok(r, BESTE_SERIE_MIN):
        grund.append(f"Dividendenserie unter {BESTE_SERIE_MIN} Jahre oder unbekannt")
    if (r.get("umsatz_wachstum_5j") is not None and r["umsatz_wachstum_5j"] <= 0) or (r.get("gewinn_wachstum_5j") is not None and r["gewinn_wachstum_5j"] < 0):
        grund.append("Umsatz oder Gewinn schrumpft über fünf Jahre")
    if r.get("div_wachstum_5j") is not None and r["div_wachstum_5j"] < 0:
        grund.append("kein Dividendenwachstum")
    if r.get("fcf_ausschuettung") is None or r["fcf_ausschuettung"] > 80:
        grund.append("Ausschüttung auf FCF über 80 % oder unbekannt")
    if r.get("fcf_wachstum") is not None and r["fcf_wachstum"] < 0:
        grund.append("FCF fällt")
    if r.get("nettoschulden_ebitda") is not None and r["nettoschulden_ebitda"] > 3:
        grund.append("Verschuldung über 3× EBITDA")
    return grund


def f_beste(W, ks):
    """Beste Dividendenaktien: bekannte, grosse Firmen mit bewiesener Dividendenserie (mind. 10 Jahre), keine Kuerzung, Rendite 2 bis 7 %,
    Ausschuettung auf FCF bis 80 %, Eigenkapitalrendite mind. 8 %, FCF nicht fallend, Verschuldung bis 3x EBITDA, Umsatz und Gewinn wachsen.
    Mindest-Boersenwert 50 Mrd. EUR (faellt stufenweise auf 20, 10 Mrd., wenn weniger als 10 Firmen uebrig bleiben).
    Rangfolge: Serie 30 %, FCF-Deckung 25 %, Dividendenwachstum, Gewinnwachstum und Umsatzwachstum je 15 %."""
    global BESTE_SERIE_MIN
    kand = {}
    for mind in (10, 5):
        BESTE_SERIE_MIN = mind
        alle = {s: r for s, r in ks.items() if not beste_ausschluss(s, r)}
        for cap in (50e9, 20e9, 10e9, 0):
            kand = {s: r for s, r in alle.items() if r["boersenwert_eur"] >= cap}
            if len(kand) >= 10:
                break
        if len(kand) >= 10:
            break
    BESTE_SERIE_MIN = 5
    if len(kand) < 5:
        return {}, None
    z = lambda f: (lambda r: r.get(f) if r.get(f) is not None else 0)
    se = E.rang({s: min(serie_zahl(r) or 10, 50) for s, r in kand.items()})
    fc = E.rang({s: -r["fcf_ausschuettung"] for s, r in kand.items()})
    dw = E.rang({s: z("div_wachstum_5j")(r) for s, r in kand.items()})
    gw = E.rang({s: z("gewinn_wachstum_5j")(r) for s, r in kand.items()})
    uw = E.rang({s: z("umsatz_wachstum_5j")(r) for s, r in kand.items()})
    return {s: 0.30 * se[s] + 0.25 * fc[s] + 0.15 * dw[s] + 0.15 * gw[s] + 0.15 * uw[s] for s in kand}, kand


def ist_reit_oder_bdc(r):
    return bool(r.get("bdc")) or r.get("sektor") in ("Real Estate", "BDC")


def bdc_daten(W):
    """NII-Deckung je BDC aus den letzten vier Quartalen (data/bdc.json). Nur, wenn die Quartale aktuell sind und alle vier Dividenden enthalten."""
    b = json.load(open("data/bdc.json", encoding="utf-8")).get("firmen") or {}
    for s, v in b.items():
        r = W.get(s)
        if not r:
            continue
        r["bdc"] = True
        if not r.get("land"):
            r["land"] = "US"   # BDCs in data/bdc.json sind US-Gesellschaften
        q = sorted(v.get("quartale") or [], key=lambda x: x.get("periode_ende") or "")[-4:]
        if len(q) < 4:
            continue
        ende = datetime.date.fromisoformat(q[-1]["periode_ende"])
        if (HEUTE - ende).days > 200:
            continue
        nii = sum(x.get("nii_je_aktie") or 0 for x in q)
        div = sum((x.get("dividende_regulaer") or 0) + (x.get("dividende_zusatz") or 0) for x in q)
        if nii > 0 and div > 0 and all((x.get("dividende_regulaer") or x.get("dividende_zusatz")) for x in q):
            r["nii_deckung"] = nii / div * 100
            r["nii_stichtag"] = q[-1]["periode_ende"]
            if not r.get("rendite") and r.get("kurs_usd"):
                r["rendite"] = div / r["kurs_usd"] * 100


def einfach(feld, lo=None, hi=None, extra=None, absteigend=True):
    def f(W, ks):
        kand = {}
        for s, r in ks.items():
            v = r.get(feld)
            if v is None or (lo is not None and v <= lo) or (hi is not None and v > hi):
                continue
            if extra and not extra(r):
                continue
            kand[s] = r
        return {s: (r[feld] if absteigend else -r[feld]) for s, r in kand.items()}, kand
    return f


def f_reits(W, ks):
    return einfach("rendite", lo=1.99, hi=15, extra=lambda r: r.get("sektor") == "Real Estate" and not r.get("bdc")
                   and r.get("ffo_ausschuettung") is not None and r["ffo_ausschuettung"] <= 150)(W, ks)


def f_bdcs(W, ks):
    return einfach("rendite", lo=1.99, hi=20, extra=lambda r: bool(r.get("bdc")) and r.get("nii_deckung") is not None)(W, ks)


def f_zahler(W, ks):
    kand = {s: r for s, r in ks.items() if (r.get("dividenden_usd") or 0) > 0 and (r.get("rendite") or 0) <= 15}
    return {s: r["dividenden_usd"] for s, r in kand.items()}, kand


def f_monat(W, ks):
    kand = {s: r for s, r in ks.items() if zm_info(s, r)[0] == 12 and r["rendite"] <= 15}
    return {s: r["boersenwert_eur"] for s, r in kand.items()}, kand


def f_halb(W, ks):
    kand = {}
    for s, r in ks.items():
        n, idx = zm_info(s, r)
        if n == 2 and idx[1] - idx[0] == 6 and r["rendite"] <= 15:
            kand[s] = r
    return {s: r["boersenwert_eur"] for s, r in kand.items()}, kand


def f_quartal(W, ks):
    kand = {}
    for s, r in ks.items():
        n, idx = zm_info(s, r)
        if n == 4 and idx[1] - idx[0] == 3 and r["rendite"] <= 15 and r["rendite"] >= 2:
            kand[s] = r
    return {s: r["rendite"] for s, r in kand.items()}, kand


BANK_NAME = re.compile(r"\bbank|banc|sparkasse|kredit|\bcredit|\bbanque|bancorp|bankinter|\bbbva|\bsantander|\bunicredit|\bintesa|\bnordea|\bswedbank|\bdnb\b|\bkbc\b|\bmufg|mitsubishi ufj|sumitomo mitsui|mizuho|\bhsbc|barclays|lloyds|natwest|commerzbank|erste|\bING\b", re.I)


def ist_bank(r):
    """Bank nach Name oder Sektor, ohne Versicherer, Vermoegensverwalter und Boersen."""
    n = str(r.get("name", ""))
    return bool(BANK_NAME.search(n)) and not re.search(r"insur|assur|versicher|asset|partners|broadridge|progressive", n, re.I)


def banken_ausschluss(s, r):
    grund = []
    if r.get("kgv") is not None and not (0 < r["kgv"] <= 60):
        grund.append("Datenfehler")
    if len(kuerzungen_je_firma().get(s, [])) >= 2:
        grund.append("mehrfach gekürzt")
    if not (3 <= (r.get("rendite") or 0) <= 9):
        grund.append("Rendite außerhalb 3 bis 9 %")
    if r.get("ausschuettung") is None or not (0 < r["ausschuettung"] <= 70):
        grund.append("Ausschüttung auf Gewinn über 70 % oder unbekannt")
    if r.get("roe") is None or r["roe"] < 8:
        grund.append("Eigenkapitalrendite unter 8 % oder unbekannt")
    if r.get("kbv") is None or r["kbv"] > 2.5:
        grund.append("Kurs-Buchwert über 2,5 oder unbekannt")
    # Wachstum aus einer niedrigen Basis (Kürzung in der Corona-Zeit) ist kein Fehler: nur ein Rückgang zählt
    if r.get("div_wachstum_5j") is not None and r["div_wachstum_5j"] < 0:
        grund.append("Dividende sinkt über fünf Jahre")
    if r.get("gewinn_wachstum_5j") is not None and r["gewinn_wachstum_5j"] < 0:
        grund.append("Gewinn sinkt über fünf Jahre")
    return grund


def f_banken(W, ks):
    """Beste Banken-Aktien: Rendite 3 bis 9 %, Ausschuettung auf den Gewinn bis 70 %, Eigenkapitalrendite ab 8 %, Kurs-Buchwert bis 2,5,
    Dividende und Gewinn nicht fallend. Rangfolge: Eigenkapitalrendite 40 %, Rendite 30 %, niedrige Ausschuettung 30 %."""
    kand = {s: r for s, r in ks.items() if ist_bank(r) and not banken_ausschluss(s, r) and not _kor().get(s, {}).get("ausschluss")}
    if len(kand) < 5:
        return {}, None
    a = E.rang({s: r["roe"] for s, r in kand.items()}); b = E.rang({s: r["rendite"] for s, r in kand.items()})
    c = E.rang({s: -r["ausschuettung"] for s, r in kand.items()})
    return {s: 0.4 * a[s] + 0.3 * b[s] + 0.3 * c[s] for s in kand}, kand


SEKTOR_LISTEN = {
    "industrie": ("Industrials", "Industrieaktien"),
    "technologie": ("Technology", "Techaktien"),
    "basiskonsum": ("Consumer Defensive", "Consumer-Staples-Aktien"),
    "zyklischer-konsum": ("Consumer Cyclical", "Consumer-Discretionary-Aktien"),
    "gesundheit": ("Healthcare", "Gesundheitsaktien"),
    "energie": ("Energy", "Energieaktien"),
    "versorger": ("Utilities", "Versorgeraktien"),
    "grundstoffe": ("Basic Materials", "Grundstoffaktien"),
    "kommunikation": ("Communication Services", "Kommunikationsaktien"),
}


# Lynch-Einteilung: Slow Growers, Stalwarts, Fast Growers, Cyclicals. Jede Branche hat ihre Regel, weil die Ausschuettung
# je nach Typ anders zu beurteilen ist.
LYNCH = {
    "Utilities": "slow", "Communication Services": "slow",
    "Consumer Defensive": "stalwart", "Healthcare": "stalwart",
    "Technology": "fast", "Consumer Cyclical": "fast",
    "Industrials": "cyclical", "Basic Materials": "cyclical", "Energy": "cyclical",
}
LYNCH_NAME = {"slow": "Slow Grower", "stalwart": "Stalwart", "fast": "Fast Grower", "cyclical": "Cyclical"}


def sektor_ausschluss(s, r):
    typ = LYNCH.get(r.get("sektor"), "stalwart")
    grund = beste_ausschluss(s, r)
    grund = [g for g in grund if not g.startswith(("Rendite außerhalb",))]   # FCF-Regeln gelten fuer alle Branchen
    if r.get("rendite") is None:
        return grund + ["keine Rendite"]
    if typ == "slow":
        if not (3 <= r["rendite"] <= 9): grund.append("Rendite außerhalb 3 bis 9 %")
        if r.get("ausschuettung") is None or r["ausschuettung"] > 85: grund.append("Ausschüttung auf Gewinn über 85 % oder unbekannt")
    elif typ == "stalwart":
        if not (2 <= r["rendite"] <= 8): grund.append("Rendite außerhalb 2 bis 8 %")
        if r.get("fcf_ausschuettung") is None or r["fcf_ausschuettung"] > 80: grund.append("Ausschüttung auf FCF über 80 % oder unbekannt")
    elif typ == "fast":
        if not (0.5 <= r["rendite"] <= 5): grund.append("Rendite außerhalb 0,5 bis 5 %")
        if r.get("gewinn_wachstum_5j") is None or r["gewinn_wachstum_5j"] < 8: grund.append("Gewinnwachstum unter 8 % pro Jahr oder unbekannt")
        if r.get("fcf_ausschuettung") is not None and r["fcf_ausschuettung"] > 50: grund.append("Ausschüttung auf FCF über 50 %")
    else:  # cyclical
        if not (2 <= r["rendite"] <= 7): grund.append("Rendite außerhalb 2 bis 7 %")
        if r.get("ausschuettung") is None or r["ausschuettung"] > 80: grund.append("Ausschüttung auf Gewinn über 80 % oder unbekannt")
    return grund


def f_sektor(sektor):
    """Beste Dividendenaktien einer Branche, mit der Regel des Lynch-Typs dieser Branche."""
    def f(W, ks):
        kand = {s: r for s, r in ks.items() if r.get("sektor") == sektor and not sektor_ausschluss(s, r)}
        if len(kand) < 5:
            return {}, None
        a = E.rang({s: r["rendite"] for s, r in kand.items()}); b = E.rang({s: (r.get("gewinn_wachstum_5j") or r.get("div_wachstum_5j") or 0) for s, r in kand.items()})
        c = E.rang({s: -(r.get("fcf_ausschuettung") or 100) for s, r in kand.items()})
        return {s: 0.35 * a[s] + 0.3 * b[s] + 0.35 * c[s] for s in kand}, kand
    return f


# Metrik: key -> (Funktion, Titelbaustein, Spalte2-Titel, Wert2, Spalte3-Titel, Wert3)
def pct(feld):
    return lambda r: (de(r[feld]) + " %") if r.get(feld) is not None else "–"


# Eigene Schlusskurse (Deutsche Börse, unbereinigt, ohne Dividenden) seit dem ersten Archivtag
PERF_START = "2026-11-10"
_PERF = None


def _perf_tabelle():
    global _PERF
    if _PERF is None:
        tage = {}
        for p in sorted(glob.glob("data/kurse/tagesschluss/*.json")):
            for datum, werte in (json.load(open(p, encoding="utf-8")).get("tage") or {}).items():
                for isin, v in werte.items():
                    tage.setdefault(isin, {})[datum] = v[0]
        _PERF = tage
    return _PERF


def perf_stand():
    letzter = max(max(d) for d in _perf_tabelle().values() if d)
    j, m, t = letzter.split("-")
    return f"{t}.{m}.{j}"


def _latam():
    try:
        return json.load(open("data/latam-kurse-sheet.json", encoding="utf-8")).get("kurse") or {}
    except (OSError, ValueError):
        return {}


def perf_seit(r, sym=None):
    """Kursveraenderung in Prozent seit PERF_START, aus eigenen Daten; None wenn nicht vorhanden."""
    isin = r.get("isin")
    d = _perf_tabelle().get(isin) if isin else None
    if not d:
        # Brasilien/Kanada: Kurs und Kurs vor 30 Tagen aus der eigenen Liste (Google Sheet)
        x = _latam().get(sym) if sym else None
        if x and x.get("kurs") and x.get("kurs_30t"):
            v = (x["kurs"] / x["kurs_30t"] - 1) * 100
            return ("+" if v >= 0 else "") + de(v) + " %"
        return None
    ende = max(d)
    grenze = (datetime.date.fromisoformat(ende) - datetime.timedelta(days=30)).isoformat()
    # Startkurs: letzter Handelstag am oder vor dem Tag vor 30 Tagen; reicht das Archiv nicht so weit zurueck, der erste Archivtag
    vor = [t for t in d if t <= grenze]
    start = d[max(vor)] if vor else (d.get(PERF_START) or d[min(d)])
    letzter = d[ende]
    if not start:
        return None
    v = (letzter / start - 1) * 100
    return ("+" if v >= 0 else "") + de(v) + " %"
M = {
    "beste": (f_beste, "Beste Dividendenaktien", ("Rendite", pct("rendite")), ("Ausschüttung (FCF)", lambda r: (de(r["fcf_ausschuettung"], 0) + " %") if r.get("fcf_ausschuettung") is not None else "–")),
    "banken": (f_banken, "Beste Banken-Aktien", ("Rendite", pct("rendite")), ("Ausschüttung auf Gewinn", lambda r: de(r["ausschuettung"], 0) + " %")),
    **{f"sek_{k}": (f_sektor(v[0]), f"Beste {v[1]}", ("Rendite", pct("rendite")), ("Deckung", lambda r: (de(r["fcf_ausschuettung"], 0) + " %") if r.get("fcf_ausschuettung") is not None else "–")) for k, v in SEKTOR_LISTEN.items()},
    "reits": (f_reits, "REITs mit hoher Rendite", ("Rendite", pct("rendite")), ("Payout FFO †", lambda r: de(r["ffo_ausschuettung"], 0) + " %")),
    "bdcs": (f_bdcs, "BDCs mit hoher Rendite", ("Rendite", pct("rendite")), ("NII-Deckung ‡", lambda r: de(r["nii_deckung"], 0) + " %")),
    "rendite": (einfach("rendite", lo=3, hi=15, extra=lambda r: (not ist_reit_oder_bdc(r)) and (r.get("fcf_ausschuettung") is None or r["fcf_ausschuettung"] <= 100)), "Höchste Dividendenrenditen",
                ("Rendite", pct("rendite")), ("Deckung", lambda r: (de(r["fcf_ausschuettung"], 0) + " %") if r.get("fcf_ausschuettung") is not None else "–")),
    "dwachstum": (einfach("div_wachstum_5j", lo=3, hi=40, extra=lambda r: r["rendite"] <= 15), "Stärkstes Dividendenwachstum", ("Wachstum 5 J.", pct("div_wachstum_5j")), ("Rendite", pct("rendite"))),
    "umsatz5": (einfach("umsatz_wachstum_5j", lo=3, hi=60, extra=lambda r: r["rendite"] <= 15), "Größtes Umsatzwachstum", ("Umsatz 5 J. p. a.", pct("umsatz_wachstum_5j")), ("Rendite", pct("rendite"))),
    "umsatz1": (einfach("umsatz_wachstum", lo=5, hi=80, extra=lambda r: r["rendite"] <= 15), "Umsatzsprung im letzten Jahr", ("Umsatz", pct("umsatz_wachstum")), ("Rendite", pct("rendite"))),
    "gewinn5": (einfach("gewinn_wachstum_5j", lo=5, hi=60, extra=lambda r: r["rendite"] <= 15), "Größtes Gewinnwachstum", ("Gewinn 5 J. p. a.", pct("gewinn_wachstum_5j")), ("Rendite", pct("rendite"))),
    "serie": (einfach("dividendenserie", lo=9, hi=98), "Längste Dividendenserie", ("Erhöhungen", lambda r: f"{r['dividendenserie']} Jahre"), ("Rendite", pct("rendite"))),
    "kings": (einfach("dividendenserie", lo=49, hi=98), "Dividend Kings", ("Erhöhungen", lambda r: f"{r['dividendenserie']} Jahre"), ("Rendite", pct("rendite"))),
    "zahler": (f_zahler, "Größte Dividendenzahler", ("Ausschüttung", lambda r: de(r["dividenden_usd"] / 1e9, 1) + " Mrd. $"), ("Rendite", pct("rendite"))),
    "guenstig": (einfach("kgv", lo=3, hi=15, extra=lambda r: r["rendite"] >= 2 and r["rendite"] <= 15, absteigend=False), "Günstige Dividendenaktien", ("KGV", lambda r: de(r["kgv"])), ("Rendite", pct("rendite"))),
    "sicher": (einfach("fcf_ausschuettung", lo=0, hi=60, extra=lambda r: 2.5 <= r["rendite"] <= 15 and not ist_reit_oder_bdc(r), absteigend=False), "Dividenden mit viel Luft", ("Deckung", lambda r: (de(r["fcf_ausschuettung"], 0) + " %") if r.get("fcf_ausschuettung") is not None else "–"), ("Rendite", pct("rendite"))),
    "marge": (einfach("nettomarge", lo=10, hi=80, extra=lambda r: 2 <= r["rendite"] <= 15), "Hohe Gewinnmargen", ("Nettomarge", pct("nettomarge")), ("Rendite", pct("rendite"))),
    "fcf": (einfach("fcf_rendite", lo=4, hi=30, extra=lambda r: 2 <= r["rendite"] <= 15), "Hohe Cashflow-Rendite", ("FCF-Rendite", pct("fcf_rendite")), ("Rendite", pct("rendite"))),
    "monat": (f_monat, "Monatszahler", ("Zahlung", lambda r: "jeden Monat"), ("Rendite", pct("rendite"))),
    "halb": (f_halb, "Halbjahreszahler", ("Zahlmonate", None), ("Rendite", pct("rendite"))),
    "quartal": (f_quartal, "Quartalszahler mit hoher Rendite", ("Zahlmonate", None), ("Rendite", pct("rendite"))),
    "ueber10": (einfach("rendite", lo=9.99, hi=25), "Dividendenrendite über 10 %", ("Rendite", pct("rendite")), ("Börsenwert", lambda r: mrd(r["boersenwert_eur"]))),
}
# Plan: (Metrik, Region)
PLAN = []
for reg in ["welt", "usa", "europa", "de", "fr", "gb", "ch", "nl", "se", "es", "it", "nord", "jp"]:
    PLAN.append(("beste", reg))
for reg in ["welt", "usa", "europa", "de", "fr", "gb", "ch", "es", "it", "nord", "jp"]:
    PLAN.append(("rendite", reg))
for reg in ["welt", "usa", "europa", "de", "fr", "gb", "ch", "jp"]:
    PLAN.append(("dwachstum", reg))
for reg in ["welt", "usa", "europa", "de", "fr", "gb", "jp"]:
    PLAN.append(("umsatz5", reg))
for reg in ["welt", "usa", "europa", "de", "gb", "jp"]:
    PLAN.append(("umsatz1", reg))
for reg in ["welt", "usa", "europa", "jp"]:
    PLAN.append(("gewinn5", reg))
PLAN += [("serie", "usa"), ("serie", "welt"), ("kings", "usa")]
for reg in ["welt", "usa", "europa", "de", "gb", "jp", "fr"]:
    PLAN.append(("zahler", reg))
for reg in ["welt", "usa", "europa", "de", "gb", "jp"]:
    PLAN.append(("guenstig", reg))
for reg in ["welt", "usa", "europa"]:
    PLAN += [("sicher", reg), ("marge", reg), ("fcf", reg)]
PLAN += [("reits", "usa"), ("reits", "welt"), ("bdcs", "usa")]
PLAN += [("monat", "usa"), ("halb", "europa"), ("quartal", "usa"), ("quartal", "europa"), ("ueber10", "europa")]
PLAN += [("banken", "welt")] + [(f"sek_{k}", "welt") for k in SEKTOR_LISTEN]

ORT = {"welt": "weltweit", "usa": "USA", "europa": "Europa", "de": "Deutschland", "fr": "Frankreich", "gb": "Großbritannien", "ch": "Schweiz",
       "nl": "Niederlande", "se": "Schweden", "es": "Spanien", "it": "Italien", "nord": "Skandinavien", "jp": "Japan"}


def titel_und_slug(metrik, reg):
    ort = ORT[reg]
    basis = M[metrik][1]
    if metrik == "banken":
        t = f"Beste Banken-Aktien {ort}: Die Top 10 für {HEUTE.year}"
    elif metrik.startswith("sek_"):
        t = f"Beste {SEKTOR_LISTEN[metrik[4:]][1].replace('aktien', 'aktien')}: Die Top 10 für {HEUTE.year}"
    else:
        t = None
    t = t or {
        "beste": f"Beste Dividendenaktien {ort}: Die Top 10 für {HEUTE.year}",
        "rendite": f"Höchste Dividendenrenditen {ort}: Die Top 10 mit Deckung",
        "dwachstum": f"Stärkstes Dividendenwachstum {ort}: Die Top 10 der letzten fünf Jahre",
        "umsatz5": f"Größtes Umsatzwachstum {ort}: Top 10 Dividendenaktien",
        "umsatz1": f"Umsatzsprung {ort}: Dividendenaktien mit dem größten Plus im letzten Jahr",
        "gewinn5": f"Größtes Gewinnwachstum {ort}: Top 10 Dividendenaktien über fünf Jahre",
        "serie": f"Dividendenaristokraten {ort}: Die Top 10 mit den längsten Erhöhungsserien",
        "kings": f"Dividend Kings {ort}: Die Top 10 mit mehr als 50 Jahren Dividendenerhöhung",
        "zahler": f"Größte Dividendenzahler {ort}: Wer am meisten ausschüttet",
        "guenstig": f"Günstige Dividendenaktien {ort}: Niedriges KGV und solide Rendite",
        "sicher": f"Sichere Dividenden {ort}: Aktien mit viel Luft beim Cashflow",
        "marge": f"Dividendenaktien {ort} mit hohen Gewinnmargen: Die Top 10",
        "fcf": f"Hohe Cashflow-Rendite {ort}: Dividendenaktien mit starkem freien Cashflow",
        "monat": "Monatszahler: Dividendenaktien, die jeden Monat zahlen",
        "halb": f"Halbjahreszahler {ort}: Dividendenaktien mit zwei Zahlungen im Jahr",
        "quartal": f"Quartalszahler {ort} mit hoher Rendite: Die Top 10",
        "ueber10": f"Dividendenrendite über 10 % in {ort}: Welche Aktien es gibt",
        "reits": f"REITs mit hoher Rendite {ort}: Die Top 10 mit Payout auf FFO",
        "bdcs": f"BDCs mit hoher Rendite {ort}: Ranking mit NII-Deckung",
    }[metrik]
    slug = re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", (t.split(":")[0].lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")))).strip("-")
    slug = slug[:80].strip("-")
    return t, slug


# ---------- Texte je Firma ----------
def profil(s, r):
    if s in P:
        return P[s]
    FEHLT.add(s)
    br = BR.get(s)
    n = anzeige_name(r["name"])
    land = LAND_N.get(r.get("land"), "")
    return f"{n} ({land}) gehört zur Branche {br}." if br else f"{n} ist ein börsennotierter Konzern aus {LAND.get(r.get('land'), land)}."


def rnd(slug, s):
    return random.Random(int(hashlib.md5((slug + s).encode()).hexdigest()[:8], 16))


def satz_metrik(metrik, i, n, r, rg):
    if metrik.startswith("sek_"):
        metrik = "sektor"
    v = {
        "banken": [f"Mit {de(r['rendite'])} % Rendite und einer Eigenkapitalrendite von {de(r['roe'])} % zahlt {n} eine Dividende, die nur {de(r['ausschuettung'], 0)} % des Gewinns beansprucht.",
                   f"Der Kurs liegt beim {de(r['kbv'])}-fachen des Buchwerts, das KGV bei {de(r['kgv'])}.",
                   f"{n} verbindet eine solide Kapitalausstattung mit einer Dividende, die nicht gekürzt wurde."],
        "sektor": [f"Mit {de(r['rendite'])} % Rendite und einer Deckung von {de(r['fcf_ausschuettung'], 0)} % durch den freien Cashflow liegt {n} in der Spitzengruppe dieser Branche.",
                   f"Das {de(r['gewinn_wachstum_5j'] or 0)} %-Gewinnwachstum pro Jahr über fünf Jahre gehört zum Profil.",
                   f"{n} wird hier nach Rendite, Cashflow und Wachstum eingeordnet."],
        "beste": [f"Mit {de(r['rendite'])} % Rendite, {de(r['div_wachstum_5j'])} % Dividendenwachstum pro Jahr und einer Deckung von {de(r['fcf_ausschuettung'], 0)} % durch den freien Cashflow ergibt {n} eine ausgewogene Mischung.",
                  f"Die Rendite liegt bei {de(r['rendite'])} %, die Dividende wuchs über fünf Jahre jährlich um {de(r['div_wachstum_5j'])} %, und der freie Cashflow deckt sie zu {de(r['fcf_ausschuettung'], 0)} %.",
                  f"{n} punktet auf drei Feldern zugleich: {de(r['rendite'])} % Rendite, {de(r['div_wachstum_5j'])} % Dividendenplus im Schnitt und {de(r['fcf_ausschuettung'], 0)} % Cashflow-Deckung."],
        "rendite": [f"Die Dividendenrendite beträgt {de(r['rendite'])} %" + (f", und der freie Cashflow deckt die Ausschüttung zu {de(r['fcf_ausschuettung'], 0)} %." if r.get("fcf_ausschuettung") is not None else "."),
                    f"Mit {de(r['rendite'])} % Rendite gehört {n} zu den ertragsstärksten Werten dieser Liste" + (f", bei einer Cashflow-Deckung von {de(r['fcf_ausschuettung'], 0)} %." if r.get("fcf_ausschuettung") is not None else "."),
                    f"Anleger erhalten aktuell {de(r['rendite'])} % Dividendenrendite" + (f"; der freie Cashflow reicht für {de(r['fcf_ausschuettung'], 0)} % der Ausschüttung." if r.get("fcf_ausschuettung") is not None else ".")],
        "dwachstum": [f"Die Dividende ist in den vergangenen fünf Jahren im Schnitt um {de(r['div_wachstum_5j'])} % pro Jahr gestiegen.",
                      f"Jahr für Jahr hob {n} die Dividende zuletzt im Schnitt um {de(r['div_wachstum_5j'])} % an.",
                      f"Beim Dividendenwachstum liegt {n} mit {de(r['div_wachstum_5j'])} % pro Jahr (Fünfjahresschnitt) vorn."],
        "umsatz5": [f"Der Umsatz wuchs über fünf Jahre im Schnitt um {de(r['umsatz_wachstum_5j'])} % pro Jahr.",
                    f"Mit {de(r['umsatz_wachstum_5j'])} % Umsatzwachstum pro Jahr über fünf Jahre gehört {n} zu den dynamischsten Firmen der Liste.",
                    f"Seit fünf Jahren legt der Umsatz jährlich um durchschnittlich {de(r['umsatz_wachstum_5j'])} % zu."],
        "umsatz1": [f"Der Umsatz legte im letzten Geschäftsjahr um {de(r['umsatz_wachstum'])} % zu.",
                    f"Ein Umsatzplus von {de(r['umsatz_wachstum'])} % machte das Geschäftsjahr {r.get('gj')} zum Sprung nach vorn.",
                    f"Mit {de(r['umsatz_wachstum'])} % mehr Umsatz im Jahresvergleich steht {n} weit oben."],
        "gewinn5": [f"Der Gewinn wuchs über fünf Jahre im Schnitt um {de(r['gewinn_wachstum_5j'])} % pro Jahr.",
                    f"Jährlich {de(r['gewinn_wachstum_5j'])} % mehr Gewinn über fünf Jahre bringen {n} auf diesen Platz.",
                    f"Das Gewinnwachstum von {de(r['gewinn_wachstum_5j'])} % pro Jahr (Fünfjahresschnitt) ist der Grund für die Platzierung."],
        "serie": [f"{n} hat die Dividende {r['dividendenserie']} Jahre in Folge erhöht.",
                  f"Seit {r['dividendenserie']} Jahren ohne Unterbrechung steigt die Dividende.",
                  f"Die Erhöhungsserie ist mit {r['dividendenserie']} Jahren eine der längsten der Liste."],
        "kings": [f"{r['dividendenserie']} Jahre in Folge mit höherer Dividende machen {n} zum Dividend King.",
                  f"Über {r['dividendenserie']} Jahre hinweg wurde die Dividende jedes Jahr angehoben.",
                  f"Mit {r['dividendenserie']} Erhöhungen in Serie gehört {n} zur Spitzengruppe."],
        "zahler": [f"Zuletzt flossen rund {de((r.get('dividenden_usd') or 0) / 1e9, 1)} Mrd. US-Dollar an die Aktionäre.",
                   f"{n} schüttete zuletzt etwa {de((r.get('dividenden_usd') or 0) / 1e9, 1)} Mrd. US-Dollar an Dividenden aus.",
                   f"Die Ausschüttung summiert sich auf rund {de((r.get('dividenden_usd') or 0) / 1e9, 1)} Mrd. US-Dollar im Jahr."],
        "guenstig": [f"Mit einem KGV von {de(r['kgv'])} ist die Aktie niedrig bewertet, die Rendite liegt bei {de(r['rendite'])} %.",
                     f"Das KGV beträgt {de(r['kgv'])}, dazu kommen {de(r['rendite'])} % Dividendenrendite.",
                     f"Ein KGV von {de(r['kgv'])} und {de(r['rendite'])} % Rendite machen {n} zu einem der günstigeren Werte."],
        "sicher": [f"Die Ausschüttung beansprucht nur {de(r['fcf_ausschuettung'], 0)} % des freien Cashflows, die Rendite beträgt {de(r['rendite'])} %.",
                   f"Vom freien Cashflow gehen lediglich {de(r['fcf_ausschuettung'], 0)} % an die Aktionäre, bei {de(r['rendite'])} % Rendite.",
                   f"Mit einer Cashflow-Deckung von {de(r['fcf_ausschuettung'], 0)} % bleibt viel Spielraum für Investitionen und Erhöhungen."],
        "marge": [f"Die Nettomarge liegt bei {de(r['nettomarge'])} %.",
                  f"Von jedem Euro Umsatz bleiben {de(r['nettomarge'])} Cent als Gewinn hängen.",
                  f"Mit {de(r['nettomarge'])} % Nettomarge arbeitet {n} sehr profitabel."],
        "fcf": [f"Die Cashflow-Rendite beträgt {de(r['fcf_rendite'])} %.",
                f"Der freie Cashflow entspricht {de(r['fcf_rendite'])} % des Börsenwerts.",
                f"Gemessen am Börsenwert wirft der freie Cashflow {de(r['fcf_rendite'])} % ab."],
        "monat": [f"{n} zahlt in jedem Monat des Jahres eine Dividende.", f"Die Dividende kommt monatlich auf das Konto.", f"Zwölf Zahlungen im Jahr machen {n} zum Monatszahler."],
        "halb": [f"Die Dividende wird zweimal im Jahr gezahlt ({r.get('zahlmonate')}).", f"{n} zahlt halbjährlich, nämlich im {r.get('zahlmonate')}.", f"Zwei Zahlungen pro Jahr ({r.get('zahlmonate')})."],
        "quartal": [f"Die Dividende kommt vierteljährlich ({r.get('zahlmonate')}), die Rendite liegt bei {de(r['rendite'])} %.", f"{n} zahlt jedes Quartal und kommt auf {de(r['rendite'])} % Rendite.", f"Vier Zahlungen im Jahr ({r.get('zahlmonate')}) bei {de(r['rendite'])} % Rendite."],
        "reits": [f"Die Rendite von {de(r['rendite'])} % steht hier einer Ausschüttung von {de(r['ffo_ausschuettung'], 0)} % des FFO gegenüber.", f"Gemessen am FFO, nicht am Gewinn, zahlt {n} laut dieser Liste {de(r['ffo_ausschuettung'], 0)} % aus.", f"Bei REITs zählt der FFO: {de(r['ffo_ausschuettung'], 0)} % Payout auf FFO stehen auf dieser Liste für {n}."],
        "bdcs": [f"Die Rendite von {de(r['rendite'])} % liegt bei einem BDC, dessen Nettoertrag aus Zinsen die Dividende zu {de(r['nii_deckung'], 0)} % deckt.", f"Die NII-Deckung von {de(r['nii_deckung'], 0)} % stammt aus den letzten vier Quartalen, Stand {r.get('nii_stichtag', '')}.", f"Bei BDCs zählt der Nettoertrag aus Zinsen, nicht der Gewinn: {n} kommt hier auf {de(r['nii_deckung'], 0)} %."],
        "ueber10": [f"Die Rendite von {de(r['rendite'])} % liegt über der Marke von 10 %.", f"{de(r['rendite'])} % Dividendenrendite sind hier ein Warnsignal und eine Chance zugleich.", f"Mit {de(r['rendite'])} % Rendite steht {n} auf dieser Liste."],
    }[metrik]
    return rg.choice(v)


def satz_jahr(r, n, rg):
    um, gw = r.get("umsatz_wachstum"), r.get("gewinn_wachstum")
    gj = r.get("gj")
    gw = gw if gw is not None and abs(gw) <= 150 else None
    if um is None:
        return None
    if abs(um) < 0.05:
        um = 0.0
        if gw is not None:
            return f"Im Geschäftsjahr {gj} blieb der Umsatz unverändert, der Gewinn {vorzeichen(gw)} um {de(abs(gw))} %."
        return f"Der Umsatz blieb im letzten Jahr ({gj}) unverändert."
    if gw is not None:
        v = [f"Im Geschäftsjahr {gj} {vorzeichen(um)} der Umsatz um {de(abs(um))} %, der Gewinn {vorzeichen(gw)} um {de(abs(gw))} %.",
             f"Das letzte Jahr ({gj}) brachte beim Umsatz {'ein Plus' if um >= 0 else 'ein Minus'} von {de(abs(um))} % und beim Gewinn {'ein Plus' if gw >= 0 else 'ein Minus'} von {de(abs(gw))} %.",
             f"{n} steigerte im Geschäftsjahr {gj} den Umsatz um {de(um)} % und den Gewinn um {de(gw)} %." if um >= 0 and gw >= 0 else
             f"Im Geschäftsjahr {gj} lag der Umsatz {de(abs(um))} % {'über' if um >= 0 else 'unter'} und der Gewinn {de(abs(gw))} % {'über' if gw >= 0 else 'unter'} dem Vorjahr."]
    else:
        v = [f"Im Geschäftsjahr {gj} {vorzeichen(um)} der Umsatz um {de(abs(um))} %.",
             f"Der Umsatz lag im letzten Jahr ({gj}) {de(abs(um))} % {'über' if um >= 0 else 'unter'} dem Vorjahr."]
    return rg.choice(v)


def satz_fuenf(r, n, rg, skip=()):
    u5, d5, g5 = r.get("umsatz_wachstum_5j"), r.get("div_wachstum_5j"), r.get("gewinn_wachstum_5j")
    teile = []
    if "u" in skip: u5 = None
    if "g" in skip: g5 = None
    if "d" in skip: d5 = None
    if u5 is not None and abs(u5) <= 80:
        teile.append(("der Umsatz", u5))
    if g5 is not None and abs(g5) <= 80:
        teile.append(("der Gewinn", g5))
    if d5 is not None and abs(d5) <= 80:
        teile.append(("die Dividende", d5))
    if not teile:
        return None
    teile = teile[:3]
    def fr(t, x):
        return f"{t} {'wuchs' if x >= 0 else 'schrumpfte'} um {de(abs(x))} %"
    liste = ", ".join(fr(t, x) for t, x in teile[:-1]) + (" und " if len(teile) > 1 else "") + fr(*teile[-1])
    return rg.choice([f"Über die vergangenen fünf Jahre gerechnet: {liste} pro Jahr.", f"Im Fünfjahresschnitt gilt: {liste} jährlich.",
                      f"Auf fünf Jahre betrachtet gilt: {liste} pro Jahr."])


def satz_bewertung(r, n, rg):
    t = []
    if r.get("kgv") and 0 < r["kgv"] < 200:
        t.append(f"KGV {de(r['kgv'])}")
    t.append(f"Rendite {de(r['rendite'])} %")
    t.append(f"Börsenwert {mrd(r['boersenwert_eur'])}")
    return rg.choice([f"Die Hub-Kennzahlen: {', '.join(t)}.", f"Zur Bewertung: {', '.join(t)}.", f"Im Aktien-Hub stehen {', '.join(t)}."])


class D(dict):
    def __missing__(self, k):
        return None


_SP = None


def sieben_punkte(s):
    global _SP
    if _SP is None:
        try:
            _SP = {a["ticker"]: a for a in json.load(open("data/sieben-punkte.json", encoding="utf-8"))["aktien"]}
        except (OSError, ValueError):
            _SP = {}
    return _SP.get(s)


def zusatz_saetze(s, r, n):
    """Mehr Hub-Daten zur Firma: Bilanz, Profitabilitaet, Cashflow-Rendite, Sieben-Punkte-Check."""
    out = []
    teile = []
    nd = r.get("nettoschulden_ebitda")
    if nd is not None:
        teile.append(f"die Nettoschulden entsprechen dem {de(nd, 1)}-Fachen des EBITDA" if nd > 0 else "die Firma hat mehr Geld als Schulden")
    if r.get("roe") is not None:
        teile.append(f"die Eigenkapitalrendite liegt bei {de(r['roe'], 0)} %")
    if r.get("nettomarge") is not None:
        teile.append(f"von jedem Euro Umsatz bleiben {de(r['nettomarge'], 0)} Cent als Gewinn")
    if teile:
        out.append("In der Bilanz zeigt sich: " + ", ".join(teile[:3]) + ".")
    sp = sieben_punkte(s)
    if sp and sp.get("summe") is not None:
        out.append(f"Im Sieben-Punkte-Check erreicht {n} {sp['summe']} von 21 Punkten.")
    return out


_IC_HUB = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="12" fill="#2f9e5b"/><path d="M5 18.2C10.2 17.4 13 14 15 8.4" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/><path d="M16.3 4.6l1.4 4.5-5.1-1.9z" fill="#fff" stroke="#fff" stroke-width="1" stroke-linejoin="round"/></svg>'
_IC_DIV = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="12" fill="#2f9e5b"/><rect x="5.2" y="13.5" width="3.4" height="5" rx=".8" fill="#fff"/><rect x="10.3" y="10" width="3.4" height="8.5" rx=".8" fill="#fff"/><rect x="15.4" y="5.8" width="3.4" height="12.7" rx=".8" fill="#fff"/></svg>'
_IC_YT = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="1" y="4.5" width="22" height="15" rx="4.2" fill="#e62117"/><path d="M10 9.2v5.6l5-2.8z" fill="#fff"/></svg>'
_IC_ART = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4.5" y="3" width="15" height="18" rx="2.5" fill="none" stroke="#5d6b78" stroke-width="1.8"/><path d="M8 8.5h8M8 12h8M8 15.5h5" stroke="#5d6b78" stroke-width="1.8" stroke-linecap="round"/></svg>'


def _knopf(url, icon, text, titel="", extern=False):
    t = f' title="{titel.replace(chr(34), chr(39))}"' if titel else ""
    ex = ' target="_blank" rel="noopener"' if extern else ""
    return f'<a class="mk" href="{url}"{t}{ex}>{icon}<span>{text}</span></a>'


def mehr_zeile(s, r, n):
    """Knoepfe zur Firma: Aktien-Hub, Dividendenseite, letzter eigener Artikel, Video (eine Zeile, kein Leerzeilen-Block fuer Markdown)."""
    k = []
    sl = E.sym_slug(s)
    if sl:
        k.append(_knopf(f"/aktien-hub/{sl}/", _IC_HUB, "Aktien-Hub", f"Kennzahlen und Charts zu {n}"))
        if os.path.isdir(f"dividende/{sl}"):
            k.append(_knopf(f"/dividende/{sl}/", _IC_DIV, "Dividende", f"Dividendenhistorie von {n}"))
    for it in E.ARCHIV.get(s, [])[:1]:
        if it.get("slug") and os.path.isdir(f"news/{it['slug']}"):
            k.append(_knopf(f"/news/{it['slug']}/", _IC_ART, "Letzter Artikel", it.get("title", "")))
    sp = sieben_punkte(s)
    if sp and sp.get("video"):
        k.append(_knopf(sp["video"], _IC_YT, "Video", f"{n} im Sieben-Punkte-Check auf YouTube", True))
    return ('<div class="mehr">' + "".join(k) + "</div>\n\n") if k else ""


def firma_block(slug, metrik, i, s, r):
    r = D(r)
    rg = rnd(slug, s)
    n = anzeige_name(r["name"])
    teile = [profil(s, r), satz_metrik(metrik, i, n, r, rg)]
    zw = [x for x in (satz_jahr(r, n, rg), satz_fuenf(r, n, rg, {'umsatz5': 'u', 'gewinn5': 'g', 'dwachstum': 'd', 'beste': 'd'}.get(metrik, ''))) if x]
    if rg.random() < 0.5:
        zw.reverse()
    teile += zw
    if metrik not in ("serie", "kings") and r.get("dividendenserie") and r["dividendenserie"] >= 10 and rg.random() < 0.7:
        teile.append(f"Die Dividende wurde {serie_zahl(r)} Jahre in Folge erhöht." if serie_zahl(r) else "Die Dividende steigt seit mindestens zehn Jahren Jahr für Jahr.")
    if metrik not in ("rendite", "guenstig", "ueber10", "beste", "quartal") and rg.random() < 0.6:
        teile.append(satz_bewertung(r, n, rg))
    if metrik == "beste" or metrik.startswith("sek_"):
        teile += zusatz_saetze(s, r, n)
    return f"### {i}. {n}\n\n" + " ".join(teile) + "\n\n" + mehr_zeile(s, r, n)


def faq(metrik, reg, ort_text, kriterium, lo):
    ort = ORT[reg]
    q1 = {"monat": "Welche Aktien zahlen jeden Monat Dividende?", "halb": f"Welche Aktien aus {ort} zahlen die Dividende halbjährlich?",
          "serie": "Was sind Dividendenaristokraten?", "kings": "Was sind Dividend Kings?"}.get(metrik, f"Welche sind die besten Dividendenaktien in {ort}?" if metrik == "beste" else f"Was zeigt diese Liste für {ort}?")
    a1 = {"monat": "Monatszahler schütten ihre Dividende zwölfmal im Jahr aus. In den USA gibt es sie vor allem unter Immobilien- und Finanzfirmen, in Europa sind sie selten.",
          "serie": "Dividendenaristokraten sind Firmen, die ihre Dividende viele Jahre in Folge erhöht haben. Die Liste sortiert nach der Länge dieser Serie.",
          "kings": "Dividend Kings sind Firmen, die ihre Dividende mindestens 50 Jahre in Folge erhöht haben."}.get(metrik, f"Die Liste ordnet Dividendenaktien {ort_text} nach {kriterium}. Die Zahlen stammen aus dem Aktien-Hub von Dividenden-Rechner.de und werden regelmäßig neu berechnet.")
    q2 = "Wie wird die Liste berechnet?"
    a2 = f"Berücksichtigt werden Dividendenaktien {ort_text} mit einem Börsenwert ab {de(lo / 1e9, 0)} Mrd. Euro. Gleiche Firmen mit mehreren Börsenplätzen zählen nur einmal. Datengrundlage sind die letzten berichteten Geschäftszahlen und die aktuellen Kurse."
    q3 = "Ist die Liste eine Kaufempfehlung?"
    a3 = "Nein. Die Liste ist eine Auswertung nach festen Regeln. Vor einer Anlageentscheidung gehören Geschäftsmodell, Verschuldung und Branche geprüft."
    return f"## Häufige Fragen\n\n### {q1}\n\n{a1}\n\n### {q2}\n\n{a2}\n\n### {q3}\n\n{a3}\n"


def kriterium_text(metrik):
    return {"reits": "der Dividendenrendite, bei REITs mit Ausschüttung auf den FFO unter 150 Prozent", "bdcs": "der Dividendenrendite, bei BDCs mit einer NII-Deckung aus den letzten vier Quartalen", "beste": "keine Kürzung der Dividende, eine Dividendenserie von mindestens 10 Jahren, ein Börsenwert von mindestens 50 Milliarden Euro (bei kleineren Regionen stufenweise weniger), Rendite zwischen 2 und 7 Prozent, Ausschüttung auf den freien Cashflow bis 80 Prozent, wachsender Umsatz und Gewinn über fünf Jahre, Eigenkapitalrendite von mindestens 8 Prozent und Verschuldung bis 3 mal EBITDA . Die Reihenfolge richtet sich nach Dividendenserie, Cashflow-Deckung, Dividendenwachstum sowie Gewinn- und Umsatzwachstum", "rendite": "der Dividendenrendite (3 bis 15 Prozent, Deckung höchstens 100 Prozent des freien Cashflows)",
            "dwachstum": "dem jährlichen Dividendenwachstum der letzten fünf Jahre (zwischen 3 und 40 Prozent)", "umsatz5": "dem durchschnittlichen Umsatzwachstum der letzten fünf Jahre",
            "umsatz1": "dem Umsatzwachstum im letzten Geschäftsjahr", "gewinn5": "dem durchschnittlichen Gewinnwachstum der letzten fünf Jahre",
            "serie": "der Zahl der Jahre mit Dividendenerhöhung in Folge", "kings": "der Zahl der Jahre mit Dividendenerhöhung in Folge (mindestens 50)",
            "zahler": "der Summe der zuletzt ausgeschütteten Dividenden", "guenstig": "dem Kurs-Gewinn-Verhältnis (3 bis 15) bei mindestens 2 Prozent Rendite",
            "sicher": "dem Anteil der Ausschüttung am freien Cashflow (höchstens 60 Prozent) bei mindestens 2,5 Prozent Rendite",
            "marge": "der Nettomarge (mindestens 10 Prozent) bei mindestens 2 Prozent Rendite", "fcf": "der Cashflow-Rendite (mindestens 4 Prozent) bei mindestens 2 Prozent Rendite",
            "monat": "dem Börsenwert unter den Firmen mit zwölf Zahlungen im Jahr", "halb": "dem Börsenwert unter den Firmen mit zwei Zahlungen im Abstand von sechs Monaten",
            "quartal": "der Dividendenrendite unter den Firmen mit vierteljährlicher Zahlung", "ueber10": "der Dividendenrendite (mindestens 10 Prozent)", "banken": "Rendite zwischen 3 und 9 Prozent, Ausschüttung auf den Gewinn bis 70 Prozent, Eigenkapitalrendite ab 8 Prozent und Kurs-Buchwert bis 2,5"}.get(metrik, "Rendite, Ausschüttung auf den freien Cashflow bis 80 Prozent und keine mehrfache Kürzung")


def intro(metrik, reg, ort_text, lo, n):
    k = kriterium_text(metrik)
    a = {"beste": f"Wer Dividendenaktien {ort_text} sucht, braucht mehr als eine hohe Rendite. Die Liste nimmt nur große, bekannte Firmen auf, die ihre Dividende seit mindestens zehn Jahren jedes Jahr erhöht und nie gekürzt haben. Die Ausschüttung muss zu höchstens 80 Prozent aus dem freien Cashflow kommen, und Umsatz und Gewinn müssen wachsen, damit die Dividende auch künftig steigen kann. Danach ordnet die Liste nach Dividendenserie, Cashflow-Deckung, Dividendenwachstum sowie Gewinn- und Umsatzwachstum.",
         "rendite": f"Hohe Renditen locken, sind aber oft ein Warnsignal. Diese Liste zeigt die zehn Aktien {ort_text} mit den höchsten Dividendenrenditen, deren Ausschüttung aus dem freien Cashflow gedeckt ist.",
         "dwachstum": f"Eine Dividende, die Jahr für Jahr wächst, schlägt auf Dauer oft eine hohe Anfangsrendite. Diese Liste zeigt die Dividendenaktien {ort_text}, die ihre Ausschüttung in den letzten fünf Jahren am stärksten erhöht haben.",
         "umsatz5": f"Dividenden brauchen Wachstum. Diese Liste zeigt die zehn Dividendenaktien {ort_text}, deren Umsatz in den letzten fünf Jahren am stärksten gewachsen ist.",
         "umsatz1": f"Manche Firmen drehen im Jahr kräftig auf. Diese Liste zeigt die Dividendenaktien {ort_text} mit dem größten Umsatzplus im letzten Geschäftsjahr.",
         "gewinn5": f"Wachsende Gewinne tragen wachsende Dividenden. Diese Liste zeigt die Dividendenaktien {ort_text} mit dem stärksten Gewinnwachstum der letzten fünf Jahre.",
         "serie": f"Dividendenaristokraten gelten als Verlässlichkeitsbeweis. Diese Liste zeigt Aktien {ort_text} mit den längsten Serien von Dividendenerhöhungen.",
         "kings": f"Mehr als 50 Jahre steigende Dividenden schaffen nur wenige Firmen. Diese Liste zeigt die Dividend Kings {ort_text}.",
         "zahler": f"Wer zahlt am meisten? Diese Liste zeigt die Konzerne {ort_text}, die zuletzt die höchste Summe an ihre Aktionäre ausgeschüttet haben.",
         "guenstig": f"Niedrig bewertet und trotzdem eine Dividende: Diese Liste zeigt die Aktien {ort_text} mit dem niedrigsten KGV bei solider Rendite.",
         "sicher": f"Eine sichere Dividende erkennt man am Spielraum. Diese Liste zeigt Aktien {ort_text}, die nur einen kleinen Teil ihres freien Cashflows ausschütten.",
         "marge": f"Hohe Gewinnmargen schaffen Spielraum für Dividenden. Diese Liste zeigt die profitabelsten Dividendenaktien {ort_text}.",
         "fcf": f"Der freie Cashflow ist die Quelle jeder Dividende. Diese Liste zeigt Aktien {ort_text} mit der höchsten Cashflow-Rendite.",
         "monat": f"Monatliche Dividenden helfen beim Planen. Diese Liste zeigt Aktien {ort_text}, die in jedem Monat zahlen.",
         "halb": f"Halbjährliche Dividenden sind in Europa verbreitet. Diese Liste zeigt Aktien {ort_text}, die zweimal im Jahr im Abstand von sechs Monaten zahlen.",
         "quartal": f"Vierteljährliche Zahlungen sind in den USA der Standard. Diese Liste zeigt die Quartalszahler {ort_text} mit der höchsten Rendite.",
         "reits": f"REITs zahlen hohe Renditen, deren Deckung misst man am FFO statt am Gewinn oder Cashflow. Diese Liste zeigt REITs {ort_text} mit hoher Rendite und dem Anteil der Ausschüttung am FFO.",
         "bdcs": f"BDCs reichen ihre Erträge weitgehend aus. Diese Liste zeigt BDCs {ort_text} mit hoher Rendite und dem Verhältnis von Nettoertrag aus Zinsen (NII) zur Dividende.",
         "ueber10": f"Eine Rendite von mehr als 10 Prozent ist selten. Diese Liste zeigt die Aktien {ort_text}, die diese Marke erreichen.", "banken": f"Banken zahlen oft hohe Dividenden, aber ihr Gewinn schwankt mit Zinsen und Kreditrisiken. Diese Liste zeigt Banken {ort_text}, deren Dividende nicht gekürzt wurde und die nur einen Teil ihres Gewinns ausschütten."}.get(metrik, f"Diese Liste zeigt die besten Dividendenaktien {ort_text} dieser Branche. Rendite, Ausschüttung und Cashflow entscheiden, nicht die Länge der Dividendenserie.")
    if metrik in ("serie", "kings"):   # vollständige Liste ist die Hauptseite zum Thema (13.12.2026)
        a += " Alle Dividend Kings und Dividendenaristokraten stehen in der [vollständigen Liste](/dividende/aristokraten/)."
    return (f"Stand: {HEUTE.strftime('%d.%m.%Y')}.\n\n{a}\n\n"
            f"{'Aufnahmekriterien:' if metrik == 'beste' else 'Die Rangfolge richtet sich nach'} {k}. Berücksichtigt werden Aktien {ort_text} mit einem Börsenwert ab {de(lo / 1e9, 0)} Mrd. Euro, Kleinfirmen und Doppellistungen bleiben draußen.\n\n")


def zahlmonate_wert(s, r):
    return r.get("zahlmonate") or ZM.get(s) or "–"


def erzeuge(metrik, reg, W, nr):
    fn, _, c2, c3 = M[metrik]
    name, laender, lo, ort_text = REGION[reg]
    if metrik == "bdcs":
        lo = 0.1e9   # BDCs sind meist kleiner als die Regionsgrenze
    if metrik in ("monat", "ueber10", "halb", "beste") or metrik.startswith("sek_"):
        lo = 2e9
    ks = {s: r for s, r in W.items() if r["land"] in laender and r["boersenwert_eur"] >= lo}
    score, kand = fn(W, ks)
    if not kand:
        return None
    ok = {s: kand[s] for s in einmalig(W, kand)}
    top = sorted(ok, key=lambda s: -score[s])[:10]
    if len(top) < (3 if metrik == "monat" else 5 if metrik == "ueber10" else 6):
        return None
    t, slug = titel_und_slug(metrik, reg)
    kopf_tab = ["Firma", c2[0], c3[0], "30 Tage*"]
    zeilen = []
    if metrik == "beste":
        kopf_tab = ["Firma", "Rendite", "Ausschüttung (FCF)", "Serie", "Gewinn 5 J. p. a.", "30 Tage*"]
    for i, s in enumerate(top, 1):
        r = ok[s]
        v2 = c2[1](r) if c2[1] else zahlmonate_wert(s, r)
        if metrik == "beste":
            zeilen.append([firma_zelle(s, r, i), v2, c3[1](r), serie_text(r), pct("gewinn_wachstum_5j")(r), perf_seit(r, s) or "–"])
        else:
            zeilen.append([firma_zelle(s, r, i), v2, c3[1](r), perf_seit(r, s) or "–"])
    body = intro(metrik, reg, ort_text, lo, len(top))
    body += "## Die Top " + str(len(top)) + " im Überblick\n\n" + tabelle(zeilen, kopf_tab) + "\n"
    body += (f"\\* Kursveränderung der letzten 30 Tage aus den Schlusskursen (Kursdaten aggregiert, in Euro, ohne Dividenden), "
             f"Stand {perf_stand()}.\n\n")
    if metrik == "reits":
        body += "† Payout FFO: gezahlte Dividende geteilt durch den FFO je Aktie. FFO ist eine Näherung aus Gewinn plus Abschreibungen oder aus den Angaben des Unternehmens.\n\n"
    if metrik == "bdcs":
        body += "‡ NII-Deckung: Nettoertrag aus Zinsen (NII) je Aktie geteilt durch die Dividende je Aktie, Summe der letzten vier Quartale.\n\n"
    body += "## Die Firmen im Einzelnen\n\n"
    for i, s in enumerate(top, 1):
        body += firma_block(slug, metrik, i, s, ok[s])
    body += faq(metrik, reg, ort_text, kriterium_text(metrik), lo)
    beschr = f"{t.split(':')[0]}: Die Top {len(top)} {ort_text} mit Kennzahlen, Geschäftsmodell und Entwicklung der letzten Jahre. Stand {STAND}."
    beschr = beschr.replace('"', "'")[:300]
    gruppe = {"beste": "Die Besten", "rendite": "Rendite und Sicherheit", "sicher": "Rendite und Sicherheit", "ueber10": "Rendite und Sicherheit", "dwachstum": "Wachstum", "umsatz5": "Wachstum", "umsatz1": "Wachstum",
              "gewinn5": "Wachstum", "serie": "Aristokraten und Kings", "kings": "Aristokraten und Kings", "zahler": "Die Größten", "guenstig": "Günstig und profitabel", "marge": "Günstig und profitabel",
              "fcf": "Günstig und profitabel", "reits": "REITs und BDCs", "bdcs": "REITs und BDCs", "monat": "Zahlrhythmus", "halb": "Zahlrhythmus", "quartal": "Zahlrhythmus", "banken": "Branchen"}.get(metrik, "Branchen" if metrik.startswith("sek_") else "Die Besten")
    kopf = (f'---\ntitle: "{t}"\ndescription: "{beschr}"\ndate: {HEUTE.isoformat()} 09:00\nupdated: {HEUTE.isoformat()}\nauthor: "Kilian Treß"\n'
            f'category: Ratgeber\ntyp: evergreen\nkein_logo: ja\ngruppe: "{gruppe}"\nregion: "{ORT[reg]}"\n---\n')
    return slug, kopf + "\n" + body


def main():
    W = lade()
    W_bdc = lade(mit_bdc=True)
    # alte Ranglisten (frueherer Lauf) entfernen
    for d in glob.glob("content/magazin/92*_*"):
        shutil.rmtree(d)
    for d in glob.glob("content/magazin/91*_*"):       # alte Evergreens aus tools/build_evergreen.py (typ: evergreen), nichts anderes
        fs = glob.glob(os.path.join(d, "*.md"))
        if fs and all("typ: evergreen" in open(f, encoding="utf-8").read(3000) for f in fs):
            shutil.rmtree(d)
    os.makedirs(ORDNER, exist_ok=True)
    done, slugs = 0, set()
    for metrik, reg in PLAN:
        res = erzeuge(metrik, reg, W_bdc if metrik == "bdcs" else W, done)
        if not res:
            print("übersprungen:", metrik, reg)
            continue
        slug, text = res
        if slug in slugs:
            print("doppelt:", slug); continue
        slugs.add(slug)
        done += 1
        open(f"{ORDNER}/92{done:02d}_{HEUTE.strftime('%m%d')}-{slug}.md", "w", encoding="utf-8").write(text)
    print(done, "Listen;", len(FEHLT), "Firmen ohne Profil")
    json.dump(sorted(FEHLT), open("/tmp/fehlt.json", "w"))


if __name__ == "__main__":
    main()
