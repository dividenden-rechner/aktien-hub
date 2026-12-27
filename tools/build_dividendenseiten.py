#!/usr/bin/env python3
"""Baut die öffentlichen Dividendenseiten je Firma:  dividende/<slug>/index.html  und die Übersicht  dividende/index.html.

Daten (nur vorhandene, nichts geschätzt):
  data/dividendenseiten.json       Firmenliste (Name, Slug, Typ, Zahlungsrhythmus, ein Satz Einordnung, alte Adressen)
  data/sec/fundamentals.json       Dividende je Aktie, Gewinn je Aktie, Cashflow usw. (SEC, Geschäftsjahre)
  data/kurse/xetra-letzter.json    letzter Schlusskurs in Euro (über data/kurse/isin-zuordnung.json)
  data/wechselkurse-ezb.json       USD je EUR (EZB)
  data/dividenden-termine.json     zuletzt beschlossene Dividende mit Ex-Tag und Zahltag (falls schon erfasst)
  data/magazin.json                eigene News-Artikel zur Firma (Feld sym)

Danach: Sitemap und llms.txt ergänzen, 301-Weiterleitungen in tools/umzug/redirects-entwurf.csv auf die neuen Seiten setzen.
Aufruf:  python3 tools/build_dividendenseiten.py
"""
import csv, datetime, html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://dividenden-rechner.github.io/aktien-hub/"   # wird beim Live-Bau durch die echte Domain ersetzt
VORLAGE = os.path.join(ROOT, "grundlagen", "dividendenaristokraten", "index.html")
STEUER_US = 0.2555   # 15 % US-Quellensteuer (W-8BEN) + 10 % deutsche Abgeltungsteuer nach Anrechnung + Soli darauf, ohne Kirchensteuer
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]
esc = lambda s: html.escape(str(s), quote=True)


def lade(p):
    return json.load(open(os.path.join(ROOT, p), encoding="utf-8"))


def de(x, n=2):
    s = f"{x:,.{n}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def proz(x, n=1, vz=False):
    if 0 < abs(x) < 0.005: n = 2
    s = de(x * 100, n) + " %"
    return ("+" + s if x > 0 else s) if vz else s


def datum(iso):
    try:
        d = datetime.date.fromisoformat(iso[:10])
    except (TypeError, ValueError):
        return "–"
    return f"{d.day}. {MONATE[d.month - 1]} {d.year}"


def gj_label(iso, dez=True):
    """Geschäftsjahr-Beschriftung: Kalenderjahr bei Abschluss im Dezember, sonst z. B. '2025/26'."""
    d = datetime.date.fromisoformat(iso)
    if d.month == 12: return str(d.year)
    if d.month == 1 and d.day <= 10: return str(d.year - 1)   # Abschluss in den ersten Januartagen = Kalenderjahr davor
    return f"{d.year - 1}/{str(d.year)[2:]}"


def betrag(v):
    """Dividendenbetrag: zwei Nachkommastellen, mehr nur wenn nötig (z. B. 0,0125 oder 2,6305)."""
    return de(v) if abs(round(v, 2) - v) < 1e-9 else de(v, 4).rstrip("0").rstrip(",")


def rahmen(tiefe):
    """Kopf und Fuß der Seite aus einer bestehenden Seite übernehmen, damit Menü und Footer überall gleich sind."""
    v = open(VORLAGE, encoding="utf-8").read()
    head_links = re.search(r'(<link rel="icon".*?<link rel="manifest"[^>]*>)', v, re.S).group(1)
    kopf = re.search(r'(<header id="hub-global-header">.*?</header>\s*<script[^>]*navigation\.js[^>]*></script>\s*<script[^>]*logos\.js[^>]*></script>)', v, re.S).group(1)
    fuss = re.search(r'(<footer class="site-footer">.*?</footer>)', v, re.S).group(1)
    kopf = kopf.replace(' aria-current="page"', "")
    pre = "../" * tiefe
    fix = lambda s: s.replace('"../../', '"' + pre)
    return fix(head_links), fix(kopf), fix(fuss)


RHYTHMUS = {12: "monatlich", 4: "vierteljährlich", 2: "halbjährlich", 1: "jährlich"}
RATE = {12: "Monat", 4: "Quartal", 2: "Halbjahr", 1: "Jahr"}


def reihe(k, key, weg):
    return [(d, v) for d, v in k.get(key, []) if d[:4] not in weg and v is not None]


def wert_am(serie, d):
    for dd, v in serie:
        if dd == d:
            return v
    return None


def kurs_txt(r):
    return f"{de(r['kurs_eur'])} €"


def kennzahlen(f, sec, kurse, iz, usd_je_eur, termine, wae="USD", fx_wae=1.0):
    s = sec.get(f["sym"])
    if not s:
        return None
    k, weg = s["k"], set(f.get("weglassen", []))
    dps = reihe(k, "dividende_je_aktie", weg)
    if not dps:
        return None
    # Wer laut Recherche länger erhöht, als unsere Daten zurückreichen, darf in den Daten nicht sinken:
    # einzelne Ausreißer (falsch zugeordnete Jahreswerte) fallen dann heraus.
    # nur der jüngste lückenlose Block an Geschäftsjahren
    for kk in range(len(dps) - 1, 0, -1):
        if int(dps[kk][0][:4]) - int(dps[kk - 1][0][:4]) > 1:
            dps = dps[kk:]; break
    sj = (f.get("serie") or {}).get("jahre")
    if sj and sj >= len(dps) - 1:
        i = 0
        roh = list(dps)
        while i < len(dps) - 1:
            if dps[i + 1][1] < dps[i][1] * 0.995:
                weg_i = i if i == 0 or dps[i + 1][1] >= dps[i - 1][1] else i + 1
                print(f"  {f['sym']}: Wert {dps[weg_i][0][:4]} ({dps[weg_i][1]}) passt nicht zur Erhöhungsserie, ausgelassen")
                dps.pop(weg_i); i = max(i - 1, 0)
            else:
                i += 1
        if len(roh) - len(dps) > 2:   # zu viele Brüche: Daten passen nicht zur Serie, nichts glätten
            print(f"  {f['sym']}: Reihe passt nicht zur Erhöhungsserie, ungeglättet gelassen")
            dps = roh
    dez = s["gj"][5:7] == "12"
    r = {"f": f, "sec_name": s["n"], "gj": s["gj"], "dez": dez, "dps": dps, "cik": s.get("cik", ""), "wae": wae, "fx_wae": fx_wae}
    letzt_d, letzt = dps[-1]
    r["dps_letzt"], r["gj_letzt"] = letzt, gj_label(letzt_d, dez)
    # Kurs (Euro) und Rendite
    i = iz.get(f["sym"]) or {}
    isin = (i.get("isin") if isinstance(i, dict) else i) or f.get("isin")
    kz = kurse["k"].get(isin) if isin else None
    r["isin"] = isin
    if kz and kz[0]:
        r["kurs_eur"], r["kurs_waehrung"] = kz[0], kz[2]
        r["kurs_usd"] = kz[0] * usd_je_eur if kz[2] == "EUR" else None
    else:
        r["kurs_eur"] = r["kurs_usd"] = None
    # Wachstum
    vals = [v for _, v in dps]
    # Wachstum über bis zu fünf Jahre, mindestens zwei Jahre (kürzere Historien zählen mit)
    n_jahre = min(5, len(vals) - 1)
    r["cagr_jahre"] = n_jahre if n_jahre >= 2 and vals[-1 - n_jahre] > 0 else None
    r["cagr5"] = (vals[-1] / vals[-1 - n_jahre]) ** (1 / n_jahre) - 1 if r["cagr_jahre"] else None
    r["veraenderung"] = vals[-1] / vals[-2] - 1 if len(vals) >= 2 and vals[-2] > 0 else None
    serie = 0
    for a, b in zip(vals[-2::-1], vals[::-1]):
        if b > a * 1.0005:
            serie += 1
        else:
            break
    r["erhoehungen"] = serie
    r["kuerzung"] = any(b < a * 0.97 for a, b in zip(vals, vals[1:]))
    # Ausschüttungsquoten (letztes Geschäftsjahr)
    eps = wert_am(reihe(k, "eps_verw", weg), letzt_d)
    r["eps"] = eps
    r["quote_gewinn"] = letzt / eps if eps and eps > 0 else None
    # Free-Cashflow-Quote als Durchschnitt der letzten drei Geschäftsjahre (einzelne Jahre schwanken stark, z. B. durch Einmalzahlungen)
    gez_s, ocf_s, cap_s = (dict(reihe(k, n, weg)) for n in ("dividenden_gezahlt", "operativer_cf", "capex"))
    jahre = [d for d, _ in dps[-3:] if d in gez_s and d in ocf_s and d in cap_s]
    sg, sf = sum(gez_s[d] for d in jahre), sum(ocf_s[d] - abs(cap_s[d]) for d in jahre)
    r["quote_fcf"] = sg / sf if len(jahre) == 3 and sf > 0 and sg > 0 and f["typ"] != "bdc" else None
    if f["typ"] == "reit":
        gew, abs_, aktien = (wert_am(reihe(k, n, weg), letzt_d) for n in ("gewinn", "abschreibungen", "aktien_verw"))
        ffo = (gew + abs_) / aktien if gew is not None and abs_ and aktien else None
        r["ffo"] = ffo
        r["quote_ffo"] = letzt / ffo if ffo and ffo > 0 else None
    # zuletzt beschlossene Dividende
    reg = [t for t in termine.get(f["sym"], []) if t.get("art") == "regulaer" and t.get("waehrung", "USD") == wae]
    reg.sort(key=lambda t: t.get("meldung") or t.get("ex_tag") or "")
    r["termin"] = reg[-1] if reg else None
    # Jahre mit Dividendenerhöhung in Folge (recherchiert), fortgeschrieben über neue Beschlüsse
    se = dict(f.get("serie") or {})
    r["serie"] = se
    r["serie_jahre"] = se.get("jahre")
    if se.get("betrag") and se.get("zuletzt_erhoeht"):
        hoeher = [t for t in reg if (t.get("meldung") or "")[:4].isdigit() and int(t["meldung"][:4]) > se["zuletzt_erhoeht"]
                  and t["betrag"] > se["betrag"] * 1.0005]
        if hoeher:
            r["serie_jahre"] = (se.get("jahre") or 0) + 1 if se.get("jahre") is not None else None
            r["serie_fortgeschrieben"] = hoeher[0]
    # Dividendenrendite (ab 17.11.2026): zuletzt beschlossene REGULAERE Dividende x Zahlungen pro Jahr.
    # Sonder- und Zusatzdividenden zaehlen nicht mit, sie stehen in einer eigenen Zeile. Reihenfolge der Quellen:
    # 1. Beschluss aus der Pressemitteilung (Termine-Agent), 2. recherchierter Betrag je Zahlung (serie.betrag),
    # 3. Ersatz: Dividende des letzten Geschaeftsjahres (kann Sonderzahlungen enthalten, wird so gekennzeichnet).
    heute = datetime.date.today()
    def frisch(t, tage):
        d = t.get("meldung") or t.get("ex_tag") or ""
        try:
            return (heute - datetime.date.fromisoformat(d[:10])).days <= tage
        except ValueError:
            return False
    if r["termin"] and frisch(r["termin"], 400):
        r["reg_betrag"], r["reg_quelle"] = r["termin"]["betrag"], "beschluss"
    elif se.get("betrag"):
        r["reg_betrag"], r["reg_quelle"] = se["betrag"], "recherche"
    else:
        r["reg_betrag"], r["reg_quelle"] = None, None
    r["dps_jahr"] = r["reg_betrag"] * f["rhythmus"] if r["reg_betrag"] else None
    # Sonderdividenden der letzten 12 Monate: aus den Beschluessen, sonst recherchiert (Feld sonder in der Konfiguration)
    sonder = [t for t in termine.get(f["sym"], []) if t.get("art") == "sonder" and t.get("waehrung", "USD") == "USD" and frisch(t, 365)]
    sk = f.get("sonder") or {}
    if sonder:
        r["sonder_jahr"] = sum(t["betrag"] for t in sonder)
        r["sonder_text"] = "laut Beschlüssen der letzten zwölf Monate"
    elif sk.get("betrag_jahr"):
        r["sonder_jahr"], r["sonder_text"] = sk["betrag_jahr"], sk.get("text", "")
    else:
        r["sonder_jahr"], r["sonder_text"] = None, ""
    k_usd = r["kurs_usd"] if wae == "USD" else (r["kurs_eur"] * fx_wae if r["kurs_eur"] else None)   # Kurs in der Währung der Dividende
    r["rendite_gj"] = letzt / k_usd if k_usd else None
    if r["dps_jahr"] and k_usd:
        r["rendite"], r["rendite_basis"] = r["dps_jahr"] / k_usd, "aktuell"
    elif r["sonder_jahr"] and k_usd and letzt > r["sonder_jahr"]:
        r["rendite"], r["rendite_basis"] = (letzt - r["sonder_jahr"]) / k_usd, "gj_ohne_sonder"
    else:
        r["rendite"], r["rendite_basis"] = r["rendite_gj"], "gj"
    r["rendite_sonder"] = r["sonder_jahr"] / k_usd if r["sonder_jahr"] and k_usd else None
    # Jahresdividende fuer Rechner und Uebersicht (ohne Sonderzahlungen)
    r["dps_basis"] = r["dps_jahr"] or (letzt - r["sonder_jahr"] if r["rendite_basis"] == "gj_ohne_sonder" else letzt)
    return r


