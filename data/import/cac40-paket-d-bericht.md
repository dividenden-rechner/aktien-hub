# CAC 40 – Paket D: Einbau-Bericht (lokale Dateien, kein Repo-Schreibzugriff)

Stand: 2026-12-10. 10 Firmen, je 10 + 10 Zeilen (2016–2025, Bilanzstichtag 31.12.),
200 CSV-Zeilen, 0 Portalquellen, 28 amtliche Fremdablagen je Tabelle plus
8 URW-Textverweise ohne URL je Tabelle, repariert: nichts.
Lokale Dateien unter `aktien-hub-recherche/cac40/einbau/`:
`data/de/firma/<TICKER>.PA.json` (10 Firmendateien, 2.112 Reihenpunkte),
`cac40-paket-d.json` (Staging: 10 Firmen, 200 Zeilen, identisch mit den CSVs),
dieser Bericht. Es wurde nichts ins GitHub-Repo geschrieben.

Hinweis zur Ablage: Im selben Verzeichnis liegen parallel die Paket-A- und
Paket-B-Dateien nebenläufiger Einbauten (`cac40-paket-a.json`,
`cac40-paket-b.json`, `AI.PA.json`, `AIR.PA.json`, `BN.PA.json`,
`BNP.PA.json`, `CS.PA.json`, `DG.PA.json`, `EL.PA.json`, `ENGI.PA.json`,
`GLE.PA.json`, `LR.PA.json`, `MC.PA.json`, `OR.PA.json`, `ORA.PA.json`,
`PUB.PA.json`, `RMS.PA.json`, `SAF.PA.json`, `SAN.PA.json`, `SGO.PA.json`,
`SU.PA.json`, `TTE.PA.json` sowie `koordination-zwischenstand.md`). Sie wurden
von mir nicht angefasst und nicht geprüft.

## 1. Bestandsaufnahme (verifiziert, Stand main, Commit 400e4eb5)

Keine Firmendatei im deutschen Import-Format für französische Firmen existiert
(`data/de/firma/` hat 103 Dateien, keine `*.PA.json`; `_index.json` 60 Einträge,
0 `.PA`-Einträge). Französische Werte gibt es an drei anderen Stellen:

| Firma | ESEF (c) `data/esef/fundamentals.json` | boerse.de (a) `data/fr/boerse-de-reihen.json` | boerse.de (b) `data/boerse-de/fundamentals.json` | firma-ansicht `data/firma-ansicht/<T>.PA.json` |
|---|---|---|---|---|
| Kering KER.PA | ja, gj 2023-12-31, k 2019/2020–2023 | ja, 2019–2025 | ja (gleiche Reihen, SEC/ESEF-Format) | ja, sec.quelle „ESEF", gj 2023-12-31 |
| Bureau Veritas BVI.PA | nein (kein Eintrag) | ja, 2019–2025 | ja | ja, sec.quelle „ESEF", gj 2025-12-31 — Quelle irreführend, BVI ist nicht in (c) enthalten |
| Unibail-Rodamco-Westfield URW.PA | ja, gj 2025-12-31, isin null, sektor Real Estate, k 2019–2025 | nein | nein | **nein (404)** |
| Eurofins Scientific ERF.PA | ja, gj 2024-12-31, land LU, k 2019–2024 | nein | nein | ja, sec.quelle „ESEF", gj 2024-12-31 |
| Bouygues EN.PA | nein (kein Eintrag) | ja, 2019–2025 | ja | ja, sec.quelle „boerse.de, Cashflow und Bilanz: Jahresabschlüsse", gj 2025-12-31 |
| Carrefour CA.PA | ja, gj 2025-12-31, k 2019–2025 | ja, 2019–2025 | ja | ja, sec.quelle „ESEF", gj 2025-12-31 |
| Accor AC.PA | nein (kein Eintrag) | ja, 2019–2025 | ja | ja, sec.quelle „ESEF", gj 2025-12-31 — Quelle irreführend, AC ist nicht in (c) enthalten |
| Eiffage FGR.PA | nein (kein Eintrag) | nein | nein | **nein (404)** |
| Stellantis STLAP.PA | nein (kein Eintrag) | nein | nein | **nein (404)** |
| Renault RNO.PA | nein (kein Eintrag) | ja, 2019–2025 | ja | ja, sec.quelle „ESEF", gj 2025-12-31 — Quelle irreführend, RNO ist nicht in (c) enthalten |

