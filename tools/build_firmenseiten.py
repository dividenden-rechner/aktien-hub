import glob
#!/usr/bin/env python3
"""Firmenseiten fuer alle Dividendenzahler aus data/kennzahlen.json (nur vorhandene Werte, nichts geschaetzt).
Wird am Ende von build_dividendenseiten.main() aufgerufen. Die 117 handgepflegten Seiten bleiben unveraendert.
Erzeugt: dividende/<slug>/, dividende/firmen/ (A-Z), dividende/sektor/<s>/, dividende/land/<cc>/, data/firmenseiten.json (Sym -> Slug)."""
import datetime, json, math, os, re, html as _h
import build_dividendenseiten as B
import build_firma_ansicht
import dividenden_reihen
import energie_block
import fair_value

ROOT, BASE = B.ROOT, B.BASE
esc = B.esc if hasattr(B, "esc") else (lambda s: _h.escape(str(s), quote=True))
RESERVIERT = {"aristokraten", "firmen", "sektor", "land"}
SEKTOR = {"Industrials": "Industrie", "Financial Services": "Finanzen", "Healthcare": "Gesundheit", "Technology": "Technologie",
          "Utilities": "Versorger", "Consumer Cyclical": "Zyklischer Konsum", "Consumer Defensive": "Basiskonsum",
          "Basic Materials": "Grundstoffe", "Real Estate": "Immobilien", "Energy": "Energie", "Communication Services": "Kommunikation", "BDC": "BDCs"}
LAND = {"US": "USA", "JP": "Japan", "GB": "Großbritannien", "SE": "Schweden", "FR": "Frankreich", "CA": "Kanada", "KR": "Südkorea", "NL": "Niederlande",
        "DE": "Deutschland", "CH": "Schweiz", "AT": "Österreich", "IT": "Italien", "ES": "Spanien", "DK": "Dänemark", "NO": "Norwegen", "FI": "Finnland",
        "BE": "Belgien", "IE": "Irland", "PT": "Portugal", "AU": "Australien", "HK": "Hongkong", "SG": "Singapur", "TW": "Taiwan", "CN": "China",
        "IN": "Indien", "BR": "Brasilien", "MX": "Mexiko", "ZA": "Südafrika", "LU": "Luxemburg", "PL": "Polen", "TH": "Thailand", "MY": "Malaysia",
        "ID": "Indonesien", "CL": "Chile", "CO": "Kolumbien", "PE": "Peru", "AR": "Argentinien", "GR": "Griechenland", "NZ": "Neuseeland", "IL": "Israel",
        "BM": "Bermuda", "KY": "Kaimaninseln", "VG": "Britische Jungferninseln", "MH": "Marshallinseln", "GI": "Gibraltar", "CW": "Curaçao", "JE": "Jersey", "GG": "Guernsey"}
# Laendernamen mit Artikel im Dativ ("aus der Schweiz", "aus den USA"); alle anderen ohne Artikel
LAND_DATIV = {"USA": "den USA", "Schweiz": "der Schweiz", "Niederlande": "den Niederlanden", "Kaimaninseln": "den Kaimaninseln",
              "Britische Jungferninseln": "den Britischen Jungferninseln", "Marshallinseln": "den Marshallinseln",
              "Türkei": "der Türkei", "Slowakei": "der Slowakei", "Philippinen": "den Philippinen",
              "Vereinigte Arabische Emirate": "den Vereinigten Arabischen Emiraten", "Tschechien": "Tschechien"}


def aus_land(n):
    """'aus der Schweiz', 'aus den USA', 'aus Deutschland'"""
    return "aus " + LAND_DATIV.get(n, n)


SUFFIX = r"\b(inc|incorporated|corp|corporation|ltd|limited|plc|se|ag|sa|nv|co|company|spa|oyj|ab|asa|as|a/s|kgaa|llc|lp|the)\b\.?"
WAEHR = {"USD": "US-Dollar", "EUR": "Euro", "GBP": "Pfund", "GBp": "Pence", "JPY": "Yen", "SEK": "Schwedische Kronen", "CHF": "Franken", "CAD": "Kanadische Dollar",
         "KRW": "Won", "DKK": "Dänische Kronen", "NOK": "Norwegische Kronen", "AUD": "Australische Dollar", "HKD": "HK-Dollar", "TWD": "Taiwan-Dollar"}


NAMEN = {"lyondellbasell industries n.v.": "LyondellBasell", "hp inc.": "HP Inc.", "bhp group limited": "BHP Group", "mol magyar olaj- és gáziparai nyilvánosan működő részvénytársaság": "MOL",
         "mol magyar olaj- és gáziparai nyilvánosan müködö részvénytársaság": "MOL",
         "supermarket income reit plc": "Supermarket Income REIT", "tritax big box reit plc": "Tritax Big Box REIT",
         "londonmetric property plc": "LondonMetric Property", "british land company public limited company(the)": "British Land",
         "land securities group plc": "Land Securities Group"}


def sauber(n):
    n = _sauber(n)
    if n.upper().startswith("MOL MAGYAR"): return "MOL"
    return NAMEN.get(n.lower(), n)


def _sauber(n):
    n = re.sub(r"\s+", " ", (n or "").strip())
    n = re.sub(r"\s*/[A-Za-z]{2,3}/?$", "", n)      # Zusatz wie "/DE" (US-Bundesstaat) weg
    if n.isupper() and re.search(r"\b(INC|CORP|CORPORATION|LTD|CO|COMPANY|PLC|LLC|LP|TRUST|HOLDINGS|BANCORP|FINANCIAL|GROUP)\b", n):
        n = n.title()
        n = re.sub(r"\b(Of|And|The|For)\b", lambda m: m.group(1).lower(), n)
        n = re.sub(r"\bReit\b", "REIT", n)
        n = re.sub(r"\b(Inc|Corp|Ltd|Plc|Llc|Lp|Se|Ag|Sa|Nv|Co|Spa|Ab|Asa)\b", lambda m: m.group(1) if m.group(1) in ("Inc", "Corp", "Ltd", "Plc", "Co") else m.group(1).upper(), n)
    return n.strip(" ,")


SLUG_FEST = {"service corporation international": "service-corporation-international"}   # ohne die Regel bliebe nur "service-international"


def slugify(n):
    if n.lower() in SLUG_FEST:
        return SLUG_FEST[n.lower()]
    s = n.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss").replace("&", " und ")
    s = re.sub(r"[^\x00-\x7f]", "", s)
    s = re.sub(SUFFIX, " ", s)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:60].strip("-")


def bw(v):
    """Boersenwert in Euro (die Daten werden schon in kennzahlen.py aus Won, Yen, Rupiah umgerechnet)."""
    x = v.get("boersenwert_eur")
    return x or None


def zahl(x, n=1):
    return B.de(x, n)


def mrd(usd_eur):
    if usd_eur is None: return "–"
    if usd_eur >= 1e12: return B.de(usd_eur / 1e12, 2) + " Bio."
    if usd_eur >= 1e9: return B.de(usd_eur / 1e9, 1) + " Mrd."
    return B.de(usd_eur / 1e6, 0) + " Mio."


DE_FIRMA = set()


def _rang(t, v):
    """Rangfolge bei doppelten Notierungen derselben Firma (höher gewinnt).
    ADR: keine Börsenendung im Kürzel und nicht in den USA gelistet, obwohl die Firma eine Heimatnotierung hat.
    Dann verliert der ADR, weil das ADR-Verhältnis zur Heimataktie abweichen kann. Danach zählen die Jahreszahlen
    und zuletzt der Umsatz."""
    adr = "." not in t and (v.get("land") or "") not in ("US", "")
    try:
        anz = reihen_fuer(t)[1]
    except Exception:
        anz = 0
    return (0 if adr else 1, anz, v.get("umsatz_usd") or 0)


