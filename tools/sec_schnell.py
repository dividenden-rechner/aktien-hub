#!/usr/bin/env python3
"""SEC-Schnellmeldungen: Pressemitteilungen (8-K / 6-K, Anlage EX-99) der Firmen aus data/universe.json
werden innerhalb von etwa zwei Minuten als Kurzmeldung veroeffentlicht.

Unterschied zu tools/kurzmeldungen.py: keine Relevanzpruefung. Der Text kommt vom Unternehmen selbst und wird ins Deutsche uebertragen;
danach baut tools/kurz_ausbau.py den Artikel aus (Hintergrund, Kontext, Aktien-Hub, Monatschart, Einordnung; mindestens 300 Woerter).

Ablauf pro Durchgang
  1. Eine Abfrage der SEC-Liste "aktuelle Einreichungen" (8-K und 6-K, je ein Atom-Feed, neueste 100).
  2. Treffer mit CIK aus data/universe.json, die noch nicht in data/kurz-schnell-state.json stehen.
  3. Pressemitteilung aus der Einreichung holen, uebersetzen, Datei in content/magazin/ schreiben.
  4. Bei neuen Dateien: Logos holen, Seite bauen, committen, pushen, Veroeffentlichung anstossen.

Aufruf
  python3 tools/sec_schnell.py --minuten 340 --takt 60     # Dauerlauf (GitHub-Workflow)
  python3 tools/sec_schnell.py --einmal                     # ein Durchgang
  python3 tools/sec_schnell.py --test LLY --stunden 60      # Test: letzte Einreichungen einer Firma (ignoriert den Merkzettel)
"""
import argparse, json, os, re, subprocess, sys, time
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ir_agent as ia
import kurzmeldungen as K

ROOT = ia.ROOT
STATE = os.path.join(ROOT, "data", "kurz-schnell-state.json")
FEED = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type={form}&company=&dateb=&owner=include&start=0&count=100&output=atom"
FORMS = ("8-K", "6-K")
log = K.log

SCHEMA = {
    "type": "OBJECT",
    "required": ["title", "description", "body_markdown", "category", "slug"],
    "properties": {
        "title": {"type": "STRING", "description": "Sachlicher deutscher Titel, hoechstens 90 Zeichen, Firmenname enthalten, die Nachricht benennen"},
        "description": {"type": "STRING", "description": "Ein bis zwei Saetze, hoechstens 200 Zeichen"},
        "body_markdown": {"type": "STRING", "description": "Deutsche Uebertragung der Pressemitteilung in Absaetzen"},
        "category": {"type": "STRING", "enum": K.CATEGORIES},
        "slug": {"type": "STRING", "description": "kurze URL-Kennung in Kleinbuchstaben, z. B. altria-dividende-q4-2026"},
    },
}
PROMPT = """Du uebertraegst eine Pressemitteilung fuer ein deutsches Finanzportal fuer Privatanleger ins Deutsche.
Die Mitteilung kommt vom Unternehmen selbst und wird so uebernommen, wie sie ist.

- Uebertrage die Aussagen und Zahlen des Textes treu und in der Reihenfolge des Originals. Nichts hinzufuegen, nichts weglassen, was eine Nachricht ist, nichts umrechnen, nichts bewerten.
- Bei einer Einreichung (Formular 8-K) nur den Inhalt unter 'Item' uebertragen, ohne Deckblatt, Unterschrift und Formalien ('Item 8.01 Other Events' o. ae. nicht als Ueberschrift uebernehmen).
- Weglassen: Hinweise zu zukunftsgerichteten Aussagen und Risiken, 'Ueber das Unternehmen', Kontaktdaten, Anlegerhinweise, Tabellen, Bildunterschriften, Zitate von Kontaktpersonen ohne Aussage.
- Zitate des Managements duerfen als sinngemaesse Aussage ('X sagt, ...') uebernommen werden, ohne Anfuehrungszeichen.
- Ausschliesslich deutsche Sprache und deutsche Schreibweise (Dezimalkomma, Punkt als Tausendertrenner, 'US-Dollar' statt '$', 'Millionen' statt 'million'). Betraege ab 1.000 Millionen in Milliarden (Mrd.) mit hoechstens zwei Nachkommastellen.
- Fachbegriffe uebersetzen ('zugrunde liegender Gewinn' statt 'underlying profit').
- Text in mehreren Absaetzen, ohne Ueberschriften und Aufzaehlungen, hoechstens 600 Woerter. Bei laengeren Mitteilungen die Nachrichten der Mitteilung vollstaendig, die Nebensaetze knapp.
- Titel: die Nachricht dieser Mitteilung in einer Zeile, Firmenname im Titel, wenige Zahlen. Bei Dividenden 'erhoeht', 'senkt', 'zahlt weiter' statt Betrag im Titel. Kein 'legt Zahlen vor', kein 'nicht X, sondern Y'.
- Der erste Absatz sagt, was passiert ist. Keine Wertung, keine Kaufempfehlung, kein 'laut' und kein 'stammt aus'.
- slug: kurz, Firma plus Thema."""


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def load_state():
    st = K.load_json(STATE, {"done": {}})
    st.setdefault("done", {})
    return st


