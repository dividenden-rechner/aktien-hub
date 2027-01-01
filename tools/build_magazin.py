#!/usr/bin/env python3
"""Baut das Magazin: Markdown-Dateien in content/magazin/*.md -> HTML-Seiten, Übersicht, RSS-Feed, Sitemap, llms.txt,
Startseiten-Teaser und Navigationseintrag. Aufruf im Repo-Hauptordner:  python3 tools/build_magazin.py
Benötigt: pip install markdown pillow"""
import urllib.parse, re, os, sys, json, html, glob, datetime, email.utils
from zoneinfo import ZoneInfo
import json
import markdown
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glossar
import build_wissen
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
CFG = json.load(open("tools/site.json", encoding="utf-8"))
BASE = CFG["base"] if CFG["base"].endswith("/") else CFG["base"] + "/"
SITE = CFG["name"]
esc = lambda s: html.escape(str(s), quote=True)
NL_BOX = '''<aside class="nl-box" aria-labelledby="nlb-h"><h2 id="nlb-h">Der Newsletter am Wochenende</h2><p>Die wichtigsten Daten, Fakten und eigene Stories, jedes Wochenende im Postfach.</p><form class="nl-form" data-nl novalidate><div class="nl-row"><input type="email" name="email" placeholder="Deine E-Mail-Adresse" autocomplete="email" required aria-label="E-Mail-Adresse"><button type="submit">Jetzt abonnieren</button></div><input class="hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true"><label class="nl-c"><input type="checkbox" name="einwilligung" required><span>Ich möchte den Newsletter erhalten und stimme der Verarbeitung meiner E-Mail-Adresse durch Brevo zu. Abmeldung jederzeit per Link in jeder Mail. Mehr in der <a href="@P@datenschutz/">Datenschutzerklärung</a>.</span></label><p class="nl-msg" role="status" aria-live="polite"></p></form></aside>'''
def nl_nach_absatz(body, box):
    """Setzt die Newsletter-Box nach den ersten Absatz des Textes, nach einer Kurz-gesagt-Box davor."""
    m = re.compile(r'\s*<div class="admonition kurz">.*?</div>\n?', re.S).match(body)
    pos = m.end() if m else 0
    p = re.compile(r'<p[\s>]').search(body, pos)
    e = body.find("</p>", p.start()) if p else -1
    if e < 0: return box + body
    return body[:e + 4] + "\n" + box + body[e + 4:]

NAV = [("rechner", "", "Rechner"), ("aktien", "aktien-hub/", "Aktien-Hub"), ("depot", "depot/", "Depot"), ("news", "news/", "News"),
       ("earnings", "earnings/", "Earnings"), ("screener", "screener/", "Screener"),
       ("einfuehrung", "einfuehrung/", "Einführung"), ("grundlagen", "grundlagen/", "Grundlagen"),
       ("fortgeschrittene", "fortgeschrittene/", "Fortgeschrittene")]
MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]
KURZ_HINWEIS = ('Diese Kurzmeldung wurde automatisch aus der Pressemitteilung des Unternehmens erstellt und nicht vorab redaktionell geprüft. '
               'Maßgeblich ist die verlinkte Originalmeldung.')
HINT = ('<p class="note"><strong>Hinweis:</strong> Dieser Text dient der allgemeinen Information und ist weder Anlage-, '
        'Steuer- noch Rechtsberatung. Kapitalanlagen sind mit Risiken verbunden, bis hin zum Totalverlust.</p>')

def de_date(d):
    return f"{d.day}. {MONTHS[d.month-1]} {d.year}"

def de_dt_kurz(d):
    """kompakt fuer Karten: 27.10.2026, 20:20 Uhr"""
    return d.strftime("%d.%m.%Y, %H:%M") + " Uhr"

def de_dt(d):
    """Datum mit Uhrzeit, z. B. 28. Oktober 2026, 14:52 Uhr"""
    return f"{de_date(d)}, {d.strftime('%H:%M')} Uhr"

def parse_date(s):
    s = str(s).strip()
    for f in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
        try: return datetime.datetime.strptime(s, f)
        except ValueError: pass
    raise ValueError("Datum nicht lesbar: " + s)

def iso(d):  # mit deutscher Zeitzone (Sommer- und Winterzeit korrekt)
    try:
        from zoneinfo import ZoneInfo
        d = d.replace(tzinfo=ZoneInfo("Europe/Berlin"))
        return d.strftime("%Y-%m-%dT%H:%M:%S%z")[:-2] + ":" + d.strftime("%z")[-2:]
    except Exception:
        off = "+02:00" if 4 <= d.month <= 10 else "+01:00"
        return d.strftime("%Y-%m-%dT%H:%M:%S") + off

def clean_entities(t, keep_markup=False):
    """HTML-Entities (&auml; &amp; &#8211; ...) in lesbare Zeichen umwandeln. Im Text bleiben &lt; &gt; &amp; erhalten, damit kein Markup entsteht."""
    if not t or "&" not in t: return t
    if not keep_markup: return html.unescape(t)
    return re.sub(r"&(?!(?:lt|gt|amp|quot|#39);)(#\d+|#x[0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]+);", lambda m: html.unescape(m.group(0)), t)


def fix_kurz(body):
    """Der Kurz-Kasten (!!! kurz) darf nicht durch Bilder oder Absaetze unterbrochen sein, sonst wird die Liste zum Codeblock.
    Unterbrechungen (nicht eingerueckte Zeilen mitten im Kasten) werden hinter den Kasten verschoben."""
    lines = body.split("\n")
    st = next((i for i, l in enumerate(lines) if l.startswith("!!! kurz")), None)
    if st is None: return body
    block, moved, i, seen_indented_after_break = [lines[st]], [], st + 1, False
    n = len(lines)
    # Ende des Kastens: bis zur naechsten Ueberschrift (## ...)
    end = next((j for j in range(st + 1, n) if lines[j].startswith("#")), n)
    for j in range(st + 1, end):
        l = lines[j]
        if l.startswith("    ") or not l.strip(): block.append(l)
        else: moved.append(l)
    if not moved: return body
    while block and not block[-1].strip(): block.pop()
    return "\n".join(lines[:st] + block + [""] + moved + [""] + lines[end:])


def read_post(path):
    raw = clean_entities(open(path, encoding="utf-8").read(), keep_markup=True)
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", raw, re.S)
    if not m: raise SystemExit(f"{path}: Kopfbereich zwischen --- fehlt")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.strip().startswith("#"):
            k, v = line.split(":", 1); meta[k.strip().lower()] = clean_entities(v.strip().strip('"').strip("'"))
    for k in ("title", "description", "date"):
        if not meta.get(k): raise SystemExit(f"{path}: Feld '{k}' fehlt im Kopfbereich")
    import artikel; stem = artikel.slug_of(path)   # Datum und Zaehler vor dem Dateinamen gehoeren nicht zur Adresse
    meta["slug"] = meta.get("slug") or re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-")
    meta["file"] = os.path.relpath(path, "content/magazin").replace(os.sep, "/")
    meta["dt"] = parse_date(meta["date"])
    meta["upd"] = parse_date(meta["updated"]) if meta.get("updated") else meta["dt"]
    meta["pub"] = parse_date(meta["veroeffentlicht"]) if meta.get("veroeffentlicht") else meta["dt"]   # Ursprungsdatum; "date" ist dann das Aktualisierungsdatum
    meta["body_md"] = fix_kurz(m.group(2).strip())
    for k in ("title", "description"):
        if meta.get(k): meta[k] = nbsp_units(round_big(meta[k]))
    meta["body_md"] = nbsp_units(meta["body_md"])
    if meta.get("kein_logo", "").lower() in ("ja", "true", "1", "yes"):   # Artikel ohne Firmenlogo (zum Beispiel Marktueberblick)
        meta["logo_file"] = meta["logo_symbol"] = meta["logo_domain"] = ""; meta["kein_logo"] = True
    # Logo-Waechter: ein Foto (z. B. Firmengebaeude) darf nie als Logo erscheinen; dann Buchstaben-Logo statt Foto
    if meta.get("logo_file") and os.path.exists(meta["logo_file"]) and not os.path.basename(meta["logo_file"]).startswith("combo-"):
        import logo_check
        if logo_check.ist_foto(meta["logo_file"]):
            print("LOGO ist ein Foto, wird nicht verwendet:", meta["logo_file"], "(Artikel", meta["slug"] + ")")
            meta["logo_file"] = meta["logo_symbol"] = meta["logo_domain"] = ""
    # Aufmacher darf nicht das Logo sein und nicht winzig
    if meta.get("image") and meta.get("logo_file") and os.path.basename(str(meta["image"])) == os.path.basename(meta["logo_file"]):
        print("AUFMACHER pruefen: Aufmacher und Logo sind dieselbe Datei:", meta["slug"])
    if meta.get("image") and os.path.exists(str(meta["image"]).lstrip("/")):
        try:
            from PIL import Image as _I
            if min(_I.open(str(meta["image"]).lstrip("/")).size) < 400: print("AUFMACHER pruefen: Bild sehr klein:", meta["slug"])
        except Exception: pass
    meta["draft"] = meta.get("draft", "").lower() in ("true", "ja", "1", "yes")
    # vorschau: ja -> nur auf der Testseite (GitHub) unter vorschau/<slug>/, nicht in News, Startseite, Feed, Sitemap oder auf Strato
    meta["vorschau"] = meta.get("vorschau", "").lower() in ("true", "ja", "1", "yes")
    # freigabe: 2026-11-22 00:00 -> Vorschau-Artikel geht ab diesem Zeitpunkt (deutsche Zeit) automatisch online
    if meta["vorschau"] and meta.get("freigabe"):
        try:
            if parse_date(meta["freigabe"]).replace(tzinfo=None) <= datetime.datetime.now(ZoneInfo("Europe/Berlin")).replace(tzinfo=None): meta["vorschau"] = False
        except Exception as ex: print("freigabe unlesbar:", meta.get("freigabe"), ex)
    try:
        import medien; medien.fill(meta)   # fehlendes Logo/CEO-Portrait aus der Medien-Ablage
    except Exception as ex: print("Medien-Ablage:", ex)
    meta["author"] = meta.get("author") or CFG["default_author"]
    # Grosse Artikel vom Wochenende (Samstag/Sonntag, keine Kurzmeldung) erscheinen unter dem Namen des Redakteurs.
    if "redaktion" in meta["author"].lower():      # Autor ist immer Kilian Treß (Google Discover will eine Person als Autor)
        meta["author"] = "Kilian Treß"
    if meta["author"] in AUTOREN:
        a = AUTOREN[meta["author"]]
        meta["author_bio"] = meta.get("author_bio") if "redaktion" not in (meta.get("author_bio") or "").lower() else None
        meta["author_bio"] = meta["author_bio"] or a["bio"]; meta["author_url"] = meta.get("author_url") or a["url"]; meta["author_img"] = a["bild"]
    if "redaktion" in meta["author"].lower(): meta["author"] = "Aus der Redaktion"
    meta["category"] = meta.get("category") or "Analyse"
    return meta

AUTOREN = {
    "Kilian Treß": {
        "bild": "assets/autoren/kilian-tress-240.png",
        "url": "https://www.linkedin.com/in/kilian-tre%C3%9F-87a898125",
        "bio": "Kilian Treß ist Redakteur und Betreiber von Dividenden-Rechner.de und verantwortet die Inhalte. Rechner, Aktien-Hub, Screener und Depot-Auswertung entstehen im eigenen Haus.",
    },
}

_BIG = re.compile(r"(?<![\d,.])(\d{1,3}(?:\.\d{3})*|\d+),(\d{2,})(\s*(?:Mrd\.|Mio\.|Bio\.|Milliarden|Millionen|Billionen)(?!\w))")


def round_big(t):
    """Betraege in Milliarden/Millionen mit genau einer Nachkommastelle (17,404 Mrd. -> 17,4 Mrd.)."""
    from decimal import Decimal, ROUND_HALF_UP
    def r(m):
        v = Decimal(m.group(1).replace(".", "") + "." + m.group(2)).quantize(Decimal("0.1"), ROUND_HALF_UP)
        i, d = str(v).split(".")
        return "{:,}".format(int(i)).replace(",", ".") + "," + d + m.group(3)
    return _BIG.sub(r, t or "")


_NB = re.compile(r"(\d) (%|Prozent\b|Mrd\.|Mio\.|Bio\.|USD\b|EUR\b|US-Dollar\b|Euro\b|Dollar\b|Punkte\b|Cent\b|Pence\b)")


def nbsp_units(t):
    """Zahl und Einheit zusammenhalten (feines geschuetztes Leerzeichen), damit '%' nie allein in die naechste Zeile rutscht."""
    t = _NB.sub("\\1\u202f\\2", t or "")
    return re.sub(r"(Mrd\.|Mio\.|Bio\.) (USD|EUR|Euro|Dollar|US-Dollar)\b", "\\1\u202f\\2", t)


def fix_kurz(t):
    """Kennzahlenzeile im Kurz-gesagt-Kasten: Umsatz und Gewinn untereinander (alte Einzeiler werden umgeformt, leere Werte entfallen)."""
    def one(m):
        parts = [x.strip() for x in m.group(1).split(" · ")]
        parts = [x for x in parts if not re.search(r":\*\*\s*(n\.\s?a\.|k\.\s?A\.|keine Angabe)\s*$", x, re.I)]
        return "".join("    " + x + "  \n" for x in parts).rstrip(" \n") if parts else ""
    t = re.sub(r"^    (\*\*(?:Umsatz|Erlöse?|Einnahmen)[^\n]*? · \*\*[^\n]+)$", one, t, flags=re.M)
    t = round_big(t)
    t = re.sub(r"^    \*\*[^*\n]+:\*\*\s*(?:n\.\s?a\.|k\.\s?A\.|keine Angabe)\s*\n", "", t, flags=re.M | re.I)   # leere Kennzahlzeilen entfallen
    # bereits untereinander geschriebene Zeilen: Zeilenumbruch erzwingen
    t = re.sub(r"^(    \*\*(?:Umsatz|Erlöse?|Einnahmen):\*\*[^\n]*?)[ ]*\n(    \*\*(?!\s))", r"\1  \n\2", t, flags=re.M)
    # Jede fett markierte Zeile mit Doppelpunkt ("**Der Trend:**") ist ein eigener Absatz (Kennzahlzeilen bleiben eng)
    KZ = r"(?:Umsatz|Erlöse?|Einnahmen|Gewinn|Nettogewinn|Ergebnis|Überschuss|Jahresüberschuss|Betriebsergebnis)"
    t = re.sub(r"(^    [^\n]*\S[^\n]*\n)(?=    \*\*(?!" + KZ + r")[^*\n]+:\*\*)", r"\1\n", t, flags=re.M)
    return t



FK_TOK = re.compile(r"^\[\[\s*firma\s*:\s*([A-Za-z0-9.\-]+)\s*(?:\|\s*([a-z0-9\-]+))?\s*\]\]\s*$", re.M)

QT_TOK = re.compile(r"^\[\[\s*quartal\s*:\s*([A-Za-z0-9.\-]+)\s*\]\]\s*$", re.M)
def _qt_num(v, cur, eps):
    if v is None: return "–"
    if eps: return f"{v:.2f}".replace(".", ",") + "\u202f" + ("$" if cur == "USD" else cur)
    a = abs(v)
    t = f"{a/1e9:.2f}".replace(".", ",") + "\u202fMrd." if a >= 1e9 else f"{a/1e6:.0f}".replace(".", ",") + "\u202fMio."
    return t + "\u00a0" + ("$" if cur == "USD" else cur)
def _qt_dev(act, est):
    if act is None or not est: return ""
    g = (act / est - 1) * 100 if est > 0 else None
    if g is None: return ""
    return f'<em class="{"up" if g >= 0 else "dn"}">{"+" if g >= 0 else "−"}{abs(g):.1f}'.replace(".", ",") + "\u202f%</em>"
