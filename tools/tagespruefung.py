"""Tägliche Kontrolle der Kennzahlen nach jedem Kurslauf (xetra-kurse.yml). Kostet nichts, rechnet nur mit vorhandenen Daten.

Vergleicht data/kennzahlen.json mit dem Stand vor dem Lauf und prüft:
  Kurse       stehen Kurse einer Börse still? fehlen plötzlich Firmen?
  Rendite     passt Dividende / Kurs zur gezeigten Rendite? springt die Dividende? ist die Rendite unglaubwürdig hoch?
  Marktdaten  sind Energie, Rohstoffe und Wirtschaftsdaten aktuell?
  Teilzahlung zahlt eine Firma deutlich mehr aus, als Dividende je Aktie x Aktienzahl ergibt?
Ergebnis: data/pruefung/tagespruefung.json. Mit --melden kommt ein Kommentar in die offene GitHub-Meldung "Tägliche Datenprüfung",
aber nur bei neuen Befunden. Bekannte Befunde werden nicht wiederholt."""
import datetime, glob, json, os, subprocess, sys
from collections import defaultdict

ZIEL = "data/pruefung/tagespruefung.json"
TITEL = "Tägliche Datenprüfung"
HOCH = {"BDC", "Real Estate", "Financial Services"}   # hohe Renditen sind dort üblich
MAX_TAGE = 6    # Kalendertage ohne neuen Kurs (Feiertage und Wochenende eingerechnet)
zahl = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
de = lambda v, n=2: f"{v:.{n}f}".replace(".", ",")


def pruefe(neu, alt, berichte, heute):
    """-> Liste (schluessel, art, text); der Schlüssel bleibt von Tag zu Tag gleich, damit nur Neues gemeldet wird."""
    b = []
    if alt and len(neu) < 0.97 * len(alt):
        b.append(("anzahl", "Kurse", f"Nur noch {len(neu)} Firmen mit Kennzahlen, vorher {len(alt)}."))
    ohne = lambda w: sum(1 for o in w.values() if not o.get("kurs_eur"))
    if alt and ohne(neu) > ohne(alt) + 40:
        b.append(("ohne-kurs", "Kurse", f"{ohne(neu)} Firmen ohne Kurs, vorher {ohne(alt)}."))
    weg = sorted((o.get("name") or t for t, o in neu.items() if (alt.get(t) or {}).get("rendite") and not o.get("rendite")))
    if len(weg) >= 10:
        b.append((f"weg-{heute}", "Rendite", f"{len(weg)} Firmen haben keine Rendite mehr, zum Beispiel {', '.join(weg[:5])}."))
    gruppen = defaultdict(list)
    for t, o in neu.items():
        if o.get("datum") and o.get("kurs_eur"):
            gruppen[o.get("boerse") or "?"].append(o["datum"])
    for g, tage in sorted(gruppen.items()):
        try:
            alter = (heute - datetime.date.fromisoformat(max(tage)[:10])).days
        except ValueError:
            continue
        if alter > MAX_TAGE:
            b.append((f"kurs-{g}", "Kurse", f"{g}: {len(tage)} Firmen ohne neuen Kurs seit {alter} Tagen."))
    for t, o in neu.items():
        n, d, r, k, fx = o.get("name") or t, o.get("dividende"), o.get("rendite"), o.get("kurs_eur"), o.get("fx")
        v = alt.get(t) or {}
        if zahl(d) and zahl(r) and zahl(k) and zahl(fx) and k > 0 and not o.get("bdc"):
            soll = d / (k * fx) * 100
            if abs(soll - r) > max(0.02, 0.05 * soll):
                b.append((f"passt-nicht-{t}", "Rendite", f"{n}: {de(r)} % Rendite, aus Dividende und Kurs ergeben sich {de(soll)} %."))
        if zahl(d) and zahl(v.get("dividende")) and v["dividende"] > 0 and d > 0 and not 0.6 <= d / v["dividende"] <= 1.6:
            b.append((f"sprung-{t}-{d}", "Dividende", f"{n}: Dividende je Aktie springt von {de(v['dividende'])} auf {de(d)} {o.get('waehrung') or ''}."))
        if zahl(r) and r > 12 and not o.get("bdc") and o.get("sektor") not in HOCH:
            b.append((f"hoch-{t}", "Rendite", f"{n}: {de(r)} % Rendite ist ungewöhnlich hoch."))
        k_ = (berichte.get(t) or {}).get("k") or {}
        reihe = {f_: {e[:4]: x for e, x in k_.get(f_) or []} for f_ in ("dividende_je_aktie", "dividenden_gezahlt", "aktien_verw")}
        gem = reihe["dividende_je_aktie"]
        if gem and not (berichte.get(t) or {}).get("dps_w"):
            j = max(gem)
            p, a = reihe["dividenden_gezahlt"].get(j), reihe["aktien_verw"].get(j)
            if p and a and gem[j] and abs(p) / a / gem[j] > 1.35:
                b.append((f"teil-{t}-{j}", "Teilzahlung", f"{n}: {de(gem[j])} je Aktie für {j} gespeichert, ausgezahlt wurden rechnerisch {de(abs(p) / a)}."))
    return b


ALTER = {"daily": 10, "täglich": 10, "weekly": 17, "monthly": 130, "monatlich": 95}      # Tage, ab denen eine Reihe als stehen geblieben gilt
ALTER_WD = {"DFEDTARU": 8, "ECBDFR": 10, "DGS10": 10, "ICSA": 17, "CPIAUCSL": 85, "UNRATE": 75, "PAYEMS": 75, "CES0500000003": 75, "IRLTLT01DEM156N": 110,
            "inflation_ea": 85, "inflation_de": 85, "arbeitslos_ea": 115, "arbeitslos_de": 115}