def save_state(st):
    cut = (datetime.now(timezone.utc) - timedelta(days=14)).strftime("%Y-%m-%d")
    st["done"] = {k: v for k, v in st["done"].items() if v >= cut}
    json.dump(st, open(STATE, "w", encoding="utf-8"), indent=0)


def universe():
    uni = K.load_json(K.UNIVERSE, None)
    if not uni:
        ia.fail("data/universe.json fehlt")
    return {int(f["cik"]): f for f in uni["firmen"]}


def feed_candidates(by_cik, done):
    """Neue Einreichungen aus der SEC-Liste 'aktuelle Einreichungen'."""
    found, seen = [], set()
    for form in FORMS:
        try:
            xml = ia.http(FEED.format(form=form), ua=K.UA_HDR, timeout=30)
        except Exception as e:
            log(f"Hinweis: SEC-Liste {form} nicht abrufbar ({str(e)[:80]})")
            continue
        for ent in re.findall(r"<entry>(.*?)</entry>", xml, re.S):
            m = re.search(r"accession-number=([\d-]+)", ent)
            c = re.search(r"\((\d{10})\)", ent)
            if not m or not c:
                continue
            acc, cik = m.group(1), int(c.group(1))
            f = by_cik.get(cik)
            key = "sec:" + acc
            if not f or key in done or key in seen:
                continue
            if bool(f.get("fpi")) != (form == "6-K"):
                continue   # US-Firmen melden per 8-K, auslaendische per 6-K
            seen.add(key)
            items = sorted(set(re.findall(r"Item (\d\.\d\d)", ent)))
            if items and set(items) <= K.SKIP_ITEMS:
                done[key] = now_iso(); continue
            upd = re.search(r"<updated>([^<]+)</updated>", ent)
            found.append({"key": key, "sym": f["sym"], "name": f["name"], "acc": acc, "cik": cik, "items": items,
                          "when": upd.group(1) if upd else "", "src": "sec", "primary": "", "fpi": bool(f.get("fpi"))})
    return found


def test_candidates(sym, stunden):
    K.MAX_AGE_H = stunden
    firmen = [f for f in K.load_json(K.UNIVERSE, {"firmen": []})["firmen"] if f["sym"] == sym]
    if not firmen:
        ia.fail(f"{sym} nicht in data/universe.json")
    return K.edgar_candidates(firmen, {})


def dateiliste(c):
    base = f"https://www.sec.gov/Archives/edgar/data/{c['cik']}/{c['acc'].replace('-', '')}/"
    try:
        return [x["name"] for x in json.loads(ia.http(base + "index.json", ua=K.UA_HDR))["directory"]["item"]]
    except Exception as e:
        return [f"Dateiliste nicht lesbar: {str(e)[:80]}"]


def press_release(c):
    try:
        r = K.edgar_press_release(c)
        if r:
            return r
        # Keine Anlage EX-99: Der Inhalt steht in der Einreichung selbst (zum Beispiel Item 8.01 oder 7.01)
        files = dateiliste(c)
        main = [f for f in files if re.search(r"\.htm$", f, re.I) and not re.search(r"(^R\d+\.|index|xbrl|MetaLinks|FilingSummary)", f, re.I)]
        if main:
            base = f"https://www.sec.gov/Archives/edgar/data/{c['cik']}/{c['acc'].replace('-', '')}/"
            txt = ia.html_to_text(ia.http(base + main[0], ua=K.UA_HDR))
            m = re.search(r"Item\s+\d\.\d\d\.?\s+[A-Z]", txt)
            if m and len(txt) - m.start() > 600:
                time.sleep(0.12)
                return txt[m.start():], base + main[0]
        log("  Dateien der Einreichung:", files, "Items:", c.get("items"))
        return None
    except Exception as e:
        log(f"  Einreichung nicht lesbar: {str(e)[:100]}")
        return None


