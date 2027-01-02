#!/usr/bin/env python3
"""Seite 'Energiemarkt' (aktien-hub/energie-markt/index.html) aus den eigenen Reihen in data/energie/*.json.
Kopf und Fuss kommen von einer bestehenden Seite (ranglisten/index.html), damit Menue und Stil gleich bleiben.
Seite liegt im Aktien-Hub: aktien-hub/energie-markt/."""
import datetime, glob, html, json, os, re
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
BASE = "https://dividenden-rechner.github.io/aktien-hub/"
TITEL = "Energiemarkt: Öl, Gas und Strom in den USA und Europa"
BESCHR = "Ölpreis Brent aktuell mit Chart, Spritpreise und Heizöl in Deutschland, Füllstand der Gasspeicher und Strompreise in Europa. Täglich aktualisiert im Aktien-Hub."
GRUPPEN = [
    ("USA", "Öl, Benzin, Gas und Strom in den USA", ["wti", "benzin", "diesel", "rohoel-lager", "rohoel-produktion", "raffinerie-auslastung",
                                                     "henry-hub", "erdgas-speicher", "strompreis", "kernkraft-ausfall", "prognose-brent", "prognose-henry-hub"]),
    ("Europa", "Gas und Strom in Europa", ["gasspeicher-eu", "gasspeicher-de", "strom-de", "strom-fr", "strom-es", "strom-it", "wind-de", "solar-de",
                                           "braunkohle-de", "erdgas-strom-de", "haushaltsstrom-de"]),
]
VOR = {"daily": "Vortag", "weekly": "Vorwoche", "monthly": "Vormonat", "semiannual": "Vorhalbjahr"}
N_SPARK = {"daily": 90, "weekly": 52, "monthly": 24, "semiannual": 10}


import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from energie_block import de, datum, spark, zeile as _zeile, CSS


def zeile(sid):
    return _zeile(sid)


LV_CSS = ("<style>.lv .wrap-t{overflow-x:auto;-webkit-overflow-scrolling:touch;border:1px solid var(--line,#dfe5ea);border-radius:6px}.lv table{table-layout:auto;min-width:100%;border-collapse:separate;border-spacing:0}"
          ".lv th{font-size:.76rem;text-transform:none;letter-spacing:0;padding:8px 8px;color:var(--ink,#14202b);font-weight:600}.lv thead th{background:#f1f7f3;text-align:right;position:sticky;top:0;white-space:nowrap}"
          ".lv th.lh,.lv thead th:first-child{position:sticky;left:0;background:#fff;text-align:left;white-space:normal;z-index:2;min-width:108px;border-right:1px solid var(--line,#dfe5ea);font-weight:500}"
          ".lv thead th:first-child{background:#f1f7f3;font-weight:600}.lv td.v{text-align:right;white-space:nowrap;padding:8px 8px;font-variant-numeric:tabular-nums;font-size:.86rem;border-bottom:1px solid var(--line,#dfe5ea)}"
          ".lv th.lh{border-bottom:1px solid var(--line,#dfe5ea)}.lv td.na{color:#b0b9c1}.lv tr.gh th{background:#fafcfb;text-align:left;position:static;font-size:.8rem;border-bottom:1px solid var(--line,#dfe5ea)}"
          ".lv tr.gh .u{font-weight:400;color:var(--mut,#5d6b78);margin-left:6px}.lv .ctl{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 10px}"
          ".lv .ctl button,.lv .bt button{font:600 .76rem/1 inherit;border:1px solid var(--acc,#2f9e5b);background:#fff;color:var(--acc,#2f9e5b);border-radius:4px;padding:7px 10px;cursor:pointer}"
          ".lv .ctl button.on,.lv .bt button.on{background:var(--acc,#2f9e5b);color:#fff}.lv #lv-chart{margin-top:12px;padding:12px;border:1px solid var(--line,#dfe5ea);border-radius:6px;background:#fafcfb}"
          ".lv #lv-chart h3{margin:0 0 6px;font-size:1rem}.lv .chart svg{width:100%;height:auto;display:block}.lv .lg{display:flex;flex-wrap:wrap;gap:4px 14px;margin-top:6px;font-size:.8rem}"
          ".lv .lg i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px}.lv .ft{font-size:.8rem;color:var(--mut,#5d6b78);margin:4px 0 8px}"
          ".lv th.kk{cursor:pointer;text-decoration:underline dotted}.lv td.v.sel,.lv th.sel{background:#e6f3ea}.lv .hint{font-size:.78rem;color:var(--mut,#5d6b78);margin:6px 0 0}"
          ".lv td.n1{font-weight:600}</style>")
