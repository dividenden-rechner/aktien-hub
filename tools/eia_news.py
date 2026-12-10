#!/usr/bin/env python3
"""EIA-Nachrichtenlauf: prueft die RSS-Feeds der U.S. Energy Information Administration und schreibt zu jedem
neuen Eintrag eine deutsche Kurzmeldung (Markdown, typ: kurz) samt eigener Grafik aus data/energie/*.json.

Ablauf: Feeds lesen -> neue Eintraege (noch nicht in data/energie/rss-gesehen.json) -> Artikelseite holen ->
Gemini schreibt Titel und Text -> Zahlen gegen den Originaltext pruefen -> Grafik aus eigener Reihe -> Datei in content/magazin/.
Beim ersten Lauf werden nur Eintraege der letzten MAX_TAGE Tage verarbeitet, aeltere gelten als gesehen.
VORSCHAU=nein (Standard): Kurzmeldungen gehen direkt online. Mit VORSCHAU=ja erscheinen sie nur auf der Testseite.
Aufruf: python3 tools/eia_news.py [--max 6] [--dry]"""
import argparse, html, json, os, re, sys, urllib.request
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ir_agent as ia
import kurzmeldungen as km
import artikel as A

ROOT = ia.ROOT
ENERGIE = os.path.join(ROOT, "data", "energie")
SEEN = os.path.join(ENERGIE, "rss-gesehen.json")
MAX_TAGE = int(os.environ.get("MAX_TAGE", "4"))
VORSCHAU = os.environ.get("VORSCHAU", "nein").lower() in ("ja", "true", "1", "yes")
UA = "Mozilla/5.0 (aktien-hub-bot)"
FEEDS = [
    ("todayinenergy", "Today in Energy", "https://www.eia.gov/rss/todayinenergy.xml"),
    ("pressemitteilung", "Pressemitteilung", "https://www.eia.gov/rss/press_rss.xml"),
    ("benzin-diesel", "Benzin- und Dieselpreise", "https://www.eia.gov/petroleum/gasdiesel/includes/gas_diesel_rss.xml"),
    ("praesentation", "Präsentation", "https://www.eia.gov/rss/presentations.xml"),
]
if os.environ.get("EIA_FEED_HEIZOEL"):
    FEEDS.append(("heizoel-propan", "Heizöl- und Propanpreise", os.environ["EIA_FEED_HEIZOEL"]))