def _qt_block(m):
    sym = m.group(1).upper(); it = None
    try:
        for x in json.load(open("data/av-earnings.json", encoding="utf-8")).get("items", []):
            if x.get("sym") == sym and (it is None or x["datum"] > it["datum"]): it = x
    except Exception: pass
    if not it or (it.get("eps_est") is None and it.get("rev_est") is None and it.get("eps_act") is None): return ""
    cur = it.get("cur") or "USD"; done = it.get("eps_act") is not None
    ds = f'{it["datum"][8:]}.{it["datum"][5:7]}.{it["datum"][:4]}'
    def col(title, est, act, eps):
        s = f'<div class="fk-ec"><small>{title}</small>'
        if done and act is not None: s += f'<b>{_qt_num(act, cur, eps)}</b>{_qt_dev(act, est)}'
        else: s += f'<b>{_qt_num(est, cur, eps)}</b>'
        s += f'<span class="fk-es">{"Erwartet: " + _qt_num(est, cur, eps) if done else "Erwartung der Analysten"}</span></div>'
        return s
    head = f'<span class="fk-eb {"" if done else "mix"}">{"Berichtet am " if done else "Termin: "}{ds}{"" if done or not it.get("zeit") else (" · vor Börse" if it["zeit"] == "vor" else " · nach Börse")}</span>'
    note = "Gewinn je Aktie laut Alpha Vantage nach US-GAAP; die Firma selbst nennt oft eine bereinigte Zahl." if done else "Schätzung der Analysten, Stand " + (it.get("est_stand") or it["datum"])[8:] + "." + (it.get("est_stand") or it["datum"])[5:7] + "."
    return ('\n<div class="fkarte fk-q"><div class="fk-eh">' + head + '</div><div class="fk-eg">' + col("Gewinn je Aktie", it.get("eps_est"), it.get("eps_act"), True)
            + col("Umsatz", it.get("rev_est"), it.get("rev_act"), False) + f'</div><span class="fk-src">Quelle: Alpha Vantage. {note}</span></div>\n')
_FK = None
def _fk_data():
    global _FK
    if _FK is None:
        try: _FK = json.load(open("data/firmenkarten.json", encoding="utf-8"))
        except Exception: _FK = {}
    return _FK

def _fk_name(sym):
    try:
        for f in json.load(open("data/universe.json", encoding="utf-8"))["firmen"]:
            if f.get("sym") == sym: return f.get("name", sym)
    except Exception: pass
    return sym

def _fk_big(v):
    a = abs(v)
    if a >= 1e9: return ("−" if v < 0 else "") + f"{a/1e9:.1f}".replace(".", ",") + "\u202fMrd.\u00a0$"
    return ("−" if v < 0 else "") + f"{a/1e6:.0f}".replace(".", ",") + "\u202fMio.\u00a0$"

def _fk_bars(vals, labels, neg_red):
    W, H, base = 130, 54, 40
    mx = max(abs(v) for v in vals) or 1
    lo = min(0, min(vals)); hi = max(0, max(vals)); span = (hi - lo) or 1
    zero = 4 + (H - 14) * hi / span; sc = (H - 14) / span
    s = f'<svg viewBox="0 0 {W} {H}" class="fk-ch" role="img" aria-hidden="true"><line x1="0" x2="{W}" y1="{zero:.1f}" y2="{zero:.1f}" stroke="#dfe5ea"/>'
    n = len(vals); bw = 16; gap = (W - n * bw) / (n + 1)
    for i, v in enumerate(vals):
        x = gap + i * (bw + gap); h = max(1.5, abs(v) * sc); last = i == n - 1
        y = zero - h if v >= 0 else zero
        col = ("#d64545" if v < 0 and neg_red else "#2f6fdb") if last else ("#e8a5a5" if v < 0 and neg_red else "#cddcf8")
        s += f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw}" height="{h:.1f}" rx="2" fill="{col}"/>'
        if i in (0, n - 1): s += f'<text x="{x+bw/2:.1f}" y="{H-1}" font-size="7.5" text-anchor="middle" fill="#5d6b78">{labels[i]}</text>'
    return s + "</svg>"

def _fk_card(m, depth):
    sym = m.group(1).upper(); slug = m.group(2); pre = "../" * depth
    d = _fk_data().get(sym); name = esc(_fk_name(sym))
    lg = f"assets/logos/{sym.lower().replace('.', '-')}.png"
    logo = f'<img class="fk-logo" src="{pre}{lg}" alt="" width="36" height="36" loading="lazy">' if os.path.exists(lg) else ""
    head = f'{logo}<span class="fk-t"><b>{name}</b><small>{esc(sym)}</small></span>'
    href = f'{pre}news/{slug}/' if slug else ""
    if not d:
        return (f'\n<p class="fk-row"><a class="fkarte" href="{href}"><span class="fk-h">{head}<span class="go">Analyse lesen →</span></span><span class="fk-e" data-earn="{esc(sym)}" hidden></span></a></p>\n' if href else "")
    q = d["q"]; lab = [x["y"] for x in q]
    def kpi(key, title, neg_red):
        v = [x[key] for x in q]; last, prev = v[-1], v[-2]
        yoy = ""
        if prev and prev > 0 and last is not None:
            g = (last / prev - 1) * 100; yoy = f'<em class="{"up" if g >= 0 else "down"}">{"+" if g >= 0 else "−"}{abs(g):.0f}\u202f%</em>'
        elif key == "ni" and prev is not None: yoy = ""
        return f'<div class="fk-k"><small>{title}</small><b>{_fk_big(last)}</b>{yoy}{_fk_bars(v, lab, neg_red)}</div>'
    body = f'<div class="fk-grid">{kpi("rev", "Umsatz je Geschäftsjahr", False)}{kpi("ni", "Nettogewinn je Geschäftsjahr", True)}</div>'
    foot = f'<span class="fk-src">Quelle: Kursdaten (aggregiert), Stand {d["stand"][8:]}.{d["stand"][5:7]}.{d["stand"][:4]}</span>'
    tag = "a" if href else "div"; ha = f' href="{href}"' if href else ""
    return f'\n<{tag} class="fkarte"{ha}><span class="fk-h">{head}{"<span class=go>Analyse lesen →</span>" if href else ""}</span><span class="fk-e" data-earn="{esc(sym)}" hidden></span>{body}{foot}</{tag}>\n'

def _tl(m):
    key = m.group(1)
    for f in (f"assets/logos/{key}.png", f"assets/logos/{key}.mono.png"):
        if os.path.exists(f):
            kc = _kachel(f)
            return f'<img class="tl" src="/{f}" alt="" width="24" height="24" loading="lazy"' + (f' style="background:{kc};object-fit:cover"' if kc else "") + '>'
    return '<span class="tl tl-0"></span>'


# Firmennamen im Fliesstext verlinken. Ziel: Dividendenseite, wenn es sie gibt.
# HUB_VERLINKEN: spaeter auf True, dann verweisen auch Firmen ohne Dividendenseite auf den Aktien-Hub.
# Solange der Hub oeffentlich versteckt ist, entfernt live_filter diese Links ohnehin (nur Text bleibt).
HUB_VERLINKEN = False
_FIRMEN = None
def _firmen():
    """Liste (Name, Ziel relativ zur Wurzel): erst Dividendenseiten, optional danach Hub-Firmen."""
    global _FIRMEN
    if _FIRMEN is None:
        liste = []
        try:
            c = json.load(open("data/dividendenseiten.json", encoding="utf-8"))
            liste += [(f["name"], "dividende/" + f["slug"] + "/") for f in c.get("firmen", []) if len(f.get("name", "")) >= 4]
        except Exception:
            pass
        try:
            # Firmen mit automatisch erzeugter Seite (tools/build_firmenseiten.py): nur eindeutige Namen, damit keine Alltagsworte verlinkt werden
            STOP = {"target", "visa", "shell", "total", "energy", "general", "new york", "royal", "united", "global", "first", "american", "national"}
            for f in json.load(open("data/firmenseiten.json", encoding="utf-8")).get("firmen", []):
                n = f["name"].strip()
                if len(n) >= 6 and n.lower() not in STOP and (" " in n or len(n) >= 7):
                    liste.append((n, "dividende/" + f["slug"] + "/"))
        except Exception:
            pass
        if HUB_VERLINKEN:
            try:
                w = json.load(open("data/kennzahlen.json", encoding="utf-8"))["werte"]
                liste += [(v["name"], "aktien-hub/?s=" + t) for t, v in w.items() if v.get("name") and len(v["name"]) >= 5]
            except Exception:
                pass
        liste = [x for x in liste if x[0] != "Target"]
        seen = set(); out = []
        for n, z in liste:
            if n not in seen: seen.add(n); out.append((n, z))
        out.sort(key=lambda x: -len(x[0]))
        _FIRMEN = out
    return _FIRMEN

_SYMSLUG = None
def _sym_slug():
    """Kuerzel -> (Name, Seitenname) fuer alle Firmen mit Dividendenseite."""
    global _SYMSLUG
    if _SYMSLUG is None:
        _SYMSLUG = {}
        for datei in ("data/dividendenseiten.json", "data/firmenseiten.json"):
            try:
                for f in json.load(open(datei, encoding="utf-8")).get("firmen", []):
                    _SYMSLUG.setdefault(f["sym"], (f["name"], f["slug"]))
            except Exception:
                pass
    return _SYMSLUG

_RX = None
def _firmen_rx():
    """Ein einziger Suchausdruck fuer alle Firmennamen (laengste zuerst), einmal gebaut."""
    global _RX
    if _RX is None:
        mp = {}
        for n, z in _firmen(): mp.setdefault(n, z)
        names = sorted(mp, key=lambda x: -len(x))
        _RX = (re.compile(r"(?<![\w\-])(" + "|".join(re.escape(n) for n in names) + r")(?![\w\-])") if names else None, mp)
    return _RX

def firmen_links(h, depth):
    """Erste Nennung jeder Firma im Fliesstext wird zum Link (nicht in Links, Ueberschriften, Code)."""
    pre = "../" * depth
    gesetzt = set()
    skip = 0
    teile = re.split(r"(<[^>]+>)", h)
    for i, t in enumerate(teile):
        if t.startswith("<"):
            m = re.match(r"<(/?)(a|h[1-6]|code|script|style)\b", t, re.I)
            if m:
                skip = max(0, skip + (-1 if m.group(1) else 1))
            continue
        if skip: continue
        rx, mp = _firmen_rx()
        if not rx: continue
        out, pos = [], 0
        for m in rx.finditer(t):
            name = m.group(1)
            if name in gesetzt: continue
            gesetzt.add(name)
            out.append(t[pos:m.start()]); out.append(f'<a class="firmlink" href="{pre}{mp[name]}">{name}</a>'); pos = m.end()
        out.append(t[pos:]); t = "".join(out)
        teile[i] = t
    return "".join(teile)

def md_to_html(md_text, depth):
    pre = "../" * depth
    md_text = re.sub(r"\{\{logo:([a-z0-9.\-]+)\}\}", _tl, md_text)
    md_text = re.sub(r"<!--\s*PRÜFEN.*?-->\s*", "", md_text, flags=re.S)   # Redaktionshinweise des IR-Agenten nie veröffentlichen
    md_text = fix_kurz(md_text)
    md_text = QT_TOK.sub(lambda m: "\n\n" + _qt_block(m).strip() + "\n\n", md_text)
    md_text = FK_TOK.sub(lambda m: "\n\n" + _fk_card(m, depth).strip() + "\n\n", md_text)
    md = markdown.Markdown(extensions=["tables", "sane_lists", "admonition", "attr_list", "toc"], extension_configs={"toc": {"permalink": False}})
    h = md.convert(md_text)
    h = re.sub(r'(href|src)="/(?!/)', lambda m: f'{m.group(1)}="{pre}', h)       # /pfad/ -> relativ
    h = re.sub(r"<table>", '<div class="tablewrap"><table>', h); h = h.replace("</table>", "</table></div>")
    # In Tabellen darf "2,1 %" oder "5,80 €" nie vor dem Zeichen umbrechen (Handy)
    h = re.sub(r"(?s)<table>.*?</table>", lambda t: re.sub(r">([^<]+)<", lambda m: ">" + re.sub(r"(\d) (%|€|\$|£|Mrd\.|Mio\.)", "\\1&nbsp;\\2", m.group(1)) + "<", t.group(0)), h)
    h = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" rel="noopener"', h)
    h = firmen_links(h, depth)
    return h

def words(s): return len(re.sub(r"<[^>]+>", " ", s).split())

def nav_html(depth, cur, with_mag=True):
    p = "../" * depth
    return "".join(f'<a href="{p}{u}"{" aria-current=\"page\"" if k == cur else ""}>{n}</a>' for k, u, n in NAV if with_mag or k != "news") + f'<a class="hub-nl" href="{p}#newsletter">Newsletter</a>'

def footer_html(depth):
    p = "../" * depth
    l = "".join(f'<a href="{p}{u}">{n}</a>' for k, u, n in NAV)
    return (f'<footer class="site-footer"><div class="wrap">\n<div class="cols">\n{l}\n<a href="{p}ranglisten/">Ranglisten</a><a href="{p}aktien-hub/energie-markt/">Energiemarkt</a><a href="{p}ueber-uns/">Über uns</a><a href="{p}impressum/">Impressum</a><a href="{p}datenschutz/">Datenschutz</a><a href="https://www.instagram.com/dividenden.rechner" rel="noopener nofollow me" target="_blank">Instagram</a>\n</div>\n'
            '<p>Alle Inhalte dienen der allgemeinen Information und sind keine Anlage-, Steuer- oder Rechtsberatung. Kapitalanlagen sind mit Risiken verbunden.</p>\n</div></footer>')

def _cssv():
    import hashlib
    try: return hashlib.md5(open("assets/site.css", "rb").read()).hexdigest()[:8]
    except Exception: return "1"
CSSV = _cssv()

def head(depth, title, desc, url, og_type, image_url, extra=""):
    p = "../" * depth
    return f'''<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large,max-video-preview:-1">
<link rel="canonical" href="{BASE}{url}">
<link rel="alternate" type="application/rss+xml" title="{esc(SITE)}: News" href="{p}news/feed.xml">
<meta property="og:type" content="{og_type}">
<meta property="og:locale" content="de_DE">
<meta property="og:site_name" content="{esc(SITE)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{BASE}{url}">
<meta property="og:image" content="{image_url}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="675">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{image_url}">
<meta name="theme-color" content="#ffffff">
<link rel="stylesheet" href="{p}assets/site.css?v={CSSV}">
{extra}<link rel="icon" href="{p}favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="{p}assets/favicon-32.png">
<link rel="icon" type="image/png" sizes="192x192" href="{p}assets/favicon-192.png">
<link rel="apple-touch-icon" href="{p}assets/apple-touch-icon.png">
<link rel="stylesheet" href="{p}assets/navigation.css?v=20261025a">
<link rel="manifest" href="{p}manifest.webmanifest">
</head>
<body>
<header id="hub-global-header"><div class="hub-nav-inner"><a class="hub-brand" href="{p}"><img class="hub-logo" src="{p}assets/logo.png" alt="" width="36" height="36"> <span class="hub-brand-name">Dividenden-Rechner <span>Aktien-Hub</span></span></a><nav class="hub-links" aria-label="Hauptmenü">'''

def font(size, bold=True):
    for f in ("assets/fonts/Inter-Bold.otf" if bold else "assets/fonts/Inter-Regular.otf","/usr/share/fonts/opentype/inter/Inter-Bold.otf" if bold else "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(f): return ImageFont.truetype(f, size)
    return ImageFont.load_default()

def make_cover(path, title, category):
    W, H = 1200, 675
    im = Image.new("RGB", (W, H), "#ffffff"); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 18], fill="#2f9e5b")
    d.rectangle([0, H-150, W, H], fill="#f0f8f3")
    d.text((70, 70), category.upper(), font=font(30), fill="#2f9e5b")
    words_ = title.split(); lines = []; cur = ""
    f = font(66)
    for w in words_:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) > W - 140: lines.append(cur); cur = w
        else: cur = t
    lines.append(cur)
    y = 130
    for ln in lines[:5]:
        d.text((70, y), ln, font=f, fill="#14202b"); y += 84
    d.text((70, H-100), "dividenden-rechner.de", font=font(36), fill="#1a7a45")
    d.text((70, H-52), "Dividenden verstehen, Aktien prüfen", font=font(24, False), fill="#5d6b78")
    im.save(path, optimize=True)