def lade_firmen(vorhanden_sym):
    global DE_FIRMA
    import glob as _g
    DE_FIRMA = {os.path.basename(f)[:-5] for f in _g.glob(os.path.join(B.ROOT, 'data', 'de', 'firma', '*.json')) if not os.path.basename(f).startswith('_')}
    w = B.lade("data/kennzahlen.json")["werte"]
    try:
        bran = B.lade("data/branchen.json").get("branchen", {})
    except Exception:
        bran = {}
    # Kurse aus Kursdaten (aggregiert), für Firmen ohne Kurs in den Kennzahlen (data/kurse/aggregiert-letzter.json)
    agg = (B.lade("data/kurse/aggregiert-letzter.json") or {}).get("k") or {}
    dat_agg = (B.lade("data/kurse/aggregiert-letzter.json") or {}).get("datum")
    w = dict(w)
    for t, (eur, _cur, loc) in agg.items():
        if t in w and not w[t].get("kurs_eur") and eur:
            neu = dict(w[t], kurs_eur=float(eur), datum=dat_agg, boerse="")
            # Rendite in derselben Währung wie die Dividende (Landeswährung)
            if neu.get("rendite") is None and neu.get("dividende") and loc:
                neu["rendite"] = round(float(neu["dividende"]) / float(loc) * 100, 2)
            w[t] = neu
    kand = {}
    protokoll = []   # verworfene Notierungen mit Grund, für die Prüfung
    for t, v in w.items():
        if t in vorhanden_sym or not v.get("name") or not v.get("kurs_eur"):
            continue
        # Jede Firma mit Jahreszahlen bekommt eine Seite, auch ohne Dividende (dann ohne Dividendenprofil und nicht in den
        # Dividendenlisten); nur offensichtlich falsche Renditen bleiben draußen
        if t not in DE_FIRMA:
            if (v.get("dividende") or 0) > 0 and ((v.get("rendite") or 0) <= 0 or v["rendite"] > 30):
                continue
            # Nichtzahler bekommen ebenfalls eine Firmenseite (Kennzahlen, Tabellen, Charts), aber ohne Dividendenprofil
            # und ohne Dividendenseite; die Seite zeigt dann "kein Dividendenzahler"
        key = v.get("isin") or t
        if key in kand:
            alt_t, alt_v = kand[key]
            if _rang(t, v) > _rang(alt_t, alt_v):
                protokoll.append((t, alt_t, "gleiche ISIN, andere Notierung besser belegt"))   # behalten, verworfen
                kand[key] = (t, v)
            else:
                protokoll.append((alt_t, t, "gleiche ISIN, andere Notierung besser belegt"))
            continue
        kand[key] = (t, v)
    # Firmen aus data/de/firma ohne Kurs bekommen trotzdem eine Seite (Kursteile entfallen)
    mit_kurs = {t for t, _ in kand.values()} | set(vorhanden_sym)
    xetra = B.lade("data/kurse/xetra-letzter.json") or {}
    for t in sorted(DE_FIRMA):
        if t in mit_kurs or t.startswith("_"):
            continue
        pfad = os.path.join(B.ROOT, "data", "de", "firma", t + ".json")
        try:
            ff = json.load(open(pfad, encoding="utf-8"))
        except Exception:
            continue
        if not ff.get("n"):
            continue
        v0 = {"name": ff["n"], "isin": ff.get("isin") or "", "land": ff.get("land") or "", "sektor": ff.get("sektor") or "",
              "kurs_eur": None, "datum": None, "boerse": "", "waehrung": "EUR", "gj": ff.get("gj") or "", "rendite": None}
        # Kurs: Xetra-/Freiverkehrskurs über die ISIN (data/kurse/xetra-letzter.json), wie bei den Kennzahlen-Firmen
        xk = (xetra.get("k") or {}).get(v0["isin"]) if v0["isin"] else None
        if xk and xk[0] and xk[2] == "EUR":
            v0.update(kurs_eur=float(xk[0]), datum=xetra.get("datum"), boerse=xk[3] or "Xetra", waehrung="EUR")
            dps = [float(x[1]) for x in (ff.get("k", {}).get("dividende_je_aktie") or []) if x[1] and float(x[1]) > 0]
            if dps:       # letzte Dividende je Aktie, Rendite auf den aktuellen Kurs
                v0["dividende"] = dps[-1]; v0["rendite"] = round(dps[-1] / float(xk[0]) * 100, 2)
        key = ff.get("isin") or t
        kand[key] = (t, v0)
    firmen, namen = [], {}
    # Gleiche Firma an mehreren Börsen (gleicher Name): die bessere Notierung bleibt, siehe _rang
    for t, v in sorted((x for x in kand.values()), key=lambda x: _rang(x[0], x[1]), reverse=True):
        nm = sauber(v["name"])
        import umbenennung as _umb; nm = _umb.name_fuer(t, nm)
        if nm.lower() in namen:      # gleiche Firma an zweiter Boerse
            protokoll.append((t, namen[nm.lower()], "gleicher Name, andere Notierung besser belegt"))
            continue
        namen[nm.lower()] = t
        sek = SEKTOR.get(v.get("sektor") or "", "") or SEKTOR.get(bran.get(t, ""), "") or (bran.get(t) if isinstance(bran.get(t), str) else "")
        _, anzahl = reihen_fuer(t)
        if anzahl == 0:
            continue            # keine Jahreszahlen: vorerst außen vor
        firmen.append({"sym": t, "name": nm, "v": v, "sektor": sek, "land": v.get("land") or "", "teil": anzahl < 8})
    firmen.sort(key=lambda f: -(f["v"].get("umsatz_usd") or 0))
    try:
        with open(os.path.join(B.ROOT, "data", "kurse", "dedupe-protokoll.json"), "w", encoding="utf-8") as f:
            json.dump([{"behalten": a, "verworfen": b, "grund": g} for a, b, g in protokoll], f, ensure_ascii=False, indent=0)
    except Exception:
        pass
    return firmen


def vergeben(firmen, reserviert):
    benutzt = set(reserviert) | RESERVIERT
    for f in firmen:
        s = slugify(f["name"]) or f["sym"].lower()
        if s in reserviert:       # gleiche Firma wie eine handgepflegte Seite (z. B. zweite Boersennotierung)
            f["skip"] = True; continue
        if s in benutzt:
            s = f"{s}-{re.sub(r'[^a-z0-9]+', '-', f['sym'].lower()).strip('-')}"
        benutzt.add(s); f["slug"] = s


_GRUPPEN = None

def gruppe_fuer(sym):
    """Erste Peer-Gruppe aus data/dividende-peers.json, in der der Ticker steht (sonst None)."""
    global _GRUPPEN
    if _GRUPPEN is None:
        try:
            _GRUPPEN = json.load(open(os.path.join(B.ROOT, "data", "dividende-peers.json"), encoding="utf-8"))["gruppen"]
        except Exception:
            _GRUPPEN = []
    return next((g for g in _GRUPPEN if sym in g["members"]), None)


def peers_fuer(f, alle, nach_sektor, nach_land):
    gr = gruppe_fuer(f["sym"])
    if gr:
        mit = [g for g in alle if g["sym"] in gr["members"] and g["sym"] != f["sym"]]
        if mit:
            return mit[:5], "GRUPPE:" + gr["name"]
    mc = f["v"].get("umsatz_usd") or 0
    pool = [g for g in nach_sektor.get((f["sektor"], f["land"]), []) if g is not f] if f["sektor"] else []
    art = f"{f['sektor']} {aus_land(LAND.get(f['land'], f['land']))}" if pool else ""
    if len(pool) < 3 and f["sektor"]:
        pool = [g for g in nach_sektor.get((f["sektor"], None), []) if g is not f]
        art = f"{f['sektor']} (weltweit)"
    if len(pool) < 3:
        pool = [g for g in nach_land.get(f["land"], []) if g is not f]
        art = f"ähnlich große Dividendenwerte {aus_land(LAND.get(f['land'], f['land']))}"
    if not pool: return [], ""
    if mc:
        pool = sorted(pool, key=lambda g: abs(math.log((g["v"].get("umsatz_usd") or mc) / mc)))
    return pool[:5], art


