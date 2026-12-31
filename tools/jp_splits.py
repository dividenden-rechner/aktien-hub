"""Aktiensplits japanischer Firmen aus den amtlichen Berichten (EDINET) ablesen und Werte je Aktie angleichen.

Beleg für einen Split: Der neue Bericht rechnet Gewinn bzw. Reinvermögen je Aktie älterer Jahre auf die neue Aktienzahl um. Dasselbe
Jahr in zwei aufeinanderfolgenden Berichten ergibt deshalb genau das Splitverhältnis. Dividenden rechnen die Firmen meist nicht um.
Splitjahr: Zwischen- und Schlussdividende können vor bzw. nach dem Split liegen, deshalb werden beide getrennt angeglichen.
"""
import math

VERH = [1.1, 1.2, 1.25, 1.3, 1.5, 2, 2.5, 3, 4, 5, 6, 7, 8, 10, 15, 20, 25, 30, 50, 100]
VERH = VERH + [1 / x for x in VERH if x >= 2]


def _nahe(q, menge, tol=.012):
    b = min(menge, key=lambda x: abs(math.log(q / x)))
    return b if abs(math.log(q / b)) <= tol else None


def _werte(dok, name):
    """{(Enddatum, Einzelabschluss?): Wert}"""
    return {(dok["ktx"][c], c.endswith("_NonConsolidatedMember")): v for c, (v, _) in (dok["w"].get(name) or {}).items() if c in dok["ktx"]}


def _nichtkons(dok, name):
    w = _werte(dok, name)
    return {e: v for (e, nk), v in w.items() if nk} or {e: v for (e, nk), v in w.items()}


def ereignisse(doks):
    """[(Ende des letzten alten Berichts, Ende des ersten neuen Berichts, Faktor)]"""
    aus = []
    for a, b in zip(doks, doks[1:]):
        stimmen = {}
        for n in a["w"]:
            if "PerShare" not in n or "Dividend" in n or "Preferred" in n:
                continue
            A, B = _werte(a, n), _werte(b, n)
            for k in A.keys() & B.keys():
                if A[k] and B[k] and A[k] / B[k] > 0 and min(abs(A[k]), abs(B[k])) >= 1:
                    q = A[k] / B[k]
                    if abs(math.log(q)) > .08:
                        f = _nahe(q, VERH, .006)
                        if f:
                            stimmen.setdefault(f, set()).add((n, k))
        if stimmen:
            f = max(stimmen, key=lambda x: len(stimmen[x]))
            if len(stimmen[f]) >= 2 and _aktien_passen(doks, a["ende"], b["ende"], f):
                aus.append((a["ende"], b["ende"], f))
    return aus


def _aktien(doks):
    return {d["ende"]: (_nichtkons(d, "TotalNumberOfIssuedSharesSummaryOfBusinessResults") or {}).get(d["ende"]) for d in doks}


def _aktien_passen(doks, alt, neu, f):
    """Gegenprobe: Die Zahl ausgegebener Aktien muss mitspringen (im neuen oder im folgenden Bericht). Sonst ist es nur eine
    Umstellung der Rechnungslegung. Liegt der Split nach dem letzten Bericht, zählt das Verhältnis allein (ab Faktor 2)."""
    akt = _aktien(doks)
    enden = [d["ende"] for d in doks]
    folge = [akt.get(e) for e in enden[enden.index(neu):][:2]]
    tol = .25 if f >= 1.9 or f <= .55 else .03
    if akt.get(alt) and any(x and abs(math.log(x / akt[alt] / f)) < tol for x in folge):
        return True
    return neu == enden[-1] and (f >= 1.9 or f <= .55)


