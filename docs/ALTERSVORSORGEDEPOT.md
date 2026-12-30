# Altersvorsorgedepot-Vergleich: Daten, Seite, Rechner

Seite: `altersvorsorgedepot/index.html` (live: https://www.dividenden-rechner.de/altersvorsorgedepot/)

## Dateien

| Datei | Aufgabe |
| --- | --- |
| `data/av-anbieter.json` | Alle Anbieter, Depotmodelle, Kostenbestandteile und Quellen (Schema 2) |
| `tools/build_av.py` | Baut den Vergleich zwischen `<!--av-start-->` und `<!--av-end-->` (über dem Rechner) und das JSON `#av-data` für den Rechner |
| `data/av-etf-angebot.json` | ETFs je Anbieter (ISIN, WKN, Depottyp, Quelle) |
| `tools/build_av_etf.py` | Liefert den Abschnitt „Welche ETFs gibt es“; eingesetzt wird er von `build_av.py` |
| `tools/av_bausteine/seite.css`, `seite.js` | Aussehen und Verhalten der ganzen Seite |
| `tools/av_bausteine/rechner.html`, `finder.html`, `startstatus.html` | Rechnerformular, Depot-Finder, Starttermine |
| `assets/rechner.js` | Rechner; Kostenmodell `avKostenAm`, `avKostenFn`, `avKennzahlen`, Fördermathematik `avdCalc`, `zulage` |
| `tools/av_check.py` | Prüf-Bot (montags und donnerstags, `.github/workflows/av-check.yml`): sucht Abweichungen, ändert die Daten aber **nicht** |
| `data/av-pruefung.json` | Protokoll des Prüf-Bots (`abweichungen`, `bestaetigt`, `verworfen`) |
| `tests/av.test.js` | Node-Tests (Kostenmodell, Zulagen, Steuer, Daten, Quellen, Python/JS-Gleichheit) |
| `tests/test_av_seite.py` | Seitenbau, Prüf-Bot, Browser-Tests (Handy 390 px und Desktop) |

Tests: `node --test tests/av.test.js` und `python3 -m unittest tests/test_av_seite.py`

## Aufbau der Seite

Reihenfolge: Überschrift, Anbieterliste, Starttermine, ETF-Suche, Depot-Finder, Rechner, Wissen. `build_av.py` baut alles in einem Lauf, Reihenfolge nie von Hand ändern.

- Jede Zeile der Anbieterliste ist ein Depotmodell. `#av-liste` enthält dieselben Modelle für Finder und ETF-Suche, `#av-data` nur Modelle mit Kostenzahl für den Rechner.
- ETF-Treffer führen zur Anbieterzeile (`#a-<id>`), Zeile und Finder übergeben Anbieter an den Rechner (`data-calc`).
- Regeln: Tippflächen ab 44 px, Eingaben ab 16 px, Haarlinien statt Kästen, Tabellen stapeln sich auf dem Handy und werden nie ausgeblendet.

## Datenmodell (Schema 2)

Anbieter → Depotmodell (`produkte`) → Kostenbestandteil (`bestandteile`) → Zeitraum/Bedingung → Quelle (`quellen`).

Anbieter: `start` mit `tag` (`2027-01-01`, `2027-01` oder leer), `text` (Zusatz) und `quelle`. Daraus entsteht der Abschnitt „Wann starten die Anbieter?“.

Depotmodell:

- `art`: `standard`, `gesteuert`, `frei`, `beratung`, `garantie`
- `pruefstatus`: `primary_verified` (Anbieterseite, Preisblatt, Pressemitteilung des Anbieters), `secondary_lead` (nur Presse/Vergleichsportal), `pending`
- `konditionen`: `veroeffentlicht`, `teilweise`, `offen`
- `im_rechner`: nur zusammen mit `primary_verified` erscheint das Modell im Rechner

Kostenbestandteil:

- `art`: `fund_ter`, `ter_erstattung`, `service_fee`, `management_fee`, `total_cost`, `custody_fee`, `order_fee`, `saving_plan_fee`
- `pct` (Prozent p. a.) oder `null`, wenn der Anbieter keinen Wert nennt. **Nie schätzen.**
- `eur_jahr` (feste Gebühr im Jahr), `eur_order` (je Order, fließt nicht in den Sparplan-Rechner ein)
- Zeitraum: `ab_kalender`/`bis_kalender` (Datum), `ab_vertragsjahr`/`bis_vertragsjahr`, `eroeffnung_ab`/`eroeffnung_bis` (Monat der Eröffnung)
- `ter_erstattung` mit `voll: true` erstattet alle aktiven `fund_ter`; `max_volumen` begrenzt die Erstattung auf einen Depotwert; `freiwillig: true` = ohne Enddatum, widerruflich (im Rechner abschaltbar)
- `obergrenze: true` („max.“), `ca: true` („ca.“), `bedingung` (Text), `quelle` (Pflicht)

Rechenregel: Kosten im Monat = aktive Fondskosten × (1 − erstatteter Anteil) + übrige Prozentkosten, feste Euro-Gebühren werden monatlich abgezogen. Ist ein aktiver Bestandteil `null` (bei Fondskosten: nicht vollständig erstattet), ist das Ergebnis „noch offen“ und der Rechner zeigt keine Zahl.

## Ablauf bei neuen Konditionen

1. Primärquelle des Anbieters suchen (Produktseite, Preis- und Leistungsverzeichnis, Pressemitteilung des Anbieters).
2. Quelle in `quellen` eintragen (`typ`, `datum`, `abgerufen`).
3. Bestandteile mit Zeitraum und Bedingung eintragen, `pruefstatus` setzen, Eintrag in `aenderungen`.
4. `python3 tools/build_av.py`, `python3 tools/build_seo.py`, Tests laufen lassen.
5. Abweichungen aus `data/av-pruefung.json` genauso von Hand prüfen.

Zertifizierung: Nur aus der Liste des Bundeszentralamts für Steuern übernehmen, nicht von Drittseiten.

## Regelmäßige Prüfung (geplante Aufgabe)

1. `data/av-pruefung.json` lesen: Abweichungen des Prüf-Bots einzeln nachprüfen, er meldet auch Fehlalarme.
2. Anbieterseiten prüfen: Ist die Eröffnung möglich? Haben sich Kosten, Erstattungen, ETFs oder Termine geändert? Zuerst Anbieter ohne Preis und mit `secondary_lead`.
3. Nur belegte Änderungen eintragen. Anbieterquelle: `primary_verified`. Presse oder Marktübersicht: `secondary_lead`, nicht im Rechner. Fehlt ein Wert, bleibt er offen. ETF-Namen nie aus Ähnlichkeit ableiten.
4. `start.text` auf „eröffnet“ setzen, sobald die Anbieterseite den Abschluss anbietet. Bestätigt das nur die Presse, kommt „laut Presse eröffnet“ hinein.
5. `stand`, `aenderungen` und Quellen (`abgerufen`) pflegen, dann `python3 tools/build_av.py` und beide Testreihen.
