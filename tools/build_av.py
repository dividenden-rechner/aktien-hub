#!/usr/bin/env python3
"""Baut den Anbietervergleich in altersvorsorgedepot/index.html aus data/av-anbieter.json (Schema 2).

Datenmodell: Anbieter -> Depotmodell (produkte) -> Kostenbestandteil (bestandteile) mit Zeitraum/Bedingung -> Quelle.
Der Block steht zwischen <!--av-start--> und <!--av-end--> oberhalb des Rechners. Ein älterer, von Hand eingefügter Block
(section#anbieter-bereich außerhalb der Markierung) wird dabei entfernt, damit es keine zwei Datenstände auf der Seite gibt.
Die Kostenlogik (av_kosten_am) entspricht avKostenAm in assets/rechner.js; tests/av.test.js prüft, dass beide gleich rechnen.
"""
import html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "altersvorsorgedepot", "index.html")
DATA = os.path.join(ROOT, "data", "av-anbieter.json")
esc = html.escape
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_av_etf as etf  # noqa: E402  ETF-Daten und Abschnitt "Welche ETFs gibt es"

ART = {"standard": "Standarddepot", "gesteuert": "Gesteuert", "frei": "Frei", "beratung": "Mit Beratung", "garantie": "Garantieprodukt"}
PCT_ARTEN = {"fund_ter", "service_fee", "management_fee", "total_cost", "custody_fee"}


