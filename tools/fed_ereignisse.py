"""Erkennt neue Fed-Ereignisse aus den RSS-Feeds und legt Kurzmeldungen an, die direkt online gehen.

Ereignisse:
  zinsentscheid  "Fed issues FOMC statement" (Pressemitteilungen Geldpolitik)
  protokoll      "Minutes of the Federal Open Market Committee ..."
  rede           Reden der sieben Mitglieder (Feeds "Rede: ...")
  anhoerung      Anhörungen (Testimony)

Die Meldungen gehen ohne Freigabe online (typ: kurz, nicht im Newsletter). Der erste Lauf merkt sich alle vorhandenen Meldungen, ohne Entwürfe zu erzeugen.
Zahlen zur Zielspanne kommen aus data/wirtschaftsdaten/fred.json.
"""
import json, os, re, sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATEN = os.path.join(ROOT, "data", "wirtschaftsdaten")
MELDUNGEN = os.path.join(DATEN, "fed-meldungen.json")
FRED = os.path.join(DATEN, "fred.json")
GESEHEN = os.path.join(DATEN, "ereignisse-gesehen.json")
MAGAZIN = os.path.join(ROOT, "content", "magazin")
BERLIN = ZoneInfo("Europe/Berlin")
AUTOR = "Kilian Treß"
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]
MAX_ALTER_TAGE = 3  # ältere Meldungen bekommen keinen Entwurf mehr


def lade(pfad, vorgabe):
    try:
        with open(pfad, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return vorgabe


def de(zahl, nk=2):
    s = f"{zahl:,.{nk}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def datum_lang(iso):
    y, m, d = iso[:10].split("-")
    return f"{int(d)}. {MONATE[int(m) - 1]} {y}"


def typ_von(m):
    t, q = m.get("titel", ""), m.get("quelle", "")
    if q.startswith("Pressemitteilungen Geldpolitik"):
        if re.search(r"FOMC statement", t, re.I):
            return "zinsentscheid"
        if re.search(r"Minutes of the Federal Open Market Committee", t, re.I):
            return "protokoll"
        return None
    if q.startswith("Rede:"):
        return "rede"
    if q == "Anhörungen":
        return "anhoerung"
    return None


def zielspanne(fred, stichtag=None):
    """Gibt (obere, untere) Grenze zum Stichtag zurück, sonst den letzten Wert."""
    r = (fred or {}).get("reihen", {})
    o, u = r.get("DFEDTARU", {}).get("werte", []), r.get("DFEDTARL", {}).get("werte", [])
    if not o or not u:
        return None
    if stichtag is None:
        return o[-1][1], u[-1][1], o[-1][0]
    vor = [(d, v) for d, v in o if d < stichtag]
    vor_u = [(d, v) for d, v in u if d < stichtag]
    if not vor or not vor_u:
        return None
    return vor[-1][1], vor_u[-1][1], vor[-1][0]


def slug(text):
    s = text.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        s = s.replace(a, b)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:80].rstrip("-")


def entwurf(m, typ, fred):
    """Baut Titel und Text des Entwurfs. Gibt (titel, beschreibung, text, slugtext) zurück."""
    datum = m["datum"]
    zeit = m.get("zeit", "")
    link = m["link"]
    if typ == "zinsentscheid":
        jetzt = zielspanne(fred)
        vorher = zielspanne(fred, datum) if datum else None
        if jetzt and vorher:
            (o, u, _), (o0, u0, _) = jetzt, vorher
            if (o, u) == (o0, u0):
                aenderung = "unverändert"
            elif o > o0:
                aenderung = "angehoben"
            else:
                aenderung = "gesenkt"
            ziel = f"{de(u)} bis {de(o)} Prozent"
            titel = f"Fed-Zinsentscheid: Leitzins {aenderung}, Zielspanne bei {ziel}" if aenderung != "unverändert" else f"Fed-Zinsentscheid: Zielspanne bleibt bei {ziel}"
            info = (f"Die Zielspanne liegt laut FRED nun bei {ziel}. Vor der Sitzung war sie {de(u0)} bis {de(o0)} Prozent.")
            hinweis = ""
        else:
            titel = f"Fed-Zinsentscheid vom {datum_lang(datum)}"
            info = "Die Zielspanne aus den FRED-Daten konnte noch nicht abgeglichen werden."
            hinweis = "**PRÜFEN:** FRED hat die neue Zielspanne noch nicht übernommen. Zahlen vor der Freigabe prüfen."
        beschr = f"Die US-Notenbank hat am {datum_lang(datum)} ihre Zinsentscheidung veröffentlicht."
        text = (f"Die Federal Reserve hat am {datum_lang(datum)} ihre Erklärung zur Zinsentscheidung veröffentlicht. "
                f"{info}\n\n"
                f"Den Wortlaut der Erklärung finden Sie bei der Fed: [Erklärung der Fed]({link}).\n\n"
                f"Die aktuellen Zahlen und den Verlauf des Leitzinses finden Sie auf der [Wirtschaftsdaten-Seite](/aktien-hub/wirtschaftsdaten/).\n\n"
                f"{hinweis}\n\n")
        return titel, beschr, text, "fed-zinsentscheid-" + datum
    if typ == "protokoll":
        titel = f"Fed-Protokoll: Was die Notenbanker zur letzten Sitzung festgehalten haben"
        beschr = f"Die Fed hat das Protokoll ihrer FOMC-Sitzung veröffentlicht."
        text = (f"Die Federal Reserve hat am {datum_lang(datum)} das Protokoll der FOMC-Sitzung veröffentlicht. "
                f"Das Protokoll zeigt, wie die Mitglieder die Lage eingeschätzt haben.\n\n"
                f"Den Wortlaut finden Sie bei der Fed: [Protokoll der Fed]({link}).\n\n"
                f"**PRÜFEN:** Protokoll lesen, zentrale Aussagen zu Zinsen und Inflation herausarbeiten.\n\n")
        return titel, beschr, text, "fed-protokoll-" + datum
    if typ == "rede":
        sprecher = m["quelle"].replace("Rede: ", "")
        titel = f"{sprecher.split()[-1]}: {m['titel'][:100]}"
        beschr = f"{sprecher} hat am {datum_lang(datum)} eine Rede gehalten."
        text = (f"{sprecher} hat am {datum_lang(datum)} eine Rede gehalten, mit dem Titel „{m['titel']}“. "
                f"Den vollständigen Text finden Sie bei der Fed: [Rede auf federalreserve.gov]({link}).\n\n"
                f"**PRÜFEN:** Rede lesen, die wichtigsten Aussagen zitieren und einordnen. Nur wörtliche Zitate aus dem Redetext verwenden.\n\n")
        return titel, beschr, text, "fed-rede-" + slug(sprecher) + "-" + datum
    titel = f"Fed-Anhörung: {m['titel'][:100]}"
    beschr = f"Die Fed hat eine Anhörung veröffentlicht."
    text = (f"Am {datum_lang(datum)} wurde eine Anhörung der Fed veröffentlicht: „{m['titel']}“. "
            f"[Zum Wortlaut bei der Fed]({link}).\n\n"
            f"**PRÜFEN:** Anhörung lesen und die wichtigsten Aussagen einordnen.\n\n")
    return titel, beschr, text, "fed-anhoerung-" + datum


