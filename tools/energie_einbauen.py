#!/usr/bin/env python3
"""Setzt den Energiemarkt-Datenblock in die Firmenseiten (aktien-hub/<slug>/) der zugeordneten Oel-, Gas- und Stromwerte ein
und haelt die Zahlen aktuell (ersetzt einen vorhandenen Block). Zuordnung: tools/energie_block.py (KLASSEN), Slugs: data/firmenseiten.json."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import energie_block as EB

ROOT = EB.ROOT
os.chdir(ROOT)
RE_BLOCK = re.compile(r'<section class="em energie-block">.*?</section>', re.S)


def main():
    d = json.load(open("data/firmenseiten.json", encoding="utf-8"))
    slugs = {x["sym"]: x["slug"] for x in d.get("firmen", [])}
    if os.path.exists("data/firmen-slugs.json"):
        for k, v in json.load(open("data/firmen-slugs.json", encoding="utf-8")).items():
            slugs.setdefault(k, v)
    syms = {s for k, _, _ in EB.KLASSEN for s in k}
    n = fehlt = 0
    for sym in sorted(syms):
        slug = slugs.get(sym) or slugs.get(sym.upper())
        if isinstance(slug, dict):
            slug = slug.get("slug")
        if not slug:
            fehlt += 1; continue
        p = f"aktien-hub/{slug}/index.html"
        if not os.path.exists(p):
            fehlt += 1; continue
        h = open(p, encoding="utf-8").read()
        b = EB.block(sym, "../../")
        if not b:
            continue
        if RE_BLOCK.search(h):
            neu = RE_BLOCK.sub(lambda m: b, h, count=1)
        else:
            marke = re.search(r"<h2>Aktuelle Artikel</h2>|<h2>Häufige Fragen</h2>|<h2>Weiterlesen</h2>|<p class=\"note\">|</article>", h)
            if not marke:
                fehlt += 1; continue
            neu = h[:marke.start()] + b + h[marke.start():]
        if neu != h:
            open(p, "w", encoding="utf-8").write(neu); n += 1
    print(f"Energiemarkt-Block: {n} Seiten aktualisiert, {fehlt} ohne Seite")


if __name__ == "__main__":
    main()
