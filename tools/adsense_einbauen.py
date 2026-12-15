"""Baut das Google-AdSense-Skript in den <head> aller HTML-Seiten eines Ordners ein.

Laeuft nur beim Strato-Deploy (nach live_filter.py), damit die GitHub-Testseite keine Werbung zeigt.
Die Einwilligung (Cookie-Banner) kommt ueber die Datenschutz-Meldung, die in AdSense eingerichtet ist,
und wird ueber dasselbe Skript geladen. Welche Anzeigen wo erscheinen, steuert AdSense (automatische Anzeigen).
Aufruf: python3 tools/adsense_einbauen.py _site
"""
import pathlib
import sys

CLIENT = "ca-pub-5536616724453008"
SNIPPET = (
    '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client='
    + CLIENT + '" crossorigin="anonymous"></script>'
)
# Keine Werbung auf versteckten Werkstatt-Seiten, Konto-/Login-Seiten und Bestaetigungsseiten
AUSNAHMEN = ("story-werkstatt-", "konto/", "worker-konto/", "newsletter-bestaetigt/", "404.html")


def main():
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "_site")
    n = 0
    for f in root.rglob("*.html"):
        rel = f.relative_to(root).as_posix()
        if any(a in rel for a in AUSNAHMEN):
            continue
        t = f.read_text(encoding="utf-8", errors="replace")
        if "adsbygoogle.js" in t:
            continue
        i = t.lower().find("</head>")
        if i < 0:
            continue
        f.write_text(t[:i] + SNIPPET + t[i:], encoding="utf-8")
        n += 1
    print(f"AdSense in {n} Seiten eingebaut")


if __name__ == "__main__":
    main()
