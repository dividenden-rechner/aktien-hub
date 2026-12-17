#!/usr/bin/env python3
"""Ausbau jeder Kurzmeldung zu einem vollstaendigen Artikel (Regel seit 15.12.2026).

Jede Meldung bekommt zusaetzlich zur Nachricht:
  1. einen Kontext-Abschnitt: warum das genau fuer dieses Unternehmen wichtig ist (unternehmensspezifisch),
  2. passende Kennzahlen aus dem Aktien-Hub (Tabelle, Auswahl nach Thema der Meldung),
  3. den Monatschart aus den eigenen Kursdaten, mit Hinweis auf groessere Kursausschlaege und fruehere Meldungen dazu,
  4. Links auf fruehere Meldungen zur Firma und verwandte Themen,
  5. eine kurze eigene Einordnung.
Ein Artikel hat mindestens 300 Woerter Fliesstext. Wird das nicht erreicht, bleibt er Entwurf und geht nicht online.

Benutzt von tools/kurzmeldungen.py und tools/sec_schnell.py:  ausbauen(c, text, out, bg) -> (body_markdown, extra_kopf, ok)
"""
import os, re, json, subprocess, datetime as dt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIN_WOERTER = 300

AUSBAU_SCHEMA = {
    "type": "OBJECT",
    "required": ["kontext_titel", "kontext_markdown", "einordnung_markdown"],
    "properties": {
        "kontext_titel": {"type": "STRING", "description": "Konkrete Zwischenueberschrift (3 bis 8 Woerter) zur Lage genau dieses Unternehmens, nicht 'Hintergrund' oder 'Kontext'"},
        "kontext_markdown": {"type": "STRING", "description": "Zwei Absaetze, zusammen 160 bis 240 Woerter: warum diese Nachricht fuer genau dieses Unternehmen wichtig ist"},
        "kennzahlen_markdown": {"type": "STRING", "description": "Zwei bis drei Saetze, 40 bis 80 Woerter, die die Kennzahlen aus dem AKTIEN-HUB auf die Nachricht beziehen; leer, wenn keine Kennzahlen da sind"},
        "kurs_markdown": {"type": "STRING", "description": "Ein bis drei Saetze zum Kursverlauf des letzten Monats aus KURSMONAT; leer, wenn keine Kursdaten da sind"},
        "einordnung_markdown": {"type": "STRING", "description": "Kurze eigene Einordnung der Redaktion, drei bis vier Saetze, 50 bis 90 Woerter"},
    },
}