def status(jahre):
    if jahre is None: return ""
    if jahre >= 50: return "Dividend King"
    if jahre >= 25: return "Dividendenaristokrat"
    if jahre >= 10: return "10+ Jahre Dividendenwachstum"
    return ""


def jahre_text(j):
    return f"{j} Jahr" if j == 1 else f"{j} Jahre"


def balken(dps, dez):
    """Schlichtes Balkendiagramm (SVG) der Dividende je Aktie pro Geschäftsjahr."""
    n = len(dps); w, h, pad_l, pad_b, pad_t = 720, 260, 8, 28, 22
    bw = (w - pad_l * 2) / n
    mx = max(v for _, v in dps) or 1
    teile = []
    for i, (d, v) in enumerate(dps):
        bh = (h - pad_b - pad_t) * v / mx
        x = pad_l + i * bw + bw * 0.18; y = h - pad_b - bh
        teile.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw * 0.64:.1f}" height="{bh:.1f}" rx="3" fill="#2f9e5b"/>')
        teile.append(f'<text x="{x + bw * 0.32:.1f}" y="{y - 6:.1f}" text-anchor="middle" font-size="12" fill="#14202b">{betrag(v) if v < 0.1 else de(v, 2)}</text>')
        teile.append(f'<text x="{x + bw * 0.32:.1f}" y="{h - 8}" text-anchor="middle" font-size="12" fill="#5d6b78">{esc(gj_label(d, dez))}</text>')
    return (f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Dividende je Aktie in US-Dollar pro Geschäftsjahr" '
            f'style="max-width:{w}px;display:block;margin:10px 0 4px">{"".join(teile)}</svg>')


def news_links(sym, mag, tiefe):
    its = [m for m in mag if (m.get("sym") or "").upper() == sym][:3]
    pre = "../" * tiefe
    return "".join(f'<li><a href="{pre}news/{esc(m["slug"])}/">{esc(m["title"])}</a></li>' for m in its)



def logo_span(sym, name, prefix):
    """Logo einer Firma wie auf der BDC-Liste: zuerst assets/logos/<kuerzel>.png, sonst assets/logos/hub/<KUERZEL>.png,
    fehlt auch das, holt logos.js das Bild ueber den Zwischenserver nach und zeigt sonst einen Buchstaben."""
    k = sym.lower()
    if os.path.exists(os.path.join(ROOT, "assets", "logos", k + ".png")):
        return f'<span class="arlogo"><img src="{prefix}assets/logos/{k}.png" alt="" width="30" height="30" loading="lazy" data-sym="{esc(sym.upper())}" data-ph="{esc((name or sym)[:1].upper())}"></span>'
    up = sym.upper()
    ph = esc((name or sym)[:1].upper())
    return (f'<span class="arlogo"><img src="{prefix}assets/logos/hub/{esc(up)}.png" alt="" width="30" height="30" loading="lazy" '
            f'data-sym="{esc(up)}" data-ph="{ph}"></span>')

SORT_JS = """<script>(function(){function v(td,num){var d=td.getAttribute('data-v');if(d===null)d=td.textContent.trim();if(!num)return d.toLowerCase();var n=parseFloat(d);return isNaN(n)?-Infinity:n}
document.querySelectorAll('table.sortable').forEach(function(t){var hs=t.tHead?t.tHead.rows[0].cells:[];Array.prototype.forEach.call(hs,function(th,i){th.style.cursor='pointer';th.title='Sortieren';th.setAttribute('tabindex','0');var dir=1;
function go(){var b=t.tBodies[0];var rows=Array.prototype.slice.call(b.rows);var num=th.getAttribute('data-num')==='1';rows.sort(function(x,y){var a=v(x.cells[i],num),c=v(y.cells[i],num);return (a>c?1:a<c?-1:0)*dir});rows.forEach(function(r){b.appendChild(r)});dir=-dir}
th.addEventListener('click',go);th.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();go()}})})})})();</script>"""

TAB_CSS = """<style>.ari-tab{table-layout:fixed;width:100%;font-size:14px;border-collapse:collapse;margin:12px 0 8px}
.ari-tab th,.ari-tab td{padding:8px 4px;border-bottom:1px solid #e5e9ee;text-align:center;white-space:nowrap;vertical-align:middle;font-variant-numeric:tabular-nums}
.ari-tab thead th{font-size:12.5px;font-weight:600;color:#5d6b78;background:#f5f8fa;cursor:pointer;white-space:normal;line-height:1.25;vertical-align:bottom}
.ari-tab th.fi,.ari-tab td.fi{text-align:left}
.ari-tab td.fi a{display:flex;align-items:center;gap:7px;min-width:0;text-decoration:none;color:inherit}
.ari-tab td.fi .nm{min-width:0;overflow:hidden;text-overflow:ellipsis}
.ari-tab .arlogo{flex:0 0 30px;width:30px;height:30px;padding:3px;border-radius:6px}
.ari-tab col.c1{width:44%}.ari-tab col.c2,.ari-tab col.c3,.ari-tab col.c4{width:18.6%}
.ari-tab col.c5{width:18.6%}
.ari-hint{font-size:13px;color:#5d6b78;margin:4px 0 0}</style>"""
COLS4 = '<colgroup><col class="c1"><col class="c2"><col class="c3"><col class="c4"></colgroup>'
COLS6 = '<colgroup><col class="c1"><col class="c2"><col class="c3"><col class="c4"><col class="c5"></colgroup>'

PEER_BLOCKS = {}
FCF_HINWEIS = {}  # firmenspezifische Erklärung zur Ausschüttungsquote auf den Free Cashflow, aus data/dividenden-korrekturen.json (fcf_hinweis)

def peer_block(sym, recs, gruppen):
    """Vergleich in der Peer-Gruppe (wie beim Aktienvergleich): Tabelle mit Rendite, KGV, Ausschüttung der Gruppenmitglieder,
    dazu Querverlinkung und Link auf die Aristokratenliste."""
    gr = next((g for g in gruppen if sym in g["members"]), None)
    peers = [m for m in (gr["members"] if gr else []) if m != sym and m in recs][:4]
    def zelle(v, fmt):
        return fmt(v) if v is not None else "–"
    def zeile(m, fett=False):
        r = recs[m]; name = esc(r["f"]["name"]); slug = r["f"]["slug"]
        n = f'<a href="/aktien-hub/{slug}/">{name}</a>' if not fett else f"<strong>{name}</strong>"
        return (f'<tr><td>{logo_span(m, r["f"]["name"], "../../")}{n}</td>'
                f'<td class="n">{zelle(r.get("rendite"), lambda v: proz(v))}</td>'
                f'<td class="n">{zelle(r.get("kgv"), lambda v: de(v, 1))}</td>'
                f'<td class="n">{zelle(r.get("quote_gewinn"), lambda v: proz(v, 0))}</td>'
                f'<td class="n">{zelle(r.get("dps_jahr") or r.get("dps_basis"), lambda v: de(v, 2))}</td></tr>')
    if not peers:
        return (f'<h2>Vergleich und Einordnung</h2>'
                f'<p><a href="/dividende/aristokraten/">Alle Dividendenaristokraten und Dividend Kings im Vergleich</a></p>')
    kopf = ('<div class="tablewrap"><table><thead><tr><th>Firma</th><th class="n">Rendite</th><th class="n">KGV</th>'
            '<th class="n">Ausschüttung am Gewinn</th><th class="n">Dividende je Aktie</th></tr></thead><tbody>')
    tabelle = kopf + (zeile(sym, fett=True) if sym in recs else "") + "".join(zeile(m) for m in peers) + "</tbody></table></div>"
    return (f'<h2>Vergleich und Einordnung</h2>'
            f'<p>Vergleich in der Gruppe „{esc(gr["name"])}“: Rendite, Bewertung und Ausschüttung im Verhältnis zum Gewinn.</p>'
            f'{tabelle}'
            f'<p><a href="/dividende/aristokraten/">Alle Dividendenaristokraten und Dividend Kings im Vergleich</a></p>')


