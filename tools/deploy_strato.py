#!/usr/bin/env python3
"""Laedt die gebaute Seite per SFTP auf den Strato-Webspace. Nur geaenderte Dateien (Pruefsumme-Liste .deploy-manifest.json auf dem Server),
entfernte Dateien werden geloescht, aber nur solche, die dieses Skript selbst hochgeladen hat.
Aufruf:  python3 tools/deploy_strato.py _site [--trocken]
Noetig: STRATO_SFTP_HOST, STRATO_SFTP_USER, STRATO_SFTP_PASS (GitHub-Secrets), optional STRATO_SFTP_PORT (22) und STRATO_SFTP_DIR (Standard: Hauptverzeichnis)."""
import argparse, hashlib, io, json, os, posixpath, socket, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import paramiko

SKIP_DIRS = {"intern-t7q4m9", ".git", "vorschau"}   # Testkopie der GitHub-Pages-Seite gehoert nicht auf Strato
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = ".deploy-manifest.json"


# Zeitlimit in Minuten: normal 15 (ein Lauf dauert etwa 3), nur bei grossen Umbauten 45. Ein haengender Lauf blockiert sonst alles.
LIMIT_NORMAL, LIMIT_GROSS, GROSS_AB = 15, 45, 3000


def zeitlimit(anzahl):
    return LIMIT_GROSS if anzahl >= GROSS_AB else LIMIT_NORMAL


class Waechter:
    """Beendet das Skript hart, wenn das Zeitlimit erreicht ist (auch bei haengender Verbindung). Der Fortschritt ist
    durch die Zwischenstaende gesichert, der naechste Lauf macht dort weiter."""

    def __init__(self, minuten):
        self.start, self.minuten = time.monotonic(), minuten
        threading.Thread(target=self._lauf, daemon=True).start()

    def _lauf(self):
        while time.monotonic() - self.start < self.minuten * 60:
            time.sleep(1)
        print(f"Zeitlimit von {self.minuten} Minuten erreicht, Abbruch. Der naechste Lauf macht weiter.", flush=True)
        os._exit(1)


