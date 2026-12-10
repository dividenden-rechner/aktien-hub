# CAC-40 Paket C — Einbau-Bericht

Stand: 2026-12-10 · Repo-Stand: main, Commit `400e4eb5` · Ersteller: Muse (Subagent Paket C)

**Wichtig: Alle Dateien liegen nur lokal unter `~/workspace/aktien-hub-recherche/cac40/einbau/`. Nichts wurde ins GitHub-Repo geschrieben.**

- 10 Firmendateien: `data/de/firma/{STMPA.PA, MT.AS, HO.PA, ML.PA, VIE.PA, CAP.PA, DSY.PA, ACA.PA, ENX.PA, RI.PA}.json`
- Staging: `cac40-paket-c.json` (10 Firmen, 200 Zeilen, `repariert: []`)
- Skripte: `build_paket_c.py`, `verify_paket_c.py` · Protokoll: `build_paket_c.log`
- Quellen (lokal): `../cac40-paket-c-finanzdaten.csv`, `../cac40-paket-c-bilanz-guv.csv`, `../cac40-paket-c-unternehmen.csv`, `../cac40-paket-c-hinweise.md` (je 100 Datenzeilen + Kopfzeile)
- Vorlage: `~/workspace/aktien-hub-recherche/einbau/BOSS.DE.json` · Mapping: `einbau-vorbereitung.md` §3

## 0. Ergebnis in Kürze

| Kennzahl | Wert |
|---|---|
| CSV-Zeilen (Tabelle 1 + Tabelle 3) | 200 (je 100) |
| Portalspiegel-Zeilen je Tabelle | 33 (66 Zeilen gesamt, Host-Befund; die Hinweise nennen für T3 32 — s. §3.1) |
| Sonstige Fremdablagen je Tabelle | 35 (T1) / 32 (T3) — laut Paket-Hinweisen, s. §3.1 |
| Unternehmensquellen je Tabelle | 32 (T1) / 36 (T3) — laut Paket-Hinweisen, s. §3.1 |
| CSV-Punkte (gefüllt, gemappt) | 1.909 |
| davon in Firmendateien übernommen (CSV) | 1.274 |
| davon wegen Portalspiegel weggelassen | 635 |
| ESEF-Punkte zusätzlich übernommen | 187 |
| **Punkte in den 10 Firmendateien gesamt** | **1.461** |
| Verifikation (`verify_paket_c.py`) | **0 Fehler, 0 Warnungen** |

**Zwei Firmendateien sind faktisch leer bzw. fast leer:**

- **Thales (`HO.PA.json`) enthält keine einzige Datenreihe** (`k: {}`, nur Meta). Alle 10 Zeilen je Tabelle stammen aus Portalspiegeln (companiesmarketcap 7, Quartr 2, Quartr/Reflexivity 1) und fallen unter die Portalsperre. Die Unternehmensseite war per Bot-Schutz (Incapsula) blockiert; die Fünfjahres-Kennzahlen auf thalesgroup.com dienten nur der Kontrolle.
- **Crédit Agricole (`ACA.PA.json`) enthält nur 5 Reihen / 27 Punkte, ausschließlich aus ESEF übernommen** (Bilanzsumme, Verbindlichkeiten, Steuern, Zinsaufwand, Abschreibungen 2025). Alle CSV-Punkte fallen wegen Portalspiegeln weg (companiesmarketcap 7, Quartr 2, Morningstar 1 je Tabelle).

Alle 10 Dateien sind neu angelegt — im Repo gab es vorher keine einzige Firmendatei im deutschen Import-Format für französische Firmen (`data/de/firma/`: 103 Dateien, 0 × `*.PA.json`; `_index.json`: 60 Einträge, 0 × `.PA`).

## 1. Bestandsaufnahme je Firma

### 1.1 Übersicht

| Firma | Datei | ISIN | Währung | Sitz | ESEF-Eintrag | boerse.de (a) | boerse-de (b) | firma-ansicht | SEC |
|---|---|---|---|---|---|---|---|---|---|
| STMicroelectronics | STMPA.PA.json | NL0000226223 | USD | NL | nein | ja (2019–2025) | ja, stichprobenweise geprüft | nein | **nein** (trotz 20-F) |
| ArcelorMittal | **MT.AS.json** | LU1598757687 | USD | LU | nein | ja (2019–2025) | ja, stichprobenweise geprüft | ja (ESEF, gj 2024-12-31) | **nein** (trotz 20-F) |
| Thales | HO.PA.json | FR0000121329 | EUR | FR | nein | ja (2019–2025) | nicht geprüft | ja (ESEF, gj 2025-12-31) | nein |
| Michelin | ML.PA.json | FR001400AJ45 | EUR | FR | ja (gj 2025-12-31) | ja (2019–2025) | nicht geprüft | ja (ESEF, gj 2025-12-31) | nein |
| Veolia | VIE.PA.json | FR0000124141 | EUR | FR | ja (gj 2024-12-31) | ja (2019–2025) | nicht geprüft | nein | nein |
| Capgemini | CAP.PA.json | FR0000125338 | EUR | FR | ja (gj 2024-12-31) | nein | nein | ja (ESEF, gj 2024-12-31) | nein |
| Dassault Systèmes | DSY.PA.json | FR0014003TT8 | EUR | FR | nein | ja (2019–2025) | nicht geprüft | ja (ESEF, gj 2025-12-31) | nein |
| Crédit Agricole | ACA.PA.json | FR0000045072 | EUR | FR | ja (gj 2025-12-31) | ja (2019–2025) | nicht geprüft | ja (ESEF, gj 2025-12-31) | nein |
| Euronext | ENX.PA.json | NL0006294274 | EUR | NL | nein | nein | nein | nein | nein |
| Pernod Ricard | RI.PA.json | FR0000120693 | EUR | FR | ja (gj 2025-06-30) | nein | nein | nein | nein |

Anmerkungen:

