# CAC 40 – Paket A: Einbau-Bericht (lokale Dateien, kein Repo-Schreibzugriff)

Stand: 2026-12-10. 10 Firmen, je 10 + 10 Zeilen (2016–2025, Bilanzstichtag 31.12.),
200 CSV-Zeilen, 0 Portalquellen, 12 Fremdablagen-Zeilen je Tabelle, repariert: nichts.
Lokale Dateien unter `aktien-hub-recherche/cac40/einbau/`:
`data/de/firma/<TICKER>.PA.json` (10 Firmendateien, 2.110 Reihenpunkte),
`cac40-paket-a.json` (Staging: 10 Firmen, 200 Zeilen, identisch mit den CSVs),
dieser Bericht. Es wurde nichts ins GitHub-Repo geschrieben.

Hinweis zur Ablage: Im selben Verzeichnis liegen parallel die Paket-B-Dateien
eines nebenläufigen Einbaus (`cac40-paket-b.json`, `BN.PA.json`, `DG.PA.json`,
`EL.PA.json`, `ENGI.PA.json`, `GLE.PA.json`, `LR.PA.json`, `ORA.PA.json`,
`PUB.PA.json`, `RMS.PA.json`, `SGO.PA.json`). Sie wurden von mir nicht angefasst
und nicht geprüft.

## 1. Bestandsaufnahme (verifiziert, Stand main, Commit 400e4eb5)

Keine Firmendatei im deutschen Import-Format für französische Firmen existiert
(`data/de/firma/` hat 103 Dateien, keine `*.PA.json`; `_index.json` 60 Einträge,
0 `.PA`-Einträge). Französische Werte gibt es an drei anderen Stellen:

| Firma | ESEF (c) `data/esef/fundamentals.json` | boerse.de (a) `data/fr/boerse-de-reihen.json` | boerse.de (b) `data/boerse-de/fundamentals.json` | firma-ansicht `data/firma-ansicht/<T>.PA.json` |
|---|---|---|---|---|
| TotalEnergies TTE.PA | nein (kein Eintrag) | ja, 2019–2025, USD | ja (gleiche Reihen, SEC/ESEF-Format) | ja, sec.quelle „boerse.de, Cashflow und Bilanz: Jahresabschlüsse", gj 2025, w USD, k 2019–2025 (Umsatz/Gewinn/EPS/Dividende/Aktien/EK aus boerse.de, CF/Bilanz 2021–2025 aus Jahresabschlüssen) |
| Schneider SU.PA | ja, gj 2025, k 2018–2025 | ja, 2019–2025 | ja | ja, sec.quelle „ESEF", gj 2025, k = ESEF-Werte |
| Air Liquide AI.PA | ja, gj **2024**, k 2019–2024 | ja, 2019–2025 | ja | ja, sec.quelle „ESEF", gj 2024, k bis 2025 (2025er-Punkte aus boerse.de ergänzt, z. B. Umsatz 2025 26.940) |
| Airbus AIR.PA | ja, gj 2025, k 2019–2025 | nein | nein | ja, sec.quelle „ESEF", gj 2025, k 2019–2025 |
| Sanofi SAN.PA | ja, gj 2025, k 2017–2025 (kein Umsatz-Schlüssel) | nein | nein | **nein (404)** |
| L'Oréal OR.PA | ja, gj 2025, k 2018–2025 | ja, 2019–2025 | ja | ja, sec.quelle „ESEF", gj 2025, k 2018–2025 |
| LVMH MC.PA | ja, gj **2024**, k 2017–2024 | ja, 2019–2025 | ja | ja, sec.quelle „ESEF", gj 2024, k bis 2025 (2025er-Punkte aus boerse.de ergänzt, z. B. Umsatz 2025 80.807, Eigenkapital 2025 67.472) |
| BNP Paribas BNP.PA | ja, gj 2025, k 2019–2025 | ja, 2019–2025 | ja | ja, sec.quelle „ESEF", gj 2025, k 2019–2025 |
| Safran SAF.PA | ja, gj 2025, k 2019–2025 | ja, 2019–2025 | ja | ja, sec.quelle „ESEF", gj 2025, k 2019–2025 |
| AXA CS.PA | ja, gj 2025, k 2019–2025 | ja, 2019–2025 | ja | ja, sec.quelle „ESEF", gj 2025, k 2019–2025 |