(b) wurde stichprobenweise geprüft: gleiche boerse.de-Reihen wie (a) im
SEC/ESEF-Format, ergänzt um einzelne CF-/Bilanz-Reihen aus Jahresabschlüssen
(teils erst ab 2021 bzw. 2024/2025). In den firma-ansicht-Dateien ist (b) bereits
mit ESEF vermengt (ESEF gewinnt, boerse.de füllt Lücken, z. B. Kering
2019/2024/2025 aus boerse.de, Carrefour operatives_ergebnis 2025 2.137 aus (b));
eigene (b)-Punkte wurden daher nicht separat übernommen (Abschnitt 2.3).

## 2. Vergleich CSV gegen Repo-Werte (Schritt 1)

Verglichen wurden alle abbildbaren CSV-Felder gegen ESEF (c), boerse.de (a) und
die firma-ansicht-Dateien, Toleranzen: Mio.-Werte ±1,0 Mio. EUR, EPS/Dividende
±0,02 bzw. ±0,005, Aktien ±3 Mio. Stück. Ergebnis: **447 Abweichungszeilen**
in den drei Vergleichen. Die allermeisten sind systematische
Definitionsunterschiede, keine echten Widersprüche. **In jedem Abweichungsfall
wurde der CSV-Wert (Geschäftsbericht) übernommen.** Die vollständige
Abweichungsliste liegt als Arbeitsdatei bei (`/tmp/vergleich-d.txt`,
447 Zeilen, nicht Teil der Auslieferung).

Zählungen je Vergleich (gleich / abweichend / nur-CSV):

| Firma | vs. ESEF (c) | vs. firma-ansicht |
|---|---|---|
| Kering | 51 / 12 / 187 | 73 / 35 |
| Bureau Veritas | — (kein ESEF-Eintrag) | 94 / 30 |
| Unibail-Rodamco-Westfield | 90 / 22 / 84 (+ 2 nur-ESEF) | — (keine Datei) |
| Eurofins Scientific | 63 / 35 / 123 | 63 / 35 |
| Bouygues | — (kein ESEF-Eintrag) | 50 / 43 |
| Carrefour | 65 / 39 / 146 | 70 / 43 |
| Accor | — (kein ESEF-Eintrag) | 80 / 34 |
| Eiffage | — (kein ESEF-Eintrag) | — (keine Datei) |
| Stellantis | — (kein ESEF-Eintrag) | — (keine Datei) |
| Renault | — (kein ESEF-Eintrag) | 69 / 47 |

Die hohen „nur-CSV"-Zahlen erklären sich aus den Jahren 2016–2019 und
2024/2025, die ESEF nicht abdeckt (Kering-ESEF nur bis 2023, Eurofins nur bis
2024).

### 2.1 Systematische Definitionsunterschiede (CSV gewinnt)

- **ESEF gewinn / eigenkapital = Konzernergebnis / Eigenkapital GESAMT inkl.
  Minderheiten, CSV = Aktionärs-Anteil.** ESEF liegt höher: Eurofins Gewinn
  +25 bis +51 Mio. (2021–2024), Eigenkapital +652 bis +1.060 (2019–2024,
  exakt +1.000,0 in 2021/2023/2024 = Hybridkapital 1.000); Carrefour
  Eigenkapital +1.579 bis +2.042 (2019–2023); Kering Eigenkapital +160 bis
  +368 (2019–2021); Unibail Eigenkapital +5.382 bis +5.902 (2019–2023).
  Gleiches Muster in firma-ansicht (Eigenkapital = Gesamt): Accor CSV
  −145 bis −397, Bureau Veritas −48 bis −69, Renault −566 bis −892.
- **schulden_lang: CSV = Finanzschulden kurz + lang ohne Leasing, ESEF /
  firma-ansicht = nur langfristig.** CSV liegt höher: Kering +1.776 bis
  +2.441 (ESEF 2020–2023) bzw. bis +3.479 (firma-ansicht 2024); Unibail
  +726 bis +3.184; Carrefour +1.084 bis +3.289; Bouygues +532 bis +2.053,
  Bureau Veritas +31 bis +550, Accor +478 bis +736 (je firma-ansicht).
  Ausnahme: Eurofins liegt CSV *unter* ESEF/fa (−296/−285/−314 in
  2020–2022, Ursache ungeklärt, s. Abschnitt 9.5).
