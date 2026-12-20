"""Fair-Value-Seite je Firma: /aktien-hub/<slug>/fair-value/ (Rechner mit Reglern, assets/fair-value.js).
Zwei Rechenwege: Free Cashflow je Aktie / Zielrendite und Gewinn je Aktie x KGV. Keine Seite für REITs und BDCs."""
import datetime as dt
import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _de(x, n=2):
    return f"{x:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _kurse_usd(sym, kurs_usd, kurs_eur):
    """Kurs der letzten vier Wochen in US-Dollar (aus den EUR-Schlusskursen, umgerechnet mit dem aktuellen Verhältnis)."""
    try:
        j = json.load(open(os.path.join(ROOT, "data", "firma-kurse", sym + ".json"), encoding="utf-8"))
        kurse = j["kurse"]
    except Exception:
        return [], ""
    if len(kurse) < 5 or not kurs_eur:
        return [], ""
    letzt = dt.date.fromisoformat(kurse[-1][0])
    ab = (letzt - dt.timedelta(days=28)).isoformat()
    fx = kurs_usd / kurs_eur
    pts = [round(v * fx, 2) for d, v in kurse if d >= ab]
    if len(pts) < 5:
        return [], ""
    pts[-1] = kurs_usd
    return pts, [d for d, v in kurse if d >= ab][0]


def daten(f, k):
    """k: Jahresreihen {Name: {Jahr: Wert}} in Berichtswährung. Gibt das Datenpaket für die Seite zurück oder None."""
    v = f.get("v") or {}
    kp = v.get("kurs_usd")
    if not kp or v.get("sektor") == "Real Estate" or any(m[0] == "Substanzwert" for m in v.get("modellwert_modelle") or []):
        return None
    kgv, bw = v.get("kgv"), v.get("boersenwert_usd")
    d = {"kurs": kp, "datum": v.get("datum"), "kgv": kgv, "fcf_ttm": None, "fcf_3": None, "fcf_5": None, "eps": None, "eps3": None, "jahre": {}}
    if v.get("fcf_usd") and v["fcf_usd"] > 0 and bw:
        aktien = bw / kp
        d["fcf_ttm"] = v["fcf_usd"] / aktien
        if v.get("waehrung") == "USD":
            ocf, cx = k.get("operativer_cf") or {}, k.get("capex") or {}
            fc = {y: ocf[y] - abs(cx[y]) for y in ocf if y in cx}
            jahre = sorted(fc)[-5:]
            if len(jahre) >= 3:
                d["fcf_3"] = sum(fc[y] for y in jahre[-3:]) / 3 / aktien
            if len(jahre) == 5:
                d["fcf_5"] = sum(fc[y] for y in jahre) / 5 / aktien
            d["jahre"] = {y: round(fc[y] / 1e6) for y in jahre}
    if kgv and kgv > 0:
        d["eps"] = kp / kgv
        if v.get("waehrung") == "USD":
            e = k.get("eps_verw") or {}
            ys = sorted(e)[-3:]
            if len(ys) == 3 and all(e[y] and e[y] > 0 for y in ys):
                d["eps3"] = sum(e[y] for y in ys) / 3
    # Plausibilitaet: Liegt der Free Cashflow je Aktie mehr als 5-mal ueber dem Kurs, stimmt die Aktienzahl
    # (Einheitenfehler), dann wird der FCF-Weg weggelassen statt eines Phantomwerts gezeigt.
    if d["fcf_ttm"] is not None and d["fcf_ttm"] > 5 * kp:
        d["fcf_ttm"] = d["fcf_3"] = d["fcf_5"] = None
        d["jahre"] = {}
    if d["fcf_ttm"] is None and d["eps"] is None:
        return None
    mm = v.get("modellwert_modelle") or []
    d["modelle"] = [[m[0], round(m[1], 2), m[2]] for m in mm]
    d["mitte"] = v.get("modellwert_usd")
    d["pts"], d["ab"] = _kurse_usd(f["sym"], kp, v.get("kurs_eur"))
    # Startmodell: Wachstumswerte starten im KGV-Modell, reifere Cashflow-Werte im FCF-Modell.
    # Schwelle: Gewinnwachstum der letzten fünf Jahre von 15 % oder mehr. Ohne FCF immer KGV.
    wachstum = v.get("gewinn_wachstum_5j")
    waechst = wachstum is not None and wachstum >= 15
    d["start"] = "kgv" if (d["fcf_ttm"] is None or waechst) else "fcf"
    return d


def seite(f, d):
    """HTML-Körper der Seite (ohne Rahmen). Pfade für Tiefe drei."""
    name = html.escape(f["name"])
    kp = d["kurs"]
    if d["fcf_ttm"] is not None:
        w = d["fcf_ttm"] / 0.05
        satz = (f"Bei 5 % Zielrendite auf den Free Cashflow ergibt sich ein Fair Value von {_de(w)} USD je Aktie "
                f"(Free Cashflow je Aktie {_de(d['fcf_ttm'])} USD, Kurs {_de(kp)} USD).")
    else:
        w = d["eps"] * 15
        satz = (f"Bei einem KGV von 15 ergibt sich ein Fair Value von {_de(w)} USD je Aktie "
                f"(Gewinn je Aktie {_de(d['eps'])} USD, Kurs {_de(kp)} USD).")
    daten_json = json.dumps(d, ensure_ascii=False).replace("</", "<\\/")
    return (f'<link rel="stylesheet" href="../../../assets/fair-value.css">'
            f'<p class="lead">Was darf die {name}-Aktie kosten? Der Rechner zeigt den Fair Value je Aktie aus dem Free Cashflow und der Rendite, die du verlangst, '
            f'oder aus dem Gewinn und einem KGV. Regler verschieben, dann ändert sich das Ergebnis.</p>'
            f'<div id="fvapp" data-name="{name}"><noscript><p>{html.escape(satz)}</p></noscript></div>'
            f'<h2>So rechnet der Aktien-Hub</h2>'
            f'<p>Beim Free-Cashflow-Weg teilt der Rechner den Free Cashflow je Aktie durch die gewünschte Zielrendite. Beim Gewinn-Weg multipliziert er den Gewinn je Aktie mit einem KGV. '
            f'Wachstum rechnet er nicht ein. Der Fair Value gilt für heute, auf Basis der letzten Zahlen, und ändert sich mit jedem Quartalsbericht und jedem Kurs. '
            f'Liegt der Kurs mehr als 10 % über dem Fair Value, steht „teuer“, mehr als 10 % darunter „günstig“, dazwischen „fair bewertet“. '
            f'Das ist eine eigene Berechnung, kein Kursziel und keine Anlageempfehlung.</p>'
            f'<p>Mehr zur Rechnung: <a href="../../../fortgeschrittene/fair-value-free-cashflow/">Fair Value mit dem Free-Cashflow-Modell</a> '
            f'und <a href="../../../fortgeschrittene/fair-value-kgv/">Fair Value mit dem KGV-Modell</a>.</p>'
            f'<p><a href="../">Zurück zur Aktienseite von {name}</a></p>'
            f'<script>window.FVDATA={daten_json};</script><script src="../../../assets/fair-value.js"></script>')