_QUELLEN = None


def keine_dividende_belegt(sym):
    """True nur, wenn eine Datenquelle für 2024 oder später Dividendenwerte enthält und alle davon null sind.
    Fehlen die Werte (z. B. lückenhafte Hongkong-/China-Daten), bleibt die Firma ohne Seite, damit nicht fälschlich
    „zahlt keine Dividende“ dasteht."""
    werte = []
    for q in datenquellen():
        k = (q.get(sym) or {}).get("k") or {}
        for feld in ("dividende_je_aktie", "dividenden_gezahlt"):
            werte += [abs(float(x[1])) for x in (k.get(feld) or []) if len(x) > 1 and x[1] is not None and str(x[0]) >= "2024"]
    return bool(werte) and max(werte) == 0


def datenquellen():
    """Jahreszahlen je Firma: SEC zuerst, dann ESEF, Börse Deutschland, Asien (gleicher Aufbau: firmen[sym]['k'])."""
    global _QUELLEN
    if _QUELLEN is None:
        _QUELLEN = []
        for pfad in ["sec/fundamentals.json", "esef/fundamentals.json", "boerse-de/fundamentals.json", "asien/fundamentals.json", "idx/fundamentals.json"]:
            try:
                fir = json.load(open(os.path.join(B.ROOT, "data", pfad), encoding="utf-8")).get("firmen", {})
                if pfad.startswith("idx/"):   # IDX-Kürzel wie in kennzahlen.json (Kürzel.JK)
                    fir = {f"{k}.JK": v for k, v in fir.items()}
                _QUELLEN.append(fir)
            except Exception:
                _QUELLEN.append({})
        # Japan (EDINET): je Firma eine Datei in data/asien/firma/<TICKER>.json (amtliche Daten, Prüfung noch offen)
        jp = {}
        for f in glob.glob(os.path.join(B.ROOT, "data", "asien", "firma", "*.T.json")):
            try:
                jp[os.path.basename(f)[:-5]] = json.load(open(f, encoding="utf-8"))
            except Exception:
                pass
        _QUELLEN.append(jp)
        # Deutsche Firmen mit Jahreszahlen aus Geschaeftsberichten (data/de/firma/<TICKER>.json), zuletzt geprueft
        de = {}
        for f in glob.glob(os.path.join(B.ROOT, "data", "de", "firma", "*.json")):
            tk = os.path.basename(f)[:-5]
            if tk.startswith("_"):
                continue
            try:
                de[tk] = json.load(open(f, encoding="utf-8"))
            except Exception:
                pass
        _QUELLEN.append(de)
        # Einzeldateien je Firma (ESEF-Universum Europa, Amerika, Asien-Pazifik): gleicher Aufbau, zuletzt, damit jede Firma mit
        # Jahreszahlen eine volle Seite samt Dividendenprofil bekommt (sonst nur die schlanke Seite)
        for ordner in ("esef", "americas", "asien"):
            ein = {}
            for f in glob.glob(os.path.join(B.ROOT, "data", ordner, "firma", "*.json")):
                tk = os.path.basename(f)[:-5]
                if tk.startswith("_"):
                    continue
                try:
                    x = json.load(open(f, encoding="utf-8"))
                except Exception:
                    continue
                if isinstance(x, dict) and isinstance(x.get("k"), dict):
                    ein[tk] = x
            _QUELLEN.append(ein)
    return _QUELLEN


def reihen_fuer(sym):
    """Jahreswerte der Firma aus der ersten Quelle, die sie hat. Gibt (k, Anzahl Kennzahlen) zurück."""
    for q in datenquellen():
        if sym in q and (q[sym].get("k") or {}):
            k = {name: {d[:4]: val for d, val in reihe if val is not None} for name, reihe in q[sym]["k"].items()}
            return k, len([x for x in k.values() if x])
    return {}, 0


_PROG = None
PROG_REIHEN = {"Umsatz": "umsatz", "Free Cashflow": "fcf", "Dividende je Aktie": "dividende_je_aktie",
               "Gewinn je Aktie": "eps", "Operative Marge": "operative_marge"}


def prognose_fuer(sym, v, k):
    """Unternehmensprognosen fürs Folgejahr (Mitte der Spanne), nur in der Berichtswährung und nur für das Jahr direkt nach dem letzten Istwert."""
    global _PROG
    if _PROG is None:
        try:
            _PROG = json.load(open(os.path.join(B.ROOT, "data", "prognosen.json"), encoding="utf-8")).get("firmen", {})
        except Exception:
            _PROG = {}
    jahre = [int(j) for n in ("umsatz", "gewinn", "eps_verw") for j in k.get(n, {})]
    if not jahre or sym not in _PROG:
        return None
    jahr = max(jahre) + 1
    waehr = v.get("waehrung") or ""
    out = {}
    for x in _PROG[sym].get("prognosen", []):
        if str(x.get("geschaeftsjahr")) != str(jahr) or x.get("von") is None or x.get("bis") is None:
            continue
        mitte = (x["von"] + x["bis"]) / 2
        kz = x["kennzahl"]
        if kz == "umsatz" and x.get("einheit") == waehr:
            out["umsatz"] = mitte / 1e9
        elif kz == "fcf" and x.get("einheit") == waehr:
            out["fcf"] = mitte / 1e9
        elif kz == "dividende_je_aktie" and x.get("einheit") == waehr:
            out["dividende_je_aktie"] = round(mitte, 3)
        elif kz in ("eps_bereinigt", "eps_gaap") and x.get("einheit") == waehr and "eps" not in out:
            out["eps"] = round(mitte, 3)
        elif kz == "operative_marge_proz":
            out["operative_marge"] = round(mitte, 1)
    if not out:
        return None
    return {"jahr": jahr, "werte": out}


