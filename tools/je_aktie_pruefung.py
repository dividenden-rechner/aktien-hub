"""Prüft Werte je Aktie (Dividende, Gewinn) auf Einheitenfehler, z. B. Cent statt Euro (360,00 statt 3,60).

Ein Wert gilt nur als falsch, wenn er um mehr als Faktor 15 von ALLEN verfügbaren Vergleichswerten abweicht:
  - gleiche Kennzahl und gleiches Jahr in der zweiten Datenquelle (data/boerse-de/fundamentals.json)
  - gezahlte Dividenden des Folgejahres (bzw. Gewinn) geteilt durch die Aktienzahl
  - Nachbarjahre derselben Reihe, die selbst unauffällig sind
Korrigiert (Faktor 100) wird nur, wenn ein Vergleichswert das Ergebnis bestätigt. Sonst wird der Wert entfernt, falls die
zweite Datenquelle widerspricht oder er auch aus der eigenen Reihe fällt. Geschätzt wird nie. Jede Änderung steht in fa["pruefhinweise"].

Aufruf aus esef_fundamentals.py, esef_universum.py und asien_jpkr.py. Von Hand über den ganzen Bestand:
  python3 tools/je_aktie_pruefung.py [--schreiben]
"""
import glob, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRENZE = 15
_REF = _KORR = None
# Japan: gemeldete Werte sind nicht an Aktiensplits angepasst (z. B. NTT 25:1), deshalb nur grobe Ausreißer entfernen
ASIEN = {"korrigieren": False, "grenze": 300}


def referenz(kuerzel):
    global _REF
    if _REF is None:
        try:
            with open(os.path.join(ROOT, "data/boerse-de/fundamentals.json"), encoding="utf-8") as f:
                _REF = json.load(f)["firmen"]
        except (OSError, ValueError, KeyError):
            _REF = {}
    return _REF.get(kuerzel or "")


def korrekturen(kuerzel):
    """Von Hand belegte Werte aus data/korrekturen-je-aktie.json."""
    global _KORR
    if _KORR is None:
        try:
            with open(os.path.join(ROOT, "data/korrekturen-je-aktie.json"), encoding="utf-8") as f:
                _KORR = json.load(f)
        except (OSError, ValueError):
            _KORR = {}
    return _KORR.get(kuerzel or "") or {}


def _anwenden(fa, kuerzel):
    k, neu, c = fa["k"], [], korrekturen(kuerzel)
    for feld, werte in c.items():
        if not isinstance(werte, dict):
            continue
        r = {e: v for e, v in k.get(feld, [])}
        for j, v in werte.items():
            e = next((x for x in r if str(x)[:4] == j), f"{j}-12-31")
            if r.get(e) == v:
                continue
            neu.append(f"{feld} {j}: {r.get(e)} von Hand ersetzt durch {v} ({c['grund']})")
            if v is None:
                r.pop(e, None)
            else:
                r[e] = v
        if r:
            k[feld] = [[e, r[e]] for e in sorted(r)]
        else:
            k.pop(feld, None)
    return neu


def _jahre(fa, k):
    return {str(e)[:4]: v for e, v in ((fa or {}).get("k") or {}).get(k, []) if v is not None}


def _weit(v, a, g=GRENZE):
    return v / a > g or v / a < 1 / g


