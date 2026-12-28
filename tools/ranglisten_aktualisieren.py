"""Ranglisten neu rechnen, ohne Fotos und Dateinamen zu verlieren.
build_ranglisten.py loescht den Ordner und legt ihn unter dem heutigen Datum neu an (Fotos weg). Dieses Skript rechnet dieselben Listen,
schreibt sie aber in die vorhandenen Dateien unter content/magazin/9200_2026-11-27/ und uebernimmt dort image, image_alt, image_credit,
image_source und image_artist_url. Listen, die diesmal nicht zustande kommen, bleiben unveraendert.
Aufruf: python3 tools/ranglisten_aktualisieren.py [slug ...]   (ohne Angabe: alle Listen)"""
import glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_ranglisten as B

DIR = "content/magazin/9200_2026-11-27"
NEU_ERLAUBT = {"reits", "bdcs"}
BILD = ("image", "image_alt", "image_credit", "image_source", "image_artist_url")


def kopf_split(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    return (m.group(1), text[m.end():]) if m else ("", text)


def main(nur):
    W = B.lade()
    vorhanden = {re.sub(r"^\d+_\d+-", "", os.path.basename(f))[:-3]: f for f in glob.glob(f"{DIR}/*.md")}
    neu = alt = 0
    for metrik, reg in B.PLAN:
        t, slug = B.titel_und_slug(metrik, reg)
        if nur and slug not in nur:
            continue
        res = B.erzeuge(metrik, reg, W, 0)
        if not res:
            print("unveraendert:", slug); alt += 1; continue
        _, text = res
        if slug not in vorhanden:
            # Neue Listen (REITs, BDCs) bekommen eine eigene Datei; Bilder kommen über ranglisten-fotos.py dazu
            if metrik not in NEU_ERLAUBT:
                print("unveraendert:", slug); alt += 1; continue
            datei = f"{DIR}/9291_{B.HEUTE.strftime('%m%d')}-{slug}.md"
            open(datei, "w", encoding="utf-8").write(text)
            neu += 1; print("neu:", slug); continue
        datei = vorhanden[slug]
        alt_kopf, _ = kopf_split(open(datei, encoding="utf-8").read())
        neu_kopf, rest = kopf_split(text)
        bild = [z for z in alt_kopf.split("\n") if z.split(":")[0] in BILD]
        zeilen = [z for z in neu_kopf.split("\n") if z.split(":")[0] not in BILD] + bild
        open(datei, "w", encoding="utf-8").write("---\n" + "\n".join(zeilen) + "\n---\n" + rest)
        neu += 1
    print(neu, "Listen neu,", alt, "unveraendert")


if __name__ == "__main__":
    main(set(sys.argv[1:]))
