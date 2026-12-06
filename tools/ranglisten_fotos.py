#!/usr/bin/env python3
"""Ranglisten-Seiten mit Staedte-/Hochhausfotos von Unsplash versehen (jedes Foto nur einmal).
Aufruf (nur in CI, Unsplash-Key noetig): python3 tools/ranglisten_fotos.py [land,land,...|alle]
Schreibt image/image_alt/image_credit/image_source/image_artist_url in die md unter content/magazin/9200_2026-11-27/
und legt Vorschaubilder samt Kontaktbogen in data/ranglisten_vorschau/ ab."""
import sys, os, re, glob, json, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ir_agent as ia

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "content/magazin/9200_2026-11-27")
VOR = os.path.join(ROOT, "data/ranglisten_vorschau")

# Suchbegriffe je Stadtpool: (Anzeigename fuer Alt-Text, [Suchen])
POOL = {
 "frankfurt": ("Frankfurt am Main", ["frankfurt skyline", "frankfurt financial district skyscrapers", "frankfurt main tower"]),
 "paris": ("Paris-La Défense", ["paris la defense skyscrapers", "la defense business district", "paris skyline towers"]),
 "london": ("London", ["london stock exchange", "london canary wharf", "london city skyscrapers financial district", "london skyline gherkin"]),
 "tokio": ("Tokio", ["tokyo skyline skyscrapers", "tokyo marunouchi business district", "tokyo shinjuku towers"]),
 "zuerich": ("Zürich", ["zurich skyline", "zurich bahnhofstrasse", "zurich city lake"]),
 "madrid": ("Madrid", ["madrid skyline", "madrid four towers business area", "madrid castellana skyscrapers"]),
 "mailand": ("Mailand", ["milan skyline porta nuova", "milan skyscrapers", "milan bosco verticale"]),
 "stockholm": ("Stockholm", ["stockholm city skyline", "copenhagen harbour architecture", "oslo opera house skyline"]),
 "newyork": ("New York", ["new york skyline skyscrapers", "wall street new york", "manhattan financial district", "new york times square nasdaq", "manhattan office towers glass"]),
 "chicago": ("Chicago", ["chicago skyline skyscrapers", "chicago financial district"]),
 "hochhaus": ("Bürohochhäuser", ["business tower skyscraper glass", "office towers financial district", "skyscrapers looking up glass facade"]),
 "singapur": ("Singapur", ["singapore financial district skyline"]),
 "hongkong": ("Hongkong", ["hong kong skyline financial"]),
}
LAND = {"deutschland": ["frankfurt"], "frankreich": ["paris"], "grossbritannien": ["london"], "japan": ["tokio"],
        "schweiz": ["zuerich"], "spanien": ["madrid"], "italien": ["mailand"], "skandinavien": ["stockholm"],
        "usa": ["newyork", "chicago", "hochhaus"]}
EUROPA = ["frankfurt", "paris", "london", "zuerich", "madrid", "mailand", "stockholm"]
WELT = ["newyork", "tokio", "london", "frankfurt", "chicago", "singapur", "hongkong", "hochhaus", "paris"]

BRAUCHT = """hoechste-dividendenrenditen-deutschland umsatzsprung-deutschland
dividend-kings-usa dividendenaktien-usa-mit-hohen-gewinnmargen dividendenaristokraten-usa groesste-dividendenzahler-usa groesstes-umsatzwachstum-usa guenstige-dividendenaktien-usa hoechste-dividendenrenditen-usa hohe-cashflow-rendite-usa sichere-dividenden-usa staerkstes-dividendenwachstum-usa umsatzsprung-usa
dividendenaktien-europa-mit-hohen-gewinnmargen groesste-dividendenzahler-europa groesstes-gewinnwachstum-europa guenstige-dividendenaktien-europa halbjahreszahler-europa hoechste-dividendenrenditen-europa hohe-cashflow-rendite-europa sichere-dividenden-europa staerkstes-dividendenwachstum-europa
groesste-dividendenzahler-grossbritannien groesstes-umsatzwachstum-grossbritannien guenstige-dividendenaktien-grossbritannien hoechste-dividendenrenditen-grossbritannien staerkstes-dividendenwachstum-grossbritannien umsatzsprung-grossbritannien
groesste-dividendenzahler-japan guenstige-dividendenaktien-japan hoechste-dividendenrenditen-japan staerkstes-dividendenwachstum-japan
groesste-dividendenzahler-frankreich groesstes-umsatzwachstum-frankreich hoechste-dividendenrenditen-frankreich
hoechste-dividendenrenditen-schweiz staerkstes-dividendenwachstum-schweiz hoechste-dividendenrenditen-spanien hoechste-dividendenrenditen-italien hoechste-dividendenrenditen-skandinavien
dividendenaktien-weltweit-mit-hohen-gewinnmargen dividendenaristokraten-weltweit groesste-dividendenzahler-weltweit groesstes-gewinnwachstum-weltweit groesstes-umsatzwachstum-weltweit hoechste-dividendenrenditen-weltweit hohe-cashflow-rendite-weltweit sichere-dividenden-weltweit staerkstes-dividendenwachstum-weltweit umsatzsprung-weltweit""".split()

