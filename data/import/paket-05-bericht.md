# Paket 05 (Probe: Hugo Boss AG): Importbericht

20 Zeilen, 1 Firma, 1 Auffaelligkeit (ohne Hinweise), repariert: nichts

Stand: 2026-12-09. Probe-Einbau, nur Hugo Boss AG aus Paket 5. Lokale Dateien unter `aktien-hub-recherche/einbau/` (`BOSS.DE.json`, `paket-05.json`, dieser Bericht). Es wurde nichts ins GitHub-Repo geschrieben.

## Hugo Boss AG (2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025)

- 2020: Dividende 0.04 trotz negativem EPS -3.18 (gesetzliche Mindestdividende, Ausschuettung aus Gewinnvortrag)
- Keine Abweichung bei EPS x Aktien gegen Konzernergebnis (alle Jahre innerhalb 8 %) und keine Abweichung bei Dividende x Aktien gegen Ausschuettung (nur Rundung, max. 0.001 Mio. EUR).

## Eingebaut

- `BOSS.DE.json`: 24 Reihen, alle 10 Jahre 2016–2025 (Bilanzstichtag jeweils 31.12.), Werte aus den Paket-5-CSVs (Mio. EUR x 1.000.000 in EUR, Aktien Mio. x 1.000.000 in Stueck, Dividende/EPS in EUR unveraendert). Einzige Ausnahme: `ebitda_ber` nur 3 Punkte (2016–2018), weil EBITDA_bereinigt ab 2019 in der CSV leer ist. `aktienrueckkauf` entfaellt ganz, weil Rueckkaeufe in allen 10 Jahren 0.000 sind.
- `paket-05.json` (Staging): `firmen` mit der einen Unternehmenstabelle-Zeile (Hugo Boss AG), `zeilen` mit allen 20 Hugo-Boss-Zeilen (10 Finanzdaten + 10 Bilanz/GuV), alle CSV-Felder inkl. Quelle und Hinweis vollstaendig uebernommen, `repariert: []`.
- Meta: `n` Hugo Boss AG, ISIN DE000A1PHFF7, land DE, sektor "" (wie bei den bisherigen Importen leer), gj 2025-12-31, w EUR, std IFRS, quelle und belege je Kennzahl "Muse Paket 5 (Finanzdaten, Bilanz/GuV)", url https://group.hugoboss.com, abgerufen 2026-12-09, human_review "pending".
- Quellen: 0 EQS-Quellen, 0 Portalquellen bei Hugo Boss (alle Quellen sind Geschaeftsberichte auf group.hugoboss.com bzw. annualreport.hugoboss.com).

## Weggelassene Felder (kein Gegenstueck in der Firmendatei)

In `BOSS.DE.json` entfallen, bleiben aber in `paket-05.json` und in den Paket-5-CSVs erhalten:

- EBIT_bereinigt (nur 2020 belegt: -126.000 Mio. EUR, ohne COVID-19-Wertminderungen von 110 Mio. EUR)
- Freier_Cashflow_berechnet und Freier_Cashflow_ausgewiesen (ausgewiesen nach HB-Definition: OCF plus Cashflow aus Investitionstaetigkeit)
- Leasingverbindlichkeiten (2016–2018: 0.000, vor IFRS 16 nicht bilanziert; ab 2019: 957.175 / 862.276 / 794.585 / 804.218 / 793.244 / 959.182 / 886.895 Mio. EUR)
- Nettoverschuldung_ohne_Leasing (aus Finanzschulden minus Liquide rechenbar)
- Sonderdividende_je_Aktie (in allen Jahren 0.00, daher kein Informationsverlust; Dividende_je_Aktie enthaelt regulaer + Sonder)
- Ex_Tag und Zahltag (nur 2016: Zahltag 2017-05-29 und 2018: Zahltag 2019-05-21 belegt)
- Quelle je Zeile und Hinweis je Zeile (nur globale `quelle` und `belege` je Kennzahl in der Firmendatei)

## Definitionsbrueche und offene Punkte

- **Verwaessert/unverwaessert:** Die CSV liefert Aktien_Umlauf_Mio (unverwaessert, Jahresendstand 69.016 Mio. in allen Jahren) und EPS_unverwaessert. Sie stehen in der Firmendatei unter den Repo-Schluesseln `aktien_verw` und `eps_verw`, wie bei den bisherigen Importen. Der Definitionsbruch bleibt bestehen und ist nicht geloest.
- **schulden_lang:** Finanzschulden_ohne_Leasing wurde wie bei den bisherigen Importen nach `schulden_lang` gemappt. Ob `schulden_lang` im Repo nur langfristige oder kurz- plus langfristige Finanzschulden meint, ist weiterhin undokumentiert und ungeklärt.
- **Sonderdividende:** Kein eigener Repo-Schluessel; sie wird in `dividende_je_aktie` hineingerechnet (hier ohne Auswirkung, da immer 0.00).
- **Abschreibungen 2020:** 465.327 Mio. EUR = 18,1 % der Bilanzsumme (COVID-19-Wertminderungen 110 Mio. EUR), ueber der 15-%-Plausibilitaetsgrenze, an der Quelle geprueft und bestaetigt.
- **Verbindlichkeiten_gesamt:** In der CSV berechnet als Bilanzsumme minus Konzerneigenkapital (s. Hinweis je Bilanz-Zeile).

