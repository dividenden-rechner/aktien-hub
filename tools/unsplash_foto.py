#!/usr/bin/env python3
"""Aufmacherfoto von Unsplash fuer einen vorhandenen Artikel holen (Foto-Pipeline aus ir_agent) und in den Kopf eintragen.
Aufruf: python3 tools/unsplash_foto.py <artikel.md> "<Thema/Fokus>" "<Branche>" [--freigeben]"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ir_agent as ia

def main():
    pfad, fokus, branche = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "")
    t = open(pfad, encoding="utf-8").read()
    m = re.match(r"(?s)---\n(.*?)\n---\n", t)
    kopf = m.group(1)
    titel = re.search(r'^title:\s*"(.*)"\s*$', kopf, re.M).group(1)
    slug = os.path.basename(pfad)[:-3].split("_", 1)[-1][:60]
    key = ia.api_key()
    ph = ia.pick_photo_topic([fokus.split(",")[0]], fokus, branche, key, only_unsplash=True)
    if not ph:
        raise SystemExit("kein Foto gefunden")
    rel = ia.save_photo(ph, slug)
    q = lambda x: '"' + str(x).replace('"', "'") + '"'
    neu = [f"image: {rel}", f"image_alt: {q('Foto zum Thema: ' + (ph.get('desc') or titel))}", f"image_credit: {q(ia.photo_credit(ph))}",
           f"image_source: {ph['page']}", f"image_artist_url: {ph.get('artist_url') or ''}"]
    zeilen = [z for z in kopf.split("\n") if not re.match(r"(image|image_alt|image_credit|image_source|image_artist_url):", z)]
    if "--freigeben" in sys.argv:
        zeilen = [z for z in zeilen if z.strip() != "draft: true"]
    open(pfad, "w", encoding="utf-8").write("---\n" + "\n".join(zeilen + neu) + "\n---\n" + t[m.end():])
    print("Foto:", rel, ph.get("page"), "|", ph.get("desc"))

if __name__ == "__main__":
    main()