def pruefe(fa, kuerzel=None, korrigieren=True, grenze=GRENZE):
    """Ändert fa an Ort und Stelle und gibt die Liste der neuen Hinweise zurück."""
    k, neu = fa.get("k") or {}, []
    ref = referenz(kuerzel)
    if ref and ref.get("w") and fa.get("w") and ref["w"] != fa["w"]:
        ref = None
    av, w = _jahre(fa, "aktien_verw"), str(fa.get("w") or "")
    aktien = lambda j: next((av[x] for x in (j, str(int(j) + 1), str(int(j) - 1)) if av.get(x)), None)
    for feld, gesamt, versatz in (("dividende_je_aktie", "dividenden_gezahlt", 1), ("eps_verw", "gewinn", 0)):
        if feld not in k:
            continue
        fremd = feld == "dividende_je_aktie" and fa.get("dps_w") and not str(fa["dps_w"]).endswith(w)
        reihe, ges, rf = _jahre(fa, feld), _jahre(fa, gesamt), {} if fremd else _jahre(ref, feld)
        if fremd:
            ges = {}
        anker = {}   # Jahr -> [(Wert, Toleranz)]
        for j, v in reihe.items():
            a = []
            if rf.get(j):
                a.append((abs(rf[j]), .10))
            g, n = ges.get(str(int(j) + versatz)), aktien(str(int(j) + versatz))
            if g and n and g * v > 0:
                a.append((abs(g / n), .12))
            anker[j] = a
        fest = {j for j, v in reihe.items() if v and any(not _weit(abs(v), a, grenze) for a, _ in anker[j])}
        weg, tausch = set(), {}
        for j, v in sorted(reihe.items()):
            if not v or j in fest:
                continue
            nb = []
            if feld == "dividende_je_aktie" or not anker[j]:
                for x in sorted((y for y in fest if y != j and reihe[y]), key=lambda y: abs(int(y) - int(j)))[:1]:
                    nb = [(abs(reihe[x]), .40)]
            alle = anker[j] + nb
            if not alle or not all(_weit(abs(v), a, grenze) for a, _ in alle):
                continue
            pruef = [x for x in anker[j] if x[1] == .10] or alle   # zweite Datenquelle entscheidet, wenn vorhanden
            belegt = korrigieren and any(abs(abs(v) / 100 / a - 1) <= t for a, t in pruef)
            if belegt and not (rf.get(j) == 0):
                tausch[j] = round(v / 100, 4)
                neu.append(f"{feld} {j}: gemeldet {v}, Einheitenfehler, korrigiert auf {tausch[j]}")
                continue
            # Entfernen nur, wenn die zweite Datenquelle widerspricht oder der Wert auch aus der eigenen Reihe fällt
            andere = sorted(abs(reihe[y]) for y in fest if reihe[y]) or sorted(abs(x) for y, x in reihe.items() if y != j and x)
            if (j in rf and feld == "dividende_je_aktie") or (andere and abs(v) / andere[len(andere) // 2] > grenze):
                weg.add(j)
                neu.append(f"{feld} {j}: gemeldet {v}, Einheit unklar, entfernt")
        if weg or tausch:
            k[feld] = [[e, tausch.get(str(e)[:4], v)] for e, v in k[feld] if str(e)[:4] not in weg]
            if not k[feld]:
                del k[feld]
    # Gewinn je Aktie als Dividende getaggt: zwei oder mehr Jahre exakt gleich und nicht durch die zweite Quelle bestätigt
    d, e, rf = _jahre(fa, "dividende_je_aktie"), _jahre(fa, "eps_verw"), _jahre(ref, "dividende_je_aktie")
    gleich = {j for j, v in d.items() if v and v == e.get(j) and not (rf.get(j) and abs(v / rf[j] - 1) < .05)}
    if len(gleich) >= 2:
        k["dividende_je_aktie"] = [z for z in k["dividende_je_aktie"] if str(z[0])[:4] not in gleich]
        if not k["dividende_je_aktie"]:
            del k["dividende_je_aktie"]
        neu += [f"dividende_je_aktie {j}: gemeldet {d[j]}, ist der Gewinn je Aktie, entfernt" for j in sorted(gleich)]
    neu += _anwenden(fa, kuerzel)
    if neu:
        fa["pruefhinweise"] = (fa.get("pruefhinweise") or []) + neu
    return neu


def main():
    schreiben, n = "--schreiben" in sys.argv, 0
    for p in ["data/esef/fundamentals.json"] + sorted(glob.glob(os.path.join(ROOT, "data/esef/firma/*.json"))
                                                      + glob.glob(os.path.join(ROOT, "data/asien/firma/*.json"))):
        pfad = os.path.join(ROOT, p)
        if os.path.basename(p).startswith("_"):
            continue
        with open(pfad, encoding="utf-8") as f:
            roh = f.read()
        x = json.loads(roh)
        firmen = x["firmen"] if "firmen" in x else {os.path.basename(p)[:-5]: x}
        ge = 0
        for t, fa in firmen.items():
            if "/asien/" in pfad and not str(fa.get("quelle") or "").startswith("EDINET"):
                continue
            h = pruefe(fa, t, **(ASIEN if "/asien/" in pfad else {}))
            ge += len(h)
            for z in h:
                print(t, "|", z)
        n += ge
        if ge and schreiben:
            fein = None if "\n" not in roh.strip() else 1 if roh.startswith('{\n "') else 2
            with open(pfad, "w", encoding="utf-8") as f:
                f.write(json.dumps(x, ensure_ascii=False, indent=fein, separators=(",", ":") if fein is None and '": ' not in roh[:300] else None)
                        + ("\n" if roh.endswith("\n") else ""))
    print(n, "Änderungen", "geschrieben" if schreiben else "(nur geprüft)")


if __name__ == "__main__":
    main()