def make_share_card(p, slug, img):
    """Vorschaubild fuer X, Facebook, LinkedIn und WhatsApp (1200x675): Foto (nur eigene Dateien), Firmenlogo, Ueberschrift, Umsatz und Gewinn."""
    import hashlib
    lf = p.get("logo_file") or ""
    logo_ok = bool(lf) and not lf.endswith(".mono.png") and os.path.exists(lf)
    photo_ok = bool(img) and not ext(img) and os.path.exists(img) and "-foto" in img
    lines = [] if str(p.get("share_zeilen", "")).lower() in ("nein", "false", "0") else kurz_lines(p.get("body_md", ""))
    stitle = p.get("share_title") or p["title"]
    key = hashlib.md5(json.dumps([stitle, lines, lf if logo_ok else "", img if photo_ok else "", cashtag(p), p.get("category")], ensure_ascii=False).encode()).hexdigest()[:8]
    rel = f"assets/share/{slug}-{key}.jpg"
    if os.path.exists(rel):
        return rel
    os.makedirs("assets/share", exist_ok=True)
    for old in glob.glob(f"assets/share/{slug}-*.*"):
        os.remove(old)
    W, H = 1200, 675
    im = Image.new("RGB", (W, H), "#0f2a1c")
    d = ImageDraw.Draw(im)
    for yy in range(H):                       # Verlauf
        t = yy / H
        d.line([(0, yy), (W, yy)], fill=(int(15 + 5 * t), int(42 - 10 * t), int(28 - 2 * t)))
    if photo_ok:
        try:
            ph = Image.open(img).convert("RGB")
            r = max(W / ph.width, H / ph.height)
            ph = ph.resize((int(ph.width * r) + 1, int(ph.height * r) + 1), Image.LANCZOS)
            im.paste(ph.crop(((ph.width - W) // 2, (ph.height - H) // 2, (ph.width - W) // 2 + W, (ph.height - H) // 2 + H)), (0, 0))
            ov = Image.new("RGBA", (W, H))
            od = ImageDraw.Draw(ov)
            for yy in range(H):
                a = int(255 * (0.5 + 0.43 * min(1, max(0, (yy - 60) / 330))))
                od.line([(0, yy), (W, yy)], fill=(15, 36, 26, a))
            im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
            d = ImageDraw.Draw(im)
        except Exception:
            pass
    green = "#7fd6a3"
    x = 60
    if logo_ok:
        try:
            lg = Image.open(lf).convert("RGBA").resize((96, 96), Image.LANCZOS)
            d.rounded_rectangle([60, 48, 60 + 128, 48 + 128], 26, fill="#ffffff")
            im.paste(lg, (60 + 16, 48 + 16), lg)
            x = 60 + 128 + 28
        except Exception:
            pass
    lab = (p.get("category") or "News").upper() + (("  ·  " + cashtag(p)) if cashtag(p) else "")
    d.text((x, 48 + 46), lab, font=font(30), fill=green)
    f = font(58)
    words_, tl, cur = stitle.split(), [], ""
    for w in words_:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) > W - 120: tl.append(cur); cur = w
        else: cur = t
    tl.append(cur)
    y = 250
    if len(tl) > 3:                          # zu lang: dritte Zeile mit Auslassungszeichen kuerzen
        t3 = tl[2]
        while t3 and d.textlength(t3 + " …", font=f) > W - 120: t3 = t3.rsplit(" ", 1)[0] if " " in t3 else t3[:-1]
        tl = tl[:2] + [t3 + " …"]
    for ln in tl[:3]:
        d.text((60, y), ln, font=f, fill="#ffffff"); y += 72
    y += 14
    for ln in lines[:2]:
        k, _, v = ln.partition(":")
        d.text((60, y), k + ":", font=font(38), fill=green)
        x0 = 60 + d.textlength(k + ": ", font=font(38)) + 6; v = v.strip()
        if d.textlength(v, font=font(44)) > W - 60 - x0:      # Wert passt nicht: kuerzen
            while v and d.textlength(v + " …", font=font(44)) > W - 60 - x0: v = v.rsplit(" ", 1)[0] if " " in v else v[:-1]
            v += " …"
        d.text((x0, y - 4), v, font=font(44), fill="#ffffff"); y += 62
    d.text((60, H - 56), "dividenden-rechner.de", font=font(28, False), fill="#a9bdb1")
    im.save(rel, quality=88, optimize=True)
    return rel


def ext(u):
    return u.startswith("http")


def src(pre, u):
    """Bildadresse: externe Adressen (Unsplash-Hotlink) unveraendert, eigene Dateien relativ."""
    return u.replace("&", "&amp;") if ext(u) else pre + u


def absu(u):
    return u if ext(u) else BASE + u


def credit_html(p):
    cred = p.get("image_credit") or ""
    if "unsplash.com" in (p.get("image_source") or "") and p.get("image_artist_url") and p.get("image_artist_url2"):
        m = re.match(r"Fotos:\s*(.*?)\s+und\s+(.*?)\s+auf Unsplash\s*$", cred)
        n1, n2 = (esc(m.group(1)), esc(m.group(2))) if m else ("Foto 1", "Foto 2")
        return (f'Fotos: <a href="{esc(p["image_artist_url"])}" rel="noopener nofollow" target="_blank">{n1}</a> und '
                f'<a href="{esc(p["image_artist_url2"])}" rel="noopener nofollow" target="_blank">{n2}</a> auf '
                f'<a href="https://unsplash.com/?utm_source=dividenden-rechner&amp;utm_medium=referral" rel="noopener nofollow" target="_blank">Unsplash</a>')
    if "unsplash.com" in (p.get("image_source") or "") and p.get("image_artist_url"):
        m = re.match(r"Foto:\s*(.*?)\s+auf Unsplash\s*$", cred)
        nm = esc(m.group(1) if m else cred.replace("Foto:", "").strip())
        return (f'Foto: <a href="{esc(p["image_artist_url"])}" rel="noopener nofollow" target="_blank">{nm}</a> auf '
                f'<a href="https://unsplash.com/?utm_source=dividenden-rechner&amp;utm_medium=referral" rel="noopener nofollow" target="_blank">Unsplash</a>')
    if cred and p.get("image_source", "").startswith("http"):
        return f'<a href="{esc(p["image_source"])}" rel="noopener nofollow" target="_blank">{esc(cred)}</a>'
    return esc(cred)


def kurs_chip(p):
    """Aktienkuerzel mit Kurs (assets/kurse.js fuellt den Kurs). Nur bei Artikeln zu einer einzelnen Firma mit Kuerzel."""
    sym = re.sub(r"[^A-Za-z0-9.\-]", "", (p.get("logo_symbol") or "")).upper()
    if not sym or p.get("typ") == "vergleich": return ""
    return f'<p class="kchip-row"><span class="kchip" data-kurs="{esc(sym)}">${esc(re.sub(r"[.]L$|[.][A-Z]+$", "", sym))}</span></p>\n'


def logo_html(p):
    if p.get("kein_logo"): return f'<h1>{esc(p["title"])}</h1>\n'
    """Titel mit Firmenlogo (FMP-Symbolbild, Rueckfall Favicon der Firmenwebsite, sonst ohne Logo)."""
    lf = p.get("logo_file", "")
    if lf and os.path.exists(lf) and os.path.basename(lf).startswith("combo-"):
        return (f'<div class="titlerow"><img class="hlogo combo" src="../../{esc(lf)}" alt="" style="height:64px;width:auto;border:0;background:none;padding:0;object-fit:contain">'
                f'<h1>{esc(p["title"])}</h1></div>\n')
    if lf and os.path.exists(lf):
        bgc = re.sub(r"[^#0-9A-Za-z]", "", str(p.get("story_logo_bg", "")))
        kc = None if bgc else _kachel(lf)
        st = f' style="background:{bgc}"' if bgc else (f' style="background:{kc};padding:0;object-fit:cover;border-color:{kc}"' if kc else "")
        return (f'<div class="titlerow"><img class="hlogo" src="../../{esc(lf)}" alt="" width="56" height="56"{st}>'
                f'<h1>{esc(p["title"])}</h1></div>\n')
    sym = re.sub(r"[^A-Za-z0-9.\-]", "", p.get("logo_symbol", "")); dom = re.sub(r"[^a-z0-9.\-]", "", p.get("logo_domain", "").lower())
    fav = (f"https://t1.gstatic.com/faviconV2?client=SOCIAL&type=FAVICON&fallback_opts=TYPE,SIZE,URL&url=https://{dom}&size=128") if dom else ""
    if sym:
        src = f"https://images.financialmodelingprep.com/symbol/{sym}.png"
        fb = f"this.onerror=null;this.src='{fav}'" if fav else "this.parentNode.removeChild(this)"
    elif fav:
        src, fb = fav, "this.parentNode.removeChild(this)"
    else:
        return f'<h1>{esc(p["title"])}</h1>\n'
    return (f'<div class="titlerow"><img class="hlogo" src="{src}" alt="" width="56" height="56" onerror="{fb}">'
            f'<h1>{esc(p["title"])}</h1></div>\n')

_BOERSEN_ZUSATZ = {"F", "NE", "BE", "DU", "MU", "SG", "HM", "HA", "VI"}      # Nebenplaetze: dafuer gibt es keinen sinnvollen Cashtag


def cashtag(p):
    """$TICKER fuer X (nur Buchstaben; Boersenzusatz wie .L oder .DE entfaellt, Nebenplaetze und Zahlenkuerzel nicht)."""
    sym = (p.get("x_cashtag") or p.get("logo_symbol") or "").strip().upper()
    if not sym:
        return ""
    base, _, suf = sym.partition(".")
    if suf in _BOERSEN_ZUSATZ or not re.fullmatch(r"[A-Z]{1,6}", base):
        return ""
    return "$" + base


ICONS = {
    "x": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>',
    "instagram": '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5.2" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="4.1" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="17.3" cy="6.7" r="1.3"/></svg>',
    "threads": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12.186 24h-.007c-3.581-.024-6.334-1.205-8.184-3.509C2.35 18.44 1.5 15.586 1.472 12.01v-.017c.03-3.579.879-6.43 2.525-8.482C5.845 1.205 8.6.024 12.18 0h.014c2.746.02 5.043.725 6.826 2.098 1.677 1.29 2.858 3.13 3.509 5.467l-2.04.569c-1.104-3.96-3.898-5.984-8.304-6.015-2.91.022-5.11.936-6.54 2.717C4.307 6.504 3.616 8.914 3.589 12c.027 3.086.718 5.496 2.057 7.164 1.43 1.783 3.631 2.698 6.54 2.717 2.623-.02 4.358-.631 5.8-2.045 1.647-1.613 1.618-3.593 1.09-4.798-.31-.71-.873-1.3-1.634-1.75-.192 1.352-.622 2.446-1.284 3.272-.886 1.102-2.14 1.704-3.73 1.79-1.202.065-2.361-.218-3.259-.801-1.063-.689-1.685-1.74-1.752-2.964-.065-1.19.408-2.285 1.33-3.082.88-.76 2.119-1.207 3.583-1.291a13.853 13.853 0 0 1 3.02.142c-.126-.742-.375-1.332-.75-1.757-.513-.586-1.308-.883-2.359-.89h-.029c-.844 0-1.992.232-2.721 1.32L7.734 7.847c.98-1.454 2.568-2.256 4.478-2.256h.044c3.194.02 5.097 1.975 5.287 5.388.108.046.216.094.321.142 1.49.7 2.58 1.761 3.154 3.07.797 1.82.871 4.79-1.548 7.158-1.85 1.81-4.094 2.628-7.277 2.65Zm1.003-11.69c-.242 0-.487.007-.739.021-1.836.103-2.98.946-2.916 2.143.067 1.256 1.452 1.839 2.784 1.767 1.224-.065 2.818-.543 3.086-3.71a10.5 10.5 0 0 0-2.215-.221z"/></svg>',
    "facebook": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z"/></svg>',
    "linkedin": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/></svg>',
    "whatsapp": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a10 10 0 00-8.6 15.1L2 22l5-1.3A10 10 0 1012 2zm0 18.2c-1.5 0-3-.4-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1112 20.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1-1.4-.7-2.4-1.3-3.3-2.9-.2-.4.2-.4.7-1.3.1-.2 0-.3 0-.5l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5c-.2 0-.5.1-.7.3-.8.8-1 1.7-.9 2.6.2 1.1.8 2.1 1.6 3 1.4 1.7 3.1 2.6 5.2 3.2.7.2 1.3.2 1.8.1.6-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.2-1.2-.1-.1-.3-.2-.5-.3z"/></svg>',
    "telegram": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9.78 18.65l.28-4.23 7.68-6.92c.34-.31-.07-.46-.52-.19L7.74 13.3 3.64 12c-.88-.25-.89-.86.2-1.3l15.97-6.16c.73-.33 1.43.18 1.15 1.3l-2.72 12.81c-.19.91-.74 1.13-1.5.71L12.6 16.3l-1.99 1.93c-.23.23-.42.42-.83.42z"/></svg>',
    "mail": '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2.5" y="5" width="19" height="14" rx="2.2" fill="none" stroke="currentColor" stroke-width="2"/><path d="M3.5 7l8.5 6.2L20.5 7" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>',
    "link": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 14a4 4 0 005.7 0l3-3a4 4 0 00-5.7-5.7l-1 1M14 10a4 4 0 00-5.7 0l-3 3a4 4 0 005.7 5.7l1-1" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
}


def kurz_lines(md_text):
    """Kennzahlzeilen (Umsatz, Gewinn) aus dem Kurz-gesagt-Kasten, ohne Markdown-Zeichen."""
    m = re.search(r'^!!! kurz[^\n]*\n((?:    [^\n]*\n|\n)+)', fix_kurz(md_text), re.M)
    out = []
    if m:
        for ln in m.group(1).splitlines():
            t = ln.strip()
            if re.match(r"\*\*[^*]+:\*\*", t) and not re.match(r"\d+\.", t):
                out.append(re.sub(r"\*\*", "", t).strip())
    return out[:3]


def kurz_points(md_text):
    """Die drei nummerierten Punkte aus dem Kurz-gesagt-Kasten als kurze Texte."""
    m = re.search(r'^!!! kurz[^\n]*\n((?:    [^\n]*\n|\n)+)', fix_kurz(md_text), re.M)
    out = []
    if m:
        for ln in m.group(1).splitlines():
            t = re.match(r"\s*\d+\.\s*(.+)", ln)
            if t:
                out.append(re.sub(r"\*\*", "", t.group(1)).strip())
    return out[:3]


def kurz_title(md_text):
    """Ueberschrift des Kurz-gesagt-Kastens (!!! kurz "Kurz gesagt (drittes Quartal 2026)")."""
    m = re.search(r'^!!! kurz\s+"([^"]*)"', md_text or "", re.M)
    return m.group(1).strip() if m else ""


def kurz_story_text(md_text, limit=520):
    """Einleitungsabsatz einer Kurzmeldung (vor der ersten Zwischenueberschrift) als Story-Text, an einer Satzgrenze gekuerzt."""
    t = re.sub(r"<!--.*?-->", "", md_text, flags=re.S)
    first = next((x.strip() for x in re.split(r"\n\s*\n", t) if x.strip() and not x.lstrip().startswith(("#", "!", "|", ">", "-", "*", "["))), "")
    first = re.sub(r"\*\*|\*|_", "", first)
    first = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", first).replace("\n", " ")
    if len(first) <= limit: return first
    cut = first[:limit]
    i = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    return cut[:i + 1] if i > 150 else cut.rsplit(" ", 1)[0] + " …"


def story_vorlage(p):
    """Welche Instagram-Vorlage zu welcher Rubrik passt (Dateien in assets/story-vorlagen)."""
    c = (p.get("category") or "").lower()
    if p.get("typ") == "kurz":
        return "aktuelle-meldung"
    if "quartal" in c or "jahres" in c or "halbjahr" in c:
        return "quartalsbericht"
    if "vergleich" in c or "analyse" in c:
        return "daten-fakten"
    return "aktuelle-meldung"


def share_html(p, url, img):
    """Teilen-Leiste mit Symbolen: X (Text, Cashtag, Link; Bild ueber die Vorschaukarte), Facebook, LinkedIn, WhatsApp, Telegram, E-Mail,
    Link kopieren und Instagram-Story (9:16-Bild wird im Browser erzeugt und ueber das Teilen-Menue des Handys geteilt)."""
    page = BASE + url
    q = urllib.parse.quote
    ct = cashtag(p)
    tags = ["#Dividende", "#Aktien"] + (["#Quartalszahlen"] if p.get("category") == "Quartalszahlen" else [])
    x_text = p["title"] + "\n\n" + " ".join(([ct] if ct else []) + tags)
    lf = p.get("logo_file") or ""
    story = {"title": p["title"], "lines": kurz_lines(p.get("body_md", "")), "points": kurz_points(p.get("body_md", "")), "box": kurz_title(p.get("body_md", "")), "ct": ct, "img": img,
             "logo": ("../../" + lf) if lf and not lf.endswith(".mono.png") and os.path.exists(lf) else "", "cat": p.get("category", ""),
             "tpl": "../../assets/story-vorlagen/" + story_vorlage(p) + ".png"}
    if not p.get("story_image"):
        # Kein Foto als Story-Bild, wenn der Artikel einen Folienausschnitt aus der Unternehmenspraesentation hat (-f1, -f2 ...): der erste (Kennzahlen) wird genommen
        m_f = re.search(r"\(/?(assets/magazin/[^)\s]+-f1\.(?:png|jpg))\)", p.get("body_md", ""))
        if m_f and os.path.exists(m_f.group(1)):
            p = dict(p, story_image=m_f.group(1))
    if lf and os.path.basename(lf).startswith("combo-"): story["combo"] = True
    if p.get("story_logo_bg"): story["logo_bg"] = str(p["story_logo_bg"])
    # Kopfzeilen neben dem Logo selbst setzen (kurz, z. B. "Kurs: −8,8 %"), sonst kommen sie aus dem Kasten "Kurz gesagt"
    if p.get("story_kopf"): story["lines"] = [x.strip() for x in str(p["story_kopf"]).replace("\\n", "\n").split("\n") if x.strip()][:2]
    if p.get("story_image"):
        # In der Story steht das Logo schon da: den Firmennamen vor dem Doppelpunkt in der Ueberschrift nicht wiederholen
        mt = re.match(r"^([^:]{2,40}):\s+(\S.*)$", p["title"])
        if mt and (p.get("logo_file") or p.get("logo_name")):
            story["title"] = mt.group(2)[:1].upper() + mt.group(2)[1:]
    if p.get("story_image"):
        # Folie oder Grafik aus den Unterlagen des Unternehmens: wird in der Story vollstaendig (ohne Beschnitt) gezeigt
        story["img"] = "../../" + p["story_image"].lstrip("/"); story["fit"] = "contain"
    if p.get("story_chart"):
        # Fertig zusammengestelltes Kursbild (Kurs, Portrait, Name) unten in der Story
        story["chart"] = "../../" + p["story_chart"].lstrip("/")
    if p.get("story_portrait"):
        # Freigestelltes Portrait (PNG mit Transparenz) mit Zitat unten in der Story
        story["portrait"] = "../../" + p["story_portrait"].lstrip("/")
        story["quote"] = p.get("story_quote", ""); story["quote_by"] = p.get("story_quote_by", "")
        story["portrait_side"] = p.get("story_portrait_seite", ""); story["portrait_cut"] = p.get("story_portrait_schnitt", "")
    if p.get("story_kz"):
        # Kennzahlen-Block (KGV, Dividendenrendite, Ausschuettungsquote) aus data/kennzahlen.json: nur Werte, die vorhanden sind
        try:
            kz = json.load(open("data/kennzahlen.json", encoding="utf-8"))["werte"].get(str(p.get("logo_symbol") or ""), {})
            de = lambda v, u="": (("%.1f" % v).replace(".", ",") + u)
            rows = [[lab, de(kz[k], u)] for lab, k, u in (("KGV", "kgv", ""), ("Dividendenrendite", "rendite", " %"), ("Ausschüttungsquote", "ausschuettung", " %")) if isinstance(kz.get(k), (int, float))]
            if rows: story["kz"] = {"rows": rows, "stand": "Geschäftsjahr %s, Kurs vom %s" % (kz.get("gj", ""), "%s.%s.%s" % tuple(reversed(str(kz.get("datum", "")).split("-"))) if kz.get("datum") else "")}
        except Exception: pass
    if p.get("story_text"):
        # Fliesstext statt drei Punkten und ohne Headline (Vorlage der Redaktion, 03.11.2026)
        story["text"] = re.sub(r" (%|USD|Mrd\.|Mio\.)", "\u00a0\\1", p["story_text"].strip().replace("\\n", "\n")); story["para"] = True; story["title"] = ""
        if not p.get("story_image"):
            story["img"] = ""
    if p.get("story_quartal"):
        # Quartals-Story: Logo links oben, Gewinn und Umsatz mit Veraenderung rechts daneben, Bild oder Tabelle in der Mitte,
        # CEO unten rechts; der Text geht in die Zwischenablage (siehe assets/story.js, drawQuartal)
        try:
            story["quartal"] = json.loads(p["story_quartal"])
            story["tpl"] = "../../assets/story-vorlagen/quartalsbericht.png"
        except Exception:
            pass
    if p.get("typ") == "kurz":
        # Kurzmeldung: kein Kasten mit Kennzahlen, daher der Einleitungstext als Story-Text; ohne eigenes Foto bleibt das Bildfeld weg
        story["text"] = kurz_story_text(p.get("body_md", ""))
        story["ct"] = (story["ct"] + " · " if story["ct"] else "") + p["dt"].strftime("%d.%m.%Y")
        if not p.get("image") and not p.get("story_image"):
            story["img"] = ""
    links = [
        ("x", "Auf X teilen", "https://twitter.com/intent/tweet?text=" + q(x_text) + "&url=" + q(page)),
        ("facebook", "Auf Facebook teilen", "https://www.facebook.com/sharer/sharer.php?u=" + q(page)),
        ("linkedin", "Auf LinkedIn teilen", "https://www.linkedin.com/sharing/share-offsite/?url=" + q(page)),
        ("whatsapp", "Per WhatsApp senden", "https://wa.me/?text=" + q(p["title"] + " " + page)),
        ("telegram", "Per Telegram senden", "https://t.me/share/url?url=" + q(page) + "&text=" + q(p["title"])),
        ("mail", "Per E-Mail senden", "mailto:?subject=" + q(p["title"]) + "&body=" + q(p["description"] + "\n\n" + page)),
    ]
    h = '<div class="sharebar" id="teilen" data-url="%s" data-story="%s"><span class="sharelab">Teilen</span>' % (esc(page), esc(json.dumps(story, ensure_ascii=False)))
    h += '<button type="button" class="sharebtn ig js-ig" id="igshare" title="Als Instagram-Story teilen" aria-label="Als Instagram-Story teilen">%s</button>' % ICONS["instagram"]
    links.insert(0, ("threads", "Auf Threads teilen", "https://www.threads.com/intent/post?text=" + q(p["title"] + " " + page)))
    for k, label, href in links:
        h += '<a class="sharebtn %s" href="%s" target="_blank" rel="noopener nofollow" title="%s" aria-label="%s">%s</a>' % (k, esc(href), label, label, ICONS[k])
    h += '<button type="button" class="sharebtn js-cp" id="cpshare" title="Link kopieren" aria-label="Link kopieren">%s</button>' % ICONS["link"]
    h += '<span class="sharemsg" id="igmsg" role="status"></span></div>\n'
    return h


def _google_folgen():
    """Leiste unter jedem Artikel: Seite bei Google als bevorzugte Quelle hinzufuegen (offizieller Knopf von Google,
    wirkt in Suche, Discover und News). Google-News-Link nur, wenn google_news_url in tools/site.json steht."""
    try:
        news = json.load(open("tools/site.json", encoding="utf-8")).get("google_news_url", "")
    except Exception:
        news = ""
    h = ('<div class="gfolgen">'
         '<script async src="https://news.google.com/swg/js/v1/publisher.js"></script>'
         '<div google-add-preferred-source-btn></div>'
         '<noscript><a href="https://www.google.com/preferences/source?q=dividenden-rechner.de" rel="noopener nofollow" target="_blank">Als bevorzugte Quelle bei Google hinzufügen</a></noscript>')
    if news.startswith("https://"):
        h += '<a class="gfolgen-news" href="%s" rel="noopener nofollow" target="_blank">Bei Google News folgen</a>' % esc(news)
    return h + "</div>"


SHARE_JS = r"""<script src="../../assets/story.js"></script>
<script src="../../assets/kurse.js"></script>
<script>(function(){document.querySelectorAll(".sharebar").forEach(function(bar){var m=bar.querySelector(".sharemsg"),pg=bar.getAttribute("data-url"),S=JSON.parse(bar.getAttribute("data-story")||"{}"),cp=bar.querySelector(".js-cp"),ig=bar.querySelector(".js-ig");
if(cp)cp.onclick=async function(){try{await navigator.clipboard.writeText(pg);m.textContent="Link kopiert."}catch(e){m.textContent=pg}};
if(ig){ig.onclick=function(){window.StoryShare(S,m)};if(window.StoryPrepare)setTimeout(function(){window.StoryPrepare(S)},600)}})})();</script>"""


FESTE_WOCHENAUSBLICK = "wochenausblick"


def build_post(p, posts, ordner="news"):
    slug = p["slug"]; depth = 2; pre = "../" * depth
    url = f"{ordner}/{slug}/"
    url = p.get("canonical_url") or url                # feste Adresse (Wochenausblick): Canonical, Teilen, Strukturdaten
    img = p.get("image")
    if not img:
        img = f"assets/magazin/{slug}.png"
        if not os.path.exists(img): make_cover(img, p["title"], p["category"])
    img = img.lstrip("/")
    img_url = absu(img)
    body = md_to_html(p["body_md"], depth)
    body = re.sub(r'<h2 id="quellen">Quellen</h2>\s*(<ul>.*?</ul>)', r'<details class="quellen"><summary>Quellen</summary>\1</details>', body, count=1, flags=re.S)
    try:
        import energie_block as _EB
        _eb = _EB.block(p.get("logo_symbol"), pre)
    except Exception as _ex:
        _eb = ""; print("Energie-Block:", _ex)
    if _eb:
        body = body.replace('<details class="quellen">', _eb + '<details class="quellen">', 1) if '<details class="quellen">' in body else body + _eb
    body += '<p class="google-quelle"><a href="https://www.google.com/preferences/source?q=dividenden-rechner.de" rel="noopener" target="_blank">Bei Google als bevorzugte Quelle hinzufügen</a></p>'
    if p.get("youtube"):                               # Video vom eigenen YouTube-Kanal, lädt erst nach Klick (Datenschutz)
        vid = html.escape(p["youtube"].strip())
        yt = ('<figure class="yt-video" style="margin:1.4rem 0"><div data-yt="' + vid + '" style="position:relative;aspect-ratio:16/9;max-width:100%;'
              'background:#0f1a14;border-radius:10px;display:flex;align-items:center;justify-content:center;flex-direction:column;gap:.6rem;color:#fff;text-align:center;padding:1rem">'
              '<button type="button" onclick="var d=this.parentNode;d.innerHTML=\'<iframe src=&quot;https://www.youtube-nocookie.com/embed/\'+d.dataset.yt+\'?autoplay=1&quot; '
              'title=&quot;Video&quot; allow=&quot;autoplay; encrypted-media; picture-in-picture&quot; allowfullscreen style=&quot;position:absolute;inset:0;width:100%;height:100%;border:0;border-radius:10px&quot;></iframe>\'" '
              'style="font:600 1rem/1 inherit;background:#2f9e5b;color:#fff;border:0;border-radius:999px;padding:.9rem 1.4rem;cursor:pointer">▶ Video abspielen</button>'
              '<small style="opacity:.75;max-width:34rem">Beim Abspielen wird das Video von YouTube geladen. Dabei werden Daten an YouTube übertragen.</small></div>'
              '<figcaption style="font-size:.85rem;color:#5d6b78;margin-top:.4rem">' + html.escape(p.get("youtube_hinweis") or "Das Video zum Artikel auf unserem YouTube-Kanal") + ' · '
              '<a href="https://www.youtube.com/watch?v=' + vid + '" rel="noopener" target="_blank">Auf YouTube ansehen</a></figcaption></figure>')
        _yv = (p.get("youtube_vor") or "").strip()
        _mh = re.search(r"<h2[^>]*>\s*" + re.escape(_yv), body) if _yv else None
        if _mh: body = body[:_mh.start()] + yt + body[_mh.start():]
        else: body = re.sub(r"(<h2[ >])", yt + r"\1", body, count=1) if "<h2" in body else body + yt
    if p.get("instagram"):                             # eigener Instagram-Post, lädt erst nach Klick (Datenschutz)
        m_ig = re.search(r"instagram\.com/(?:p|reel)/([A-Za-z0-9_-]+)", p["instagram"])
        if m_ig:
            kind = "reel" if "/reel/" in p["instagram"] else "p"
            ig_id = html.escape(m_ig.group(1)); ig_url = html.escape(p["instagram"].split("?")[0])
            ig = ('<figure class="ig-post" style="margin:1.4rem 0"><div data-ig="' + ig_id + '" data-kind="' + kind + '" style="max-width:420px;border:1px solid #dfe5ea;border-radius:10px;'
                  'padding:1.1rem;text-align:center;background:#f7f9fa"><button type="button" onclick="var d=this.parentNode;d.style.padding=0;d.style.background=\'none\';'
                  'd.innerHTML=\'<iframe src=&quot;https://www.instagram.com/\'+d.dataset.kind+\'/\'+d.dataset.ig+\'/embed&quot; title=&quot;Instagram-Beitrag&quot; loading=&quot;lazy&quot; '
                  'style=&quot;width:100%;height:720px;border:0;border-radius:10px&quot; allowfullscreen></iframe>\'" '
                  'style="font:600 1rem/1 inherit;background:#2f9e5b;color:#fff;border:0;border-radius:999px;padding:.8rem 1.3rem;cursor:pointer">Instagram-Beitrag anzeigen</button>'
                  '<small style="display:block;margin-top:.7rem;color:#5d6b78">Beim Anzeigen wird der Beitrag von Instagram geladen. Dabei werden Daten an Instagram übertragen.</small></div>'
                  '<figcaption style="font-size:.85rem;color:#5d6b78;margin-top:.4rem">Unser Beitrag auf Instagram · <a href="' + ig_url + '" rel="noopener" target="_blank">Auf Instagram ansehen</a></figcaption></figure>')
            vor = (p.get("instagram_vor") or "").strip()
            mh = re.search(r"<h2[^>]*>\s*" + re.escape(vor), body) if vor else None
            body = body[:mh.start()] + ig + body[mh.start():] if mh else body + ig
    if p.get("pinterest"):                             # Pinterest-Pin (Video), laedt erst nach Klick (Datenschutz)
        m_pin = re.search(r"(\d{10,})", str(p["pinterest"]))
        if m_pin:
            pid = m_pin.group(1)
            pin = ('<figure class="pin-video" style="margin:1.4rem 0"><div data-pin="' + pid + '" style="max-width:420px;border:1px solid #dfe5ea;border-radius:10px;'
                   'padding:1.1rem;text-align:center;background:#f7f9fa"><button type="button" onclick="var d=this.parentNode;d.style.padding=0;d.style.background=\'none\';'
                   'd.innerHTML=\'<iframe src=&quot;https://assets.pinterest.com/ext/embed.html?id=\'+d.dataset.pin+\'&quot; title=&quot;Video auf Pinterest&quot; loading=&quot;lazy&quot; '
                   'height=&quot;714&quot; width=&quot;345&quot; scrolling=&quot;no&quot; style=&quot;max-width:100%;border:0&quot;></iframe>\'" '
                   'style="font:600 1rem/1 inherit;background:#2f9e5b;color:#fff;border:0;border-radius:999px;padding:.8rem 1.3rem;cursor:pointer">▶ Video anzeigen</button>'
                   '<small style="display:block;margin-top:.7rem;color:#5d6b78">Beim Anzeigen wird das Video von Pinterest geladen. Dabei werden Daten an Pinterest übertragen.</small></div>'
                   '<figcaption style="font-size:.85rem;color:#5d6b78;margin-top:.4rem">' + html.escape(p.get("pinterest_hinweis") or "Video auf Pinterest") + ' · '
                   '<a href="https://www.pinterest.com/pin/' + pid + '/" rel="noopener" target="_blank">Auf Pinterest ansehen</a></figcaption></figure>')
            pv = (p.get("pinterest_vor") or "").strip()
            mp = re.search(r"<h2[^>]*>\s*" + re.escape(pv), body) if pv else None
            body = body[:mp.start()] + pin + body[mp.start():] if mp else body + pin
    for _xs in ("", "2", "3"):                         # bis zu drei Beitraege auf X (x_beitrag, x_beitrag2, x_beitrag3), laden erst nach Klick (Datenschutz)
      if p.get("x_beitrag" + _xs):
          m_x = re.search(r"x\.com/([A-Za-z0-9_]+)/status/(\d+)|twitter\.com/([A-Za-z0-9_]+)/status/(\d+)", str(p["x_beitrag" + _xs]))
          if m_x:
              x_user = html.escape(m_x.group(1) or m_x.group(3)); x_id = m_x.group(2) or m_x.group(4)
              x_url = "https://x.com/" + x_user + "/status/" + x_id
              xb = ('<figure class="x-post" style="margin:1.4rem 0"><div data-x="' + x_id + '" style="max-width:520px;border:1px solid #dfe5ea;border-radius:10px;'
                    'padding:1.1rem;text-align:center;background:#f7f9fa"><button type="button" onclick="var d=this.parentNode;d.style.padding=0;d.style.background=\'none\';'
                    'd.innerHTML=\'<iframe src=&quot;https://platform.twitter.com/embed/Tweet.html?id=\'+d.dataset.x+\'&amp;lang=de&amp;dnt=true&quot; title=&quot;Beitrag auf X&quot; loading=&quot;lazy&quot; '
                    'style=&quot;width:100%;height:560px;border:0;border-radius:10px&quot; allowfullscreen></iframe>\'" '
                    'style="font:600 1rem/1 inherit;background:#2f9e5b;color:#fff;border:0;border-radius:999px;padding:.8rem 1.3rem;cursor:pointer">Beitrag auf X anzeigen</button>'
                    '<small style="display:block;margin-top:.7rem;color:#5d6b78">Beim Anzeigen wird der Beitrag von X geladen. Dabei werden Daten an X übertragen.</small></div>'
                    '<figcaption style="font-size:.85rem;color:#5d6b78;margin-top:.4rem">' + html.escape(p.get("x_hinweis" + _xs) or "Beitrag auf X") + ' · '
                    '<a href="' + x_url + '" rel="noopener" target="_blank">Auf X ansehen</a></figcaption></figure>')
              xv = (p.get("x_vor" + _xs) or "").strip()
              mx = re.search(r"<h2[^>]*>\s*" + re.escape(xv), body) if xv else None
              body = body[:mx.start()] + xb + body[mx.start():] if mx else body + xb
    hits = glossar.analyse(p, body)                    # Stichworte -> Erklaerartikel
    body = glossar.verlinke(body, hits, pre)
    n_words = words(body); mins = max(1, round(n_words / 200))
    # FAQ aus Überschriften "## Häufige Fragen" mit ### Frage
    faq = []
    m = re.search(r"<h2[^>]*>\s*Häufige Fragen\s*</h2>(.*)$", body, re.S)
    if m:
        for q, a in re.findall(r"<h3[^>]*>(.*?)</h3>\s*(.*?)(?=<h3|$)", m.group(1), re.S):
            faq.append((re.sub(r"<[^>]+>", "", q).strip(), re.sub(r"<[^>]+>", " ", a).strip()))
    author = p["author"]
    ld = [
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Start", "item": BASE},
            {"@type": "ListItem", "position": 2, "name": "Ranglisten" if p.get("typ") == "evergreen" else "News", "item": BASE + ("ranglisten/" if p.get("typ") == "evergreen" else "news/")},
            {"@type": "ListItem", "position": 3, "name": p["title"], "item": BASE + url}]},
        {"@context": "https://schema.org", "@type": "NewsArticle", "headline": p["title"][:110], "description": p["description"],
         "inLanguage": "de", "datePublished": iso(p["pub"]), "dateModified": iso(p["upd"]), "mainEntityOfPage": BASE + url,
         "image": [img_url], "articleSection": p["category"], "wordCount": n_words,
         "author": {"@type": "Organization" if "redaktion" in author.lower() else "Person", "name": SITE if "redaktion" in author.lower() else author, **({"url": BASE + "ueber-uns/"} if "redaktion" in author.lower() else {}), **({"url": p["author_url"]} if p.get("author_url") else {})},
         "publisher": {"@type": "Organization", "name": SITE, "logo": {"@type": "ImageObject", "url": BASE + CFG["publisher_logo"]}}}]
    if faq:
        ld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
    extra = '<meta property="article:published_time" content="%s">\n<meta property="article:modified_time" content="%s">\n<meta property="article:section" content="%s">\n' % (iso(p["pub"]), iso(p["upd"]), esc(p["category"]))
    extra += "".join('<script type="application/ld+json">%s</script>\n' % json.dumps(x, ensure_ascii=False) for x in ld)
    o = head(depth, (p.get("seo_title") or p["title"]), p["description"], url, "article", absu(make_share_card(p, slug, (p.get("share_image") or "").lstrip("/") or img)).replace("&", "&amp;"), extra) + nav_html(depth, "news") + "</nav></div></header>\n"
    o += f'<script src="{pre}assets/navigation.js"></script>\n<script src="{pre}assets/logos.js"></script>\n<script src="{pre}assets/fkearn.js"></script>\n<main class="wrap"><article class="post">\n'
    o += f'<nav class="crumbs" aria-label="Brotkrumen"><a href="{pre}">Start</a> › <a href="{pre}{'ranglisten' if p.get('typ') == 'evergreen' else 'news'}/">{'Ranglisten' if p.get('typ') == 'evergreen' else 'News'}</a> › <span aria-current="page">{esc(p["title"])}</span></nav>\n'
    o += f'<p class="kicker">{esc(p["category"])}</p>\n{logo_html(p)}{kurs_chip(p)}<p class="lead">{esc(p["description"])}</p>\n'
    upd = f' · Aktualisiert: <time datetime="{iso(p["upd"])}">{de_date(p["upd"])}</time>' if (p["upd"].date() > p["dt"].date() and not p.get("veroeffentlicht")) else ""
    o += '<div class="bylinerow">'
    o += f'<p class="byline">{('<strong><a href="' + pre + 'ueber-uns/">Aus der Redaktion</a></strong>') if 'redaktion' in author.lower() else 'Von <strong>' + esc(author) + '</strong>'} · {('Aktualisiert: ' if p.get("veroeffentlicht") else '')}<time datetime="{iso(p["dt"])}">{de_dt(p["dt"])}</time>{upd} · {mins} Min. Lesezeit</p>\n'
    o += _google_folgen() + '</div>\n'
    o += share_html(p, url, img if ext(img) else pre + img)
    alt = p.get("image_alt") or p["title"]
    cred = credit_html(p)
    cap = f'<figcaption>{cred}</figcaption>' if cred else ""
    kurz = p.get("typ") == "kurz"
    if not kurz or p.get("image"):
        o += (f'<figure class="cover kurzcover"><img src="{src(pre, img)}" alt="{esc(alt)}" loading="lazy">{cap}</figure>\n' if kurz else
              f'<figure class="cover"><img src="{src(pre, img)}" alt="{esc(alt)}" width="1200" height="675" fetchpriority="high">{cap}</figure>\n')
    o += nl_nach_absatz(body, NL_BOX.replace("@P@", pre)) + "\n"
    if kurz and p.get("quelle_url", "").startswith("http"):
        o += (f'<p class="kurzquelle">Quelle: <a href="{esc(p["quelle_url"])}" rel="noopener nofollow" target="_blank">{esc(p.get("quelle_name") or "Originalmeldung des Unternehmens")}</a></p>\n')
    o += glossar.box(hits, pre)
    bio = p.get("author_bio") or 'Die Redaktion von Dividenden-Rechner.de schreibt über Dividendenaktien, Kennzahlen und Steuerthemen für Privatanleger. Die Rechner und Auswertungen auf der Seite entstehen im eigenen Haus.'
    aimg = f'<img class="authorimg" src="{pre}{p["author_img"]}" alt="{esc(author)}" width="64" height="64" loading="lazy">' if p.get("author_img") else ""
    o += f'<aside class="authorbox{" hasimg" if aimg else ""}">{aimg}<div><strong>{esc(author)}</strong><p>{esc(bio)}</p><p>{KURZ_HINWEIS if kurz else "Bei Grafiken, Tabellen und Textentwürfen kommen KI-Werkzeuge zum Einsatz. Jeder Beitrag wird redaktionell geprüft und geht erst danach online."} <a href="{pre}ueber-uns/">Mehr über uns</a></p></div></aside>\n'
    if str(p.get("teilen_unten", "")).lower() in ("ja", "true", "1"):
        bar = share_html(p, url, img if ext(img) else pre + img)
        bar = re.sub(r' id="(teilen|igshare|cpshare|igmsg)"', "", bar).replace('class="sharebar"', 'class="sharebar sharebar-unten"', 1)
        o += bar
    fs = _sym_slug().get(re.sub(r"\.NE$", "", sym_norm(p)))
    if fs:
        o += (f'<aside class="related"><h2>Zur Firma</h2><ul><li><a href="{pre}dividende/{fs[1]}/">{esc(fs[0])}: Dividende, Kennzahlen und Vergleich mit ähnlichen Aktien</a></li></ul></aside>\n')
    if p.get("typ") == "evergreen":
        evs = [x for x in posts if x.get("typ") == "evergreen" and x["slug"] != slug]
        verw = [x for x in evs if x.get("region") == p.get("region")][:3] + [x for x in evs if x.get("gruppe") == p.get("gruppe") and x.get("region") != p.get("region")][:3]
        if verw:
            o += '<aside class="related"><h2>Weitere Ranglisten</h2><ul>\n' + "\n".join(f'<li><a href="{pre}ranglisten/{x["slug"]}/">{esc(x["title"])}</a></li>' for x in verw) + f'\n<li><a href="{pre}ranglisten/">Alle Ranglisten</a></li>\n</ul></aside>\n'
    others = [x for x in posts if x["slug"] != slug and x.get("typ") not in ("kurz", "evergreen")][:3]
    if p.get("typ") == "evergreen": others = []
    if others:
        o += '<aside class="related"><h2>Weitere Artikel</h2><ul>\n' + "\n".join(f'<li><a href="{pre}news/{x["slug"]}/">{esc(x["title"])}</a></li>' for x in others) + "\n</ul></aside>\n"
    o += (f'<aside class="note" style="background:#f0fdf4;border-left-color:#10b981"><strong>Passende Werkzeuge:</strong> Prüfe Aktien im <a href="{pre}aktien-hub/">Aktien-Hub</a>, '
          f'filtere mit dem <a href="{pre}screener/">Screener</a> oder rechne mit den <a href="{pre}">Rechnern</a>.</aside>\n')
    o += HINT + "\n</article></main>\n" + footer_html(depth) + "\n" + SHARE_JS + "\n</body>\n</html>\n"
    if ordner == "vorschau":
        o = re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex,nofollow">', o, count=1)
        o = o.replace('<main class="wrap"><article class="post">', '<main class="wrap"><p class="note" style="background:#fff7e6;border-left-color:#f59e0b"><strong>Vorschau:</strong> Dieser Artikel ist noch nicht veröffentlicht und nur auf der Testseite sichtbar. <a href="../">Alle Vorschau-Artikel</a></p><article class="post">', 1)
    os.makedirs(f"{ordner}/{slug}", exist_ok=True)
    open(f"{ordner}/{slug}/index.html", "w", encoding="utf-8").write(o)
    p["img"] = img; p["html"] = body; p["mins"] = mins; p["glossar_hits"] = [{k: h[k] for k in ("id", "url", "title")} for h in hits]
    return p