- **dividenden_gezahlt: CSV ordnet die Dividende dem Geschäftsjahr zu
  (Ausschüttung = KFR des Folgejahres bzw. HV-Beschluss), ESEF / boerse.de /
  firma-ansicht dem Zahlungsjahr.** Die Reihen sind um ein Jahr verschoben,
  z. B. Kering CSV 2021 1.483 = ESEF 2022 1.483, CSV 2022 1.712 = ESEF 2023
  1.712; Carrefour CSV 2023 600 = ESEF 2024 600, CSV 2024 812 = ESEF 2025
  812; Unibail CSV 2019 747,4 = ESEF 2020 747,4; Renault CSV 2023 536 =
  firma-ansicht 2024 536; Bouygues CSV 2020 647 = firma-ansicht 2021 647.
- **dividende_je_aktie: gleiche Verschiebung, zusätzlich Sonderdividende.**
  ESEF/fa zeigen die im Jahr *gezahlte* Dividende: Carrefour ESEF 2025 0,92
  = CSV 2024 ordentlich 0,92 (ohne Sonder 0,23); Kering 2025 CSV 4,00 vs.
  3,00 (Sonder 1,00); Unibail CSV je +1,00 über ESEF (2024: 3,50 vs. 2,50;
  2025: 4,50 vs. 3,50) — geklärt: ESEF 2025 3,50 = CSV 2024 3,50, ESEF 2020
  5,40 = FY2019-Interimsdividende, gezahlt 26.03.2020 (CSV 2020: 0,
  Dividende ausgesetzt); Accor firma-ansicht 2025 1,26 = CSV 2024 1,26.
- **eps_verw: CSV unverwässert (berichtet), ESEF verwässert.** Kleine
  Differenzen (Kering 2022 29,34 vs. 29,31; Eurofins 2023 1,33 vs. 1,57,
  2024 1,87 vs. 2,09; Carrefour 2022 1,82 vs. 1,80). Sonderfälle: Accor-EPS
  ist berichtetes Basic EPS *nach Abzug der Hybrid-Kupons* — boerse.de
  rechnet dagegen Konzernergebnis/Aktien (2023: 2,51 vs. CSV 2,23; 2025:
  1,91 vs. 1,61); Renault-EPS neutralisiert zusätzlich die von Nissan
  gehaltenen Aktien, daher EPS × Umlauf systematisch ca. 6–8 % über dem
  Konzernergebnis (2020: CSV −29,51 vs. boerse.de −27,08; 2025: −39,99 vs.
  −36,96). Beides ist in den CSV-Hinweisen je Zeile vermerkt, kein
  Datenfehler.
- **aktien_verw: CSV = Jahresendstand (ausgegeben minus eigene Aktien),
  ESEF = verwässerter gewichteter Durchschnitt, boerse.de = ausgegebene
  Aktien.** Eurofins ESEF +5,1 bis +8,4 Mio.; Carrefour ESEF +3,2 bis
  +30,0 Mio., 2025 dagegen −27,5 Mio. (CSV 706,234 Mio. inkl. 58,346 Mio.
  neuer Aktien aus dem Brasilien-Tausch, ESEF 678,723 Mio.); Bureau Veritas
  CSV −4,3 bis −7,0 Mio. gegen firma-ansicht (2024/2025), Renault CSV −4,5
  bis −5,9 Mio. gegen boerse.de (295,72 Mio. konstant).
- **capex: CSV = Brutto-Auszahlungen laut KFR, ESEF / firma-ansicht
  niedriger (Netto-Abgrenzung).** Eurofins CSV +45 bis +84 je Jahr
  (2020–2024); Bouygues +454 bis +834 (2021–2025, firma-ansicht);
  Carrefour +68 (2021) / +61 (2024).
- **Kering zinsaufwand: CSV = „Charges financières au coût amorti" ohne
  Lease-Zinsen, firma-ansicht = inkl. Lease-Zinsen.** Beleg: 2021 CSV 46,1
  + Lease-Zinsen 106,1 = 152,2 = firma-ansicht 152; 2025: 397 + 226 = 623.
- **Kering operatives_ergebnis: CSV = Résultat opérationnel (total),
  firma-ansicht = Résultat opérationnel courant.** 2024: CSV 2.312
  (Original URD 2024) vs. firma-ansicht 2.440 (courant, restated URD 2025);
  2025: 1.047 vs. 1.631. Gleicher Restatement-Effekt: Bruttogewinn 2024
  CSV 12.681 (Original) vs. 12.394 (restated), Steuern 461 vs. 455.