def faq_vier(name, v, wae_name, termin=None, rhythmus_txt=None, dps_text=None):
    """Die vier Standardfragen jeder Dividendenseite (SEO und KI-Antworten): Höhe, Zahltermine, Ausschüttungsquote, Dividendenwachstum.
    v = Kennzahlen-Eintrag der Firma (data/kennzahlen.json). Eine Frage erscheint nur, wenn die Daten dafür vorliegen."""
    out = []
    def z(x, n=1):
        return de(x, n) + " %"
    # 1 Höhe
    if dps_text or v.get("dividende"):
        a = dps_text or f"Zuletzt {de(v['dividende'], 2)} {wae_name} je Aktie" + (f" (Geschäftsjahr {v['gj']})" if v.get("gj") else "")
        if v.get("rendite") is not None and not dps_text:
            a += f", das entspricht beim aktuellen Kurs einer Dividendenrendite von {z(v['rendite'], 2)}"
        out.append((f"Wie hoch ist die Dividende von {name}?", a.rstrip(".") + "."))
    # 2 Zahltermine
    lang = {"Jan": "Januar", "Feb": "Februar", "Mär": "März", "Apr": "April", "Mai": "Mai", "Jun": "Juni", "Jul": "Juli",
            "Aug": "August", "Sep": "September", "Okt": "Oktober", "Nov": "November", "Dez": "Dezember"}
    teile = []
    if v.get("zahlmonate"):
        if v["zahlmonate"] == "jeden Monat":
            teile.append(f"{name} zahlt die Dividende jeden Monat.")
        else:
            ms = [lang.get(m.strip(), m.strip()) for m in v["zahlmonate"].split(",")]
            monate = ", ".join(ms[:-1]) + " und " + ms[-1] if len(ms) > 1 else ms[0]
            teile.append(f"{name} zahlt die Dividende {v.get('zahlweise') or 'regelmäßig'}, und zwar {'im Monat' if len(ms) == 1 else 'in den Monaten'} {monate}.")
    elif rhythmus_txt:
        teile.append(f"{name} zahlt die Dividende {rhythmus_txt}.")
    if termin:
        teile.append(f"Zuletzt wurden {betrag(termin['betrag'])} {wae_name} je Aktie beschlossen" + (f", Ex-Tag ist der {datum(termin['ex_tag'])}" if termin.get("ex_tag") else "")
                     + (f", ausgezahlt wird am {datum(termin['zahltag'])}." if termin.get("zahltag") else "."))
    else:
        teile.append("Für die nächste Zahlung liegt noch kein beschlossener Termin vor. Ex-Tag und Zahltag stehen hier, sobald das Unternehmen sie veröffentlicht.")
    out.append((f"Wann zahlt {name} Dividende?", " ".join(teile)))
    # 3 Ausschüttungsquote
    if v.get("ausschuettung") is not None:
        q = v["ausschuettung"]
        a = f"Die Ausschüttungsquote liegt bei {z(q, 0)} des Gewinns je Aktie" + (f" (Geschäftsjahr {v['gj']})" if v.get("gj") else "") + ". "
        a += ("Das ist ein niedriger Wert, die Dividende ist gut aus dem Gewinn gedeckt." if q < 50 else
              "Das ist ein solider Wert, die Dividende ist aus dem Gewinn gedeckt." if q <= 75 else
              "Das ist ein hoher Wert, der Spielraum für Erhöhungen ist begrenzt." if q <= 100 else
              "Die Dividende übersteigt den Gewinn und ist daraus nicht gedeckt.")
        if v.get("fcf_ausschuettung") is not None:
            a += f" Gemessen am freien Cashflow sind es {z(v['fcf_ausschuettung'], 0)}."
        out.append((f"Wie hoch ist die Ausschüttungsquote von {name}?", a))
    # 4 Dividendenwachstum
    w = []
    if v.get("div_wachstum_1j") is not None: w.append(f"im letzten Jahr um {z(v['div_wachstum_1j'])}")
    if v.get("div_wachstum_5j") is not None: w.append(f"in den vergangenen fünf Jahren im Schnitt um {z(v['div_wachstum_5j'])} pro Jahr")
    if v.get("div_wachstum_10j") is not None: w.append(f"in den vergangenen zehn Jahren im Schnitt um {z(v['div_wachstum_10j'])} pro Jahr")
    if w:
        a = f"Die Dividende je Aktie wuchs " + ", ".join(w[:-1]) + (" und " if len(w) > 1 else "") + w[-1] + "."
        sj = v.get("dividendenserie")
        if sj and sj >= 2:
            a += f" {name} hat die Dividende {sj} Jahre in Folge erhöht."
        out.append((f"Wie hoch ist das Dividendenwachstum von {name}?", a))
    return out


def faq_dynamisch(r, name):
    """Fragen und Antworten, die sich aus den Kennzahlen des Firmen-Hubs ergeben. Eine Frage erscheint nur, wenn die Daten dafuer vorliegen."""
    out = []
    def z(v, n=1):
        return de(v, n) + " %"
    if r.get("zahlmonate"):
        if r["zahlmonate"] == "jeden Monat":
            antwort = f"{name} zahlt die Dividende jeden Monat."
        else:
            lang = {"Jan": "Januar", "Feb": "Februar", "Mär": "März", "Apr": "April", "Jun": "Juni", "Jul": "Juli",
                    "Aug": "August", "Sep": "September", "Okt": "Oktober", "Nov": "November", "Dez": "Dezember"}
            teile = [lang.get(m.strip(), m.strip()) for m in r["zahlmonate"].split(",")]
            monate = ", ".join(teile[:-1]) + " und " + teile[-1] if len(teile) > 1 else teile[0]
            antwort = f"{name} zahlt die Dividende {r.get('zahlweise') or 'regelmäßig'}, und zwar {'im Monat' if len(teile) == 1 else 'in den Monaten'} {monate}."
        out.append((f"In welchen Monaten zahlt {name} Dividende?", antwort))
    if r.get("div_wachstum_5j") is not None or r.get("div_wachstum_10j") is not None:
        teile = []
        if r.get("div_wachstum_5j") is not None:
            teile.append(f"in den vergangenen fünf Jahren im Schnitt um {z(r['div_wachstum_5j'])} pro Jahr")
        if r.get("div_wachstum_10j") is not None:
            teile.append(f"in den vergangenen zehn Jahren um {z(r['div_wachstum_10j'])} pro Jahr")
        out.append((f"Wie ist die Dividende von {name} Jahr für Jahr gestiegen?",
                    f"Die Dividende je Aktie wuchs " + " und ".join(teile) + "."))
    if r.get("fcf_ausschuettung") is not None:
        q = r["fcf_ausschuettung"]
        if q < 60:
            bewertung = "Das ist gut gedeckt, der Cashflow lässt noch viel Spielraum."
        elif q <= 90:
            bewertung = "Das ist solide, aber der Puffer ist überschaubar."
        else:
            bewertung = "Das ist eng, der Cashflow reicht für die Dividende kaum über."
        out.append((f"Ist die Dividende von {name} sicher?",
                    f"Gemessen am freien Cashflow flossen im letzten Geschäftsjahr rund {z(q, 0)} in die Dividende. {bewertung}"
                    + (f" Der Gewinn je Aktie hat sich zuletzt um {z(r['eps_wachstum'])} verändert." if r.get("eps_wachstum") is not None else "")))
    if r.get("umsatz_wachstum") is not None or r.get("gewinn_wachstum") is not None:
        teile = []
        if r.get("umsatz_wachstum") is not None:
            teile.append(f"Der Umsatz veränderte sich zuletzt um {z(r['umsatz_wachstum'])}")
        if r.get("gewinn_wachstum") is not None:
            teile.append(f"der Gewinn um {z(r['gewinn_wachstum'])}")
        out.append((f"Wächst das Geschäft von {name}?", ", ".join(teile[:1]) + (" und " + teile[1] if len(teile) > 1 else "") + ". Grundlage sind die Zahlen des letzten Geschäftsjahres gegenüber dem Vorjahr."))
    if r.get("rendite") is not None and r.get("div_wachstum_5j") is not None:
        out.append((f"Wie lukrativ ist die Dividende von {name}?",
                    f"Die Dividendenrendite liegt beim aktuellen Kurs bei rund {proz(r['rendite'], 1)}. Kommt das durchschnittliche Dividendenwachstum der letzten fünf Jahre von {z(r['div_wachstum_5j'])} dazu, ergibt sich grob eine Erwartung von etwa {z(r['rendite'] * 100 + r['div_wachstum_5j'])} pro Jahr. Das ist eine Überschlagsrechnung ohne Kursentwicklung und ohne Gewähr."))
    if r.get("kgv") is not None and r.get("peer_kgv_median") is not None:
        vergl = "unter" if r["kgv"] < r["peer_kgv_median"] else "über" if r["kgv"] > r["peer_kgv_median"] else "auf"
        out.append((f"Ist {name} im Vergleich zu anderen teuer?",
                    f"Das KGV von {name} liegt bei {de(r['kgv'], 1)}. Im Median der Vergleichsgruppe „{r['peer_gruppe']}“ ({r['peer_anzahl']} Firmen mit Kennzahl) liegt es bei {de(r['peer_kgv_median'], 1)}, {name} also {vergl} dem Durchschnitt der Gruppe."))
    return out

