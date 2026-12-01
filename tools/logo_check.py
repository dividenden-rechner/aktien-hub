#!/usr/bin/env python3
"""Logo-Waechter: erkennt, ob ein Bild ein Foto statt eines Logos ist (zum Beispiel ein Gebaeude oder eine Landschaft).
Ein Logo hat wenige, flaechige Farben (oder Transparenz). Ein Foto ist deckend und hat sehr viele Farbtoene.
Wird von fetch_logos.py und hub_logos.py beim Herunterladen, vom Magazin-Bau beim Einbinden benutzt, damit nie wieder
ein Foto als Firmenlogo erscheint. Aufruf zur Pruefung aller vorhandenen Logos: python3 tools/logo_check.py"""
import io, os, re, sys, glob, collections
from PIL import Image


def ist_foto_bild(im):
    im = im.convert("RGBA").resize((64, 64))
    px = list(im.getdata())
    deckend = [p for p in px if p[3] > 128]
    if not deckend or 1 - len(deckend) / len(px) > 0.02:   # Transparenz = Logo
        return False
    farben = collections.Counter((r >> 4, g >> 4, b >> 4) for r, g, b, a in deckend)
    top8 = sum(c for _, c in farben.most_common(8)) / len(deckend)
    return len(farben) >= 150 and top8 < 0.45


def ist_foto(quelle):
    """quelle: Dateipfad oder Bytes. Im Zweifel False (kein Foto)."""
    try:
        im = Image.open(io.BytesIO(quelle) if isinstance(quelle, (bytes, bytearray)) else quelle)
        return ist_foto_bild(im)
    except Exception:
        return False


if __name__ == "__main__":
    loeschen = "--loeschen" in sys.argv
    n = 0; gefunden = []
    for p in sorted(glob.glob("assets/logos/*.png") + glob.glob("assets/logos/hub/*.png")):
        if p.endswith(".mono.png") or os.path.basename(p).startswith("combo-"):
            continue
        if ist_foto(p):
            n += 1
            print("Foto statt Logo:", p)
            if p.startswith("assets/logos/hub/"):
                gefunden.append(os.path.basename(p)[:-4])
            if loeschen:
                os.remove(p)
    if loeschen and gefunden:   # Kuerzel in assets/logos.js eintragen, damit die Seite das Foto nicht direkt von FMP nachlaedt
        js = open("assets/logos.js", encoding="utf-8").read()
        m = re.search(r"/\*FOTO\*/var FOTO = \{(.*?)\};/\*/FOTO\*/", js)
        alt = set(re.findall(r'"([^"]+)":1', m.group(1))) if m else set()
        neu = ",".join('"%s":1' % x for x in sorted(alt | set(gefunden)))
        js = re.sub(r"/\*FOTO\*/var FOTO = \{.*?\};/\*/FOTO\*/", lambda _: "/*FOTO*/var FOTO = {" + neu + "};/*/FOTO*/", js)
        open("assets/logos.js", "w", encoding="utf-8").write(js)
    print(n, "verdaechtige Dateien")


def weisses_logo_umkehren(im):
    """Reines Weiss/Hellgrau auf Transparenz (unsichtbar auf hellem Grund): Farben umdrehen, Alpha bleibt.
    Gibt (Bild, geaendert) zurueck. Kriterien: wenig deckende Flaeche, kaum Farbe, sehr hell."""
    im = im.convert("RGBA")
    d = [p for p in im.getdata() if p[3] > 40]
    if not d:
        return im, False
    n = im.width * im.height
    lum = sum(0.299 * r + 0.587 * g + 0.114 * b for r, g, b, a in d) / len(d)
    chroma = sum(max(r, g, b) - min(r, g, b) for r, g, b, a in d) / len(d)
    if not (len(d) / n < 0.7 and chroma < 12 and lum > 205):
        return im, False
    out = [(max(20, 255 - r), max(25, 255 - g), max(30, 255 - b), a) for r, g, b, a in im.getdata()]
    res = Image.new("RGBA", im.size)
    res.putdata(out)
    return res, True