def frische(reihen, heute):
    """reihen: [(Schlüssel, Name, letzter Tag, erlaubtes Alter)]. Meldet Reihen, die stehen geblieben sind (wie der Ölpreis Ende Dezember 2026)."""
    b = []
    for k, name, stand, grenze in reihen:
        alter = (heute - datetime.date.fromisoformat((stand + "-01")[:10])).days
        if alter > grenze:
            b.append((f"alt-{k}", "Marktdaten", f"{name}: letzter Wert vom {stand}, seit {alter} Tagen nichts Neues."))
    return b


def marktreihen():
    lies = lambda p: json.load(open(p, encoding="utf-8"))
    out = []
    for p in sorted(glob.glob("data/energie/*.json")):
        d = lies(p)
        if "punkte" in d and not d["id"].startswith("prognose") and d.get("frequenz") in ALTER:
            out.append((d["id"], d["name"], d["stand"], 6 if d["id"] == "brent-termin" else ALTER[d["frequenz"]]))
    for k, d in lies("data/rohstoffe/rohstoffe.json")["reihen"].items():
        out.append((f"rohstoff-{k}", f"Rohstoff {d['name']}", d["werte"][-1][0], ALTER.get(d["frequenz"], 95)))
    reihen = {k: (d["name"], d["werte"]) for k, d in lies("data/wirtschaftsdaten/fred.json")["reihen"].items()}
    reihen.update({k: (k.replace("_ea", " Euroraum").replace("_de", " Deutschland").capitalize(), w) for k, w in lies("data/wirtschaftsdaten/europa.json")["reihen"].items()})
    out += [(k, reihen[k][0], reihen[k][1][-1][0], g) for k, g in ALTER_WD.items() if k in reihen]
    return out


def gh(*a, eingabe=None):
    return subprocess.run(["gh", "api", *a], input=eingabe, capture_output=True, text=True, check=True).stdout


def melden(neue, offen):
    repo = os.environ["GITHUB_REPOSITORY"]
    liste = lambda x: "\n".join(f"- **{art}:** {text}" for _, art, text in x[:60]) + (f"\n- und {len(x) - 60} weitere" if len(x) > 60 else "")
    kopf = f"Stand {datetime.date.today():%d.%m.%Y}: {len(offen)} offene Befunde. Die volle Liste steht in `{ZIEL}`.\n\n{liste(offen)}"
    da = [i for i in json.loads(gh(f"repos/{repo}/issues?state=open&per_page=100")) if i["title"] == TITEL and "pull_request" not in i]
    if not da:
        if offen:
            gh("-X", "POST", f"repos/{repo}/issues", "--input", "-", eingabe=json.dumps({"title": TITEL, "body": kopf}))
        return
    nr = da[0]["number"]
    gh("-X", "PATCH", f"repos/{repo}/issues/{nr}", "--input", "-", eingabe=json.dumps({"body": kopf}))   # Ändern löst keine E-Mail aus
    if neue:
        gh("-X", "POST", f"repos/{repo}/issues/{nr}/comments", "--input", "-", eingabe=json.dumps({"body": f"Neu seit der letzten Prüfung:\n\n{liste(neue)}"}))


def main():
    neu = json.load(open("data/kennzahlen.json", encoding="utf-8"))["werte"]
    try:
        alt = json.loads(subprocess.run(["git", "show", "HEAD:data/kennzahlen.json"], capture_output=True, text=True, check=True).stdout)["werte"]
    except (subprocess.CalledProcessError, ValueError, KeyError):
        alt = {}
    try:
        berichte = json.load(open("data/esef/fundamentals.json", encoding="utf-8"))["firmen"]
    except (OSError, ValueError, KeyError):
        berichte = {}
    try:
        vorher = json.load(open(ZIEL, encoding="utf-8"))
    except (OSError, ValueError):
        vorher = {"befunde": []}
    heute = datetime.date.today()
    jetzt = pruefe(neu, alt, berichte, heute)
    try:
        markt = marktreihen()
        jetzt += frische(markt, heute)
        print(len(markt), "Marktreihen geprüft")
    except (OSError, ValueError, KeyError, IndexError) as e:
        jetzt.append(("marktdaten", "Marktdaten", f"Prüfung nicht möglich: {e}"))
    schl = {x[0] for x in jetzt}
    # Sprünge sind nur am Tag selbst sichtbar: sieben Tage stehen lassen
    for x in vorher["befunde"]:
        if x["id"].startswith(("sprung-", "weg-")) and x["id"] not in schl and (heute - datetime.date.fromisoformat(x["seit"])).days < 7:
            jetzt.append((x["id"], x["art"], x["text"]))
    seit = {x["id"]: x["seit"] for x in vorher["befunde"]}
    neue = [x for x in jetzt if x[0] not in seit]
    os.makedirs(os.path.dirname(ZIEL), exist_ok=True)
    json.dump({"stand": heute.isoformat(), "firmen": len(neu), "befunde": [{"id": a, "art": b, "text": c, "seit": seit.get(a, heute.isoformat())} for a, b, c in jetzt]},
              open(ZIEL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(neu)} Firmen geprüft, {len(jetzt)} Befunde, davon {len(neue)} neu")
    for x in neue[:60]:
        print(" ", x[1], x[2])
    if "--melden" in sys.argv:
        try:
            melden(neue, jetzt)
        except subprocess.CalledProcessError as e:
            print("Meldung nicht möglich:", e.stderr[:300])


if __name__ == "__main__":
    main()