SPALTEN = [("DE", "Deutschland"), ("US", "USA"), ("GB", "Großbritannien"), ("FR", "Frankreich"), ("ES", "Spanien"), ("IT", "Italien"), ("NL", "Niederlande"),
           ("BE", "Belgien"), ("AT", "Österreich"), ("PL", "Polen"), ("CH", "Schweiz"), ("DK", "Dänemark"), ("NO", "Norwegen"), ("SE", "Schweden"), ("EU", "EU gesamt")]
FARBEN = {"DE": "#2f9e5b", "US": "#3a6ea5", "GB": "#c8553d", "FR": "#8a6fb0", "ES": "#d09b1c", "IT": "#2a9db0", "NL": "#b5527b", "BE": "#6b7b3a",
          "AT": "#e07b39", "PL": "#9a3b3b", "CH": "#1f7a8c", "DK": "#4b5563", "NO": "#5b8def", "SE": "#a3a33a", "EU": "#14202b"}
def _nahe(pts, tage):
    """Wert, der dem Stichtag (letzter Stand minus tage) am naechsten liegt (Tagesreihen)."""
    z = datetime.date.fromisoformat(pts[-1][0]) - datetime.timedelta(days=tage)
    best = min(pts, key=lambda p: abs((datetime.date.fromisoformat(p[0]) - z).days))
    return best[1] if abs((datetime.date.fromisoformat(best[0]) - z).days) <= 4 else None


def _pct(a, b):
    return None if (a is None or not b) else (a / b - 1) * 100


# Gruppen: (Kennung, Titel, Einheit, Reihen-Kuerzel je Land, Nachkommastellen, Spalten: (Kennung, Titel, Format, Funktion(punkte, k)))
GRUPPEN_V = [
    ("strom-gh", "Strompreis Großhandel", "Euro je Megawattstunde, Tagesmittel", lambda c: f"strom-{c.lower()}" if c not in ("US", "EU") else None, 1, [
        ("akt", "Aktuell", "num", lambda p, k: p[-1][1]),
        ("m7", "Ø 7 Tage", "num", lambda p, k: sum(x[1] for x in p[-7:]) / len(p[-7:])),
        ("m30", "Ø 30 Tage", "num", lambda p, k: sum(x[1] for x in p[-30:]) / len(p[-30:])),
        ("c30", "Änderung zu vor 30 Tagen", "pct", lambda p, k: _pct(p[-1][1], _nahe(p, 30)) if len(p) > 35 else None)]),
    ("strom-hh", "Strompreis Haushalte", "Cent je Kilowattstunde, inkl. Steuern", lambda c: (f"haushaltsstrom-{c.lower()}" if c not in ("GB", "EU") else None), 1, [
        ("akt", "Aktuell", "num", lambda p, k: p[-1][1]),
        ("vj", "Vor einem Jahr", "num", lambda p, k: p[-3][1] if (k == "semi" and len(p) >= 3) else (p[-13][1] if len(p) >= 13 else None)),
        ("cvj", "Änderung zum Vorjahr", "pct", lambda p, k: _pct(p[-1][1], p[-3][1] if (k == "semi" and len(p) >= 3) else (p[-13][1] if len(p) >= 13 else None)))]),
    ("gas", "Gasspeicher Füllstand", "Prozent der Kapazität", lambda c: {"EU": "gasspeicher-eu"}.get(c, f"gasspeicher-{c.lower()}" if c not in ("US", "GB", "CH", "NO", "SE") else None), 1, [
        ("akt", "Aktuell", "num", lambda p, k: p[-1][1]),
        ("v30", "Vor 30 Tagen", "num", lambda p, k: _nahe(p, 30) if len(p) > 35 else None),
        ("d30", "Änderung seit 30 Tagen (Prozentpunkte)", "pp", lambda p, k: (p[-1][1] - _nahe(p, 30)) if (len(p) > 35 and _nahe(p, 30) is not None) else None),
        ("vj", "Vor einem Jahr", "num", lambda p, k: _nahe(p, 365) if len(p) > 370 else None),
        ("dvj", "Abstand zum Vorjahr (Prozentpunkte)", "pp", lambda p, k: (p[-1][1] - _nahe(p, 365)) if (len(p) > 370 and _nahe(p, 365) is not None) else None)]),
]


def fmt_zelle(v, f, dez):
    if v is None:
        return None
    if f == "pct":
        return ("+" if v > 0.05 else ("−" if v < -0.05 else "±")) + (de(abs(v), 1) + " %" if abs(v) >= 0.05 else "0 %")
    if f == "pp":
        return ("+" if v > 0.05 else ("−" if v < -0.05 else "±")) + (de(abs(v), 1) if abs(v) >= 0.05 else "0")
    return de(v, dez)


