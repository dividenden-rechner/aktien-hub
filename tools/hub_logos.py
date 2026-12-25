#!/usr/bin/env python3
"""Speichert Firmenlogos im Repo: assets/logos/hub/<KUERZEL>.png (eine Datei je Firma).
Quelle: FMP-Symbolbild, sonst Google-Favicon der Firmen-Domain (aus assets/logos.js). Bereits vorhandene Logos bleiben. Jedes neue Logo wird zugeschnitten, vom Weissgrund befreit und quadratisch gesetzt (tools/logo_normalisieren.py).
Fehlt beides, entsteht keine Datei; die Seite zeigt dann den Buchstaben.
Laeuft im GitHub-Workflow (dort ist das Netz offen)."""
import os, re, sys, json, time, urllib.request, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "logos", "hub")
UA = "Mozilla/5.0 (compatible; DividendenRechnerLogoBot/1.0; +https://www.dividenden-rechner.de)"
SIG = [b"\x89PNG", b"\xff\xd8\xff", b"GIF8", b"RIFF"]

def universum():
    k = json.load(open(os.path.join(ROOT, "data", "kennzahlen.json")))["werte"]
    syms = set(k.keys())
    fn = os.path.join(ROOT, "data", "firmennews")
    if os.path.isdir(fn):
        syms |= {f[:-5] for f in os.listdir(fn) if f.endswith(".json")}
    return sorted(syms)

def domains():
    # Domains aus assets/logos.js (BY-Map: Kuerzel -> Domain)
    js = open(os.path.join(ROOT, "assets", "logos.js"), encoding="utf-8").read()
    d = {m.group(2): m.group(3) for m in re.finditer(r'\["([^"]+)",\s*"([^"]+)",\s*"([^"]+)"\]', js)}
    try:
        for g in json.load(open(os.path.join(ROOT, "data", "griechenland.json"), encoding="utf-8"))["firmen"]:
            d.setdefault(g["sym"], g["dom"])
    except Exception:
        pass
    try:
        for k, v in json.load(open(os.path.join(ROOT, "data", "logo-domains.json"), encoding="utf-8")).items():
            if not k.startswith("_"):
                d[k] = v
    except Exception:
        pass
    # Webseiten aus den Einbau-Paketen (data/import/*.json, Feld Webseite) als weitere Domainquelle
    import glob
    for p in glob.glob(os.path.join(ROOT, "data", "import", "*.json")):
        try:
            j = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        fi = j.get("firmen") if isinstance(j, dict) else None
        for x in fi if isinstance(fi, list) else []:
            if not isinstance(x, dict):
                continue
            s = x.get("Kürzel") or x.get("Kuerzel") or x.get("Kurzel")
            w = x.get("Webseite") or x.get("Website")
            if s and w:
                h = urllib.parse.urlparse(w if "//" in w else "//" + w).netloc.lower().removeprefix("www.")
                if "." in h:
                    d.setdefault(s, h)
    return d

def laden(url):
    try:
        b = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=20).read()
        if not (len(b) > 200 and any(b.startswith(s) for s in SIG)): return None
        from logo_check import ist_foto
        return None if ist_foto(b) else b
    except Exception:
        return None

def main():
    os.makedirs(OUT, exist_ok=True)
    dom = domains(); neu = 0; fehl = []
    for sym in universum():
        ziel = os.path.join(OUT, sym + ".png")
        if os.path.exists(ziel) and os.path.getsize(ziel) > 200: continue
        b = laden("https://images.financialmodelingprep.com/symbol/" + urllib.parse.quote(sym) + ".png")
        if not b and sym in dom:
            b = laden("https://t1.gstatic.com/faviconV2?client=SOCIAL&type=FAVICON&fallback_opts=TYPE,SIZE,URL&url=https://" + urllib.parse.quote(dom[sym]) + "&size=128")
        if b:
            from logo_normalisieren import normalisiere_bytes
            open(ziel, "wb").write(normalisiere_bytes(b) or b); neu += 1
        else:
            fehl.append(sym)
        time.sleep(0.3)
    print("neu gespeichert:", neu, "| ohne Logo:", len(fehl), fehl[:30])

if __name__ == "__main__":
    main()
