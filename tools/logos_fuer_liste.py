#!/usr/bin/env python3
"""Holt fehlende Firmenlogos fuer eine Liste (Kuerzel:Domain) und legt sie unter assets/logos/<kuerzel>.png ab.
Nutzt die Quellen aus tools/fetch_logos.py (FMP, Firmenwebsite, Google, DuckDuckGo). Aufruf: python3 tools/logos_fuer_liste.py"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_logos as f
L = json.load(open("data/logos-bedarf.json", encoding="utf-8"))
os.makedirs(f.OUT, exist_ok=True)
for sym, dom in L.items():
    key = sym.lower().replace(".", "-")
    out = f"{f.OUT}/{key}.png"
    if os.path.exists(out):
        continue
    for label, fn, arg in (("FMP", f.from_fmp, sym), ("Website", f.from_site, dom), ("Google", f.from_google, dom), ("DuckDuckGo", f.from_ddg, dom)):
        png = fn(arg)
        if png:
            open(out, "wb").write(png); print(sym, "->", label); break
    else:
        print(sym, "-> nichts gefunden")