def schreibe_entwurf(m, typ, fred, jetzt):
    titel, beschr, text, kern = entwurf(m, typ, fred)
    dt = datetime.strptime(m["datum_zeit_berlin"], "%Y-%m-%d %H:%M").replace(tzinfo=BERLIN) if m.get("datum_zeit_berlin") else jetzt
    ordner = os.path.join(MAGAZIN, "7974" + dt.strftime("%m%d") + "_" + dt.strftime("%Y-%m-%d"))
    os.makedirs(ordner, exist_ok=True)
    dateiname = f"9600_{dt.strftime('%H%M')}-{slug(kern) or 'fed'}.md"
    pfad = os.path.join(ordner, dateiname)
    if os.path.exists(pfad):
        return None
    kopf = (
        "---\n"
        f"title: \"{titel.replace(chr(34), chr(39))}\"\n"
        f"description: \"{beschr.replace(chr(34), chr(39))}\"\n"
        f"date: {dt.strftime('%Y-%m-%d %H:%M')}\n"
        f"author: \"{AUTOR}\"\n"
        "category: Geldpolitik\n"
        "typ: kurz\n"
        f"quelle_url: {m['link']}\n"
        "quelle_name: \"Federal Reserve\"\n"
        "---\n"
    )
    with open(pfad, "w", encoding="utf-8") as f:
        f.write(kopf + text)
    return os.path.relpath(pfad, ROOT)


def main():
    meld = lade(MELDUNGEN, {}).get("meldungen", [])
    fred = lade(FRED, None)
    gesehen = lade(GESEHEN, None)
    jetzt = datetime.now(timezone.utc).astimezone(BERLIN)
    neue = []
    for m in meld:
        typ = typ_von(m)
        if not typ or not m.get("link"):
            continue
        neue.append((typ, m))
    if gesehen is None:
        # Erster Lauf: alles Vorhandene merken, aber keine Entwürfe erzeugen
        lade_links = sorted({m["link"] for _, m in neue})
        with open(GESEHEN, "w", encoding="utf-8") as f:
            json.dump({"links": lade_links, "hinweis": "Bereits bekannte Fed-Meldungen. Nur neue Links erzeugen Entwürfe."}, f, ensure_ascii=False, indent=1)
        print(f"Erster Lauf: {len(lade_links)} Meldungen gemerkt, keine Entwürfe.")
        return
    bekannt = set(gesehen.get("links", []))
    erzeugt = []
    for typ, m in neue:
        if m["link"] in bekannt:
            continue
        if typ == "zinsentscheid":
            # FRED führt die neue Zielspanne erst ab dem Tag nach der Sitzung: bis dahin nichts schreiben, später erneut prüfen
            z = zielspanne(fred)
            if not z or z[2] <= m["datum"]:
                print("Zinsentscheid", m["datum"], ": FRED noch nicht aktuell, später erneut.")
                continue
        bekannt.add(m["link"])
        try:
            alter = (jetzt.date() - datetime.strptime(m["datum"], "%Y-%m-%d").date()).days
        except ValueError:
            alter = 99
        if alter > MAX_ALTER_TAGE:
            continue
        pfad = schreibe_entwurf(m, typ, fred, jetzt)
        if pfad:
            erzeugt.append(pfad)
    with open(GESEHEN, "w", encoding="utf-8") as f:
        json.dump({"links": sorted(bekannt), "hinweis": gesehen.get("hinweis", "")}, f, ensure_ascii=False, indent=1)
    for p in erzeugt:
        print("Entwurf:", p)
    print(f"{len(erzeugt)} neue Entwürfe")


if __name__ == "__main__":
    main()