## Dividende 2025: nur ein Vorschlag, noch nicht gezahlt

- Dividende_je_Aktie 2025 = 0.04 EUR ist nur die gesetzliche Mindestdividende als **Vorschlag** (HV 21.05.2026, Beschluss ausstehend), zugunsten eines Aktienrueckkaufprogramms von bis zu 200 Mio. EUR bis Ende 2027.
- Ausschüttung_gesamt 2025 = 2.761 Mio. EUR ist der Vorschlagswert, noch nicht gezahlt. Beide Werte stehen wie in der CSV in der Firmendatei (`dividende_je_aktie`, `dividenden_gezahlt`).
- Gleicher Fall 2019/2020: Dividende jeweils nur 0.04 EUR Mindestdividende. 2019 schlug der Geschaeftsbericht urspruenglich 2.75 EUR vor, wegen COVID-19 wurden nur 0.04 EUR beschlossen und gezahlt; 2020 Mindestdividende trotz Verlust (Konzernergebnis -219.593 Mio. EUR).

## Tabelle 2 liegt nur im Staging

Branche, Nächster_Bericht, Nächste_HV, Dividendenvorschlag_laufendes_Jahr, Dividendenpolitik und Wettbewerber stehen nur in `paket-05.json` unter `firmen` (und in `paket-05-unternehmen.csv`). In `BOSS.DE.json` landen davon nur Name, ISIN, Sitzland (`land`) und Webseite (`url`); `sektor` bleibt wie bei den bisherigen Importen leer. Hugo Boss: Nächster_Bericht, Nächste_HV und Dividendenvorschlag_laufendes_Jahr leer (kein Termin fuer 2027 veroeffentlicht); Dividendenpolitik: Ausschuettungsquote 30 bis 50 Prozent des den Aktionaeren zurechenbaren Konzernergebnisses, fuer GJ 2025 nur Mindestdividende 0.04 EUR zugunsten des Rueckkaufprogramms.

## Abweichungen von den bisherigen Importen / Auffaelligkeiten

- **Staging-Format:** `data/import/paket-09.json` enthaelt nur Tabelle-1-Zeilen (10 je Firma, alte Feldnamen aus Paket 1/2, z. B. `Konzernergebnis`, `EPS`, `Freier_Cashflow`, plus Feld `_pruefung` je Zeile) und keine Bilanz/GuV-Zeilen. Dieses Staging enthaelt dagegen alle 20 Hugo-Boss-Zeilen (Finanzdaten + Bilanz/GuV) mit den aktuellen CSV-Feldnamen und ohne `_pruefung`. Die Plausibilitaetspruefung (s. oben) wurde stattdessen per Skript durchgefuehrt und hier dokumentiert.
- **Bilanz/GuV-Zeilen ohne Bilanzstichtag:** Die Bilanz/GuV-CSV hat kein Bilanzstichtag-Feld; die Reihen-Daten wurden als Geschaeftsjahr-12-31 abgeleitet (Kalenderjahr, stimmt mit den Bilanzstichtagen der Finanzdaten-Zeilen ueberein). Im Staging haben die Bilanz-Zeilen daher keinen `Bilanzstichtag`-Schluessel.
- **aktienrueckkauf:** VOS.DE.json enthaelt die Reihe mit Nullwerten in allen Jahren; hier entfaellt sie, weil alle Rueckkaeufe 0.000 sind.
- **firmen-slugs.json:** Kein Eintrag `BOSS.DE` vorhanden (geprueft 09.12.2026, 2.065 Eintraege; auch `VOS.DE` fehlt). Die Hub-Uebersicht verlinkt Hugo Boss daher nicht auf eine Firmenseite, solange der Slug nicht ergaenzt wird. `data/de/firma/_index.json` wird wie bei den bisherigen Importen nicht gepflegt.
- **Statische Firmenseite:** `aktien-hub/hugo-boss/index.html` existiert nicht und wird vom Import nicht erzeugt (separater Schritt).

## Verifikation (per Skript, nicht per Augenmass)

- Beide JSON-Dateien sind gueltiges JSON; alle Reihen-Daten sind die Bilanzstichtage aus der CSV.
- Jede Reihe wurde vollstaendig gegen die CSVs abgeglichen (Mio. EUR x 1.000.000 bzw. EPS/Dividende unveraendert): keine Abweichung.
- Stichproben: Umsatz 2025 = 4269838000, Konzernergebnis 2025 = 249480000, Bilanzsumme 2025 = 3721169000, Dividende 2025 = 0.04 – alle OK.
- Staging: 1 Firma, 20 Zeilen, alle Schluessel und Werte identisch mit den CSV-Zeilen (Finanzdaten 28 Felder, Bilanz/GuV 21 Felder, Unternehmenstabelle 11 Felder).
