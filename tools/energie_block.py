"""Gemeinsame Bausteine fuer den Energiemarkt: Tabellenzeilen mit Mini-Verlauf aus data/energie/*.json und der Datenblock,
der in Artikel und Firmenseiten von Oel-, Gas- und Stromwerten eingebaut wird (Zuordnung: Kuerzel -> Reihen, siehe KLASSEN)."""
import html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENERGIE = os.path.join(ROOT, "data", "energie")
SEITE = "aktien-hub/energie-markt/"
N_SPARK = {"daily": 90, "weekly": 52, "monthly": 24, "semiannual": 10}

# Kuerzel-Klassen: (Kuerzel, Reihen, Satz ueber dem Block)
KLASSEN = [
    ({"XOM", "CVX", "COP", "SHEL", "SHEL.L", "BP", "BP.L", "TTE", "TTE.PA", "ENI.MI", "EQNR.OL", "OXY", "EOG", "REP.MC", "OMV.VI"},
     ["brent-termin", "wti", "rohoel-lager", "benzin"], "Marktdaten zum Umfeld von Öl- und Gaskonzernen."),
    ({"PSX", "VLO", "MPC"}, ["brent-termin", "benzin", "diesel", "raffinerie-auslastung"], "Marktdaten zum Umfeld von Raffinerien."),
    ({"HAL"}, ["wti", "brent-termin", "rohoel-produktion"], "Marktdaten zum Umfeld von Ölfeld-Dienstleistern."),
    ({"KMI", "WMB", "OKE", "ATO", "NJR", "NFG"}, ["henry-hub", "erdgas-speicher", "rohoel-produktion"], "Marktdaten zum Umfeld von Gasversorgern und Pipelines."),
    ({"RWE.DE", "EOAN.DE"}, ["strom-de", "gasspeicher-de", "wind-de", "solar-de"], "Marktdaten zum deutschen Strom- und Gasmarkt."),
    ({"ENEL.MI"}, ["strom-it", "gasspeicher-eu", "strom-de"], "Marktdaten zum europäischen Strom- und Gasmarkt."),
    ({"IBE.MC", "EDP.LS"}, ["strom-es", "gasspeicher-eu", "strom-de"], "Marktdaten zum europäischen Strom- und Gasmarkt."),
    ({"ENGI.PA"}, ["strom-fr", "gasspeicher-eu", "strom-de"], "Marktdaten zum europäischen Strom- und Gasmarkt."),
    ({"SSE.L", "NG.L"}, ["gasspeicher-eu", "strom-de", "strom-fr"], "Marktdaten zum europäischen Strom- und Gasmarkt."),
    ({"AEE", "AEP", "CMS", "CNP", "D", "DTE", "DUK", "ED", "EIX", "ES", "ETR", "EXC", "FE", "LNT", "NEE", "NI", "PCG", "PEG", "PPL", "SO", "SRE", "WEC", "XEL"},
     ["strompreis", "henry-hub", "erdgas-speicher", "kernkraft-ausfall"], "Marktdaten zum Umfeld von Stromversorgern in den USA."),
]


def de(v, dez=None):
    if dez is None:
        dez = 0 if abs(v) >= 1000 else (1 if abs(v) >= 100 else 2)
    return f"{v:,.{dez}f}".replace(",", "§").replace(".", ",").replace("§", ".")


def datum(p):
    if re.match(r"^\d{4}-S[12]$", p):
        return f"{p[-1]}. Halbjahr {p[:4]}"
    return ".".join(reversed(p.split("-")))


def spark(pts, freq):
    v = [p[1] for p in pts[-N_SPARK.get(freq, 52):]]
    if len(v) < 2:
        return ""
    lo, hi = min(v), max(v)
    rng = (hi - lo) or 1
    xy = " ".join(f"{i * 100 / (len(v) - 1):.1f},{26 - (x - lo) * 24 / rng:.1f}" for i, x in enumerate(v))
    return (f'<svg class="sp" viewBox="0 0 100 28" preserveAspectRatio="none" role="img" aria-label="Verlauf"><polyline fill="none" stroke="#2f9e5b" stroke-width="2" '
            f'vector-effect="non-scaling-stroke" stroke-linejoin="round" stroke-linecap="round" points="{xy}"/></svg>')