def land_von(slug):
    for l in ("grossbritannien", "deutschland", "frankreich", "schweiz", "spanien", "italien", "skandinavien", "japan", "usa", "europa", "weltweit"):
        if slug.endswith("-" + l):
            return l
    return "weltweit" if slug.endswith("gewinnmargen") else "europa"

_cache = {}
def kandidaten(pool):
    if pool in _cache:
        return _cache[pool]
    out, seen = [], set()
    for term in POOL[pool][1]:
        c = ia.unsplash_candidates([term], per=30)
        for x in c:
            if x["title"] not in seen:
                seen.add(x["title"]); out.append(dict(x, pool=pool))
    print(f"Pool {pool}: {len(out)} Kandidaten", flush=True)
    _cache[pool] = out
    return out

def ersetze(paare):
    """Einzelne Seiten neu bestuecken: paare = ["slug=suchbegriff", ...]; schon verwendete Fotos (log.json) bleiben ausgeschlossen."""
    logp = VOR + "/log.json"
    log = json.load(open(logp)) if os.path.exists(logp) else {}
    used = {v["id"] for v in log.values()}
    dateien = {os.path.basename(f)[:-3].split("_", 1)[1][5:]: f for f in glob.glob(DIR + "/*.md")}
    for paar in paare:
        slug, term, stadt = (paar.split("=", 2) + ["Wirtschaftsviertel"])[:3]
        if slug in log:
            used.discard(log[slug]["id"])
        cands = [c for c in ia.unsplash_candidates([term], per=30) if c["title"] not in used]
        if not cands:
            print("nichts gefunden:", slug, term); continue
        wahl = cands[0]; used.add(wahl["title"])
        t = open(dateien[slug], encoding="utf-8").read()
        m = re.match(r"(?s)---\n(.*?)\n---\n", t)
        rel = ia.save_photo(wahl, "rl-" + slug)
        q = lambda x: '"' + str(x).replace('"', "'") + '"'
        neu = [f"image: {rel}", f"image_alt: {q('Foto: ' + stadt + ', Wirtschaftsviertel mit Hochhäusern')}", f"image_credit: {q(ia.photo_credit(wahl))}",
               f"image_source: {wahl['page']}", f"image_artist_url: {wahl.get('artist_url') or ''}"]
        zeilen = [z for z in m.group(1).split("\n") if not re.match(r"(image|image_alt|image_credit|image_source|image_artist_url|image_lizenz):", z)]
        open(dateien[slug], "w", encoding="utf-8").write("---\n" + "\n".join(zeilen + neu) + "\n---\n" + t[m.end():])
        log[slug] = {"pool": stadt, "id": wahl["title"], "page": wahl["page"], "desc": wahl.get("desc"), "bild": rel}
        os.makedirs(VOR, exist_ok=True)
        try:
            u = wahl["thumb"].replace("w=1600", "w=500")
            open(f"{VOR}/{slug}.jpg", "wb").write(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "dividenden-rechner.de"}), timeout=30).read())
        except Exception as e:
            print("Vorschau fehlt:", slug, e)
        print("OK", slug, wahl["page"], flush=True)
    json.dump(log, open(logp, "w"), ensure_ascii=False, indent=1)

