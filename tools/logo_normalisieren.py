#!/usr/bin/env python3
"""Logos vereinheitlichen: weissen Hintergrund (vom Rand her) transparent machen, auf den Inhalt zuschneiden,
quadratisch mit kleinem Rand auf 160 x 160 setzen. Dadurch fuellen Logos ihre Kachel, und die Seite
setzt keinen dunklen Rahmen mehr um Logos mit weissem Hintergrund.
Aufruf: python3 tools/logo_normalisieren.py [Datei ...]   (ohne Argument: alle in assets/logos/hub)
Als Modul: normalisiere_bytes(b) -> PNG-Bytes (oder None, wenn nichts zu tun/zu riskant)."""
import io, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

ZIEL = 160
RAND = 0.05      # Anteil der Kantenlaenge als Rand um den Inhalt
WEISS = 238      # ab diesem Wert in allen Kanaelen gilt ein Pixel als Weiss
MARKE = (1, 1)   # Kennung: normalisierte Dateien sind exakt 160 x 160


def _weissgrund_entfernen(a):
    rgb, al = a[..., :3], a[..., 3]
    weiss = (rgb.min(axis=2) >= WEISS) & (al > 200)
    lab, n = ndimage.label(weiss)
    if n == 0:
        return a
    rand = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    if not rand:
        return a
    weg = np.isin(lab, list(rand))
    if weg.mean() > 0.97:          # fast alles weiss: weisses Logo auf weiss, lieber nicht anfassen
        return a
    b = a.copy()
    b[weg, 3] = 0
    return b


def normalisiere_bild(im):
    a = np.array(im.convert("RGBA"))
    if (a[..., 3] > 200).mean() > 0.9:          # deckend: Weissgrund vom Rand her entfernen
        a = _weissgrund_entfernen(a)
    inhalt = a[..., 3] > 20
    if inhalt.sum() < 0.01 * inhalt.size:
        return None
    ys, xs = np.where(inhalt)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = a.shape[:2]
    seite = max(w, h)
    pad = int(round(seite * RAND))
    feld = np.zeros((seite + 2 * pad, seite + 2 * pad, 4), np.uint8)
    y0, x0 = pad + (seite - h) // 2, pad + (seite - w) // 2
    feld[y0:y0 + h, x0:x0 + w] = a
    out = Image.fromarray(feld, "RGBA").resize((ZIEL, ZIEL), Image.LANCZOS)
    return out


def normalisiere_bytes(b):
    try:
        out = normalisiere_bild(Image.open(io.BytesIO(b)))
    except Exception:
        return None
    if out is None:
        return None
    buf = io.BytesIO()
    out.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def main(args):
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "logos", "hub")
    dateien = args or [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith(".png")]
    neu = aus = 0
    for f in dateien:
        try:
            roh = open(f, "rb").read()
            if Image.open(io.BytesIO(roh)).size == (ZIEL, ZIEL):
                aus += 1
                continue
            res = normalisiere_bytes(roh)
        except Exception:
            res = None
        if res:
            open(f, "wb").write(res)
            neu += 1
        else:
            aus += 1
    print("normalisiert:", neu, "| unveraendert:", aus)


if __name__ == "__main__":
    main(sys.argv[1:])