def seite(r, kopf_links, kopf, fuss, mag, kurs_datum, sec_stand, usd_je_eur, jahr):
    f = r["f"]; name = f["name"]; url = f"aktien-hub/{f['slug']}/"
    rend = proz(r["rendite"]) if r["rendite"] else None
    title = f"{name} Dividende {jahr}: Rendite, Termine und Historie"
    kennung = ", ".join(x for x in (f"ISIN {r['isin']}" if r.get("isin") else "", f"WKN {r['wkn']}" if r.get("wkn") else "") if x)
    desc_teile = [f"{name} zahlt aufs Jahr gerechnet eine reguläre Dividende von {de(r['dps_jahr'])} US-Dollar je Aktie" if r["dps_jahr"] else
                  f"{name} zahlte im Geschäftsjahr {r['gj_letzt']} eine Dividende von {de(r['dps_letzt'])} US-Dollar je Aktie"]
    if rend: desc_teile.append(f"die Dividendenrendite liegt bei rund {rend}")
    # Kurz halten (Suchmaschinen zeigen rund 155 Zeichen): Rendite, Jahresdividende, Zahlweise, dann ISIN/WKN fuer die Suche danach
    desc = (f"{name} Dividende: " + (f"{rend} Rendite, " if rend else "") + f"{de(r['dps_basis'])} USD je Aktie im Jahr, "
            f"{RHYTHMUS.get(f['rhythmus'], 'regelmäßig')} gezahlt. Termine, Historie, Rechner." + (f" {kennung}" if kennung else ""))
    rhythmus = RHYTHMUS.get(f["rhythmus"], "regelmäßig")

    # Einleitung: eine kurze, aus den Zahlen gebaute Einordnung
    sj0 = r["serie_jahre"]
    if f.get("satz"):
        einl = f["satz"]
    elif sj0 and sj0 >= 50:
        einl = f"{name} zählt zu den Dividend Kings: Die Dividende steigt seit {sj0} Jahren in Folge."
    elif sj0 and sj0 >= 25:
        einl = f"{name} gehört zu den Dividendenaristokraten und hat die Dividende {sj0} Jahre in Folge erhöht."
    else:
        einl = f"{name} zahlt {rhythmus} eine Dividende."
    s = [esc(einl)]
    if r["veraenderung"] is not None and len(r["dps"]) >= 2:
        if r["veraenderung"] > 0.0005:
            s.append(f"Im Geschäftsjahr {r['gj_letzt']} stieg die Dividende je Aktie um {proz(r['veraenderung'])} auf {de(r['dps_letzt'])} US-Dollar.")
        elif r["veraenderung"] < -0.0005:
            s.append(f"Im Geschäftsjahr {r['gj_letzt']} sank die Dividende je Aktie um {proz(-r['veraenderung'])} auf {de(r['dps_letzt'])} US-Dollar.")
        else:
            s.append(f"Im Geschäftsjahr {r['gj_letzt']} blieb die Dividende mit {de(r['dps_letzt'])} US-Dollar je Aktie unverändert.")
    if r["cagr5"] is not None:
        s.append(f"Über {r['cagr_jahre']} Jahre wuchs sie im Schnitt um {proz(r['cagr5'])} pro Jahr.")
    lead = " ".join(s)

    # Kennzahlen-Tabelle
    zeilen = []
    if rend:
        if r["rendite_basis"] == "aktuell":
            basis = (f"aktuelle reguläre Dividende ({betrag(r['reg_betrag'])} USD × {f['rhythmus']}) zum Kurs von {kurs_txt(r)}"
                     if f["rhythmus"] > 1 else f"aktuelle reguläre Dividende ({betrag(r['reg_betrag'])} USD) zum Kurs von {kurs_txt(r)}")
        elif r["rendite_basis"] == "gj_ohne_sonder":
            basis = f"Dividende des Geschäftsjahres {r['gj_letzt']} ohne Sonderzahlungen zum Kurs von {kurs_txt(r)}"
        else:
            basis = f"Dividende des Geschäftsjahres {r['gj_letzt']} zum Kurs von {kurs_txt(r)}"
        zeilen.append(("Dividendenrendite", f"{rend}", basis))
    if r["rendite_sonder"]:
        zeilen.append(("Sonderdividenden (12 Monate)", f"{de(r['sonder_jahr'])} USD",
                       f"zusätzlich rund {proz(r['rendite_sonder'])} Rendite, in der Dividendenrendite nicht enthalten" + (f"; {esc(r['sonder_text'])}" if r["sonder_text"] else "")))
    if r["dps_jahr"]:
        zeilen.append(("Reguläre Dividende je Aktie (aufs Jahr gerechnet)", f"{de(r['dps_jahr'])} USD", f"rund {de(r['dps_jahr'] / usd_je_eur)} €"))
    zeilen.append((f"Dividende je Aktie ({r['gj_letzt']})", f"{de(r['dps_letzt'])} USD",
                   f"rund {de(r['dps_letzt'] / usd_je_eur)} €" + (", einschließlich Sonderzahlungen" if r["sonder_jahr"] else "")))
    if r["veraenderung"] is not None:
        zeilen.append(("Veränderung zum Vorjahr", proz(r["veraenderung"], vz=True), ""))
    if r["cagr5"] is not None:
        zeilen.append((f"Dividendenwachstum ({r['cagr_jahre']} Jahre, pro Jahr)", proz(r["cagr5"], vz=True), ""))
    se, sj = r["serie"], r["serie_jahre"]
    if se:
        wert = jahre_text(sj) if sj is not None else "nie gesenkt"
        if sj == 0: wert = "keine"
        st = status(sj)
        zeilen.append(("Dividendenerhöhungen in Folge" + (f" ({st})" if st else ""), wert, esc(se.get("text", ""))))
    if r.get("kgv") is not None:
        zeilen.append(("KGV", de(r["kgv"], 1), "Kurs im Verhältnis zum Gewinn je Aktie der letzten zwölf Monate"))
    if r.get("kgv_fwd") is not None:
        zeilen.append(("Forward KGV", de(r["kgv_fwd"], 1),
                       f"Kurs im Verhältnis zum erwarteten Gewinn je Aktie {r['eps_fwd_jahr']} (Mitte der Prognose, {r['eps_fwd_art']})"))
    if f["typ"] == "reit" and r.get("quote_ffo"):
        zeilen.append(("Ausschüttungsquote (auf FFO)", proz(r["quote_ffo"], 0), "FFO genähert: Gewinn plus Abschreibungen je Aktie"))
    elif f["typ"] == "bdc" and r["quote_gewinn"]:
        zeilen.append(("Ausschüttungsquote (auf Gewinn je Aktie)", proz(r["quote_gewinn"], 0), "bei BDCs schwankt der Gewinn mit den Bewertungen, wichtiger ist das NII"))
    elif r["quote_gewinn"]:
        zeilen.append(("Ausschüttungsquote (auf Gewinn)", proz(r["quote_gewinn"], 0), ""))
    elif r["eps"] is not None and r["eps"] <= 0:
        zeilen.append(("Ausschüttungsquote (auf Gewinn)", "nicht aussagekräftig", "Verlust im letzten Geschäftsjahr"))
    if r["quote_fcf"] and f["typ"] != "reit":
        if r["quote_fcf"] > 1:
            # Über 100 %: meist verzerrt durch Firmenkäufe, Steuer- oder andere Einmalzahlungen, die den Free Cashflow drücken
            wert = "über 300&nbsp;%*" if r["quote_fcf"] > 3 else proz(r["quote_fcf"], 0) + "*"
            hw = FCF_HINWEIS.get(f["sym"])
            zeilen.append(("Ausschüttungsquote (auf Free Cashflow)", wert,
                           "Durchschnitt der letzten drei Geschäftsjahre<br>* " + (esc(hw) if hw else
                           "Über 100&nbsp;% deutet oft auf Sondereffekte hin: Zahlungen für zugekaufte Firmen, "
                           "Steuernachzahlungen oder andere Einmalzahlungen drücken den Free Cashflow einzelner Jahre. Die laufende Deckung ist dann meist besser, als die Quote zeigt.")))
        else:
            zeilen.append(("Ausschüttungsquote (auf Free Cashflow)", proz(r["quote_fcf"], 0), "Durchschnitt der letzten drei Geschäftsjahre"))
    zeilen.append(("Zahlweise", rhythmus, ""))
    tab = "".join(f'<tr><td>{esc(a)}' + (f'<br><span style="font-size:13px;color:var(--mut)">{c}</span>' if c else "") +
                  f'</td><td class="n" style="white-space:nowrap"><strong>{b}</strong></td></tr>' for a, b, c in zeilen)

    # Termine
    t = r["termin"]
    if t:
        termin_html = ('<div class="tablewrap"><table><thead><tr><th>Beschlossen am</th><th class="n">Betrag</th><th>Ex-Tag</th><th>Zahltag</th></tr></thead><tbody>'
                       f'<tr><td>{datum(t["meldung"]) if t.get("meldung") else "–"}</td><td class="n">{betrag(t["betrag"])} USD</td>'
                       f'<td>{datum(t["ex_tag"]) if t.get("ex_tag") else "–"}</td><td>{datum(t["zahltag"]) if t.get("zahltag") else "–"}</td></tr></tbody></table></div>'
                       '<p class="meta">Wer die Aktie spätestens am Handelstag vor dem Ex-Tag kauft, erhält die Dividende. In den USA sind Ex-Tag und Stichtag seit Mai 2024 identisch.</p>')
    else:
        termin_html = (f'<p>{esc(name)} zahlt {rhythmus}. Die nächste beschlossene Dividende mit Ex-Tag und Zahltag tragen wir hier ein, sobald das Unternehmen sie veröffentlicht.</p>')

    # Historie-Tabelle
    hist_zeilen = []
    for i in range(len(r["dps"]) - 1, -1, -1):
        d, v = r["dps"][i]
        vor = r["dps"][i - 1][1] if i > 0 else None
        hist_zeilen.append(f'<tr><td>{esc(gj_label(d))}</td><td class="n">{betrag(v)}</td>'
                           f'<td class="n">{proz(v / vor - 1, vz=True) if vor else "–"}</td></tr>')
    hist = "".join(hist_zeilen)

    quote_text = ""
    qg, qf = r["quote_gewinn"], r["quote_fcf"]
    if f["typ"] == "normal" and qg and qf:
        if qg > 1 and qf <= 1:
            quote_text = (f'<p>Die Ausschüttungsquote auf den Gewinn liegt über 100&nbsp;%, die auf den Free Cashflow darunter. Der Buchgewinn war zuletzt '
                          f'also niedriger als der erwirtschaftete Cashflow, etwa durch Abschreibungen oder Sondereffekte. Aus dem Cashflow war die Dividende gedeckt.</p>')
        elif qf > 1 and qg <= 1:
            quote_text = (f'<p>Der Gewinn deckt die Dividende, der freie Cashflow der letzten drei Jahre reichte dafür aber nicht ganz. '
                          f'Das kann an hohen Investitionen oder Einmalzahlungen liegen. Dauerhaft muss eine Dividende aus dem Cashflow bezahlt werden.</p>')
        elif qf > 1 and qg > 1:
            quote_text = '<p>Sowohl Gewinn als auch freier Cashflow lagen zuletzt unter der gezahlten Dividende. Die Differenz wurde aus Reserven oder Schulden bezahlt, das ist auf Dauer nicht tragfähig.</p>'
    typ_hinweis = ""
    if f["typ"] == "reit":
        typ_hinweis = f'<p>Bei REITs sagt die Quote auf den Gewinn wenig, weil hohe Abschreibungen den Gewinn drücken. Aussagekräftiger ist die Quote auf FFO, siehe <a href="../../fortgeschrittene/reits-bewerten/">REITs bewerten</a>.</p>'
    elif f["typ"] == "bdc":
        typ_hinweis = f'<p>BDCs müssen den Großteil ihrer Erträge ausschütten. Ob die Dividende gedeckt ist, zeigt der Vergleich mit dem Nettoertrag aus Zinsen (NII), siehe <a href="../../fortgeschrittene/bdcs-bewerten/">BDCs bewerten</a>.</p>'
    if r["sonder_jahr"]:
        typ_hinweis += "<p>Die Jahreswerte in der Historie enthalten neben der regulären Dividende auch die Sonderdividenden. Die Dividendenrendite oben rechnet nur mit der regulären Dividende.</p>"

    news = news_links(f["sym"], mag, 2)
    news_html = f'<h2>Aktuelle Meldungen zu {esc(name)}</h2><ul>{news}</ul>' if news else ""

    kurs_d = datum(kurs_datum) if kurs_datum else ""
    rechner = f'''<h2>Was bringt die {esc(name)}-Aktie im Jahr?</h2>
<div class="calc" id="divcalc" data-dps="{r['dps_basis']}" data-fx="{usd_je_eur}" data-kurs="{r['kurs_eur'] or ''}" data-steuer="{STEUER_US}">
<div class="grid"><div><label for="anz">Anzahl Aktien</label><input id="anz" type="number" min="0" step="1" value="100" inputmode="numeric"></div>
<div><label for="betr">oder Anlagebetrag in Euro <span class="hint">(zum letzten Kurs)</span></label><input id="betr" type="number" min="0" step="100" inputmode="decimal" placeholder="z. B. 5000"></div></div>
<div class="tablewrap"><table><tbody>
<tr><td>Dividende brutto pro Jahr</td><td class="n"><strong id="r-brutto">–</strong></td></tr>
<tr><td>nach Steuern (ca.)</td><td class="n"><strong id="r-netto">–</strong></td></tr>
<tr><td>pro {RATE.get(f["rhythmus"], "Zahlung")} (brutto)</td><td class="n"><strong id="r-rate">–</strong></td></tr>
</tbody></table></div>
<p class="meta">Grundlage: {"aktuelle reguläre Dividende aufs Jahr gerechnet" if r["dps_jahr"] else "Dividende des Geschäftsjahres " + r["gj_letzt"] + (" ohne Sonderzahlungen" if r["rendite_basis"] == "gj_ohne_sonder" else "")} ({de(r['dps_basis'])} USD je Aktie{", ohne Sonderdividenden" if r["sonder_jahr"] else ""}), umgerechnet zum EZB-Kurs ({de(usd_je_eur, 4)} USD je Euro). Nach Steuern: 15&nbsp;% US-Quellensteuer mit W-8BEN plus Abgeltungsteuer und Soli in Deutschland, zusammen rund 25,6&nbsp;%, ohne Kirchensteuer und ohne Sparer-Pauschbetrag.</p>
</div>
<script>(function(){{var c=document.getElementById("divcalc");if(!c)return;var dps=+c.dataset.dps,fx=+c.dataset.fx,k=+c.dataset.kurs,st=+c.dataset.steuer,per={f["rhythmus"]};
var a=document.getElementById("anz"),b=document.getElementById("betr");function e(x){{return x.toLocaleString("de-DE",{{minimumFractionDigits:2,maximumFractionDigits:2}})+"\\u00a0€"}}
function r(){{var n=+a.value||0,g=n*dps/fx;document.getElementById("r-brutto").textContent=e(g);document.getElementById("r-netto").textContent=e(g*(1-st));document.getElementById("r-rate").textContent=e(g/per)}}
a.addEventListener("input",function(){{b.value="";r()}});b.addEventListener("input",function(){{if(k>0){{a.value=Math.floor((+b.value||0)/k)}}r()}});r()}})();</script>'''

    faq = []
    faq.append((f"Wie hoch ist die Dividende von {name}?",
                (f"Die reguläre Dividende liegt aufs Jahr gerechnet bei {de(r['dps_jahr'])} US-Dollar je Aktie" if r["dps_jahr"] else
                 f"Im Geschäftsjahr {r['gj_letzt']} zahlte {name} {de(r['dps_letzt'])} US-Dollar je Aktie")
                + (f", das entspricht beim aktuellen Kurs einer Rendite von rund {rend}." if rend else ".")
                + (f" Dazu kamen in den letzten zwölf Monaten Sonderdividenden von {de(r['sonder_jahr'])} US-Dollar." if r["sonder_jahr"] else "")))
    if t:
        faq.append((f"Wann zahlt {name} die nächste Dividende?",
                    f"Zuletzt wurden {betrag(t['betrag'])} US-Dollar je Aktie beschlossen" + (f", Ex-Tag ist der {datum(t['ex_tag'])}" if t.get("ex_tag") else "") + (f", ausgezahlt wird am {datum(t['zahltag'])}." if t.get("zahltag") else ".")))
    else:
        faq.append((f"Wie oft zahlt {name} Dividende?", f"{name} zahlt die Dividende {rhythmus}."))
    faq.append((f"Wie wird die {name}-Dividende in Deutschland besteuert?",
                "In den USA werden mit dem Formular W-8BEN 15 % Quellensteuer einbehalten. Diese wird auf die deutsche Abgeltungsteuer angerechnet, sodass in Deutschland noch rund 10 % plus Solidaritätszuschlag anfallen."))
    if se and sj:
        faq.insert(1, (f"Seit wie vielen Jahren erhöht {name} die Dividende?",
                       f"{name} hat die Dividende {jahre_text(sj)} in Folge erhöht" + (" und zählt damit zu den Dividend Kings." if sj >= 50 else " und zählt damit zu den Dividendenaristokraten." if sj >= 25 else ".")))
    elif se and sj == 0:
        faq.insert(1, (f"Erhöht {name} die Dividende jedes Jahr?", se.get("text", "")))
    faq.extend(faq_dynamisch(r, name))
    _kz = dict(r.get("kz") or {}); _kz.setdefault("gj", r.get("gj_letzt"))
    vier = faq_vier(name, _kz, "US-Dollar" if r.get("wae", "USD") == "USD" else WAEHR_NAME.get(r.get("wae"), r.get("wae")), t, rhythmus,
                    dps_text=((f"Die reguläre Dividende liegt aufs Jahr gerechnet bei {de(r['dps_jahr'])} US-Dollar je Aktie" if r["dps_jahr"] else
                               f"Im Geschäftsjahr {r['gj_letzt']} zahlte {name} {de(r['dps_letzt'])} US-Dollar je Aktie")
                              + (f", das entspricht beim aktuellen Kurs einer Rendite von rund {rend}" if rend else "")
                              + (f". Dazu kamen in den letzten zwölf Monaten Sonderdividenden von {de(r['sonder_jahr'])} US-Dollar" if r["sonder_jahr"] else "")))
    _ersetzt = ("Wie hoch ist die Dividende von", "Wann zahlt", "Wie oft zahlt", "In welchen Monaten zahlt", "Wie ist die Dividende von", "Wie hoch ist die Ausschüttungsquote")
    faq = vier + [(q, a) for q, a in faq if not q.startswith(_ersetzt)]
    if kennung:
        faq.append((f"Welche WKN und ISIN hat die {name}-Aktie?",
                    f"Die {name}-Aktie hat " + (f"die ISIN {r['isin']}" if r.get("isin") else "") + (" und " if r.get("isin") and r.get("wkn") else "")
                    + (f"die WKN {r['wkn']}" if r.get("wkn") else "") + f". Das Börsenkürzel in den USA ist {f['sym']}."))
    faq_html = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in faq)

    ld = [
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Start", "item": BASE},
            {"@type": "ListItem", "position": 2, "name": "Dividenden", "item": BASE + "dividende/"},
            {"@type": "ListItem", "position": 3, "name": f"{name} Dividende", "item": BASE + url}]},
        {"@context": "https://schema.org", "@type": "WebPage", "name": title, "description": desc, "url": BASE + url, "inLanguage": "de-DE",
         "dateModified": datetime.date.today().isoformat(), "isPartOf": {"@type": "WebSite", "name": "Dividenden-Rechner", "url": BASE},
         "primaryImageOfPage": BASE + url + "og.png" if r.get("og_bild") else BASE + "assets/og-default.png",
         "about": {"@type": "Corporation", "name": name, "legalName": r.get("sec_name") or name, "tickerSymbol": f["sym"],
                   **({"identifier": [{"@type": "PropertyValue", "propertyID": p, "value": v} for p, v in (("ISIN", r.get("isin")), ("WKN", r.get("wkn"))) if v]}
                      if r.get("isin") or r.get("wkn") else {})}},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
    ]
    ld_html = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>\n' for x in ld)
    serie_quelle_html = ""
    if se and not se.get("quelle") and se.get("quelle_text"):
        serie_quelle_html = f'<li>Dividendenerhöhungen in Folge: {esc(se["quelle_text"])} (Stand {datum(se["stand"]) if se.get("stand") else "–"})</li>'
    if se and se.get("quelle"):
        dom = re.sub(r"^https?://(www\.)?", "", se["quelle"]).split("/")[0]
        serie_quelle_html = (f'<li>Dividendenerhöhungen in Folge: <a href="{esc(se["quelle"])}" rel="nofollow noopener" target="_blank">{esc(dom)}</a>'
                             f' (Stand {datum(se["stand"]) if se.get("stand") else "–"})</li>')
    heute = datetime.date.today().isoformat()
    og_img = BASE + url + "og.png" if r.get("og_bild") else BASE + "assets/og-default.png"
    logo = logo_span(f["sym"], name, "../../")
    nur_test = ""   # Testblock (Live-Daten) entfällt: die Firmenansicht liegt auf der Firmenseite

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
<meta property="og:image" content="{og_img}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(name)} Dividende{(' – ' + esc(kennung)) if kennung else ''}">
<meta property="article:modified_time" content="{heute}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{og_img}">
<meta name="theme-color" content="#ffffff">
<link rel="alternate" hreflang="de" href="{BASE}{url}">
<link rel="stylesheet" href="../../assets/site.css">
{ld_html}{kopf_links}
</head>
<body>
{kopf}
<main class="wrap"><article>
<nav class="crumbs" aria-label="Brotkrumen"><a href="/">Start</a> › <a href="/aktien-hub/">Aktien-Hub</a> › <a href="/aktien-hub/{f['slug']}/">{esc(name)}</a> › <span aria-current="page">Dividende</span></nav>
<div class="titlerow" style="gap:12px">{logo}<h1>{esc(name)} Dividende</h1></div>
<p class="meta">Stand: {datum(heute)} · Kurs vom {kurs_d} · Kürzel {esc(f["sym"])}{" · ISIN " + esc(r["isin"]) if r.get("isin") else ""}{" · WKN " + esc(r["wkn"]) if r.get("wkn") else ""}</p>
<p class="lead">{lead}</p>
<div class="tablewrap"><table><tbody>{tab}</tbody></table></div>
{quote_text}
<h2>Nächste Dividende</h2>
{termin_html}
<h2>Dividendenhistorie</h2>
<p>Dividende je Aktie in US-Dollar pro Geschäftsjahr, wie im Geschäftsbericht ausgewiesen.</p>
{balken(r["dps"], r["dez"])}
<div class="tablewrap"><table><thead><tr><th>Geschäftsjahr</th><th class="n">Dividende je Aktie (USD)</th><th class="n">Veränderung</th></tr></thead><tbody>{hist}</tbody></table></div>
{typ_hinweis}
{rechner}
{nur_test}
{news_html}
<h2>Häufige Fragen</h2>
{faq_html}
{PEER_BLOCKS.get(f["sym"], "")}
<aside class="related"><h2>Weiterlesen</h2><ul>
<li><a href="/dividende/">Weitere US-Dividendenaktien im Überblick</a></li>
<li><a href="/dividende/firmen/">Alle Firmen von A bis Z</a></li>
<li><a href="/dividende/aristokraten/">Liste: Dividend Kings und Dividendenaristokraten</a></li>
<li><a href="../../grundlagen/dividendenaristokraten/">Was Dividendenaristokraten und Dividend Kings sind</a></li>
<li><a href="../../fortgeschrittene/quellensteuer/usa/">USA: Quellensteuer und W-8BEN</a></li>
<li><a href="../../">Dividendenrechner: Wie wächst dein Depot?</a></li>
</ul></aside>
<details style="margin:18px 0 0"><summary style="font-size:14px;color:var(--accd);cursor:pointer;list-style:none">Quellen</summary>
<ul style="font-size:14px;margin-top:8px">
<li>Dividende je Aktie, Gewinn und Cashflow: Geschäftsberichte bei der SEC (<a href="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&amp;CIK={r['cik']}&amp;type=10-K" rel="nofollow noopener" target="_blank">EDGAR</a>)</li>
<li>Kurs: Schlusskurs deutscher Börsenplätze vom {kurs_d}, Wechselkurs: EZB-Referenzkurs</li>
{serie_quelle_html}
</ul></details>
<p class="note"><strong>Hinweis:</strong> Diese Seite dient der allgemeinen Information und ist keine Anlageberatung. Die Zahlen stammen aus den Geschäftsberichten (SEC) und Börsenkursen, sie werden täglich aktualisiert. Vergangene Dividenden sind keine Garantie für künftige Zahlungen. Datenstand Fundamentaldaten: {datum(sec_stand)}.</p>
</article></main>
{fuss}
{SORT_JS}
</body>
</html>
''', title, desc, url


def uebersicht(rs, kopf_links, kopf, fuss, jahr):
    zeilen = []
    for r in sorted(rs, key=lambda r: -(r["rendite"] or 0)):
        f = r["f"]
        zeilen.append(f'<tr><td class="fi" data-v="{esc(f["name"])}"><a href="{f["slug"]}/">{logo_span(f["sym"], f["name"], "../")}<span class="nm">{esc(f["name"])}</span></a></td>'
                      f'<td class="n" data-v="{r["rendite"] or ""}">{proz(r["rendite"]) if r["rendite"] else "–"}</td>'
                      f'<td class="n" data-v="{r["dps_basis"]}">{de(r["dps_basis"])}</td>'
                      f'<td class="n" data-v="{r["cagr5"] if r["cagr5"] is not None else ""}">{proz(r["cagr5"], vz=True) if r["cagr5"] is not None else "–"}</td>'
                      f'<td class="n" data-v="{r["serie_jahre"] if r["serie_jahre"] is not None else ""}">{r["serie_jahre"] if r["serie_jahre"] is not None else "–"}</td>'
                      f'<td data-v="{RHYTHMUS.get(f["rhythmus"], "")}">{RHYTHMUS.get(f["rhythmus"], "–")}</td></tr>')
    title = f"US-Dividendenaktien {jahr}: Rendite, Historie und Termine"
    desc = "Dividendenrendite, Dividende je Aktie, Wachstum und Zahlweise bekannter US-Dividendenaktien wie Coca-Cola, Realty Income, PepsiCo und Altria, täglich aktualisiert."
    return f'''<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