AUSBAU_PROMPT = """Du baust eine Kurzmeldung fuer ein deutsches Finanzportal fuer Privatanleger (Schwerpunkt Dividenden) zu einem vollstaendigen Artikel aus.
Schreibe korrektes Deutsch mit Umlauten und Eszett (ä, ö, ü, ß). Umschreibungen wie ae, oe, ue oder ss fuer ß sind verboten.
Die eigentliche Nachricht (MELDUNG) ist schon geschrieben. Du schreibst die weiteren Teile. Schreibe wie ein ruhiger, analytischer Wirtschaftsredakteur.

1. kontext_titel und kontext_markdown: Warum ist diese Nachricht fuer GENAU DIESES Unternehmen wichtig? Immer unternehmensspezifisch, nie allgemein.
   Beziehe dich auf die Lage der Firma: Geschaeftsmodell, wichtigste Sparten, aktuelle Themen (Strategie, Fuehrung, Rechtsstreit, Regulierung, Patente,
   Uebernahmen), Entwicklung der letzten Quartale und Jahre, Wettbewerber, Finanzlage. Bei einer Personalie: was die Person mitbringt und welche Aufgabe
   in diesem Unternehmen gerade ansteht. Bei einem Vorfall oder Rechtsthema: welches Geschaeft betroffen ist und welche Folgen moeglich sind.
2. kennzahlen_markdown: Beziehe die Kennzahlen aus dem AKTIEN-HUB auf die Nachricht (zum Beispiel: kann sich die Firma den Rueckkauf aus dem freien
   Cashflow leisten, wie hoch sind die Schulden vor einer Uebernahme, wie deckt der freie Cashflow die Dividende). Nur Werte aus AKTIEN-HUB.
3. kurs_markdown: Beschreibe den Kursverlauf aus KURSMONAT in Worten (gestiegen, gefallen, seitwaerts). Nenne groessere Kursausschlaege nur, wenn sie in
   KURSMONAT stehen, und verbinde sie nur dann mit einer frueheren Meldung, wenn KURSMONAT diese Meldung am selben oder vorherigen Tag nennt. Sonst nichts deuten.
4. einordnung_markdown: Kurze eigene Einordnung der Redaktion: was die Nachricht fuer Anleger bedeutet, was dafuer spricht, was offen oder riskant bleibt.
   Keine Kaufempfehlung, kein Kursziel, keine Prognose.
Wo es passt, verlinke im Text auf FRUEHERE MELDUNGEN, und zwar nur mit genau den dort angegebenen Links im Format [Linktext](/news/slug/).

Regeln:
- Nutze nur Fakten aus MELDUNG, PRESSEMITTEILUNG, HINTERGRUND, AKTIEN-HUB und KURSMONAT. Nichts erfinden. Zahlen aus dem HINTERGRUND mit Jahr oder Quartal.
- Beschreibe die Lage vor allem in Worten, nicht in jedem Satz eine Prozentzahl.
- Nenne keine Datenanbieter, Websites oder Boersenplaetze als Quelle, und schreibe nicht staendig 'laut ...'. Kurse heissen 'Kursdaten (aggregiert)'.
- Verboten sind Satzkonstruktionen nach dem Muster 'nicht X, sondern Y' oder 'Das liegt nicht an X, sondern an Y'.
- Keine Fuellsaetze, die auf Ungeprueftes verweisen, und nie schreiben, was eine Quelle nicht enthaelt oder was nicht vorliegt.
- Laender immer mit Artikel ('aus den USA', 'aus der Schweiz').
- Deutsche Zahlenschreibweise (Dezimalkomma), Betraege ab 1.000 Millionen in Milliarden. Keine Aufzaehlungszeichen, keine Zwischenueberschriften im Text.
- Wiederhole nicht, was in der MELDUNG schon steht."""

AUSBAU_PHARMA = """
DIES IST EINE STUDIEN- ODER ZULASSUNGSMELDUNG. kontext_markdown beantwortet dann in eigenen Worten: Wo steht der Wirkstoff in der Pipeline und
was kommt als Naechstes (Phase, Teilnehmerzahl, weitere Studien)? Wie gross ist der Markt, wer sind die Konkurrenten? Wie wichtig ist das Mittel fuer
das Unternehmen (zum Beispiel als Ersatz fuer Umsaetze mit auslaufendem Patentschutz)? Zahlen zu Markt und Spitzenumsatz nur aus dem HINTERGRUND."""

# Kennzahlen je Thema: (Schluessel in kz, Bezeichnung, Format)
_KZ = {
    "rendite": ("Dividendenrendite", "%"), "dividende": ("Dividende je Aktie (Jahr)", "w"), "fcf_ausschuettung": ("Ausschüttung / freier Cashflow", "%"),
    "div_wachstum_5j": ("Dividendenwachstum pro Jahr (5 Jahre)", "%"), "umsatz_wachstum": ("Umsatzwachstum (letztes Jahr)", "%"),
    "umsatz_wachstum_5j": ("Umsatzwachstum pro Jahr (5 Jahre)", "%"), "gewinn_wachstum": ("Gewinnwachstum je Aktie pro Jahr (5 Jahre)", "%"),
    "nettomarge": ("Nettomarge", "%"), "kgv": ("KGV", "x"), "fcf_rendite": ("Rendite des freien Cashflows", "%"),
    "fcf_usd": ("Freier Cashflow", "geld"), "nettoschulden_usd": ("Nettoschulden", "geld"), "boersenwert_usd": ("Börsenwert", "geld"),
    "umsatz_usd": ("Umsatz", "geld"), "schulden_ek": ("Schulden / Eigenkapital", "x"), "roe": ("Eigenkapitalrendite", "%"),
}
_THEMA = {
    "Dividende": ["dividende", "rendite", "fcf_ausschuettung", "div_wachstum_5j", "fcf_rendite"],
    "zahlen": ["umsatz_usd", "umsatz_wachstum", "umsatz_wachstum_5j", "nettomarge", "kgv", "fcf_rendite"],
    "Aktienrückkauf": ["fcf_usd", "boersenwert_usd", "fcf_rendite", "fcf_ausschuettung", "nettoschulden_usd"],
    "Übernahme": ["boersenwert_usd", "nettoschulden_usd", "fcf_usd", "schulden_ek", "kgv"],
    "Studien & Zulassungen": ["umsatz_usd", "umsatz_wachstum_5j", "nettomarge", "kgv", "rendite"],
    "_": ["boersenwert_usd", "umsatz_usd", "nettomarge", "kgv", "rendite", "fcf_ausschuettung"],
}
_ZAHLEN = {"Quartalszahlen", "Zahlen", "Jahresbericht", "Halbjahreszahlen", "Ausblick"}