def diagramm_daten(k, prog=None):
    """Die Diagramm-Reihen für eine Firma (nur Reihen mit mindestens drei Jahren)."""
    def r(n):
        return k.get(n, {})
    jahre = sorted({j for n in ["umsatz", "gewinn", "operativer_cf", "capex", "dividende_je_aktie", "eps_verw", "dividenden_gezahlt", "aktienrueckkauf", "eigenkapital", "schulden_lang"] for j in r(n)})[-10:]
    def reihe(d, teiler=1e9):
        return [round(d[j] / teiler, 3) if d.get(j) is not None else None for j in jahre]
    fcf = {j: r("operativer_cf")[j] - r("capex")[j] for j in jahre if j in r("operativer_cf") and j in r("capex")}
    quote = {j: round(r("dividende_je_aktie")[j] / r("eps_verw")[j] * 100, 1) for j in jahre
             if j in r("dividende_je_aktie") and j in r("eps_verw") and r("eps_verw")[j]}
    quote = {j: v for j, v in quote.items() if 0 < v < 200}
    def quotient(a, b, skal=1.0):
        return [round(r(a)[j] / r(b)[j] * skal, 2) if r(a).get(j) is not None and r(b).get(j) else None for j in jahre]
    zinsdeckung = quotient("operatives_ergebnis", "zinsaufwand")
    op_marge = quotient("operatives_ergebnis", "umsatz", 100)
    netto_marge = quotient("gewinn", "umsatz", 100)
    charts = [
        ("Gewinnfluss: vom Umsatz zum Gewinn", "bar", "Mrd.", [("Umsatz", reihe(r("umsatz")), "#9fd3b2"), ("Bruttogewinn", reihe(r("bruttogewinn")), "#4a9aa6"), ("Operatives Ergebnis", reihe(r("operatives_ergebnis")), "#2f7d4f"), ("Nettogewinn", reihe(r("gewinn")), "#1d4d33")]),
        ("Operativer Cashflow und Free Cashflow", "bar", "Mrd.", [("Operativer Cashflow", reihe(r("operativer_cf")), "#4a9aa6"), ("Free Cashflow", reihe(fcf), "#2f7d4f")]),
        ("Mittelverwendung: Investitionen, Dividende, Rückkäufe", "bar", "Mrd.", [("Investitionen (Capex)", reihe(r("capex")), "#c0392b"), ("Dividendensumme", reihe(r("dividenden_gezahlt")), "#2f7d4f"), ("Aktienrückkäufe", reihe(r("aktienrueckkauf")), "#9fd3b2")]),
        ("Dividende je Aktie", "bar", "", [("Dividende je Aktie", [round(x, 3) if x is not None else None for x in [r("dividende_je_aktie").get(j) for j in jahre]], "#2f7d4f")]),
        ("Gewinn je Aktie (verwässert)", "line", "", [("Gewinn je Aktie", [r("eps_verw").get(j) for j in jahre], "#2f7d4f")]),
        ("Ausschüttungsquote", "bar", "%", [("Ausschüttungsquote", [quote.get(j) for j in jahre], "#9fd3b2")]),
        ("Margen: operativ und netto", "line", "%", [("Operative Marge", op_marge, "#4a9aa6"), ("Nettomarge", netto_marge, "#2f7d4f")]),
        ("Zinslast: Zinsaufwand", "bar", "Mrd.", [("Zinsaufwand", reihe(r("zinsaufwand")), "#c0392b")]),
        ("Zinsdeckung (operatives Ergebnis durch Zinsaufwand)", "line", "x", [("Zinsdeckung", zinsdeckung, "#2f7d4f")]),
        ("Eigenkapital, Liquidität und langfristige Schulden", "bar", "Mrd.", [("Eigenkapital", reihe(r("eigenkapital")), "#4a9aa6"), ("Liquide Mittel", reihe(r("liquide_mittel")), "#9fd3b2"), ("Langfristige Schulden", reihe(r("schulden_lang")), "#c0392b")]),
    ]
    out = []
    for titel, typ, einheit, reihen in charts:
        if any(sum(1 for x in vals if x is not None) >= 3 for _, vals, _ in reihen):
            cj, cr, hat = list(jahre), [], False
            for n, vals, c in reihen:
                wert = None
                if prog and PROG_REIHEN.get(n) in prog["werte"]:
                    wert = prog["werte"][PROG_REIHEN[n]]
                if wert is not None:
                    hat = True
                cr.append({"name": n, "werte": list(vals) + [None], "farbe": c, "prog": wert})
            if hat:
                cj = jahre + [str(prog["jahr"])]
                for r_ in cr:
                    if r_["prog"] is not None:
                        r_["werte"][-1] = r_.pop("prog")
                    else:
                        r_.pop("prog")
            else:
                cr = [{"name": r_["name"], "werte": r_["werte"][:-1], "farbe": r_["farbe"]} for r_ in cr]
                cj = jahre
            out.append({"titel": titel, "typ": typ, "einheit": einheit, "jahre": cj, "prognose": hat,
                        "reihen": cr})
    return out


_DIV = None


def dividende_fuer(f):
    """Dividenden-Profil für Firmen mit Dividendenreihe in USD oder EUR. Quelle: die erste Datenquelle mit einer
    Dividendenreihe (berichtet oder berechnet). Andere Währungen folgen später."""
    global _DIV
    if _DIV is None:
        _DIV = (B.lade("data/kurse/xetra-letzter.json"), B.lade("data/kurse/isin-zuordnung.json"),
                B.lade("data/wechselkurse-ezb.json")["je_eur"]["USD"], B.lade("data/dividenden-termine.json").get("firmen", {}),
                B.lade("data/wechselkurse-ezb.json")["je_eur"])
    (kurse, iz, usd, termine, je_eur) = _DIV
    sym = f["sym"]
    for quelle in datenquellen():
        eintrag = quelle.get(sym)
        if not eintrag:
            continue
        k_e = eintrag.get("k") or {}
        if "dividende_je_aktie" not in k_e and "dividende_je_aktie_ber" not in k_e:
            continue
        wae = eintrag.get("w") or "USD"
        if wae == "IDR" or (wae not in ("USD", "EUR") and wae not in je_eur):
            return ""   # IDX: Dividende nur geschätzt, kein Profil; ohne EZB-Kurs keine Umrechnung
        kopie = dict(eintrag)
        kopie["k"] = dict(k_e)
        if "dividende_je_aktie_ber" in k_e:   # berechnete Jahre nur dort, wo kein getaggter Wert steht
            kopie["k"]["dividende_je_aktie"] = [list(x) for x in sorted({**dict(k_e["dividende_je_aktie_ber"]), **dict(k_e.get("dividende_je_aktie") or [])}.items())]
        reg = [t for t in termine.get(sym, []) if t.get("art") == "regulaer" and t.get("waehrung", "USD") == wae]
        n = len(reg)
        rhythmus = 12 if n >= 10 else 4 if n >= 3 else 2 if n == 2 else 1 if n == 1 else 4
        cfg = {"sym": sym, "name": f["name"], "slug": f["slug"], "typ": "normal", "rhythmus": rhythmus,
               "satz": "", "alt": [], "serie": {}, "weglassen": [], "isin": eintrag.get("isin")}
        fx_w = 1.0 if wae == "EUR" else je_eur.get(wae, 1.0)
        # Kurs: Xetra-Kurs über die ISIN; ohne Xetra-Kurs (z. B. London) der Kurs der Kennzahlen-Seite
        kurse_u = kurse
        isin_u = eintrag.get("isin") or (f.get("v") or {}).get("isin")
        cfg["isin"] = isin_u
        if isin_u and isin_u not in kurse["k"] and (f.get("v") or {}).get("kurs_eur"):
            kurse_u = {"k": dict(kurse["k"])}
            kurse_u["k"][isin_u] = [f["v"]["kurs_eur"], None, "EUR"]
        r = B.kennzahlen(cfg, {sym: kopie}, kurse_u, iz, usd, termine, wae=wae, fx_wae=fx_w)
        if not r or not r.get("dps") or not r.get("kurs_eur"):
            return ""
        if "dividende_je_aktie_ber" in k_e:   # Wachstum nie aus gemeldeten und berechneten Jahren zusammen
            w, jahre_w = dividenden_reihen.wachstum(dividenden_reihen.reine_reihe(k_e.get("dividende_je_aktie"), k_e["dividende_je_aktie_ber"]))
            r["cagr5"], r["cagr_jahre"] = (w / 100 if w is not None else None), jahre_w
        return B.dividende_teile(r, f["name"], usd)
    return ""


def diagramme_html(sym, k, prog=None):
    daten = diagramm_daten(k, prog)
    if not daten:
        return ""
    cfg = json.dumps(daten, ensure_ascii=False).replace("</", "<\\/")
    kacheln = "".join(f'<div class="fbox"><h3>{esc(c["titel"])}</h3><canvas id="fc{i}" height="180" aria-label="{esc(c["titel"])}"></canvas></div>' for i, c in enumerate(daten))
    hinweis = " Graue Balken und gestrichelte Linien zeigen die Prognose des Unternehmens fürs Folgejahr (Mitte der Spanne)." if any(c.get("prognose") for c in daten) else ""
    return (f'<h2>Finanzen im Überblick</h2><p class="meta">Jahreswerte in USD bzw. Landeswährung. Quelle: Jahresberichte.{hinweis}</p>{kacheln}'
            f'<script type="application/json" id="fin-daten">{cfg}</script>'
            '<script src="../../assets/chart.umd.js" defer></script><script src="../../assets/firma-diagramme.js" defer></script>')