def vergleichsmatrix():
    fx = {}
    if os.path.exists("data/energie/fx.json"):
        fx = json.load(open("data/energie/fx.json", encoding="utf-8"))
    gruppen = []
    for gid, titel, einh, f, dez, spalten in GRUPPEN_V:
        hist, stand, cols = {}, {}, [{"id": c[0], "t": c[1], "f": c[2], "v": {}, "s": {}} for c in spalten]
        for cc, _ in SPALTEN:
            sid = "haushaltsstrom-us" if (cc == "US" and gid == "strom-hh") else f(cc)
            if not sid or not os.path.exists(f"data/energie/{sid}.json"):
                continue
            d = json.load(open(f"data/energie/{sid}.json", encoding="utf-8"))
            k = fx.get("USD_EUR", 0) if (cc == "US" and gid == "strom-hh") else 1
            if not k:
                continue
            pts = [[x[0], x[1] * k] for x in d["punkte"]]
            art = "semi" if d["frequenz"] == "semiannual" else d["frequenz"]
            hist[cc] = [[x[0], round(x[1], 2)] for x in (pts[-120:] if d["frequenz"] == "daily" else pts[-10:])]
            for col, sp in zip(cols, spalten):
                try:
                    v = sp[3](pts, art)
                except Exception:
                    v = None
                if v is not None:
                    col["v"][cc] = round(v, 3)
                    col["s"][cc] = d["stand"]
        gruppen.append({"id": gid, "t": titel, "u": einh, "d": dez, "cols": cols, "h": hist})
    daten = {"g": gruppen, "sp": [[c, n, FARBEN[c]] for c, n in SPALTEN]}
    # Server-Ausgabe (ohne JavaScript): Kennzahlen links, Laender oben
    kopf = "".join(f'<th scope="col">{html.escape(n)}</th>' for _, n in SPALTEN)
    tab = ""
    for g in gruppen:
        tab += f'<tr class="gh"><th colspan="{len(SPALTEN) + 1}">{html.escape(g["t"])} <span class="u">{html.escape(g["u"])}</span></th></tr>'
        for col in g["cols"]:
            cells = "".join((f'<td class="v" title="Stand {datum(col["s"][cc])}">{fmt_zelle(col["v"][cc], col["f"], g["d"])}</td>' if cc in col["v"] else '<td class="v na">–</td>') for cc, _ in SPALTEN)
            tab += f'<tr><th scope="row" class="lh">{html.escape(col["t"])}</th>{cells}</tr>'
    js = ('<script type="application/json" id="lv-data">' + json.dumps(daten, ensure_ascii=False, separators=(",", ":")) +
          '</script><script src="../../assets/energie-vergleich.js" defer></script>')
    fn = ((f'USA: Haushaltsstrom in US-Cent, mit dem EZB-Kurs {de(fx.get("USD_EUR", 0), 4)} (Stand {datum(fx.get("stand", ""))}) in Euro-Cent umgerechnet. ') if fx.get("USD_EUR") else "") + (
          "Großbritannien: Großhandel nach Market-Index-Preis (Elexon) in Euro umgerechnet; Eurostat liefert für Großbritannien keine Haushaltspreise. "
          "Italien, Dänemark, Norwegen und Schweden: eine Gebotszone (Norden, West, Süd, Mitte). Haushaltsstrom wird halbjährlich gemeldet. "
          "Gasspeicher: für die USA, Großbritannien, Schweiz, Norwegen und Schweden liegt keine vergleichbare Reihe vor. „–“: keine Reihe vorhanden.")
    return (f'<div class="lv"><h2>Länder im Vergleich</h2><noscript><p class="ft">Mit JavaScript lässt sich die Tabelle drehen und als Grafik anzeigen.</p></noscript>'
            f'<div id="lv-ctl" class="ctl" hidden></div><div class="wrap-t"><table id="lv-tab"><thead><tr><th scope="col">Kennzahl</th>{kopf}</tr></thead><tbody>{tab}</tbody></table></div>'
            f'<div id="lv-chart" hidden><h3 id="lv-ct"></h3><div class="chart"></div></div><p class="qu">{fn}</p>{js}</div>')


def meldungen():
    out = []
    for f in sorted(glob.glob("content/magazin/*/*.md"), reverse=True):
        t = open(f, encoding="utf-8").read(2500)
        if 'quelle_name: "U.S. Energy Information' not in t or re.search(r"^draft:\s*true", t, re.M):
            continue
        ti = re.search(r'^title:\s*"(.*)"\s*$', t, re.M)
        dt = re.search(r"^date:\s*(\d{4})-(\d{2})-(\d{2})", t, re.M)
        slug = os.path.basename(f)[:-3].split("-", 1)[-1]
        vor = re.search(r"^vorschau:\s*(ja|true)", t, re.M)
        if ti and dt:
            out.append((dt.group(0)[6:], f'<li><a href="../../{"vorschau" if vor else "news"}/{slug}/">{html.escape(ti.group(1))}</a> <span class="mt">· {dt.group(3)}.{dt.group(2)}.{dt.group(1)}</span></li>'))
    return [o[1] for o in sorted(out, key=lambda x: x[0], reverse=True)[:8]]


