#!/usr/bin/env python3
"""Handgepflegte SEC-Werte (data/sec/manuell.json) in fundamentals bzw. TTM einspielen.
Ruft sec_fundamentals.py beim Schreiben auf; als Skript flickt es data/sec/fundamentals.json direkt."""
import json, os

PFAD = "data/sec/manuell.json"


def lade():
    try:
        return json.load(open(PFAD, encoding="utf-8")).get("firmen", {})
    except Exception:
        return {}


def fundamentals(firmen):
    n = 0
    for sym, m in lade().items():
        f = firmen.get(sym)
        if not f:
            continue
        for k in m.get("entfernen", []):
            f["k"].pop(k, None)
        for k, reihe in (m.get("k") or {}).items():
            f["k"][k] = [list(x) for x in reihe]
        n += 1
    return n


def ttm(firmen):
    for sym, m in lade().items():
        t = (m.get("ttm") or {})
        stand = m.get("ttm_stand")      # Handwerte gelten nur fuer dieses SEC-Quartal; danach greifen wieder die automatischen Werte
        if stand and (firmen.get(sym) or {}).get("letztes_quartal") != stand:
            continue
        if t and sym in firmen:
            firmen[sym].setdefault("ttm", {}).update({k: v for k, v in t.items() if v is not None})


if __name__ == "__main__":
    p = "data/sec/fundamentals.json"
    d = json.load(open(p, encoding="utf-8"))
    print("angewendet:", fundamentals(d["firmen"]))
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
