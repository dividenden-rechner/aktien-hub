# Paket 10: Importbericht (MLP, Mutares, PATRIZIA, ProCredit)

80 Zeilen, 4 Firmen, 14 Zeilen mit Fremdablage (7 je Tabelle), 0 Portalquellen, repariert: nichts

Stand: 2026-12-10. Einbau im System der Hugo-Boss-Probe (PR #618). Lokale Dateien unter `aktien-hub-recherche/einbau/` (`MLP.DE.json`, `MUX.DE.json`, `PAT.DE.json`, `PCZ.DE.json`, `paket-10.json`, dieser Bericht). Es wurde nichts ins GitHub-Repo geschrieben. Alle 4 Firmen haben je 10 Zeilen 2016–2025 in Tabelle 1 und Tabelle 3, alle Bilanzstichtage 31.12. (Kalenderjahr).

## MLP SE (MLP, DE0006569908)

- 20 Zeilen (10 Finanzdaten + 10 Bilanz/GuV), 20 Reihen, 194 Reihenpunkte in `MLP.DE.json`.
- Finanzdienstleister. Liquide Mittel = Finanzmittelbestand laut KFR, nicht Bilanz-Zahlungsmittel: 2025 sind das 1.049.547 Mio. EUR (Repo `liquide_mittel` 2025 = 1.049.547.000), während die Bilanz-Zahlungsmittel nur 78.863 Mio. EUR betragen (Umschichtung in die Overnight-Einlagenfazilität 970.699 Mio. EUR). Nettoverschuldung 2025 −987.718 Mio. EUR (Finanzschulden 61.829 minus Liquide 1.049.547) — nur im Staging, kein Repo-Schlüssel.
- Bilanz nach Liquiditätsnähe gegliedert: `umlaufvermoegen` und `kurzfr_verbindl` entfallen in allen 10 Jahren; `bruttogewinn` entfällt in allen 10 Jahren (Gesamtkostenverfahren); `ebitda` und `ebitda_ber` entfallen in allen 10 Jahren (MLP weist kein EBITDA aus).
- `vorraete` nur 7 Punkte (2019–2025); 2016–2018 in der Bilanz nicht ausgewiesen.
- `aktienrueckkauf` nur 7 Punkte (2018, 2019, 2021–2025); 2016/2017 0.000 (kein Erwerb), 2020 Feld leer (Volumen im GB 2021 nicht beziffert).
- EBIT_bereinigt nur 2016 (35.100, operatives EBIT), 2017 (46.700) und 2025 (97.100, ohne Einmaleffekt −9.2 Firmenwertabschreibung) belegt — bleibt nur im Staging (kein Repo-Schlüssel).
- Dividende 2017: 0.16 regulär + 0.04 Sonderdividende = `dividende_je_aktie` 0.20.
- OCF stark vom Bankgeschäft getrieben (2021 +546.350, 2022 −292.452, 2025 nur +10.637) — Schwankung aus Forderungen/Verbindlichkeiten des Bankgeschäfts, kein operatives Warnsignal.
- Konzernergebnis Aktionäre über Gesamtergebnis (negative Minderheiten) 2019, 2020, 2022, 2023.
- Dividende 2025: 0.36 EUR, Ausschüttung 39.318 Mio. EUR (Vorschlagswert aus Q3-2026-Mitteilung, HV 25.06.2026); Zahltag in Tabelle 1 leer gelassen (nicht ausdrücklich belegt).
- Tabelle 2: Nächster Bericht 2027-03-25 (GB 2026), nächste HV 2027-06-24; Dividendenvorschlag für GJ 2026 noch nicht veröffentlicht (Feld leer). Dividendenpolitik: Ausschüttungskorridor 50–70 % des Nettoergebnisses.

## Mutares SE & Co. KGaA (MUX, DE000A2NB650)

- 20 Zeilen, 24 Reihen, 232 Reihenpunkte in `MUX.DE.json` — die meisten Reihen im Paket.
- Beteiligungsgesellschaft. `bruttogewinn` entfällt in allen 10 Jahren (Gesamtkostenverfahren); FFO-Felder in allen 10 Jahren leer (kein FFO-Ausweis).
- Dividenden-Split Basis + Sonder, in `dividende_je_aktie` hineingerechnet: 2017 0.10 + 0.90 = 1.00; 2021 1.00 + 0.50 = 1.50; 2022 1.00 + 0.75 = 1.75; 2023 2.00 + 0.25 = 2.25; 2024/2025 je 2.00 Mindestdividende. Achtung: Die CSV führt 2020 als Dividende 1.50 ohne Split (Sonder 0.00); die Angabe „2020/2021 je 1.00 + 0.50" aus dem Auftrag ist für 2020 in der CSV nicht so aufgeschlüsselt — der Summenwert 1.50 ist davon unberührt.
- `aktienrueckkauf` nur 2 Punkte (2018: 3.000 Mio. EUR, 2020: 2.500 Mio. EUR); sonst 0.000.
- Plausibilitäts-Abweichungen (alle im Hinweis je Zeile begründet, Werte wie in der CSV übernommen): 2021 EPS × Aktien 553.8 gegen Konzernergebnis 449.0 (Kapitalerhöhung, EPS auf gewichtetem Durchschnitt von 16.72 Mio. Aktien); 2025 Ausschüttung 51.236 gegen Dividende × Aktien 42.696 (Kapitalerhöhung April 2026, 25.617.907 dividendenberechtigte Aktien); Ausschüttung übersteigt negatives Konzernergebnis 2022 (−6.700) und 2024 (−406.300) — Dividende aus Bilanzgewinn/Gewinnvortrag der Holding.
- OCF-Restatements: 2019 Original −10.7 (GB 2020: −10.6), 2020 Original −43.0 (GB 2021: −34.4) — Original in der Zeile, Anpassung nur im Hinweis (Staging).
- EBITDA-Spitzen 2021 (566.5), 2023 (756.9), 2025 (675.3) an der Quelle geprüft und bestätigt (Bargain Purchase, Verkaufsgewinne).
- Finanzschulden enge Definition (Anleihen + Bankkredite + Darlehen Dritter + Factoring, ohne handelsnahe Positionen der „Other financial liabilities"); Zusammensetzung je Zeile im Hinweis (Staging).
- Bond-Covenants 2024 nicht eingehalten (bis zur Aufstellung geheilt), 2025 erneute Nichteinhaltung einer Finanzkennzahl (Verzicht auf Prüfung vor 30.06.2026).
- Tabelle 2: Nächster_Bericht und Nächste_HV leer (Finanzkalender 2027 bis 09.12.2026 nicht veröffentlicht); Dividendenvorschlag für GJ 2026 noch nicht veröffentlicht. Dividendenpolitik: Wachstumsorientierte Mindestdividende 2.00 EUR je Aktie.

## PATRIZIA SE (PAT, DE000PAT1AG3)

- 20 Zeilen, 23 Reihen, 226 Reihenpunkte in `PAT.DE.json`.
- Immobilien-Asset-Manager. FFO wird in keinem Jahr 2016–2025 ausgewiesen — alle FFO-Felder leer, keine `ffo_i`/`ffo_je_aktie`/`affo`-Reihe. `bruttogewinn` entfällt in allen 10 Jahren; `ebitda_ber` entfällt in allen 10 Jahren (EBIT_bereinigt wird nicht ausgewiesen).
- GJ 2016: keine Bardividende, sondern Bonusaktien 10:1 (8.395.589 neue Aktien, HV 22.06.2017). `dividende_je_aktie` 2016 = 0.00, EPS 2016 = 2.83 (Original; GB-2017-Vergleichswert 2.57 nach Bonusaktien — keine Umrechnung vorgenommen).
- `aktienrueckkauf` 6 Punkte (2017, 2018, 2020, 2021, 2022, 2023); Widersprüche zwischen EK-Veränderung, Lagebericht und KFR ungeklärt, Werte wie in der Zeile verwendet (s. Hinweise).
- Restatement GJ 2023 (Fehlerkorrektur Whitehelm-Earn-out, GB 2024): Originalwerte in der Zeile (EBIT 5.100, Konzernergebnis −4.055, EPS 0.07), restatierte Werte nur im Hinweis (EBIT −6.866, Konzernergebnis −15.637, EPS −0.07).
- Capex 2025 mit 0.204 Mio. EUR ungewöhnlich niedrig (Vorjahr 18.474) — Wert wie im GB ausgewiesen.
- Ausschüttung je Jahr = im Folgejahr gezahlte Dividende laut KFR; Dividende × Aktien nur Näherung (Abweichung bis ca. 5 %, Aktienzahl am Zahltag weicht von der Jahresendzahl ab).
- Tabelle 2: Nächster Bericht 2027-03-25 (GB 2026), nächste HV 2027-06-02; Dividendenvorschlag für GJ 2026 noch nicht veröffentlicht. Dividendenpolitik: stetig wachsende Dividende, langfristig mehr als 50 % des Konzernergebnisses der Aktionäre. Hinweis (nicht in den CSVs): EQS-Meldung Nov./Dez. 2026 über Investment- und Downlisting-Vereinbarung mit Teilangebot zu 8.20 EUR und Wechsel ins Scale-Segment.

## ProCredit Holding AG (PCZ, DE0006223407)

- 20 Zeilen, 13 Reihen, 130 Reihenpunkte in `PCZ.DE.json` — die wenigsten Reihen im Paket (Bank).
- Bank, Börsengang Dezember 2016. Bankbedingt leer in allen 10 Jahren (keine Repo-Reihen): `umsatz`, `operatives_ergebnis`, `capex`, `liquide_mittel`, `schulden_lang`; in Tabelle 3 `umlaufvermoegen`, `vorraete`, `kurzfr_verbindl`, `bruttogewinn`, `ebitda`, `ebitda_ber`, FFO-Felder. Vorhanden sind nur `gewinn`, `operativer_cf`, `eigenkapital`, `dividenden_gezahlt`, `aktien_verw`, `eps_verw`, `dividende_je_aktie` sowie `bilanzsumme`, `verbindlichkeiten`, `abschreibungen`, `zinsaufwand`, `zinsertrag`, `steuern`. `aktienrueckkauf` entfällt ganz (in allen Jahren 0.000).
- Zinsüberschuss, Provisionsüberschuss, Risikovorsorge, RoE und CET1-Quote stehen je Jahr nur im Hinweis (Staging) — kein Repo-Gegenstück. RoE/CET1: 2025 7.8 % / 13.1 %.
- Dividenden-Sonderlagen: GJ 2019 ursprünglich 0.30 EUR, wegen EZB-Empfehlung (COVID-19) auf 0.18 EUR begrenzt; GJ 2020 zusätzlich 0.35 EUR (außerordentliche HV Q4 2021); beide zusammen 2021 gezahlt (KFR 2021: 31.216 Mio. EUR). Keine Dividende GJ 2021 und GJ 2022 (Ukraine-Krieg). `dividende_je_aktie`: 2019 0.18, 2020 0.35, 2021 0.00, 2022 0.00, 2023 0.64, 2024 0.59, 2025 0.47.
- Aufgegebene Geschäftsbereiche (Lateinamerika/Afrika) 2016–2019: Konzernergebnis und EPS inkl. aufgegebener Bereiche verwendet.
- OCF 2024 (−176.748) und 2025 (−104.129) negativ wegen Bilanzwachstum (Kundenkredite und Einlagen), kein Fehler.
- Plausibilitäts-Abweichung: Ausschüttung GJ 2017 15.903 gegen 0.27 × 53.544 = 14.457 (Dividende auf 58.898.492 Aktien nach Kapitalerhöhung Februar 2018 gezahlt). Offener Widerspruch: KFR 2017 gezahlte Dividenden 21.079 gegen HV-Beschluss für GJ 2016 20.347 (Differenz 0.732, ungeklärt).
- Tabelle 2: Nächster Bericht 2027-03-18 (GB 2026), nächste HV 2027-06-08; Dividendenvorschlag für GJ 2026 noch nicht veröffentlicht. Dividendenpolitik: ein Drittel des Konzernergebnisses als Dividende.

## Eingebaut

- Je Firma eine Datei `data/de/firma/<TICKER>.DE.json` (lokal unter `einbau/`): MLP.DE.json (20 Reihen), MUX.DE.json (24 Reihen), PAT.DE.json (23 Reihen), PCZ.DE.json (13 Reihen). Alle Reihen 2016–2025, Bilanzstichtag jeweils 31.12., Werte aus den Paket-10-CSVs (Mio. EUR × 1.000.000 in EUR, Aktien Mio. × 1.000.000 in Stück, Dividende/EPS in EUR unverändert).
- `paket-10.json` (Staging): `firmen` mit allen 4 Unternehmenstabelle-Zeilen (11 Felder), `zeilen` mit allen 80 Zeilen (40 Finanzdaten + 40 Bilanz/GuV), alle CSV-Felder inkl. Quelle und Hinweis vollständig übernommen, `repariert: []`.
- Meta je Firma: `n` Firmenname wie in CSV, ISIN aus CSV (MLP DE0006569908, MUX DE000A2NB650, PAT DE000PAT1AG3, PCZ DE0006223407), `land` DE, `sektor` "" (wie bei den bisherigen Importen leer), `gj` 2025-12-31, `w` EUR, `std` IFRS, `quelle` und `belege` je Kennzahl „Muse Paket 10 (Finanzdaten, Bilanz/GuV)", `url` Webseite aus Unternehmenstabelle (MLP https://www.mlp-se.de, Mutares https://www.mutares.com, PATRIZIA https://www.patrizia.ag, ProCredit https://www.procredit-holding.com), `abgerufen` 2026-12-10, `human_review` „pending".
- `aktienrueckkauf` nur wo Rückkäufe > 0 (MLP 7 Punkte, Mutares 2, PATRIZIA 6, ProCredit keiner). FFO-Reihen (`ffo_i`, `ffo_je_aktie`, `affo`) bei keiner Firma vorhanden — in keiner CSV-Zeile berichtet.

## Weggelassene Felder (kein Gegenstück in der Firmendatei)

In allen 4 Firmendateien entfallen, bleiben aber in `paket-10.json` und in den Paket-10-CSVs erhalten:

- EBIT_bereinigt (belegt nur: MLP 2016, 2017, 2025; sonst leer in allen Zeilen)
- Freier_Cashflow_berechnet und Freier_Cashflow_ausgewiesen (ausgewiesen in allen 40 Finanzdaten-Zeilen leer — kein Unternehmen nennt einen freien Cashflow; berechnet aus OCF minus Capex jederzeit rechenbar, außer bei ProCredit ohne Capex)
- Leasingverbindlichkeiten (belegt: MLP 2019–2025, Mutares alle 10 Jahre, PATRIZIA alle 10 Jahre, ProCredit 2019–2025; vor IFRS 16 leer)
- Nettoverschuldung_ohne_Leasing (aus Finanzschulden minus Liquide rechenbar; MLP 2025 −987.718 Mio. EUR, s. oben)
- Sonderdividende_je_Aktie (wird in `dividende_je_aktie` hineingerechnet: MLP 2017 0.04, Mutares 2017 0.90, 2021 0.50, 2022 0.75, 2023 0.25; sonst 0.00)
- Ex_Tag und Zahltag (belegt nur: Mutares Zahltag 2025; PATRIZIA Ex_Tag 2025, Zahltag 2017–2023 und 2025; ProCredit Ex-/Zahltag 2025; MLP in allen Jahren leer)
- Quelle je Zeile und Hinweis je Zeile (nur globale `quelle` und `belege` je Kennzahl in der Firmendatei)
- Sektor-Sonderkennzahlen ohne Repo-Gegenstück: Zinsüberschuss, Provisionsüberschuss, Risikovorsorge, RoE, CET1-Quote (ProCredit), AUM und Managementgebühren (PATRIZIA), Operating Income (PATRIZIA, 2016–2021), Holding-Einzelabschluss (Mutares) — alle nur im Hinweis je Zeile (Staging)

## Definitionsbrüche und offene Punkte

- **Verwässert/unverwässert:** Die CSVs liefern Aktien_Umlauf_Mio (unverwässert, Jahresendstand) und EPS_unverwässert. Sie stehen in den Firmendateien unter den Repo-Schlüsseln `aktien_verw` und `eps_verw`, wie bei den bisherigen Importen. Der Definitionsbruch bleibt bestehen und ist nicht gelöst.
- **schulden_lang:** Finanzschulden_ohne_Leasing wurde wie bei den bisherigen Importen nach `schulden_lang` gemappt. Ob `schulden_lang` im Repo nur langfristige oder kurz- plus langfristige Finanzschulden meint, ist weiterhin undokumentiert und ungeklärt. Besonders zu beachten: MLP schließt Bankgeschäfts-Verbindlichkeiten (Kundeneinlagen, Verbindlichkeiten ggü. KI) aus den Finanzschulden aus; Mutares verwendet eine enge Definition (Anleihen + Bankkredite + Darlehen Dritter + Factoring); ProCredit weist gar keine Finanzschulden aus (Kundeneinlagen sind Betriebsverbindlichkeiten).
- **Sonderdividende:** Kein eigener Repo-Schlüssel; sie wird in `dividende_je_aktie` hineingerechnet (s. oben). Die Trennung Basis/Sonder geht im Repo verloren.
- **MLP liquide Mittel:** `liquide_mittel` ist der Finanzmittelbestand laut KFR, nicht die Bilanz-Zahlungsmittel (s. oben). Wer die Reihe mit der Bilanz vergleicht, findet 2025 eine Differenz von 970.684 Mio. EUR.
- **ProCredit als Bank:** 7 von 20 möglichen Reihen entfallen bankbedingt; Umsatz/EBIT/Capex gibt es im Repo für ProCredit nicht. Das ist kein Datenfehler, sondern die Sektor-Sonderregel aus Vorbereitung §3.3.
- **Dividende 2025 ist bei allen 4 Firmen ein Vorschlagswert** (HV 2026, Beschluss ausstehend): MLP 0.36, Mutares 2.00, PATRIZIA 0.36, ProCredit 0.47. Die Ausschüttungen 2025 sind die Vorschlagswerte (Mutares 51.236 Mio. EUR aus HV-Einladung und Q3-2026-Earnings-Report).
- **Mutares 2020 Dividenden-Split:** Der Auftrag nennt 2020/2021 je 1.00 + 0.50; die CSV führt 2020 als Dividende 1.50 ohne Split. Summenwert identisch, Aufschlüsselung für 2020 nur im Auftrag, nicht in der CSV belegt.

## Fremdablagen: ALLE betroffenen Zeilen (Entscheidung offen)

**Zählung je Tabelle: Finanzdaten 7 Zeilen, Bilanz/GuV 7 Zeilen — insgesamt 14 Zeilen.** 0 Zeilen mit Portalquellen (companiesmarketcap, finanzen.at, Quartr u. a.), keine leere Quelle. Die Entscheidung, ob die Fremdablagen akzeptiert oder die betroffenen Felder geleert werden, ist offen. Nichts wurde stillschweigend geleert.

Hinweis zur Zählung: Die MLP-Quelle 2022 (`https://mlp-se.de/redaktion/mlp-se-de/investoren/hauptversammlung/2024/mlp-konzern-geschaeftsbericht-2022.pdf`) enthält „hauptversammlung" im Pfad, liegt aber auf der Unternehmens-Domain mlp-se.de und ist **keine** Fremdablage; sie ist hier nicht aufgeführt. Gezählt wurde nach Host, nicht nach Substring.

| Firma | Jahr | Tabelle | Quelle (Host) |
|---|---|---|---|
| Mutares SE & Co. KGaA | 2016 | Finanzdaten | EQS (ir-api.eqs.com) — GB 2017, enthält IFRS-Vergleichswerte 2016 |
| Mutares SE & Co. KGaA | 2016 | Bilanz/GuV | EQS (ir-api.eqs.com) — GB 2017 |
| Mutares SE & Co. KGaA | 2017 | Finanzdaten | EQS (ir-api.eqs.com) — GB 2017 |
| Mutares SE & Co. KGaA | 2017 | Bilanz/GuV | EQS (ir-api.eqs.com) — GB 2017 |
| Mutares SE & Co. KGaA | 2021 | Finanzdaten | EQS (eqs-news.com) — GB 2021 |
| Mutares SE & Co. KGaA | 2021 | Bilanz/GuV | EQS (eqs-news.com) — GB 2021 |
| Mutares SE & Co. KGaA | 2022 | Finanzdaten | EQS (irpages2.eqs.com) — GB 2022 |
| Mutares SE & Co. KGaA | 2022 | Bilanz/GuV | EQS (irpages2.eqs.com) — GB 2022 |
| Mutares SE & Co. KGaA | 2024 | Finanzdaten | Euronext (live.euronext.com) — GB 2024 |
| Mutares SE & Co. KGaA | 2024 | Bilanz/GuV | Euronext (live.euronext.com) — GB 2024 |
| Mutares SE & Co. KGaA | 2025 | Finanzdaten | Euronext (live.euronext.com) — GB 2025 |
| Mutares SE & Co. KGaA | 2025 | Bilanz/GuV | Euronext (live.euronext.com) — GB 2025 |
| MLP SE | 2024 | Finanzdaten | Lobbyregister (lobbyregister.bundestag.de) — GB 2024 |
| MLP SE | 2024 | Bilanz/GuV | Lobbyregister (lobbyregister.bundestag.de) — GB 2024 |

Volle URLs je Zeile stehen in `paket-10.json` unter `zeilen[].Quelle`. PATRIZIA und ProCredit haben keine Fremdablagen (alle Quellen Unternehmens-Originale; PATRIZIA 2022–2024 über securedl-Token-URLs von ir.patrizia.ag, deren Token ablaufen können — PDFs liegen der Recherche lokal vor).

## Tabelle 2 liegt nur im Staging

Branche, Nächster_Bericht, Nächste_HV, Dividendenvorschlag_laufendes_Jahr, Dividendenpolitik und Wettbewerber stehen nur in `paket-10.json` unter `firmen` (und in `paket-10-unternehmen.csv`). In den Firmendateien landen davon nur Name, ISIN, Sitzland (`land`) und Webseite (`url`); `sektor` bleibt wie bei den bisherigen Importen leer. Dividendenvorschlag für das laufende Geschäftsjahr 2026 ist bei allen 4 Firmen leer (noch nicht veröffentlicht).

## Verifikation (per Skript, nicht per Augenmaß)

- Alle 5 JSON-Dateien sind gültiges JSON; alle Reihen-Daten sind die Bilanzstichtage aus den CSVs (Bilanz/GuV-Daten als Geschäftsjahr-12-31 abgeleitet, stimmt mit den Finanzdaten-Bilanzstichtagen überein).
- Jede Reihe wurde vollständig gegen die CSVs abgeglichen (Mio. EUR × 1.000.000 bzw. EPS/Dividende unverändert, Dividende = regulär + Sonder): **782 Reihenpunkte geprüft, keine Abweichung.**
- Staging: 4 Firmen, 80 Zeilen — alle Schlüssel und Werte identisch mit den CSV-Zeilen (Finanzdaten 28 Felder, Bilanz/GuV 21 Felder, Unternehmenstabelle 11 Felder).
- Stichproben: MLP Umsatz 2025 = 1.046.928.000, MLP liquide Mittel 2025 = 1.049.547.000, Mutares Umsatz 2025 = 6.484.000.000, Mutares Dividende 2025 = 2.00, PATRIZIA Konzernergebnis 2025 = 17.968.000, ProCredit Bilanzsumme 2025 = 11.595.373.000, ProCredit Dividende 2019 = 0.18 — alle OK.
- Fremdablagen-Zählung per Host-Klassifikation (s. oben): Finanzdaten 7 (4× EQS, 2× Euronext, 1× Lobbyregister), Bilanz/GuV 7 (identisch), gesamt 14; Portalquellen 0.