HANDY = """@media(max-width:600px){.em table:not(#lv-tab){display:block;border-top:2px solid #14202b}.em table:not(#lv-tab) thead{display:none}.em table:not(#lv-tab) tbody{display:block}
.em table:not(#lv-tab) tr:not(.cr){display:grid;grid-template-columns:minmax(0,1fr) 60px auto;gap:1px 14px;align-items:center;padding:11px 0;border-bottom:1px solid #dfe5ea}.em table:not(#lv-tab) tr:not(.cr)>td{display:block;width:auto;padding:0;border:0;text-align:right;white-space:nowrap}
.em table:not(#lv-tab) tr>td.n{grid-column:1;grid-row:1/4;text-align:left;white-space:normal}.em table:not(#lv-tab) tr>td.s{grid-column:2;grid-row:1/4}.em td.s svg{width:60px}.em table:not(#lv-tab) tr>td.v{grid-column:3;grid-row:1;min-width:74px;font-size:16px}.em table:not(#lv-tab) tr>td.c{grid-column:3;grid-row:2;font-size:13px}.em table:not(#lv-tab) tr>td.c.vj{grid-row:3}.em tr.cr,.em tr.cr>td{display:block;width:auto}}"""
EW_CSS = """<style>
.ew{--g:#99e6b1;--d:#17693a;--b:#2563c9;font-size:15px}
.ew h1{font-size:24px;line-height:1.2;margin:10px 0 8px}.ew h2{font-size:18px;line-height:1.3;margin:0 0 4px}
.ew section{margin-top:44px}.ew .s{color:#55635b;font-size:13px;line-height:1.45;margin:0}.ew .lead{margin:0;font-size:16px;max-width:680px;color:#35433b;line-height:1.55}
.ew .gross{display:flex;align-items:baseline;gap:10px;margin:10px 0 0}.ew .gross b{font-size:34px;line-height:1;font-weight:700;font-variant-numeric:tabular-nums}
.ew .gross span{color:#55635b;font-size:14px}.ew .vgl{display:flex;gap:28px;margin:14px 0 4px}.ew .vgl div{font-size:13px;color:#55635b}.ew .vgl b{display:block;font-size:16px;color:#14202b;font-variant-numeric:tabular-nums}
.ew .tabs{display:flex;gap:22px;border-bottom:1px solid #dfe5ea;margin:10px 0 8px}.ew .tabs button{font:inherit;font-size:14px;color:#14202b;background:none;border:0;border-bottom:3px solid transparent;height:44px;padding:0;cursor:pointer}
.ew .tabs button[aria-pressed=true]{border-bottom-color:var(--d);font-weight:700}.ew .chart svg{display:block;width:100%;height:auto;touch-action:pan-y;overflow:visible}.ew .tip{font-size:13px;min-height:20px;color:#14202b;font-variant-numeric:tabular-nums}
.ew .zl{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:2px 14px;border-bottom:1px solid #dfe5ea;padding:11px 0}.ew .zl.k{border-top:2px solid #14202b}
.ew .zl .n{font-weight:600}.ew .zl .n small,.ew .zl .w small{display:block;font-weight:400;font-size:13px;color:#55635b;margin-top:1px}.ew .zl .w{text-align:right;font-weight:600;font-variant-numeric:tabular-nums;white-space:nowrap}
.ew .bl{border-top:2px solid #14202b;margin-top:12px;padding-top:6px}.ew .br{display:grid;grid-template-columns:104px minmax(0,1fr) 54px;align-items:center;gap:10px;min-height:34px;font-size:14px}
.ew .br .sp{position:relative;height:16px;background:#eef2ef}.ew .br i{position:absolute;left:0;top:0;bottom:0;background:#cfdad3}.ew .br u{position:absolute;top:-4px;bottom:-4px;width:2px;background:#14202b}
.ew .br em{font-style:normal;text-align:right;font-variant-numeric:tabular-nums;font-weight:600}.ew .br.de{font-weight:700}.ew .br.de i{background:linear-gradient(to right,var(--g) 0,var(--g) calc(100% - 3px),var(--d) calc(100% - 3px))}
.ew .lg{display:flex;flex-wrap:wrap;gap:4px 18px;font-size:13px;color:#35433b;margin:8px 0 0}.ew .lg span{display:inline-flex;align-items:center;gap:7px}.ew .lg i{width:16px;height:3px;display:inline-block}
.ew .ak{display:grid;grid-template-columns:32px minmax(0,1fr) auto;gap:12px;align-items:center;min-height:52px;border-bottom:1px solid #dfe5ea;text-decoration:none;color:#14202b}.ew .ak:hover{background:#f6faf7}.ew .ak img{width:32px;height:32px;object-fit:contain}
.ew .ak span{font-weight:600}.ew .ak em{font-style:normal;text-align:right;font-weight:600;font-variant-numeric:tabular-nums}.ew .ak small{display:block;font-weight:400;font-size:13px;color:#55635b}
.ew .ab{margin-top:24px}@media(min-width:760px){.ew .ab{margin-top:0}}.ew .zwei{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,330px),1fr));gap:0 56px}.ew details>summary{cursor:pointer;min-height:48px;display:flex;align-items:center;justify-content:space-between;border-top:1px solid #dfe5ea;border-bottom:1px solid #dfe5ea;font-weight:600;list-style:none}
.ew details>summary::-webkit-details-marker{display:none}.ew details>summary::after{content:"";width:9px;height:9px;border-right:2px solid;border-bottom:2px solid;transform:rotate(45deg);margin:-4px 4px 0 0}.ew details[open]>summary::after{transform:rotate(-135deg);margin-top:4px}
.ew details .lv{margin-top:18px}.ew ul.m{list-style:none;padding:0;margin:8px 0 0;border-top:2px solid #14202b}.ew ul.m li{margin:0;padding:11px 0;border-bottom:1px solid #dfe5ea}.ew ul.m a{color:#14202b;text-decoration:none;font-weight:500}.ew ul.m .mt{display:block;font-size:13px;color:#55635b}
</style><style>""" + HANDY + "</style>"
MON = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]
AKTIEN = ["XOM", "CVX", "SHEL.L", "TTE.PA", "COP", "BP.L", "EQNR.OL", "ENI.MI", "REP.MC", "OMV.VI"]