def dividenden(doks, ev, gezahlt=None):
    """Angeglichene Dividende je Aktie {Ende: (Wert, Zwischen, Schluss)} auf Basis der heutigen Aktienzahl.
    gezahlt = {Ende: gezahlte Dividenden}: entscheidet im Splitjahr, ob die Zwischendividende noch auf altem Stand ist."""
    ges, zw, erst, basis = {}, {}, {}, {}
    for d in doks:
        for e, v in _nichtkons(d, "DividendPaidPerShareSummaryOfBusinessResults").items():
            ges[e] = v
            erst.setdefault(e, v) if e != d["ende"] else erst.__setitem__(e, v)
        for e, v in _nichtkons(d, "InterimDividendPaidPerShareSummaryOfBusinessResults").items():
            zw.setdefault(e, v) if e != d["ende"] else zw.__setitem__(e, v)
    akt = _aktien(doks)
    jahre, erg, hin = sorted(ges), {}, []
    # Split im ersten vorliegenden Jahr: kein Vorbericht, Summe aus alter Zwischen- und neuer Schlussdividende -> weglassen
    if doks:
        n = _nichtkons(doks[0], "TotalNumberOfIssuedSharesSummaryOfBusinessResults")
        vor = [n[x] for x in sorted(n) if x < doks[0]["ende"]]
        if vor and vor[-1] and n.get(doks[0]["ende"]) and not .55 < n[doks[0]["ende"]] / vor[-1] < 1.9 and zw.get(doks[0]["ende"]):
            hin.append(f"{doks[0]['ende'][:4]}: Split im ersten vorliegenden Jahr, bis dahin entfernt")
            jahre = [x for x in jahre if x > doks[0]["ende"]]
    # Wirksamkeit je Ereignis: vor Geschäftsjahresende (Aktienzahl springt im ersten neuen Bericht) oder erst danach
    wirk = []
    for alt, neu, f in ev:
        q = akt.get(neu) / akt[alt] if akt.get(alt) and akt.get(neu) else None
        wirk.append((neu, f, q is not None and abs(math.log(q / f)) < abs(math.log(q))))
    for i, e in enumerate(jahre):
        g, z = erst.get(e, ges[e]), zw.get(e)
        s = None if z is None or g < z else g - z
        fz = fs = 1.0
        unklar = False
        for neu, f, imjahr in wirk:
            if e < neu:
                fz *= f; fs *= f
            elif e == neu:
                if not imjahr:
                    fz *= f; fs *= f
                    continue
                v = jahre[i - 1] if i else None
                spaeter = math.prod(x for n, x, _ in wirk if n > neu)
                if z is None:
                    # Zahlt die Firma nur einmal im Jahr (gezahlt = ganze Vorjahresdividende), ist die Summe schon auf neuem Stand.
                    # Sonst fehlt nur die Angabe der Zwischendividende, die Aufteilung ist dann nicht belegbar.
                    vw = (erg.get(v) or (0,))[0] * spaeter * (akt.get(e) or 0) if v else 0
                    if not (vw and (gezahlt or {}).get(e) and .9 < abs(gezahlt[e]) / vw < 1.05):
                        unklar = True
                    continue
                sv = erg.get(v, (0, 0, None))[2] if v else None
                if (gezahlt or {}).get(e) and sv is not None and akt.get(e) and s is not None:
                    # je Variante: Schlussdividende Vorjahr + Zwischendividende, mal Aktien, gegen gezahlte Dividende
                    ab = {x: abs(math.log(abs(gezahlt[e]) / ((sv * spaeter + z / x) * akt[e]))) for x in (1.0, f)}
                    fz *= min(ab, key=ab.get)
                elif v and zw.get(v) and abs(math.log(z / zw[v])) < abs(math.log(z * f / zw[v])):
                    fz *= f
        if unklar:
            hin.append(f"{e[:4]}: Splitjahr ohne Zwischendividende, entfernt")
            continue
        if z is None and fz != fs:
            fz = fs
        w = z / fz + s / fs if s is not None and z is not None else g / fs
        # Hat die Firma die ältere Dividende in einem späteren Bericht selbst umgerechnet, zählt das als Gegenprobe
        if ges[e] != g and ges[e]:
            rest = 1.0
            letzter = max(d["ende"] for d in doks if e in _nichtkons(d, "DividendPaidPerShareSummaryOfBusinessResults"))
            for neu, f, _ in wirk:
                if neu > letzter:
                    rest *= f
            eigen = ges[e] / rest
            if abs(eigen / w - 1) > .03 if w else False:
                hin.append(f"{e[:4]}: berechnet {w:.2f}, Firma selbst {eigen:.2f}")
                w = eigen
        erg[e] = (w, z / fz if z is not None else None, s / fs if s is not None else None)
    return erg, hin