- **Accor EBIT: CSV = Résultat d'exploitation, firma-ansicht = Operating
  profit (inkl. Wertminderungen und sonstige nicht-laufende Posten).**
  2020: CSV −665 vs. −2.201; 2021: −228 vs. +53; 2024: 780 (= Operating
  profit 786 minus Other income/expenses 6) vs. 786; 2025: 870 (= 807 minus
  −63) vs. 807.
- **Renault: CSV = Operating income / Gruppenumsatz, firma-ansicht =
  Operating margin / Automotive-Umsatz.** Operatives Ergebnis 2021: CSV
  1.398 vs. 900; Umsatz 2021: CSV 46.213 (Gruppe) vs. 41.659 (Automotive
  ohne AVTOVAZ); Abschreibungen CSV deutlich über firma-ansicht (2021:
  4.043 vs. 2.657; 2025: 4.239 vs. 2.590) — Abgrenzungsunterschied, CSV
  (Geschäftsbericht) gewinnt.
- **Carrefour Umsatz: CSV = Net sales, ESEF / firma-ansicht = abweichende
  Abgrenzung.** 2021: CSV 72.958 vs. 70.462; 2024: 85.445 (Original) vs.
  83.454 (IFRS-5-restated, Italien aufgegeben); 2025: 82.102 (ohne Italien)
  vs. 84.025. Bruttogewinn 2021/2024 ebenfalls höher (15.520 vs. 14.896;
  16.968 vs. 16.126).
- **Carrefour Gewinn 2025: CSV 319 (Gruppe inkl. aufgegebenem Bereich
  −658) vs. boerse.de 998 (≈ fortgeführtes Ergebnis 977), EPS 2025 CSV
  0,47 vs. boerse.de 1,36.** Geschäftsbericht und ESEF sagen 319; CSV
  gewinnt.
- **Bureau Veritas dividenden_gezahlt: CSV = HV-Beschluss-Betrag je
  Geschäftsjahr (exakte Beträge URD 6.10/7.9.2), firma-ansicht = KFR
  „Dividends paid" (bar, Zahlungsjahr).** 2018er-Dividende größtenteils als
  Aktiendividende gezahlt → firma-ansicht 2019 nur 97,3; Dividende 2019
  gestrichen (COVID) → firma-ansicht 2020 nur 31,8 (Minderheiten).
- **Dividende 2019 (COVID-Kürzungen): boerse.de / firma-ansicht zeigen den
  vorgeschlagenen, CSV den tatsächlich gezahlten Wert.** Kering 8,00
  (vorgeschlagen 11,50); Bouygues 1,70 (vorgeschlagen 2,60,
  dividenden_gezahlt 2019 CSV 647 vs. boerse.de 987); Renault 0,00
  (Vorschlag 1,10 zurückgezogen, dividenden_gezahlt 2019 CSV 0 vs.
  boerse.de/firma-ansicht 301).
- **Bouygues aktienrueckkauf / operatives_ergebnis:** CSV = KFR-
  Treasury-Käufe bzw. Current operating profit (2022: 1.872) vs.
  firma-ansicht abweichend (Rückkäufe 2021: 93 vs. 34, 2023: 63 vs. 183;
  operatives Ergebnis 2022: 1.565) — Abgrenzungsunterschiede, CSV (GB)
  gewinnt. Bouygues Zinsaufwand CSV unter firma-ansicht (2021: 176 vs.
  228) — CSV = Coût de l'endettement financier net, firma-ansicht = Brutto.

### 2.2 Eindeutige Datenfehler in den Repo-Quellen (CSV gewinnt)

Nur vermerkt, nicht angefasst (firma-ansicht-Dateien gehören zu einem anderen
System, `tools/build_firma_ansicht.py`):

- **Renault firma-ansicht:** `aktien_verw` 2020–2023 in Tausend statt Stück
  (271.349 statt ~271 Mio.) und `eps_verw` 2020 −2951,0 (falsch skaliert,
  richtig −29,51).
- **Accor firma-ansicht:** `aktien_verw` 2021 447.368.421 (gegen CSV
  261.856.268 und boerse.de ~261,86 Mio.); `dividenden_gezahlt` 2022 nur
  12,0 (gegen CSV 277,0 = FY2021-Dividende 1,05 × 261 Mio. Aktien).
- **Carrefour firma-ansicht:** `eigenkapital` 2020 doppelt vorhanden
  (11.985 und 11.609) — Merge-Artefakt ESEF + boerse.de.