def lies(sid):
    p = f"data/energie/{sid}.json"
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def tag(s, jahr=False):
    j, m, t = s[:10].split("-")
    return f"{int(t)}. {MON[int(m) - 1]}" + (f" {j}" if jahr else "")


def pz(a, b, n=1):
    """Veränderung mit Vorzeichen, zum Beispiel '+7,1 %'."""
    if not b:
        return "–"
    p = (a / b - 1) * 100
    return "0 %" if abs(p) < 0.05 else f"{'+' if p > 0 else '−'}{de(abs(p), n)} %"


def frisch(d, tage=5):
    return d and (datetime.date.today() - datetime.date.fromisoformat(d["stand"][:10])).days <= tage


def saison(pts, n=3):
    """Gasspeicher nach Speicherjahr (Juli bis Juni): [[Name, [[Tag im Speicherjahr, Füllstand], ...]], ...], neuestes zuletzt."""
    j = defaultdict(list)
    for d, v in pts:
        t = datetime.date.fromisoformat(d)
        a = t.year if t.month >= 7 else t.year - 1
        j[a].append([(t - datetime.date(a, 7, 1)).days, v])
    return [[f"{a}/{str(a + 1)[2:]}", j[a]] for a in sorted(j)[-n:]]


def balken(werte, einheit, dez, hoch=None, marke=None):
    """werte: [(Name, Wert, ist_de)] ; marke: {Name: Vorjahreswert}"""
    mx = hoch or max([w for _, w, _ in werte] + [0.01])
    o = ""
    for n, w, d in werte:
        u = f'<u style="left:{min(marke[n] / mx * 100, 99.5):.1f}%"></u>' if marke and marke.get(n) else ""
        o += f'<div class="br{" de" if d else ""}"><span>{html.escape(n)}</span><span class="sp"><i style="width:{max(w, 0) / mx * 100:.1f}%"></i>{u}</span><em>{de(w, dez)}{einheit}</em></div>'
    return f'<div class="bl">{o}</div>'


def live_block(reihen, schluss=None):
    """Aktueller Kurs aus dem außerbörslichen Handel. assets/live-kurse.js füllt den Block beim Öffnen der Seite und jede Minute neu.
    Fertig im HTML steht nur der letzte Wochenendstand als Rückfall, falls der Zwischenserver nicht antwortet."""
    kopf = text = zl = bis = ""
    try:
        w = json.load(open("data/wochenendkurs.json", encoding="utf-8"))
        if w and "brent" in reihen and datetime.datetime.now(datetime.timezone.utc) < datetime.datetime.fromisoformat(w["bis"]):
            from zoneinfo import ZoneInfo
            z, auf = (datetime.datetime.fromisoformat(w[k]).astimezone(ZoneInfo("Europe/Berlin")) for k in ("zeit", "bis"))
            WT = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
            vz = lambda a: ("+" if a > 0 else "−" if a < 0 else "") + de(abs(a), 1) + " %"
            kopf, bis = "Wochenendhandel (vorläufig)", w["bis"]
            text = (f"Außerbörslich, Stand {WT[z.weekday()]}, {z:%H:%M} Uhr. Die Umsätze sind klein, der Börsenkurs kann anders ausfallen. "
                    f"Die Börse öffnet am {WT[auf.weekday()]} um {auf:%H:%M} Uhr.")
            zl = "".join(f'<div class="zl{" k" if i == 0 else ""}"><div class="n">{n}</div><div class="w">{de(w[k]["preis"], 2)} $<small>{vz(w[k]["aenderung"])} seit Börsenschluss</small></div></div>'
                         for i, (k, n) in enumerate((("brent", "Brent"), ("wti", "WTI (USA)"))) if w.get(k))
    except (OSError, ValueError, KeyError):
        pass
    ds = f' data-schluss="{schluss}"' if schluss else ""
    return (f'<div id="live" data-reihen="{" ".join(reihen)}" data-bis="{bis}"{ds} style="margin:22px 0 18px"{"" if zl else " hidden"}><p style="margin:0 0 2px;font-weight:600">{kopf}</p>'
            f'<p class="s" style="margin-bottom:10px">{text}</p><div>{zl}</div></div>')


