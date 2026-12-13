"""Daten für den Aktienvergleich auf aktien-hub/vergleich/.

1) data/vergleich-index.json: Firmen mit Jahreswerten (sec.k, mindestens zwei Geschäftsjahre in einer Kennzahl).
   Die Jahreswerte selbst lädt die Seite je Firma aus data/firma-ansicht/<sym>.json.
2) data/vergleich-peers.json: Peer-Gruppen für den Peer-Vergleich. Die bisherigen Gruppen aus data/peers.json (vor allem USA)
   plus die internationalen Gruppen aus data/dividende-peers.json (gleiches Geschäftsmodell, auch über Ländergrenzen,
   z. B. britische REITs, BASF/Evonik). Aufgenommen werden nur Firmen, für die es Kennzahlen gibt.
3) data/firmenfarben.json: Hauptfarbe je Firmenlogo (assets/logos/hub/<SYM>.png) für die Linien im Einzelaktienvergleich.

Läuft am Ende von tools/build_dividendenseiten.py mit, damit alles bei jedem Seitenbau aktuell ist.
Aufruf: python3 tools/build_vergleich_index.py
"""
import colorsys, glob, hashlib, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANZ = os.path.join(ROOT, "data", "firma-ansicht")


def lade(rel):
    try:
        return json.load(open(os.path.join(ROOT, rel), encoding="utf-8"))
    except Exception:
        return None


def index_bauen():
    out = []
    for f in sorted(glob.glob(os.path.join(ANZ, "*.json"))):
        try:
            d = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        sec = d.get("sec") or {}
        k = sec.get("k") or {}
        jahre = {key for key, pts in k.items() if len({str(p[0])[:4] for p in pts if p and p[1] is not None}) >= 2}
        if not jahre:
            continue
        out.append({"sym": os.path.basename(f)[:-5], "n": anzeige(sec.get("n") or os.path.basename(f)[:-5]),
                    "w": sec.get("w") or "", "k": sorted(jahre)})
    json.dump({"firmen": out}, open(os.path.join(ROOT, "data", "vergleich-index.json"), "w", encoding="utf-8"), ensure_ascii=False)
    return out


def anzeige(name):
    """Börsennamen lesbar machen (SUPERMARKET INCOME REIT PLC -> Supermarket Income REIT, COCA COLA CO -> Coca Cola)."""
    n = str(name or "").strip().replace("\xa0", " ")
    n = re.sub(r"\s*\((the)\)$", "", n, flags=re.I)
    n = re.sub(r"^the\s+", "", n, flags=re.I)
    vorher = None
    while vorher != n:
        vorher = n
        n = re.sub(r"[,\s&]+$", "", n)
        n = re.sub(r"[,\s]+(public limited company|company|corporation|incorporated|plc|inc\.?|corp\.?|co\.?|ltd\.?|limited|ag|se|n\.v\.|s\.a\.|/[a-z]{2}/?)$", "", n, flags=re.I).strip()
    woerter = n.split()
    if sum(w.isupper() for w in woerter) >= max(1, len(woerter) // 2):
        n = " ".join(w if w in ("REIT", "AG", "SE", "BDC", "US", "UK", "&") or len(w) <= 3 or "&" in w or not w.isupper() else w.capitalize() for w in woerter)
    return n or str(name)


def peers_bauen():
    kz = (lade("data/kennzahlen.json") or {}).get("werte") or {}
    gruppen, gesehen = [], set()
    for g in (lade("data/peers.json") or {}).get("gruppen", []):
        m = [[s, n] for s, n in g["members"] if s in kz] or g["members"]
        gruppen.append({"name": g["name"], "members": m}); gesehen.add(g["name"].lower())
    for g in (lade("data/dividende-peers.json") or {}).get("gruppen", []):
        m = [[s, anzeige(kz[s].get("name") or s)] for s in g["members"] if s in kz]
        if len(m) < 2 or g["name"].lower() in gesehen:
            continue
        # Überschneidet sich die Gruppe mit einer vorhandenen (z. B. „Tabak“ und „Tabak & Konsum“), dort ergänzen statt doppelt anlegen
        ziel = next((x for x in gruppen if len({a for a, _ in x["members"]} & {a for a, _ in m}) >= 2), None)
        if ziel:
            da = {a for a, _ in ziel["members"]}
            ziel["members"] += [e for e in m if e[0] not in da][: max(0, 12 - len(ziel["members"]))]
            continue
        gruppen.append({"name": g["name"], "members": m}); gesehen.add(g["name"].lower())
    # Internationale Ergänzung je Gruppe (data/vergleich-peers-international.json)
    intl = (lade("data/vergleich-peers-international.json") or {}).get("gruppen", {})
    for g in gruppen:
        da = {a for a, _ in g["members"]}
        g["members"] += [[s, anzeige(kz[s].get("name") or s)] for s in intl.get(g["name"], []) if s in kz and s not in da]
    gruppen.sort(key=lambda g: g["name"].lower())
    json.dump({"gruppen": gruppen}, open(os.path.join(ROOT, "data", "vergleich-peers.json"), "w", encoding="utf-8"), ensure_ascii=False)
    return gruppen


def logofarbe(pfad):
    """Häufigste kräftige Farbe im Logo; Weiß, Schwarz, Grau und Transparenz zählen nicht."""
    from PIL import Image
    try:
        im = Image.open(pfad).convert("RGBA")
    except Exception:
        return None
    im.thumbnail((64, 64))
    zaehl = {}
    for r, g, b, a in (im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata()):
        if a < 128:
            continue
        h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        if s < 0.25 or l > 0.88 or l < 0.12:
            continue
        key = (r // 24, g // 24, b // 24)
        zaehl[key] = zaehl.get(key, 0) + 1
    if not zaehl or sum(zaehl.values()) < 20:
        return None
    r, g, b = [min(255, v * 24 + 12) for v in max(zaehl, key=zaehl.get)]
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    if l > 0.62:   # zu hell für eine Linie auf Weiß: abdunkeln
        r, g, b = [int(round(x * 255)) for x in colorsys.hls_to_rgb(h, 0.55, s)]
    return "#%02x%02x%02x" % (r, g, b)


def farben_bauen():
    pfad = os.path.join(ROOT, "data", "firmenfarben.json")
    alt = lade("data/firmenfarben.json") or {}
    neu = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "assets", "logos", "hub", "*.png"))):
        sym = os.path.basename(f)[:-4]
        stempel = hashlib.md5(open(f, "rb").read()).hexdigest()[:8]
        if sym in alt and isinstance(alt[sym], list) and alt[sym][1] == stempel:
            neu[sym] = alt[sym]; continue
        c = logofarbe(f)
        if c:
            neu[sym] = [c, stempel]
    json.dump(neu, open(pfad, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    return neu


def main():
    out = index_bauen()
    g = peers_bauen()
    fa = farben_bauen()
    print(f"Vergleich: {len(out)} Firmen, {len(g)} Peer-Gruppen, {len(fa)} Logofarben")


if __name__ == "__main__":
    main()