def logo_is_light(path):
    """True, wenn das Logo fast nur aus hellen Pixeln besteht (z. B. weisses Logo): dann dunkle Plakette."""
    try:
        from PIL import Image
        im = Image.open(path).convert("RGBA").resize((48, 48))
        px = [p for p in im.getdata() if p[3] > 128]
        if not px: return False
        lum = sum(0.299 * r + 0.587 * g + 0.114 * b for r, g, b, a in px) / len(px)
        return False        # keine dunkle Plakette mehr: weisse Logos werden in der Datei umgekehrt (tools/logo_check.py)
    except Exception:
        return False

def _kachel(lf):
    """Hintergrundfarbe, wenn das Logo eine dunkle Kachel mit eigenem Hintergrund ist (fuellt die Plakette ohne Rand), sonst None."""
    try:
        import logo_check
        return logo_check.kachel_farbe(lf)
    except Exception:
        return None

def card_logo(x, pre):
    if x.get("kein_logo"): return ""
    """Logo-Plakette links oben im Titelbild der Magazinkarten (immer vorhanden: Datei, sonst Buchstabe).
    Stil steht zusaetzlich inline, damit es auch mit einer alten, zwischengespeicherten site.css richtig sitzt."""
    base = "position:absolute;left:12px;top:12px;width:52px;height:52px;box-sizing:border-box;border-radius:12px;box-shadow:0 2px 10px rgba(0,0,0,.22);display:flex;align-items:center;justify-content:center;"
    lf = x.get("logo_file", "")
    if lf and os.path.exists(lf) and os.path.basename(lf).startswith("combo-"):
        return (f'<span class="mclogo combo" style="position:absolute;left:6px;top:6px;display:block;line-height:0;width:auto;height:auto;padding:0;background:none;box-shadow:none;border-radius:0"><img src="{pre}{esc(lf)}" alt="" height="64" loading="lazy" style="display:block;height:64px;width:auto;max-width:none"></span>')
    if lf and os.path.exists(lf):
        bgc = re.sub(r"[^#0-9A-Za-z]", "", str(x.get("story_logo_bg", "")))
        kc = None if bgc else _kachel(lf)
        return (f'<span class="mclogo" style="{base}padding:{0 if kc else 6}px;overflow:hidden;background:{bgc or kc or "#fff"}">'
                f'<img src="{pre}{esc(lf)}" alt="" width="40" height="40" loading="lazy" style="display:block;{"width:100%;height:100%;object-fit:cover" if kc else "max-width:100%;max-height:100%;object-fit:contain"}"></span>')
    name = re.sub(r"[^A-Za-z0-9]", "", x.get("title", "?")) or "?"
    return f'<span class="mclogo mcmono" style="{base}background:#2f9e5b;color:#fff;font-weight:800;font-size:24px">{esc(name[0].upper())}</span>'