LIVE_JS = '<script src="../../assets/live-kurse.js?v=20270102c" defer></script>'


def oel_abschnitt(js):
    d = lies("brent-termin") or lies("brent")
    import wochenendkurs
    ende = wochenendkurs.schluss(datetime.datetime.now(datetime.timezone.utc)).astimezone(wochenendkurs.NY).date().isoformat()
    p = [x for x in d["punkte"] if x[0] <= ende]      # nur abgeschlossene Handelstage, den laufenden Kurs zeigt live_block()
    a, b = p[-1], p[-2]
    m, j = _nahe(p, 30), _nahe(p, 365)
    js["brent"] = p[-780:]
    hoch = max(x[1] for x in p if x[0] >= (datetime.date.fromisoformat(a[0]) - datetime.timedelta(days=365)).isoformat())
    v = (a[1] / b[1] - 1) * 100
    satz = f"Ein Fass Brent kostete zuletzt zum Börsenschluss {de(a[1], 2)} Dollar, " + ("fast genauso viel wie" if abs(v) < 0.05 else f"{de(abs(v), 1)} Prozent {'mehr' if v > 0 else 'weniger'} als") + " am Handelstag davor."
    k = (f'<section style="margin-top:28px"><h2>Ölpreis Brent</h2><p class="s">Schlusskurs vom {tag(a[0], True)}, Terminkontrakt mit nächster Fälligkeit</p>'
         f'<div class="gross"><b>{de(a[1], 2)}</b><span>Dollar je Fass (159 Liter)</span></div>'
         f'<div class="vgl"><div><b>{pz(a[1], b[1])}</b>zum Vortag</div>' + (f"<div><b>{pz(a[1], m)}</b>in 30 Tagen</div>" if m else "") + (f"<div><b>{pz(a[1], j)}</b>in einem Jahr</div>" if j else "") + "</div>" + live_block(["brent", "wti", "erdgas"], a[1]) +
         '<div class="tabs" id="oel-tabs" role="group" aria-label="Zeitraum"></div><div class="chart" id="oel" data-name="Brent"></div><div class="tip" id="oel-tip" aria-live="polite"></div>'
         f'<noscript><p class="s">Höchster Schlusskurs der letzten zwölf Monate: {de(hoch, 2)} Dollar.</p></noscript></section>')
    return satz, k


def sprit_abschnitt():
    o = ""
    for i, (sid, n, zus) in enumerate((("super-de", "Super", "95 Oktan"), ("diesel-de", "Diesel", "an der Tankstelle"), ("heizoel-de", "Heizöl", "ab 2.000 Liter, mit Steuern"))):
        d = lies(sid)
        if not d:
            continue
        p = d["punkte"]
        j = min(p, key=lambda x: abs((datetime.date.fromisoformat(p[-1][0]) - datetime.date.fromisoformat(x[0])).days - 365))
        o += (f'<div class="zl{" k" if not o else ""}"><div class="n">{n}<small>{zus}</small></div><div class="w">{de(p[-1][1], 2)} €<small>{pz(p[-1][1], j[1])} in einem Jahr</small></div></div>')
        st = d["stand"]
    if not o:
        return ""
    return f'<section><h2>Was Tanken und Heizen in Deutschland kostet</h2><p class="s">Durchschnitt je Liter, Stand {tag(st, True)}</p><div style="margin-top:12px">{o}</div></section>'