def de(v, n=1):
    return f"{v:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def geld(v, w="USD"):
    w = {"USD": "Dollar", "EUR": "Euro"}.get(w, w)
    return f"{de(v / 1e9, 1)} Mrd. {w}" if abs(v) >= 1e9 else f"{de(v / 1e6, 0)} Mio. {w}"


def _json(p, default=None):
    try:
        return json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
    except Exception:
        return default


def hub_seite(sym):
    """Pfad der Aktien-Hub-Seite oder Dividendenseite der Firma (relativ zur Website), sonst ''."""
    for datei in ("data/dividendenseiten.json", "data/firmenseiten.json"):
        for f in (_json(datei, {}) or {}).get("firmen", []):
            if f.get("sym") == sym:
                if os.path.isdir(os.path.join(ROOT, "aktien-hub", f["slug"])):
                    return f"aktien-hub/{f['slug']}/"
                if os.path.isdir(os.path.join(ROOT, "dividende", f["slug"])):
                    return f"dividende/{f['slug']}/"
    return ""


def kennzahlen(sym, category):
    """Liste (Bezeichnung, Wert-Text, Rohwert) passender Kennzahlen aus data/firma-ansicht/<sym>.json."""
    d = _json(f"data/firma-ansicht/{sym}.json") or {}
    kz = d.get("kz") or {}
    if not kz:
        return []
    thema = "zahlen" if category in _ZAHLEN else category
    out = []
    for k in _THEMA.get(thema, _THEMA["_"]):
        v = kz.get(k)
        if v is None or v == "":
            continue
        name, f = _KZ[k]
        if f == "%":
            t = f"{de(v)} %"
        elif f == "x":
            t = de(v, 1) + ("" if k == "kgv" else "×")
        elif f == "w":
            t = f"{de(v, 2)} {({'USD': 'Dollar', 'EUR': 'Euro'}).get(kz.get('waehrung', 'USD'), kz.get('waehrung', ''))}"
        else:
            t = geld(v)
        out.append((name, t, v))
    if kz.get("rendite") and not any(n.startswith("Dividendenrendite") for n, _, _ in out) and len(out) < 6:
        out.append(("Dividendenrendite", f"{de(kz['rendite'])} %", kz["rendite"]))
    return out[:6]


def kurse(sym, tage=31):
    d = _json(f"data/firma-kurse/{sym}.json") or {}
    rows = [(dt.date.fromisoformat(t), float(v)) for t, v in d.get("kurse", []) if v]
    if len(rows) < 8:
        return []
    ende = rows[-1][0]
    return [r for r in rows if r[0] >= ende - dt.timedelta(days=tage)]


