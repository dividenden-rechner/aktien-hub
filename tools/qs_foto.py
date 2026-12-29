# -*- coding: utf-8 -*-
"""Aufmacherfoto der Quellensteuer-Laenderseiten: einheitlich einbauen (Seiten von build_quellensteuer.py und handgeschriebene).
Die Fotodaten stehen in data/quellensteuer-fotos.json (slug -> image, alt, credit, source, artist_url)."""
import html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATEN = os.path.join(ROOT, "data", "quellensteuer-fotos.json")
MARKE = 'class="qs-hero"'


def laden():
    return json.load(open(DATEN, encoding="utf-8")) if os.path.exists(DATEN) else {}


def hero_html(f):
    esc = lambda t: html.escape(t, quote=True)
    cred = esc(f["credit"])
    if f.get("source"):
        cred = f'<a href="{esc(f["source"])}" rel="noopener nofollow">{cred}</a>'
    return (f'<figure {MARKE} style="margin:0 0 1.2rem"><img src="{esc(f["image"])}" alt="{esc(f["alt"])}" width="1200" height="675" '
            f'style="display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:cover" fetchpriority="high">'
            f'<figcaption style="font-size:.8rem;color:#6b7280;margin-top:.3rem">{cred}</figcaption></figure>\n')


def patch(seite, slug, daten=None):
    """Foto nach der Einleitung (<p class="lead">) einsetzen und og:image setzen; mehrfach aufrufbar."""
    daten = laden() if daten is None else daten
    f = daten.get(slug)
    seite = re.sub(r'<figure class="qs-hero".*?</figure>\n?', "", seite, flags=re.S)
    if not f:
        return seite
    seite, n = re.subn(r'(<p class="lead">.*?</p>\n)', lambda m: m.group(1) + hero_html(f), seite, count=1, flags=re.S)
    if n and f["image"].startswith("https://"):
        og = f["image"].split("&w=")[0].split("?w=")[0]
        og += ("&" if "?" in og else "?") + "w=1200&h=630&fit=crop&crop=entropy&q=80&fm=jpg"
        seite = re.sub(r'<meta property="og:image" content="[^"]*">', lambda m: f'<meta property="og:image" content="{html.escape(og, quote=True)}">', seite, count=1)
    return seite


def alle():
    """Alle vorhandenen Laenderseiten patchen (Aufruf: python3 tools/qs_foto.py)."""
    base = os.path.join(ROOT, "fortgeschrittene", "quellensteuer")
    daten = laden(); n = 0
    for slug in sorted(os.listdir(base)):
        p = os.path.join(base, slug, "index.html")
        if not os.path.isfile(p):
            continue
        s = open(p, encoding="utf-8").read(); neu = patch(s, slug, daten)
        if neu != s:
            open(p, "w", encoding="utf-8").write(neu); n += 1; print("Foto:", slug)
    print(n, "Seiten geaendert")


if __name__ == "__main__":
    alle()