def gas_abschnitt(js):
    d = lies("gasspeicher-de")
    if not d:
        return "", ""
    p, vj = d["punkte"], _nahe(d["punkte"], 365)
    js["gas"] = saison(p)
    w, marke = [], {}
    for c, n in [("EU", "EU gesamt")] + [x for x in SPALTEN if x[0] != "EU"]:
        g = lies(f"gasspeicher-{c.lower()}")
        if g and frisch(g, 8):
            w.append((n, g["letzter"], c == "DE")); marke[n] = _nahe(g["punkte"], 365)
    w = w[:1] + sorted(w[1:], key=lambda x: -x[1])
    satz = f"Die deutschen Gasspeicher sind zu {de(p[-1][1], 1)} Prozent gefüllt" + (f", vor einem Jahr waren es {de(vj, 1)} Prozent." if vj else ".")
    return satz, (f'<section><h2>Wie voll sind die Gasspeicher?</h2><p class="s">Füllstand in Prozent, Stand {tag(d["stand"], True)}</p><div class="zwei"><div>'
                  f'<div class="gross"><b>{de(p[-1][1], 1)} %</b><span>in Deutschland</span></div><div class="chart" id="gas" style="margin-top:12px"></div><div class="lg" id="gas-lg"></div></div>'
                  f'<div><p class="s" style="margin-top:14px">Länder im Vergleich. Der Strich zeigt den Stand vor einem Jahr.</p>{balken(w, "", 1, 100, marke)}</div></div></section>')


def strom_abschnitt():
    w, st = [], ""
    for c, n in SPALTEN:
        d = lies(f"strom-{c.lower()}") if c not in ("US", "EU") else None
        if d and frisch(d, 4):
            p = d["punkte"][-7:]
            w.append((n, sum(x[1] for x in p) / len(p) / 10, c == "DE")); st = max(st, d["stand"])
    hh = []
    for c, n in SPALTEN:
        d = lies(f"haushaltsstrom-{c.lower()}") if c not in ("GB", "EU", "US") else None
        if d:
            hh.append((n, d["letzter"], c == "DE"))
    w.sort(key=lambda x: -x[1]); hh.sort(key=lambda x: -x[1])
    eigen = next((x[1] for x in w if x[2]), None)
    satz = f"Strom kostet an der deutschen Börse im Wochenschnitt {de(eigen, 1)} Cent je Kilowattstunde." if eigen else ""
    hst = lies("haushaltsstrom-de")
    o = '<section><h2>Was kostet Strom in Europa?</h2><div class="zwei">'
    if w:
        o += f'<div><p class="s">Börsenpreis in Cent je Kilowattstunde, Schnitt der letzten sieben Tage bis {tag(st)}</p>{balken(w, "", 1)}</div>'
    if hh:
        o += f'<div><p class="s ab">Haushalte zahlen mit Steuern und Netzentgelten, Cent je Kilowattstunde, {datum(hst["stand"])}</p>{balken(hh, "", 1)}</div>'
    return satz, o + "</div></section>"


def mix_abschnitt():
    w, st = [], ""
    for sid, n in (("wind-de", "Wind an Land"), ("erdgas-strom-de", "Erdgas"), ("braunkohle-de", "Braunkohle"), ("solar-de", "Solar")):
        d = lies(sid)
        if d and frisch(d, 10):
            p = d["punkte"][-30:]
            w.append((n, sum(x[1] for x in p) / len(p), n.startswith(("Wind", "Solar")))); st = max(st, d["stand"])
    if len(w) < 3:
        return ""
    w.sort(key=lambda x: -x[1])
    return (f'<section><h2>Woher kommt der deutsche Strom?</h2><p class="s">Vier wichtige Quellen, mittlere Leistung in Gigawatt, letzte 30 Tage bis {tag(st)}. Grün sind Wind und Sonne.</p>{balken(w, "", 1)}</section>')


def aktien_abschnitt():
    try:
        kz = json.load(open("data/kennzahlen.json", encoding="utf-8"))["werte"]
        fs = json.load(open("data/firmenseiten.json", encoding="utf-8"))["firmen"]
    except (OSError, ValueError, KeyError):
        return ""
    slug = {x["sym"]: x["slug"] for x in fs}
    if os.path.exists("data/firmen-slugs.json"):
        for k, v in json.load(open("data/firmen-slugs.json", encoding="utf-8")).items():
            slug.setdefault(k, v.get("slug") if isinstance(v, dict) else v)
    slug.setdefault("SHEL.L", slug.get("SHEL"))
    KURZ = {"XOM": "Exxon Mobil", "CVX": "Chevron", "SHEL.L": "Shell", "TTE.PA": "TotalEnergies", "COP": "ConocoPhillips", "BP.L": "BP"}
    w = [(t, kz[t]) for t in AKTIEN if kz.get(t) and kz[t].get("rendite") and slug.get(t) and os.path.exists(f"aktien-hub/{slug[t]}/index.html") and os.path.exists(f"assets/logos/hub/{t}.png")]
    w.sort(key=lambda x: -x[1]["rendite"])
    o = "".join(f'<a class="ak" href="../{slug[t]}/"><img src="../../assets/logos/hub/{t}.png" alt="" width="32" height="32" loading="lazy"><span>{html.escape(KURZ.get(t) or o_["name"])}'
                f'<small>{html.escape(de(o_["kurs_eur"], 2))} €</small></span><em>{de(o_["rendite"], 2)} %<small>Rendite</small></em></a>' for t, o_ in w)
    return (f'<section><h2>Welche Dividendenaktien hängen am Ölpreis?</h2><p class="s">Ölkonzerne, sortiert nach Dividendenrendite</p><div class="zwei ao" style="border-top:2px solid #14202b;margin-top:12px">{o}</div></section>') if w else ""