def main():
    if len(sys.argv) > 2 and sys.argv[1] == "ersetze":
        return ersetze(sys.argv[2:])
    nur = sys.argv[1].split(",") if len(sys.argv) > 1 and sys.argv[1] != "alle" else None
    dateien = {}
    for f in glob.glob(DIR + "/*.md"):
        dateien[os.path.basename(f)[:-3].split("_", 1)[1][5:]] = f   # "1127-slug" -> slug
    used = set(); log = {}
    # Reihenfolge: erst Laenderseiten, dann Europa, dann Weltweit, damit die Mischseiten aus dem Rest ziehen
    todo = [s for s in BRAUCHT if land_von(s) not in ("europa", "weltweit")]
    todo += [s for s in BRAUCHT if land_von(s) == "europa"] + [s for s in BRAUCHT if land_von(s) == "weltweit"]
    rr = {"europa": 0, "weltweit": 0}
    for slug in todo:
        land = land_von(slug)
        if nur and land not in nur:
            continue
        if land in rr:
            pools = EUROPA if land == "europa" else WELT
            order = pools[rr[land] % len(pools):] + pools[:rr[land] % len(pools)]; rr[land] += 1
        else:
            order = LAND[land]
        wahl = None
        for p in order:
            for c in kandidaten(p):
                if c["title"] not in used:
                    wahl = c; break
            if wahl: break
        if not wahl:
            print("KEIN FOTO fuer", slug); continue
        used.add(wahl["title"])
        pfad = dateien[slug]
        t = open(pfad, encoding="utf-8").read()
        m = re.match(r"(?s)---\n(.*?)\n---\n", t)
        rel = ia.save_photo(wahl, "rl-" + slug)
        q = lambda x: '"' + str(x).replace('"', "'") + '"'
        stadt = POOL[wahl["pool"]][0]
        neu = [f"image: {rel}", f"image_alt: {q('Foto: ' + stadt + ', Wirtschaftsviertel mit Hochhäusern')}", f"image_credit: {q(ia.photo_credit(wahl))}",
               f"image_source: {wahl['page']}", f"image_artist_url: {wahl.get('artist_url') or ''}"]
        zeilen = [z for z in m.group(1).split("\n") if not re.match(r"(image|image_alt|image_credit|image_source|image_artist_url|image_lizenz):", z)]
        open(pfad, "w", encoding="utf-8").write("---\n" + "\n".join(zeilen + neu) + "\n---\n" + t[m.end():])
        log[slug] = {"pool": wahl["pool"], "id": wahl["title"], "page": wahl["page"], "desc": wahl.get("desc"), "bild": rel}
        os.makedirs(VOR, exist_ok=True)
        try:
            u = wahl["thumb"].replace("w=1600", "w=500")
            open(f"{VOR}/{slug}.jpg", "wb").write(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "dividenden-rechner.de"}), timeout=30).read())
        except Exception as e:
            print("Vorschau fehlt:", slug, e)
        print("OK", slug, wahl["pool"], wahl["page"], flush=True)
    os.makedirs(VOR, exist_ok=True)
    json.dump(log, open(VOR + "/log.json", "w"), ensure_ascii=False, indent=1)
    # Kontaktbogen
    try:
        from PIL import Image, ImageDraw
        fs = sorted(glob.glob(VOR + "/*.jpg"))
        fs = [f for f in fs if not os.path.basename(f).startswith("bogen")]
        for n in range(0, len(fs), 12):
            blatt = Image.new("RGB", (4 * 400, 3 * 250), "white")
            for i, f in enumerate(fs[n:n + 12]):
                im = Image.open(f).convert("RGB").resize((400, 225)); x, y = (i % 4) * 400, (i // 4) * 250
                blatt.paste(im, (x, y)); ImageDraw.Draw(blatt).text((x + 4, y + 228), os.path.basename(f)[:-4][:62], fill="black")
            blatt.save(f"{VOR}/bogen{n // 12 + 1}.png")
    except Exception as e:
        print("Kontaktbogen:", e)

if __name__ == "__main__":
    main()