def av_monat(eroeffnung, t):
    y0, m0 = (int(x) for x in eroeffnung.split("-")[:2])
    mm = (m0 - 1) + t
    ky, km = y0 + mm // 12, mm % 12 + 1
    return {"jahr": t // 12 + 1, "kalender": ky, "ym": f"{ky}-{km:02d}"}


def av_aktiv(b, z, eroeffnung):
    ym, e = z["ym"], eroeffnung[:7]
    if b.get("ab_kalender") and ym < b["ab_kalender"][:7]:
        return False
    if b.get("bis_kalender") and ym > b["bis_kalender"][:7]:
        return False
    if b.get("ab_vertragsjahr") and z["jahr"] < b["ab_vertragsjahr"]:
        return False
    if b.get("bis_vertragsjahr") and z["jahr"] > b["bis_vertragsjahr"]:
        return False
    if b.get("eroeffnung_ab") and e < b["eroeffnung_ab"][:7]:
        return False
    if b.get("eroeffnung_bis") and e > b["eroeffnung_bis"][:7]:
        return False
    return True


def av_kosten_am(p, t, bal=0.0, eroeffnung="2027-01", freiwillig=True):
    """Kosten in Prozent p. a. im Vertragsmonat t. Rückgabe dict mit offen/pct/eur/flags. Unbekanntes wird nie geschätzt."""
    bs = p.get("bestandteile") or []
    if not bs or p.get("konditionen") == "offen":
        return {"offen": True}
    z = av_monat(eroeffnung, t)
    ter, ter_offen, rest, eur, flags, erst = 0.0, False, 0.0, 0.0, {}, []
    for b in bs:
        if not av_aktiv(b, z, eroeffnung):
            continue
        if b["art"] == "ter_erstattung":
            if not b.get("freiwillig") or freiwillig:
                erst.append(b)
            continue
        if b.get("eur_jahr"):
            eur += b["eur_jahr"]
        if b["art"] not in PCT_ARTEN:
            continue
        if b.get("pct") is None:
            if b.get("eur_jahr"):
                continue
            if b["art"] == "fund_ter":
                ter_offen = True
                continue
            return {"offen": True}
        if b.get("ca"):
            flags["ca"] = True
        if b.get("obergrenze"):
            flags["max"] = True
        if b["art"] == "fund_ter":
            ter += b["pct"]
        else:
            rest += b["pct"]
    anteil = 0.0
    for b in erst:
        cap = b.get("max_volumen")
        a = cap / bal if cap and bal > cap else 1.0
        if b.get("freiwillig"):
            flags["freiwillig"] = True
        anteil = max(anteil, a)
    if ter_offen and anteil < 1:
        return {"offen": True}
    pct = (0.0 if ter_offen else ter * (1 - anteil)) + rest
    if anteil > 0 and ter * (1 - anteil) + rest == 0:
        flags.pop("max", None)
        flags.pop("ca", None)
    return {"offen": False, "pct": round(pct, 6), "eur": eur, "flags": flags}


def kennzahlen(p):
    a, b = av_kosten_am(p, 0), av_kosten_am(p, 9 * 12)
    return (None if a["offen"] else a["pct"], a.get("flags", {}), None if b["offen"] else b["pct"], b.get("flags", {}), 0 if a["offen"] else a["eur"])


def fig(v, fl=None):
    if v is None:
        return "noch offen"
    fl = fl or {}
    pre = "max. " if fl.get("max") else "ca. " if fl.get("ca") else ""
    return pre + f"{v:.2f}".replace(".", ",") + " %" + ("*" if fl.get("freiwillig") else "")


def dmy(s):
    return f"{s[8:10]}.{s[5:7]}.{s[:4]}" if s else ""


def logo(name, domain):
    """Logo-Kachel: Anfangsbuchstabe, darüber das Logo, sobald es geladen ist."""
    img = (f'<img src="https://t1.gstatic.com/faviconV2?client=SOCIAL&amp;type=FAVICON&amp;fallback_opts=TYPE,SIZE,URL&amp;url=https://{esc(domain)}&amp;size=64" '
           'alt="" loading="lazy" onload="this.style.opacity=1" onerror="this.remove()">') if domain else ""
    return f'<span class="av-lg" aria-hidden="true">{esc(name[0])}{img}</span>'


def als_kapitel(name):
    t = baustein(name)
    sec = re.match(r'<section[^>]*id="([^"]+)"[^>]*>', t)
    kid = sec.group(1) if sec else re.search(r'<h2 id="([^"]+)"', t).group(1)
    if sec:
        t = re.sub(r"\s*</section>\s*$", "", t[sec.end():])
    h = re.search(r"<h2[^>]*>(.*?)</h2>", t, flags=re.S)
    return f'<details class="av-kap" id="{kid}"><summary><h2>{h.group(1)}</h2></summary><div>{t[:h.start()]}{t[h.end():]}</div></details>'


def rechts_text(D):
    q = D["quellen"]
    a = lambda k, t: f'<a href="{esc(q[k]["url"])}" target="_blank" rel="noopener nofollow">{esc(t)}</a>'
    acc = lambda t, x: f'<details class="av-acc"><summary>{t}</summary><div>{x}</div></details>'
    return "\n".join([
        acc("Altersvorsorgedepot 2027 Förderung: Zulagen und Beiträge",f"""<p>Neue Verträge gibt es ab dem 1. Januar 2027, jeder braucht ein Zertifikat des Bundeszentralamts für Steuern. Grundlage ist das Altersvorsorgereformgesetz, verkündet am 29. Mai 2026 ({a("bgbl", "BGBl. 2026 I Nr. 156")}).</p>
<p>Auf die ersten 360 Euro Eigenbeitrag im Jahr legt der Staat 50 Prozent drauf, auf alles darüber bis 1.800 Euro noch 25 Prozent, zusammen höchstens 540 Euro. Für jedes Kind kommen bis zu 300 Euro dazu, wer zu Beginn des Jahres jünger als 25 ist, bekommt einmalig 200 Euro extra. Voraussetzung sind mindestens 120 Euro Eigenbeitrag im Jahr. Einzahlen kannst du bis zu 6.840 Euro, gefördert und als Sonderausgabe absetzbar sind 1.800 Euro plus Zulagen, und das für höchstens zwei Verträge.</p>"""),
        acc("Kosten, Standarddepot und Anbieterwechsel", """<p>Im Standarddepot dürfen die Effektivkosten höchstens 1,0 Prozent im Jahr betragen. Für frei gestaltete Depots und Garantieprodukte gibt es keinen Deckel.</p>
<p>Das Standarddepot besteht aus zwei Fonds: einem sicheren der Risikoklasse 1 oder 2 und einem chancenreicheren der Klassen 3 bis 5. Fünf Jahre vor der Auszahlung liegen höchstens 50 Prozent im chancenreicheren Fonds, zwei Jahre vorher höchstens 30 Prozent, wenn du nichts anderes verlangst.</p>
<p>Wer in den ersten fünf Jahren den Anbieter wechselt, zahlt dem alten höchstens 150 Euro, danach ist der Wechsel kostenlos. Der neue Anbieter darf einmalig bis zu 150 Euro berechnen.</p>"""),
        acc("Steuer und Auszahlung", """<p>In der Ansparphase fallen auf Erträge keine Steuern an, versteuert wird erst die Auszahlung mit deinem persönlichen Steuersatz. Ausgezahlt wird frühestens ab 65 und spätestens ab 70. Bis zu 30 Prozent kannst du zu Beginn auf einmal nehmen, den Rest als lebenslange Rente oder als Auszahlplan bis mindestens 85.</p>"""),
        acc("Riester und Frühstartrente", f"""<p>Riester-Verträge, die bis Ende 2026 abgeschlossen werden, laufen weiter, neue gibt es ab 2027 nicht mehr.</p>
<p>Für Kinder von 6 bis 18 Jahren kommt die Frühstartrente: 10 Euro im Monat vom Staat, angelegt in einem Standarddepot. Der Bundestag hat am 16. Oktober 2026 zugestimmt ({a("fsr-bt", "Bundestag")}), der Bundesrat am 20. November 2026 ({a("fsr-br", "Handelsblatt")}). Die Verkündung im Bundesgesetzblatt stand bei dieser Prüfung noch aus.</p>"""),
    ])


ERKL = os.path.join(ROOT, "data", "av-rechner-erklaerung.html")
RJS_V = "20261230a"
BASE = "https://dividenden-rechner.github.io/aktien-hub/"
BILD = "assets/share/altersvorsorgedepot-2027.jpg"  # Aufmacher und Teilen-Bild, 1200x675
BILD_ALT = "Familie hält sich bei Sonnenuntergang an den Händen, Silhouetten vor dem Meer"
BILD_CREDIT = ("Mike Scheid", "https://unsplash.com/@mscheid")
ICONS = os.path.join(ROOT, "data", "share-icons.json")
BAUST = os.path.join(ROOT, "tools", "av_bausteine")  # von Hand geschriebene Abschnitte, bei jedem Lauf eingefügt
BAUST_UNTEN = ["angebote.html", "zielgruppen.html", "immobilie.html", "vermietung.html", "weitere-fragen.html"]


def baustein(name):
    return open(os.path.join(BAUST, name), encoding="utf-8").read().strip()


def faq_ld(*teile):
    """FAQPage-Daten aus den <details>-Fragen der Bausteine (Frage = Summary, Antwort = Text ohne Tags)."""
    items = []
    for t in teile:
        for q, a in re.findall(r"<details[^>]*>\s*<summary>(.*?)</summary>(.*?)</details>", t, flags=re.S):
            antwort = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", a))).strip()
            items.append({"@type": "Question", "name": html.unescape(re.sub(r"<[^>]+>", "", q)).strip(),
                          "acceptedAnswer": {"@type": "Answer", "text": antwort}})
    return {"@type": "FAQPage", "mainEntity": items}


def sharebar(url, titel, text):
    """Teilen-Leiste wie in den Artikeln (ohne Instagram-Story)."""
    from urllib.parse import quote
    ic = json.load(open(ICONS, encoding="utf-8"))
    u, t = quote(url, safe=":/"), quote(titel)
    ziele = [("threads", f"https://www.threads.com/intent/post?text={t}%20{u}", "Auf Threads teilen"),
             ("x", f"https://twitter.com/intent/tweet?text={t}%0A%0A%23Altersvorsorgedepot%20%23Altersvorsorge&amp;url={u}", "Auf X teilen"),
             ("facebook", f"https://www.facebook.com/sharer/sharer.php?u={u}", "Auf Facebook teilen"),
             ("linkedin", f"https://www.linkedin.com/sharing/share-offsite/?url={u}", "Auf LinkedIn teilen"),
             ("whatsapp", f"https://wa.me/?text={t}%20{u}", "Per WhatsApp senden"),
             ("telegram", f"https://t.me/share/url?url={u}&amp;text={t}", "Per Telegram senden"),
             ("mail", f"mailto:?subject={t}&amp;body={quote(text)}%0A%0A{u}", "Per E-Mail senden")]
    a = "".join(f'<a class="sharebtn {k}" href="{h}" target="_blank" rel="noopener nofollow" title="{l}" aria-label="{l}">{ic[k]}</a>' for k, h, l in ziele)
    cp = f'<button type="button" class="sharebtn" id="av-cp" title="Link kopieren" aria-label="Link kopieren">{ic["copy"]}</button><span class="sharemsg" id="av-cpmsg" role="status"></span>'
    js = ('<script>(function(){var b=document.getElementById("av-cp"),m=document.getElementById("av-cpmsg");if(!b)return;b.addEventListener("click",function(){var u=location.href.split("#")[0];'
          'function ok(){if(m){m.textContent="Link kopiert";setTimeout(function(){m.textContent=""},2500)}}'
          'if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(u).then(ok,function(){prompt("Link kopieren:",u)});else prompt("Link kopieren:",u)})})();</script>')
    return f'<div class="sharebar" id="teilen" data-url="{esc(url)}"><span class="sharelab">Seite teilen</span>{a}{cp}</div>{js}'


def ohne_kommentar(t):
    return re.sub(r"^<!--.*?-->\n", "", t, flags=re.S).strip()


def umbau_ratgeber(page):
    """Ratgeber-Abschnitte (von build_seo.py) als Akkordeons. Läuft nach build_seo.py."""
    m = re.search(r'<section class="seo" id="ratgeber">\n(.*?)</section>', page, flags=re.S)
    if not m or 'data-acc="1"' in m.group(0):
        return page
    teile = re.split(r"<h2>(.*?)</h2>\n", m.group(1))
    out, links = [], ""
    for i in range(1, len(teile), 2):
        titel, inhalt = teile[i], teile[i + 1].strip()
        if titel.startswith("Passende"):
            links = f'<p class="av-links"><strong>Passend dazu:</strong> ' + " · ".join(re.findall(r"<a [^>]+>.*?</a>", inhalt)) + "</p>"
            continue
        if "faq-extra" in inhalt:
            titel = "Häufige Fragen"
        inhalt = re.sub(r"<ul>\n(.*?)</ul>", lambda u: re.sub(r"<li>(.*?)</li>", r"<p>\1</p>", u.group(1)), inhalt, flags=re.S)
        out.append(f'<details class="av-acc"><summary>{titel}</summary><div>{inhalt}</div></details>')
    neu = '<section class="seo" id="ratgeber" data-acc="1">\n<h2>Beispiele und Fragen</h2>\n' + "\n".join(out) + "\n" + links + "\n</section>"
    return page[:m.start()] + neu + page[m.end():]


def start_text(a):
    """Angekündigter Start als Text, z. B. "1. Januar 2027, geplant"."""
    st = a.get("start") or {}
    tag, zus = st.get("tag", ""), st.get("text", "")
    t = f"{int(tag[8:10])}. Januar 2027" if len(tag) == 10 else "Januar 2027" if tag else ""
    return ", ".join(x for x in [t, zus] if x)


def startliste(D, zeile_von):
    """Anbieter nach angekündigtem Starttag, mit Logo und Sprung zur Anbieterzeile."""
    gruppen = [("Ab 1. Januar 2027", lambda t: t == "2027-01-01"), ("Ab 4. oder 5. Januar", lambda t: len(t) == 10 and t > "2027-01-01"),
               ("Im Januar oder Anfang 2027, ohne genauen Tag", lambda t: len(t) == 7), ("Noch kein Termin", lambda t: not t)]
    out = []
    for n, (titel, passt) in enumerate(gruppen):
        g = sorted((a for a in D["anbieter"] if passt(a["start"]["tag"])), key=lambda a: a["name"].lower())
        if not g:
            continue
        li = []
        for a in g:
            tag, zus = a["start"]["tag"], a["start"]["text"]
            if n == 1:
                zus = ", ".join(x for x in [f"{int(tag[8:10])}. Januar", zus] if x)
            innen = f'{logo(a["name"], a.get("domain"))}<span class="av-wer"><b>{esc(a["name"].split(" (")[0])}</b>{"<small>" + esc(zus) + "</small>" if zus else ""}</span>'
            ziel = zeile_von.get(a["name"])
            li.append(f'<li><a href="#a-{ziel}">{innen}</a></li>' if ziel else f"<li><span>{innen}</span></li>")
        out.append(f'<details class="av-acc"{" open" if n == 0 else ""}><summary>{titel} ({len(g)})</summary><ul class="av-starts">{"".join(li)}</ul></details>')
    return "\n".join(out)


def etfs_zu(p, alle):
    """ETFs eines Depotmodells. Zuordnung über den Depottyp der ETF-Datei; ohne Angabe (Trade Republic) gelten sie für alle Modelle."""
    n = etf.norm(p["name"].split("(")[0])
    t = lambda e: etf.norm(e.get("depottyp"))
    treffer = [e for e in alle if t(e) == n] or [e for e in alle if n and t(e).startswith(n) and not (n == "standarddepot" and t(e).startswith("standarddepotfokus"))]
    if not treffer and p["art"] == "standard":
        treffer = [e for e in alle if "standard" in t(e)] or [e for e in alle if t(e) and (t(e) in n or n in t(e))]
    return treffer or [e for e in alle if not t(e)]


def zeile(a, p, i, kz, alle, Q, zeilen, liste):
    """Eine Zeile der Anbieterliste (details/summary) und ihr Eintrag für Finder und ETF-Suche."""
    ks, ksf, kd, kdf, eur = kz
    presse = p["pruefstatus"] != "primary_verified"
    rechner = i is not None and bool(p.get("im_rechner")) and not presse
    gesamt = any(b["art"] == "total_cost" for b in p["bestandteile"])
    frei = ks is None and kd is None
    lang = ("je nach Auswahl" if p["art"] in ("frei", "gesteuert") else "siehe Details") if frei else fig(kd, kdf)
    start = "" if frei else "zu Beginn " + fig(ks, ksf)
    unter = " · ".join(x for x in [p["name"], "nur Presse" if presse else ""] if x)
    hin = " ".join(x for x in [p.get("hinweis", ""), a.get("hinweis", "")] if x)
    es = etfs_zu(p, alle)
    li = "".join(f'<li>{esc(e["etf_name"])}<small>{esc(" · ".join(x for x in [e.get("isin"), e.get("wkn")] if x) or "ISIN nicht genannt")}</small></li>' for e in es[:4])
    if len(es) > 4:
        li += f'<li><small>und {len(es) - 4} weitere, siehe <a href="#etf-suche">ETF-Suche</a></small></li>'
    qs = "".join(f'<a href="{esc(Q[k]["url"])}" target="_blank" rel="noopener nofollow">{esc(Q[k]["titel"].split(":")[0])}{", " + dmy(Q[k]["datum"]) if Q[k].get("datum") else ""}</a>' for k in p["quellen"])
    deckel = "Gesetzlicher Deckel: 1,0 % Effektivkosten im Jahr." if p["art"] == "standard" else "Kein gesetzlicher Kostendeckel."
    art = "Gesamtquote des Anbieters, mit reinen ETF-Kosten nur bedingt vergleichbar. " if gesamt else ""
    akt = (f'<div class="av-akt"><button type="button" class="av-btn p" data-calc="{i}">Im Rechner ansehen</button>'
           f'<button type="button" class="av-btn" data-calc="{i}" data-als="b">Als Vergleich dazu</button></div>') if rechner else ""
    eurt = f"<small>+ {int(eur)} € im Jahr</small>" if eur else ""
    zeilen.append(
        f'<details class="av-row" id="a-{p["id"]}" data-n="{esc(a["name"] + " " + p["name"])}" data-art="{p["art"]}" data-dau="{"" if kd is None else kd}" data-sta="{"" if ks is None else ks}">'
        f'<summary>{logo(a["name"], a.get("domain"))}<span class="av-wer"><b>{esc(a["name"])}</b><small>{esc(unter)}</small></span>'
        f'<span class="av-art">{esc(ART.get(p["art"], p["art"]))}</span>'
        f'<span class="av-k s{" offen" if ks is None else ""}"><b>{"" if frei else fig(ks, ksf)}</b></span>'
        f'<span class="av-k l{" offen" if kd is None else ""}"><b>{lang}</b>{eurt}<small class="st">{start}</small></span></summary>'
        f'<div class="av-det"><dl><dt>Kosten</dt><dd>{esc(p["kosten_text"])}</dd><dt>Depot und Orders</dt><dd>{esc(p["depot_text"])}</dd>'
        f'<dt>Start</dt><dd>{esc(start_text(a))}</dd><dt>Anlage</dt><dd>{esc(p["auswahl_text"])}</dd>' + (f"<dt>ETFs</dt><dd><ul>{li}</ul></dd>" if li else "") + "</dl>"
        + (f'<p class="av-h">{esc(hin)}</p>' if hin else "") + akt +
        f'<p class="av-sub">{ART.get(p["art"])}. {deckel} {art}{"Zahlen aus Presse oder Marktübersicht, deshalb nicht im Rechner." if presse else ""}</p><p class="av-q">{qs}</p></div></details>')
    liste.append({"id": p["id"], "i": i if rechner else None, "n": a["name"], "p": p["name"], "d": a.get("domain", ""), "art": p["art"], "ks": ks, "kd": kd,
                  "kt": lang, "st": start, "tx": p["kosten_text"], "pr": not presse, "e": [etf.norm(e["etf_name"]) for e in es]})


def main():
    page = open(PAGE, encoding="utf-8").read()
    page = re.sub(re.escape(etf.START) + r".*?" + re.escape(etf.END) + r"\n?", "", page, flags=re.S)  # früher eigener Block, jetzt Teil von av
    D = json.load(open(DATA, encoding="utf-8"))
    Q = D["quellen"]
    flat, liste, zeilen = [], [], []
    etfs = {a["name"]: a.get("etfs") or [] for a in json.load(open(etf.DATA, encoding="utf-8"))["anbieter"]}
    gruppen = {"befristet": [], "freiwillig": [], "laufend": [], "offen": []}
    n_anb = len(D["anbieter"])
    ohne = {}  # Anbieter -> Modelle ohne veröffentlichte Konditionen (nicht in Tabelle und Rechner)
    for a in D["anbieter"]:
        for p in a["produkte"]:
            ks, ksf, kd, kdf, eur = kennzahlen(p)
            if p["konditionen"] == "offen":
                ohne.setdefault(a["name"], []).append(p["name"])
                continue
            hat_zahl = ks is not None or kd is not None
            zeile(a, p, len(flat) if hat_zahl else None, (ks, ksf, kd, kdf, eur), etfs.get(a["name"], []), Q, zeilen, liste)
            if not hat_zahl:  # Kosten hängen von der Auswahl ab: in der Liste, nicht im Rechner
                continue
            i = len(flat)
            flat.append({"i": i, "id": p["id"], "n": a["name"], "p": p["name"], "d": a.get("domain", ""), "art": p["art"], "pr": p["pruefstatus"],
                         "k": p["konditionen"], "r": bool(p.get("im_rechner")) and p["pruefstatus"] == "primary_verified",
                         "b": p["bestandteile"], "ks": ks, "kd": kd})
            if p["art"] in ("standard", "gesteuert") and p["pruefstatus"] == "primary_verified":
                label = f'{a["name"]} ({p["name"]})'
                if kd is None:
                    gruppen["offen"].append(label)
                elif kdf.get("freiwillig"):
                    gruppen["freiwillig"].append(label)
                elif ks is not None and ks < kd:
                    gruppen["befristet"].append(label)
                else:
                    gruppen["laufend"].append(label)
    n_prod = len(flat)
    n_anb_t = len({f["n"] for f in liste})
    ohne_txt = ", ".join(sorted((n for n in ohne if n not in {f["n"] for f in liste}), key=str.lower))
    n_ohne = sum(len(v) for v in ohne.values())
    n_bek = sum(1 for f in flat if f["kd"] is not None)
    aend = "".join(f'<li>{dmy(x["datum"])}: {esc(x["text"])}</li>' for x in D.get("aenderungen", [])[:8])
    nicht = "".join(f'<li><strong>{esc(x["name"])}:</strong> {esc(x["grund"])}</li>' for x in D.get("nicht_bestaetigt", []))
    bm = D.get("marktbenchmark", {})
    bmq = Q.get(bm.get("quelle", ""), {})
    art_opts = "".join(f'<option value="{k}">{v}</option>' for k, v in ART.items())
    stand = dmy(D["stand"])
    li_g = lambda t, k: f"<p><strong>{t}:</strong> {esc(', '.join(gruppen[k]))}.</p>" if gruppen[k] else ""
    n_zeilen = len(zeilen)
    kopf = f"""<h1 class="av-title">Altersvorsorgedepot Vergleich 2027: {n_anb_t} Anbieter und Rechner</h1>
<p class="av-teaser">Der Staat legt bis zu 540 Euro im Jahr dazu, für jedes Kind bis zu 300 Euro mehr. Was davon bis zur Rente bleibt, entscheiden die Kosten des Anbieters.</p>
<p class="av-stand" data-s="{stand}">Stand {stand}</p>
<figure class="av-cover"><img src="../{BILD}" alt="{esc(BILD_ALT)}" width="1200" height="675" fetchpriority="high"><figcaption>Foto: <a href="{BILD_CREDIT[1]}?utm_source=dividenden-rechner&amp;utm_medium=referral" rel="noopener nofollow" target="_blank">{esc(BILD_CREDIT[0])}</a> auf <a href="https://unsplash.com/?utm_source=dividenden-rechner&amp;utm_medium=referral" rel="noopener nofollow" target="_blank">Unsplash</a></figcaption></figure>
<nav class="av-nav" aria-label="Auf dieser Seite"><a href="#anbieter-bereich">Anbieter</a><a href="#start-status">Start</a><a href="#etf-suche">ETFs</a><a href="#finder">Welches passt?</a><a href="#t-altersvorsorgedepot">Rechner</a><a href="#gut-zu-wissen">Wissen</a></nav>
"""
    body = f"""<h2 id="anbieter">Altersvorsorgedepot 2027 Anbieter im Überblick</h2>
<p class="av-lead">Verglichen werden {n_zeilen} Depotmodelle von {n_anb_t} Anbietern. Die große Zahl zeigt die Kosten im zehnten Jahr, wenn Startrabatte meist vorbei sind. Tippe auf eine Zeile für Details, ETFs und Quellen.</p>
<div class="av-ctl"><label>Depotart<select id="av-f-art"><option value="">Alle</option>{art_opts}</select></label><label>Sortieren nach<select id="av-sort"><option value="dau">Kosten, Jahr 10</option><option value="sta">Kosten, Start</option><option value="n">A bis Z</option></select></label></div>
<p class="av-count" id="av-count" aria-live="polite"></p>
<div class="av-kopfz" aria-hidden="true"><span></span><span>Anbieter</span><span>Depotart</span><span>Zu Beginn</span><span>Im 10. Jahr</span><span></span></div>
<div class="av-list" id="avl">
{chr(10).join(zeilen)}
</div>
<button type="button" class="av-mehr" id="av-mehr" aria-expanded="false">Alle {n_zeilen} anzeigen</button>
<p class="av-sub">Laufende Kosten in Prozent pro Jahr bei Eröffnung im Januar 2027, ohne Ordergebühren und Spreads. „max.“ ist die Obergrenze, „ca.“ ein ungefährer Wert, * eine freiwillige Erstattung ohne Enddatum. Meist sind nur Fonds- und Servicekosten enthalten, deshalb ist die Sortierung keine Rangliste.</p>
<p class="av-sub">Noch ohne veröffentlichte Konditionen: {esc(ohne_txt)}.</p>
"""
    unten = f"""<section id="gut-zu-wissen" class="av-unten">
<h2>Gut zu wissen</h2>
{rechts_text(D)}
<details class="av-acc"><summary>So rechnet der Rechner</summary><div>{ohne_kommentar(open(ERKL, encoding="utf-8").read())}</div></details>
<details class="av-acc"><summary>Altersvorsorgedepot 2027 Kosten: Worauf es bei den Anbietern ankommt</summary><div>
{li_g("Erstattung zum Start, danach laufende Kosten", "befristet")}
{li_g("Erstattung ohne Enddatum, aber freiwillig und widerruflich", "freiwillig")}
{li_g("Laufende Kosten ohne Erstattung", "laufend")}
{li_g("Kosten noch nicht vollständig veröffentlicht", "offen")}
<p class="av-sub">{esc(bm.get("text", ""))} {f'<a href="{esc(bmq.get("url", ""))}" target="_blank" rel="noopener nofollow">Quelle</a>' if bmq else ""}</p></div></details>
<details class="av-acc"><summary>Geprüft, aber nicht bestätigt</summary><div><ul>{nicht}</ul></div></details>
<details class="av-acc"><summary>Änderungsprotokoll</summary><div><ul class="av-chg">{aend}</ul></div></details>
<p class="av-sub">Keine Anlageberatung. Angaben ohne Gewähr, die Konditionen können sich bis zum Start ändern. Maßgeblich sind die Vertragsunterlagen der Anbieter.</p>
</section>"""
    data = json.dumps(flat, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    ldat = json.dumps(liste, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    zv = {}
    for x in liste:
        zv.setdefault(x["n"], x["id"])
    start_sec = baustein("startstatus.html").replace("{{LISTE}}", startliste(D, zv)).replace("{{STAND}}", stand).replace('<section id="start-status">', '<section id="start-status" class="av-sec">', 1)
    block = ("<!--av-start-->\n" + '<script type="application/json" id="av-data">' + data + "</script>\n"
             + '<script type="application/json" id="av-liste">' + ldat + "</script>\n<style>\n" + baustein("seite.css") + "\n</style>\n"
             + kopf + '<section id="anbieter-bereich" class="av-sec">' + body + "</section>\n" + start_sec + "\n" + etf.block(json.load(open(etf.DATA, encoding="utf-8")))
             + "\n" + baustein("finder.html") + "\n<!--av-end-->")
    teilen = sharebar(BASE + "altersvorsorgedepot/", f"Altersvorsorgedepot Vergleich 2027: {n_anb_t} Anbieter und Rechner", "Kosten, ETFs, Zulagen und Eigenheimrente im Vergleich, mit Rechner.")
    unten = unten.replace("</section>", '<div class="av-kaps">' + "\n".join(als_kapitel(x) for x in BAUST_UNTEN) + "</div>\n" + teilen + "\n</section>", 1)
    block2 = "<!--av2-start-->\n" + unten + "\n<script>\n" + baustein("seite.js") + "\n</script>\n<!--av2-end-->"
    page = re.sub(r"<!--av-start-->.*?<!--av-end-->\n?", "", page, flags=re.S)
    m_old = re.search(r'<section id="anbieter-bereich">.*?</section>\s*(?=<!--calc-start-->)', page, flags=re.S)
    if m_old:
        page = page[:m_old.start()] + block + "\n" + page[m_old.end():]
    elif "<!--calc-start-->" in page:
        page = page.replace("<!--calc-start-->", block + "\n<!--calc-start-->", 1)
    else:
        raise SystemExit("Einfügestelle nicht gefunden")
    page = re.sub(r"<!--av2-start-->.*?<!--av2-end-->\n?", "", page, flags=re.S)
    page = page.replace("<!--calc-end-->\n", "<!--calc-end-->\n" + block2 + "\n", 1)
    page = re.sub(r"<!--calc-start-->.*?<!--calc-end-->", lambda _m: "<!--calc-start-->\n" + baustein("rechner.html") + "\n<!--calc-end-->", page, count=1, flags=re.S)
    # Cache-Busting für die Rechenlogik dieser Seite
    page = re.sub(r'src="\.\./assets/rechner\.js(?:\?v=[^"]*)?"', 'src="../assets/rechner.js?v=' + RJS_V + '"', page, count=1)
    page = umbau_ratgeber(page)
    assert page.count('id="anbieter-bereich"') == 1 and page.count('id="av-data"') == 1 and page.count('id="gut-zu-wissen"') == 1
    assert page.count("<h1") == 1, "genau eine h1"
    title = f"Altersvorsorgedepot Vergleich 2027: {n_anb_t} Anbieter und Rechner"
    desc = (f"Altersvorsorgedepot Vergleich: Kosten und Angebote von {n_anb_t} Anbietern, Zulagen für Eltern, Selbstständige und Beamte, Eigenheimrente. Mit Rechner.")
    page = re.sub(r"<title>.*?</title>", "<title>" + title + "</title>", page, count=1)
    page = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + desc, page, count=1)
    page = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + title, page, count=1)
    page = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda m: m.group(1) + desc, page, count=1)
    # Teilen-Bild (Open Graph, Twitter, strukturierte Daten)
    img = BASE + BILD
    page = re.sub(r'(<meta property="og:image" content=")[^"]*', lambda m: m.group(1) + img, page, count=1)
    page = re.sub(r'(<meta name="twitter:image" content=")[^"]*', lambda m: m.group(1) + img, page, count=1)
    page = re.sub(r'\n<meta property="og:image:alt" content="[^"]*">', "", page)
    page = page.replace('<meta property="og:image:height" content="675">', '<meta property="og:image:height" content="675">\n<meta property="og:image:alt" content="' + esc(BILD_ALT) + '">', 1)
    for k, v in (("twitter:title", title), ("twitter:description", desc)):
        page = re.sub(r'\n<meta name="' + k + '" content="[^"]*">', "", page)
        page = page.replace('<meta name="twitter:card" content="summary_large_image">', '<meta name="twitter:card" content="summary_large_image">\n<meta name="' + k + '" content="' + esc(v) + '">', 1)
    m = re.search(r'(<script type="application/ld\+json" id="seo-ld">)(.*?)(</script>)', page, flags=re.S)
    if m:
        ld = json.loads(m.group(2))
        for g in ld.get("@graph", []):
            if g.get("@type") == "WebApplication":
                g["image"] = {"@type": "ImageObject", "url": img, "width": 1200, "height": 675, "creditText": BILD_CREDIT[0] + " / Unsplash"}
                g["name"] = title
        graf = [g for g in ld.get("@graph", []) if g.get("@type") != "FAQPage"]
        graf.append(faq_ld(*[baustein(x) for x in BAUST_UNTEN if x != "startstatus.html"]))
        ld["@graph"] = graf
        page = page[:m.start()] + m.group(1) + json.dumps(ld, ensure_ascii=False) + m.group(3) + page[m.end():]
    open(PAGE, "w", encoding="utf-8").write(page)
    print("ok", n_anb_t, "Anbieter,", n_prod, "Depotmodelle in der Tabelle,", n_ohne, "ohne Konditionen ausgeblendet,", n_bek, "mit bekannten Kosten im 10. Jahr,", n_zeilen, "Zeilen in der Liste")


if __name__ == "__main__":
    main()