- **(a) `data/fr/boerse-de-reihen.json`** (Stand 2026-11-12, Jahre 2019–2025, Quelle boerse.de, laut Datei „nicht gegen Geschäftsberichte geprüft", Währung EUR bzw. USD bei STM/MT): Kennzahlen umsatz, ebt, jahresueberschuss, dividendenausschuettung, eigenkapital, eps, dividende_je_aktie, aktien_mio, eigenkapitalrendite_pct. Von Paket C enthalten: STMPA.PA, MT.AS, ML.PA, VIE.PA, DSY.PA, ACA.PA, HO.PA. Nicht enthalten: CAP.PA, ENX.PA, RI.PA.
- **(b) `data/boerse-de/fundamentals.json`** (Stand 2026-11-16, quelle „boerse.de Fundamentalanalyse"): dieselben boerse.de-Reihen, ins SEC/ESEF-Format umgewandelt (`tools/bd_fundamentals.py`), ergänzt um Cashflow- und Bilanzreihen 2021–2025 aus Jahresabschlüssen. Stichprobenweise geprüft für MT.AS und STMPA.PA (beide enthalten; Werte der Kernreihen identisch zu (a)). **Auffälligkeit: (b) führt MT.AS mit `land: "NL"` und STMPA.PA mit `land: "FR"`** — beides weicht von der Unternehmenstabelle (Sitz Luxemburg bzw. Niederlande) und von `data/firma-ansicht/MT.AS.json` (`land: "LU"`) ab. Die Firmendateien verwenden LU bzw. NL nach Unternehmenstabelle/Aufgabe.
- **(c) `data/esef/fundamentals.json`** (Stand 2026-12-09, 114 Emittenten, quelle „ESEF"): Einträge für ML.PA (gj 2025-12-31), VIE.PA (gj 2024-12-31), CAP.PA (gj 2024-12-31), ACA.PA (gj 2025-12-31), RI.PA (gj 2025-06-30). **Kein Eintrag** für STMPA.PA, MT.AS/MT.PA, HO.PA, DSY.PA, ENX.PA (Suche nach Firmenname, Ticker und ISIN jeweils leer; `browser.find` durchsucht das gesamte Dokument, leere Treffer sind echte Abwesenheiten).
- **(d) `data/firma-ansicht/<TICKER>.json`** (Format `{sec, kz, ceo, hist}`, `sec.quelle` „ESEF"): vorhanden für MT.AS.json (7.350 Byte, gj 2024-12-31, USD, ISIN LU1598757687, land LU), HO.PA.json (6.789 Byte, gj 2025-12-31), ML.PA.json (6.532 Byte, gj 2025-12-31, sektor „Consumer Cyclical"), CAP.PA.json (4.695 Byte, gj 2024-12-31, sektor „Technology"), DSY.PA.json (6.868 Byte, gj 2025-12-31), ACA.PA.json (5.781 Byte, gj 2025-12-31, sektor „Financial Services"). **Nicht vorhanden:** STMPA.PA, VIE.PA, ENX.PA, RI.PA, MT.PA. Diese Dateien wurden nicht angefasst (anderes System, `tools/build_firma_ansicht.py`).
- **SEC (`data/sec/fundamentals.json`, Stand 2026-12-09, quelle „SEC EDGAR companyfacts (XBRL), US-Behördendaten"):** STMicroelectronics und ArcelorMittal sind **beide nicht enthalten**, obwohl beide 20-F bei der SEC einreichen (Suche nach „STMicroelectronics" und „ArcelorMittal" leer; „STM"-Treffer waren False Positives, z. B. in „INVESTMENTS"). Das ist ein Bestandsdefizit des SEC-Fundamentals, kein Fehler der Paket-C-Dateien.
- **Reihenfolge der Reihen:** aufsteigend nach Datum (BOSS-Konvention). Hinweis: Die Paket-A-Datei `AIR.PA.json` ist absteigend sortiert; Paket C folgt BOSS.

### 1.2 Dateiname ArcelorMittal: `MT.AS.json` (nicht `MT.PA.json`)

Begründung:

1. boerse.de führt die Firma unter dem Schlüssel `MT.AS` — in (a) und in (b).
2. `data/firma-ansicht/MT.AS.json` existiert; ein `MT.PA.json` existiert dort nicht (exakte Suche nach `"name":"MT.PA.json"` leer).
3. Primärnotierung ist Amsterdam (Euronext Amsterdam); das CSV-Kürzel „MT" ist der Euronext-Paris-Ticker.
4. Der Laufzeit-Lader (`firmaNachladen`, s. §7) lädt `data/de/firma/<TICKER>.json` unter dem Schlüssel, unter dem die Firma in secLoad steht — für MT ist das `MT.AS` (boerse.de-Quelle). Ein `MT.PA.json` würde dort nicht gefunden.

Das Staging (`cac40-paket-c.json`) behält das CSV-Kürzel „MT" unverändert; nur der Dateiname lautet `MT.AS.json`.

## 2. Vergleich CSV gegen vorhandene Repo-Werte

### 2.1 Definitionsunterschiede (bestätigt)

| Repo-Reihe | Definition im Repo | CSV-Definition | Folge |
|---|---|---|---|
| ESEF `gewinn` | Konzernergebnis **gesamt** inkl. Minderheiten | Aktionärs-Anteil | **nie übernehmen** (s. §4) |
| ESEF `eigenkapital` | Gesamteigenkapital inkl. Minderheiten | Eigenkapital der Aktionäre | **nie übernehmen** |
| ESEF `eps_verw` / `aktien_verw` | verwässert / verwässerter gewichteter Durchschnitt | unverwässert / Umlauf | **nie übernehmen** |
| ESEF `dividende_je_aktie_ber` / `eps_ber` | nachgerechnete Reihen | ausgewiesene Werte | **nie übernehmen** |
| ESEF `dividenden_gezahlt` | im Kalenderjahr gezahlt (Cash) | Ausschüttung des Geschäftsjahrs | **nie übernehmen** (andere Abgrenzung) |
| ESEF `schulden_lang` | nur langfristige Finanzschulden | Finanzschulden gesamt ohne Leasing | **nie übernehmen** |
| boerse.de `jahresueberschuss` / `eigenkapital` | Aktionärs-Anteil (stimmt mit CSV überein) | Aktionärs-Anteil | nur Vergleich, **keine Übernahme** (Drittquelle, „nicht gegen Geschäftsberichte geprüft") |
| boerse.de `eps` | verwässert | unverwässert | weicht systematisch ab, CSV gewinnt |
| boerse.de `aktien_mio` | ausgegebene Aktien | umlaufende Aktien (ohne eigene Aktien) | weicht systematisch ab, CSV gewinnt |

### 2.2 Systematischer Vergleich boerse.de (a) gegen CSV (2019–2025, 7 Firmen)

**296 vergleichbare Punkte, 206 gleich, 90 abweichend.** In jedem Abweichungsfall gewinnt der CSV-Wert (Geschäftsbericht). Die Abweichungen sind systematisch, keine Zufallsfehler:

| Muster | Punkte | Beispiele |
|---|---|---|
| EPS: boerse.de verwässert / andere Ergebnisbasis | 38 | STM 2019: 1,13 vs. CSV 1,15; MT 2021: 15,22 vs. 13,53 (boerse.de = Konzernergebnis / ausgegebene Aktien); ACA 2019–2025: 1,68/0,92/1,88/1,80/2,10/2,34/2,34 vs. CSV 1,482/0,804/1,836/1,681/1,943/2,109/2,18 (CSV-EPS = NIGS minus AT1-Kupons, boerse.de ohne AT1-Abzug, bis −12 %) |
| Aktien: boerse.de ausgegebene vs. CSV umlaufende Aktien | 29 | STM 2025: 911,28 vs. 888,77 Mio.; DSY 2025: 1.341,81 vs. 1.320,69 Mio.; MT 2025: 775,0 vs. 761,13 Mio. |
| Dividende: boerse.de vor Split vs. CSV nach Split | 9 von 11 | ML 2019–2021: 2,00/2,30/4,50 vs. CSV post-split (4:1, 16.06.2022) 0,50/0,575/1,125; DSY 2019–2020: 0,70/0,56 vs. CSV post-split (5:1, 07.07.2021) 0,14/0,112 |
| Dividende/Ausschüttung: vorgeschlagen vs. tatsächlich gezahlt | 11 | MT 2019: boerse.de 0,30 / 332 Mio. vs. CSV 0,00 / 0,00 (Dividende wegen COVID ausgesetzt); Thales 2019: boerse.de 2,65 / 564 Mio. vs. CSV 0,60 / 127,65 Mio. (Schlussdividende 2,05 vorgeschlagen, dann wegen COVID gestrichen, nur Zwischendividende 0,60 gezahlt); Veolia 2019: boerse.de 1,00 vs. CSV 0,50 (Schlussdividende gestrichen); STM 2019/2020/2023: 0,24/0,17/0,24 vs. CSV 0,168/0,24/0,36 (andere Abgrenzung Geschäftsjahr vs. Kalenderjahr-Zahlung) |
| Ausschüttung: kleine Zeit-/Rundungsdifferenzen | 9 | MT 2020/2021/2022/2025: 324/346/354/457 vs. CSV 312/369/454/332; Thales 2021: 545 vs. 539,95; DSY 2021: 227 vs. 223,5 |
| Umsatz STM: IFRS vs. 20-F (US-GAAP) | 3 | 2020: 10.181 vs. CSV 10.219; 2024: 13.217 vs. 13.269; 2025: 11.754 vs. 11.800 (Mio. USD) |

**boerse.de-Werte wurden in keinem Fall übernommen** (unverifizierte Drittquelle). Die 206 übereinstimmenden Punkte bestätigen die CSV-Werte zusätzlich.

### 2.3 ESEF gegen CSV (nur Firmen mit ESEF-Eintrag)

Die ESEF-Werte wurden Punkt für Punkt gegen die CSV-Werte geprüft (Toleranz: Geld max. 2,0 Mio. / 0,3 %, je Aktie 0,02). Ergebnis: Die definitionsgleichen ESEF-Reihen stimmen mit den CSV-Werten überein oder die CSV-Felder sind leer — mit den in §4.3 aufgeführten 14 Ablehnungen. Beispiele für definitionsbedingte Nicht-Übernahme:

- **ACA Eigenkapital:** ESEF 2021 = 75.818 vs. CSV Aktionäre 68.217; 2022 = 75.775 vs. 64.633 (ESEF = gesamt inkl. Minderheiten). 2019/2020/2023–2025 zufällig gleich.
- **ACA Gewinn 2022:** ESEF 6.185 vs. CSV Original 5.437 (ESEF = gesamt; CSV = Aktionäre, Original vor IFRS-17-Restatement; restated 5.306).
- **ML Eigenkapital/Gewinn:** ESEF fast identisch zu CSV (Minderheiten praktisch null: EK 2019 13.229 vs. 13.226, 2020 12.631 vs. 12.633, 2021 14.971 vs. 14.974; Gewinn 2019–2021 identisch) — trotzdem nicht übernommen, s. offener Punkt O5.
- **DSY Gewinn/Eigenkapital:** ESEF = CSV in allen vergleichbaren Jahren (Gewinn 2019 615, 2020 491, 2021 773,7) — trotzdem nicht übernommen, s. offener Punkt O5.

## 3. Quellenbilanz und weggelassene Portal-Punkte

### 3.1 Quellen je Firma — zwei Zählungen (Hinweise vs. Host-Befund)

**Klassifikation der Paket-Hinweise** (Paketübersicht, `cac40-paket-c-hinweise.md` Zeile 10): „Fremdablagen je Tabelle: STMicroelectronics 10/10 (SEC-20-F), ArcelorMittal 10/10 (SEC-20-F/6-K), Thales 10/10 (davon 9 Portalspiegel companiesmarketcap/Quartr, 1 sonstige Fremdablage), Michelin 10/10 (davon 3 Portalspiegel Quartr, 2 S3-Spiegel, 5 URD-Ablagen über cloudimg-Proxy des eigenen Azure-Blobs), Veolia 0/0, Capgemini 3/2 (cld.bz-/Scribd-Spiegel), Dassault Systèmes 10/10 (davon 8 Portalspiegel companiesmarketcap/Vanslingerlandt, 2 AMF/DILA), Crédit Agricole 10/10 (Portalspiegel companiesmarketcap/Quartr/Morningstar), Euronext 0/0, Pernod Ricard 3/1 (davon 1 Serbia-Spiegel, 2 AMF/DILA). Gesamt je Tabelle: T1: 32 Unternehmensquellen, 35 sonstige Fremdablagen, 33 Portalspiegel; T3: 36 Unternehmensquellen, 32 sonstige Fremdablagen, 32 Portalspiegel."

**Host-Befund (Grundlage für den Bau):** Die Quelle-Spalten sind in T1 und T3 host-identisch. Nach Host ergibt sich:

| Firma | Primärquelle (Host) | Portalspiegel-Zeilen | Amtliche/sonstige Fremdablage |
|---|---|---|---|
| STMicroelectronics | 10 × SEC EDGAR (20-F) | 0 | 10 × SEC (amtlich, übernehmbar) |
| ArcelorMittal | 10 × SEC EDGAR (20-F/6-K) | 0 | 10 × SEC (amtlich, übernehmbar) |
| Thales | 0 | **10** (companiesmarketcap 7, Quartr 2, Reflexivity/Quartr 1) | 0 |
| Michelin | 5 × eigener Azure-Blob via cloudimg-Proxy | **5** (S3-Spiegel 2, Quartr 3) | 5 × eigener Blob via Proxy (übernommen) |
| Veolia | 10 × veolia.com (2021: www.veolia.ro, Konzern-Domain) | 0 | 0 |
| Capgemini | 10 × capgemini.com (einzelne Felder Spiegel, s. §3.2) | 0 Zeilen, **9 Feld-Punkte** | 0 |
| Dassault Systèmes | 2 × AMF/DILA (2016, 2017) | **8** (companiesmarketcap 7, vanslingerlandt-Spiegel 1) | 2 × AMF/DILA (amtlich, übernehmbar) |
| Crédit Agricole | 0 | **10** (companiesmarketcap 7, Quartr 2, Morningstar 1) | 0 |
| Euronext | 10 × euronext.com | 0 | 0 |
| Pernod Ricard | 10 × pernod-ricard.com (T1 zusätzlich AMF/DILA-Zweit-URL bei FY18 und FY24) | 0 | 1 × Serbien-Spiegel (FY19, übernommen, Akzeptanz offen) |
| **Summe je Tabelle** | | **33** | |

**Abweichungen zwischen den beiden Zählungen (festgehalten, nicht still entschieden):**

- **Thales 2025 (Reflexivity-Store, `storage.googleapis.com/reflexivity-documents-prod/quartr/`):** Die Hinweise zählen die Zeile als „sonstige Fremdablage" (daher Thales 9 Portal + 1 sonstige, und die Klammer in der Aufgabe: „Thales 9"). Hier wird sie als Portalspiegel eingestuft (Quartr-Dokumentenstore) — in beiden Fällen weggelassen; die Datei ist leer.
- **Capgemini cld.bz/Scribd:** Die Hinweise zählen die betroffenen Zeilen als „Fremdablagen" (T1: 3, T3: 2) und nennen 0 Portalquellen. Die Aufgabe listet Scribd und cld.bz ausdrücklich als Portalspiegel — deshalb fielen die 9 betroffenen Feld-Punkte weg (§3.2).
- **Michelin cloudimg:** Die Hinweis-Übersicht zählt die 5 Azure-Blob-Zeilen als Fremdablagen, der Michelin-Abschnitt derselben Hinweise als Unternehmensquellen („eigener Azure-Blob des Unternehmens, abgerufen über den cloudimg-Proxy"). Inhalt ist der eigene Blob des Unternehmens → übernommen.
- **SEC EDGAR / AMF/DILA** (STM 10, MT 10, DSY 2, RI 2 in T1): amtliche Fremdablagen, nach der Aufgabe ausdrücklich übernehmbar.
- **Zählfehler in den Hinweisen:** Die Hinweis-Übersicht nennt für T3 nur 32 Portalspiegel (Host-Befund: 33 — Thales 10 + ML 5 + DSY 8 + ACA 10); die DSY-Sektion sagt „9 von 10 Zeilen über Portalspiegel", 2018–2025 sind aber 8 Jahre. Außerdem weicht die Hinweis-Gesamtzahl von ihrer eigenen Firmenaufstellung ab (T1: sonstige + Portal = 68 vs. 66 aus der Aufstellung; T3: 64 vs. 63). Für den Bau zählt der Host-Befund (33 Portal-Zeilen je Tabelle, 66 gesamt).

### 3.2 Weggelassene Portal-Punkte (635 Punkte, 66 Zeilen)

| Firma | Weggelassene Punkte (T1 + T3) | Davon T1 | Davon T3 | Folge in der Firmendatei |
|---|---|---|---|---|
| Thales | **230** | 130 | 100 | Datei leer (keine Reihen) |
| Dassault Systèmes | **174** (176 Portal-Punkte minus 2 behaltene Dividenden, s. unten) | 104 − 2 | 72 | nur 2016–2017 vollständig + ESEF-Ergänzungen 2019–2025 |
| Crédit Agricole | **130** | 70 | 60 | nur 5 ESEF-Reihen (27 Punkte) |
| Michelin | **92** | 55 | 37 | 2018 und 2021–2024 lückenhaft (ESEF füllt 46 Punkte) |
| Capgemini | **9** (Feld-Ebene) | 3 | 6 | Eigenkapital 2016/2022/2023 + Bilanzsumme/Umlaufvermögen/kurzfr. Verbindlichkeiten 2022/2023 leer |
| STMicroelectronics, ArcelorMittal, Veolia, Euronext, Pernod Ricard | 0 | 0 | 0 | vollständig aus CSV |
| **Summe** | **635** | | | |

Einzelheiten:

- **Thales (230 Punkte):** Alle 10 Zeilen je Tabelle sind Portalspiegel. Gehalten wurde nichts. Dividende 2019 = 0,60 EUR (nur Zwischendividende; Schlussdividende 2,05 vorgeschlagen, wegen COVID gestrichen) ist damit ebenfalls nicht in der Datei. EBIT = „Income from operations" + Ergebnisanteil assoziierter Unternehmen; bereinigtes EBIT = Adjusted EBIT. Kein EBITDA/FFO im CSV.
- **Dassault Systèmes (174 Punkte):** Portal-Zeilen 2018–2024 (companiesmarketcap) und 2025 (vanslingerlandt-Spiegel). **Ausnahme (punktgenau, aus den Hinweisen):** Die Dividendenmitteilungen für GJ 2016, 2018 und 2025 sind AMF/DILA-Einreichungen — deshalb bleiben `dividende_je_aktie` 2018 (0,13) und 2025 (0,27) in der Datei (2016 ist ohnehin vollständig aus AMF/DILA). Split 5:1 am 07.07.2021; alle EPS-/Dividenden-/Aktienwerte post-split, Originale vor Split in den Zeilenhinweisen (EPS 2016–2020: 1,76/2,04/2,20/2,37/1,90; Dividende 0,53/0,58/0,65/0,70/0,56). Scrip-Dividenden-Option GJ 2016/2017. Kein EBITDA/FFO; Bruttogewinn berechnet (Umsatz − Kosten Software/Services).
- **Crédit Agricole (130 Punkte):** Alle 10 Zeilen je Tabelle sind Portalspiegel. Bank: Umsatz/EBIT/Capex/FCF leer; nur Bilanzsumme/Verbindlichkeiten/Abschreibungen/Zinsen/Steuern (aus ESEF, s. §4). Dividende 2019 (0,70 vorgeschlagen) wegen EZB-Empfehlung nicht gezahlt; Nachholung 0,30/0,20/0,20 in den Dividenden 2020–2022. IFRS-17-Restatement 2022: Originale in der Zeile (Umsatz 23.801, NIGS 5.437, EPS 1,681, Bilanzsumme 2.167.621, EK Aktionäre 64.633) vs. restated (22.491 / 5.306 / 1,637 / 2.138.086 / 66.519). EPS = NIGS minus AT1-Kupons, daher EPS × Aktien systematisch daneben (bis −12,9 %).
- **Michelin (92 Punkte):** Portal-Zeilen 2018 (S3-Spiegel `buildd.s3.amazonaws.com`), 2021 (S3-Spiegel), 2022–2024 (Quartr). Split 4:1 am 16.06.2022; EPS/Dividende/Aktien post-split, Originale in den Zeilenhinweisen. 2018 und 2022 nur aus Fünfjahres-Übersichten; Konzernergebnis_Aktionäre 2018/2022 leer (nur Konzernergebnis gesamt); viele Bilanzfelder 2018/2022 leer.
- **Capgemini (9 Punkte, Feld-Ebene):** Nur die Felder fallen weg, die in den Hinweisen ausdrücklich dem Spiegel zugeordnet sind; alle übrigen Punkte derselben Zeilen stammen aus Unternehmens-Pressemitteilungen und bleiben: T1 2016 Eigenkapital 7.272 (cld.bz-Spiegel; Nettoverschuldung ebenfalls Spiegel, hat aber keinen Repo-Schlüssel), T1 2022 + 2023 Eigenkapital 9.727 / 10.454 (Scribd-Spiegel), T3 2022 + 2023 Bilanzsumme, Umlaufvermögen, kurzfr. Verbindlichkeiten (Scribd-Spiegel). Viele Felder 2016–2022 leer (OCF, Capex, Finanzschulden, Leasing, liquide Mittel, Eigenkapital 2017–2021, Aktien 2016–2023, Bilanzsumme etc. 2016–2021, Abschreibungen, Zinsen, Steuern, Bruttogewinn meist). CSV-OCF/Capex sind 2016–2022 leer (Barchart-Werte wurden nicht in die CSV übernommen). Kein EBITDA/FFO.

**Einstufungen (Entscheidungen, im Bericht festgehalten, nicht still angewendet):**

- S3-Spiegel (`buildd.s3.amazonaws.com`, Michelin) und Quartrs Reflexivity-Store (`storage.googleapis.com/reflexivity-documents-prod/quartr/`, Thales 2025) zählen als Portalspiegel → weggelassen.
- Pernods Serbien-Spiegel (`pernod-ricard-serbia.com`, Konzern-Tochter-Domain mit dem offiziellen URD, GJ 2018/19) zählt **nicht** als Portalspiegel → übernommen, aber als sonstige Fremdablage gekennzeichnet, Akzeptanz offen (offener Punkt O3).
- AMF/DILA, SEC EDGAR, Euronext, HKMA sind amtliche Fremdablagen und dürfen übernommen werden.

### 3.3 Was im Staging bleibt

`cac40-paket-c.json` enthält **alle** 200 CSV-Zeilen inkl. Quelle und Hinweis je Zeile — auch die 635 weggelassenen Portal-Punkte. Nichts geht verloren; die Nachbeschaffung offizieller Zahlen (s. offener Punkt O1) kann auf dieser Grundlage erfolgen.

## 4. ESEF-Übernahmen (187 Punkte) und Ablehnungen (14)

Regel: Ein ESEF-Punkt wird nur übernommen, wenn (a) definitionsgleich, (b) Wert gleich dem CSV-Wert (Toleranz Geld max. 2,0 Mio. / 0,3 %, je Aktie 0,02) **oder** das CSV-Feld leer ist, und (c) die ESEF-Reihe keine offensichtlichen Fehler zeigt. `belege` je Reihe: „ESEF" bzw. gemischt „Muse CAC 40 Paket C (Finanzdaten, Bilanz/GuV); ESEF". Niemals übernommen: `gewinn`, `eigenkapital`, `eps_verw`, `aktien_verw`, `dividenden_gezahlt`, `schulden_lang`, `_ber`-Reihen, Bank-OCF/liquide Mittel.

### 4.1 Übernommen je Firma

| Firma | ESEF-Punkte | Reihen |
|---|---|---|
| Michelin | 46 | Dividende 2022–2024 (1,25 / 1,35 / 1,38); Umsatz, operatives Ergebnis, operativer CF, liquide Mittel, Steuern, Bruttogewinn, Aktienrückkauf je 2021–2024 (4); Capex 2021/2023/2024 (3); Bilanzsumme, Umlaufvermögen, Vorräte, kurzfr. Verbindlichkeiten je 2022–2024 (3) |
| Veolia | 27 | operativer CF, liquide Mittel, Bilanzsumme je 2019–2021 (3); Umlaufvermögen, Vorräte je 2019–2023 (5); kurzfr. Verbindlichkeiten 2019–2021 (3); Steuern 2019–2024 (6) |
| Capgemini | 14 | operativer CF 2020–2022 (1.661 / 2.581 / 2.517 — stimmen mit den in den Hinweisen genannten Barchart-Portalwerten überein, stammen aber aus offiziellem XBRL); Steuern 2020–2024 (400 / 526 / 710 / 626 / 681); Bilanzsumme, Umlaufvermögen, kurzfr. Verbindlichkeiten je 2022–2023 (2) |
| Dassault Systèmes (aus firma-ansicht, ESEF) | 73 | Umsatz 2019–2025 (7); operatives Ergebnis, operativer CF, Capex, liquide Mittel, Bilanzsumme, Umlaufvermögen, kurzfr. Verbindlichkeiten, Steuern je 2020–2025 (6); Bruttogewinn, Zinsaufwand je 2021–2025 (5); Abschreibungen 2021–2022 (2); Aktienrückkauf 2020–2025 (6) |
| Crédit Agricole | 27 | Bilanzsumme, Verbindlichkeiten, Steuern, Zinsaufwand je 2019–2025 (6 bzw. 7); Abschreibungen nur 2025 (1.343 = CSV) |
| **Summe** | **187** | |

Nicht übernommen (kein ESEF-Eintrag bzw. keine definitionsgleichen Punkte): STMicroelectronics, ArcelorMittal, Euronext (kein ESEF-Eintrag); Thales (firma-ansicht-ESEF unzuverlässig, s. §4.2); Pernod Ricard (CSV vollständig; ESEF-Zinsaufwand ist GuV-Finanzaufwand, CSV nutzt Note 3.2 — andere Definition).

### 4.2 Abgelehnte ESEF-Kandidaten (14 Punkte)

| Firma | Abgelehnt | Grund |
|---|---|---|
| Michelin | Capex 2022 | ESEF 2.041 vs. CSV 2.141 (Differenz 100 Mio.) |
| Michelin | Bilanzsumme, Umlaufvermögen, Vorräte, kurzfr. Verbindlichkeiten 2021 | ESEF jeweils exakt 157 niedriger als CSV-Originale (34.544 / 14.924 / 5.115 / 8.858 vs. 34.701 / 15.081 / 5.272 / 9.015) — Restatement-Differenz |
| Dassault Systèmes | Abschreibungen 2023/2024/2025 | ESEF 569,5 / 561,0 / 540,7 vs. CSV 575,0 / 575,2 / 552,7 |
| Crédit Agricole | Bilanzsumme 2022, Verbindlichkeiten 2022 | ESEF restated (2.138.086 / 2.062.606) vs. CSV Original (2.167.621 / 2.094.141) — IFRS 17 |
| Crédit Agricole | Abschreibungen 2021–2024 | ESEF 1.161 / 1.115 / 1.180 / 1.271 vs. CSV 1.172 / 1.175 / 1.151 / 1.245 |

### 4.3 Fehler in den ESEF-Quellen (nicht übernommen)

- **Capgemini `aktien_verw` 2022 = 176.019.736.000.000** (offensichtlicher Datenfehler; auch in `data/firma-ansicht/CAP.PA.json` so enthalten). Reihe nicht übernommen.
- **Crédit Agricole `dividende` 2022 und 2023 = 105,0** (offensichtlicher Datenfehler; auch in firma-ansicht so enthalten). Reihe nicht übernommen.
- **Dassault Systèmes `dividende` in firma-ansicht ist verschoben/gemischt:** 2023–2025 sind die Vorjahreswerte (0,21 / 0,23 / 0,26 statt 0,23 / 0,26 / 0,27), 2020 ist post-split 0,112, 2019 vor Split 0,70. Reihe nicht übernommen (nur die AMF-belegten 0,13 für 2018 und 0,27 für 2025 aus dem CSV stehen in der Datei).
- **Thales firma-ansicht unzuverlässig:** Umsatz 2020 = 15.371 vs. berichtet 16.989 (CSV 16.988,9, boerse.de 16.989); operativer CF 2020 = 1.155,4 vs. CSV 1.345,6; dividenden_gezahlt 2020 = 85,1 vs. boerse.de 375. **Keine einzige Thales-Übernahme aus firma-ansicht/ESEF.**
- **Capgemini Capex / liquide Mittel / Aktienrückkauf nicht übernommen:** Capex ESEF brutto vs. CSV netto nach Abgängen (2021: 266 vs. 262, 2022: 290 vs. 283); liquide Mittel CSV inkl. Cash-Management-Vermögen (2024: 3.057 vs. ESEF 2.789); Aktienrückkauf anderer Umfang (2021: 197 vs. 200, 2022: 826 vs. 811, 2023: 876 vs. 883, 2024: 989 vs. 972).
- **Dassault Systèmes liquide Mittel 2019 nicht übernommen:** ESEF reine Zahlungsmittel 1.944,9 vs. CSV Zahlungsmittel + kurzfristige Anlagen 1.945,6 (andere Definition).
- **Michelin Dividende 2019–2021 nicht übernommen:** ESEF 2,0 / 2,3 / 4,5 sind Werte vor dem 4:1-Split; CSV post-split 0,50 / 0,575 / 1,125. (Dividende 2021 fehlt deshalb in der Datei — s. offener Punkt O6.)

## 5. Währung

**Nicht umgerechnet.** STMicroelectronics und ArcelorMittal berichten in USD; alle Werte stehen in USD, `w = "USD"`.

| Firma | Währung | Besonderheit |
|---|---|---|
| STMicroelectronics | USD | `std: "US-GAAP"` (20-F). Die IFRS-Abschlüsse weichen ab (Bruttogewinn 2025 IFRS 3.454 vs. US-GAAP 3.999 Mio. USD). Auch boerse.de-Umsatz weicht ab (s. §2.2: IFRS vs. 20-F). |
| ArcelorMittal | USD | `std: "IFRS"`. Reverse Split 1:3 am 22.05.2017 (EPS 2016 = 1,87 post-split; Aktien 2016 = 1.019,496143 Mio. post-split). EBITDA 2017 nicht belegt (Feld leer). 2025 Calvert-Gewinn: GuV 1.858 vs. Prüferbericht 1.736, Differenz 122 ungeklärt. |
| Alle anderen 8 Firmen | EUR | — |

## 6. Abgedeckte Jahre je Firma

Reihen = Anzahl der Reihen in `k`; Punkte = Summe der Reihenpunkte. Alle Reihen aufsteigend nach Datum.

| Firma | Reihen | Punkte | davon ESEF | Weggelassen (Portal) | Abdeckung |
|---|---|---|---|---|---|
| STMicroelectronics | 23 | 230 | 0 | 0 | alle Reihen 2016–2025 vollständig |
| ArcelorMittal | 24 | 239 | 0 | 0 | alle Reihen 2016–2025; nur EBITDA 2017 leer (nicht belegt) |
| Thales | 0 | 0 | 0 | 230 | **keine Datenreihe** |
| Michelin | 24 | 166 | 46 | 92 | Umsatz/EBIT/OCF/liquide Mittel/Steuern/Bruttogewinn/Rückkäufe 2016–2025 außer 2018; Gewinn/EK/Finanzschulden/Ausschüttung/Aktien/EPS/Verbindlichkeiten/Abschreibungen/Zinsen/EBITDA nur 2016, 2017, 2019, 2020, 2025; Dividende 2016, 2017, 2019, 2020, 2022–2025 (2021 fehlt); Bilanzsumme/Umlauf/Vorräte/kurzfr. 2016, 2017, 2019, 2020, 2022–2025; Capex außer 2018 und 2022 |
| Veolia | 19 | 121 | 27 | 0 | Umsatz/Gewinn/EPS/Dividende/EBITDA 2016–2025; operatives Ergebnis 2018–2025; operativer CF, liquide Mittel, Bilanzsumme, Umlauf, Vorräte, kurzfr. Verbindlichkeiten, Steuern 2019–2025 (Steuern nur bis 2024); Capex 2018, 2023–2025; Finanzschulden 2022–2025; Eigenkapital, Verbindlichkeiten, Ausschüttung nur 2024–2025 bzw. 2023–2024; Aktien nur 2023. **CSV-Lücken:** Steuern/Abschreibungen/Zinsen/Bruttogewinn in T3 alle Jahre leer; viele Felder 2016–2021 leer. Hybrid-Kupons verzerren EPS × Aktien; Eigenkapital Aktionäre 2025 sinkt um 2.060 trotz Gewinn 1.217 (mögliche Hybrid-Tilgung, ungeprüft); Ausschüttung GJ 2025 nicht belegt. |
| Capgemini | 19 | 113 | 14 | 9 | Umsatz/EBIT/Gewinn/EPS/Dividende 2016–2025; operativer CF 2020–2025; Capex 2023–2025; liquide Mittel/Finanzschulden 2021–2025; Eigenkapital nur 2024–2025; Aktien nur 2024–2025; Bilanzsumme/Umlauf/kurzfr./Verbindlichkeiten 2022–2025; Steuern 2020–2024; Bruttogewinn nur 2019 und 2023; Aktienrückkauf außer 2019/2020; Ausschüttung 2016–2024 |
| Dassault Systèmes | 22 | 119 | 73 | 174 | Umsatz 2016–2025 außer 2018; Dividende nur 2016, 2017, 2018, 2025; Gewinn/EK/Finanzschulden/Ausschüttung/Aktien/EPS/Verbindlichkeiten/Zinsertrag nur 2016–2017; operatives Ergebnis/OCF/Capex/liquide Mittel/Bilanzsumme/Umlauf/kurzfr./Steuern/Rückkäufe 2016–2025 außer 2018/2019; Bruttogewinn/Zinsaufwand 2016–2017 + 2021–2025; Abschreibungen 2016, 2017, 2021, 2022 |
| Crédit Agricole | 5 | 27 | 27 | 130 | Bilanzsumme/Verbindlichkeiten 2019–2025 außer 2022; Zinsaufwand/Steuern 2019–2025; Abschreibungen nur 2025 |
| Euronext | 23 | 216 | 0 | 0 | alle Reihen 2016–2025; Zinsertrag nur 2023–2025; EBITDA (ausgewiesen) 2019–2025, EBITDA (bereinigt) 2020–2025. EPS 2020 Original 4,53 (URD 2021 restated 4,14 — Original übernommen). EBITDA-Definition wechselte (URD 2021 vs. URD 2022); Werte je Jahr wie berichtet. Dividenden 2016–2025: 1,42 / 1,73 / 1,54 / 1,59 / 1,47 / 1,93 / 2,22 / 2,48 / 2,90 / 3,18. |
| Pernod Ricard | 23 | 230 | 0 | 0 | alle Reihen 2016–2025 vollständig (Geschäftsjahr 01.07.–30.06., Reihen-Datum jeweils 30.06.). FY18 = GJ 2017/18, FY19 = GJ 2018/19. FY23: eigene Aktien Note 6.1 vs. AMF-Zählung widersprüchlich (AMF-Zählung verwendet). FY25: HV-Mitteilung verdruckt Record Date „25. November 2026" statt 2025. Zinsaufwand/Zinsertrag nach Note 3.2 (Zinsen auf Nettoverschuldung), nicht GuV-Finanzaufwand — daher weicht ESEF-Zinsaufwand ab. |

**EBITDA vorhanden:** ArcelorMittal (2016, 2018–2025), Michelin (2016, 2017, 2019, 2020, 2025), Veolia (alle 10 Jahre), Euronext (ausgewiesen 2019–2025, bereinigt 2020–2025). **Kein FFO** in Paket C. **Keine Sonderdividende** in Paket C.

**Felder ohne Repo-Gegenstück** (entfallen in den Firmendateien, bleiben im Staging): EBIT_bereinigt, beide FCF-Felder, Leasing, Nettoverschuldung, Sonderdividende (in `dividende_je_aktie` hineingerechnet — in Paket C gegenstandslos), Ex-/Zahltag, Quelle/Hinweis je Zeile. `aktien_verw`/`eps_verw` sind wie bei den bisherigen Importen mit den **unverwässerten** CSV-Werten gefüllt (bekannter Definitionsbruch, offen). `schulden_lang` = Finanzschulden ohne Leasing.

**Meta je Firmendatei** (wie BOSS und wie die Paket-A/B-Dateien): `quelle`/`belege` = „Muse CAC 40 Paket C (Finanzdaten, Bilanz/GuV)", `abgerufen` = „2026-12-10", `human_review` = „pending", `sektor` leer, `url` = Firmenwebseite aus der Unternehmenstabelle (mit `https://` ergänzt, wo nackt), `land` FR bzw. NL (STMicroelectronics, Euronext) bzw. LU (ArcelorMittal), `gj` = letzter Bilanzstichtag. `belege` je Reihe: Paket-String, wenn alle Punkte CSV; „ESEF", wenn alle ESEF; gemischter String bei Mischung.

## 7. Laufzeit-Hinweis (ESEF/SEC-Schatten) — offener Punkt für den Entscheider

`assets/firma-ansicht.js`, verifiziert: `secLoad()` mergt SEC, dann ESEF (nur Firmen, die nicht in SEC sind), dann boerse.de (füllt nur fehlende Reihen/Jahre), dann Asien, dann SEC-Vorab. `firmaNachladen()` lädt `data/{de,esef,asien,americas}/firma/<TICKER>.json` **nur**, wenn die Firma in secLoad fehlt oder ihre `quelle` mit „boerse.de" beginnt — bei ESEF/SEC-Quelle kehrt sie sofort zurück, die `data/de/firma/`-Datei wird dann **zur Laufzeit nicht geladen**.

Folge für Paket C:

| Firma | secLoad-Quelle | `data/de/firma/`-Datei wird zur Laufzeit … |
|---|---|---|
| STMicroelectronics | boerse.de (STMPA.PA in (a)/(b)) | **geladen** (quelle beginnt mit „boerse.de") |
| ArcelorMittal | boerse.de (MT.AS in (a)/(b)) | **geladen** |
| Thales | boerse.de (HO.PA in (a)) | geladen — aber die Datei ist leer |
| Michelin | **ESEF** | **nicht geladen (Schatten)** |
| Veolia | **ESEF** | **nicht geladen (Schatten)** |
| Capgemini | **ESEF** | **nicht geladen (Schatten)** |
| Dassault Systèmes | boerse.de (DSY.PA in (a)) | **geladen** |
| Crédit Agricole | **ESEF** | **nicht geladen (Schatten)** |
| Euronext | fehlt in SEC/ESEF/boerse.de | **geladen** |
| Pernod Ricard | **ESEF** | **nicht geladen (Schatten)** |

**5 von 10 Dateien (ML, VIE, CAP, ACA, RI) sind zur Laufzeit im Schatten** — ihre Inhalte (CSV-Werte aus Geschäftsberichten + ESEF-Ergänzungen) würden auf den Firmenseiten nicht angezeigt, solange die ESEF-Quelle Vorrang hat. Die Dateien sind trotzdem korrekt gebaut und dokumentiert; die Entscheidung, ob und wie der Schatten aufgelöst wird (z. B. Lader-Logik, Quellen-Priorität), liegt beim Entscheider und wurde hier nicht „gelöst".

## 8. Offene Punkte (für Der)

1. **Portalspiegel-Nachbeschaffung (635 Punkte, 66 Zeilen):** Thales (230 Punkte, Datei leer), Crédit Agricole (130 Punkte, nur 27 ESEF-Punkte), Dassault Systèmes (174 Punkte), Michelin (92 Punkte), Capgemini (9 Feld-Punkte). Entscheidung ausstehend: Portalspiegel akzeptieren oder offizielle Zahlen nachbeschaffen (vgl. Der-Entscheidung vom 2026-12-10: am Ende noch einmal offiziell beschaffen). Bis dahin bleiben HO.PA.json leer und ACA.PA.json dünn.
2. **Thales-Bot-Schutz:** thalesgroup.com war per Incapsula blockiert; die Geschäftsberichte konnten nicht direkt gelesen werden. Nachbeschaffung braucht einen anderen Zugang (z. B. AMF/DILA-Einreichungen).
3. **Pernod Ricard FY19 (Serbien-Spiegel):** `pernod-ricard-serbia.com` hostet den offiziellen URD — übernommen, aber als sonstige Fremdablage gekennzeichnet. Akzeptanz offen.
4. **Laufzeit-Schatten (§7):** 5 von 10 Dateien werden zur Laufzeit nicht nachgeladen (ESEF-Quelle hat Vorrang). Entscheidung über Lader-Logik/Quellen-Priorität offen.
5. **ESEF `gewinn`/`eigenkapital` trotz fast identischer Werte nicht übernommen:** Bei Michelin (Minderheiten praktisch null: Gewinn 2019–2021 identisch, EK-Differenz 2–3 Mio.) und Dassault Systèmes (Gewinn 2019–2021 identisch mit CSV) wären je 8 bzw. 14 Punkte nachholbar, wenn die Regel für solche Fälle gelockert wird. Bei Crédit Agricole ist die Regel dagegen belegt richtig (EK 2021/2022 und Gewinn 2022 weichen deutlich ab). Keine stillen Ausnahmen — Entscheidung offen.
6. **Michelin Dividende 2021 fehlt:** ESEF-Wert 4,50 ist vor Split; CSV post-split 1,125 fiel wegen Quartr-Quelle weg. Offizieller Wert aus dem Geschäftsbericht 2021 nachbeschaffen oder Feld leer lassen.
7. **ArcelorMittal Dateiname `MT.AS.json`:** begründet in §1.2. Falls der Entscheider `MT.PA.json` will, müssen Datei und Staging umbenannt werden.
8. **USD-Firmen (STM, MT):** Werte in USD, keine Umrechnung. Entscheidung, wie USD-Zeilen importiert/dargestellt werden, offen (gleiche Frage wie bei TotalEnergies in Paket A).
9. **boerse.de (b) nicht vollständig geprüft:** (b) wurde nur für MT.AS und STMPA.PA stichprobenweise geöffnet (Kernreihen = (a)); die übrigen Paket-C-Firmen in (b) wurden nicht einzeln verifiziert. (b) spiegelt (a) + CF/Bilanz 2021–2025; für den Einbau ist (b) nicht verwendet worden.
10. **Definitionsbrüche (aus den deutschen Paketen übernommen, weiterhin offen):** `aktien_verw`/`eps_verw` mit unverwässerten CSV-Werten gefüllt; Mapping-Lücken (EBIT_bereinigt, FCF, Leasing, Nettoverschuldung, Ex-/Zahltag, Quelle/Hinweis je Zeile) ohne Repo-Gegenstück; `dividenden_gezahlt` = Ausschüttung des Geschäftsjahrs (ESEF dagegen = im Kalenderjahr gezahlt).

## 9. Verifikation

`verify_paket_c.py` (2026-12-10), **0 Fehler, 0 Warnungen**:

- Alle 10 Firmendateien + Staging sind gültiges JSON.
- Staging = CSV-Zeilen exakt (200 Zeilen, alle Felder inkl. Quelle/Hinweis).
- 1.461 erwartete Punkte (1.274 CSV + 187 ESEF) — alle in den Dateien gefunden, alle Werte stimmen.
- Jeder Punkt in den Dateien ist auf CSV oder ESEF rückführbar; `belege` je Reihe konsistent mit den Punktquellen.
- Alle Reihen aufsteigend nach Datum; Meta je Datei geprüft (ISIN, Währung, Land, `gj`, `human_review: pending`, `abgerufen: 2026-12-10`).
- 20 Stichproben bestanden, u. a.: STM Umsatz 2016 = 6.973.000.000 (USD); MT EPS 2016 = 1,87, Aktien 2016 = 1.019.496.143, EBITDA 2017 fehlt; HO-Datei leer; ML Dividende 2021 fehlt, 2022 = 1,25, Capex 2022 fehlt; CAP Eigenkapital 2016 fehlt, 2024 = 11.775.000.000, Steuern 2024 = 681.000.000; DSY Dividende 2019 fehlt, 2025 = 0,27, Umsatz 2019 = 4.018.000.000 (ESEF); ACA Bilanzsumme 2022 fehlt, 2025 = 2.374.307.000.000, Abschreibungen 2025 = 1.343.000.000; VIE Steuern 2025 fehlt; ENX EBITDA (bereinigt) 2021 = 771.027.000; RI alle Reihen-Daten 30.06.

**Nicht angefasst:** `data/firma-ansicht/*.json`, `_index.json`, `firmen-slugs.json`, boerse.de-/ESEF-Dateien, alle Paket-A/B-Dateien, alle deutschen Dateien.

## 10. Dateien (lokal, Arbeitsverzeichnis `~/workspace/aktien-hub-recherche/cac40/einbau/`)

- `data/de/firma/STMPA.PA.json` — 23 Reihen, 230 Punkte, 0 ESEF, 0 weggelassen
- `data/de/firma/MT.AS.json` — 24 Reihen, 239 Punkte, 0 ESEF, 0 weggelassen
- `data/de/firma/HO.PA.json` — 0 Reihen, 0 Punkte (nur Meta), 230 weggelassen
- `data/de/firma/ML.PA.json` — 24 Reihen, 166 Punkte, 46 ESEF, 92 weggelassen
- `data/de/firma/VIE.PA.json` — 19 Reihen, 121 Punkte, 27 ESEF, 0 weggelassen
- `data/de/firma/CAP.PA.json` — 19 Reihen, 113 Punkte, 14 ESEF, 9 weggelassen
- `data/de/firma/DSY.PA.json` — 22 Reihen, 119 Punkte, 73 ESEF, 174 weggelassen
- `data/de/firma/ACA.PA.json` — 5 Reihen, 27 Punkte, 27 ESEF, 130 weggelassen
- `data/de/firma/ENX.PA.json` — 23 Reihen, 216 Punkte, 0 ESEF, 0 weggelassen
- `data/de/firma/RI.PA.json` — 23 Reihen, 230 Punkte, 0 ESEF, 0 weggelassen
- `cac40-paket-c.json` — Staging, 10 Firmen, 200 Zeilen
- `cac40-paket-c-bericht.md` — dieser Bericht
- `build_paket_c.py` — Build-Skript (mit ESEF-Adoptionslogik und -Ablehnungen)
- `verify_paket_c.py` — Verifikations-Skript
- `build_paket_c.log` — Entscheidungsprotokoll des Builds
