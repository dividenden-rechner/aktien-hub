#!/usr/bin/env python3
"""Deutsche Konzerne (DAX): Jahreszahlen aus der Mehrjahresübersicht des Geschäftsberichts (PDF der Firma).

Warum: Deutsche Firmen reichen ihre ESEF-Berichte nur beim Unternehmensregister ein (kein freier automatischer Abruf),
in filings.xbrl.org fehlen sie seit 2022. Fast jeder DAX-Geschäftsbericht enthält aber eine Fünf- oder Zehnjahresübersicht
(„Five-Year Summary“, „Multi-year overview“, „Mehrjahresübersicht“): ein Bericht liefert so mindestens fünf Jahre.

Quelle: Geschäftsberichte der Firmen (Investor-Relations-Seiten bzw. deren Dienstleister EQS), Liste in
data/de/berichte.json {Kürzel: {name, isin, url, jahr}}. Übernommen werden nur Zahlen (keine Texte); je Wert wird die
Seite vermerkt. Nichts wird geschätzt; Zeilen, die nicht eindeutig erkannt werden, bleiben leer. human_review: pending.

Ausgabe im Format der ESEF-Firmendateien: data/de/firma/<Kürzel>.json und data/de/firma/_index.json.
Aufruf: python3 tools/de_geschaeftsberichte.py [--nur KÜRZEL,...]
"""
import argparse, io, json, logging, os, re, sys, time, urllib.request
logging.getLogger("pypdf").setLevel(logging.ERROR)
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LISTE = os.path.join(ROOT, "data", "de", "berichte.json")
OUT = os.path.join(ROOT, "data", "de", "firma")
CACHE = os.path.join(ROOT, ".cache", "de_pdf")   # PDFs nur zwischengespeichert, nicht im Repository
UA = {"User-Agent": "Mozilla/5.0 (dividenden-rechner.de Datensammlung)"}

TITEL = re.compile(r"(five|ten|multi)[- ]?year[- ]?(summary|overview|review|comparison)|key figures over (five|ten|several) years|"
                   r"(fünf|zehn|mehr)jahres(übersicht|vergleich)|mehrjahresübersicht|"
                   r"(five|ten)-year (financial )?(summary|overview)|group multi-year", re.I)
JAHR = re.compile(r"(?<![\d.,])(20[012]\d)(?:/\d{2})?(?![\d.,])")
ZAHL = re.compile(r"(?<![\w.])[–\-−(]?\d{1,3}(?:[., ]\d{3})*(?:[.,]\d+)?\)?(?![\w])|(?<![\w])n\.?\s?a\.?(?![\w])|NA(?![\w])|–(?=\s|$)", re.I)
AUSSCHLUSS = re.compile(r"non-?IFRS|adjusted|bereinigt|underlying|organic|like-for-like|comparable|ratio|margin|quote|marge|"
                        r"in %|%|growth|change|veränderung|per employee|je mitarbeiter|target|ziel|guidance", re.I)
# Kennzahl -> (Muster für die Zeilenbezeichnung, je Aktie?) ; erstes passendes Muster gewinnt, Reihenfolge = Vorrang
ZEILEN = {
    "umsatz": ([r"^(total )?revenues?\b", r"^(net )?sales\b", r"^group (sales|revenue)", r"^umsatz(erlöse)?\b", r"^konzernumsatz",
                r"^total income\b", r"^gross written premiums?", r"^insurance revenue", r"^net revenues"], False),
    "operatives_ergebnis": ([r"^operating (profit|income|result)\b", r"^ebit\b(?!da)", r"^operatives ergebnis", r"^income from operations",
                             r"^profit from operations"], False),
    "gewinn": ([r"^(group )?net (income|profit)( attributable to (shareholders|owners)[\w ]*)?\b", r"^profit after tax(es)?\b",
                r"^net income attributable to", r"^profit attributable to (shareholders|owners|equity holders)", r"^(konzern)?(jahres)?(überschuss|ergebnis nach steuern)",
                r"^profit for the (year|period)\b", r"^net profit\b", r"^income after tax"], False),
    "eps_verw": ([r"^(diluted )?earnings per share\b.*diluted", r"^diluted earnings per share", r"^earnings per share\b(?!.*basic)",
                  r"^ergebnis je aktie\b(?!.*unverwässert)", r"^eps\b"], True),
    "dividende_je_aktie": ([r"^dividends? per (ordinary |common )?share\b", r"^dividende je (stamm)?aktie\b", r"^dividend\b.*per share"], True),
    "operativer_cf": ([r"^(net )?cash flows? from operating activities", r"^cash flow from operating activities", r"^operating cash flow\b",
                       r"^cash flow from operations", r"^mittelzufluss aus (der )?(laufenden )?geschäftstätigkeit", r"^cash flows? from operating"], False),
    "fcf": ([r"^free cash flow\b"], False),
    "capex": ([r"^capital expenditures?\b", r"^investments in property, plant", r"^purchases? of property, plant", r"^investitionen\b"], False),
    "bilanzsumme": ([r"^total assets\b", r"^bilanzsumme\b"], False),
    "eigenkapital": ([r"^total equity\b", r"^equity attributable to (shareholders|owners)", r"^(shareholders'?|stockholders'?) equity\b", r"^equity\b", r"^eigenkapital\b"], False),
    "aktien_verw": ([r"^(weighted average )?(number of )?shares outstanding", r"^issued shares", r"^number of shares\b", r"^shares in issue"], False),
}


