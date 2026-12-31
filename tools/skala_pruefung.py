"""Prüft die Größenordnung von Aktienzahl und Gewinn je Aktie (Stück, Tausend, Millionen; Euro, Cent) und rechnet
Dividenden in fremder Währung um.

Manche Firmen melden die Aktienzahl in einzelnen Jahren in Tausend oder Millionen. Korrigiert wird nur mit glatten
Zehnerpotenzen (100, 1.000, 1 Mio.) und nur, wenn das Ergebnis zu den übrigen Jahren passt. Welche Größenordnung stimmt,
entscheidet der Buchwert je Aktie im Vergleich zum Kurs, ohne Kurs die Mehrheit der Jahre. Echte Splits und
Zusammenlegungen (andere Faktoren) bleiben unberührt. Mehrfaches Anwenden ändert nichts.
"""
import bisect, json, math, os
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POT = [1.0, 1e2, 1e3, 1e6, 1e-2, 1e-3, 1e-6]
STUECK = {"aktien_verw", "eps_verw", "eps_ber", "dividende_je_aktie", "dividende_je_aktie_ber", "dividende_sonder_je_aktie",
          "eigenkapitalrendite", "eigenkapitalquote"}
_FX = _KURS = None


def _lade(p):
    try:
        with open(os.path.join(ROOT, p), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def fx(w, tag):
    """1 Euro in Währung w am Tag (EZB), höchstens 10 Tage alter Kurs. None, wenn nicht vorhanden."""
    global _FX
    if w == "EUR":
        return 1.0
    if _FX is None:
        _FX = {k: sorted(v.items()) for k, v in (_lade("data/wechselkurse-historie.json").get("kurse") or {}).items()}
    r = _FX.get(w) or []
    i = bisect.bisect_right(r, (tag, float("inf"))) - 1
    if i < 0 or (date.fromisoformat(tag) - date.fromisoformat(r[i][0])).days > 10:
        return None
    return r[i][1]


def _kurs(t, w):
    """Letzter Kurs in Berichtswährung."""
    global _KURS
    if _KURS is None:
        _KURS = {k: v.get("kurs_eur") for k, v in (_lade("data/kennzahlen.json").get("werte") or {}).items()}
        _KURS["_fx"] = {k: max(v.items())[1] for k, v in (_lade("data/wechselkurse-historie.json").get("kurse") or {}).items() if v}
    k = _KURS.get(t or "")
    f = 1.0 if w == "EUR" else _KURS["_fx"].get(w)
    return k * f if k and f else None


def _potenz(x, ziel, tol):
    """Glatte Potenz p, mit der x * p dem Ziel am nächsten kommt; None, wenn auch das nicht passt."""
    p = min(POT, key=lambda q: abs(math.log(x * q / ziel)))
    return p if abs(math.log(x * p / ziel)) <= tol else None


def _bestand(k):
    """Eigenkapital und Bilanzsumme: einzelner Stichtag in Tausend oder Millionen, Nachbarn einig -> angleichen."""
    neu = []
    for feld in ("eigenkapital", "bilanzsumme"):
        r = k.get(feld) or []
        for i, (e, v) in enumerate(r):
            nb = [abs(r[j][1]) for j in (i - 1, i + 1) if 0 <= j < len(r) and r[j][1]] or [0]
            if len(nb) == 1 and len(r) > 2:      # Rand: zwei nächste Jahre
                nb = [abs(x[1]) for x in (r[1:3] if i == 0 else r[-3:-1]) if x[1]]
            if not v or len(nb) < 2 or max(nb) / min(nb) > 3:
                continue
            q = _potenz(abs(v), math.sqrt(nb[0] * nb[1]), .7)
            if q in (1e3, 1e6, 1e-3, 1e-6):
                r[i] = [e, round(v * q)]
                neu.append(f"{feld} {e[:4]}: gemeldet {v:g}, Größenordnung angeglichen auf {r[i][1]:g}")
    return neu


def _hk_cent(fa):
    """Hongkong: Dividende oft in HK-Cent gemeldet. Erkennbar daran, dass sie ein Vielfaches des Gewinns je Aktie wäre
    und erst durch 100 geteilt eine normale Ausschüttung ergibt. Ohne Gewinn je Aktie bleibt der Wert unverändert."""
    k, neu = fa["k"], []
    if not str(fa.get("dps_w") or "").endswith("HKD") or not k.get("dividende_je_aktie"):
        return neu
    f = {"CNY": .9, "USD": .128, "HKD": 1}.get(fa.get("w"), 1)      # nur Größenordnung, HKD in Berichtswährung
    eps = {e[:4]: v for q in ("eps_ber", "eps_verw") for e, v in k.get(q, []) if v}
    for x in k["dividende_je_aktie"]:
        g = eps.get(x[0][:4])
        if x[1] and g and g > 0 and x[1] * f > 5 * g and .03 * g < x[1] * f / 100 < 2 * g:
            neu.append(f"dividende_je_aktie {x[0][:4]}: gemeldet {x[1]:g}, HK-Cent, korrigiert auf {x[1] / 100:g}")
            x[1] = round(x[1] / 100, 4)
    return neu


def _alle_jahre(fa, kuerzel):
    """Alle Jahre gleich falsch (kein Sprung sichtbar): Gewinn je Aktie und Aktienzahl um 100 oder 1.000 verschoben.
    Nur wenn Kurs-Gewinn- UND Kurs-Buchwert-Verhältnis unmöglich sind und mit demselben Faktor beide normal werden."""
    k = fa["k"]
    kurs = _kurs(kuerzel, fa.get("w"))
    letzt = {f: next((v for e, v in reversed(k.get(f, [])) if v), None) for f in ("aktien_verw", "eps_verw", "eigenkapital", "gewinn")}
    if not kurs or any(not v or v <= 0 for v in letzt.values()):
        return []
    a, eps, ek, gw = (letzt[f] for f in ("aktien_verw", "eps_verw", "eigenkapital", "gewinn"))
    alle = [v for _, v in k["aktien_verw"] if v and v > 0]
    if max(alle) / min(alle) > 30:
        return []             # Jahre uneinheitlich: Sache von _aktien
    q = _potenz(a, gw / eps, .35)
    if q in (1e3, 1e6) and kurs * a / ek < .01:      # nur die Aktienzahl in Tausend/Millionen, Gewinn je Aktie stimmt
        k["aktien_verw"] = [[e, round(v * q) if v else v] for e, v in k["aktien_verw"]]
        return [f"Aktienzahl in allen Jahren in anderer Einheit (Faktor {q:g}), angeglichen (Gegenprobe Kurs und Gewinn je Aktie)"]
    if abs(math.log(a * eps / gw)) > .3:
        return []
    kgv, kbv = kurs / eps, kurs * a / ek
    for f in (100, 1000, .01, .001):
        if (kgv > 600 and kbv > 100 if f > 1 else kgv < .6 and kbv < .03) and 4 < kgv / f < 90 and .3 < kbv / f < 40:
            for feld, q in (("aktien_verw", 1 / f), ("eps_verw", f)):
                k[feld] = [[e, (round(v * q) if feld == "aktien_verw" else round(v * q, 4)) if v else v] for e, v in k[feld]]
            for feld in ("eps_ber", "dividende_je_aktie_ber"):
                if feld in k:
                    k[feld] = [[e, round(v * f, 4) if v else v] for e, v in k[feld]]
            return [f"Aktienzahl und Gewinn je Aktie in allen Jahren um Faktor {f:g} verschoben, angeglichen (Gegenprobe Kurs)"]
    return []


def pruefe(fa, kuerzel=None):
    """Ändert fa an Ort und Stelle, gibt neue Hinweise zurück."""
    if not fa or not fa.get("k"):
        return []
    neu = _hk_cent(fa) + _aktien(fa, kuerzel) + _alle_jahre(fa, kuerzel) + _bestand(fa["k"])
    if neu:
        fa["pruefhinweise"] = (fa.get("pruefhinweise") or []) + neu
    return neu


def _aktien(fa, kuerzel):
    k, neu = fa["k"], []
    reihe = {e: v for e, v in k.get("aktien_verw", []) if v and v > 0}
    if len(reihe) < 2:
        return neu
    enden = sorted(reihe)
    ek, eps, gw, ums = (dict(map(tuple, k.get(f, []))) for f in ("eigenkapital", "eps_verw", "gewinn", "umsatz"))
    # 1) Bezugsniveau
    werte = sorted(reihe.values())
    if max(werte) / min(werte) < 30:
        return neu
    gruppen = []
    for e in reversed(enden):
        g = next((g for g in gruppen if abs(math.log(reihe[e] / g[0])) < 1.2), None)
        g.append(reihe[e]) if g else gruppen.append([reihe[e]])
    basis = None
    # Nur eine Gruppe passt zu Gewinn / Gewinn je Aktie (unabhängig gemeldet): die ist richtig
    def passt(e):
        v, g = eps.get(e), gw.get(e)
        return v and g and v * g > 0 and abs(math.log(reihe[e] * v / g)) < .3
    treffer = [g for g in gruppen if any(passt(e) and reihe[e] in g for e in enden)]
    if len(treffer) == 1 and len(gruppen) > 1:
        basis = treffer[0][0]
    kurs = _kurs(kuerzel, fa.get("w"))
    if basis is None and kurs:
        e = max((x for x in ek if ek[x] and ek[x] > 0), default=None)
        if e:   # Kurs-Buchwert-Verhältnis je Gruppe: nur eine Gruppe darf plausibel sein
            ok = [g for g in gruppen if .1 < kurs * g[0] / ek[e] < 60]
            if len(ok) == 1:
                basis = ok[0][0]
    if basis is None:
        gross = max(gruppen, key=len)
        if len(gross) < 3 or 2 * len(gross) <= len(reihe):
            return neu
        basis = gross[0]
    if basis < 1e6 and any(g[0] >= 1e6 for g in gruppen):
        return neu            # weniger als eine Million Aktien, während andere Jahre mehr zeigen: nicht sicher entscheidbar
    # 2) Jahr für Jahr angleichen, ausgehend vom Jahr auf Bezugsniveau, Nachbar für Nachbar
    start = max(e for e in enden if abs(math.log(reihe[e] / basis)) < 1.2)
    i0, p = enden.index(start), {start: 1.0}
    for folge in (range(i0 - 1, -1, -1), range(i0 + 1, len(enden))):
        ziel = reihe[start]
        for i in folge:
            if fa.get("cik") and passt(enden[i]):
                continue                          # SEC meldet Aktienzahl und Gewinn je Aktie getrennt, beide passen: echter Split
            q = _potenz(reihe[enden[i]], ziel, .5)
            if q is None:
                if abs(math.log(reihe[enden[i]] / ziel)) > math.log(15):
                    continue                      # unklar: unverändert lassen, Bezug nicht verschieben
                q = 1.0
            p[enden[i]] = q
            ziel = reihe[enden[i]] * q
    for e, q in p.items():
        if q == 1.0:
            continue
        alt, reihe[e] = reihe[e], round(reihe[e] * q)
        for feld in ("eps_ber", "dividende_je_aktie_ber"):      # mit der falschen Aktienzahl nachgerechnet
            for x in k.get(feld, []):
                if x[0] == e and x[1]:
                    x[1] = round(x[1] / q, 4)
        neu.append(f"aktien_verw {e[:4]}: gemeldet {alt:g}, Größenordnung angeglichen auf {reihe[e]:g}")
    # 3) In den angeglichenen Jahren: Gewinn je Aktie (Cent, Tausendstel) oder Gewinn selbst in falscher Einheit?
    def mitte(r, ohne):
        w = sorted(abs(v) for e, v in r.items() if v and p.get(e, 1.0) == 1.0 and e != ohne)
        return w[len(w) // 2] if w else None
    for e, q in p.items():
        v, g = eps.get(e), gw.get(e)
        if q == 1.0 or not v or not g or v * g < 0:
            continue
        soll = g / reihe[e]
        f = _potenz(v, soll, .25)
        if not f or f == 1.0:
            continue
        me, mg, u = mitte(eps, e), mitte(gw, e), ums.get(e)
        uw = sorted(v2 for x, v2 in ums.items() if v2 and v2 > 0 and x != e)
        jahr = _potenz(u, uw[len(uw) // 2], 1.2) if u and u > 0 and uw else None
        if jahr and jahr != 1.0:      # ganzer Bericht in Tausend oder Millionen: alle Geldbeträge des Jahres angleichen
            for feld, r in k.items():
                if feld in STUECK:
                    continue
                w = sorted(abs(x[1]) for x in r if x[1] and x[0] != e)
                for x in r:
                    if x[0] == e and x[1] and w and abs(math.log(abs(x[1]) * jahr / w[len(w) // 2])) < abs(math.log(abs(x[1]) / w[len(w) // 2])):
                        x[1] = round(x[1] * jahr)
            gw[e] = next((x[1] for x in k.get("gewinn", []) if x[0] == e), g)
            neu.append(f"{e[:4]}: Bericht in anderer Einheit (Faktor {jahr:g}), Geldbeträge angeglichen")
        elif jahr == 1.0 or (me and abs(math.log(abs(v * f) / me)) < abs(math.log(abs(v) / me))):
            eps[e] = round(v * f, 4)
            neu.append(f"eps_verw {e[:4]}: gemeldet {v:g}, Einheitenfehler, korrigiert auf {eps[e]:g}")
        elif mg and abs(math.log(abs(g / f) / mg)) < abs(math.log(abs(g) / mg)):
            gw[e] = round(g / f)
            neu.append(f"gewinn {e[:4]}: gemeldet {g:g}, Einheitenfehler, korrigiert auf {gw[e]:g}")
    # 4) Einzelner Ausreißer zwischen zwei übereinstimmenden Jahren, der sich nicht erklären lässt: entfernen
    for x, e, y in zip(enden, enden[1:], enden[2:]):
        n1, n2 = reihe.get(x), reihe.get(y)
        if n1 and n2 and 1 / 3 < n1 / n2 < 3 and all(abs(math.log(reihe[e] / n)) > math.log(30) for n in (n1, n2)):
            neu.append(f"aktien_verw {e[:4]}: gemeldet {reihe[e]:g}, nicht erklärbar, entfernt")
            reihe[e] = None
            me = mitte(eps, e)
            if eps.get(e) and me and abs(math.log(abs(eps[e]) / me)) > math.log(15):
                neu.append(f"eps_verw {e[:4]}: gemeldet {eps[e]:g}, nicht erklärbar, entfernt")
                eps[e] = None
    if neu:
        for feld, r in (("aktien_verw", reihe), ("eps_verw", eps), ("gewinn", gw)):
            if feld in k:
                k[feld] = [[e, r.get(e, v)] for e, v in k[feld] if r.get(e, v) is not None]
    return neu


def dividende_umrechnen(fa):
    """Dividende je Aktie in fremder Währung (dps_w) mit dem EZB-Kurs am Geschäftsjahresende in die Berichtswährung umrechnen."""
    if not fa or not fa.get("k"):
        return fa
    _hk_cent(fa)
    w, dw = str(fa.get("w") or ""), str(fa.get("dps_w") or "").split(":")[-1]
    r = (fa.get("k") or {}).get("dividende_je_aktie")
    if not dw or not w or dw == w or not r:
        return fa
    neu = []
    for e, v in r:
        a, b = fx(w, e), fx(dw, e)
        if a and b:
            neu.append([e, round(v * a / b, 4)])
    fa = {**fa, "k": {**fa["k"], "dividende_je_aktie": neu}}
    if not neu:
        del fa["k"]["dividende_je_aktie"]
    fa.pop("dps_w")
    fa["dps_umgerechnet"] = dw
    return fa


def reste_umrechnen(fa):
    """Nach dem Zusammenführen: einzelne Jahre aus der zweiten Quelle stehen noch in der Dividendenwährung. Umgerechnet wird,
    wenn erst das zu den gezahlten Dividenden je Aktie (gleiches oder folgendes Jahr) passt."""
    w, dw, k = fa.get("w"), fa.get("dps_umgerechnet"), fa["k"]
    if not dw:
        return fa
    g, a = ({e[:4]: abs(v) for e, v in k.get(f, []) if v} for f in ("dividenden_gezahlt", "aktien_verw"))
    for x in k.get("dividende_je_aktie", []):
        r1, r2 = fx(w, x[0]), fx(dw, x[0])
        j = int(x[0][:4])
        anker = [g[y] / a[y] for y in (str(j), str(j + 1)) if g.get(y) and a.get(y)]
        if not x[1] or not r1 or not r2 or not anker or r1 / r2 > .5:
            continue
        ab = lambda v: min(abs(math.log(v / z)) for z in anker)
        if ab(x[1] * r1 / r2) + .7 < ab(x[1]):
            x[1] = round(x[1] * r1 / r2, 4)
    return fa


def main():
    """Über den Bestand laufen lassen: python3 tools/skala_pruefung.py [--schreiben]"""
    import glob, sys
    schreiben, n = "--schreiben" in sys.argv, 0
    for p in [os.path.join(ROOT, x) for x in ("data/sec/fundamentals.json", "data/esef/fundamentals.json")] + sorted(
            glob.glob(os.path.join(ROOT, "data/esef/firma/*.json"))):
        if os.path.basename(p).startswith("_"):
            continue
        with open(p, encoding="utf-8") as f:
            x = json.load(f)
        ge = 0
        for t, fa in (x["firmen"] if "firmen" in x else {os.path.basename(p)[:-5]: x}).items():
            for h in pruefe(fa, t):
                ge += 1
                print(t, "|", h)
        n += ge
        if ge and schreiben:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(x, f, ensure_ascii=False, separators=(",", ":"))
    print(n, "Änderungen", "geschrieben" if schreiben else "(nur geprüft)")


if __name__ == "__main__":
    main()