- **Bureau Veritas / Accor / Renault firma-ansicht:** `sec.quelle` „ESEF",
  obwohl diese Ticker in `data/esef/fundamentals.json` nicht vorkommen
  (irreführende Quellenangabe).

### 2.3 Repo-Punkte ohne CSV-Gegenstück – nichts übernommen

Es gibt keinen belegten, definitionsgleichen Repo-Punkt außerhalb des
CSV-Zeitraums bzw. für ein CSV-leeres Feld. Die einzigen Kandidaten scheiden
aus Definitionsgründen aus:

- Unibail `eigenkapital` 2018 (ESEF 32.141,5) — Gesamteigenkapital inkl.
  Minderheiten, CSV-Definition ist Aktionärs-Anteil.
- Unibail `dividenden_gezahlt` 2025 (ESEF 501,2) — Zahlungsjahr-Definition,
  der Beschluss-Betrag für GJ 2025 ist erst im Geschäftsbericht 2026 belegt.
- Renault `dividenden_gezahlt` 2025 (boerse.de 638) — erst in der KFR 2026
  belegt (CSV leer, URD 2025 nennt 651 vor Abzug eigener Aktien).

### 2.4 (b)-Extras

(b) enthält für die 6 boerse.de-Firmen zusätzlich CF-/Bilanz-Reihen aus
Jahresabschlüssen (teils erst ab 2021 bzw. 2024/2025). Diese Punkte sind
bereits in den firma-ansicht-Dateien mit ESEF vermengt (ESEF gewinnt,
boerse.de füllt Lücken) und wurden dort im Vergleich miterfasst; eigene
(b)-Punkte wurden nicht übernommen (alle Jahre liegen im CSV-Zeitraum, die
CSV-Werte sind belegt und definitionsgleich bzw. besser).

## 3. Fremdablagen (28 amtliche je Tabelle + 8 URW-Textverweise je Tabelle, übernommen)

Portalsperre verifiziert: **0 Portalspiegel-Treffer in der Quelle-Spalte**
(beide Tabellen; gesucht: companiesmarketcap, Quartr, Morningstar, srnav,
CentralCharts, Scribd, cld.bz, financialreports u. a.). Es fällt daher kein
Reihenpunkt wegen Portalquelle weg. 0 leere Quellen.

Je Tabelle (100 Zeilen): 63 Unternehmensquellen (inkl. eiffage.ch,
renault.ch/at als Unternehmens-Domains), 28 amtliche Fremdablagen, 8
URW-Textverweise ohne URL, 1 Contentful-CDN (URD 2025):

| Firma | Fremdablagen je Tabelle |
|---|---|
| Kering | 9× AMF/DILA (2016–2024; 2025 kering.com) |
| Bureau Veritas | keine (10× Unternehmens-CDN) |
| Unibail-Rodamco-Westfield | 1× AMF/DILA (2016), 8× Textverweis ohne URL (2017 AFM-Prospekt, 2018–2024 ASX-Marktmitteilungen), 1× Contentful-CDN (URD 2025) |
| Eurofins Scientific | 2× Euronext (2021, 2022) |
| Bouygues | keine (10× Unternehmensquelle) |
| Carrefour | keine (10× Unternehmensquelle) |
| Accor | keine (10× Unternehmensquelle) |
| Eiffage | 3× AMF/DILA (2020, 2022, 2023) |
| Stellantis | 10× SEC EDGAR (alle Jahre 2016–2025) |
| Renault | 3× AMF/DILA (2016–2018) |

Die URW-Textverweise sind im Bericht der Recherche als amtliche Fremdablage
(ASX) gekennzeichnet; die ASX steht nicht ausdrücklich in der erlaubten Liste
und der AFM-Prospekt 2017 trägt ein AMF-Visa (18-102) — Akzeptanz offen
(Abschnitt 9.2). Die Punkte sind in den Firmendateien enthalten; bei
Ablehnung müssten die betroffenen Jahre geleert werden (URW 2017 und
2019–2024 fast vollständig).

## 4. Weggelassene Punkte

- **Eurofins Konzernergebnis 2017–2020 (4 Punkte):** in der Recherche aus
  EPS × Aktien berechnet (2017: 179,4; 2018: 175,4; 2019: 146,0; 2020: 504,6
  Mio. EUR), widerspricht „nichts umrechnen". Nicht in die Firmendatei
  übernommen; die Werte bleiben im Staging. Entscheidung steht aus
  (Abschnitt 9.1). EPS selbst bleibt (berichtet).