def mini_logo(x, pre):
    if x.get("kein_logo"): return ""
    """Kleines Logo fuer die Archivliste (ohne Titelbild)."""
    lf = x.get("logo_file", "")
    if lf and os.path.exists(lf):
        kc = None if os.path.basename(lf).startswith("combo-") else _kachel(lf)
        cls = "arlogo combo" if os.path.basename(lf).startswith("combo-") else "arlogo"
        st = f' style="background:{kc};border-color:{kc};padding:0;overflow:hidden"' if kc else ""
        im = ' style="width:100%;height:100%;object-fit:cover"' if kc else ""
        return f'<span class="{cls}"{st}><img src="{pre}{esc(lf)}" alt="" loading="lazy"{im}></span>'
    name = re.sub(r"[^A-Za-z0-9]", "", x.get("title", "?")) or "?"
    return f'<span class="arlogo mono">{esc(name[0].upper())}</span>'


SEKTOR_DE = {"Industrials": "Industrie", "Health Care": "Gesundheit", "Information Technology": "Technologie", "Financials": "Finanzen",
             "Consumer Staples": "Basiskonsum", "Consumer Discretionary": "Zyklischer Konsum", "Energy": "Energie", "Utilities": "Versorger",
             "Materials": "Rohstoffe", "Real Estate": "Immobilien", "Communication Services": "Kommunikation"}