def ist_reit(f):
    """REITs werden mit FFO-Kennzahlen verglichen (Kurs/FFO, FFO-Ausschüttung), nicht mit KGV."""
    v = f.get("v") or {}
    return v.get("kurs_ffo") is not None and ("reit" in (f.get("name") or "").lower() or gruppe_fuer(f["sym"]) is not None and "REIT" in gruppe_fuer(f["sym"])["name"])


def zeile(f, prefix, wert=True, reit=False):
    v = f["v"]
    def c(x, fmt, vz=False):
        return f'<td class="n" data-v="{x if x is not None else ""}">{fmt(x) if x is not None else "–"}</td>'
    k2, q = ("kurs_ffo", "kbv") if reit else ("kgv", "ausschuettung")
    return (f'<tr><td class="fi" data-v="{esc(f["name"])}"><a href="/aktien-hub/{f["slug"]}/">{B.logo_span(f["sym"], f["name"], prefix + "../../")}<span class="nm">{esc(f["name"])}</span></a></td>'
            + c(v.get("rendite"), lambda x: B.de(x, 2) + " %") + c(v.get(k2), lambda x: B.de(x, 1))
            + (c(v.get(q), lambda x: B.de(x, 2)) if reit else c(v.get(q), lambda x: B.de(x, 0) + " %")) + "</tr>")


def kopf_tabelle(zeilen, spalten="Aktie", reit=False):
    sp2, sp3 = (("Kurs/FFO", "Kurs zu Buchwert (Nettovermögen je Aktie)") if reit else ("KGV", "Ausschüttungsquote"))
    return (B.TAB_CSS + '<div class="tablewrap"><table class="sortable ari-tab">' + B.COLS4 + f'<thead><tr><th class="fi">{spalten}</th><th class="n" data-num="1">Rendite</th>'
            f'<th class="n" data-num="1">{sp2}</th><th class="n" data-num="1" title="{sp3}">{"KBV" if reit else "Quote"}</th></tr></thead><tbody>'
            + "".join(zeilen) + '</tbody></table></div>')


def seitenrahmen(title, desc, url, h1, crumbs, body, kl, k, fu, tiefe, ld=""):
    pre = "../" * tiefe
    return f'''<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
<link rel="canonical" href="{BASE}{url}">
<meta property="og:type" content="article">
<meta property="og:locale" content="de_DE">
<meta property="og:site_name" content="Dividenden-Rechner Aktien-Hub">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{BASE}{url}">
<meta property="og:image" content="{BASE}assets/og-default.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#ffffff">
<link rel="stylesheet" href="{pre}assets/site.css">
{ld}{kl}
</head>
<body>
{k}
<main class="wrap"><article>
<nav class="crumbs" aria-label="Brotkrumen">{crumbs}</nav>
{h1}
{body}
<p class="note"><strong>Hinweis:</strong> Diese Seite dient der allgemeinen Information und ist keine Anlageberatung. Zahlen aus Börsenkursen und Geschäftsberichten, ohne Gewähr.</p>
</article></main>
{fu}
{B.SORT_JS}
</body>
</html>
'''


_PROFILE = None


def profil_text(sym):
    """Kurzes Firmenporträt für den Einstieg (data/firma-profile.json), nur geprüfte Texte mit "seite": true."""
    global _PROFILE
    if _PROFILE is None:
        try:
            _PROFILE = json.load(open(os.path.join(ROOT, "data", "firma-profile.json"), encoding="utf-8"))["firmen"]
        except (OSError, ValueError, KeyError):
            _PROFILE = {}
    p = _PROFILE.get(sym) or {}
    return p["text"] if p.get("seite") and not p.get("pruefen") else ""