- **aktienrueckkauf Null-/Negativpunkte (35 Punkte):** nur Punkte > 0
  übernommen (Präzedenz MLP.DE.json). Weggefallen: Bureau Veritas 3
  (negativ: −14,5 / −8,8 / −24,3 = Netto-Treasury-Verkäufe), Kering 4
  (−0,5 / −0,2 / −2,0 / 0,0), Unibail 7× 0,0, Eurofins 4× 0,0, Bouygues
  5× 0,0, Carrefour 5× 0,0, Accor 5× 0,0, Stellantis 2× 0,0 (2021, 2025).
  Eiffage (alle 10 Jahre > 0) und Renault (Rückkäufe leer alle Jahre, kein
  Key) ohne Wegfall. Hinweis: Paket B hat die volle aktienrueckkauf-Reihe
  inkl. Nulljahre gebaut — abweichend von der hier verwendeten
  MLP-Präzedenz; Harmonisierung offen (Abschnitt 9.4).
- **Keine Portalpunkte weggefallen** (0 Portalspiegel in der Quelle-Spalte,
  Abschnitt 3).

## 5. Währung

Alle 10 Firmen EUR in allen Jahren, alle Bilanzstichtage 31.12., keine
Umrechnung vorgenommen. `w` = „EUR" in allen Firmendateien.

## 6. Firmendateien je Firma

Alle Dateien: `data/de/firma/<TICKER>.PA.json`, `land` FR (Eurofins LU,
Stellantis NL), `sektor` leer, `gj` 2025-12-31, `std` IFRS,
`quelle` „Muse CAC 40 Paket D (Finanzdaten, Bilanz/GuV)",
`abgerufen` 2026-12-10, `human_review` „pending",
`url` = Firmenwebseite aus der Unternehmenstabelle (verbatim).
Mapping wie deutscher Import: Mio. × 1.000.000, Aktien Mio. × 1.000.000,
Dividende/EPS unverändert (2 Dezimalstellen), `aktien_verw`/`eps_verw` mit
unverwässerten CSV-Werten, `schulden_lang` = Finanzschulden ohne Leasing,
Sonderdividende in `dividende_je_aktie` hineingerechnet (Kering 2025:
3,00 + 1,00 = 4,00; Carrefour 2024: 0,92 + 0,23 = 1,15).
Kein neues Schlüssel erfunden; EBIT_bereinigt, beide FCF-Felder, Leasing,
Nettoverschuldung, Ex-/Zahltag, Quelle/Hinweis je Zeile entfallen in der
Firmendatei und bleiben im Staging. `ebitda` nur aus EBITDA_ausgewiesen
(kein Fallback EBIT + Abschreibungen, Präzedenz SGL.DE.json). FFO/AFFO:
kein Key (alle Firmen leer — Unibail weist keinen FFO aus).

| Datei | Reihen | Punkte | Jahre | Besonderheiten |
|---|---|---|---|---|
| KER.PA.json | 25 | 246 | 2016–2025 | vollständig (alle Keys, alle 10 Jahre); Sonderdividende 2025 1,00 → Dividende 4,00; `ebitda`/`ebitda_ber` je 10 |
| BVI.PA.json | 21 | 207 | 2016–2025 | keine Vorräte, kein Bruttogewinn, kein EBITDA; `aktienrueckkauf` 7 (3 Negativpunkte entfallen) |
| URW.PA.json | 23 | 189 | 2016–2025 | Umsatz nur 2019–2025 (7); 2018 nur Dividende/Ausschüttung (10,80 / 1.493,9); `ebitda` nur 2021–2025 (5); kein FFO; `aktienrueckkauf` 1; Dividende 2020–2022 je 0,00 |
| ERF.PA.json | 24 | 213 | 2016–2025 | 2016 Teilzeile (nur Umsatz, OCF, Dividende, EBITDA); `gewinn` nur 2021–2025 (5, 2017–2020 berechnet entfallen); Split 10:1 2020, ISIN-Wechsel FR0000038259 → FR0014000MR3; `land` LU |
| EN.PA.json | 24 | 235 | 2016–2025 | kein Bruttogewinn; `ebitda`/`ebitda_ber` je 10; `aktienrueckkauf` 5 |
| CA.PA.json | 25 | 245 | 2016–2025 | vollständig; Sonderdividende 2024 0,23 → Dividende 1,15; kein FFO |
| AC.PA.json | 23 | 219 | 2016–2025 | Zinsaufwand/Zinsertrag nur 2019–2025 (7); kein Bruttogewinn, kein `ebitda_ber`; EPS nach Hybrid-Kupons (s. Abschnitt 2.1) |
| FGR.PA.json | 22 | 220 | 2016–2025 | kein Bruttogewinn, kein EBITDA; `aktienrueckkauf` alle 10 Jahre; keine firma-ansicht-/ESEF-/boerse.de-Einträge im Repo |
| STLAP.PA.json | 23 | 119 | 2020–2025 | 2016–2019 leer (Fusion erst 16.01.2021); 2020 nur Pro-forma-GuV, ungeprüft (Umsatz 133.882, EBIT 7.436, KE 4.614, EPS 1,48, Steuern 2.084, Bruttogewinn 21.695); 2021–2025 echt; 2025 EBIT −26.254, KE −22.368, Dividende ausgesetzt (0,00); kein EBITDA; `land` NL |
| RNO.PA.json | 22 | 219 | 2016–2025 | kein `aktienrueckkauf`-Key (Rückkäufe leer alle Jahre); `dividenden_gezahlt` 9 (2025 leer); 2025 EBIT −7.867, KE −10.931 (inkl. Nissan-Effekte −9,3 Mrd. + −2,3 Mrd.) |