def uebertragen(c, text):
    prompt = f"{PROMPT}\n\nJUENGSTE UEBERSCHRIFTEN (nicht nachahmen):\n{K.recent_titles()}\n\nUNTERNEHMEN: {c['name']} ({c['sym']})\n\nPRESSEMITTEILUNG:\n{text[:60000]}"
    return ia._generate([{"text": prompt}], SCHEMA, ia.api_key())


def verarbeiten(cands, state, test=False):
    written = []
    done = state["done"]
    cands.sort(key=lambda x: x.get("when") or "")
    for c in cands:
        log(f"- {c['sym']} {c['key']}")
        r = press_release(c)
        if not r:
            log("  keine Pressemitteilung in der Einreichung")
            if not test: done[c["key"]] = now_iso()
            continue
        text, url = r
        if len(text) < 300:
            log("  zu wenig Text")
            if not test: done[c["key"]] = now_iso()
            continue
        try:
            out = uebertragen(c, text)
        except SystemExit:
            log("  Modell-Fehler, naechster Durchgang"); continue
        except Exception as e:
            log(f"  Fehler: {str(e)[:120]}"); continue
        if not out or not (out.get("title") and out.get("body_markdown") and out.get("description")):
            log("  Antwort unvollstaendig, naechster Durchgang"); continue
        if not test: done[c["key"]] = now_iso()
        if K.cat_group(out.get("category", "")) == "zahlen" and K.duplicate_of(c["sym"], out.get("category", "")):
            log("  Zahlen schon behandelt"); continue
        dup = K.gleiche_einreichung(url) or gleiche_meldung(c["sym"], out)
        if dup:
            pf = os.path.join(K.OUT_DIR, dup)
            if len(out["body_markdown"]) > 1.2 * len(open(pf, encoding="utf-8").read()) and not test:
                os.remove(pf); log("  ausfuehrlichere Fassung ersetzt:", dup)
            else:
                log("  gleiches Ereignis schon online:", dup); continue
        # Ausbau zum vollstaendigen Artikel: Kontext zur Firma, Kennzahlen aus dem Aktien-Hub, Monatschart, fruehere Meldungen, Einordnung
        bg, srcs = "", []
        try:
            bg, srcs = K.background(c, text, out.get("category") == "Studien & Zulassungen")
        except SystemExit:
            log("  Hintergrund: Modell-Fehler")
        except Exception as e:
            log(f"  Hintergrund nicht moeglich: {str(e)[:100]}")
        out["_slug"] = K.slugify(out.get("slug") or out["title"])
        voll, ok = K.ausbau(c, text, out, bg)
        entwurf = "" if ok else f"Artikel hat weniger als {K.KA.MIN_WOERTER} Woerter und geht so nicht online."
        if not ok:
            log("  unter", K.KA.MIN_WOERTER, "Woertern, nur als Entwurf")
        p = K.write_post(c, out, url, [], None, srcs, None, None, body=voll, entwurf=entwurf)
        if p:
            log("  geschrieben:", os.path.basename(p))
            written.append(p)
        if not test:
            save_state(state)
    return written


def sh(*cmd, check=True):
    return subprocess.run(cmd, cwd=ROOT, check=check, capture_output=True, text=True)


def veroeffentlichen(n):
    """Logos holen, Seite bauen, committen, pushen, Veroeffentlichung anstossen."""
    # Erst auf den neuesten Stand ziehen: Der Dauerlauf haelt Stunden, sonst baut er die Seite aus einem alten Stand
    # und holt z. B. inzwischen geloeschte Doppelmeldungen in News-Liste, Feed und Sitemap zurueck.
    sh("git", "config", "user.name", "kurz-bot"); sh("git", "config", "user.email", "actions@users.noreply.github.com")
    r = sh("git", "pull", "--rebase", "--autostash", "-q", check=False)
    if r.returncode:
        log(f"  Vorab-Pull fehlgeschlagen: {r.stderr[-200:]}")
    for step in (["python3", "tools/dedupe_kurz.py"], ["python3", "tools/fetch_logos.py"], ["python3", "tools/build_magazin.py"]):
        r = sh(*step, check=False)
        if r.returncode:
            log(f"  Schritt {step[1]} fehlgeschlagen: {r.stderr[-200:]}")
    sh("git", "add", "-A")
    if sh("git", "diff", "--cached", "--quiet", check=False).returncode == 0:
        return
    sh("git", "commit", "-m", f"SEC-Schnellmeldungen: {n} neu")
    for i in range(4):
        sh("git", "pull", "--rebase", "-q", "-X", "theirs", check=False)
        if sh("git", "push", check=False).returncode == 0:
            break
        time.sleep(3 + 3 * i)
    else:
        log("  Push fehlgeschlagen"); return
    for wf in ("deploy-strato.yml", "live.yml"):
        repo = os.environ.get("GITHUB_REPOSITORY", "dividenden-rechner/aktien-hub")
        r = sh("gh", "api", "-X", "POST", f"repos/{repo}/actions/workflows/{wf}/dispatches", "-f", "ref=main", check=False)
        if r.returncode:
            log(f"  {wf} nicht gestartet: {r.stderr[-120:]}")
    log(f"  {n} Meldung(en) veroeffentlicht, Auslieferung gestartet")