def lade(p, leer=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return leer


def holen(url, ziel):
    if os.path.exists(ziel) and os.path.getsize(ziel) > 10000:
        return ziel
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url.replace(" ", "%20"), headers=UA), timeout=180) as r:
        open(ziel, "wb").write(r.read())
    return ziel


def zahl(tok):
    """'34,176' -> 34176 ; '(1,234)' / '–1,234' -> -1234 ; '2.35' -> 2.35 ; '6,73' -> 6.73 ; NA -> None."""
    t = tok.strip()
    if re.fullmatch(r"n\.?\s?a\.?|na|–", t, re.I):
        return None
    neg = t.startswith(("–", "-", "−", "(")) or t.endswith(")")
    t = t.strip("–-−()").replace(" ", "").replace(" ", "")
    if re.fullmatch(r"\d{1,3}(,\d{3})+\.\d+", t):          # 15,171.5 (englisch)
        v = float(t.replace(",", ""))
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+,\d+", t):        # 15.171,5 (deutsch)
        v = float(t.replace(".", "").replace(",", "."))
    elif re.fullmatch(r"\d{1,3}([.,]\d{3})+", t):          # Tausendertrenner
        v = float(re.sub(r"[.,]", "", t))
    elif re.fullmatch(r"\d+[.,]\d+", t):                  # Dezimalzahl (Komma oder Punkt)
        v = float(t.replace(",", "."))
    else:
        v = float(re.sub(r"[.,]", "", t))
    return -v if neg else v


def einheit(text):
    t = text.lower()
    if re.search(r"(€|eur|euro)\s*(bn|billion|mrd)", t) or re.search(r"in (bn|billions) (€|eur)|billions? of (€|eur)|mrd\.? (€|eur)", t):
        return 1e9
    if re.search(r"(€|eur|euro|\$|usd)\s*(m\b|mn|million|mio)|in (€|eur) ?m\b|in millions|in mio|millions of (€|euro)|mio\.? (€|eur)", t):
        return 1e6
    if re.search(r"(€|eur)\s*(k|thousand|tsd)|in thousands|in tausend", t):
        return 1e3
    return 1e6


def jahreskopf(zeilen):
    """Erste Zeile mit mindestens 4 Jahreszahlen: Liste der Jahre (in der Reihenfolge der Spalten)."""
    for i, z in enumerate(zeilen):
        j = [int(x) for x in JAHR.findall(z)]
        if len(j) >= 4 and len(set(j)) == len(j) and max(j) - min(j) == len(j) - 1:
            return i, j
    return None, None