Gesamt: 10 Dateien, 2.112 Reihenpunkte. Alle 10 Firmen sind neu angelegt
(es gab keine `*.PA.json`-Firmendatei im deutschen Import-Format);
nichts wurde überschrieben. `_index.json` / `firmen-slugs.json` wurden nicht
gepflegt (wie beim deutschen Import). Keine `data/firma-ansicht`-Datei wurde
gebaut oder geändert, keine boerse.de-/ESEF-Datei geändert.

## 7. Laufzeit-Hinweis (ESEF-Schatten – offener Punkt, nicht gelöst)

`assets/firma-ansicht.js` (verifiziert): `secLoad()` mergt SEC, dann ESEF (nur
Firmen, die nicht in SEC sind), dann boerse.de (füllt nur fehlende Reihen/Jahre),
dann Asien, dann SEC-Vorab. `firmaNachladen()` lädt
`data/{de,esef,asien,americas}/firma/<TICKER>.json` **nur**, wenn die Firma in
`secLoad` fehlt oder ihre Quelle mit „boerse.de" beginnt – bei ESEF-/SEC-Quelle
kehrt sie sofort zurück, die `de/firma`-Datei wird dann zur Laufzeit **nicht**
nachgeladen.

Folge für Paket D: **6 von 10 Firmen stehen im Schatten** – Kering, Eurofins
und Carrefour haben eine firma-ansicht-Datei mit sec.quelle „ESEF" und einen
ESEF-Eintrag; Bureau Veritas, Accor und Renault haben eine firma-ansicht-Datei
mit sec.quelle „ESEF", obwohl sie in `data/esef/fundamentals.json` nicht
vorkommen (die Lader-Logik sieht nur die Quelle, nicht den ESEF-Eintrag).
Für diese 6 Firmen würde die neue `data/de/firma/<TICKER>.PA.json` auf der
Website nach heutigem Lader-Stand **nicht** wirksam: angezeigt würden
weiterhin die firma-ansicht-Werte (Gesamtergebnis inkl. Minderheiten,
verwässerte EPS/Aktien, Dividende zahlungsjahrbezogen und ohne
Sonderdividende, Renault mit den Datenfehlern aus Abschnitt 2.2).
**4 von 10 Firmen würden nachgeladen:** Bouygues (firma-ansicht-Quelle
„boerse.de…") sowie Unibail, Eiffage und Stellantis (keine firma-ansicht-Datei
und kein SEC/ESEF/boerse.de-Eintrag — die `de/firma`-Datei ist dort die einzige
Quelle).
Das ist ein Entscheider-Punkt (Lader anpassen, ESEF-Quelle priorisieren oder
firma-ansicht-Dateien abgleichen) und wurde hier bewusst **nicht** „gelöst".

## 8. Verifikation (Schritt 3, per Skript)