def main():
    tpl = open("ranglisten/index.html", encoding="utf-8").read()
    kopf, rest = tpl.split('<main class="wrap">', 1)
    fuss = "<footer" + rest.split("<footer", 1)[1]
    kopf = re.sub(r"<title>.*?</title>", f"<title>{html.escape(TITEL)}</title>", kopf)
    kopf = re.sub(r'(<meta name="description" content=")[^"]*"', rf'\g<1>{html.escape(BESCHR)}"', kopf)
    kopf = re.sub(r'(<meta property="og:title" content=")[^"]*"', rf'\g<1>{html.escape(TITEL)}"', kopf)
    kopf = re.sub(r'(<meta property="og:description" content=")[^"]*"', rf'\g<1>{html.escape(BESCHR)}"', kopf)
    kopf = kopf.replace(BASE + "ranglisten/", BASE + "aktien-hub/energie-markt/")
    kopf = re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large,max-video-preview:-1">', kopf)
    kopf = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', "", kopf, flags=re.S)
    kopf = kopf.replace('="../', '="../../'); fuss = fuss.replace('="../', '="../../')
    js = {}
    s1, oel = oel_abschnitt(js)
    s2, gas = gas_abschnitt(js)
    s3, strom = strom_abschnitt()
    o = kopf + '<main class="wrap em ew">\n' + CSS + LV_CSS + EW_CSS + '\n<nav class="crumbs" aria-label="Brotkrumen"><a href="../../">Start</a> › <a href="../">Aktien-Hub</a> › <span aria-current="page">Energiemarkt</span></nav>\n'
    o += f'<h1>{html.escape(TITEL)}</h1>\n<p class="lead">{" ".join(x for x in (s1, s2, s3) if x)}</p>\n'
    o += oel + sprit_abschnitt() + aktien_abschnitt() + gas + strom + mix_abschnitt()
    for g, ueber, ids in GRUPPEN:
        if g != "USA":
            continue
        rows = "".join(zeile(i) for i in ids)
        o += f'<section><h2>{html.escape(ueber)}</h2><p class="s">Amtliche Zahlen, teils mit einigen Tagen Verzug. WTI ist hier der Kassapreis.</p>\n<table style="margin-top:10px"><thead><tr><th>Reihe</th><th>Aktuell</th><th>Änderung</th><th>Verlauf</th></tr></thead><tbody>{rows}</tbody></table></section>\n'
    m = meldungen()
    if m:
        o += '<section><h2>Neueste Energie-Meldungen</h2>\n<ul class="m">' + "".join(m).replace(' <span class="mt">· ', '<span class="mt">') + "</ul></section>\n"
    o += f'<section><details><summary>Alle Länder und Kennzahlen als Tabelle</summary>{vergleichsmatrix()}</details></section>\n'
    stand = json.load(open("data/energie/index.json", encoding="utf-8")).get("stand", "")
    o += ('<section><p class="qu">Änderung in der Tabelle: gegenüber dem vorherigen Wert der Reihe (Tag, Woche, Monat oder Halbjahr). Der aktuelle Kurs oben stammt aus dem außerbörslichen Handel rund um die Uhr. '
          "Quellen: U.S. Energy Information Administration (EIA), Europäische Kommission (Weekly Oil Bulletin), Gas Infrastructure Europe (AGSI+), Energy-Charts (Fraunhofer ISE), Bundesnetzagentur (SMARD), Eurostat, Terminkurse (aggregiert), außerbörslicher Handel. "
          f'Datenstand des letzten Laufs: {html.escape(stand)}. Gold, Kupfer, Weizen und mehr: <a href="../rohstoffe/">Rohstoffpreise</a>.</p></section>\n'
          '<script type="application/json" id="ew-daten">' + json.dumps(js, ensure_ascii=False, separators=(",", ":")) + '</script><script src="../../assets/energie.js?v=20270102c" defer></script>' + LIVE_JS + '\n</main>\n')
    os.makedirs("aktien-hub/energie-markt", exist_ok=True)
    open("aktien-hub/energie-markt/index.html", "w", encoding="utf-8").write(o + fuss)
    print("Seite geschrieben: aktien-hub/energie-markt/index.html")


if __name__ == "__main__":
    main()
