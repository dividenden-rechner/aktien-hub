#!/usr/bin/env python3
"""Schnellspur fuer neue Artikel: laedt nur die gerade geaenderten oeffentlichen Dateien auf Strato (Artikelseite, Bilder, Logos,
Uebersichtsseiten, Feeds), ohne die ganze Seite neu zu bauen. Die Dateien werden genauso aufbereitet wie im vollen Deploy
(live_filter, Analytics, Social-Links) und in .deploy-manifest.json eingetragen, damit der volle Lauf sie als unveraendert erkennt.
Es wird nichts geloescht, das macht der volle Deploy.

Aufruf (im Workflow nach dem Bauen, vor dem Commit):  python3 tools/deploy_schnell.py [--seit <commit>] [--trocken]
Dateiliste = geaenderte und neue Dateien im Arbeitsverzeichnis (git) plus alles seit <commit>.
Noetig: STRATO_SFTP_HOST, STRATO_SFTP_USER, STRATO_SFTP_PASS, STRATO_SFTP_DIR (wie deploy_strato.py)."""
import argparse, io, json, os, posixpath, re, shutil, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.argv, _argv = [sys.argv[0], "_schnell"], sys.argv      # live_filter liest sys.argv beim Import
import live_filter as lf
import deploy_strato as ds
sys.argv = _argv

TMP = "_schnell"
ZEITLIMIT = 240      # Sekunden fuer den Upload; der Rest bleibt dem vollen Deploy
MAX_ALT = 60         # geaenderte, schon bekannte Seiten: bei mehr als so vielen nur Uebersichten und Feeds mitnehmen


def geaendert(seit):
    out = set()
    def git(*a):
        return subprocess.run(["git", *a], capture_output=True, text=True, cwd=ROOT).stdout.split("\0")
    neu = set(git("ls-files", "-o", "--exclude-standard", "-z"))
    alt = set(git("ls-files", "-m", "-z"))
    if seit and not set(seit) <= {"0"}:
        alt.update(git("diff", "--name-only", "-z", seit, "HEAD"))
    alt -= neu
    if len([x for x in alt if x]) > MAX_ALT:    # Seitenleisten aller Artikel aendern sich: nur Uebersichten, Feeds, Sitemap
        alt = {x for x in alt if "/" not in x or x.startswith(("magazin/feed", "news/index", "magazin/index", "data/"))}
    out.update(neu); out.update(alt)
    res = []
    for p in sorted(x for x in out if x):
        top = p.split("/")[0]
        if top in lf.SKIP or top in lf.HID or top.startswith(".") or p in lf.SKIP_FILES or "/" not in p and p.endswith(".md"):
            continue
        if any(p.startswith(x + "/") for x in lf.SKIP_PFADE) or top == lf.TEST:
            continue
        if os.path.isfile(p):
            res.append(p)
    return res


def aufbereiten(p):
    """Wie live_filter.main fuer eine Datei: Kopie nach _schnell, dann Filter und Adress-Ersetzung."""
    z = os.path.join(TMP, p); os.makedirs(os.path.dirname(z), exist_ok=True); shutil.copy2(p, z)
    f = os.path.basename(p)
    try:
        if f.endswith(".html"):
            s = open(z, encoding="utf-8").read(); open(z, "w", encoding="utf-8").write(lf.neu(lf.filtern(s)))
        elif f == "sitemap.xml":
            s = open(z, encoding="utf-8").read()
            s = re.sub(r"<url><loc>" + re.escape(lf.ALT) + r"(?:" + lf.hid_alt() + r")/[^<]*</loc>.*?</url>\n?", "", s, flags=re.S)
            open(z, "w", encoding="utf-8").write(lf.neu(s))
        elif f in ("llms.txt", "robots.txt"):
            zl = [l for l in open(z, encoding="utf-8").read().split("\n") if not re.search(r"(?:^|[\s(<\"])(?:" + re.escape(lf.ALT) + r"|/)(?:" + lf.hid_alt() + r")/", l)]
            open(z, "w", encoding="utf-8").write(lf.neu("\n".join(zl)))
        elif lf.NEU and f.endswith((".xml", ".txt", ".json", ".webmanifest")) and f != "live.json":
            s = open(z, encoding="utf-8").read(); open(z, "w", encoding="utf-8").write(lf.neu(s))
    except UnicodeDecodeError:
        pass
    return z


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seit", default=""); ap.add_argument("--trocken", action="store_true"); a = ap.parse_args()
    liste = geaendert(a.seit)
    print(f"{len(liste)} geaenderte oeffentliche Dateien")
    if not liste:
        return
    if os.path.exists(TMP): shutil.rmtree(TMP)
    os.makedirs(TMP)
    for p in liste: aufbereiten(p)
    subprocess.run([sys.executable, "tools/analytics_einbauen.py", TMP], check=False)
    subprocess.run([sys.executable, "tools/adsense_einbauen.py", TMP], check=False)
    subprocess.run([sys.executable, "tools/social_links.py", TMP], check=False)
    sums = {p: ds.sha(os.path.join(TMP, p)) for p in liste}
    if a.trocken:
        for p in liste: print(" ", p)
        return
    base = os.environ.get("STRATO_SFTP_DIR", "").rstrip("/")
    rp = lambda k: posixpath.join(base, k) if base else k
    c = ds.connect()
    try: old = json.load(c.open(rp(ds.MANIFEST)))
    except Exception: old = {}
    todo = [p for p in liste if old.get(p) != sums[p]]
    print(f"Hochladen: {len(todo)}, unveraendert: {len(liste) - len(todo)}")
    made = set(); ds.mkdirs(c, base, made)
    fehler = []
    t0 = time.time(); offen = []
    for p in todo:
        if time.time() - t0 > ZEITLIMIT:
            offen.append(p); continue
        try:
            ds.mkdirs(c, posixpath.dirname(rp(p)), made); c.put(os.path.join(TMP, p), rp(p))
        except Exception as e:
            try: c = ds.connect(); ds.mkdirs(c, posixpath.dirname(rp(p)), made); c.put(os.path.join(TMP, p), rp(p))
            except Exception as e2: fehler.append((p, str(e2)[:100]))
    try: neu = json.load(c.open(rp(ds.MANIFEST)))     # frisch lesen, falls der volle Deploy inzwischen schrieb
    except Exception: neu = old
    ausgelassen = {f for f, _ in fehler} | set(offen)
    if offen: print(f"Zeitlimit erreicht, {len(offen)} Dateien bleiben dem vollen Deploy")
    neu.update({p: s for p, s in sums.items() if p not in ausgelassen})
    c.putfo(io.BytesIO(json.dumps(neu).encode()), rp(ds.MANIFEST)); c.close()
    seiten = [p[: -len("index.html")] for p in todo if p.endswith("index.html")]
    open(os.path.join(ROOT, "_geaendert.txt"), "w", encoding="utf-8").write("\n".join(seiten))
    print(f"Fertig: {len(todo) - len(fehler)} hochgeladen, {len(fehler)} Fehler")
    for p, e in fehler: print("  Fehler:", p, e)
    shutil.rmtree(TMP, ignore_errors=True)
    subprocess.run([sys.executable, "tools/indexnow.py"], check=False)
    if fehler: sys.exit(1)


if __name__ == "__main__":
    main()