(b) wurde stichprobenweise geprüft (MC.PA, TTE.PA): gleiche boerse.de-Reihen wie (a)
im SEC/ESEF-Format, ergänzt um einzelne CF-/Bilanz-Reihen aus Jahresabschlüssen
(2021–2025, teils nur ein Jahr). Siehe dazu Abschnitt 3.5.

## 2. Vergleich CSV gegen Repo-Werte (Schritt 1)

Verglichen wurden alle abbildbaren CSV-Felder gegen ESEF (c) und boerse.de (a),
Toleranz Geldwerte max. 2 Mio. bzw. 0,3 %, je-Aktie-Werte 0,02. Ergebnis:
**382 Abweichungszeilen** (332 Finanzdaten ohne Dividende, 29 Dividende,
21 Bilanz/GuV). Die allermeisten sind systematische Definitionsunterschiede,
keine echten Widersprüche. **In jedem Abweichungsfall wurde der CSV-Wert
(Geschäftsbericht) übernommen.** Die vollständige Abweichungsliste liegt als
Arbeitsdatei bei (`/tmp/repo-check/vergleich.txt`, 382 Zeilen, nicht Teil der
Auslieferung).

### 2.1 Systematische Definitionsunterschiede (CSV gewinnt)

- **ESEF `gewinn` / `eigenkapital` = Konzernergebnis / Gesamteigenkapital inkl.
  Minderheiten, CSV = Aktionärs-Anteil.** Beispiele: LVMH 2019 Gewinn ESEF 7.783
  vs. CSV 7.171 (+8,5 %), Eigenkapital 2019 ESEF 38.365 vs. CSV 36.586 (+4,9 %),
  2017/2018 Eigenkapital ESEF 33.928 / 38.365 vs. CSV 28.852 / 32.293 (+17,6 % /
  +18,8 %); Schneider Eigenkapital ESEF bis +15,1 % über CSV; Safran +3,3 bis
  +4,4 %; Air Liquide +2,4 bis +3,5 %; Sanofi nur +0,4 bis +0,5 %; L'Oréal
  praktisch gleich (2019: 29.426 vs. 29.419, 7 Mio. Rundung – kaum Minderheiten).
  boerse.de `jahresueberschuss` / `eigenkapital` sind dagegen Aktionärs-Werte
  und stimmen mit der CSV überein (LVMH 2019: 7.171 / 36.586).
- **ESEF `schulden_lang` = nur langfristige Finanzschulden, CSV
  `Finanzschulden_ohne_Leasing` = kurz + lang.** ESEF liegt systematisch darunter:
  LVMH −39 bis −49 %, Schneider −13 bis −30 %, L'Oréal 2019–2021 −99 %
  (ESEF 9,6 / 8,5 / 10,7 vs. CSV 850,8 / 864,9 / 4.630,1), Air Liquide −17 bis
  −24 %, Sanofi −11 bis −26 %. ESEF-`schulden_lang` ist mit der CSV-Definition
  nicht vergleichbar und wurde nirgends übernommen.
- **ESEF `dividenden_gezahlt` = bar im Jahr gezahlte Dividende (KFR-Zeile),
  CSV `Ausschüttung_gesamt` = für das Geschäftsjahr beschlossene Dividende.**
  Systematischer Ein-Jahres-Versatz, teils verstärkt durch Sonderdividenden:
  Airbus 2023 CSV 2.215 vs. ESEF 1.421 (−35,8 %), Safran 2022 CSV 563,788 vs.
  ESEF 213 (−62,2 %), LVMH 2019 CSV 2.417 vs. ESEF 3.552 (+47,0 % – ESEF zahlt
  2019 die ursprünglich beschlossene, später gekürzte Dividende).
- **ESEF `eps_verw` / `aktien_verw` = verwässerter gewichteter Durchschnitt,
  CSV = unverwässert / Jahresendstand.** Meist < 1,5 % Unterschied (z. B. L'Oréal
  −0,3 bis −0,6 %, Sanofi −0,4 bis −0,6 %, Schneider −1,1 %). Ausnahmen:
  Air Liquide EPS +9,8 bis +20,9 % und Aktien 2021/2023 +10,0 / +10,1 %
  (Gratisaktien-Basis 2025 in der CSV vs. historische Basis in ESEF/boerse.de);
  BNP Paribas Aktien ESEF +5,9 bis +11,6 % über CSV (2023: 1.279,138 vs.
  1.146,531 – ESEF-Wert offenkundig abweichend, boerse.de 1.147,45 bestätigt die
  CSV); TotalEnergies EPS/Aktien boerse.de vs. CSV +0,6 bis +6,7 %
  (unterschiedliche Aktienbasis: gewichtet vs. Jahresendstand ohne eigene Aktien).