def gleiche_meldung(sym, out):
    """Datei einer Meldung der letzten drei Tage zur selben Firma und zum selben Ereignis (gleiche Themengruppe oder sehr aehnliche Ueberschrift), sonst ''.
    Ein Ereignis kommt oft als 8-K, Pressemitteilung und Nachtrag: es bleibt die ausfuehrlichere Fassung."""
    seit = (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d")
    wort = lambda t: {w for w in re.findall(r"[a-zäöüß0-9]{4,}", t.lower())}
    neu = wort(out.get("title", ""))
    for f in K.A.rel_all():
        if not f.endswith(".md") or f.startswith(("_", "README")):
            continue
        try:
            t = open(os.path.join(K.OUT_DIR, f), encoding="utf-8").read(4000)
        except Exception:
            continue
        if not re.search(rf"^logo_symbol:\s*\"?{re.escape(sym)}\"?\s*$", t, re.M):
            continue
        md = re.search(r"^date:\s*(\d{4}-\d{2}-\d{2})", t, re.M)
        if not md or md.group(1) < seit:
            continue
        mc = re.search(r"^category:\s*\"?([^\"\n]+?)\"?\s*$", t, re.M)
        mt = re.search(r"^title:\s*\"?(.+?)\"?\s*$", t, re.M)
        alt = wort(mt.group(1)) if mt else set()
        jac = len(neu & alt) / max(1, len(neu | alt))
        if jac >= 0.5 or (mc and K.cat_group(mc.group(1).strip()) == K.cat_group(out.get("category", "")) and jac >= 0.25):
            return f
    return ""


def durchgang(by_cik, state):
    cands = feed_candidates(by_cik, state["done"])
    if not cands:
        return 0
    log(f"{len(cands)} neue Einreichung(en)")
    written = verarbeiten(cands, state)
    save_state(state)
    if written:
        veroeffentlichen(len(written))
    elif cands:
        # Merkzettel trotzdem sichern, damit nichts doppelt geprueft wird
        sh("git", "add", "data/kurz-schnell-state.json", check=False)
        if sh("git", "diff", "--cached", "--quiet", check=False).returncode:
            sh("git", "commit", "-m", "SEC-Schnellmeldungen: Merkzettel", check=False)
            sh("git", "pull", "--rebase", "-q", "-X", "theirs", check=False); sh("git", "push", check=False)
    return len(written)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minuten", type=int, default=0, help="Dauerlauf: so lange wiederholen")
    ap.add_argument("--takt", type=int, default=60, help="Sekunden zwischen zwei Durchgaengen")
    ap.add_argument("--einmal", action="store_true")
    ap.add_argument("--test", help="Kuerzel: letzte Einreichungen dieser Firma holen und Meldung schreiben (ohne Merkzettel)")
    ap.add_argument("--stunden", type=int, default=60)
    a = ap.parse_args()
    state = load_state()
    if a.test:
        c = test_candidates(a.test, a.stunden)
        log(f"{len(c)} Einreichung(en) von {a.test}")
        w = verarbeiten(c, state, test=True)
        if w:
            veroeffentlichen(len(w))
        return
    by_cik = universe()
    if a.einmal or not a.minuten:
        durchgang(by_cik, state); return
    ende = time.time() + a.minuten * 60
    while time.time() < ende:
        t0 = time.time()
        try:
            durchgang(by_cik, state)
        except Exception as e:
            log(f"Durchgang fehlgeschlagen: {str(e)[:160]}")
        time.sleep(max(5, a.takt - (time.time() - t0)))


if __name__ == "__main__":
    main()