def sha(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def connect():
    host, user, pw = os.environ["STRATO_SFTP_HOST"].strip(), os.environ["STRATO_SFTP_USER"].strip(), os.environ["STRATO_SFTP_PASS"]
    port = int(os.environ.get("STRATO_SFTP_PORT", "22") or 22)
    for attempt in range(4):
        try:
            sock = socket.create_connection((host, port), timeout=30)   # ohne Timeout blieb ein Lauf am 09.12. ueber 30 Min. haengen
            t = paramiko.Transport(sock); t.banner_timeout = 30; t.auth_timeout = 30; t.set_keepalive(15)
            t.connect(username=user, password=pw)
            c = paramiko.SFTPClient.from_transport(t); c.get_channel().settimeout(120)
            return c
        except Exception as e:
            print("Verbindungsversuch", attempt + 1, "fehlgeschlagen:", type(e).__name__, str(e)[:120]); time.sleep(5 * (attempt + 1))
    sys.exit("Keine SFTP-Verbindung moeglich (Host, Benutzer, Passwort pruefen).")


def mkdirs(c, d, made):
    if d in made or d in ("", "/", "."):
        return
    mkdirs(c, posixpath.dirname(d), made)
    try:
        c.stat(d)
    except IOError:
        try: c.mkdir(d)
        except IOError: pass
    made.add(d)


def htaccess_text():
    """Zwischenspeicher-Regeln plus 301-Weiterleitungen der alten Google-Sites-Adressen (aus tools/umzug/redirects-entwurf.csv)."""
    import csv, re
    teile = []
    ht = os.path.join(ROOT, "docs", "STRATO-htaccess-cache.txt")
    if os.path.exists(ht):
        teile.append(open(ht, encoding="utf-8").read().rstrip())
    csvp = os.path.join(ROOT, "tools", "umzug", "redirects-entwurf.csv")
    zeilen = ["# Weiterleitungen alter Adressen (Google Sites) auf die neue Seite", "RewriteEngine On"]
    # Newsletter verlinken Artikel zuerst unter /vorschau/<slug>/ (Testseite, nicht auf Strato). Ist der Artikel freigegeben,
    # fuehrt dieselbe Adresse auf die echte Seite /news/<slug>/ (vor der Freigabe gibt es dort noch nichts)
    zeilen.append("RewriteRule ^vorschau/([a-z0-9-]+)/?$ /news/$1/ [R=302,L,NE]")
    if os.path.exists(csvp):
        for r in csv.DictReader(open(csvp, encoding="utf-8")):
            alt, neu, st = r["alter_pfad"].strip(), r["neuer_pfad"].strip(), (r.get("status") or "").strip().lower()
            if not st.startswith("301") or alt in ("", "/") or alt.rstrip("/") == neu.rstrip("/"):
                continue
            neu = neu.replace("/magazin/", "/news/", 1) if neu.startswith("/magazin/") else neu
            zeilen.append(f"RewriteRule ^{re.escape(alt.strip('/'))}/?$ {neu} [R=301,L,NE]")
    # Alte Firmen-Adressen /dividende/<slug>/ sind heute Weiterleitungsseiten (noindex + meta refresh, von
    # build_dividendenseiten.py): für Google echte 301-Weiterleitungen auf dieselbe Zieladresse
    import glob
    n = 0
    for f in sorted(glob.glob(os.path.join(ROOT, "dividende", "*", "index.html"))):
        try:
            t = open(f, encoding="utf-8").read(800)
        except OSError:
            continue
        m = re.search(r'http-equiv="refresh" content="0; url=(/[^"]+)"', t)
        if "<title>Weiterleitung</title>" not in t or not m:
            continue
        slug = os.path.basename(os.path.dirname(f))
        zeilen.append(f"RewriteRule ^dividende/{re.escape(slug)}/?$ {m.group(1)} [R=301,L,NE]")
        n += 1
    teile.append("\n".join(zeilen))
    return "\n\n".join(teile) + "\n"


def lies_manifest(c, remote_path, versuche=5, pause=4):
    """Liest die Liste der hochgeladenen Dateien. Fehlt sie wirklich, gilt sie als leer (erster Lauf). Ist sie nur gerade unlesbar
    (z. B. weil die Schnellspur sie im selben Moment ersetzt), wird erneut gelesen und notfalls abgebrochen. Frueher galt sie dann
    als leer, und am 31.12.2026 wurde deshalb die ganze Seite (37.000 Dateien) neu hochgeladen."""
    fehler = None
    for n in range(versuche):
        if n: time.sleep(pause)
        try:
            with c.open(remote_path) as f:
                return json.loads(f.read().decode("utf-8"))
        except Exception as e:
            fehler = e
            print(f"Manifest nicht lesbar (Versuch {n + 1}/{versuche}): {type(e).__name__} {str(e)[:80]}", flush=True)
    if isinstance(fehler, FileNotFoundError):
        return {}
    raise RuntimeError("Manifest vorhanden, aber unlesbar. Abbruch, damit nicht die ganze Seite neu hochgeladen wird.")


def upload_manifest(c, remote_path, data):
    """Laedt das Manifest erst temporaer hoch und ersetzt das alte erst nach Groessenpruefung."""
    temp_path = remote_path + ".tmp"
    for attempt in range(3):
        try:
            try:
                c.remove(temp_path)
            except IOError:
                pass
            # Paramikos automatische Groessenkontrolle kann bei Strato sporadisch
            # einen falschen SFTP-Stat-Wert melden. Deshalb selbst pruefen.
            c.putfo(io.BytesIO(data), temp_path, confirm=False)
            remote_size = c.stat(temp_path).st_size
            if remote_size != len(data):
                raise IOError(f"Manifest-Groesse stimmt nicht: erwartet {len(data)}, erhalten {remote_size}")
            try:
                # Atomarer Austausch, sofern der Server die OpenSSH-Erweiterung anbietet.
                c.posix_rename(temp_path, remote_path)
            except (IOError, OSError):
                # Fallback fuer SFTP-Server ohne posix-rename.
                try:
                    c.remove(remote_path)
                except IOError:
                    pass
                c.rename(temp_path, remote_path)
            final_size = c.stat(remote_path).st_size
            if final_size != len(data):
                raise IOError(f"Manifest nach Umbenennung unvollstaendig: erwartet {len(data)}, erhalten {final_size}")
            return
        except Exception as e:
            print(f"Manifest-Upload Versuch {attempt + 1}/3 fehlgeschlagen: {e}", flush=True)
            try:
                c.remove(temp_path)
            except IOError:
                pass
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("--trocken", action="store_true"); a = ap.parse_args()
    base = os.environ.get("STRATO_SFTP_DIR", "").rstrip("/")
    waechter = Waechter(LIMIT_NORMAL)
    files = {}
    for dp, dn, fn in os.walk(a.src):
        dn[:] = [d for d in dn if not (dp == a.src and d in SKIP_DIRS)]
        for f in fn:
            p = os.path.join(dp, f); files[os.path.relpath(p, a.src).replace(os.sep, "/")] = p
    hp = os.path.join(ROOT, "_htaccess.tmp")
    open(hp, "w", encoding="utf-8").write(htaccess_text())
    files[".htaccess"] = hp
    print(f"{len(files)} Dateien lokal")
    sums = {k: sha(p) for k, p in files.items()}
    c = connect()
    old = lies_manifest(c, posixpath.join(base, MANIFEST) if base else MANIFEST)
    if base:
        # Frueher lag die Seite im Hauptverzeichnis: diese (von uns hochgeladenen) Dateien entfernen
        try:
            alt = json.load(c.open(MANIFEST))
        except Exception:
            alt = {}
        if alt and not a.trocken:
            print(f"Raeume {len(alt)} alte Dateien im Hauptverzeichnis auf")
            dirs = set()
            for k in alt:
                try: c.remove(k)
                except IOError: pass
                d = posixpath.dirname(k)
                while d:
                    dirs.add(d); d = posixpath.dirname(d)
            for d in sorted(dirs, key=lambda x: -x.count("/")):
                try: c.rmdir(d)
                except IOError: pass
            try: c.remove(MANIFEST)
            except IOError: pass
    todo = [k for k, s in sums.items() if old.get(k) != s]
    todo.sort(key=lambda k: 0 if "/" not in k or k.startswith(("news/", "assets/magazin/", "magazin/")) else 1)   # Artikel und Startseite zuerst
    gone = [k for k in old if k not in sums]
    print(f"Hochladen: {len(todo)}, loeschen: {len(gone)}, unveraendert: {len(sums) - len(todo)}")
    waechter.minuten = zeitlimit(len(todo))
    print(f"Zeitlimit: {waechter.minuten} Minuten", flush=True)
    # Fuer IndexNow: geaenderte Seiten (nur oeffentliche HTML-Seiten) als Adressliste ablegen
    try:
        seiten = []
        for k in todo:
            if k.endswith("index.html"):
                seiten.append(k[: -len("index.html")])
        open(os.path.join(ROOT, "_geaendert.txt"), "w", encoding="utf-8").write("\n".join(seiten))
    except Exception as e:
        print("Adressliste fuer IndexNow nicht geschrieben:", e)
    if a.trocken:
        return
    rp = lambda k: posixpath.join(base, k) if base else k
    made, lock, done, fails = set(), threading.Lock(), [0], []
    tl = threading.local()
    fertig = set()
    ZWISCHENSTAND = 400   # alle n Dateien das Manifest sichern, damit ein Abbruch (Zeitlimit) den Fortschritt nicht verliert

    def zwischenstand():
        # Manifest = alter Stand plus alles, was in diesem Lauf schon sicher oben ist
        with lock:
            stand = dict(old)
            for k in fertig:
                stand[k] = sums[k]
        try:
            cz = connect()
            upload_manifest(cz, rp(MANIFEST), json.dumps(stand).encode("utf-8"))
            cz.close()
            print(f"  Zwischenstand gesichert ({len(fertig)} Dateien)", flush=True)
        except Exception as e:
            print("  Zwischenstand nicht gesichert:", str(e)[:100], flush=True)

    def up(k):
        if not hasattr(tl, "c"):
            tl.c = connect()
        for attempt in range(3):
            try:
                with lock:
                    mkdirs(tl.c, posixpath.dirname(rp(k)), made)
                tl.c.put(files[k], rp(k))
                with lock:
                    done[0] += 1
                    fertig.add(k)
                    n = done[0]
                    if n % 200 == 0: print(f"  {n}/{len(todo)}", flush=True)
                if n % ZWISCHENSTAND == 0:
                    zwischenstand()
                return
            except Exception as e:
                try: tl.c = connect()
                except SystemExit: pass
                err = str(e)[:100]
        fails.append((k, err))

    mkdirs(c, base, made)
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(up, todo))
    try: c.close()
    except Exception: pass
    c = connect()      # die erste Verbindung stand waehrend des langen Hochladens still und wird vom Server getrennt
    for k in gone:
        try: c.remove(rp(k))
        except IOError: pass
    neu = {k: s for k, s in sums.items() if k not in {f for f, _ in fails}}
    payload = json.dumps(neu).encode("utf-8")
    upload_manifest(c, rp(MANIFEST), payload)
    print(f"Fertig: {done[0]} hochgeladen, {len(gone)} geloescht, {len(fails)} Fehler")
    for k, e in fails[:10]: print("  Fehler:", k, e)
    if fails: sys.exit(1)


if __name__ == "__main__":
    main()