def seite_auswerten(text, berichtsjahr=None):
    zeilen = [re.sub(r"\s+", " ", z).strip() for z in text.split("\n") if z.strip()]
    i0, jahre = jahreskopf(zeilen)
    if not jahre and berichtsjahr:
        # Übersicht ohne lesbaren Jahreskopf (Kopf als Grafik): Spaltenzahl der Zeilen bestimmt die Jahre, absteigend ab Berichtsjahr
        anz = {}
        for z in zeilen:
            n = len(ZAHL.findall(z))
            if n >= 5:
                anz[n] = anz.get(n, 0) + 1
        n = 10 if anz.get(10, 0) + anz.get(11, 0) + anz.get(12, 0) >= 5 else 5 if anz.get(5, 0) + anz.get(6, 0) + anz.get(7, 0) >= 5 else 0
        if not n:
            return None
        jahre, i0 = [berichtsjahr - i for i in range(n)], 0
        zeilen = ["Kopf (abgeleitet)"] + zeilen
    if not jahre:
        return None
    faktor = einheit(" ".join(zeilen[max(0, i0 - 3):i0 + 1]) + " " + text[:600])
    kopf = zeilen[i0]
    js = list(JAHR.finditer(kopf))
    rest_spalte = bool(js) and bool(re.search(r"change|veränderung|%|\+/-|Δ", kopf[js[-1].end():], re.I))   # Spalte „Veränderung“
    gefunden = {}
    for z in zeilen[i0 + 1:]:
        toks = ZAHL.findall(z)
        if rest_spalte and len(toks) >= len(jahre) + 1:
            toks = toks[:-1]
        if len(toks) < len(jahre):
            continue
        werte_t = toks[-len(jahre):]
        # Bezeichnung = Text vor dem ersten der letzten N Zahlentokens; Fußnotenziffern am Ende abschneiden
        pos = z.rfind(werte_t[0], 0, len(z) - sum(len(t) for t in werte_t[1:]))
        label = re.sub(r"[\d,\s]+$", "", z[:pos]).strip(" :")
        label = re.sub(r"(?<=[a-zA-Z)])\d(,\d)*$", "", label).strip()
        if not label or len(label) > 140:
            continue
        lo = label.lower()
        for k, (muster, je_aktie) in ZEILEN.items():
            if k in gefunden:
                continue
            if not any(re.search(m, lo) for m in muster):
                continue
            if AUSSCHLUSS.search(lo) and not (k == "operatives_ergebnis" and "ebit" in lo and "adjusted" not in lo):
                continue
            if k == "gewinn" and re.search(r"continuing operations", lo):
                continue   # Gesamtergebnis (inkl. aufgegebener Bereiche) bevorzugen
            try:
                vals = [zahl(t) for t in werte_t]
            except ValueError:
                continue
            if je_aktie:   # angehängte Fußnotenziffer („4.20²“ -> „4.202“): Wert weit über den übrigen -> letzte Ziffer weg
                rest = [abs(v) for v in vals if v]
                for i_, v in enumerate(vals):
                    if v and len(rest) >= 3 and abs(v) > 20 * sorted(rest)[len(rest) // 2]:
                        try:
                            v2 = zahl(werte_t[i_][:-1])
                        except ValueError:
                            v2 = None
                        vals[i_] = v2 if v2 and abs(v2) <= 3 * max(x for x in rest if x != abs(v)) else None
                vals = [None if v == 0 else v for v in vals]
            if sum(v is not None for v in vals) < 3:
                continue
            zeil_faktor = (1e9 if re.search(r"(€|eur)\s*(bn|billion|mrd)", lo) else 1e6 if re.search(r"(€|eur)\s*(m\b|mn|million|mio)", lo)
                           else 1e3 if re.search(r"(€|eur)\s*(k|thousand|tsd)", lo) else faktor)
            f = 1 if je_aktie else (1e6 if k == "aktien_verw" and re.search(r"million|mio", lo) else (1 if k == "aktien_verw" else zeil_faktor))
            if k in ("umsatz", "bilanzsumme", "eigenkapital") and any(v is not None and abs(v * f) < 1e8 for v in vals):
                continue   # Mengen (kWh, Tonnen) statt Euro: für DAX-Konzerne unplausibel klein
            gefunden[k] = {"label": label, "werte": {y: (None if v is None else v * f) for y, v in zip(jahre, vals)}}
    return {"jahre": jahre, "faktor": faktor, "zeilen": gefunden}


STICHWORT = [r"revenue|sales|umsatz", r"total assets|bilanzsumme", r"per share|je aktie", r"equity|eigenkapital",
             r"cash flow|cashflow", r"net income|profit|ergebnis|überschuss", r"dividend"]


def bericht_auswerten(pdf, berichtsjahr=None):
    """Seite(n) mit der Mehrjahresübersicht: Jahreskopf mit mindestens 5 aufeinanderfolgenden Jahren und viele
    Stichwörter (Umsatz, Bilanzsumme, je Aktie ...); Titel wie „Five-Year Summary“ zählen zusätzlich. Seiten mit
    denselben Jahren werden zusammengeführt (Übersichten über zwei, drei Seiten)."""
    from pypdf import PdfReader
    r = PdfReader(pdf)
    kand = []
    for idx, pg in enumerate(r.pages):
        try:
            t = pg.extract_text() or ""
        except Exception:
            continue
        zl = [z for z in t.split("\n") if z.strip()]
        _, j = jahreskopf(zl)
        folge = bool(idx > 0 and berichtsjahr and any(TITEL.search((r.pages[i].extract_text() or "")[:400]) for i in range(max(0, idx - 2), idx)))
        if (not j or len(j) < 5) and not (berichtsjahr and (TITEL.search(t[:400]) or folge)):
            continue
        sc = sum(bool(re.search(m, t, re.I)) for m in STICHWORT) + (3 if TITEL.search(t) or folge else 0)
        if sc < 4:
            continue
        res = seite_auswerten(t, berichtsjahr)
        if res and res["zeilen"]:
            kand.append((len(res["zeilen"]) + sc / 10, idx, res))
    if not kand:
        return None
    kand.sort(key=lambda x: -x[0])
    best = kand[0][2]
    best["seite"] = kand[0][1] + 1
    for _, idx, res in kand[1:6]:   # weitere Seiten mit denselben Jahren ergänzen fehlende Zeilen
        if sorted(res["jahre"]) == sorted(best["jahre"]) and abs(idx + 1 - best["seite"]) <= 3:
            for k, v in res["zeilen"].items():
                best["zeilen"].setdefault(k, v)
    return best if len(best["zeilen"]) >= 3 else None


def firma_bauen(t, e, res, heute):
    z = res["zeilen"]
    reihen = {k: {f"{y}-12-31": v for y, v in d["werte"].items() if v is not None} for k, d in z.items()}
    # Capex aus operativem Cashflow und Free Cashflow, wo nur der Free Cashflow genannt ist
    if "capex" not in reihen and "fcf" in reihen and "operativer_cf" in reihen:
        reihen["capex"] = {e_: abs(reihen["operativer_cf"][e_] - reihen["fcf"][e_]) for e_ in reihen["fcf"] if e_ in reihen["operativer_cf"]}
    if "capex" in reihen:
        reihen["capex"] = {e_: abs(v) for e_, v in reihen["capex"].items()}
    reihen.pop("fcf", None)
    k = {kz: [[e_, r[e_]] for e_ in sorted(r)] for kz, r in reihen.items() if r}
    gj = max((e_ for r in reihen.values() for e_ in r), default=None)
    return {"n": e["name"], "isin": e["isin"], "land": "DE", "sektor": e.get("sektor", ""), "gj": gj, "w": "EUR", "std": "IFRS",
            "quelle": f"Geschäftsbericht {e['jahr']} (Mehrjahresübersicht, S. {res['seite']})", "url": e["url"], "k": k,
            "belege": {kz: d["label"] for kz, d in z.items()}, "abgerufen": heute, "human_review": "pending"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nur", default="")
    a = ap.parse_args()
    liste = lade(LISTE, {}) or {}
    nur = {x.strip() for x in a.nur.split(",") if x.strip()}
    heute = date.today().isoformat()
    os.makedirs(OUT, exist_ok=True)
    idx = lade(os.path.join(OUT, "_index.json"), {}) or {}
    for t, e in sorted(liste.items()):
        if nur and t not in nur or not e.get("url"):
            continue
        try:
            pdf = holen(e["url"], os.path.join(CACHE, f"{t}-{e['jahr']}.pdf"))
            res = bericht_auswerten(pdf, e.get("jahr"))
        except Exception as ex:  # noqa: BLE001
            print(t, "Fehler:", str(ex)[:120], flush=True)
            continue
        if not res:
            print(t, "keine Mehrjahresübersicht erkannt", flush=True)
            continue
        fa = firma_bauen(t, e, res, heute)
        json.dump(fa, open(os.path.join(OUT, f"{t}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        idx[t] = [e["name"], e["isin"], "DE", fa["gj"]]
        print(t, f"S.{res['seite']}", res["jahre"], sorted(res["zeilen"]), flush=True)
        time.sleep(0 if os.path.exists(os.path.join(CACHE, f"{t}-{e['jahr']}.pdf")) else 2)
    json.dump(dict(sorted(idx.items())), open(os.path.join(OUT, "_index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
