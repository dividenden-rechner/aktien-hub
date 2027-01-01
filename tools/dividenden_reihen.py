"""Dividendenreihen: recherchierte Jahreswerte einsetzen und Wachstum nur aus einer einheitlichen Reihe rechnen."""
import json, os

PFAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "dividenden-reihen.json")
_REIHEN = None


def reihen():
    global _REIHEN
    if _REIHEN is None:
        try:
            _REIHEN = json.load(open(PFAD, encoding="utf-8"))["firmen"]
        except FileNotFoundError:
            _REIHEN = {}
    return _REIHEN


def anwenden(f, kuerzel):
    """Ersetzt die Dividendenreihe einer Firma durch die recherchierte (data/dividenden-reihen.json). Nur Jahre mit Abschluss."""
    r = reihen().get(kuerzel)
    if not r or not f.get("k"):
        return f
    enden = {}
    for feld in ("umsatz", "gewinn", "eigenkapital", "bilanzsumme", "dividenden_gezahlt", "dividende_je_aktie", "dividende_je_aktie_ber"):
        for e, _ in f["k"].get(feld) or []:
            enden[e[:4]] = max(e, enden.get(e[:4], ""))
    neu = [[enden[j], v] for j, v in sorted(r["jahre"].items()) if j in enden]
    if neu:
        f["k"]["dividende_je_aktie"] = neu
        f["k"].pop("dividende_je_aktie_ber", None)
    return f


def geschaeftsjahr(ende):
    """Abschlüsse in den ersten beiden Januarwochen (z. B. Johnson & Johnson, 2. Januar 2022) gehören zum Vorjahr."""
    return int(ende[:4]) - (1 if ende[5:7] == "01" and ende[8:10].isdigit() and int(ende[8:10]) <= 15 else 0)


def wachstum(reihe, jahre=5, mindestens=2):
    """Jährliches Wachstum nach Geschäftsjahren (nicht nach Listenplätzen, sonst verfälschen fehlende Jahre). -> (Prozent, Jahre)
    Kein Wert, wenn die Dividende im Zeitraum ausfiel oder das Ausgangsjahr ein Kürzungsjahr war (unter 55 % des Vorjahres):
    Die Erholung danach wäre sonst als Wachstum zu lesen."""
    d = {geschaeftsjahr(e): v for e, v in reihe or [] if v and v > 0}
    if not d:
        return None, None
    ende = max(d)
    for n in range(jahre, mindestens - 1, -1):
        a = ende - n
        if a not in d:
            vor, nach = [x for x in d if x < a], [x for x in d if x > a]
            if vor and nach and d[min(nach)] < 0.9 * d[max(vor)]:   # nach der Lücke weniger als davor: Ausfall, kein Wachstum
                return None, None
            continue   # reine Datenlücke: kürzerer Zeitraum
        davor = [x for x in d if x < a]
        if davor and max(davor) >= a - 2 and d[a] < 0.55 * d[max(davor)]:
            return None, None
        return round(((d[ende] / d[a]) ** (1 / n) - 1) * 100, 1), n
    return None, None


def reine_reihe(gemeldet, berechnet):
    """Gemeldete und aus der Zahlungssumme berechnete Dividenden nie mischen: die gemeldeten, wenn sie mindestens zwei Jahre
    überspannen, sonst die berechneten, sofern sie genauso aktuell sind."""
    g, b = gemeldet or [], berechnet or []
    if not g:
        return b
    if geschaeftsjahr(g[-1][0]) - geschaeftsjahr(g[0][0]) >= 2 or not b or b[-1][0] < g[-1][0]:
        return g
    return b


def jahresbetrag_aus_quartalen(quartale, letztes_gj, heute):
    """Aktuelle Jahresdividende aus den Quartalsberichten (SEC): letzte Quartalsdividende x 4.
    Nur wenn das Muster klar ist: frisch (höchstens 240 Tage), zwei gleiche Beträge in Folge oder eine übliche Erhöhung (bis 25 %)
    nach gleichbleibenden Vorquartalen, und das Ergebnis in der Nähe des letzten Geschäftsjahres."""
    import datetime
    q = [(e, v) for e, v, *_ in quartale or [] if v and v > 0][-4:]
    if len(q) < 2 or not letztes_gj or letztes_gj <= 0:
        return None
    if (heute - datetime.date.fromisoformat(q[-1][0])).days > 240:
        return None
    a, b = q[-2][1], q[-1][1]
    gleich = abs(b / a - 1) < 0.005
    erhoeht = len(q) >= 3 and 1 < b / a <= 1.25 and abs(a / q[-3][1] - 1) < 0.005
    if not (gleich or erhoeht):
        return None
    jahr = b * 4
    # Drei gleiche Beträge in Folge innerhalb von rund neun Monaten: neues Niveau nach Start, Kürzung oder Abspaltung (PayPal, DuPont)
    tage = (datetime.date.fromisoformat(q[-1][0]) - datetime.date.fromisoformat(q[-3][0])).days if len(q) >= 3 else 999
    if gleich and tage <= 290 and abs(a / q[-3][1] - 1) < 0.005:
        return round(jahr, 4)
    return round(jahr, 4) if 0.95 <= jahr / letztes_gj <= 1.35 else None


def zahlungen_glaetten(gezahlt, erwartet, letztes_gj):
    """Ausgezahlte Dividenden der letzten zwölf Monate enthalten je nach Zahltag drei oder fünf Quartalszahlungen (z. B. Coca-Cola 2026).
    Liegt die Summe mehr als 13 % neben Dividende x Aktienzahl und passt diese zum letzten vollen Jahr, gilt Dividende x Aktienzahl."""
    if not gezahlt or not erwartet or not letztes_gj:
        return gezahlt
    g, e, j = abs(gezahlt), abs(erwartet), abs(letztes_gj)
    return e if not 0.87 <= g / e <= 1.13 and 0.9 <= e / j <= 1.2 else g


def beschluss_waehlen(meldungen, rhythmus, letztes_gj):
    """Passenden Dividendenbeschluss wählen -> (Betrag, Zahlungen pro Jahr) oder (None, None).
    Pressemitteilungen zu Übernahmen nennen auch die Dividende der anderen Firma (Essential Utilities/American Water), und ohne
    gesicherten Rhythmus wird ein Halbjahreszahler leicht vervierfacht. Maßstab ist deshalb das letzte Geschäftsjahr:
    erst der neueste Beschluss, dann ältere, dann andere Rhythmen."""
    if not meldungen:
        return None, None
    neu = list(reversed(meldungen))
    if not letztes_gj or letztes_gj <= 0:
        return neu[0]["betrag"], rhythmus
    passt = lambda b, r, lo=0.45, hi=1.8: r and lo <= b * r / letztes_gj <= hi
    for m in neu[:4]:
        if passt(m["betrag"], rhythmus):
            return m["betrag"], rhythmus
    wahl = [(abs(m["betrag"] * r / letztes_gj - 1.05), m["betrag"], r) for m in neu[:4] for r in (4, 2, 12, 1) if passt(m["betrag"], r, 0.85, 1.35)]
    return min(wahl)[1:] if wahl else (None, None)


def aeltestes_jahr(heute):
    """Ältestes Geschäftsjahr, dessen Dividende noch gezeigt wird. Bis Ende April gilt das Vorjahr weiter: Die neuen Jahresberichte
    erscheinen erst im Frühjahr, sonst verschwinden an Neujahr Dutzende Renditen (Enel, UniCredit)."""
    return heute.year - (3 if heute.month <= 4 else 2)