_UNI = None


def _universe():
    global _UNI
    if _UNI is None:
        _UNI = {"sym": {}, "man": {}}
        try:
            for f in json.load(open("data/universe.json", encoding="utf-8")).get("firmen", []):
                _UNI["sym"][f["sym"]] = (f.get("name", ""), SEKTOR_DE.get(f.get("sektor", ""), f.get("sektor", "")))
        except Exception: pass
        try: _UNI["man"] = json.load(open("data/branchen.json", encoding="utf-8")).get("branchen", {})
        except Exception: pass
    return _UNI


def sym_norm(x):
    s = re.sub(r"[^A-Za-z0-9.\-]", "", str(x.get("logo_symbol", "") or "")).upper()
    return re.sub(r"\.NE$", "", s)


def firma_of(x):
    n = (x.get("logo_name") or "").strip()
    if n: return n
    return _universe()["sym"].get(sym_norm(x), ("", ""))[0]


def branche_of(x):
    """Branche (11 Sektoren, deutsch): Kopfbereich 'branche' hat Vorrang, sonst S&P-500-Liste, sonst data/branchen.json."""
    if x.get("branche"): return str(x["branche"]).strip()
    u = _universe(); s = sym_norm(x)
    if s in u["man"]: return u["man"][s]
    if s in u["sym"]: return u["sym"][s][1]
    return ""


def relevanz_of(x):
    """Kurzes Relevanzmerkmal fuer Anleger. Kopfbereich 'relevanz' hat Vorrang ('keine' schaltet es ab), sonst einfache Regeln nur auf den Titel (lieber kein Merkmal als ein falsches)."""
    if "relevanz" in x and str(x["relevanz"]).strip():
        v = str(x["relevanz"]).strip(); return "" if v.lower() in ("keine", "nein", "-") else v
    t = x.get("title", "").lower()
    if re.search(r"dividende|ausschüttung", t):
        if re.search(r"dividende[^.]{0,40}(erh(ö|oe)ht|hebt|angehoben|steigt|um \d)|erh(ö|oe)ht[^.]{0,40}dividende|dividendenerhöhung|erhöhung der dividende", t): return "Dividende erhöht"
        if re.search(r"dividende[^.]{0,40}(senkt|gesenkt|kürzt|gekürzt|streicht|setzt aus|halbiert)|(senkt|kürzt|streicht)[^.]{0,40}dividende", t): return "Dividende gekürzt"
    if re.search(r"prognose|ausblick|gewinnziel|jahresziel|guidance", t):
        if re.search(r"(hebt|erhöht|angehoben|anheb|steigert)[^.]{0,60}(prognose|ausblick|gewinnziel|jahresziel)|(prognose|ausblick|gewinnziel|jahresziel)[^.]{0,40}(angehoben|erhöht|höher|angehoben)", t): return "Prognose angehoben"
        if re.search(r"(senkt|kappt|reduziert|streicht)[^.]{0,60}(prognose|ausblick|gewinnziel|jahresziel)|(prognose|ausblick|gewinnziel|jahresziel)[^.]{0,40}(gesenkt|gekappt|reduziert|gestrichen)", t): return "Prognose gesenkt"
    if re.search(r"aufspaltung|abspaltung|spin-off|übernimmt|übernahme|fusion|verkauft sein|verkauf des", t): return "Übernahme oder Umbau"
    if re.search(r"aktienrückkauf|rückkaufprogramm", t): return "Aktienrückkauf"
    if re.search(r"ceo-wechsel|neuer ceo|neue ceo|rücktritt|nachfolger", t): return "Führungswechsel"
    return ""


def rel_html(x):
    r = relevanz_of(x)
    if r == x.get("category"): r = ""
    return f' · <span class="rel">{esc(r)}</span>' if r else ""


RUBRIKEN = [("Quartalszahlen & Berichte", {"Quartalszahlen", "Zahlen", "Jahresbericht", "Halbjahreszahlen"}), ("Dividende", {"Dividende"}),
            ("Fusionen & Übernahmen", {"Übernahme", "Fusion & Übernahme", "Fusion"}), ("Kapitalmaßnahmen", {"Aktienrückkauf", "Kapitalmaßnahme", "Kapitalerhöhung", "Aktiensplit"}),
            ("Management", {"Management"}), ("Ausblick", {"Ausblick"}), ("Recht & Regulierung", {"Recht & Regulierung"}),
            ("Studien & Zulassungen", {"Studien & Zulassungen"})]
RUBRIK_OBEN = 3  # so viele Rubriken stehen direkt in der Leiste, der Rest unter "Sonstige"


def rubrik_of(cat):
    for n, cs in RUBRIKEN:
        if cat in cs: return n
    return "Weitere Meldungen"


def rubrik_html(posts, pre):
    """Filterleiste: Rubriken, Watchlist und Suchfeld (Firma oder Branche) als Textleiste; die Ergebnisse zeigt ein kleines Skript im Browser."""
    kurz_n = sum(1 for x in posts if x.get("typ") == "kurz")
    cnt = {}
    for x in posts: cnt[rubrik_of(x["category"])] = cnt.get(rubrik_of(x["category"]), 0) + 1
    names = [n for n, _ in RUBRIKEN if n in cnt] + (["Weitere Meldungen"] if "Weitere Meldungen" in cnt else [])
    data = [{"s": x["slug"], "t": x["title"], "r": rubrik_of(x["category"]), "c": x["category"], "d": de_dt_kurz(x["dt"]),
             "f": firma_of(x), "y": sym_norm(x), "b": branche_of(x), "v": relevanz_of(x),
             "l": (pre + x["logo_file"]) if x.get("logo_file") and os.path.exists(x["logo_file"]) and not x["logo_file"].endswith(".mono.png") else ""} for x in posts]
    top = [n for n, _ in RUBRIKEN[:RUBRIK_OBEN] if n in cnt]
    sub = [n for n, _ in RUBRIKEN[RUBRIK_OBEN:] if n in cnt] + (["Weitere Meldungen"] if "Weitere Meldungen" in cnt else [])
    h = '<nav class="rubriken" aria-label="Nach Rubrik filtern"><button type="button" class="rb on" data-r="">Alle</button>'
    h += '<button type="button" class="rb" data-r="__rel">Wichtig für Anleger</button>'
    h += '<button type="button" class="rb" data-r="__wl">Watchlist</button>'
    if kurz_n: h += '<a class="rb rkurz" href="#kurzmeldungen" style="text-decoration:none;display:inline-block">Kurzmeldungen ↓</a>'
    h += "".join('<button type="button" class="rb" data-r="%s">%s</button>' % (esc(n), esc(n)) for n in top)
    h += '<button type="button" class="rb" id="rmore" aria-expanded="false">Sonstige ▾</button>' if sub else ""
    h += ('<span class="rsw"><button type="button" class="rb rlupe" id="rlupe" aria-label="Nach Firma oder Branche suchen" title="Suchen">'
          '<svg viewBox="0 0 20 20" width="15" height="15" aria-hidden="true"><circle cx="8.5" cy="8.5" r="5.5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M13 13l4.5 4.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button>'
          '<input type="search" id="rsin" class="rsin" placeholder="Artikel suchen: Firma, Branche, Stichwort" autocomplete="off" aria-label="Artikel suchen"></span></nav>\n')
    h += ('<nav class="rubriken rsub" id="rsub" aria-label="Weitere Rubriken" hidden>' + "".join('<button type="button" class="rb" data-r="%s">%s</button>' % (esc(n), esc(n)) for n in sub) + '</nav>\n') if sub else ""
    h += '<ul id="rsug" class="rsug" hidden></ul>\n<div id="catres" hidden></div>\n<script type="application/json" id="magdata">%s</script>\n' % json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    h += """<script>(function(){var d=JSON.parse(document.getElementById("magdata").textContent),bs=document.querySelectorAll(".rb[data-r]"),res=document.getElementById("catres"),inp=document.getElementById("rsin"),lupe=document.getElementById("rlupe"),sug=document.getElementById("rsug"),mn;
function e(s){return String(s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function norm(s){return String(s||"").toLowerCase().replace(/ä/g,"ae").replace(/ö/g,"oe").replace(/ü/g,"ue").replace(/ß/g,"ss").replace(/[^a-z0-9 ]/g,"")}
function wl(){try{var a=JSON.parse(localStorage.getItem("wl")||"null");if(Array.isArray(a))return a.filter(function(x){return x&&x.s}).map(function(x){return String(x.s).toUpperCase()})}catch(_){}return[]}
function show(h,l,msg){mn=document.getElementById("magmain");mn.hidden=true;res.hidden=false;
res.innerHTML='<h2 class="mag-more-h">'+e(h)+'</h2>'+(l.length?'<ul class="mag-archiv">'+l.map(function(x){return '<li><a href="'+e(x.s)+'/"><span class="arlogo">'+(x.l?'<img src="'+e(x.l)+'" alt="" loading="lazy">':e(x.t.charAt(0)))+'</span><span class="artx"><span class="kicker">'+e(x.c)+' · '+e(x.d)+(x.v&&x.v!==x.c?' · <span class="rel">'+e(x.v)+'</span>':'')+'</span><strong>'+e(x.t)+'</strong></span></a></li>'}).join("")+'</ul>':'<p class="rmsg">'+(msg||"Keine Artikel gefunden.")+'</p>')}
var more=document.getElementById("rmore"),subn=document.getElementById("rsub");
function inSub(r){return !!(subn&&subn.querySelector('[data-r="'+r+'"]'))}
function mark(r){Array.prototype.forEach.call(bs,function(b){b.classList.toggle("on",b.getAttribute("data-r")===r)});if(more){more.classList.toggle("on",inSub(r));if(inSub(r)){subn.hidden=false;more.setAttribute("aria-expanded","true")}}}
if(more)more.onclick=function(){subn.hidden=!subn.hidden;more.setAttribute("aria-expanded",String(!subn.hidden))};
function hist(h){try{history.replaceState(null,"",h?h:location.pathname)}catch(_){}}
function go(r,push){mark(r);sug.hidden=true;mn=document.getElementById("magmain");
if(!r){res.hidden=true;mn.hidden=false;if(push)hist("");return}
if(r==="__rel"){show("Wichtig für Anleger",d.filter(function(x){return x.v}),"");if(push)hist("#rel");return}
if(r==="__wl"){var w=wl();if(!w.length){show("Meine Watchlist",[],'Deine Watchlist ist leer. Im <a href="../aktien-hub/">Aktien-Hub</a> kannst du Aktien mit ＋ speichern, dann erscheinen ihre Nachrichten hier.')}else{show("Meine Watchlist",d.filter(function(x){return x.y&&w.some(function(s){return s===x.y||s.split(".")[0]===x.y.split(".")[0]})}),"Zu deinen "+w.length+" Aktien gibt es noch keine Nachricht.")}if(push)hist("#watchlist");return}
show(r,d.filter(function(x){return x.r===r}));if(push)hist("#rubrik="+encodeURIComponent(r))}
function byFirma(n){mark("");show(n,d.filter(function(x){return x.f===n}));hist("#firma="+encodeURIComponent(n))}
function byBranche(n){mark("");show("Branche: "+n,d.filter(function(x){return x.b===n}));hist("#branche="+encodeURIComponent(n))}
function frei(q){var k=norm(q);if(!k)return;mark("");show("Suche: "+q,d.filter(function(x){return norm(x.f+" "+x.t+" "+x.b+" "+x.y).indexOf(k)>=0}));hist("")}
var sel=-1,items=[];
function suggest(){var k=norm(inp.value);if(!k){sug.hidden=true;items=[];return}
var F={},B={};d.forEach(function(x){if(x.f)F[x.f]=(F[x.f]||0)+1;if(x.b)B[x.b]=(B[x.b]||0)+1});
var fs=Object.keys(F).filter(function(n){return norm(n).indexOf(k)>=0}).sort(function(a,b){var pa=norm(a).indexOf(k)===0?0:1,pb=norm(b).indexOf(k)===0?0:1;return pa-pb||a.localeCompare(b)}).slice(0,6).map(function(n){return{t:"f",n:n,c:F[n]}});
var bsx=Object.keys(B).filter(function(n){return norm(n).indexOf(k)>=0}).slice(0,3).map(function(n){return{t:"b",n:n,c:B[n]}});
items=fs.concat(bsx);var qn=d.filter(function(x){return norm(x.f+" "+x.t+" "+x.b+" "+x.y).indexOf(k)>=0}).length;if(qn)items.push({t:"q",n:inp.value.trim(),c:qn});sel=-1;
sug.innerHTML=items.map(function(x,i){return '<li data-i="'+i+'"><span class="rst">'+(x.t==="f"?"Firma":x.t==="q"?"Artikel":"Branche")+'</span> '+e(x.n)+' <span class="rsc">'+x.c+'</span></li>'}).join("");sug.hidden=!items.length}
function pick(i){var x=items[i];if(!x)return;inp.value=x.n;sug.hidden=true;x.t==="f"?byFirma(x.n):x.t==="q"?frei(x.n):byBranche(x.n)}
lupe.onclick=function(){var open=document.querySelector(".rsw").classList.toggle("open");if(open){inp.focus()}else{inp.value="";sug.hidden=true}};
inp.oninput=suggest;
inp.onkeydown=function(ev){if(ev.key==="ArrowDown"){sel=Math.min(items.length-1,sel+1)}else if(ev.key==="ArrowUp"){sel=Math.max(0,sel-1)}else if(ev.key==="Enter"){ev.preventDefault();if(sel>=0)pick(sel);else if(items.length===1)pick(0);else{sug.hidden=true;frei(inp.value)}return}else if(ev.key==="Escape"){sug.hidden=true;return}else return;
Array.prototype.forEach.call(sug.children,function(li,i){li.classList.toggle("on",i===sel)});ev.preventDefault()};
sug.onmousedown=function(ev){var li=ev.target.closest("li");if(li)pick(+li.getAttribute("data-i"))};
Array.prototype.forEach.call(bs,function(b){b.onclick=function(){inp.value="";go(b.getAttribute("data-r"),true)}});
document.addEventListener("DOMContentLoaded",function(){var h=location.hash,m;
if(m=/#rubrik=([^&]+)/.exec(h))go(decodeURIComponent(m[1]),false);else if(h==="#rel")go("__rel",false);else if(h==="#watchlist")go("__wl",false);
else if(m=/#firma=([^&]+)/.exec(h)){document.querySelector(".rsw").classList.add("open");inp.value=decodeURIComponent(m[1]);byFirma(inp.value)}
else if(m=/#branche=([^&]+)/.exec(h)){document.querySelector(".rsw").classList.add("open");inp.value=decodeURIComponent(m[1]);byBranche(inp.value)}})})();</script>
"""
    return h