- Alle 10 Firmendateien + Staging sind gültiges JSON.
- Jede Reihe wurde vollständig gegen die Paket-D-CSVs abgeglichen
  (2.112 Punkte geprüft, 0 Fehler): Werte, Daten, Währung,
  Sonderdividenden-Faltung, Eurofins-KE-Regel, aktienrueckkauf-Regel,
  Meta-Felder, `belege`-Abdeckung, Key-Reihenfolge, Datums-Sortierung,
  Zahlentypen (Mio./Aktien int, EPS/Dividende float).
- Stichproben: Kering Dividende 2025 = 4,0 (3,00 + 1,00 Sonder); Carrefour
  Dividende 2024 = 1,15 (0,92 + 0,23 Sonder); Stellantis Umsatz 2020 =
  133.882.000.000 (Pro-forma), Gewinn 2020 = 4.614.000.000; Eurofins Gewinn
  2021 = 748.500.000; Unibail Dividende 2018 = 10,8; Renault Dividende 2019
  = 0,0; Kering Eigenkapital 2025 = 14.706.000.000.
- Staging `cac40-paket-d.json`: 10 Firmen, 200 Zeilen, identisch mit den
  CSVs (alle Felder als Strings, inkl. Quelle/Hinweis und aller in der
  Firmendatei weggelassenen Punkte: Eurofins-KE 2017–2020,
  aktienrueckkauf-Nullen, EBIT_bereinigt, FCF, Leasing, Nettoverschuldung,
  Ex-/Zahltag).
- Vergleichs-Arbeitsdateien (nicht Teil der Auslieferung):
  `/tmp/vergleich_d.py`, `/tmp/vergleich-d.txt` (447 Abweichungszeilen),
  `/tmp/build_einbau_d.py`, `/tmp/verify_d.py`, `/tmp/build_d_stats.json`.

## 9. Offene Punkte für Der

1. **Eurofins Konzernergebnis 2017–2020 berechnet:** Werte (179,4 / 175,4 /
   146,0 / 504,6 Mio. EUR) aus EPS × Aktien berechnet, nicht berichtet.
   Sollen sie so bleiben (im Staging), in die Firmendatei übernommen oder die
   Felder dauerhaft geleert werden?
2. **URW-Quellen 2017–2024 ohne direkte URL akzeptieren?** 8 Zeilen je Tabelle
   als Textverweis (2017 AFM-Prospekt mit AMF-Visa 18-102, 2018–2024
   ASX-Marktmitteilungen). Die Punkte sind in den Firmendateien enthalten;
   bei Ablehnung müssten die URW-Jahre 2017 und 2019–2024 fast vollständig
   geleert werden (2018 ist ohnehin nur Dividende/Ausschüttung belegt).
3. **Laufzeit (ESEF-Schatten):** 6 von 10 Firmen werden wegen sec.quelle
   „ESEF" in den firma-ansicht-Dateien zur Laufzeit nicht aus `de/firma`
   nachgeladen (Abschnitt 7). Lader, ESEF-Priorität oder
   firma-ansicht-Abgleich entscheiden.
4. **aktienrueckkauf-Harmonisierung mit Paket B:** Paket D folgt der
   MLP-Präzedenz (nur Punkte > 0, 35 Punkte weggelassen), Paket B hat die
   volle Reihe inkl. Nulljahre gebaut. Einheitliche Regel für alle CAC-Pakete
   entscheiden.
5. **Eurofins schulden_lang 2020–2022:** CSV liegt *unter* ESEF /
   firma-ansicht (−296 / −285 / −314 Mio.), Ursache ungeklärt. CSV-Wert
   (Geschäftsbericht) wurde übernommen; bei anderer Abgrenzung nachpflegen.
6. **Repo-Datenfehler (Abschnitt 2.2):** Renault aktien_verw / eps_verw
   2020–2023 und Accor aktien_verw 2021 in den firma-ansicht-Dateien sind
   falsch skaliert bzw. falsch; Carrefour eigenkapital 2020 doppelt. Die
   Dateien gehören zu einem anderen System und wurden nicht angefasst —
   Korrektur dort separat entscheiden.
7. **Carrefour 2025:** boerse.de Gewinn 998 vs. Geschäftsbericht/ESEF 319
   (fortgeführt vs. Gruppe inkl. aufgegebenem Bereich). CSV gewinnt; nur zur
   Kenntnis.
8. **Unibail 2018:** nur Dividende (10,80) und Ausschüttung (1.493,9) belegt,
   weil das Registration Document 2018 nur als CloudFront-Spiegel auffindbar
   ist. Spiegelwerte nachträglich aus einer offiziellen Quelle beschaffen oder
   dauerhaft leer lassen?