- **ESEF/boerse.de `dividende_je_aktie` ist teils zahlungsjahr- statt
  geschäftsjahrbezogen und kennt keine Sonderdividenden.** Beispiele:
  Sanofi ESEF 2019 3,07 = Dividende des GJ 2018, CSV 2019 3,15; AXA ESEF
  2022–2025 jeweils eine Stufe zu niedrig (2022: 1,54 statt 1,70); Schneider
  boerse.de 2019 2,25 statt CSV 2,55 (FY-2018-Dividende); Safran boerse.de 2019
  1,70 statt CSV 0,00 (Dividende 2019 wegen COVID zurückgezogen);
  L'Oréal boerse.de 2019 4,25 statt CSV 3,85 (ursprünglicher Vorschlag statt
  gekürzter Zahlung); LVMH boerse.de 2019 6,80 statt CSV 4,80 (Vorschlag statt
  Kürzung), 2022 7,00 statt CSV 12,00 und 2023 7,50 statt CSV 13,00
  (boerse.de führt nur die Schlussdividende, Zwischendividende fehlt);
  Airbus ESEF 2023 1,80 statt CSV 2,80 (Sonderdividende 1,00 fehlt);
  TotalEnergies boerse.de 2022 2,81 statt CSV 3,81 (Sonderdividende 1,00 fehlt).