def firmenseite(f, peers, art, news, kl, k, fu, stand):
    v, name, sym = f["v"], f["name"], f["sym"]
    url = f"aktien-hub/{f['slug']}/"
    wkn = B.WKN.get(v.get("isin") or "")
    land = LAND.get(f["land"], f["land"])
    wae = v.get("waehrung") or ""
    rend = v.get("rendite")
    reit_t = ist_reit(f)
    title = (f"{name} Aktie: Dividende, Kennzahlen, {'FFO' if reit_t else 'KGV'} | Aktien-Hub" if rend
             else f"{name} Aktie: Kennzahlen, Bilanz und KGV | Aktien-Hub")
    teile = [f"{name} Aktie: {B.de(rend, 2)} % Dividendenrendite" if rend is not None else f"{name} Aktie: keine Dividende"]
    if reit_t:
        if v.get("kurs_ffo"): teile.append(f"Kurs/FFO {B.de(v['kurs_ffo'], 1)}")
        if v.get("ffo_ausschuettung"): teile.append(f"FFO-Ausschüttung {B.de(v['ffo_ausschuettung'], 0)} %")
    else:
        if v.get("kgv"): teile.append(f"KGV {B.de(v['kgv'], 1)}")
        if v.get("ausschuettung"): teile.append(f"Ausschüttungsquote {B.de(v['ausschuettung'], 0)} %")
    desc = ", ".join(teile) + ". Kennzahlen, Vergleich mit ähnlichen Aktien und News."
    kennung = ", ".join(x for x in (f"ISIN {v['isin']}" if v.get("isin") else "", f"WKN {wkn}" if wkn else "") if x)
    heim = aus_land(land) if land else ""
    hat_kurs = v.get("kurs_eur") is not None
    prof = profil_text(f["sym"])
    lead = ((esc(prof) + " " if prof else f"{esc(name)} ist ein börsennotiertes Unternehmen {esc(heim)}" + (f" im Bereich {esc(f['sektor'])}" if f["sektor"] else "") + ". ")
            + (f"Die Aktie schloss am {B.datum(v['datum'])} bei {B.de(v['kurs_eur'])} €. "
               + (f"Die Dividendenrendite liegt bei {B.de(rend, 2)} %" if rend is not None else "Das Unternehmen zahlt keine Dividende")
               if hat_kurs else "Für die Aktie liegt derzeit kein Börsenkurs vor, deshalb fehlen Kurs und Dividendenrendite."))
    if rend is not None and v.get("dividende"): lead += f", die Dividende je Aktie bei {B.betrag(v['dividende'])} {esc(WAEHR.get(wae, wae))}"
    lead += "."
    zl = []
    def z(label, wert, hinweis=""):
        if wert: zl.append(f'<tr><th scope="row">{label}</th><td class="n" style="white-space:nowrap">{wert}' + (f'<br><small style="color:#5d6b78;white-space:normal">{hinweis}</small>' if hinweis else "") + '</td></tr>')
    p = lambda x, n=1: (B.de(x, n) + " %") if x is not None else None
    n_ = lambda x, n=1: B.de(x, n) if x is not None else None
    if hat_kurs:
        z("Kurs", f"{B.de(v['kurs_eur'])} €", f"{esc(v.get('boerse') or '')}, {B.datum(v['datum'])}")
    z("Börsenwert", (mrd(bw(v)) + " €") if bw(v) else None)
    z("Dividendenrendite", p(rend, 2))
    z("Dividende je Aktie", (B.betrag(v["dividende"]) + " " + wae) if v.get("dividende") else None,
      ((f"Geschäftsjahr {esc(v['gj'])}" if v.get("gj") else "") + (" · geschätzt aus gezahlten Dividenden" if v.get("dividende_berechnet") and f["sym"].endswith(".JK") else "")).lstrip(" ·"))
    z("Ausschüttungsquote (Gewinn)", p(v.get("ausschuettung"), 0))
    z("Dividendenwachstum 5 Jahre p. a.", p(v.get("div_wachstum_5j")))
    z("Dividendenwachstum 10 Jahre p. a.", p(v.get("div_wachstum_10j")))
    z("KGV", n_(v.get("kgv"))); fw = (v.get("prognose") or {})
    z("Forward KGV", n_((fw or {}).get("kgv_forward")), (f"auf Basis des erwarteten Gewinns {esc(str(fw.get('eps_jahr') or ''))}" if fw.get("kgv_forward") else ""))
    z("KBV", n_(v.get("kbv"))); z("KUV", n_(v.get("kuv")))
    z("KCV", n_(v.get("kcv"))); z("KFCF", n_(v.get("kfcf")))
    z("EV/EBITDA", n_(v.get("ev_ebitda"))); z("PEG", n_(v.get("peg"), 2))
    z("ROIC", p(v.get("roic"))); z("Operative Marge", p(v.get("operative_marge")))
    z("Zinsdeckung", (B.de(v["zinsdeckung"], 1) + " x") if v.get("zinsdeckung") is not None else None)
    z("Nettoschulden zu EBITDA", n_(v.get("nettoschulden_ebitda"), 1))
    z("Umsatzwachstum 5 Jahre p. a.", p(v.get("umsatz_wachstum_5j"))); z("Gewinnwachstum 5 Jahre p. a.", p(v.get("gewinn_wachstum_5j")))
    z("Free-Cashflow-Rendite", p(v.get("fcf_rendite")))
    z("Nettomarge", p(v.get("nettomarge"))); z("Eigenkapitalrendite", p(v.get("roe")))
    z("Umsatz", (mrd(v.get("umsatz_usd")) + " USD") if v.get("umsatz_usd") else None, "in US-Dollar umgerechnet")
    z("Gewinn", (mrd(v.get("gewinn_usd")) + " USD") if v.get("gewinn_usd") else None, "in US-Dollar umgerechnet")
    z("Nettoschulden", (mrd(v.get("nettoschulden_usd")) + " USD") if v.get("nettoschulden_usd") not in (None, 0) else None)
    tab = f'<div class="tablewrap"><table><thead><tr><th>Kennzahl</th><th class="n">Wert</th></tr></thead><tbody>{"".join(zl)}</tbody></table></div>'

    peer_html = ""
    fin_html = diagramme_html(sym, reihen_fuer(sym)[0], prognose_fuer(sym, v, reihen_fuer(sym)[0]))
    div_html = "" if keine_dividende_belegt(sym) and not (v.get("dividende") or 0) > 0 else dividende_fuer(f)   # belegte Nichtzahler: kein Dividendenprofil
    if div_html:
        # Dividenden-Profil als eigene Seite: eine Ebene tiefer, daher Pfade um eine Ebene verlängern
        d_html = div_html.replace('href="../', 'href="../../').replace('src="../', 'src="../../')
        d_titel = f"{name} Dividende: Termine, Historie und Rechner | Aktien-Hub"
        d_desc = f"Dividende der {name}-Aktie: Rendite, nächste Termine, Ausschüttungshistorie und Rechner."
        DIVSEITEN.append((f"aktien-hub/{f['slug']}/dividende/", d_titel, d_desc, f["name"], d_html, f["sym"]))
        div_html = f'<p><a class="btn alt" href="dividende/">Zum Dividendenprofil →</a></p>'
    fv_link = ""
    fvd = fair_value.daten(f, reihen_fuer(sym)[0])
    if fvd:
        FVSEITEN.append((f"aktien-hub/{f['slug']}/fair-value/", f"{name} Fair Value: Rechner mit Free Cashflow und KGV | Aktien-Hub",
                         f"Fair Value der {name}-Aktie selbst berechnen: aus Free Cashflow und Zielrendite oder aus Gewinn und KGV, mit Reglern.", name, fair_value.seite(f, fvd), sym))
        fv_link = '<p><a class="btn alt" href="fair-value/">Fair Value selbst berechnen →</a></p>'
    if v.get("ausschuettung") is not None:
        q = v["ausschuettung"]
        satz = (f"Die Dividende ist mit {B.de(q, 0)} % des Gewinns gedeckt." if q < 100
                else f"Die Dividende übersteigt mit {B.de(q, 0)} % den Gewinn und ist damit nicht aus dem Gewinn gedeckt.")
        fin_html = f'<p>{satz}</p>' + fin_html
    teil_html = ('<p class="note" style="font-size:13px">Daten unvollständig, noch auf der Suche.</p>' if f.get("teil") else "")
    if peers:
        reit = ist_reit(f)
        zeilen = [zeile(f, "", reit=reit)] + [zeile(g, "", reit=reit) for g in peers]
        if art.startswith("GRUPPE:"):
            peer_html = (f'<h2>Vergleich mit ähnlichen Aktien</h2><p>Vergleichbare Werte aus der Gruppe „{esc(art[7:])}“.</p>' + kopf_tabelle(zeilen, reit=reit))
        else:
            peer_html = (f'<h2>Vergleich mit ähnlichen Aktien</h2><p>Gegenübergestellt sind {len(peers)} Dividendenwerte aus der Gruppe „{esc(art)}“ mit ähnlichem Umsatz. '
                         f'Die Auswahl entsteht automatisch aus Sektor, Land und Größe.</p>' + kopf_tabelle(zeilen, reit=reit))
        peer_html += '<p><a href="../../aktien-hub/vergleich/">Kennzahlen aller Firmen im Vergleich</a></p>'
    news_html = ""
    if news:
        news_html = "<h2>Aktuelle Artikel</h2><ul>" + "".join(f'<li><a href="../../news/{esc(m["slug"])}/">{esc(m["title"])}</a> <span class="meta">({B.datum(m["date"])})</span></li>' for m in news[:6]) + "</ul>"
    if hat_kurs:
        faq = [(f"Wie hoch ist die Dividendenrendite der {name}-Aktie?", (f"Die Dividendenrendite liegt bei {B.de(rend, 2)} % (Kurs {B.de(v['kurs_eur'])} € am {B.datum(v['datum'])})." if rend is not None else f"{name} zahlt derzeit keine Dividende. Kurs {B.de(v['kurs_eur'])} € am {B.datum(v['datum'])}."))]
    else:
        faq = [(f"Wie hoch ist die Dividendenrendite der {name}-Aktie?", f"Derzeit liegt kein Börsenkurs vor, daher lässt sich keine Dividendenrendite berechnen.")]
    if v.get("dividende"):
        faq.append((f"Wie hoch ist die Dividende je Aktie bei {name}?", f"Zuletzt {B.betrag(v['dividende'])} {WAEHR.get(wae, wae)} je Aktie {('(Geschäftsjahr ' + v['gj'] + ')') if v.get('gj') else ''}."))
    if hat_kurs and bw(v):
        t_bw = f"Der Börsenwert (Market Cap) liegt bei {mrd(bw(v))} Euro. Er ergibt sich aus dem Aktienkurs und der Zahl der Aktien."
        if v.get("ev_usd") and v.get("boersenwert_usd") and not v.get("finanzwert"):
            ev_e = v["ev_usd"] * bw(v) / v["boersenwert_usd"]
            if ev_e > 0:
                t_bw += f" Rechnet man die Finanzschulden abzüglich der liquiden Mittel ein, beträgt der Unternehmenswert (Enterprise Value) {mrd(ev_e)} Euro."
        faq.append((f"Wie hoch ist der Börsenwert von {name}?", t_bw))
    if kennung:
        faq.append((f"Welche WKN und ISIN hat {name}?", f"{kennung}. Börsenkürzel: {sym}."))
    faq_html = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in faq)
    ld = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Start", "item": BASE}, {"@type": "ListItem", "position": 2, "name": "Dividenden", "item": BASE + "dividende/"},
              {"@type": "ListItem", "position": 3, "name": f"{name} Aktie", "item": BASE + url}]},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]
    ld_html = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>\n' for x in ld)
    sk = (f'<a href="/dividende/sektor/{SEKTOR_SLUG[f["sektor"]]}/">{esc(f["sektor"])}</a>' if f["sektor"] in SEKTOR_SLUG else "")
    weiter = (f'<aside class="related"><h2>Weiterlesen</h2><ul><li><a href="/dividende/firmen/">Alle Firmen von A bis Z</a></li>'
              + (f'<li><a href="/dividende/land/{f["land"].lower()}/">Dividendenaktien {esc(aus_land(land))}</a></li>' if f["land"] in LAND_MIT_SEITE else "")
              + (f"<li>Sektor: {sk}</li>" if sk else "")
              + '<li><a href="/dividende/aristokraten/">Dividend Kings und Dividendenaristokraten</a></li><li><a href="../../">Dividendenrechner</a></li></ul></aside>')
    # Firmenansicht: Steckbrief, Bewertung, Diagramme und Meldungen kommen aus derselben Ansicht wie im Aktien-Hub (assets/firma-ansicht.js)
    view = build_firma_ansicht.ansicht_html(sym, stand, 2)
    div_link = ""   # Dividenden-Profil und "Aktie vergleichen" stehen als Buttons in der Firmenansicht (assets/firma-ansicht.js)
    body = (f'<p class="meta">Stand: {B.datum(stand)} · Kürzel {esc(sym)}{(" · " + esc(kennung)) if kennung else ""}</p><p class="lead">{lead}</p>'
            f'{view}{div_link}{fv_link}{peer_html}{energie_block.block(sym, "../../")}{news_html}<h2>Häufige Fragen</h2>{faq_html}{teil_html}{weiter}'
            f'<p class="meta">Quellen: ' + ("Tagesübersicht der Börse Indonesien (IDX), Prüfberichte der Unternehmen (IDX-XBRL), Wechselkurse der EZB. Die Dividende je Aktie ist aus den gezahlten Dividenden und der Aktienzahl geschätzt." if f["sym"].endswith(".JK") else "Börsenkurse deutscher Handelsplätze, Geschäftsberichte der Unternehmen und Behörden (SEC, ESEF, Börsenaufsichten), Wechselkurse der EZB.") + " Alle Werte stehen so in den Daten; fehlende Werte sind weggelassen.</p>")
    h1 = f'<div class="titlerow" style="gap:12px">{B.logo_span(sym, name, "../../")}<h1>{esc(name)} Aktie</h1></div>'
    crumbs = f'<a href="../../">Start</a> › <a href="/aktien-hub/">Aktien-Hub</a> › <span aria-current="page">{esc(name)}</span>'
    return seitenrahmen(title, desc, url, h1, crumbs, body, kl, k, fu, 2, ld_html), title, desc, url