def aktien_heute(doks, ev):
    """{Ende: ausgegebene Aktien auf heutiger Basis}"""
    akt, aus = _aktien(doks), {}
    for e, n in akt.items():
        if not n:
            continue
        for alt, neu, f in ev:
            gesprungen = akt.get(neu) and akt.get(alt) and abs(math.log(akt[neu] / akt[alt] / f)) < abs(math.log(akt[neu] / akt[alt]))
            if e < neu or (e == neu and not gesprungen):
                n *= f
        aus[e] = n
    return aus


def gewinn_je_aktie(doks, ev, reihe, gewinn=None):
    """Gewinn je Aktie: je Jahr feststellen, welche Splits im gespeicherten Wert schon stecken, Rest nachholen."""
    neu, heute = {}, aktien_heute(doks, ev)
    for e, v in reihe.items():
        eigen = next((d for d in doks if d["ende"] == e), None)
        faktoren = [f for alt, _, f in ev if e <= alt]
        if not faktoren or not v:
            neu[e] = v
            continue
        # Erste Wahl: Gewinn / Gewinn je Aktie muss zur Aktienzahl auf heutiger Basis passen
        g = (gewinn or {}).get(e)
        if g and heute.get(e) and g * v > 0:
            stufen = [math.prod(faktoren[i:]) for i in range(len(faktoren) + 1)]   # noch nachzuholende Splits
            b = min(stufen, key=lambda x: abs(math.log(g / (v / x) / heute[e])))
            if abs(math.log(g / (v / b) / heute[e])) < .35:
                neu[e] = v / b
                continue
        ur = None
        if eigen:
            for n in eigen["w"]:
                if "EarningsLossPerShare" in n or "EarningsPerShare" in n:
                    for (x, nk), u in _werte(eigen, n).items():
                        if x == e and u and u * v > 0:
                            q = u / v
                            if ur is None or abs(math.log(_stufe(q, faktoren)[1])) < abs(math.log(_stufe(ur, faktoren)[1])):
                                ur = q
        if ur is None:
            continue                    # Jahr vor dem ersten Bericht: Stand unbekannt, lieber weglassen
        schon, _ = _stufe(ur, faktoren)
        neu[e] = v / (math.prod(faktoren) / schon)
    return neu


def _stufe(q, faktoren):
    st, p = [1.0], 1.0
    for f in faktoren:
        p *= f
        st.append(p)
    b = min(st, key=lambda x: abs(math.log(q / x)))
    return b, q / b


def anpassen(doks, reihen):
    """Reihen aus asien_jpkr.jp_reihen an Aktiensplits angleichen. Gibt (Ereignisse, Hinweise) zurück."""
    doks = sorted(doks, key=lambda d: d.get("ende") or "")
    ev = ereignisse(doks)
    if reihen.get("dividende_je_aktie"):
        d, hin = dividenden(doks, ev, reihen.get("dividenden_gezahlt"))
        if ev or hin:
            reihen["dividende_je_aktie"] = {e: round(v[0], 4) for e, v in d.items()}
    else:
        hin = []
    if ev:
        for f in ("_eps_unv", "_eps_verw"):
            if reihen.get(f):
                reihen[f] = {e: round(v, 4) for e, v in gewinn_je_aktie(doks, ev, reihen[f], reihen.get("gewinn")).items()}
    return ev, hin