def write_ranglisten_index(evs):
    """Uebersicht /ranglisten/: alle Evergreen-Listen nach Gruppe (Front matter: gruppe, region)."""
    if not evs:
        if os.path.isdir("ranglisten"):
            for f in ("ranglisten/index.html",):
                if os.path.exists(f): os.remove(f)
        return
    depth = 1; pre = "../"; url = "ranglisten/"
    title = "Ranglisten: Beste Dividendenaktien nach Land und Kennzahl"
    desc = "Top-10-Listen zu Dividendenaktien aus den USA, Europa und Japan: beste Werte, höchste Rendite, Dividendenwachstum, Umsatzwachstum, Monatszahler und mehr, laufend aus den Hub-Daten berechnet."
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc, "url": BASE + url, "inLanguage": "de",
          "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i, "url": f'{BASE}ranglisten/{x["slug"]}/', "name": x["title"]} for i, x in enumerate(evs, 1)]}}
    extra = '<script type="application/ld+json">%s</script>\n' % json.dumps(ld, ensure_ascii=False)
    o = head(depth, title, desc, url, "website", BASE + "assets/logo.png", extra) + nav_html(depth, "") + "</nav></div></header>\n"
    o += f'<script src="{pre}assets/navigation.js"></script>\n<script src="{pre}assets/logos.js"></script>\n<main class="wrap">\n'
    o += f'<nav class="crumbs" aria-label="Brotkrumen"><a href="{pre}">Start</a> › <span aria-current="page">Ranglisten</span></nav>\n<h1>Ranglisten für Dividendenaktien</h1>\n'
    o += (f'<p class="lead">{len(evs)} Top-Listen aus dem Aktien-Hub: Welche Dividendenaktien aus den USA, Europa und Japan haben die höchste Rendite, '
          'das stärkste Dividendenwachstum oder das größte Umsatzwachstum? Jede Firma bekommt eine kurze Einordnung mit Geschäftsmodell, letztem Jahr und den letzten fünf Jahren.</p>\n')
    # Ganz oben: Sieben-Punkte-Check mit den YouTube-Videos (eigene Seite unter fortgeschrittene/aktien-checkliste/)
    try:
        spa = json.load(open("data/sieben-punkte.json", encoding="utf-8"))["aktien"]
        nv = sum(1 for a in spa if a.get("video"))
        bild = '<span class="rl-bild"><img src="../assets/magazin/sieben-punkte-check-videos.jpg" alt="" width="160" height="90" loading="lazy"></span>' if os.path.exists("assets/magazin/sieben-punkte-check-videos.jpg") else '<span class="rl-bild rl-ohne" aria-hidden="true"></span>'
        o += ('<section class="rl-gruppe" aria-labelledby="rl-sieben-punkte-check"><h2 id="rl-sieben-punkte-check">Sieben-Punkte-Check mit Videos</h2>\n<ul class="rl-liste">\n'
              f'<li><a href="../fortgeschrittene/aktien-checkliste/">{bild}<span class="rl-text"><strong>Sieben-Punkte-Check: Die Rangliste</strong>'
              f'<span class="rl-desc">{len(spa)} Dividendenaktien nach sieben Kriterien mit je 0 bis 3 Punkten bewertet, {nv} davon mit Video auf YouTube.</span></span></a></li>\n</ul></section>\n')
    except Exception:
        pass
    gruppen = {}
    for x in evs: gruppen.setdefault(x.get("gruppe") or "Weitere", []).append(x)
    reihenfolge = ["Die Besten", "Rendite und Sicherheit", "Wachstum", "Aristokraten und Kings", "Die Größten", "Günstig und profitabel", "Zahlrhythmus"]
    for g in reihenfolge + [k for k in gruppen if k not in reihenfolge]:
        if g not in gruppen: continue
        o += f'<section class="rl-gruppe" aria-labelledby="rl-{esc(g).lower().replace(" ", "-")}"><h2 id="rl-{esc(g).lower().replace(" ", "-")}">{esc(g)}</h2>\n<ul class="rl-liste">\n'
        for x in sorted(gruppen[g], key=lambda y: y["file"]):
            bild = (f'<span class="rl-bild"><img src="{src(pre, x["img"])}" alt="" width="160" height="90" loading="lazy"></span>' if x.get("img") else '<span class="rl-bild rl-ohne" aria-hidden="true"></span>')
            kurz = re.sub(r"\s+", " ", str(x.get("description") or "")).strip()
            kurz = re.sub(r"^[^:]{0,90}:\s*", "", kurz); kurz = re.sub(r"\s*Stand [A-Za-zäÄ]+ \d{4}\.?$", "", kurz)
            if len(kurz) > 150: kurz = kurz[:147].rsplit(" ", 1)[0] + " …"
            o += (f'<li><a href="{x["slug"]}/">{bild}<span class="rl-text"><strong>{esc(x["title"])}</strong>'
                  f'<span class="rl-desc">{esc(kurz)}</span></span></a></li>\n')
        o += '</ul></section>\n'
    o += HINT + "\n</main>\n" + footer_html(depth) + "\n</body>\n</html>\n"
    os.makedirs("ranglisten", exist_ok=True)
    open("ranglisten/index.html", "w", encoding="utf-8").write(o)


def build_index(posts):
    depth = 1; pre = "../"; url = "news/"
    title = "News: Dividenden, Kennzahlen und Steuern erklärt"
    desc = "Analysen, Erklärstücke und Einordnungen zu Dividendenaktien, Kennzahlen, Quellensteuer und Depot, geschrieben für Privatanleger in Deutschland."
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc, "url": BASE + url, "inLanguage": "de",
          "hasPart": [{"@type": "Article", "headline": x["title"], "url": f'{BASE}news/{x["slug"]}/', "datePublished": iso(x["dt"])} for x in posts[:20]]}
    extra = '<script type="application/ld+json">%s</script>\n' % json.dumps(ld, ensure_ascii=False)
    default_img = absu(posts[0]["img"]) if posts else BASE + "assets/logo.png"
    o = head(depth, title, desc, url, "website", default_img, extra) + nav_html(depth, "news") + "</nav></div></header>\n"
    o += f'<script src="{pre}assets/navigation.js"></script>\n<script src="{pre}assets/logos.js"></script>\n<main class="wrap">\n'
    o += f'<nav class="crumbs" aria-label="Brotkrumen"><a href="{pre}">Start</a> › <span aria-current="page">News</span></nav>\n<h1>News</h1>\n'
    # Aufmacher: Standard ist der neueste Artikel; mit "aufmacher: ja" im Kopfbereich wird ein Artikel vom selben oder vom Vortag wie der neueste zum Hauptthema (aeltere Artikel nie)
    # Evergreen-Ratgeber (typ: evergreen) sind nie Thema des Tages, sonst stehen sie als Aufmacher oben
    longp = [x for x in posts if x.get("typ") not in ("kurz", "evergreen")] or posts
    hero = longp[0]
    for x in longp:
        if x.get("aufmacher", "").lower() in ("ja", "true", "1", "yes") and (posts[0]["dt"].date() - x["dt"].date()).days <= 1:
            hero = x; break
    kurz_posts = [x for x in posts if x.get("typ") == "kurz"]
    rest = [x for x in posts if x is not hero and x.get("typ") != "kurz"]
    side, grid, archiv = rest[:4], rest[4:12], rest[12:]
    o += rubrik_html(posts, pre) + '<div id="magmain">\n'
    o += (f'<section class="mag-top" aria-label="Thema des Tages"><a class="mag-hero" href="{hero["slug"]}/"><div class="mcwrap" style="position:relative;margin:0"><img class="mcover" src="{src(pre, hero["img"])}" alt="{esc(hero.get("image_alt") or hero["title"])}" width="1200" height="675" fetchpriority="high">{card_logo(hero, pre)}</div>'
          f'<div class="mag-hero-body"><p class="kicker"><span class="mag-badge">Thema des Tages</span> {esc(hero["category"])} · {de_dt_kurz(hero["dt"])}{rel_html(hero)}</p><h2>{esc(hero["title"])}</h2><p class="mag-lead">{esc(hero["description"])}</p><span class="mag-more">Artikel lesen →</span></div></a>\n')
    if side:
        o += '<aside class="mag-side" aria-label="Weitere aktuelle Artikel"><h2>Außerdem aktuell</h2><ul>\n'
        for x in side:
            o += (f'<li><a href="{x["slug"]}/"><span class="mag-thumb"><img src="{src(pre, x["img"])}" alt="{esc(x.get("image_alt") or x["title"])}" width="120" height="68" loading="lazy">{card_logo(x, pre)}<span class="kicker"><b>{esc(x["category"])}</b>{de_dt_kurz(x["dt"])}</span></span><strong>{esc(x["title"])}</strong></a></li>\n')
        o += '</ul></aside>\n'
    o += '</section>\n'
    if grid:
        o += '<h2 class="mag-more-h">Weitere Artikel</h2>\n<div class="cards magcards">\n'
        for x in grid:
            o += (f'<a class="card" href="{x["slug"]}/"><div class="mcwrap" style="position:relative;margin:0"><img class="mcover" src="{src(pre, x["img"])}" alt="{esc(x.get("image_alt") or x["title"])}" width="1200" height="675" loading="lazy">{card_logo(x, pre)}</div>'
                  f'<p class="kicker">{esc(x["category"])} · {de_dt_kurz(x["dt"])}</p><h3>{esc(x["title"])}</h3><p>{esc(x["description"])}</p></a>\n')
    if grid: o += '</div>\n'
    if archiv:
        o += f'<details class="mag-aelter"><summary><span class="mag-more-h">Ältere Meldungen</span> <span class="mag-aelter-n">{len(archiv)}</span></summary>\n<ul class="mag-archiv">\n'
        for x in archiv:
            o += (f'<li><a href="{x["slug"]}/">{mini_logo(x, pre)}<span class="artx"><span class="kicker">{esc(x["category"])} · {de_dt_kurz(x["dt"])}{rel_html(x)}</span>'
                  f'<strong>{esc(x["title"])}</strong></span></a></li>\n')
        o += '</ul></details>\n'
    if kurz_posts:
        # Kurzmeldungen kompakt (11.11.2026): sechs sichtbar, bis zu 18 weitere erst nach Antippen
        def kurz_li(x):
            return (f'<li><a href="{x["slug"]}/">{mini_logo(x, pre)}<span class="artx"><span class="kicker">{esc(x["category"])} · {de_dt_kurz(x["dt"])}{rel_html(x)}</span>'
                    f'<strong>{esc(x["title"])}</strong></span></a></li>\n')
        o += '<h2 class="mag-more-h" id="kurzmeldungen" style="scroll-margin-top:80px">Kurzmeldungen</h2>\n<ul class="mag-archiv mag-kurz">\n' + "".join(kurz_li(x) for x in kurz_posts[:6]) + '</ul>\n'
        mehr = kurz_posts[6:24]
        if mehr:
            o += ('<details class="mag-kurz-mehr"><summary>Weitere Kurzmeldungen</summary>\n<ul class="mag-archiv mag-kurz">\n'
                  + "".join(kurz_li(x) for x in mehr) + '</ul></details>\n')
    o += '</div>\n'
    o += '<p class="meta"><a href="feed.xml">RSS-Feed abonnieren</a></p>\n' + HINT + "\n</main>\n" + footer_html(depth) + "\n</body>\n</html>\n"
    open("news/index.html", "w", encoding="utf-8").write(o)

def build_feed(posts):
    now = email.utils.format_datetime(datetime.datetime.now(datetime.timezone.utc))
    items = ""
    for x in posts[:30]:
        link = f'{BASE}news/{x["slug"]}/'
        content = re.sub(r'(href|src)="(\.\./)+', lambda m: f'{m.group(1)}="{BASE}', x["html"])
        pub = email.utils.format_datetime(x["dt"].replace(tzinfo=ZoneInfo("Europe/Berlin")))
        items += (f'<item><title>{esc(x["title"])}</title><link>{link}</link><guid isPermaLink="true">{link}</guid><pubDate>{pub}</pubDate>'
                  f'<category>{esc(x["category"])}</category><dc:creator>{esc(x["author"])}</dc:creator><description>{esc(x["description"])}</description>'
                  f'<enclosure url="{absu(x["img"]).replace("&", "&amp;")}" type="image/{"png" if x["img"].lower().split("?")[0].endswith("png") else "jpeg"}" length="0"/>'
                  f'<content:encoded><![CDATA[{content}]]></content:encoded></item>\n')
    feed = (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
            f'<channel><title>{esc(SITE)}: News</title><link>{BASE}news/</link><description>Dividenden, Kennzahlen und Steuern erklärt</description><language>de-DE</language>'
            f'<lastBuildDate>{now}</lastBuildDate><atom:link href="{BASE}news/feed.xml" rel="self" type="application/rss+xml"/>\n{items}</channel></rss>\n')
    open("news/feed.xml", "w", encoding="utf-8").write(feed)

def patch_sitemap(posts):
    s = open("sitemap.xml", encoding="utf-8").read()
    s = re.sub(r"<url><loc>%s(news|ranglisten)/[^<]*</loc>.*?</url>\n?" % re.escape(BASE), "", s)
    s = re.sub(r"<url><loc>%saktien-hub/energie-markt/</loc>.*?</url>\n?" % re.escape(BASE), "", s)
    add = f"<url><loc>{BASE}news/</loc><lastmod>{posts[0]['upd'].date()}</lastmod><priority>0.8</priority></url>\n" if posts else ""
    if os.path.exists("aktien-hub/energie-markt/index.html"): add += f"<url><loc>{BASE}aktien-hub/energie-markt/</loc><lastmod>{datetime.date.today()}</lastmod><priority>0.7</priority></url>\n"
    evs = [x for x in posts if x.get("typ") == "evergreen"]
    if evs: add += f"<url><loc>{BASE}ranglisten/</loc><lastmod>{evs[0]['upd'].date()}</lastmod><priority>0.7</priority></url>\n"
    for x in posts:
        if x.get("canonical_url"): add += f"<url><loc>{BASE}{x['canonical_url']}</loc><lastmod>{x['upd'].date()}</lastmod><priority>0.8</priority></url>\n"; continue
        add += f"<url><loc>{BASE}{'ranglisten' if x.get('typ') == 'evergreen' else 'news'}/{x['slug']}/</loc><lastmod>{x['upd'].date()}</lastmod><priority>0.8</priority></url>\n"
    s = s.replace("</urlset>", add + "</urlset>")
    open("sitemap.xml", "w", encoding="utf-8").write(s)

def patch_news_sitemap(posts):
    """Google-News-Sitemap: nur echte News der letzten 2 Tage (keine Vorschau, Ratgeber, Ranglisten)."""
    nicht = {"ratgeber", "grundlagen", "wissen", "steuer"}
    jetzt = datetime.datetime.now(ZoneInfo("Europe/Berlin")).replace(tzinfo=None)
    out = []
    for x in posts:
        if x.get("typ") == "evergreen" or x.get("vorschau") or x.get("draft") or x.get("canonical_url"): continue
        if (x.get("category") or "").lower() in nicht: continue
        if not (datetime.timedelta(0) <= jetzt - x["dt"].replace(tzinfo=None) <= datetime.timedelta(days=2)): continue
        out.append(f"<url><loc>{BASE}news/{x['slug']}/</loc><news:news><news:publication><news:name>Dividenden-Rechner</news:name><news:language>de</news:language></news:publication>"
                   f"<news:publication_date>{iso(x['dt'])}</news:publication_date><news:title>{esc(x['title'])}</news:title></news:news></url>")
    s = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n'
         + "\n".join(out[:1000]) + ("\n" if out else "") + "</urlset>\n")
    open("sitemap-news.xml", "w", encoding="utf-8").write(s)
    r = open("robots.txt", encoding="utf-8").read()
    if "sitemap-news.xml" not in r:
        open("robots.txt", "w", encoding="utf-8").write(r.rstrip("\n") + f"\nSitemap: {BASE}sitemap-news.xml\n")

def patch_llms(posts):
    s = open("llms.txt", encoding="utf-8").read()
    s = re.sub(r"- \[[^\]]*\]\(%s(news|ranglisten)/[^)]*\)[^\n]*\n" % re.escape(BASE), "", s)
    evs = [x for x in posts if x.get("typ") == "evergreen"]
    add = "".join(f"- [{x['title']}]({BASE}ranglisten/{x['slug']}/): {x['description']}\n" for x in evs)
    if evs: add = f"- [Ranglisten: Beste Dividendenaktien nach Land und Kennzahl]({BASE}ranglisten/)\n" + add
    posts = [x for x in posts if x.get("typ") != "evergreen"]
    add += "".join(f"- [{x['title']}]({BASE}news/{x['slug']}/): {x['description']}\n" for x in posts)
    if posts: add = f"- [News: Artikel zu Dividenden, Kennzahlen und Steuern]({BASE}news/)\n" + add
    s = s.replace("\n## Hinweis", "\n" + add + "\n## Hinweis", 1) if "\n## Hinweis" in s else s + "\n" + add
    open("llms.txt", "w", encoding="utf-8").write(s)

