"""Kleine Datendatei je Firma für die Firmenansicht (data/firma-ansicht/<Kürzel>.json).

Die Firmenseite lädt nur diese eine Datei statt der großen Sammeldateien. Die Zusammenführung
folgt genau der Logik von assets/firma-ansicht.js (secLoad, kzLoad, firmaNachladen):
  SEC -> ESEF -> Asien (nur fehlende Firmen) -> Deutsche Börse (fehlende Reihen/Jahre) -> Vorab-Zahlen
  danach je Firma die Einzeldateien (esef/asien/americas), wenn der Eintrag von Deutsche Börse stammt.
  Ausnahme (CAC 40, 2026-12-10; Asien 0019.HK, 2026-12-11): Ticker in data/de/firma/_vorrang.json bekommen ihre eigene
  Datei unter data/de/firma/ oder data/asien/firma/ vor SEC/ESEF/Asien/boerse.de (gleiche Logik wie assets/firma-ansicht.js).
Kennzahlen: data/kennzahlen.json, sonst data/asien/kennzahlen.json.
"""
import json, os, re, sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skala_pruefung  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lade(pfad):
    try:
        with open(os.path.join(ROOT, pfad), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def sec_jahr(end):
    """Wie secJahr() im Browser: Geschäftsjahr, das im Januar (oder den ersten 7 Tagen des Februars) endet, zählt zum Vorjahr."""
    d = date.fromisoformat(str(end)[:10])
    vorjahr = d.month == 1 or (d.month == 2 and d.day <= 7)
    return str(d.year - (1 if vorjahr else 0))


def zusammen(alt, neu):
    """Reihen [[datum, wert], ...] sortiert zusammenführen, wenn das Geschäftsjahr fehlt."""
    have = {sec_jahr(d) for d, _ in alt}
    add = [x for x in neu if sec_jahr(x[0]) not in have]
    return sorted(alt + add, key=lambda x: x[0]) if add else alt


def sec_gesamt():
    s = lade("data/sec/fundamentals.json") or {"firmen": {}}
    s.setdefault("firmen", {})
    for pfad in ("data/esef/fundamentals.json", "data/asien/fundamentals.json"):
        q = lade(pfad)
        for t, f in ((q or {}).get("firmen") or {}).items():
            if t not in s["firmen"]:
                # Dividende in fremder Währung vor dem Zusammenführen umrechnen (boerse.de liefert schon Berichtswährung)
                s["firmen"][t] = skala_pruefung.dividende_umrechnen(f)
    b = lade("data/boerse-de/fundamentals.json")
    for t, bf in ((b or {}).get("firmen") or {}).items():
        o = s["firmen"].get(t)
        if o is None:
            s["firmen"][t] = bf
            continue
        o.setdefault("k", {})
        for k, reihe in (bf.get("k") or {}).items():
            o["k"][k] = zusammen(o["k"].get(k, []), reihe)
    vb = lade("data/sec/vorab.json")
    for t, v in ((vb or {}).get("firmen") or {}).items():
        o = s["firmen"].get(t)
        if o is None or not v.get("gj") or not v.get("k") or (v.get("w") and o.get("w") and v["w"] != o["w"]):
            continue
        y = sec_jahr(v["gj"])
        o.setdefault("k", {})
        n = 0
        for k, wert in v["k"].items():
            if wert is None or any(sec_jahr(d) == y for d, _ in o["k"].get(k, [])):
                continue
            o["k"][k] = sorted(o["k"].get(k, []) + [[v["gj"], wert]], key=lambda x: x[0])
            n += 1
        if n and not o.get("quelle"):
            o["quelle"] = "SEC+vorab:" + y
    return s


def sec_fuer(s, sym):
    k = sym.upper()
    return s["firmen"].get(k) or s["firmen"].get(k.replace(".", "-"))


def einzeldatei(sym):
    """firmaNachladen: Einzeldatei je Firma (ESEF, Asien, Amerika) wird nur genommen, wenn der Eintrag von Deutsche Börse stammt."""
    t = sym.upper()
    for d in ("de", "esef", "asien", "americas"):
        f = lade(f"data/{d}/firma/{t}.json")
        if f:
            return f
    return None


_VORRANG = None


def vorrang_liste():
    """Ticker, deren eigene Firmendatei (data/de/firma oder data/asien/firma) Vorrang vor SEC/ESEF/Asien/boerse.de hat.

    Einzige Quelle: data/de/firma/_vorrang.json. Nur diese Ticker ändern sich;
    alle anderen Firmen laufen durch das bisherige Verhalten. Fehlt die Datei,
    bleibt der Eintrag leer und firmen_daten() fällt unten auf das alte Verhalten zurück.
    """
    global _VORRANG
    if _VORRANG is None:
        try:
            with open(os.path.join(ROOT, "data/de/firma/_vorrang.json"), encoding="utf-8") as f:
                v = json.load(f)
            _VORRANG = {str(s).upper() for s in v} if isinstance(v, list) else set()
        except (OSError, ValueError):
            _VORRANG = set()
    return _VORRANG


_ERG = None


def _ergaenzung():
    """Ältere Jahreswerte europäischer Firmen, füllen nur Lücken."""
    global _ERG
    if _ERG is None:
        _ERG = (lade("data/europa-ergaenzung.json") or {}).get("firmen") or {}
    return _ERG


def firmen_daten(s, sym):
    """Zusammengeführte Jahreszahlen, Größenordnung geprüft, Dividende in Berichtswährung."""
    f = _firmen_daten(s, sym)
    if f and f.get("k"):
        f = json.loads(json.dumps(f))      # Sammeldatei nicht verändern
        for k, reihe in (_ergaenzung().get(sym.upper()) or {}).items():
            f["k"][k] = zusammen(f["k"].get(k, []), reihe)
        skala_pruefung.pruefe(f, sym.upper())
        f = skala_pruefung.dividende_umrechnen(f)
        skala_pruefung.reste_umrechnen(f)
        f.pop("pruefhinweise", None)
    return f


def _firmen_daten(s, sym):
    t = sym.upper()
    o = sec_fuer(s, sym)
    if t in vorrang_liste():
        # Gezielter Vorrang (CAC 40, 2026-12-10; Asien 0019.HK, 2026-12-11): eigene
        # Firmendatei (data/de/firma oder data/asien/firma) gewinnt je Geschäftsjahr,
        # die Sammeldatei füllt nur fehlende Jahre/Reihen (zusammen()).
        f = skala_pruefung.dividende_umrechnen(lade(f"data/de/firma/{t}.json") or lade(f"data/asien/firma/{t}.json"))
        if f:
            if o is None:
                return f
            n = {**f, "k": {**(f.get("k") or {})}}
            for k, reihe in (o.get("k") or {}).items():
                n["k"][k] = zusammen(n["k"].get(k, []), reihe)
            return n
        # Datei fehlt: unten weiter wie bisher (bisherige Anzeige bleibt).
    if o is not None and not str(o.get("quelle") or "").startswith("boerse.de"):
        return o
    f = skala_pruefung.dividende_umrechnen(einzeldatei(sym))
    if not f:
        return o
    if o is None:
        return f
    n = {**f, "k": {**(f.get("k") or {})}}
    for k, reihe in (o.get("k") or {}).items():
        n["k"][k] = zusammen(n["k"].get(k, []), reihe)
    return n


def schreiben(firmen, zielordner):
    """firmen: Liste mit 'sym' und 'slug' (aus build_firmenseiten)."""
    os.makedirs(zielordner, exist_ok=True)
    s = sec_gesamt()
    ka = (lade("data/kennzahlen.json") or {}).get("werte") or {}
    kb = (lade("data/asien/kennzahlen.json") or {}).get("werte") or {}
    ceos = lade("data/ceo-portraits.json") or {}
    n = 0
    for f in firmen:
        sym = f["sym"]
        t = sym.upper()
        kz = ka.get(t) or ka.get(t.replace(".", "-")) or kb.get(t) or kb.get(t.replace(".", "-"))
        if not kz and f.get("v", {}).get("kurs_eur"):      # Firma ohne Kennzahlen-Eintrag: Kurs aus der Xetra-Datei
            kz = dict(f["v"])
        ceo = ceos.get(f.get("slug", ""))
        hist = os.path.exists(os.path.join(ROOT, "data", "kurse", "historie", t + ".json"))
        import umbenennung as _umb
        sec_d = firmen_daten(s, sym)
        if isinstance(sec_d, dict) and sec_d.get("n"):
            sec_d = {**sec_d, "n": _umb.name_fuer(t, sec_d["n"])}
        if kz and kz.get("name"):
            kz = {**kz, "name": _umb.name_fuer(t, kz["name"])}
        daten = {"sec": sec_d, "kz": kz, "ceo": ceo, "hist": hist}
        name = re.sub(r"[^A-Za-z0-9.\-]", "_", t)
        with open(os.path.join(zielordner, name + ".json"), "w", encoding="utf-8") as fh:
            json.dump(daten, fh, ensure_ascii=False, separators=(",", ":"))
        n += 1
    return n


def schluessel(sym):
    return re.sub(r"[^A-Za-z0-9.\-]", "_", sym.upper())


def ansicht_html(sym, stand, tiefe=2):
    """Der Block mit Steckbrief, Bewertung, Diagrammen und Meldungen (gleich wie im Aktien-Hub). Wird auf jeder Firmenseite eingebaut."""
    wurzel = "../" * tiefe
    cache = re.sub(r"\D", "", str(stand)) or "1"
    return ('<link rel="stylesheet" href="' + wurzel + 'assets/firma-ansicht.css?v=20261216a">'
            '<section id="hub" class="fa-view" aria-label="Aktienansicht"></section><p id="msg" role="status"></p>'
            '<script>window.FA_ROOT="' + wurzel + '";</script>'
            '<script src="' + wurzel + 'assets/logos.js"></script>'
            '<script src="' + wurzel + 'assets/firma-ansicht.js?v=20261231a"></script>'
            '<script src="' + wurzel + 'assets/firma-story.js?v=20261211a"></script>'
            '<script>fetch("' + wurzel + 'data/firma-ansicht/' + schluessel(sym) + '.json?v=' + cache + '")'
            '.then(r=>r.ok?r.json():{}).catch(()=>({})).then(d=>faStart(' + json.dumps(sym.upper()) + ',d))'
            '.catch(e=>{console.error(e);document.getElementById("msg").textContent="Die Daten konnten gerade nicht geladen werden."});</script>')
