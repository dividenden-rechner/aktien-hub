#!/usr/bin/env python3
"""Aufmacherfotos fuer die Quellensteuer-Laenderseiten (Unsplash, nur in CI mit UNSPLASH_ACCESS_KEY).
  python3 tools/quellensteuer_fotos.py kandidaten [slug,slug|alle]   -> data/quellensteuer_vorschau/<slug>.jpg (Kontaktbogen) + kandidaten.json
  python3 tools/quellensteuer_fotos.py waehle "slug=nr=Alt-Text;slug=nr=Alt-Text" -> data/quellensteuer-fotos.json
Gesucht wird: Rathaus / Parlament / Regierungsgebaeude der Hauptstadt, moeglichst mit Flagge."""
import sys, os, json, io, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ir_agent as ia
from PIL import Image, ImageDraw, ImageFont
import qs_foto

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOR = os.path.join(ROOT, "data", "quellensteuer_vorschau")

# slug: (Hauptstadt englisch fuer die Suche, Hauptstadt deutsch)
HAUPTSTADT = {
 "australien": ("Canberra", "Canberra"), "belgien": ("Brussels", "Brüssel"), "china": ("Beijing", "Peking"),
 "daenemark": ("Copenhagen", "Kopenhagen"), "finnland": ("Helsinki", "Helsinki"), "frankreich": ("Paris", "Paris"),
 "grossbritannien": ("London", "London"), "hongkong": ("Hong Kong", "Hongkong"), "indien": ("New Delhi", "Neu-Delhi"),
 "indonesien": ("Jakarta", "Jakarta"), "irland": ("Dublin", "Dublin"), "italien": ("Rome", "Rom"), "japan": ("Tokyo", "Tokio"),
 "kanada": ("Ottawa", "Ottawa"), "luxemburg": ("Luxembourg City", "Luxemburg"), "daenemark": ("Copenhagen Christiansborg Palace parliament", "Copenhagen Christiansborg flag"),
         "niederlande": ("Amsterdam", "Amsterdam"),
 "norwegen": ("Oslo", "Oslo"), "oesterreich": ("Vienna", "Wien"), "polen": ("Warsaw", "Warschau"), "schweden": ("Stockholm", "Stockholm"),
 "schweiz": ("Bern", "Bern"), "singapur": ("Singapore", "Singapur"), "spanien": ("Madrid", "Madrid"), "suedkorea": ("Seoul", "Seoul"),
 "usa": ("Washington DC", "Washington"),
}

EXTRA = {"hongkong": ("Hong Kong skyline Bauhinia flag", "Hong Kong Central Government Offices", "Hong Kong Golden Bauhinia Square"),
         "indonesien": ("Jakarta National Monument flag", "Jakarta presidential palace", "Jakarta city hall Balai Kota"),
         "polen": ("Warsaw Sejm parliament", "Warsaw Palace of Culture and Science", "Warsaw Royal Castle Poland flag"),
         "daenemark": ("Copenhagen Christiansborg Palace parliament", "Copenhagen Christiansborg flag"),
         "niederlande": ("Amsterdam city hall Stopera", "Amsterdam Royal Palace Dam Square flag")}


def kandidaten(slug, n=8):
    stadt = HAUPTSTADT[slug][0]
    out, seen = [], set()
    qs = EXTRA.get(slug) or (f"{stadt} parliament building flag", f"{stadt} government ministry building")   # wenige Abfragen: Unsplash erlaubt etwa 50 pro Stunde
    listen = [ia.unsplash_candidates([q], per=10) for q in qs]
    for i in range(10):
        for l in listen:
            if i < len(l) and l[i]["title"] not in seen:
                seen.add(l[i]["title"]); out.append(l[i])
    return out[:n]


def bogen(slug, cands):
    w, h = 400, 225
    sheet = Image.new("RGB", (w * 4, h * 2), "white"); d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.load_default(size=34)
    except TypeError:
        font = ImageFont.load_default()
    for i, c in enumerate(cands):
        try:
            u = c["thumb"].replace("w=1600", "w=500")
            im = Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "dividenden-rechner.de"}), timeout=30).read())).convert("RGB")
            im = im.resize((w, h), Image.LANCZOS)
        except Exception as e:
            print("Vorschau fehlt", slug, i + 1, e); continue
        x, y = (i % 4) * w, (i // 4) * h
        sheet.paste(im, (x, y)); d.rectangle((x, y, x + 46, y + 46), fill="black"); d.text((x + 10, y + 3), str(i + 1), fill="white", font=font)
    os.makedirs(VOR, exist_ok=True)
    sheet.save(f"{VOR}/{slug}.jpg", quality=80)


def main():
    modus = sys.argv[1] if len(sys.argv) > 1 else ""
    if modus == "kandidaten":
        wahl = sys.argv[2].split(",") if len(sys.argv) > 2 and sys.argv[2] != "alle" else list(HAUPTSTADT)
        pfad = f"{VOR}/kandidaten.json"
        log = json.load(open(pfad, encoding="utf-8")) if os.path.exists(pfad) else {}
        for slug in wahl:
            c = kandidaten(slug)
            log[slug] = [{"nr": i + 1, **{k: x.get(k) for k in ("title", "page", "thumb", "artist", "artist_url", "desc", "download", "quelle", "lic")}} for i, x in enumerate(c)]
            bogen(slug, c); print("OK", slug, len(c), flush=True)
        os.makedirs(VOR, exist_ok=True); json.dump(log, open(pfad, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    elif modus == "waehle":
        log = json.load(open(f"{VOR}/kandidaten.json", encoding="utf-8"))
        daten = qs_foto.laden()
        for paar in sys.argv[2].split(";"):
            slug, nr, alt = paar.strip().split("=", 2)
            c = next(x for x in log[slug] if x["nr"] == int(nr))
            c = dict(c, quelle="Unsplash")
            daten[slug] = {"image": ia.save_photo(c, "qs-" + slug), "alt": alt.strip(), "credit": ia.photo_credit(c), "source": c["page"], "artist_url": c.get("artist_url") or ""}
            print("gewaehlt", slug, c["page"], flush=True)
        json.dump(daten, open(qs_foto.DATEN, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
