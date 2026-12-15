#!/usr/bin/env python3
"""Raeumt doppelte Kurzmeldungen auf (gleiches Ereignis zweimal online). Laeuft vor jedem Seitenbau der Bots.

Doppelt ist eine Kurzmeldung, wenn es innerhalb von 3 Tagen zur selben Firma gibt:
  - eine Meldung aus derselben SEC-Einreichung (gleiche Accession-Nummer in quelle_url), oder
  - eine Meldung derselben Themengruppe mit aehnlicher Ueberschrift (Wortueberschneidung ab 30 %).
Behalten wird ein langer Artikel, sonst die laengste Kurzmeldung. Lange Artikel werden nie geloescht.
Die alte Adresse leitet auf die behaltene Fassung weiter (data/duplikate-weiterleitungen.json, liest tools/build_magazin.py).
--dry zeigt nur an."""
import os, re, sys, glob, json
from datetime import datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kurzmeldungen import cat_group, sec_nummer
import artikel as A

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEITER = os.path.join(ROOT, "data", "duplikate-weiterleitungen.json")


def worte(t):
    return {w[:7] for w in re.findall(r"[a-zäöüß0-9]{4,}", t.lower())}


def meta(f):
    t = open(f, encoding="utf-8").read(); h = t.split("---")[1]
    g = lambda n: (re.search(rf'^{n}:\s*"?(.*?)"?\s*$', h, re.M) or [None, ""])[1]
    return {"f": f, "slug": A.slug_of(f), "sym": g("logo_symbol"), "cat": g("category"), "typ": g("typ") or "lang", "title": g("title"),
            "date": datetime.strptime(g("date")[:16], "%Y-%m-%d %H:%M"), "acc": sec_nummer(g("quelle_url")),
            "draft": bool(re.search(r"^draft:\s*true", h, re.M)), "len": len(t)}


def gleich(a, b):
    if abs(a["date"] - b["date"]) > timedelta(days=3):
        return False
    if a["acc"] and a["acc"] == b["acc"]:
        return True
    if cat_group(a["cat"]) != cat_group(b["cat"]):
        return False
    wa, wb = worte(a["title"]), worte(b["title"])
    return len(wa & wb) / max(1, len(wa | wb)) >= 0.3


def main():
    dry = "--dry" in sys.argv
    ms = [m for m in (meta(f) for f in A.all_md()) if m["sym"] and not m["draft"]]
    weiter = json.load(open(WEITER, encoding="utf-8")) if os.path.exists(WEITER) else {}
    by = {}
    for m in ms:
        by.setdefault(m["sym"], []).append(m)
    weg = set()
    for sym, l in by.items():
        l.sort(key=lambda m: m["date"])
        for i, a in enumerate(l):
            gruppe = [a] + [b for b in l[i + 1:] if gleich(a, b)]
            gruppe = [m for m in gruppe if m["f"] not in weg]
            if len(gruppe) < 2 or all(m["typ"] != "kurz" for m in gruppe):
                continue
            keep = max((m for m in gruppe if m["typ"] != "kurz"), key=lambda m: m["len"], default=None) or max(gruppe, key=lambda m: m["len"])
            for m in gruppe:
                if m is keep or m["typ"] != "kurz":
                    continue
                print(("[dry] " if dry else "") + "entferne", os.path.basename(m["f"]), "| behalte", os.path.basename(keep["f"]))
                weg.add(m["f"])
                if not dry:
                    os.remove(m["f"])
                    for x in glob.glob(os.path.join(ROOT, "assets/magazin", m["slug"] + "*")):
                        os.remove(x)
                    weiter[m["slug"]] = keep["slug"]
    # Ketten aufloesen (a -> b -> c wird a -> c)
    for k in list(weiter):
        z, n = weiter[k], 0
        while z in weiter and n < 10:
            z, n = weiter[z], n + 1
        weiter[k] = z
    if not dry and weg:
        json.dump(dict(sorted(weiter.items())), open(WEITER, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(weg), "doppelte Kurzmeldungen")


if __name__ == "__main__":
    main()
