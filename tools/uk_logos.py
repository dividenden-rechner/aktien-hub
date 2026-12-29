#!/usr/bin/env python3
"""Logos fuer UK-Firmen ohne Ticker im Hub (Schluessel = ISIN).

1) Ticker je ISIN ueber OpenFIGI (Boerse LN) -> data/kurse/uk-ticker.json
2) Domain je ISIN aus data/uk-domains.json (von Hand gepflegt, nur gepruefte Eintraege)
3) Google-Favicon der Domain -> assets/logos/hub/<ISIN>.png (Foto-Pruefung wie in hub_logos.py)
Kein FMP-Bild: die Rechtenotiz (docs/rechte) verbietet es mit Standardlizenz.
Aufruf: python3 tools/uk_logos.py   (laeuft im GitHub-Workflow uk-logos.yml)"""
import os, sys, json, time, urllib.request, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "logos", "hub")
TICK = os.path.join(ROOT, "data", "kurse", "uk-ticker.json")
DOM = os.path.join(ROOT, "data", "uk-domains.json")
UA = "Mozilla/5.0 (compatible; DividendenRechnerLogoBot/1.0; +https://www.dividenden-rechner.de)"
SIG = [b"\x89PNG", b"\xff\xd8\xff", b"GIF8", b"RIFF"]


def gb_isins():
    k = json.load(open(os.path.join(ROOT, "data", "kennzahlen.json"), encoding="utf-8"))["werte"]
    recs = k.values() if isinstance(k, dict) else k
    out = {}
    for r in recs:
        if r.get("land") == "GB" and r.get("isin"):
            out.setdefault(r["isin"], r.get("name") or "")
    return out


def openfigi(isins):
    """Bis 10 ISINs je Anfrage (ohne Schluessel). Liefert {isin: {ticker, name}} fuer Boerse LN."""
    res = {}
    for i in range(0, len(isins), 10):
        chunk = isins[i:i + 10]
        body = json.dumps([{"idType": "ID_ISIN", "idValue": x, "exchCode": "LN"} for x in chunk]).encode()
        req = urllib.request.Request("https://api.openfigi.com/v3/mapping", data=body,
                                     headers={"Content-Type": "application/json", "User-Agent": UA})
        try:
            ans = json.loads(urllib.request.urlopen(req, timeout=30).read())
        except Exception as e:
            print("OpenFIGI-Fehler:", str(e)[:120]); time.sleep(5); continue
        for isin, a in zip(chunk, ans):
            d = (a.get("data") or [])
            if d:
                res[isin] = {"ticker": d[0].get("ticker"), "name": d[0].get("name")}
        time.sleep(2.5)
    return res


def laden(url):
    from logo_check import ist_foto
    try:
        b = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=20).read()
    except Exception:
        return None
    if not (len(b) > 200 and any(b.startswith(s) for s in SIG)):
        return None
    return None if ist_foto(b) else b


def main():
    os.makedirs(OUT, exist_ok=True)
    isins = gb_isins()
    tick = json.load(open(TICK, encoding="utf-8")) if os.path.exists(TICK) else {}
    neu_tick = openfigi([i for i in isins if i not in tick])
    tick.update(neu_tick)
    json.dump(tick, open(TICK, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    dom = json.load(open(DOM, encoding="utf-8")) if os.path.exists(DOM) else {}
    gespeichert, ohne_domain, ohne_bild = 0, [], []
    from logo_normalisieren import normalisiere_bytes
    for isin in isins:
        ziel = os.path.join(OUT, isin + ".png")
        if os.path.exists(ziel) and os.path.getsize(ziel) > 200:
            continue
        d = dom.get(isin)
        if not d:
            ohne_domain.append(isin); continue
        b = laden("https://t1.gstatic.com/faviconV2?client=SOCIAL&type=FAVICON&fallback_opts=TYPE,SIZE,URL&url=https://"
                  + urllib.parse.quote(d) + "&size=128")
        if b:
            open(ziel, "wb").write(normalisiere_bytes(b) or b); gespeichert += 1
        else:
            ohne_bild.append(isin)
        time.sleep(0.5)
    print("Ticker neu:", len(neu_tick), "| Logos neu:", gespeichert,
          "| ohne Domain:", len(ohne_domain), "| ohne Bild:", len(ohne_bild))
    json.dump({"ohne_domain": ohne_domain, "ohne_bild": ohne_bild},
              open(os.path.join(ROOT, "data", "kurse", "uk-logo-status.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