SEKTOR_SLUG, LAND_MIT_SEITE = {}, set()
FVSEITEN = []   # Fair-Value-Seiten (url, titel, beschreibung, name, html, sym)
DIVSEITEN = []   # (url, titel, beschreibung, html) je Firma mit Dividendenteil


def listenseite(titel, desc, url, h1, intro, firmen_, kl, k, fu, tiefe):
    body = f'<p class="lead">{intro}</p>' + kopf_tabelle([zeile(f, "../" * (tiefe - 1)) for f in sorted(firmen_, key=lambda f: f["name"].lower())])
    return body, titel, desc, url


def fv_seite_schreiben(url_f, t_f, d_f, nm_f, html_f, sym_f, stand):
    """Schreibt eine Fair-Value-Seite (Rechner) unter der Firmenseite; gilt für erzeugte und handgepflegte Firmen."""
    h1_f = f'<div class="titlerow" style="gap:12px">{B.logo_span(sym_f, nm_f, "../../../")}<h1>{esc(nm_f)}: Fair Value berechnen</h1></div>'
    firma_url = "/" + url_f.rsplit("fair-value/", 1)[0]
    crumbs_f = f'<a href="/">Start</a> › <a href="/aktien-hub/">Aktien-Hub</a> › <a href="{firma_url}">{esc(nm_f)}</a> › <span aria-current="page">Fair Value</span>'
    body_f = f'<p class="meta">Stand: {B.datum(stand)} · Kürzel {esc(sym_f)}</p>{html_f}'
    kl_f, k_f, fu_f = B.rahmen(3)
    seite_f = seitenrahmen(t_f, d_f, url_f, h1_f, crumbs_f, body_f, kl_f, k_f, fu_f, 3, "")
    os.makedirs(os.path.join(ROOT, url_f), exist_ok=True)
    open(os.path.join(ROOT, url_f, "index.html"), "w", encoding="utf-8").write(seite_f)


def fv_eintrag(f, u, sym, name):
    """Fair-Value-Eintrag für eine Firma (erzeugt oder handgepflegt); gibt (Link-HTML oder '') zurück."""
    if not f.get("v"):   # handgepflegte Firmen führen die Kennzahlen nicht im Datensatz, daher aus kennzahlen.json
        f = {"sym": sym, "name": name, "v": B.lade("data/kennzahlen.json")["werte"].get(sym) or {}}
    fvd = fair_value.daten(f, reihen_fuer(sym)[0])
    if not fvd:
        return ""
    fv_seite_schreiben(f"{u}fair-value/", f"{name} Fair Value: Rechner mit Free Cashflow und KGV | Aktien-Hub",
                       f"Fair Value der {name}-Aktie selbst berechnen: aus Free Cashflow und Zielrendite oder aus Gewinn und KGV, mit Reglern.",
                       name, fair_value.seite(f, fvd), sym, datetime.date.today().isoformat())
    return '<p><a class="btn alt" href="fair-value/">Fair Value selbst berechnen →</a></p>'