<link rel="canonical" href="{BASE}dividende/">
<meta property="og:type" content="website">
<meta property="og:locale" content="de_DE">
<meta property="og:site_name" content="Dividenden-Rechner Aktien-Hub">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{BASE}dividende/">
<meta property="og:image" content="{BASE}assets/og-default.png">
<meta name="theme-color" content="#ffffff">
<link rel="stylesheet" href="../assets/site.css">
{kopf_links}
</head>
<body>
{kopf}
<main class="wrap"><article>
<nav class="crumbs" aria-label="Brotkrumen"><a href="../">Start</a> › <span aria-current="page">Dividenden</span></nav>
<h1>US-Dividendenaktien im Überblick</h1>
<p class="lead">Eine Auswahl der beliebtesten US-Dividendenaktien mit Rendite, letzter Jahresdividende und Dividendenwachstum pro Jahr (Zinseszins) über bis zu fünf Jahre. Ein Strich bedeutet: weniger als zwei Jahre mit Dividende. Ein Klick auf den Namen führt zur ausführlichen Seite mit Historie, Terminen und Rechner.</p>
{TAB_CSS}
<div class="tablewrap"><table class="sortable ari-tab">{COLS6}<thead><tr><th class="fi">Aktie</th><th class="n" data-num="1">Rendite</th><th class="n" data-num="1">Dividende je Aktie (USD)</th><th class="n" data-num="1" title="Durchschnittliches jährliches Wachstum der Dividende je Aktie (Zinseszins) über bis zu fünf Jahre. Mindestens zwei Jahre mit Dividende nötig, sonst Strich.">Dividendenwachstum p. a.</th><th class="n" data-num="1">Erhöhungen in Folge (Jahre)</th><th>Zahlweise</th></tr></thead><tbody>
{"".join(zeilen)}
</tbody></table></div>
<p>Welche dieser Werte ihre Dividende seit mindestens 25 oder 50 Jahren erhöhen, zeigt die <a href="aristokraten/">Liste der Dividend Kings und Dividendenaristokraten</a>.</p>
<p class="meta">Rendite und Dividende: aktuelle reguläre Dividende aufs Jahr gerechnet, wo noch kein Beschluss vorliegt die Dividende des letzten Geschäftsjahres; jeweils ohne Sonderdividenden, zum letzten Börsenkurs in Euro. Sortiert nach Rendite. Stand: {datum(datetime.date.today().isoformat())}.</p>
<p class="note"><strong>Hinweis:</strong> Diese Übersicht dient der allgemeinen Information und ist keine Anlageberatung. Eine hohe Rendite kann auch ein Warnsignal sein, siehe <a href="../grundlagen/dividendenfalle/">Dividendenfalle erkennen</a>.</p>
</article></main>
{fuss}
{SORT_JS}
</body>
</html>
''', title, desc


def aristokraten(rs, kopf_links, kopf, fuss, jahr):
    """Liste der Werte nach Jahren mit Dividendenerhöhung in Folge (nur recherchierte Zahlen)."""
    gruppen = [("Dividend Kings: 50 Jahre und mehr", 50, 999), ("Dividendenaristokraten: 25 bis 49 Jahre", 25, 49),
               ("Auf dem Weg: 10 bis 24 Jahre", 10, 24)]
    teile = []
    for titel, lo, hi in gruppen:
        g = sorted([r for r in rs if r["serie_jahre"] is not None and lo <= r["serie_jahre"] <= hi], key=lambda r: -r["serie_jahre"])
        if not g: continue
        z = "".join(f'<tr><td class="fi" data-v="{esc(r["f"]["name"])}"><a href="/aktien-hub/{r["f"]["slug"]}/">{logo_span(r["f"]["sym"], r["f"]["name"], "../../")}<span class="nm">{esc(r["f"]["name"])}</span></a></td>'
                    f'<td class="n" data-v="{r["serie_jahre"]}"><strong>{r["serie_jahre"]}</strong></td>'
                    f'<td class="n" data-v="{r["rendite"] or ""}">{proz(r["rendite"]) if r["rendite"] else "–"}</td>'
                    f'<td class="n" data-v="{r["cagr5"] if r["cagr5"] is not None else ""}">{proz(r["cagr5"], vz=True) if r["cagr5"] is not None else "–"}</td></tr>'
                    for r in g)
        teile.append(f'<h2>{esc(titel)}</h2><div class="tablewrap"><table class="sortable ari-tab">{COLS4}<thead><tr><th class="fi">Aktie</th><th class="n" data-num="1">Jahre in Folge</th>'
                     f'<th class="n" data-num="1">Rendite</th><th class="n" data-num="1" title="Durchschnittliches jährliches Wachstum der Dividende je Aktie (Zinseszins) über bis zu fünf Jahre. Mindestens zwei Jahre mit Dividende nötig, sonst Strich.">Dividendenwachstum p. a.</th></tr></thead><tbody>{z}</tbody></table></div>')
    n_king = sum(1 for r in rs if (r["serie_jahre"] or 0) >= 50); n_ari = sum(1 for r in rs if 25 <= (r["serie_jahre"] or 0) < 50)
    ohne = sorted([r for r in rs if r["serie_jahre"] is not None and r["serie_jahre"] < 10], key=lambda r: -r["serie_jahre"])
    ohne_html = ""   # Werte ohne lange Erhöhungsserie gehören nicht auf die Aristokraten-Seite (13.12.2026)
    title = f"Dividend Kings und Dividendenaristokraten {jahr}: Liste mit Rendite"
    desc = "Dividend Kings und Dividendenaristokraten: US-Aktien mit 25 oder 50 Jahren Dividendenerhöhung in Folge, mit Rendite und Wachstum. Täglich aktualisiert."
    return f'''<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