def fetch(url, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def tag(t, b):
    m = re.search(r"<%s[^>]*>(.*?)</%s>" % (t, t), b, re.S)
    return re.sub(r"<!\[CDATA\[|\]\]>", "", m.group(1)).strip() if m else ""


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def feed_items(fid, name, url):
    x = fetch(url)
    out = []
    for i in re.findall(r"<item>(.*?)</item>", x, re.S):
        link = tag("link", i)
        if link.startswith("/"):
            link = "https://www.eia.gov" + link
        try:
            dt = parsedate_to_datetime(tag("pubDate", i).replace("  ", " "))
        except Exception:
            dt = datetime.now(ZoneInfo("UTC"))
        guid = tag("guid", i) or link or tag("title", i)
        out.append({"feed": fid, "feedname": name, "id": fid + "|" + guid, "titel": clean(tag("title", i)), "link": link, "dt": dt,
                    "text": clean(tag("description", i))})
    return out


def seitentext(link):
    """Fliesstext der EIA-Seite (Today in Energy, Pressemitteilung)."""
    try:
        h = fetch(link)
    except Exception as ex:
        print("  Seite nicht lesbar:", ex); return ""
    h = re.sub(r"(?s)<(script|style|nav|header|footer)[^>]*>.*?</\1>", " ", h)
    m = re.search(r'(?s)<div[^>]*(?:tie-detail|pagecontent|page-content|maincontent|content-main)[^>]*>(.*)', h)
    base = m.group(1) if m else h
    paras = [clean(p) for p in re.findall(r"(?s)<(?:p|li)[^>]*>(.*?)</(?:p|li)>", base)]
    paras = [p for p in paras if len(p) > 40]
    return "\n".join(paras)[:14000]


def serien_liste():
    p = os.path.join(ENERGIE, "index.json")
    if not os.path.exists(p):
        return {}
    return json.load(open(p, encoding="utf-8")).get("reihen", {})


def schema(ids):
    return {
        "type": "OBJECT", "required": ["relevant", "reason"],
        "properties": {
            "relevant": {"type": "BOOLEAN", "description": "Ist die Meldung fuer deutsche Anleger in Energie-, Rohstoff- und Dividendenwerte nachrichtlich brauchbar?"},
            "reason": {"type": "STRING"},
            "title": {"type": "STRING", "description": "Sachlicher deutscher Titel, hoechstens 90 Zeichen, mit Einordnung oder Vergleichswert"},
            "description": {"type": "STRING", "description": "Ein bis zwei Saetze, hoechstens 200 Zeichen"},
            "body_markdown": {"type": "STRING", "description": "Vier bis sieben Saetze Fliesstext auf Deutsch, hoechstens 160 Woerter, in zwei kurzen Absaetzen"},
            "slug": {"type": "STRING", "description": "kurze URL-Kennung in Kleinbuchstaben, z. B. erdgasspeicher-usa-winter-2026"},
            "category": {"type": "STRING", "enum": ["Energiemarkt", "Rohstoffe"]},
            "grafik_serie": {"type": "STRING", "enum": [""] + ids, "description": "Eigene Datenreihe, die zum Thema passt und die Kernaussage zeigt; leer, wenn keine passt"},
            "grafik_titel": {"type": "STRING", "description": "Titel der Grafik, hoechstens 60 Zeichen"},
        },
    }


PROMPT = """Du schreibst Kurzmeldungen fuer ein deutsches Finanzportal fuer Privatanleger (Dividenden, Energie, Rohstoffe).
Quelle ist die US-Energiebehoerde EIA. Unten steht ein neuer Eintrag aus ihrem Feed samt Seitentext.

Aufgabe: Entscheide, ob daraus eine brauchbare Meldung fuer Anleger entsteht (Preise, Lagerbestaende, Produktion, Prognosen, Strom, Kernkraft, Kohle, Erdgas,
Raffinerien, Nachfrage). Reine Regionalthemen ohne Marktbezug oder Veranstaltungshinweise sind nicht relevant.

Wenn relevant:
- Handelsblatt-Stil: kurz, ruhig, klarer Einstieg mit der Kernaussage, danach die Gruende. Keine Fuellsaetze, keine Aufzaehlung, keine Ueberschriften.
- Nenne nur Fakten und Zahlen, die woertlich im Text stehen. Zahlen exakt uebernehmen, Zeitraum und Einheit nennen. Nichts hinzuerfinden, nichts umrechnen,
  keine Kursprognose, keine Kaufempfehlung. Schreibe nie, was der Text nicht enthaelt, und nie, was dir fehlt.
- Deutsche Sprache und Zahlenschreibweise (Dezimalkomma, Punkt als Tausendertrenner, 'US-Dollar', 'Milliarden Kubikfuss', 'Barrel').
- Im Fliesstext nicht dauernd sagen, von wem die Angabe stammt ('laut ...'); die Quelle steht unter dem Text. Ein Mal 'die US-Energiebehoerde EIA' ist in Ordnung.
- Keine Fachkuerzel wie PADD; schreibe 'US-Westkueste'. Verboten ist die Satzform 'nicht X, sondern Y'. Keine Floskeln wie 'bleibt abzuwarten'.
- Der Titel enthaelt eine Einordnung oder einen Vergleichswert (zum Beispiel Veraenderung zur Vorwoche oder zum Vorjahr), wenn der Text einen nennt, und nicht viele Zahlen.
- grafik_serie: waehle aus der Liste eigener Datenreihen die, die das Thema am besten zeigt. Passt keine, leer lassen.

EIGENE DATENREIHEN (id: Name, aktueller Stand):
{reihen}

QUELLE: {feedname}, {datum}
UEBERSCHRIFT DES EINTRAGS: {titel}
LINK: {link}

TEXT:
{text}"""


def stand_de(s):
    t = s.split("-")
    return ".".join(reversed(t)) if len(t) == 3 else ".".join(reversed(t))


def chart(sid, titel, ziel):
    """Linienchart im Hub-Stil aus der eigenen Reihe."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    d = json.load(open(os.path.join(ENERGIE, sid + ".json"), encoding="utf-8"))
    pts = d["punkte"]
    n = {"daily": 260, "weekly": 104, "monthly": 60}.get(d["frequenz"], 104)
    pts = pts[-n:]
    fmt = "%Y-%m" if d["frequenz"] == "monthly" else "%Y-%m-%d"
    xs = [datetime.strptime(p[0], fmt) for p in pts]
    ys = [p[1] for p in pts]
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    fig.patch.set_facecolor("white")
    gruen = "#2f9e5b"
    if d.get("prognose_ab"):
        pa = datetime.strptime(d["prognose_ab"], "%Y-%m")
        ist = [(x, y) for x, y in zip(xs, ys) if x < pa]
        prog = [(x, y) for x, y in zip(xs, ys) if x >= pa - timedelta(days=32)]
        ax.plot(*zip(*ist), color=gruen, lw=2.2)
        if len(prog) > 1:
            ax.plot(*zip(*prog), color=gruen, lw=2.2, ls=(0, (3, 3)))
    else:
        ax.plot(xs, ys, color=gruen, lw=2.2)
    ax.scatter([xs[-1]], [ys[-1]], color=gruen, s=34, zorder=3)
    lbl = f"{ys[-1]:,.2f}".rstrip("0").rstrip(".") if isinstance(ys[-1], float) else f"{ys[-1]:,}"
    lbl = lbl.replace(",", "§").replace(".", ",").replace("§", ".")
    ax.annotate(lbl, (xs[-1], ys[-1]), textcoords="offset points", xytext=(-6, 9), ha="right", fontsize=12, fontweight="bold", color="#14202b")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#dfe5ea")
    ax.grid(axis="y", color="#dfe5ea", lw=0.8); ax.set_axisbelow(True)
    ax.tick_params(axis="both", length=0, labelsize=10, colors="#5d6b78")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%y"))
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}".replace(",", ".") if abs(v) >= 100 else f"{v:g}".replace(".", ",")))
    fig.text(0.04, 0.95, titel, fontsize=14, fontweight="bold", color="#14202b", va="top")
    fig.text(0.04, 0.885, f"{d['einheit']} · Stand {stand_de(d['stand'])}" + (" · gestrichelt: Prognose" if d.get("prognose_ab") else ""), fontsize=10, color="#5d6b78", va="top")
    fig.text(0.04, 0.02, "Grafik: Aktien-Hub · Daten: U.S. Energy Information Administration (EIA)", fontsize=8.5, color="#5d6b78")
    fig.subplots_adjust(left=0.07, right=0.97, top=0.80, bottom=0.12)
    fig.savefig(ziel, facecolor="white")
    plt.close(fig)


def _de(v, dez=2):
    return f"{v:.{dez}f}".replace(".", ",")


def _reihe(sid):
    return json.load(open(os.path.join(ENERGIE, sid + ".json"), encoding="utf-8"))


def _vorjahr(d):
    """Wert rund 52 Wochen vor dem letzten Stand (Wochenreihe)."""
    ziel = datetime.strptime(d["stand"], "%Y-%m-%d") - timedelta(days=364)
    best = min(d["punkte"], key=lambda p: abs((datetime.strptime(p[0], "%Y-%m-%d") - ziel).days))
    return best[1] if abs((datetime.strptime(best[0], "%Y-%m-%d") - ziel).days) <= 4 else None


def _verb(delta):
    return "bleibt bei" if abs(delta) < 0.0005 else ("steigt auf" if delta > 0 else "fällt auf")


def _diff(delta):
    return "unverändert" if abs(delta) < 0.0005 else (f"{_de(abs(delta), 3)} US-Dollar {'mehr' if delta > 0 else 'weniger'}")


def preis_meldung():
    """Benzin und Diesel: Text direkt aus den eigenen Reihen (die Tabelle im Feed ist fuer ein Sprachmodell zu verschachtelt)."""
    b, d = _reihe("benzin"), _reihe("diesel")
    tage = datetime.strptime(b["stand"], "%Y-%m-%d").strftime("%d.%m.%Y")
    sb, sd = b["letzter"] - b["vorher"], d["letzter"] - d["vorher"]
    teile = []
    for nm, r, delta in (("Normalbenzin", b, sb), ("Diesel", d, sd)):
        vj = _vorjahr(r)
        t = f"{nm} kostet im US-Durchschnitt {_de(r['letzter'], 3)} US-Dollar je Gallone, {_diff(delta)} als in der Vorwoche"
        if vj is not None:
            dj = r["letzter"] - vj
            t += f" und {_diff(dj)} als vor einem Jahr ({_de(vj, 3)} US-Dollar)"
        teile.append(t + ".")
    body = f"Die US-Energiebehörde EIA meldet die Tankstellenpreise zum Stichtag {tage}. " + teile[0] + "\n\n" + teile[1]
    lead_b = f"Benzin {_verb(sb)} {_de(b['letzter'])}"
    return {"relevant": True, "title": f"US-Spritpreise: {lead_b} US-Dollar je Gallone, Diesel {_verb(sd)} {_de(d['letzter'])}",
            "description": f"Normalbenzin {_de(b['letzter'], 3)} und Diesel {_de(d['letzter'], 3)} US-Dollar je Gallone im US-Durchschnitt zum {tage}.",
            "body_markdown": body, "slug": "us-spritpreise-" + b["stand"], "category": "Energiemarkt",
            "grafik_serie": "benzin", "grafik_titel": "Benzinpreis USA (Normalbenzin)"}


def foto_zeilen(titel, slug, fokus=""):
    """Aufmacherfoto von Unsplash zum Thema (vorhandene Foto-Pipeline); liefert Front-Matter-Zeilen oder []."""
    try:
        key = ia.api_key()
        ph = ia.pick_photo_topic(["US-Energiemarkt"], (fokus or titel), "Energie, Öl, Gas, Strom, Raffinerien, Tankstellen", key, only_unsplash=True)
        if not ph:
            return []
        rel = ia.save_photo(ph, slug)
        q = lambda t: '"' + str(t).replace('"', "'") + '"'
        return [f"image: {rel}", f"image_alt: {q('Foto zum Thema: ' + (ph.get('desc') or titel))}", f"image_credit: {q(ia.photo_credit(ph))}",
                f"image_source: {ph['page']}", f"image_artist_url: {ph.get('artist_url') or ''}"]
    except SystemExit:
        return []
    except Exception as ex:
        print("  Foto uebersprungen:", ex); return []


def fotos_nachholen():
    import glob
    n = 0
    for f in A.all_md():
        t = open(f, encoding="utf-8").read()
        m = re.match(r"(?s)---\n(.*?)\n---\n", t)
        if not m or 'quelle_name: "U.S. Energy Information' not in m.group(1) or re.search(r"^image:", m.group(1), re.M):
            continue
        titel = re.search(r'^title:\s*"(.*)"\s*$', m.group(1), re.M).group(1)
        slug = os.path.basename(f)[:-3].split("-", 1)[-1][:60]
        zl = foto_zeilen(titel, slug)
        if zl:
            open(f, "w", encoding="utf-8").write("---\n" + m.group(1) + "\n" + "\n".join(zl) + "\n---\n" + t[m.end():]); n += 1; print("Foto:", os.path.basename(f))
    print("Fotos nachgeholt:", n)


def write_post(item, out, bad, bild):
    for k in ("title", "description", "body_markdown"):
        out[k] = out.get(k, "").replace("\u2011", "-").replace("\u2010", "-").replace("\u00a0", " ")
    now = datetime.now(ZoneInfo("Europe/Berlin"))
    slug = km.slugify(out.get("slug") or out["title"])
    if A.find(slug):
        print("  gibt es schon:", slug); return None
    path = A.path_for(now.strftime("%Y-%m-%d-%H%M"), slug)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    head = ["---", f'title: "{km.esc_yaml(out["title"])}"', f'description: "{km.esc_yaml(out["description"])}"', f"date: {now.strftime('%Y-%m-%d %H:%M')}",
            'author: "Kilian Treß"', f'author_bio: "{km.esc_yaml(ia.CFG["author_bio"])}"', f'category: {out.get("category") or "Energiemarkt"}',
            "typ: kurz", f"quelle_url: {item['link']}", f'quelle_name: "U.S. Energy Information Administration (EIA): {km.esc_yaml(item["feedname"])}"',
            "kein_logo: ja"]
    head += foto_zeilen(out["title"], slug, out.get("description", ""))
    if VORSCHAU:
        head.append("vorschau: ja")
    if bad:
        head.append("draft: true")
    head.append("---")
    body = out["body_markdown"].strip()
    if bild:
        first, _, rest = body.partition("\n\n")
        alt = km.esc_yaml(out.get("grafik_titel") or "Grafik")
        body = first + f"\n\n![{alt}](/{bild})\n*Grafik: Aktien-Hub, Daten: U.S. Energy Information Administration (EIA)*" + ("\n\n" + rest if rest else "")
    if bad:
        body = f"<!-- PRÜFEN: Diese Zahlen stehen nicht im Originaltext: {', '.join(bad)}. -->\n\n" + body
    open(path, "w", encoding="utf-8").write("\n".join(head) + "\n" + body + "\n")
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=6)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--fotos-nachholen", action="store_true")
    a = ap.parse_args()
    if a.fotos_nachholen:
        return fotos_nachholen()
    os.makedirs(ENERGIE, exist_ok=True)
    seen = json.load(open(SEEN, encoding="utf-8")) if os.path.exists(SEEN) else {"ids": {}}
    erster_lauf = not seen["ids"]
    reihen = serien_liste()
    ids = sorted(reihen)
    neu = []
    for fid, name, url in FEEDS:
        try:
            items = feed_items(fid, name, url)
        except Exception as ex:
            print("Feed Fehler", name, str(ex)[:150]); continue
        for it in items:
            if it["id"] in seen["ids"]:
                continue
            alt = datetime.now(ZoneInfo("UTC")) - it["dt"].astimezone(ZoneInfo("UTC")) > timedelta(days=MAX_TAGE)
            if alt:
                seen["ids"][it["id"]] = it["dt"].strftime("%Y-%m-%d"); continue
            neu.append(it)
    neu.sort(key=lambda x: x["dt"])
    print(f"Neue Eintraege: {len(neu)} (erster Lauf: {erster_lauf})")
    n_ok = 0
    for it in neu[:a.max]:
        print("-", it["feedname"], "|", it["titel"])
        text = it["text"]
        if it["feed"] in ("todayinenergy", "pressemitteilung") and it["link"]:
            t = seitentext(it["link"])
            if len(t) > len(text):
                text = t
        if len(text) < 60:
            print("  zu wenig Text, uebersprungen"); seen["ids"][it["id"]] = it["dt"].strftime("%Y-%m-%d"); continue
        if a.dry:
            print("  (dry)", text[:160]); continue
        if it["feed"] == "benzin-diesel" and "benzin" in reihen and "diesel" in reihen:
            out = preis_meldung(); seen["ids"][it["id"]] = it["dt"].strftime("%Y-%m-%d"); bad = []
        else:
            out = None
        liste = "\n".join(f"{i}: {r['name']}, {r['letzter']} {r['einheit']} (Stand {r['stand']})" for i, r in reihen.items()) or "(keine)"
        prompt = PROMPT.format(reihen=liste, feedname=it["feedname"], datum=it["dt"].strftime("%d.%m.%Y"), titel=it["titel"], link=it["link"], text=text[:30000])
        if out is None:
            out = ia._generate([{"text": prompt}], schema(ids), ia.api_key())
        seen["ids"][it["id"]] = it["dt"].strftime("%Y-%m-%d")
        if not out or not out.get("relevant") or not out.get("title"):
            print("  nicht relevant:", (out or {}).get("reason", "")[:120]); continue
        if it["feed"] != "benzin-diesel":
            bad = km.unverified_numbers(out["body_markdown"] + " " + out["title"], text + " " + it["titel"])
        bild = ""
        sid = out.get("grafik_serie") or ""
        if sid and sid in reihen:
            slug = km.slugify(out.get("slug") or out["title"])
            bild = f"assets/magazin/eia-{slug}-grafik.png"
            try:
                os.makedirs(os.path.join(ROOT, "assets", "magazin"), exist_ok=True)
                chart(sid, out.get("grafik_titel") or reihen[sid]["name"], os.path.join(ROOT, bild))
            except Exception as ex:
                print("  Grafik Fehler:", ex); bild = ""
        p = write_post(it, out, bad, bild)
        if p:
            n_ok += 1; print("  geschrieben:", os.path.relpath(p, ROOT), "| Zahlen offen:", bad)
    json.dump(seen, open(SEEN, "w", encoding="utf-8"), indent=0)
    print("Meldungen:", n_ok)


if __name__ == "__main__":
    main()