def zeile(sid):
    p = os.path.join(ENERGIE, sid + ".json")
    if not os.path.exists(p):
        return ""
    d = json.load(open(p, encoding="utf-8"))
    a, b = d["letzter"], d["vorher"]
    delta = a - b
    pct = (delta / b * 100) if b else 0
    pfeil = "–" if abs(delta) < 1e-9 else ("▲" if delta > 0 else "▼")
    dez = 0 if abs(a) >= 1000 else (1 if abs(a) >= 100 or d["einheit"].startswith(("Prozent", "Gigawatt")) else 2)
    if sid in ("benzin", "diesel"):
        dez = 3
    aend = f"{pfeil} {de(abs(pct), 1)} %" if pfeil != "–" else "unverändert"
    prog = " (Prognose)" if sid.startswith("prognose") else ""
    return (f'<tr><td class="n"><b>{html.escape(d["name"])}</b><span class="u">{html.escape(d["einheit"])} · Stand {datum(d["stand"])}{prog}</span></td>'
            f'<td class="v">{de(a, dez)}</td><td class="c">{aend}</td><td class="s">{spark(d["punkte"], d["frequenz"])}</td></tr>')


CSS = ("<style>.em h2{margin:28px 0 8px;font-size:1.15rem}.em table{width:100%;border-collapse:collapse;table-layout:fixed}"
       ".em th{font-size:.72rem;text-transform:uppercase;letter-spacing:.04em;color:var(--mut,#5d6b78);text-align:right;padding:6px 6px;border-bottom:1px solid var(--line,#dfe5ea)}"
       ".em th:first-child{text-align:left}.em td{padding:9px 6px;border-bottom:1px solid var(--line,#dfe5ea);vertical-align:middle;font-size:.92rem}"
       ".em td.n{width:47%;text-align:left}.em td.n b{display:block;font-weight:600;line-height:1.25}.em .u{display:block;font-size:.76rem;color:var(--mut,#5d6b78);margin-top:2px}"
       ".em td.v{text-align:right;font-weight:600;white-space:nowrap;width:16%}.em td.c{text-align:right;white-space:nowrap;font-size:.82rem;color:var(--mut,#5d6b78);width:16%}"
       ".em td.s{width:21%;padding-left:12px}.em svg.sp{width:100%;height:28px;display:block}.em .mt{color:var(--mut,#5d6b78);font-size:.85rem}"
       ".em ul{padding-left:18px}.em li{margin:6px 0}.em .qu{font-size:.82rem;color:var(--mut,#5d6b78);margin-top:14px}"
       "@media(max-width:560px){.em td.n{width:44%}.em td.s{width:18%}.em td.c{font-size:.74rem}.em td{font-size:.86rem;padding:8px 4px}}</style>")


def lauf_stand():
    try:
        s = json.load(open(os.path.join(ENERGIE, "index.json"), encoding="utf-8")).get("stand", "")
        return ".".join(reversed(s[:10].split("-"))) if s else ""
    except Exception:
        return ""


def block(symbol, pre):
    """Datenblock fuer Artikel und Firmenseiten. pre: Pfad zur Hauptebene (zum Beispiel '../../'). Leer, wenn das Kuerzel nicht zugeordnet ist."""
    sym = (symbol or "").strip().upper()
    for syms, ids, satz in KLASSEN:
        if sym in syms:
            rows = "".join(zeile(i) for i in ids)
            if not rows:
                return ""
            return (f'<section class="em energie-block">{CSS}<h2>Energiemarkt: Stand {lauf_stand()}</h2><p class="meta">{html.escape(satz)}</p>'
                    f'<table><thead><tr><th>Reihe</th><th>Aktuell</th><th>Änderung</th><th>Verlauf</th></tr></thead><tbody>{rows}</tbody></table>'
                    f'<p class="qu"><a href="{pre}{SEITE}">Alle Zahlen im Energiemarkt</a> · Daten: eigene Reihen des Aktien-Hubs auf Basis von EIA, Energy-Charts, SMARD und AGSI+.</p></section>')
    return ""