<link rel="canonical" href="{BASE}dividende/aristokraten/">
<meta property="og:type" content="website">
<meta property="og:locale" content="de_DE">
<meta property="og:site_name" content="Dividenden-Rechner Aktien-Hub">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{BASE}dividende/aristokraten/">
<meta property="og:image" content="{BASE}assets/og-default.png">
<meta name="theme-color" content="#ffffff">
<link rel="stylesheet" href="../../assets/site.css">
{kopf_links}
</head>
<body>
{kopf}
<main class="wrap"><article>
<nav class="crumbs" aria-label="Brotkrumen"><a href="../../">Start</a> › <a href="/dividende/">Dividenden</a> › <span aria-current="page">Dividend Kings und Aristokraten</span></nav>
<h1>Dividend Kings und Dividendenaristokraten</h1>
<p class="lead">Wer seine Dividende über Jahrzehnte jedes Jahr erhöht, hat Rezessionen, Zinswenden und Krisen überstanden, ohne die Ausschüttung anzutasten. Unter den Werten, zu denen wir eigene Dividendenseiten führen, sind derzeit {n_king} Dividend Kings mit mindestens 50 Erhöhungen in Folge und {n_ari} weitere mit mindestens 25 Jahren.</p>
{TAB_CSS}<p class="ari-hint">Eine Auswahl der beliebtesten Dividendenwerte, keine vollständige Liste aller Dividendenaristokraten. Ein Klick auf eine Spalte sortiert die Tabelle.</p>
{"".join(teile)}
{ohne_html}
<p class="meta">Jahre in Folge: recherchiert aus Angaben der Unternehmen und von S&amp;P Dow Jones Indices, fortgeschrieben mit jeder neuen Erhöhung. Rendite: aktuelle reguläre Dividende aufs Jahr gerechnet (sonst die des letzten Geschäftsjahres), ohne Sonderdividenden, zum letzten Börsenkurs in Euro. Die Liste wächst mit jeder neuen Firmenseite. Stand: {datum(datetime.date.today().isoformat())}.</p>
<p>Offiziell sind Dividendenaristokraten Mitglieder des S&amp;P 500 Dividend Aristocrats Index. Dafür zählen neben den 25 Jahren auch Größe und Handelsvolumen. Was hinter den Begriffen steckt und worauf du achten solltest, erklärt der Beitrag <a href="../../grundlagen/dividendenaristokraten/">Dividendenaristokraten, Dividend Kings und Champions</a>.</p>
<p class="note"><strong>Hinweis:</strong> Diese Liste dient der allgemeinen Information und ist keine Anlageberatung. Eine lange Erhöhungsserie ist keine Garantie für künftige Dividenden.</p>
</article></main>
{fuss}
{SORT_JS}
</body>
</html>
''', title, desc


def sitemap_eindeutig(s):
    """Jede Adresse nur einmal (der erste Eintrag mit seinem Datum bleibt)."""
    kopf = s[:s.find("<url>")] if "<url>" in s else s
    gesehen, bloecke = set(), []
    for b in re.findall(r"<url>.*?</url>\n?", s, flags=re.S):
        m = re.search(r"<loc>([^<]*)</loc>", b)
        if not m or m.group(1) in gesehen:
            continue
        gesehen.add(m.group(1)); bloecke.append(b if b.endswith("\n") else b + "\n")
    return kopf + "".join(bloecke) + "</urlset>\n"


def sitemap_llms(eintraege, extra=()):
    f = os.path.join(ROOT, "sitemap.xml"); s = open(f, encoding="utf-8").read()
    s = re.sub(r"<url><loc>" + re.escape(BASE) + r"dividende/[^<]*</loc>.*?</url>\n?", "", s)
    heute = datetime.date.today().isoformat()
    # Nur Adressen anhängen, die noch nicht in der Sitemap stehen (sonst doppelte Einträge mit täglich neuem Datum)
    da = set(re.findall(r"<loc>([^<]+)</loc>", s))
    add = "".join(f"<url><loc>{BASE}{u}</loc><lastmod>{heute}</lastmod><priority>{'0.8' if u == 'dividende/' else '0.7'}</priority></url>\n" for u, _, _ in eintraege if BASE + u not in da)
    add += "".join(f"<url><loc>{BASE}{u}</loc><lastmod>{heute}</lastmod><priority>0.5</priority></url>\n" for u, _, _ in extra if BASE + u not in da)
    s = s.replace("</urlset>", add + "</urlset>")
    open(f, "w", encoding="utf-8").write(sitemap_eindeutig(s))
    f = os.path.join(ROOT, "llms.txt"); s = open(f, encoding="utf-8").read()
    s = re.sub(r"- \[[^\]]*\]\(" + re.escape(BASE) + r"dividende/[^)]*\)[^\n]*\n", "", s)
    add = "".join(f"- [{t}]({BASE}{u}): {d}\n" for u, t, d in eintraege)
    s = s.replace("\n## Hinweis", "\n" + add + "\n## Hinweis", 1) if "\n## Hinweis" in s else s.rstrip("\n") + "\n" + add
    s = re.sub(r"\n{4,}", "\n\n\n", s)
    open(f, "w", encoding="utf-8").write(s)


def weiterleitungen(rs):
    """Alte Google-Sites-Adressen der Firmen auf die neuen Dividendenseiten umbiegen."""
    p = os.path.join(ROOT, "tools", "umzug", "redirects-entwurf.csv")
    rows = list(csv.DictReader(open(p, encoding="utf-8")))
    felder = list(rows[0].keys())
    ziel = {a.lower(): f"/aktien-hub/{r['f']['slug']}/" for r in rs for a in r["f"].get("alt", [])}
    for row in rows:
        z = ziel.get(row["alter_pfad"].strip().rstrip("/").lower())
        if z:
            row["neuer_pfad"], row["status"] = z, "301 (Dividendenseite der Firma)"
    nl = "\r\n" if b"\r\n" in open(p, "rb").read(200) else "\n"
    w = csv.DictWriter(open(p, "w", encoding="utf-8", newline=""), fieldnames=felder, lineterminator=nl)
    w.writeheader(); w.writerows(rows)


WKN = {}
OG_MERK_PFAD = os.path.join(ROOT, "data", "dividende-og.json")   # welche ISIN/WKN im Vorschaubild steht
try:
    OG_MERK = json.load(open(OG_MERK_PFAD, encoding="utf-8"))
except Exception:
    OG_MERK = {}


def og_bild(r):
    """Vorschaubild fuer Open Graph (1200x630) je Firma: Logo, Name, ISIN/WKN, keine Tageswerte (aendert sich so nicht taeglich).
    Wird nur erzeugt, wenn es fehlt oder sich ISIN/WKN geaendert haben (Pillow noetig, sonst bleibt das Standardbild)."""
    f = r["f"]; ziel = os.path.join(ROOT, "dividende", f["slug"], "og.png")
    kennung = " · ".join(x for x in (f"ISIN {r['isin']}" if r.get("isin") else "", f"WKN {r['wkn']}" if r.get("wkn") else "", f"Kürzel {f['sym']}") if x)
    if os.path.exists(ziel) and OG_MERK.get(f["slug"]) == kennung:
        r["og_bild"] = True; return
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        r["og_bild"] = os.path.exists(ziel); return
    def font(size, bold=True):
        for ff in ("/usr/share/fonts/opentype/inter/Inter-Bold.otf" if bold else "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
            if os.path.exists(ff): return ImageFont.truetype(ff, size)
        return ImageFont.load_default()
    W, H, GR = 1200, 630, (47, 158, 91)
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 70], fill=GR); d.rectangle([0, H - 70, W, H], fill=GR)
    d.text((48, 35), "DIVIDENDE", font=font(30), fill="white", anchor="lm")
    d.text((W // 2, H - 35), "www.dividenden-rechner.de", font=font(28, False), fill="white", anchor="mm")
    k = f["sym"].lower()
    lp = next((x for x in (os.path.join(ROOT, "assets", "logos", k + ".png"), os.path.join(ROOT, "assets", "logos", "hub", f["sym"].upper() + ".png")) if os.path.exists(x)), None)
    x0 = 48
    if lp:
        try:
            lg = Image.open(lp).convert("RGBA"); lg.thumbnail((200, 200))
            im.paste(lg, (48 + (200 - lg.width) // 2, 140 + (200 - lg.height) // 2), lg); x0 = 290
        except Exception:
            pass
    name = f["name"]; fs = 76
    while fs > 40 and d.textlength(name, font=font(fs)) > W - x0 - 48: fs -= 4
    d.text((x0, 200), name, font=font(fs), fill=(20, 32, 43), anchor="lm")
    d.text((x0, 290), "Dividende, Rendite, Termine und Historie", font=font(34, False), fill=(93, 107, 120), anchor="lm")
    d.line([48, 400, W - 48, 400], fill=(223, 229, 234), width=2)
    d.text((48, 470), kennung, font=font(32, False), fill=(20, 32, 43), anchor="lm")
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    im.save(ziel, optimize=True)
    OG_MERK[f["slug"]] = kennung
    r["og_bild"] = True


def news_by_sym(mag):
    d = {}
    for m in mag:
        sy = re.sub(r"\.NE$", "", (m.get("sym") or "").upper())
        if sy: d.setdefault(sy, []).append(m)
    return d


def stub_schreiben(urls):
    """Alte Adresse dividende/<slug>/ leitet auf aktien-hub/<slug>/ um (Weiterleitung per Meta-Refresh, bis 301 eingerichtet ist)."""
    for u in urls:
        if not u.startswith("aktien-hub/"):
            continue
        neu = "/" + u
        alt = os.path.join(ROOT, "dividende", u[len("aktien-hub/"):], "index.html")
        os.makedirs(os.path.dirname(alt), exist_ok=True)
        open(alt, "w", encoding="utf-8").write(
            '<!doctype html><html lang="de"><head><meta charset="utf-8"><title>Weiterleitung</title>'
            f'<link rel="canonical" href="{BASE}{u}"><meta name="robots" content="noindex">'
            f'<meta http-equiv="refresh" content="0; url={neu}"></head>'
            f'<body><p><a href="{neu}">Weiter zur Aktienseite</a></p></body></html>')


def dividende_teile(r, name, usd_je_eur):
    """Nächste Dividende, Historie und Rechner für eine Firmenseite (gleicher Aufbau wie auf den handkuratierten Seiten)."""
    f = r["f"]
    t = r["termin"]
    w = r.get("wae", "USD")
    fx = usd_je_eur if w == "USD" else r.get("fx_wae", 1.0)   # Rechner: Dividende in Euro je Aktie = Betrag / fx
    if t:
        termin_html = ('<div class="tablewrap"><table><thead><tr><th>Beschlossen am</th><th class="n">Betrag</th><th>Ex-Tag</th><th>Zahltag</th></tr></thead><tbody>'
                       f'<tr><td>{datum(t["meldung"]) if t.get("meldung") else "–"}</td><td class="n">{betrag(t["betrag"])} USD</td>'
                       f'<td>{datum(t["ex_tag"]) if t.get("ex_tag") else "–"}</td><td>{datum(t["zahltag"]) if t.get("zahltag") else "–"}</td></tr></tbody></table></div>'
                       '<p class="meta">Wer die Aktie spätestens am Handelstag vor dem Ex-Tag kauft, erhält die Dividende. In den USA sind Ex-Tag und Stichtag seit Mai 2024 identisch.</p>')
    else:
        termin_html = (f'<p>{esc(name)} hat noch keine nächste Dividende mit Ex-Tag und Zahltag beschlossen. Sobald das Unternehmen sie veröffentlicht, steht sie hier.</p>')
    hist_zeilen = []
    for i in range(len(r["dps"]) - 1, -1, -1):
        d, v = r["dps"][i]
        vor = r["dps"][i - 1][1] if i > 0 else None
        hist_zeilen.append(f'<tr><td>{esc(gj_label(d))}</td><td class="n">{betrag(v)}</td>'
                           f'<td class="n">{proz(v / vor - 1, vz=True) if vor else "–"}</td></tr>')
    hist = "".join(hist_zeilen)
    rechner = f'''<h2>Was bringt die {esc(name)}-Aktie im Jahr?</h2>