def bauen(vorhanden, reserviert_slugs, news_by_sym, kl2, k2, f2, stand):
    """Rueckgabe: Liste (url, titel, beschreibung) aller neuen Seiten."""
    global SEKTOR_SLUG, LAND_MIT_SEITE
    DIVSEITEN.clear()
    FVSEITEN.clear()
    firmen = lade_firmen(vorhanden)
    vergeben(firmen, reserviert_slugs)
    firmen = [f for f in firmen if not f.get("skip")]
    import build_schnellsuche   # Suchindex für den Schnellrechner: dieselbe Firmenliste wie die Firmenseiten
    build_schnellsuche.schreiben(firmen)
    zahler = [f for f in firmen if (f["v"].get("dividende") or 0) > 0]   # Dividendenlisten nur mit Zahlern
    kl3, k3, f3 = kl2, k2, f2
    nach_sektor, nach_land = {}, {}
    for f in zahler:   # Listen und Vergleiche: nur Dividendenzahler
        nach_sektor.setdefault((f["sektor"], f["land"]), []).append(f)
        nach_sektor.setdefault((f["sektor"], None), []).append(f)
        nach_land.setdefault(f["land"], []).append(f)
    SEKTOR_SLUG = {s: B_slug(s) for s in {f["sektor"] for f in firmen if f["sektor"]}}
    LAND_MIT_SEITE = {c for c, l in nach_land.items() if len(l) >= 5 and c}
    eintraege = []
    build_firma_ansicht.schreiben(firmen, os.path.join(ROOT, 'data', 'firma-ansicht'))
    for f in firmen:
        peers, art = peers_fuer(f, firmen, nach_sektor, nach_land)
        sym_n = re.sub(r"\.NE$", "", f["sym"])
        h, t, d, u = firmenseite(f, peers, art, news_by_sym.get(sym_n, []), kl2, k2, f2, stand)
        os.makedirs(os.path.join(ROOT, u), exist_ok=True)
        open(os.path.join(ROOT, u, "index.html"), "w", encoding="utf-8").write(h)
        if not (f["v"].get("dividende") or 0) > 0 and keine_dividende_belegt(f["sym"]):
            import shutil   # Nichtzahler: altes Dividendenprofil (z. B. der schlanken Seite) entfernen
            shutil.rmtree(os.path.join(ROOT, u, "dividende"), ignore_errors=True)
        eintraege.append((u, t, d))
    for url_d, t_d, d_d, nm_d, html_d, sym_d in DIVSEITEN:
        h1_d = f'<div class="titlerow" style="gap:12px">{B.logo_span(sym_d, nm_d, "../../../")}<h1>{esc(nm_d)}: Dividenden-Profil</h1></div>'
        firma_url = "/" + url_d.rsplit("dividende/", 1)[0]
        crumbs_d = f'<a href="/">Start</a> › <a href="/aktien-hub/">Aktien-Hub</a> › <a href="{firma_url}">{esc(nm_d)}</a> › <span aria-current="page">Dividende</span>'
        body_d = f'<p class="meta">Stand: {B.datum(stand)} · Kürzel {esc(sym_d)}</p>{html_d}'
        ld_d = ""
        kl_d, k_d, f_d = B.rahmen(3)   # Kopf, Navigation und Fuß für die Tiefe drei
        seite_d = seitenrahmen(t_d, d_d, url_d, h1_d, crumbs_d, body_d, kl_d, k_d, f_d, 3, ld_d)
        os.makedirs(os.path.join(ROOT, url_d), exist_ok=True)
        open(os.path.join(ROOT, url_d, "index.html"), "w", encoding="utf-8").write(seite_d)
        eintraege.append((url_d, t_d, d_d))
    for url_f, t_f, d_f, nm_f, html_f, sym_f in FVSEITEN:
        fv_seite_schreiben(url_f, t_f, d_f, nm_f, html_f, sym_f, stand)
        eintraege.append((url_f, t_f, d_f))
    # Zuordnung Börsenkürzel -> Firmenseite, damit der Aktien-Hub auf die Seite verlinken kann
    slugs = {f["sym"].upper(): f["slug"] for f in firmen}
    slugs.update({k.replace(".", "-"): v for k, v in list(slugs.items())})
    json.dump(slugs, open(os.path.join(ROOT, "data", "firmen-slugs.json"), "w", encoding="utf-8"), ensure_ascii=False, sort_keys=True)
    # Listen
    def schreibe(url, titel, desc, h1, intro, liste, tiefe, crumb):
        body, _, _, _ = listenseite(titel, desc, url, h1, intro, liste, kl2, k2, f2, tiefe)
        pre = "../" * tiefe
        kl, k, fu = (B.rahmen(tiefe))
        crumbs = f'<a href="{pre}">Start</a> › <a href="{pre}dividende/">Dividenden</a> › <span aria-current="page">{crumb}</span>'
        seite = seitenrahmen(titel, desc, url, f"<h1>{h1}</h1>", crumbs, body, kl, k, fu, tiefe)
        os.makedirs(os.path.join(ROOT, url), exist_ok=True)
        open(os.path.join(ROOT, url, "index.html"), "w", encoding="utf-8").write(seite)
        eintraege.append((url, titel, desc))
    buchst = {}
    for f in zahler:
        b = f["name"][:1].upper(); b = b if b.isalpha() and b.isascii() else "0"
        buchst.setdefault(b, []).append(f)
    # A-Z Uebersicht
    nav = "".join(f'<a href="{("0-9" if b == "0" else b.lower())}/" style="padding:6px 10px;border:1px solid #dfe3e8;border-radius:6px;margin:0 6px 6px 0;display:inline-block">{"0–9" if b == "0" else b}</a>' for b in sorted(buchst))
    sek = "".join(f'<li><a href="/dividende/sektor/{s}/">{esc(n)}</a></li>' for n, s in sorted(SEKTOR_SLUG.items()))
    lan = "".join(f'<li><a href="/dividende/land/{c.lower()}/">{esc(LAND[c] if c in LAND else c)}</a> ({len(nach_land[c])})</li>' for c in sorted(LAND_MIT_SEITE, key=lambda c: -len(nach_land[c])))
    body = (f'<p class="lead">{len(zahler)} weitere Dividendenaktien mit Kennzahlen: Rendite, KGV, Ausschüttungsquote und Vergleich mit ähnlichen Werten.</p>'
            f'<p>{nav}</p><h2>Nach Sektor</h2><ul>{sek}</ul><h2>Nach Land</h2><ul>{lan}</ul>')
    kl, k, fu = B.rahmen(3)
    t, d = "Dividendenaktien von A bis Z: Firmen, Sektoren, Länder | Aktien-Hub", f"Dividendenaktien mit Kennzahlen von A bis Z, nach Sektor und Land. {len(zahler)} Firmen mit Rendite, KGV und Peer-Vergleich."
    seite = seitenrahmen(t, d, "dividende/firmen/", "<h1>Dividendenaktien von A bis Z</h1>",
                         '<a href="../../">Start</a> › <a href="../">Dividenden</a> › <span aria-current="page">Firmen A–Z</span>', body, *B.rahmen(2), 2)
    os.makedirs(os.path.join(ROOT, "dividende", "firmen"), exist_ok=True)
    open(os.path.join(ROOT, "dividende", "firmen", "index.html"), "w", encoding="utf-8").write(seite)
    eintraege.append(("dividende/firmen/", t, d))
    for b, l in buchst.items():
        sl = "0-9" if b == "0" else b.lower()
        schreibe(f"dividende/firmen/{sl}/", f"Dividendenaktien mit {'Zahl' if b == '0' else 'Buchstabe ' + b}: Rendite und Kennzahlen | Aktien-Hub",
                 f"{len(l)} Dividendenaktien ({'0–9' if b == '0' else b}) mit Rendite, KGV und Ausschüttungsquote.", f"Dividendenaktien {'0–9' if b == '0' else b}",
                 f"{len(l)} Firmen, sortierbar nach Rendite, KGV und Ausschüttung.", l, 3, f'<a href="../">Firmen A–Z</a> › {"0–9" if b == "0" else b}')
    for s, sl in SEKTOR_SLUG.items():
        l = [f for f in zahler if f["sektor"] == s]
        schreibe(f"dividende/sektor/{sl}/", f"Dividendenaktien {s}: Rendite und Kennzahlen | Aktien-Hub", f"{len(l)} Dividendenaktien aus dem Sektor {s} mit Rendite, KGV und Ausschüttungsquote.",
                 f"Dividendenaktien: {s}", f"{len(l)} Firmen aus dem Bereich {esc(s)}.", l, 3, esc(s))
    for c in LAND_MIT_SEITE:
        l = nach_land[c]; n = LAND.get(c, c)
        schreibe(f"dividende/land/{c.lower()}/", f"Dividendenaktien {aus_land(n)}: Rendite und Kennzahlen | Aktien-Hub", f"{len(l)} Dividendenaktien {aus_land(n)} mit Rendite, KGV und Ausschüttungsquote.",
                 f"Dividendenaktien {aus_land(n)}", f"{len(l)} Firmen {esc(aus_land(n))}.", l, 3, esc(n))
    json.dump({"firmen": [{"sym": f["sym"], "name": f["name"], "slug": f["slug"]} for f in firmen]},
              open(os.path.join(ROOT, "data", "firmenseiten.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    import shutil
    gueltig = {f["slug"] for f in firmen} | set(reserviert_slugs) | RESERVIERT
    for n in os.listdir(os.path.join(ROOT, "dividende")):      # Seiten von Firmen, die es nicht mehr gibt, entfernen
        d = os.path.join(ROOT, "dividende", n)
        if os.path.isdir(d) and n not in gueltig and os.path.exists(os.path.join(d, "index.html")):
            shutil.rmtree(d)
    print(f"{len(firmen)} Firmenseiten, {len(eintraege) - len(firmen)} Listenseiten gebaut")
    return eintraege


def B_slug(s):
    return slugify(s) or "sonstige"