- **ESEF `operatives_ergebnis` = „Profit from recurring operations"
  (= CSV `EBIT_bereinigt`), nicht CSV-EBIT („Operating profit").**
  2020–2022 fallen beide bei LVMH zusammen (keine Abweichung); ab 2023 weichen
  sie ab: LVMH 2023 (b) 22.781 vs. CSV-EBIT 22.560 (CSV-EBIT_bereinigt 22.802),
  2024 19.578 vs. 18.907 (EBIT_bereinigt 19.571), 2025 17.668 vs. 17.099
  (EBIT_bereinigt 17.755). Bei Sanofi weicht ESEF-EBIT 2023 um −11,6 % ab
  (6.960 vs. CSV 7.875, Opella-Restatement) und 2022 um −4,6 %.
- **Restatement-Basis:** ESEF führt IFRS-17/9-restatierte Werte, die CSV führt
  Originalwerte (Hinweis in der Zeile). AXA 2022: ESEF Gewinn 5.061 / Bilanzsumme
  638.357 vs. CSV 6.675 / 696.697 (IFRS 4); BNP 2022: ESEF Gewinn 9.848 vs. CSV
  10.196; AXA Eigenkapital 2021 ESEF 51.885 vs. boerse.de/CSV 71.135.
- **Airbus 2020 Ertragsteuern:** CSV −39 (Steuerertrag als negativer Aufwand)
  vs. ESEF +39 (Vorzeichenkonvention). CSV-Konvention beibehalten.
- **Sanofi Bruttogewinn 2022/2023:** CSV 31.694 / 32.208 vs. ESEF 28.679 /
  28.990 (−9,5 % / −10,0 %, Opella-Darstellung). CSV gewinnt.
- **Safran Capex (ESEF):** ESEF führt 1 / 47 / 1 / 7 / 179 / 172 / 214
  (2019–2025) gegen CSV 1.162 / 793 / 756 / 879 / 1.325 / 1.544 / 1.800
  (−86 bis −100 %) – falsches XBRL-Tag in ESEF. Ebenso Schneider-Capex ESEF
  −30 bis −41 % unter CSV. ESEF-Capex für SU/SAF ist unbrauchbar.
- **Übrige Bilanz/GuV-Werte stimmen überein** (Bilanzsumme, Umlaufvermögen,
  Vorräte, kurzfristige Verbindlichkeiten, Verbindlichkeiten gesamt, Steuern,
  Bruttogewinn – außer den genannten Fällen – keine Abweichung über Toleranz).

### 2.2 Eindeutige Datenfehler in den Repo-Quellen (CSV gewinnt)

- ESEF Schneider `dividende_je_aktie` 2022 = **290,0** (statt 3,15).
- ESEF Safran `eps_verw` 2023 = **−8,07** (statt +8,24; boerse.de 8,06 richtig).
- ESEF Airbus `dividenden_gezahlt` 2021 = **0,0** (statt 1.181 – Dividende für
  GJ 2020 wurde 2021 gezahlt).
- ESEF Safran `capex` wie oben (falsches Tag); ESEF Schneider `capex` −30 bis
  −41 % (nur Teilposition).
- ESEF BNP `aktien_verw` 2020–2025 um +5,9 bis +11,6 % über CSV und boerse.de
  (2020: 1.330,885 vs. 1.248,097 / 1.249,8).
- boerse.de LVMH `dividende_je_aktie` 2022/2023 nur Schlussdividende (7,00 /
  7,50 statt 12,00 / 13,00); boerse.de Schneider `dividende_je_aktie` 2019
  zahlungsjahrbezogen (2,25 statt 2,55).

### 2.3 Repo-Punkte ohne CSV-Gegenstück – nichts übernommen

Es gibt **keine** Repo-Jahre, die die CSV nicht hat (CSV deckt 2016–2025 für alle
10 Firmen ab; ESEF/boerse.de beginnen frühestens 2017). Die 15
Adoptions-Kandidaten aus dem Vergleich wurden alle **nicht** übernommen:

- **BNP Paribas EBIT 2020–2025 (ESEF `operatives_ergebnis` 7.879 / 11.325 /
  12.563 / 11.236 / 15.437 / 16.296) und AXA EBIT 2019–2025 (ESEF 5.624 /
  4.872 / 9.196 / 7.384 / 8.797 / 10.412 / 10.368):** nicht übernommen.
  Banken-/Versicherer-Sonderregel wie im deutschen Import (pbb, ProCredit):
  `umsatz` / `operatives_ergebnis` / `capex` entfallen in der Firmendatei.
  Der ESEF-Wert ist zudem ein Brutto-Betriebsergebnis, kein EBIT-Äquivalent.
- **Airbus Ausschüttung 2025 (ESEF 2.372):** nicht übernommen. ESEF-Wert ist
  die 2025 bar gezahlte Dividende für GJ 2024 (3,00 × 791,06 Mio.), die CSV
  führt dagegen die für GJ 2025 beschlossene Ausschüttung – die ist leer
  (KFR 2026 fehlt, rechnerisch ca. 2.519, steht im CSV-Hinweis). Übernahme
  wäre ein Definitionsbruch (gezahlt statt beschlossen).
- **LVMH Aktien 2019 (boerse.de 505,43 Mio.):** nicht übernommen. Einziger
  Repo-Punkt in einer CSV-Lücke, aber Quelle ist boerse.de (Drittquelle,
  „nicht gegen Geschäftsberichte geprüft"); ESEF hat für MC keinen
  2019er-Aktienwert. Die Lücke 2016–2019 in `aktien_verw` bleibt.

Damit ist keine vorhandene Historie in die Firmendateien übernommen worden;
alle 2.110 Punkte stammen aus den Paket-A-CSVs (Ausnahme: Airbus 2023,
Abschnitt 4). Die `belege`-Einträge lauten daher überall
„Muse CAC 40 Paket A (Finanzdaten, Bilanz/GuV)"; kein Eintrag mit Quelle
„ESEF".

### 2.4 (b)-Extras (Stichprobe MC.PA, TTE.PA)

(b) ergänzt gegenüber (a) einzelne CF-/Bilanz-Reihen aus Jahresabschlüssen.
Stichprobe LVMH 2025: OCF 18.874, liquide Mittel 8.794, Bruttogewinn 53.528,
Steuern 5.476 und Capex 4.567 stimmen mit der CSV überein. Abweichend:
`operatives_ergebnis` 17.668 (CSV-EBIT 17.099, s. 2.1 – recurring statt
operating profit), Zinsaufwand 1.151 (CSV 598), Abschreibungen 6.088
(CSV 4.858), Rückkäufe 1.640 (CSV 1.617). Auch hier gewinnt die CSV.

## 3. Fremdablagen (12 Zeilen je Tabelle, übernommen)

Amtliche Fremdablagen sind offizielle Quellen und wurden übernommen
(SEC EDGAR, AMF/DILA, Euronext, HKMA). Die Akzeptanz von UAB- und
Lobbyregister-Ablagen sowie des CloudFront-Spiegels ist weiterhin offen
(s. Offene Punkte). **Portalspiegel: 0 Zeilen** in allen drei Tabellen.

| Firma | Fremdablage-Zeilen (je Tabelle) |
|---|---|
| TotalEnergies | 2018, 2019, 2020 – SEC-6-K (`sec.gov`) |
| Schneider Electric | 2019 – CloudFront-Spiegel (`d306pr3pise04h.cloudfront.net`, URD 2019; Werte zusätzlich als Vergleichsspalte im URD 2020 bestätigt); 2025 – Euronext-Ablage (`live.euronext.com`) |
| Air Liquide | 2018, 2019, 2022, 2023 – AMF/DILA (`echanges.dila.gouv.fr`) |
| Airbus | 2025 – Bundestag-Lobbyregister |
| LVMH | 2018 – AMF/DILA (`echanges.dila.gouv.fr`) |
| BNP Paribas | 2020 – UAB-Fremdablage (`ddd.uab.cat`); 2022 – HKMA-Ablage (`vpr.hkma.gov.hk`); 2023, 2024 – Bundestag-Lobbyregister |
| AXA | 2016, 2017 – UAB-Fremdablage (`ddd.uab.cat`) |
| Sanofi, L'Oréal, Safran | keine Fremdablagen |

## 4. Weggelassene Punkte

- **Portal-Punkte: 0.** Paket A enthält keine einzige Portalquelle
  (companiesmarketcap, Quartr, Morningstar u. ä.); nichts musste wegen der
  Portalsperre entfallen.
- **Airbus 2023: 18 Punkte weggelassen.** Der Geschäftsbericht 2023 war nur als
  Spiegelkopie auffindbar; Headline-Werte sind per Airbus-Pressemitteilung
  bestätigt. In die Firmendatei übernommen wurden nur Umsatz 65.446,
  EBIT 4.603, Ergebnis 3.789, EPS 4,80 und Dividende 2,80 (1,80 + 1,00 Sonder).
  Weggelassen: operativer Cashflow 6.255, Capex 3.051, Finanzschulden 11.974,
  Leasing 1.617, liquide Mittel 16.469, Eigenkapital 17.695, Aktien 787,422,
  Rückkäufe 334, Ausschüttung 2.215, Bilanzsumme 118.871, Umlaufvermögen 63.948,
  Vorräte 33.741, kurzfristige Verbindlichkeiten 53.676, Verbindlichkeiten
  gesamt 101.141, Abschreibungen 2.242, Zinsaufwand 753, Zinsertrag 728,
  Ertragsteuern 1.156, Bruttogewinn 10.044. Alle 18 Punkte stehen weiterhin im
  Staging (`cac40-paket-a.json`).

## 5. Währung

**TotalEnergies berichtet in USD – keine Umrechnung.** Die Datei `TTE.PA.json`
führt `w: "USD"`, alle Beträge sind USD (Dividende je Aktie in EUR, wie
berichtet). Stichprobe: Umsatz 2025 201.196.000.000 USD. Alle anderen neun
Firmen EUR. Die USD-Entscheidung liegt bei Der (s. Offene Punkte).

## 6. Firmendateien je Firma

Alle Dateien: `data/de/firma/<TICKER>.PA.json`, `land` FR (Airbus NL),
`sektor` leer, `gj` 2025-12-31, `std` IFRS,
`quelle` „Muse CAC 40 Paket A (Finanzdaten, Bilanz/GuV)",
`abgerufen` 2026-12-10, `human_review` „pending",
`url` = Firmenwebseite aus der Unternehmenstabelle.
Mapping wie deutscher Import: Mio. × 1.000.000, Aktien Mio. × 1.000.000,
Dividende/EPS unverändert, `aktien_verw`/`eps_verw` mit unverwässerten
CSV-Werten, `schulden_lang` = Finanzschulden ohne Leasing, Sonderdividende in
`dividende_je_aktie` hineingerechnet (TotalEnergies 2022: 2,81 + 1,00 = 3,81;
Airbus 2023: 1,80 + 1,00 = 2,80; Airbus 2024: 2,00 + 1,00 = 3,00).
Kein neues Schlüssel erfunden; EBIT_bereinigt, beide FCF-Felder, Leasing,
Nettoverschuldung, Ex-/Zahltag, Quelle/Hinweis je Zeile entfallen in der
Firmendatei und bleiben im Staging.

| Datei | Reihen | Punkte | Jahre | Besonderheiten |
|---|---|---|---|---|
| TTE.PA.json | 23 | 226 | 2016–2025 | USD; `ebitda_ber` nur 2020–2025 (6); kein ESEF-Eintrag im Repo |
| SU.PA.json | 23 | 230 | 2016–2025 | kein Leasing, keine Sonderdividende; ESEF-Dividende 2022 (290,0) ignoriert |
| AI.PA.json | 23 | 213 | 2016–2025 | EPS/Dividende auf Gratisaktien-Basis 2025, Aktienzahl dagegen Jahresendstand (EPS × Aktien bis −27 % daneben, s. CSV-Hinweis); Zinsaufwand/Zinsertrag nur 2024/2025 (2); kein Bruttogewinn, kein FCF ausgewiesen |
| AIR.PA.json | 23 | 211 | 2016–2025 | 2023 nur 5 Headline-Punkte (s. Abschnitt 4); kein EBITDA; `land` NL; keine boerse.de-Reihen im Repo |
| SAN.PA.json | 23 | 230 | 2016–2025 | kein EBITDA/FFO; keine firma-ansicht-Datei im Repo; ESEF ohne Umsatz-Schlüssel |
| OR.PA.json | 23 | 230 | 2016–2025 | vollständig (alle 10 Jahre, alle Kernfelder); kein EBITDA/FFO |
| MC.PA.json | 23 | 219 | 2016–2025 | `aktien_verw` nur 2020–2025 (6, 2016–2019 leer); Zinsaufwand 6, Zinsertrag 7; kein EBITDA |
| BNP.PA.json | 14 | 140 | 2016–2025 | Bank: kein Umsatz/EBIT/Capex/Finanzschulden/Leasing/liquide Mittel/Nettoverschuldung; operativer Cashflow 2024 −97.376 |
| SAF.PA.json | 24 | 236 | 2016–2025 | `ebitda`/`ebitda_ber` je 8 (2018–2025); kein Bruttogewinn/FFO; ESEF-EPS 2023 (−8,07) und ESEF-Capex ignoriert |
| CS.PA.json | 18 | 175 | 2016–2025 | Versicherer: kein EBIT, kein Leasing, keine Nettoverschuldung; `aktienrueckkauf` 8, `abschreibungen` 7; IFRS-17-Bruch ab 2023 (Originalwerte in der Zeile, Restatement im Hinweis) |

Gesamt: 10 Dateien, 2.110 Reihenpunkte. Alle 10 Firmen sind neu angelegt
(es gab keine `*.PA.json`-Firmendatei im deutschen Import-Format);
nichts wurde überschrieben, nur ergänzt im Sinne von „neu angelegt".
`_index.json` / `firmen-slugs.json` wurden nicht gepflegt (wie beim deutschen
Import). Keine `data/firma-ansicht`-Datei wurde gebaut oder geändert, keine
boerse.de-/ESEF-Datei geändert.

## 7. Laufzeit-Hinweis (ESEF-Schatten – offener Punkt, nicht gelöst)

`assets/firma-ansicht.js` (verifiziert): `secLoad()` mergt SEC, dann ESEF (nur
Firmen, die nicht in SEC sind), dann boerse.de (füllt nur fehlende Reihen/Jahre),
dann Asien, dann SEC-Vorab. `firmaNachladen()` lädt
`data/{de,esef,asien,americas}/firma/<TICKER>.json` **nur**, wenn die Firma in
`secLoad` fehlt oder ihre Quelle mit „boerse.de" beginnt – bei ESEF-/SEC-Quelle
kehrt sie sofort zurück, die `de/firma`-Datei wird dann zur Laufzeit **nicht**
nachgeladen.

Folge für Paket A: 9 von 10 Firmen haben eine firma-ansicht-Datei mit
sec.quelle „ESEF" (alle außer TotalEnergies und Sanofi). Für diese 9 Firmen
würde die neue `data/de/firma/<TICKER>.PA.json` auf der Website nach heutigem
Lader-Stand **nicht** wirksam: angezeigt würden weiterhin die ESEF-Werte
(Gesamtergebnis inkl. Minderheiten, verwässerte EPS/Aktien, Dividende ohne
Sonderdividende bzw. zahlungsjahrbezogen, Airbus 2023 inkl. Spiegelwerten).
Nur TotalEnergies (firma-ansicht-Quelle „boerse.de…") würde nachgeladen –
dort greift der Lader, weil die Quelle mit „boerse.de" beginnt.
Sanofi hat keine firma-ansicht-Datei und würde ebenfalls nachgeladen.
Das ist ein Entscheider-Punkt (Lader anpassen, ESEF-Quelle priorisieren oder
firma-ansicht-Dateien abgleichen) und wurde hier bewusst **nicht** „gelöst".

## 8. Verifikation (Schritt 3, per Skript)

- Alle 10 Firmendateien + Staging sind gültiges JSON.
- Jede Reihe wurde vollständig gegen die Paket-A-CSVs abgeglichen
  (2.110 Punkte geprüft, 0 Fehler): Werte, Daten, Währung, Sonderdividenden-
  Faltung, Airbus-2023-Regel, Meta-Felder, `belege`-Abdeckung.
- Stichproben: TotalEnergies Umsatz 2025 = 201.196.000.000 (USD);
  TotalEnergies Dividende 2022 = 3,81 (2,81 + 1,00 Sonder); LVMH Umsatz 2025 =
  80.807.000.000; LVMH Gewinn 2019 = 7.171.000.000 (Aktionärs-Anteil, nicht
  ESEF-Gesamt 7.783.000.000); Airbus Umsatz 2023 = 65.446.000.000 (nur
  PR-Headline), Dividende 2023 = 2,80, Dividende 2024 = 3,00, operativer
  Cashflow 2023 = leer; Air Liquide EPS 2021 = 4,48 (Gratisaktien-Basis 2025);
  BNP operativer Cashflow 2024 = −97.376.000.000.
- Staging `cac40-paket-a.json`: 10 Firmen, 200 Zeilen, byte-identisch mit den
  CSVs (alle Felder als Strings, inkl. Quelle/Hinweis und aller in der
  Firmendatei weggelassenen Punkte).
- Vergleichs-Arbeitsdateien (nicht Teil der Auslieferung):
  `/tmp/repo-check/compare.py`, `ref.py`, `vergleich.txt` (382 Abweichungen),
  `build.py`, `verify.py`.

## 9. Offene Punkte für Der

1. **TotalEnergies Währung:** USD-Zeilen so übernehmen (gebaut), in EUR
   umrechnen (nach Paketregeln verboten) oder Unternehmen aus dem EUR-System
   herausnehmen?
2. **Fremdablagen akzeptieren?** 12 Zeilen je Tabelle (SEC-6-K, AMF/DILA,
   Euronext, HKMA sind amtlich; UAB-Fremdablagen AXA 2016/2017 und BNP 2020,
   Lobbyregister Airbus 2025 und BNP 2023/2024, CloudFront-Spiegel Schneider
   2019 – Akzeptanz offen). Die Punkte sind in den Firmendateien enthalten;
   bei Ablehnung müssten sie geleert werden.
3. **Air Liquide Aktienbasis:** EPS/Dividende auf Gratisaktien-Basis 2025,
   Aktienzahl Jahresendstand – EPS × Aktien weicht bis 27 % ab. Aktienzahl
   ebenfalls auf 2025er Basis umrechnen?
4. **Laufzeit (ESEF-Schatten):** 9 von 10 Firmen werden wegen sec.quelle
   „ESEF" in den firma-ansicht-Dateien zur Laufzeit nicht aus `de/firma`
   nachgeladen (Abschnitt 7). Lader, ESEF-Priorität oder firma-ansicht-Abgleich
   entscheiden.
5. **Nicht übernommene Repo-Punkte** (Abschnitt 2.3): BNP-/AXA-EBIT aus ESEF,
   Airbus-Ausschüttung 2025 aus ESEF, LVMH-Aktien 2019 aus boerse.de –
   jeweils begründet nicht übernommen; bei anderer Entscheidung nachpflegen.
6. **Airbus 2023:** 18 Punkte wegen Spiegelquelle weggelassen; nur
   PR-Headline-Werte übernommen. Sollen die Spiegelwerte nachbeschafft
   (offizieller Geschäftsbericht) oder dauerhaft leer bleiben?
7. **Portalbelegte Ex-Tage** (Schneider 2020–2022, Airbus 2016/2021/2023/
   2024/2025, BNP Zwischendividende 2025 und Zusatz 2020, Air Liquide
   2016/2021/2023 und Ex-Tage 2022/2024): Ex-/Zahltage haben kein
   Repo-Gegenstück und stehen nur im Staging – keine Aktion nötig, nur zur
   Kenntnis.