def fruehere(sym, ohne_slug="", tage=90, n=5):
    """Fruehere Meldungen zur Firma: Liste (datum, titel, slug), neueste zuerst."""
    import artikel as A
    out = []
    grenze = dt.datetime.now() - dt.timedelta(days=tage)
    for f in A.all_md():
        try:
            t = open(f, encoding="utf-8").read(2500)
        except Exception:
            continue
        if not re.search(rf"^logo_symbol:\s*\"?{re.escape(sym)}\"?\s*$", t, re.M) or re.search(r"^draft:\s*true", t, re.M):
            continue
        md = re.search(r"^date:\s*(\d{4}-\d{2}-\d{2} \d{2}:\d{2})", t, re.M)
        mt = re.search(r"^title:\s*\"?(.+?)\"?\s*$", t, re.M)
        slug = A.slug_of(f)
        if not (md and mt) or slug == ohne_slug:
            continue
        d = dt.datetime.strptime(md.group(1), "%Y-%m-%d %H:%M")
        if d >= grenze:
            out.append((d, mt.group(1).replace('\\"', '"'), slug))
    out.sort(reverse=True)
    return out[:n]


def kursmonat(sym, frueher):
    """Text fuer das Modell: Monatsverlauf und groessere Tagesausschlaege (ab 3 %) mit Meldungen am selben oder vorherigen Tag."""
    rows = kurse(sym)
    if not rows:
        return "", []
    chg = (rows[-1][1] / rows[0][1] - 1) * 100
    zeilen = [f"Schlusskurs {rows[0][0]:%d.%m.}: {de(rows[0][1], 2)} Euro, Schlusskurs {rows[-1][0]:%d.%m.}: {de(rows[-1][1], 2)} Euro, Veraenderung im Monat {de(chg)} %."]
    hoch = max(rows, key=lambda r: r[1]); tief = min(rows, key=lambda r: r[1])
    zeilen.append(f"Hoch im Monat {de(hoch[1], 2)} Euro am {hoch[0]:%d.%m.}, Tief {de(tief[1], 2)} Euro am {tief[0]:%d.%m.}")
    for (d0, v0), (d1, v1) in zip(rows, rows[1:]):
        p = (v1 / v0 - 1) * 100
        if abs(p) >= 3:
            m = [f"[{ti}](/news/{sl}/)" for (dd, ti, sl) in frueher if d0 <= dd.date() <= d1]
            zeilen.append(f"Tagesausschlag am {d1:%d.%m.}: {'+' if p > 0 else ''}{de(p)} %" + (f"; Meldung dazu: {'; '.join(m)}" if m else "; keine eigene Meldung dazu"))
    return "\n".join(zeilen), rows


def chart(sym, name, slug):
    """Monatschart im Stil des Aktien-Hub nach assets/magazin/<slug>-monat.png; liefert den Pfad oder ''."""
    rel = f"assets/magazin/{slug}-monat.png"
    r = subprocess.run(["python3", "tools/story_monatschart.py", sym, rel, "--name", name], cwd=ROOT, capture_output=True, text=True)
    return rel if r.returncode == 0 and os.path.exists(os.path.join(ROOT, rel)) else ""


def woerter(md):
    """Woerter im Fliesstext (ohne Tabellen, Bilder, Linkziele, Kommentare und Ueberschriften)."""
    t = re.sub(r"<!--.*?-->", " ", md, flags=re.S)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)
    t = re.sub(r"\]\([^)]*\)", "]", t)
    t = "\n".join(l for l in t.split("\n") if not l.lstrip().startswith(("|", "#", "*Daten", "*Kursdaten")))
    return len(re.findall(r"[A-Za-zÄÖÜäöüß0-9]+", t))