def patch_home(posts):
    p = "index.html"; s = open(p, encoding="utf-8").read()
    block = ""
    if posts:
        block = ('<section class="home-mag" id="magazin"><h2>Neu in den News</h2><p class="sub">Quartalszahlen verständlich erklärt, mit Kurzfassung in drei Punkten.</p>\n<div class="cards magcards">\n')
        for x in posts[:3]:
            block += (f'<a class="card" href="news/{x["slug"]}/"><div class="mcwrap" style="position:relative;margin:0"><img class="mcover" src="{src("", x["img"])}" alt="{esc(x.get("image_alt") or x["title"])}" width="1200" height="675" loading="lazy">{card_logo(x, "")}</div>'
                      f'<p class="kicker">{esc(x["category"])} · {de_dt_kurz(x["dt"])}</p><h3>{esc(x["title"])}</h3></a>\n')
        block += '</div>\n<p class="more"><a href="news/">Alle Artikel in den News →</a></p></section>\n'
    feed = '<link rel="alternate" type="application/rss+xml" title="Dividenden-Rechner: News" href="news/feed.xml">'
    if 'type="application/rss+xml"' not in s:
        s = s.replace('<link rel="canonical"', feed + '\n<link rel="canonical"', 1)
    mk = "<!-- magazin-neu -->"
    if mk not in s:
        s = s.replace('<section class="home-more">', mk + "\n" + mk.replace("neu", "ende") + '\n<section class="home-more">', 1)
    s = re.sub(r"<!-- magazin-neu -->.*?<!-- magazin-ende -->", lambda m: mk + "\n" + block + "<!-- magazin-ende -->", s, flags=re.S)
    css = ('<style id="mag-css">.home-mag .mcover{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:cover}'
           '.home-mag .card{padding:0;overflow:hidden}.home-mag .card>*:not(.mcover){margin-left:16px;margin-right:16px}'
           '.home-mag .kicker{margin-top:12px;margin-bottom:4px;font-size:13px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:#1a7a45}'
           '.home-mag .card p:last-child{margin-bottom:16px}</style>')
    if 'id="mag-css"' not in s: s = s.replace("</head>", css + "\n</head>", 1)
    open(p, "w", encoding="utf-8").write(s)

MAGCSS = ('<style id="mag-css">.home-mag .magcards{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}'
          '.home-mag .mcover{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:cover}'
          '.home-mag .card{display:block;padding:0;overflow:hidden;text-decoration:none;color:inherit;border:1px solid #e3e8ee;border-radius:12px;background:#fff}'
          '.home-mag .card>*:not(.mcover){margin-left:16px;margin-right:16px}'
          '.home-mag .card h3{margin-top:4px;font-size:18px;line-height:1.3}.home-mag .card p{font-size:15px;color:#3d4955}'
          '.home-mag .kicker{margin-top:12px;margin-bottom:4px;font-size:13px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:#1a7a45}'
          '.home-mag .card p:last-child{margin-bottom:16px}</style>')

def write_mag_index(posts):
    """data/magazin.json: damit die News-Seite zu Meldungen auf passende Artikel verlinken kann."""
    items = [{"slug": x["slug"], "title": x["title"], "sym": re.sub(r"[^A-Za-z0-9.\-]", "", x.get("logo_symbol", "")), "date": iso(x["dt"])} for x in posts]
    os.makedirs("data", exist_ok=True)
    open("data/magazin.json", "w", encoding="utf-8").write(json.dumps({"items": items}, ensure_ascii=False, indent=1))


def patch_news(posts):
    """Neue Magazin-Artikel ganz oben auf der News-Seite."""
    p = "unternehmensmeldungen/index.html"
    if not os.path.exists(p): return
    s = open(p, encoding="utf-8").read()
    block = ""   # Magazin-Teaser stehen auf Startseite und Magazin, nicht auf der News-Seite
    mk = "<!-- magazin-neu -->"
    if mk not in s:
        s = s.replace('<div id="days"', mk + "\n" + mk.replace("neu", "ende") + '\n<div id="days"', 1)
    s = re.sub(r"<!-- magazin-neu -->.*?<!-- magazin-ende -->", lambda m: mk + "\n" + block + "<!-- magazin-ende -->", s, flags=re.S)
    open(p, "w", encoding="utf-8").write(s)

def patch_nav_everywhere(has_posts):
    """Magazin-Link in Kopf- und Fußzeile aller Seiten ein- bzw. austragen."""
    for f in glob.glob("**/*.html", recursive=True):
        if f.startswith(("news/", "magazin/", "node_modules/", "vorschau/")) or f == "404.html": continue
        s = open(f, encoding="utf-8").read(); o = s
        m = re.search(r'<a href="((?:\.\./)*)screener/"[^>]*>Screener</a>', s)
        if not m: continue
        pre = m.group(1)
        link = f'<a href="{pre}news/">News</a>'
        s = s.replace(link, "")
        if has_posts:
            if re.search(r'<a href="%searnings/"[^>]*>Earnings</a>' % re.escape(pre), s):
                s = re.sub(r'(<a href="%searnings/"[^>]*>Earnings</a>)' % re.escape(pre), lambda mm: link + mm.group(1), s, count=1)
            else:
                s = re.sub(r'(<a href="%sscreener/"[^>]*>Screener</a>)' % re.escape(pre), lambda mm: link + mm.group(1), s, count=1)
        if s != o: open(f, "w", encoding="utf-8").write(s)

REPO = "dividenden-rechner/aktien-hub"

def write_overview(allp):
    """Uebersicht aller Artikel (Entwuerfe zuerst, neueste oben) in content/magazin/README.md, mit Links zum Bearbeiten."""
    path = "content/magazin/README.md"
    if not os.path.exists(path): return
    def rows(items):
        out = ["| Datum | Titel | Datei |", "|---|---|---|"]
        for x in items:
            link = f"https://github.com/{REPO}/edit/main/content/magazin/{x['file']}"
            out.append(f"| {x['dt'].strftime('%d.%m.%Y %H:%M')} | {x['title'].replace('|', '/')} | [{x['file']}]({link}) |")
        return "\n".join(out)
    vor = sorted([x for x in allp if x.get("vorschau") and not x["draft"]], key=lambda x: (x["dt"], x["slug"]), reverse=True)
    drafts = sorted([x for x in allp if x["draft"]], key=lambda x: (x["dt"], x["slug"]), reverse=True)
    live = sorted([x for x in allp if not x["draft"] and not x.get("vorschau")], key=lambda x: (x["dt"], x["slug"]), reverse=True)
    blk = "<!-- uebersicht-start -->\n## Übersicht (wird automatisch erstellt, neueste zuerst)\n\n"
    blk += f"### Vorschau auf der Testseite ({len(vor)})\n\nNur auf der GitHub-Testseite unter vorschau/ sichtbar. Freigeben: Datei anklicken, Stift-Symbol, Zeile `vorschau: ja` löschen und speichern.\n\n" + (rows(vor) if vor else "_Keine Vorschau-Artikel._") + "\n\n"
    blk += f"### Zur Freigabe: Entwürfe ({len(drafts)})\n\nDatei anklicken, dann Stift-Symbol: Zeile `draft: true` löschen und speichern, dann geht der Artikel online.\n\n" + (rows(drafts) if drafts else "_Keine Entwürfe._") + "\n\n"
    blk += f"### Online ({len(live)})\n\n" + (rows(live) if live else "_Noch nichts online._") + "\n<!-- uebersicht-ende -->"
    s = open(path, encoding="utf-8").read()
    if "<!-- uebersicht-start -->" in s:
        s = re.sub(r"<!-- uebersicht-start -->.*?<!-- uebersicht-ende -->", lambda m: blk, s, flags=re.S)
    else:
        first, _, rest = s.partition("\n")
        s = first + "\n\n" + blk + "\n" + rest
    if s != open(path, encoding="utf-8").read():
        open(path, "w", encoding="utf-8").write(s)

# Alte Artikeladresse -> Adresse der behaltenen, ausfuehrlicheren Fassung
ENTFERNTE_DUPLIKATE = {
    "hershey-uebernahme-built-proteinriegel": "glp1-snacks-mars-weihrauch-novo-nordisk",
    "hershey-uebernimmt-built-brands": "glp1-snacks-mars-weihrauch-novo-nordisk",
    "campbells-quartalsergebnis-q1-2027": "campbells-quartalszahlen-umsatz-gewinn-erwartung",
    "campbells-angepasste-segmentdaten": "campbells-quartalszahlen-umsatz-gewinn-erwartung",
    "campbells-anpassung-segmentberichterstattung": "campbells-quartalszahlen-umsatz-gewinn-erwartung",
    "adobe-rekordumsatz-geschaeftsjahr-2026": "adobe-q4-2026-ausblick-abo-wachstum",
    "broadcom-quartalszahlen-q4-2026": "broadcom-q4-2026-ki-umsatz-dividende",
    "nvidia-vorstandsverguetung-haltepraemien-2026": "nvidia-10q-huang-gehalt-ermittlungen",
    "pfizer-ausblick-2027": "pfizer-ausblick-2027-umsatz-patentablauf-dividende",
}

try:   # automatisch und von Hand entfernte Doppelmeldungen (tools/dedupe_kurz.py)
    ENTFERNTE_DUPLIKATE.update(json.load(open("data/duplikate-weiterleitungen.json", encoding="utf-8")))
except Exception:
    pass

def write_redirects(posts):
    """Alte Adressen /magazin/... -> /news/... (GitHub Pages kennt keine 301: Meta-Refresh mit Canonical, noindex)."""
    import shutil
    if os.path.isdir("magazin"): shutil.rmtree("magazin")
    def stub(path, target, depth):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        t = BASE + target
        open(path, "w", encoding="utf-8").write(
            f'<!DOCTYPE html>\n<html lang="de"><head><meta charset="utf-8"><title>Weitergeleitet</title><meta name="robots" content="noindex">'
            f'<link rel="canonical" href="{t}"><meta http-equiv="refresh" content="0; url={"../" * depth}{target}">'
            f'<script>location.replace("{"../" * depth}{target}"+location.search+location.hash)</script></head>'
            f'<body><p>Diese Seite ist umgezogen: <a href="{"../" * depth}{target}">{t}</a></p></body></html>\n')
    stub("magazin/index.html", "news/", 1)
    for alt in ("die-10-besten-dividendenaktien", "die-10-besten-dividendenaktien-europa", "dividendenwachstum-die-staerksten-steigerungen", "high-yield-hohe-dividendenrenditen-mit-deckung",
                "dividende-aktien-mit-vielen-zahlmonaten", "monatszahler-dividenden-aktien-jeden-monat", "halbjaehrliche-dividende-aktien-mit-zwei-zahlungen", "top-dividendenwerte-ueber-10-prozent-rendite"):
        stub(f"news/{alt}/index.html", "ranglisten/", 2)
    # Entfernte Doppelmeldungen: alte Adresse leitet auf die ausfuehrlichere Fassung weiter
    for alt, ziel in ENTFERNTE_DUPLIKATE.items():
        stub(f"news/{alt}/index.html", f"news/{ziel}/", 2)
    for x in posts:
        stub(f"magazin/{x['slug']}/index.html", f"{'ranglisten' if x.get('typ') == 'evergreen' else 'news'}/{x['slug']}/", 2)
    if os.path.exists("news/feed.xml"):
        shutil.copy("news/feed.xml", "magazin/feed.xml")

FREIE_BILDQUELLEN = ("unsplash.com", "commons.wikimedia.org", "wikimedia.org", "pexels.com", "pixabay.com")

def pruefe_bildrechte(allp):
    """Bildrichtlinie (docs/BILDRICHTLINIE.md): Aufmacher nur mit freier Lizenz und Quellenangabe.
    Ausnahmen (Pressebild, eigenes Foto) muessen mit image_lizenz im Kopf des Artikels markiert sein."""
    for p in allp:
        if p.get("draft") or not p.get("image"): continue
        if p.get("image_lizenz"): continue
        src = p.get("image_source") or ""
        if not (p.get("image_credit") and src.startswith("http") and any(h in src for h in FREIE_BILDQUELLEN)):
            print(f"BILDRECHTE pruefen: {p.get('slug')} (Quelle/Lizenz fehlt oder nicht auf der Freiliste)")

def build_vorschau(vs, posts):
    """Vorschau-Artikel fuer den Newsletter: nur auf der Testseite unter vorschau/, nicht verlinkt, noindex, nicht auf Strato."""
    import shutil
    vs = sorted(vs, key=lambda x: (x["dt"], x["slug"]), reverse=True)
    for x in glob.glob("vorschau/*/"):
        if os.path.basename(os.path.normpath(x)) not in [p["slug"] for p in vs]: shutil.rmtree(x)
    if not vs:
        if os.path.isdir("vorschau"): shutil.rmtree("vorschau")
        return
    for p in vs: build_post(p, posts, "vorschau")
    li = "".join(f'<li><a href="{p["slug"]}/">{esc(p["title"])}</a> <span class="meta">· geplant für {de_dt(p["dt"])} · {esc(p["category"])}</span></li>\n' for p in vs)
    o = ('<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         '<meta name="robots" content="noindex,nofollow"><title>Vorschau: Artikel für den Newsletter</title><link rel="stylesheet" href="../assets/site.css"></head>'
         f'<body><main class="wrap"><h1>Vorschau: Artikel für den Newsletter</h1><p class="note">Diese Artikel sind noch nicht veröffentlicht und nur hier auf der Testseite sichtbar. Freigabe: im Artikel die Zeile <code>vorschau: ja</code> löschen.</p><ul>\n{li}</ul></main></body></html>\n')
    os.makedirs("vorschau", exist_ok=True); open("vorschau/index.html", "w", encoding="utf-8").write(o)

def main():
    build_wissen.run(sys.modules[__name__])        # Wissensartikel zuerst: Magazin-Verlinkung und Rueck-Links brauchen die fertigen Seiten
    posts, allp, vorschau = [], [], []
    import artikel; artikel.sortiere()
    for f in sorted(artikel.all_md()):
        p = read_post(f); allp.append(p)
        if p["draft"]: print("Entwurf übersprungen:", f); continue
        if p["vorschau"]: vorschau.append(p); print("Vorschau (nur Testseite):", f); continue
        if p["dt"] > datetime.datetime.now() + datetime.timedelta(days=1): print("Zukunftsdatum übersprungen:", f); continue
        posts.append(p)
    posts.sort(key=lambda x: (x["dt"], x["upd"], x["slug"]), reverse=True)
    import shutil
    for x in glob.glob("news/*/"):
        if os.path.basename(os.path.normpath(x)) not in [p["slug"] for p in posts if p.get("typ") != "evergreen"] + [FESTE_WOCHENAUSBLICK]:
            shutil.rmtree(x)
    for x in glob.glob("ranglisten/*/"):
        if os.path.basename(os.path.normpath(x)) not in [p["slug"] for p in posts if p.get("typ") == "evergreen"]:
            shutil.rmtree(x)
    # Der neueste Wochenausblick bekommt zusaetzlich die feste Adresse /news/wochenausblick/ (immer die aktuelle Woche).
    # Die datierte Seite der aktuellen Woche zeigt per Canonical dorthin, aeltere Wochen bleiben als Archiv unter ihrer eigenen Adresse.
    woch = next((p for p in posts if p["slug"].startswith("wochenausblick-")), None)
    if woch: woch["canonical_url"] = f"news/{FESTE_WOCHENAUSBLICK}/"
    posts = [build_post(p, posts, "ranglisten" if p.get("typ") == "evergreen" else "news") for p in posts]
    if woch:
        zw = dict(woch); zw["slug"] = FESTE_WOCHENAUSBLICK
        build_post(zw, posts, "news")
    write_ranglisten_index([x for x in posts if x.get("typ") == "evergreen"])
    build_vorschau(vorschau, posts)
    # Evergreen-Ranglisten (typ: evergreen) sind nur fuer den Newsletter gedacht: Seiten bleiben erreichbar,
    # stehen aber in keiner Liste (Startseite, News-Uebersicht, Feeds)
    sicht = [x for x in posts if x.get("typ") != "evergreen"]
    if posts:
        build_index(sicht); build_feed(sicht)
    else:
        for f in ("news/index.html", "news/feed.xml"):
            if os.path.exists(f): os.remove(f)
    longp = [x for x in sicht if x.get("typ") != "kurz"]
    glossar.patch_erklaerseiten(longp)
    patch_sitemap(posts); patch_news_sitemap(posts); patch_llms(posts); patch_home(longp); patch_news(sicht); write_mag_index(sicht); patch_nav_everywhere(bool(posts))
    pruefe_bildrechte(allp)
    write_overview(allp)
    write_redirects(posts)
    print(f"{len(posts)} Artikel gebaut")

if __name__ == "__main__":
    main()