def weisse_teile_umfaerben(im):
    """Weisse Teile eines mehrfarbigen Logos auf Transparenz (z. B. weisses 'Kraft' neben rotem 'Heinz') werden auf hellem Grund
    unsichtbar: zusammenhaengende weisse Flaechen, die an die Transparenz grenzen, bekommen ein dunkles Marineblau.
    Weisse Schrift innerhalb farbiger Flaechen bleibt weiss. Gibt (Bild, geaendert) zurueck."""
    try:
        import numpy as np
        from scipy import ndimage as ndi
    except ImportError:
        return im, False
    im = im.convert("RGBA")
    a = np.array(im)
    alpha = a[..., 3]
    if (alpha < 40).mean() < 0.25:                      # kaum Transparenz: Kachel-Logo, nichts tun
        return im, False
    rgb = a[..., :3].astype(int)
    weiss = (alpha > 40) & (rgb.min(axis=2) > 225)
    farbig = (alpha > 40) & ~weiss
    if weiss.sum() < 40 or farbig.sum() < 0.08 * (weiss.sum() + farbig.sum()):
        return im, False                                 # nur weiss (anderer Fall) oder fast nur Farbe
    lab, n = ndi.label(weiss)
    frei = ndi.binary_dilation(alpha < 40, iterations=2)
    ys, xs = np.where(alpha > 40)
    ges = (ys.max() - ys.min() + 1) * (xs.max() - xs.min() + 1)
    sl = ndi.find_objects(lab)
    hit = []
    for k in np.unique(lab[frei & weiss]):
        if k <= 0:
            continue
        fl = (lab[sl[k - 1]] == k)
        box = fl.shape[0] * fl.shape[1]
        if fl.sum() / ges > 0.4 or fl.sum() / box > 0.8 and box / ges > 0.15:
            return im, False                             # weisser Hintergrundblock im Logo: nicht anfassen
        comp = lab == k
        rand = ndi.binary_dilation(comp) & ~comp
        if rand.sum() and (rand & farbig).sum() / rand.sum() > 0.3:
            continue                                     # weisser Saum um farbige Formen: so lassen
        hit.append(k)
    if not hit:
        return im, False
    m = np.isin(lab, hit)
    m = ndi.binary_dilation(m, iterations=1) & (alpha > 40) & (rgb.min(axis=2) > 200)   # Randpixel mitnehmen
    if m.sum() < 40:
        return im, False
    b = a.copy()
    b[m, 0], b[m, 1], b[m, 2] = 20, 32, 43
    from PIL import Image as _I
    return _I.fromarray(b, "RGBA"), True


def kachel_farbe(path):
    """Kachel-Logo (Bildflaeche mit eigenem, deckendem Hintergrund, z. B. schwarz): Hintergrundfarbe als #rrggbb, sonst None.
    Solche Logos sollen die Plakette ganz fuellen (ohne Rand)."""
    try:
        im = Image.open(path).convert("RGBA")
        bb = im.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
        if not bb:
            return None
        x0, y0, x1, y1 = bb
        pts = [(x0 + 2, y0 + 2), (x1 - 3, y0 + 2), (x0 + 2, y1 - 3), (x1 - 3, y1 - 3)]
        cs = [im.getpixel(p) for p in pts]
        if any(c[3] < 230 for c in cs):
            return None
        if max(max(c[:3]) - min(c[:3]) for c in cs) > 60 and False:
            return None
        ref = cs[0]
        if any(sum(abs(c[i] - ref[i]) for i in range(3)) > 60 for c in cs):
            return None
        al = im.crop(bb).getchannel("A")
        if sum(1 for v in al.getdata() if v > 200) / max(1, al.width * al.height) < 0.92:
            return None                                  # Wortmarke mit dunklen Ecken (z. B. IBM), keine Kachel
        # nur dunkle Kacheln (helle Kacheln sehen auf dem weissen Grund ohnehin ordentlich aus)
        if 0.299 * ref[0] + 0.587 * ref[1] + 0.114 * ref[2] > 90:
            return None
        return "#%02x%02x%02x" % ref[:3]
    except Exception:
        return None