def ausbauen(c, text, out, bg, generate, ground_srcs=None, strip=None):
    """Baut den Artikel. generate(prompt, schema) ruft das Modell. strip(md, quelle) entfernt unbelegte Zahlen.
    Liefert (body_markdown, extra_kopf_zeilen, ok); ok=False, wenn weniger als MIN_WOERTER Woerter."""
    sym, name = c["sym"], re.sub(r",? (Inc|Corp|Corporation|plc|p\.l\.c\.|N\.V\.|S\.A\.|AG|SE)\.?$", "", c.get("name") or c["sym"])
    slug = out.get("_slug") or ""
    cat = out.get("category", "")
    frueher = fruehere(sym, slug)
    kz = kennzahlen(sym, cat)
    km, rows = kursmonat(sym, frueher)
    seite = hub_seite(sym)
    hub_txt = "\n".join(f"{n}: {t}" for n, t, _ in kz) or "(keine)"
    fr_txt = "\n".join(f"{d:%d.%m.%Y}: [{ti}](/news/{sl}/)" for d, ti, sl in frueher) or "(keine)"
    prompt = (f"{AUSBAU_PROMPT}{AUSBAU_PHARMA if cat == 'Studien & Zulassungen' else ''}\n\nUNTERNEHMEN: {name} ({sym})\n\nMELDUNG (bereits geschrieben):\n{out['body_markdown']}\n\n"
              f"PRESSEMITTEILUNG (Auszug):\n{text[:8000]}\n\nHINTERGRUND (per Websuche):\n{(bg or '')[:8000] or '(keiner)'}\n\n"
              f"AKTIEN-HUB (eigene Kennzahlen, letztes Geschaeftsjahr bzw. letzte vier Quartale):\n{hub_txt}\n\n"
              f"KURSMONAT (Kursdaten (aggregiert), Euro):\n{km or '(keine)'}\n\nFRUEHERE MELDUNGEN ZUR FIRMA:\n{fr_txt}")
    quelle = " ".join([text, bg or "", hub_txt, km])
    body, ok, teile = "", False, None
    for versuch in range(2):
        p = prompt if versuch == 0 else prompt + ("\n\nWICHTIG: Der letzte Entwurf war zu kurz. Schreibe kontext_markdown mit mindestens 180 Woertern "
                                                  "und einordnung_markdown mit mindestens 70 Woertern, ohne Fuellsaetze, mit Fakten aus HINTERGRUND und PRESSEMITTEILUNG.")
        try:
            teile = generate(p, AUSBAU_SCHEMA)
        except SystemExit:
            teile = None
        if not teile:
            continue
        for k in ("kontext_markdown", "kennzahlen_markdown", "kurs_markdown", "einordnung_markdown"):
            v = (teile.get(k) or "").strip()
            if strip and v:
                v, _ = strip(v, quelle)
            v = re.sub(r"\]\((?!/news/)[^)]*\)", "]", v)                       # nur interne Links aus der Liste
            erlaubt = {f"/news/{sl}/" for _, _, sl in frueher}
            v = re.sub(r"\[([^\]]+)\]\((/news/[^)]*)\)", lambda m: m.group(0) if m.group(2) in erlaubt else m.group(1), v)
            teile[k] = v
        body = zusammensetzen(out["body_markdown"].strip(), teile, kz, seite, name, sym, slug, rows, frueher)
        if woerter(body) >= MIN_WOERTER:
            ok = True; break
    if not teile:
        body = out["body_markdown"].strip()
    extra = []
    return body, extra, ok


def zusammensetzen(meldung, t, kz, seite, name, sym, slug, rows, frueher):
    md = meldung
    if t.get("kontext_markdown"):
        md += f"\n\n## {t.get('kontext_titel', '').strip() or 'Was das für ' + name + ' bedeutet'}\n\n{t['kontext_markdown']}"
    if kz:
        md += "\n\n## " + name + " in Zahlen\n\n"
        if t.get("kennzahlen_markdown"):
            md += t["kennzahlen_markdown"] + "\n\n"
        md += "| Kennzahl | Wert |\n|---|---|\n" + "\n".join(f"| {n} | {w} |" for n, w, _ in kz)
        md += "\n\n*Daten: Aktien-Hub, letztes Geschäftsjahr bzw. letzte vier Quartale" + (f". [{name} im Aktien-Hub](/{seite})" if seite else "") + "*"
    if rows and slug:
        bild = chart(sym, name, slug)
        if bild:
            md += f"\n\n## Die Aktie im letzten Monat\n\n![{name}: Kursverlauf der letzten vier Wochen](/{bild})\n*Kursdaten (aggregiert), Schlusskurse in Euro*"
            if t.get("kurs_markdown"):
                md += "\n\n" + t["kurs_markdown"]
    if t.get("einordnung_markdown"):
        md += f"\n\n## Unsere Einordnung\n\n{t['einordnung_markdown']}"
    if frueher:
        md += "\n\n## Mehr zu " + name + "\n\n" + "\n".join(f"- [{ti}](/news/{sl}/) ({d:%d.%m.%Y})" for d, ti, sl in frueher[:4])
    return md