<div class="calc" id="divcalc" data-dps="{r['dps_basis']}" data-fx="{fx}" data-kurs="{r['kurs_eur'] or ''}" data-steuer="{STEUER_US}">
<div class="grid"><div><label for="anz">Anzahl Aktien</label><input id="anz" type="number" min="0" step="1" value="100" inputmode="numeric"></div>
<div><label for="betr">oder Anlagebetrag in Euro <span class="hint">(zum letzten Kurs)</span></label><input id="betr" type="number" min="0" step="100" inputmode="decimal" placeholder="z. B. 5000"></div></div>
<div class="tablewrap"><table><tbody>
<tr><td>Dividende brutto pro Jahr</td><td class="n"><strong id="r-brutto">–</strong></td></tr>
<tr><td>nach Steuern (ca.)</td><td class="n"><strong id="r-netto">–</strong></td></tr>
<tr><td>pro {RATE.get(f["rhythmus"], "Zahlung")} (brutto)</td><td class="n"><strong id="r-rate">–</strong></td></tr>
</tbody></table></div>
<p class="meta">Grundlage: {"aktuelle reguläre Dividende aufs Jahr gerechnet" if r["dps_jahr"] else "Dividende des Geschäftsjahres " + r["gj_letzt"]} ({de(r['dps_basis'], 2)} {w} je Aktie).</p>
</div>
<script>(function(){{var c=document.getElementById("divcalc");if(!c)return;var dps=+c.dataset.dps,fx=+c.dataset.fx,k=+c.dataset.kurs,st=+c.dataset.steuer,per={f["rhythmus"]};
var a=document.getElementById("anz"),b=document.getElementById("betr");function e(x){{return x.toLocaleString("de-DE",{{minimumFractionDigits:2,maximumFractionDigits:2}})+"\\u00a0€"}}
function r(){{var n=+a.value||0,g=n*dps/fx;document.getElementById("r-brutto").textContent=e(g);document.getElementById("r-netto").textContent=e(g*(1-st));document.getElementById("r-rate").textContent=e(g/per)}}
a.addEventListener("input",function(){{b.value="";r()}});b.addEventListener("input",function(){{if(k>0){{a.value=Math.floor((+b.value||0)/k)}}r()}});r()}})();</script>'''
    return (f'<h2>Nächste Dividende</h2>{termin_html}'
            f'<h2>Dividendenhistorie</h2><p>Dividende je Aktie in {WAEHR_NAME.get(w, w)} pro Geschäftsjahr, wie im Geschäftsbericht ausgewiesen.</p>'
            f'{balken(r["dps"], r["dez"])}'
            f'<div class="tablewrap"><table><thead><tr><th>Geschäftsjahr</th><th class="n">Dividende je Aktie ({w})</th><th class="n">Veränderung</th></tr></thead><tbody>{hist}</tbody></table></div>'
            f'{rechner}')


WAEHR_NAME = {"USD": "US-Dollar", "EUR": "Euro", "GBP": "Pfund", "SEK": "Schwedische Kronen", "DKK": "Dänische Kronen", "NOK": "Norwegische Kronen", "CHF": "Schweizer Franken", "HKD": "HK-Dollar", "CNY": "Renminbi", "SGD": "Singapur-Dollar", "JPY": "Yen", "KRW": "Won"}


def main():
    cfg = lade("data/dividendenseiten.json")["firmen"]
    secj = lade("data/sec/fundamentals.json"); sec = secj["firmen"]
    # Europa-Firmen (ESEF, Deutsche Börse) mit eigener Reihe ergänzen, wie auf den Firmenseiten
    try:
        import build_firma_ansicht as _bfa
        for _t, _f in _bfa.sec_gesamt()["firmen"].items():
            sec.setdefault(_t, _f)
    except Exception as _e:
        print("Europa-Daten nicht geladen:", _e)
    kurse = lade("data/kurse/xetra-letzter.json"); iz = lade("data/kurse/isin-zuordnung.json")
    usd_je_eur = lade("data/wechselkurse-ezb.json")["je_eur"]["USD"]
    try:
        WKN.update(lade("data/kurse/wkn.json").get("k", {}))
    except Exception:
        pass
    termine = lade("data/dividenden-termine.json").get("firmen", {})
    mag = sorted(lade("data/magazin.json").get("items", []), key=lambda m: m.get("date", ""), reverse=True)
    jahr = datetime.date.today().year
    kl1, k1, f1 = rahmen(2); kl0, k0, f0 = rahmen(1)
    rs, eintraege, hand = [], [], []
    gruppen = lade("data/dividende-peers.json")["gruppen"]
    FCF_HINWEIS.clear()
    FCF_HINWEIS.update({k: v["fcf_hinweis"] for k, v in lade("data/dividenden-korrekturen.json").get("firmen", {}).items() if isinstance(v, dict) and v.get("fcf_hinweis")})
    PEER_BLOCKS.clear()
    kz_werte = lade("data/kennzahlen.json").get("werte", {})
    recs = {}
    for f in cfg:
        r = kennzahlen(f, sec, kurse, iz, usd_je_eur, termine)
        if r:
            kz = kz_werte.get(f["sym"], {})
            r["kgv"] = kz.get("kgv")
            pr = kz.get("prognose") or {}
            r["kgv_fwd"] = pr.get("kgv_forward")
            r["eps_fwd_jahr"] = pr.get("eps_jahr")
            r["eps_fwd_art"] = pr.get("eps_art", "")
            r["wkn"] = f.get("wkn") or WKN.get(r.get("isin") or "")
            for feld in ("umsatz_wachstum", "gewinn_wachstum", "fcf_ausschuettung", "div_wachstum_5j", "div_wachstum_10j", "fcf_rendite", "zahlmonate", "zahlweise"):
                r[feld] = kz.get(feld)
            r["kz"] = kz
            og_bild(r)
            recs[f["sym"]] = r
    for g in gruppen:
        kgvs = sorted(recs[m]["kgv"] for m in g["members"] if m in recs and recs[m].get("kgv") is not None and recs[m]["kgv"] > 0)
        med = kgvs[len(kgvs) // 2] if len(kgvs) % 2 else (kgvs[len(kgvs) // 2 - 1] + kgvs[len(kgvs) // 2]) / 2 if kgvs else None
        for m in g["members"]:
            if m in recs:
                recs[m]["peer_kgv_median"] = med
                recs[m]["peer_gruppe"] = g["name"]
                recs[m]["peer_anzahl"] = len(kgvs)
    for f in cfg:
        PEER_BLOCKS[f["sym"]] = peer_block(f["sym"], recs, gruppen)
    for f in cfg:
        r = recs.get(f["sym"])
        if not r:
            print("übersprungen (keine Daten):", f["sym"]); continue
        h, t, d, u = *seite(r, kl1, k1, f1, mag, kurse.get("datum"), secj.get("stand", ""), usd_je_eur, jahr),
        # Dividendenteil wandert eine Ebene tiefer nach dividende/ (Firmenansicht kommt auf die Firmenseite)
        h_div = h.replace('href="../', 'href="../../').replace('src="../', 'src="../../').replace(BASE + u + '"', BASE + u + 'dividende/"')
        os.makedirs(os.path.join(ROOT, u, "dividende"), exist_ok=True)
        open(os.path.join(ROOT, u, "dividende", "index.html"), "w", encoding="utf-8").write(h_div)
        rs.append(r); eintraege.append((u + "dividende/", t, d))
        hand.append((r, u, t, d))
    h, t, d = uebersicht(rs, kl0, k0, f0, jahr)
    open(os.path.join(ROOT, "dividende", "index.html"), "w", encoding="utf-8").write(h)
    eintraege.insert(0, ("dividende/", t, d))
    h, t, d = aristokraten(rs, kl1, k1, f1, jahr)
    os.makedirs(os.path.join(ROOT, "dividende", "aristokraten"), exist_ok=True)
    open(os.path.join(ROOT, "dividende", "aristokraten", "index.html"), "w", encoding="utf-8").write(h)
    eintraege.insert(1, ("dividende/aristokraten/", t, d))
    import build_firmenseiten
    import build_firma_ansicht
    for r, u, t, d in hand:
        f = r["f"]; name = f["name"]; sym = f["sym"]
        titel = f"{name} Aktie: Kennzahlen, Charts und Bewertung | Aktien-Hub"
        beschr = f"{name}: Steckbrief, Bewertung und Diagramme aus den Geschäftsberichten und Börsenkursen. Dividendenprofil mit Terminen und Historie."
        view = build_firma_ansicht.ansicht_html(sym, datetime.date.today().isoformat(), 2)
        h1 = f'<div class="titlerow" style="gap:12px">{logo_span(sym, name, "../../")}<h1>{esc(name)} Aktie</h1></div>'
        crumbs = f'<a href="../../">Start</a> › <a href="/aktien-hub/">Aktien-Hub</a> › <span aria-current="page">{esc(name)}</span>'
        body = (view
                + PEER_BLOCKS.get(sym, "") + '<p class="note"><strong>Hinweis:</strong> Diese Seite dient der allgemeinen Information und ist keine Anlageberatung.</p>')
        body += build_firmenseiten.fv_eintrag(f, u, sym, name)   # Fair-Value-Rechner auch für handgepflegte Firmen
        seite_f = build_firmenseiten.seitenrahmen(titel, beschr, u, h1, crumbs, body, kl1, k1, f1, 2, "")
        open(os.path.join(ROOT, u, "index.html"), "w", encoding="utf-8").write(seite_f)
        eintraege.append((u, titel, beschr))
    build_firma_ansicht.schreiben([r["f"] for r, *_ in hand], os.path.join(ROOT, "data", "firma-ansicht"))
    neu = build_firmenseiten.bauen({r["f"]["sym"] for r in rs}, {r["f"]["slug"] for r in rs}, news_by_sym(mag), kl1, k1, f1, datetime.date.today().isoformat())
    # Auch die handkuratierten Seiten bekommen einen Eintrag für den Link aus dem Aktien-Hub
    zuordnung = json.load(open(os.path.join(ROOT, "data", "firmen-slugs.json"), encoding="utf-8"))
    for r in rs:
        zuordnung[r["f"]["sym"].upper()] = r["f"]["slug"]
    json.dump(zuordnung, open(os.path.join(ROOT, "data", "firmen-slugs.json"), "w", encoding="utf-8"), ensure_ascii=False, sort_keys=True)
    import build_schnellsuche
    build_schnellsuche.schreiben()   # Suchindex für den Schnellrechner auf der Startseite
    sitemap_llms(eintraege, neu)
    weiterleitungen(rs)
    stub_schreiben([u for u, _, _ in eintraege] + [u for u, _, _ in neu])
    json.dump(OG_MERK, open(OG_MERK_PFAD, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    print(f"{len(rs)} Dividendenseiten gebaut")
    import build_vergleich_index   # Aktienvergleich: Firmenliste, Peer-Gruppen, Logofarben immer aktuell
    build_vergleich_index.main()


_VGL = None
def knopfzeile(sym, mit_div):
    """Zwei gleich grosse Buttons auf der Firmenseite: Dividendenprofil und Aktie vergleichen (Link in den Aktien-Vergleich mit der Firma vorbelegt)."""
    global _VGL
    import urllib.parse
    if _VGL is None:
        try:
            _VGL = {x["sym"] for x in json.load(open(os.path.join(ROOT, "data", "vergleich-index.json"), encoding="utf-8"))["firmen"]}
        except Exception:
            _VGL = set()
    a = '<a class="btn alt" href="dividende/">Zum Dividendenprofil \u2192</a>' if mit_div else ""
    b = ('<a class="btn alt" href="../vergleich/?s=%s">Aktie vergleichen \u2192</a>' % urllib.parse.quote(sym, safe=".-")) if sym in _VGL else ""
    if not (a or b): return ""
    return '<p class="btnrow">%s%s</p>' % (a, b)


if __name__ == "__main__":
    main()

