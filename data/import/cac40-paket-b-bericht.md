# CAC 40 – Paket B: Einbau-Bericht

Stand: 2026-12-10. Repo-Stand der Bestandsaufnahme: `main`, Commit `400e4eb5`.
Arbeitsverzeichnis: `~/workspace/aktien-hub-recherche/cac40/einbau/`.
**Alle Dateien sind lokal gebaut; nichts wurde ins GitHub-Repo geschrieben.**

Quellen: `cac40-paket-b-finanzdaten.csv`, `cac40-paket-b-bilanz-guv.csv`,
`cac40-paket-b-unternehmen.csv`, `cac40-paket-b-hinweise.md` (je 100 Datenzeilen
+ 10 Unternehmen). Vorlage: `BOSS.DE.json`; Mapping nach
`einbau-vorbereitung.md` §3; Reihenfolge und `aktienrueckkauf`-Konvention nach
Paket 5 (`CWC.DE.json`, `HFG.DE.json`, `ILM1.DE.json`).

## 1. Ergebnis im Überblick

- **10 Firmendateien** neu angelegt unter `data/de/firma/<TICKER>.PA.json`,
  `land` = FR, `w` = EUR, `std` = IFRS, `quelle`/`belege` =
  „Muse CAC 40 Paket B (Finanzdaten, Bilanz/GuV)", `abgerufen` = 2026-12-10,
  `human_review` = `pending`, `sektor` leer, `url` = Firmenwebseite aus der
  Unternehmenstabelle (wörtlich übernommen, z. B. `www.vinci.com`,
  `engie.com`, `danone.com`).
- **226 Reihen, 2.095 Reihenpunkte** in den Firmendateien.
- **Staging** `cac40-paket-b.json`: 10 Firmen, **200 Zeilen** (100 Finanzdaten
  + 100 Bilanz/GuV), alle CSV-Felder inkl. Quelle und Hinweis vollständig als
  Strings – auch die in den Firmendateien weggelassenen Portal-Punkte.
  `repariert`: [] (nichts repariert). Hinweis: Der EssilorLuxottica-Block steht
  in beiden CSVs absteigend (2025→2016); im Staging ist er wie bei Paket 05
  aufsteigend normalisiert.
- **Alle 10 Firmen sind neu** im `de/firma`-Format: Es gab keine `*.PA.json`
  im Repo, also keine Überschreibung vorhandener Firmendateien und keine
  Übernahme vorhandener Historie (siehe §4).
- **104 Reihenpunkte weggefallen** (Portalspiegel, §5).
- Hinweis: Im gemeinsamen Verzeichnis `data/de/firma/` liegen parallel die
  Paket-A-Dateien (`AI.PA`, `AIR.PA`, `BNP.PA`, `CS.PA`, `MC.PA`, `OR.PA`,
  `SAF.PA`, `SAN.PA`, `SU.PA`, `TTE.PA`), von einer parallelen Session gebaut;
  keine Kollision mit den Paket-B-Tickern.

| Firma | Ticker | ISIN | Reihen | Punkte | Jahre in der Firmendatei | gj |
|---|---|---|---|---|---|---|
| Vinci | DG.PA | FR0000125486 | 23 | 230 | 2016–2025 (10) | 2025-12-31 |
| EssilorLuxottica | EL.PA | FR0000121667 | 24 | 145 | 2017–2023 (7) | 2023-12-31 |
| Engie | ENGI.PA | FR0010208488 | 23 | 230 | 2016–2025 (10) | 2025-12-31 |
| Danone | BN.PA | FR0000120644 | 24 | 240 | 2016–2025 (10) | 2025-12-31 |
| Société Générale | GLE.PA | FR0000130809 | 14 | 140 | 2016–2025 (10) | 2025-12-31 |
| Hermès | RMS.PA | FR0000052292 | 23 | 220 | 2016–2025 (10) | 2025-12-31 |
| Legrand | LR.PA | FR0010307819 | 25 | 195 | 2016–2023 (8) | 2023-12-31 |
| Saint-Gobain | SGO.PA | FR0000125007 | 24 | 235 | 2016–2025 (10) | 2025-12-31 |
| Orange | ORA.PA | FR0000133308 | 23 | 230 | 2016–2025 (10) | 2025-12-31 |
| Publicis | PUB.PA | FR0000130577 | 23 | 230 | 2016–2025 (10) | 2025-12-31 |

`gj` ist der letzte in der Firmendatei enthaltene Bilanzstichtag; bei
EssilorLuxottica und Legrand ist das 2023-12-31, weil 2024/2025 wegen
Portalquellen wegfielen (§5).

## 2. Bestandsaufnahme je Firma

| Firma | ESEF-Eintrag (`data/esef/fundamentals.json`) | boerse.de-Reihen (`data/fr/boerse-de-reihen.json`) | `data/firma-ansicht/<TICKER>.PA.json` | `de/firma`-Datei |
|---|---|---|---|---|
| Vinci | ja, gj 2025-12-31 | ja, 2019–2025 | ja, sec.quelle ESEF, gj 2025 | **neu angelegt** |
| EssilorLuxottica | ja, gj 2024-12-31 | ja, 2019–2025 | ja, sec.quelle ESEF, gj 2024 | **neu angelegt** |
| Engie | ja, gj 2025-12-31 | nein | ja, sec.quelle ESEF, gj 2025 | **neu angelegt** |
| Danone | ja, gj 2024-12-31 | nein | ja, sec.quelle ESEF, gj 2024 | **neu angelegt** |
| Société Générale | ja, gj 2025-12-31 | ja, 2019–2025 | ja, sec.quelle ESEF, gj 2025 | **neu angelegt** |
| Hermès | ja, gj 2025-12-31 | ja, 2019–2025 | ja, sec.quelle ESEF, gj 2025 | **neu angelegt** |
| Legrand | ja, gj 2025-12-31 | ja, 2019–2025 | ja, sec.quelle ESEF, gj 2025 | **neu angelegt** |
| Saint-Gobain | ja, gj 2025-12-31 | ja, 2019–2025 | ja, sec.quelle ESEF, gj 2025 | **neu angelegt** |
| Orange | ja, gj 2024-12-31 | nein | ja, sec.quelle ESEF, gj 2024 | **neu angelegt** |
| Publicis | ja, gj 2024-12-31 | ja, 2019–2025 | ja, sec.quelle ESEF, gj 2024 | **neu angelegt** |

Die `firma-ansicht`-Dateien wurden nicht angefasst (anderes System,
`tools/build_firma_ansicht.py`). Die `boerse-de`- und ESEF-Dateien wurden nicht
geändert. Keine `_index.json` / `firmen-slugs.json` gepflegt (wie beim
deutschen Import).

## 3. Vergleich mit den vorhandenen Werten (Schritt 1)

Vergleichsschwelle: Abweichung > 0,5 %. ESEF- und boerse.de-Werte wurden aus
den Raw-Dateien (Stand main, Commit `400e4eb5`) gelesen. **Grundsatz:
Die CSV-Werte (Geschäftsbericht, Aktionärs-Definition, Geschäftsjahr-Zuordnung
der Ausschüttung) gewinnen fast überall; die Abweichungen sind durch
Definitionsunterschiede erklärt, nicht durch CSV-Fehler.**

### 3.1 Systematische Definitionsunterschiede (gelten für alle Firmen)

- **ESEF `gewinn` / `eigenkapital` = Konzernergebnis / Eigenkapital GESAMT
  inkl. Minderheiten; CSV = Aktionärs-Anteil.** Beleg: LVMH 2019 (ESEF 7.783
  vs. CSV Aktionäre 7.171). Auch boerse.de `jahresueberschuss` /
  `eigenkapital` = Aktionärs-Anteil (stimmt mit der CSV-Definition überein).
- **ESEF `schulden_lang` = nur langfristige Borrowings; CSV Finanzschulden =
  kurz + lang ohne Leasing.** ESEF liegt daher systematisch 2–26 % unter den
  CSV-Werten.
- **ESEF `dividenden_gezahlt` = im Kalenderjahr gezahlte Dividenden (KFR);
  CSV Ausschüttung = für das Geschäftsjahr beschlossene Dividende.**
  Systematischer Ein-Jahres-Versatz; bei Scrip-Dividenden zählt ESEF zudem
  nur den Baranteil (EL, PUB, RMS).
- **ESEF `dividende_je_aktie` = oft nur ein Teilbetrag** (nur Schlussdividende
  bei Vinci, nur Saldo bei Orange, nur ordentliche Dividende ohne Sonder bei
  Hermès) oder der Vorjahreswert (Danone, Saint-Gobain); **CSV = volle
  Dividende inkl. Sonderdividende.**
- **ESEF `aktien_verw` = verwässerter gewichteter Durchschnitt** (typisch
  +0,6 bis +2,6 % über dem CSV-Jahresendstand), **teils grob defekt**
  (Société Générale, Engie, Orange – siehe unten). **CSV = Umlauf-Aktien
  zum Jahresende.**
- **ESEF `eps_verw` = verwässert; CSV-EPS = unverwässert** (bekannter
  Definitionsbruch, wie im deutschen Import; `aktien_verw`/`eps_verw` in den
  Firmendateien tragen die unverwässerten CSV-Werte).
- **ESEF `operatives_ergebnis` = je nach Tagging Business Income
  (Saint-Gobain) oder Operating Income inkl. MtM (Engie); CSV-EBIT = das im
  URD definierte EBIT.**
- **boerse.de `eps` = verwässert bzw. nicht AT1-bereinigt (Société Générale),
  `aktien_mio` = ausgegebene statt Umlauf-Aktien; Dividende/Ausschüttung
  teils nach Zahlungsjahr statt Geschäftsjahr zugeordnet und teils die
  ursprünglich vorgeschlagene statt der tatsächlich gezahlten Dividende
  (COVID-Kürzungen 2019, siehe unten).**

### 3.2 Abweichungen je Firma

**Vinci (DG)** – ESEF 74 Vergleichspunkte, 41 übereinstimmend, 33 abweichend;
boerse.de 49 Punkte, 32 übereinstimmend, 17 abweichend.
- ESEF-Umsatz systematisch +1,0–1,2 % über CSV (Ursache nicht abschließend
  geklärt, vermutlich Abgrenzung Konzessions-Bauerlöse; CSV aus URD
  übernommen – offene Abweichung, §8).
- ESEF-EBIT −2,0 bis −6,0 % unter CSV (CSV = „Operating income from ordinary
  activities", ESEF = Operating income inkl. nicht wiederkehrender Posten).
- ESEF-Eigenkapital 2023 32.040 vs. CSV 28.113 (+14,0 % – Gesamteigenkapital).
- ESEF-dividenden_gezahlt −3,9 bis −19,0 % (Kalenderjahr vs. Geschäftsjahr).
- ESEF-aktien_verw +0,7 bis +2,6 %; ESEF-eps_verw −1,1 bis −1,3 %.
- ESEF-dividende_je_aktie 2022 400,0 / 2023 450,0 (**Cent-Fehler**), 2024 3,70
  vs. CSV 4,75 (−22,1 %), 2025 3,95 vs. CSV 5,00 (−21,0 % – ESEF nur
  Schlussdividende).
- ESEF-Bilanzsumme 2021 +0,8 % (Restatement: ESEF 100.816 vs. CSV-Original
  100.022; CSV verwendet Originalwerte, angepasste Werte stehen im Hinweis).
- boerse.de: Dividende/Ausschüttung 2019 nach Geschäftsjahr-Zuordnung
  verschoben (boerse 1.692 / 3,05 vs. CSV 1.133 / 2,04, +49 % – boerse nimmt
  die ursprünglich vorgeschlagene 3,05, CSV die wegen COVID gekürzte,
  tatsächlich gezahlte 2,04); boerse-EPS −2,0 bis −8,3 % (verwässert);
  boerse-aktien_mio +3,2 bis +9,1 % (ausgegebene statt Umlauf-Aktien).

**EssilorLuxottica (EL)** – ESEF 74 Punkte, 49 übereinstimmend, 25 abweichend;
boerse.de 47 Punkte, 39 übereinstimmend, 8 abweichend.
- ESEF-Eigenkapital +1,5 bis +2,0 % (Gesamteigenkapital).
- ESEF-schulden_lang −6,4 bis −26,1 % (nur langfristig).
- ESEF-dividenden_gezahlt −35 bis −88 % (nur Baranteil, CSV inkl. Scrip).
- ESEF-dividende 2023 3,23 vs. CSV 3,95 (−18,2 %).
- ESEF-Gewinn 2021 1.448 vs. CSV 1.463 (−1,0 %).
- boerse.de fast deckungsgleich; nur EPS −0,6 bis −1,4 % und Aktien +0,5 bis
  +0,8 %.

**Engie (ENGI)** – ESEF 107 Punkte, 74 übereinstimmend, 33 abweichend;
boerse.de: kein Eintrag.
- ESEF-Umsatz 2020 44.306 vs. CSV 55.751 (−20,5 %) – einziges abweichendes
  Umsatz-Jahr; die CSV-Reihe ist konsistent (2019 60.058 → 2020 55.751 →
  2021 57.866, Quelle URD 2020). CSV übernommen, Ursache ungeklärt (§8).
- ESEF-EBIT stark abweichend (2020 1.558 vs. CSV 4.578, −66 %; 2022 1.127 vs.
  CSV 9.045, −87,5 %): ESEF = Operating income inkl. MtM-Verlusten auf
  Rohstoffderivate; CSV = Current operating income.
- ESEF-Eigenkapital 2022 +14,7 %, 2023 +18,9 % (Gesamteigenkapital).
- ESEF-schulden_lang −11 bis −26 % (nur langfristig).
- ESEF-dividenden_gezahlt 2020 −52 %, 2025 +36 % (Kalenderjahr-Zuordnung).
- ESEF-aktien_verw **defekt** (2022 3.600,0 vs. CSV 2.420,755, +48,7 %).
- ESEF-Steuern 2020 −6,9 %, Zinsaufwand 2020 −2,9 %.

**Danone (BN)** – ESEF 85 Punkte, 65 übereinstimmend, 20 abweichend;
boerse.de: kein Eintrag.
- ESEF-liquide_mittel −61 bis −89 % unter CSV (ESEF = nur Cash; CSV = Cash +
  kurzfristige Geldanlagen, Note 11.5; Hinweis Danone: 2025 berichtet 6.553,
  Summe der Komponenten 6.571).
- ESEF-dividenden_gezahlt +8,1 % (2020) bis −5,1 % (2023).
- ESEF-Eigenkapital 2019 +0,8 %.
- ESEF-dividende 2022 1,94 vs. CSV 2,00, 2023 2,00 vs. 2,10, 2024 2,10 vs.
  2,15 (ESEF = Vorjahresdividende, ein Jahr Versatz).
- ESEF-aktien_verw +0,7 bis +2,6 %.

**Société Générale (GLE)** – ESEF 64 Punkte, 41 übereinstimmend, 21 abweichend,
2 CSV-leer; boerse.de 34 Punkte, 21 übereinstimmend, 13 abweichend.
- ESEF-operatives_ergebnis 2024/2025 vorhanden (6.786 / 8.439), CSV leer
  (Bank-Sonderregel – bewusst **nicht** übernommen, §4).
- ESEF-Gewinn 2022 1.825 vs. CSV 2.018 (−9,6 %, IFRS-17-Restatement; CSV
  verwendet den Originalwert).
- ESEF-OCF 2021 +3,5 % (Restatement/Umgliederung).
- ESEF-Eigenkapital 2019 +8,0 %, 2020 +8,6 %, 2023 +15,6 %
  (Gesamteigenkapital + Restatements).
- ESEF-dividenden_gezahlt völlig andere Zuordnung (−80,6 % bis +158,8 %).
- ESEF-aktien_verw **grob defekt** (2020 252,94 vs. CSV 848,859, −70,2 %;
  2022 1.216,67, +52,1 %).
- ESEF-eps_verw 2022 1,50 vs. CSV 1,73 (−13,3 %); ESEF-Steuern 2022 −4,9 %,
  Zinsaufwand 2022 +2,0 %.
- boerse.de-EPS systematisch über CSV (+10,7 bis +70,6 % – boerse-EPS
  offenbar nicht AT1-bereinigt, CSV-EPS ist AT1-bereinigt); boerse-aktien_mio
  +0,5 bis +6,3 % (ausgegebene Aktien).

**Hermès (RMS)** – ESEF 124 Punkte, 106 übereinstimmend, 18 abweichend;
boerse.de 49 Punkte, 29 übereinstimmend, 20 abweichend.
- ESEF fast deckungsgleich; Abweichungen: ESEF-schulden_lang 2019 29,6 vs.
  CSV 50,1 (−40,9 %), 2020 18 vs. 43 (−58,1 %).
- ESEF-dividenden_gezahlt 2021 490 vs. CSV 845 (−42 %), 2022 852 vs. 1.376
  (−38 %), 2023 1.386 vs. 2.642 (−47,5 %), 2025 2.796 vs. CSV 1.900 (+47,2 %
  – Kalenderjahr vs. Geschäftsjahr inkl. Active-Partner-Anteil).
- ESEF-dividende_je_aktie = nur ordentliche Dividende (2022 8,00 vs. CSV
  13,00; 2023 13,00 vs. 25,00; 2024 15,00 vs. 26,00; 2025 16,00 vs. 18,00 –
  Sonderdividende fehlt in ESEF).
- boerse.de-dividende 2019 5,00 vs. CSV 4,55 (+9,9 % – boerse nimmt den
  ursprünglich vorgeschlagenen, wegen COVID gekürzten Wert); boerse-EPS −0,7
  bis −1,2 %; boerse-aktien_mio konstant 105,57 (+0,7 bis +1,3 %, ausgegebene
  statt Umlauf-Aktien).

**Legrand (LR)** – ESEF 100 Punkte, 67 übereinstimmend, 33 abweichend;
boerse.de 42 Punkte, 35 übereinstimmend, 7 abweichend.
- ESEF-capex 2020 −18,1 %, 2021 −17,9 %, 2022 −13,5 % (ESEF = reine
  Sachanlagen-Capex; CSV = Capex + aktivierte Entwicklungskosten).
- ESEF-schulden_lang 2020 −20,4 %, 2021 −10,9 %, 2022 −8,6 %, 2023 −9,9 %,
  2024 −2,6 %, 2025 −1,8 % (nur langfristig).
- ESEF-dividenden_gezahlt 2020 −5,5 % bis 2025 −7,5 % (Kalenderjahr-Versatz).
- ESEF-aktien_verw 2020–2025 +0,6 bis +1,8 %; ESEF-eps_verw −0,6 bis −0,9 %.
- ESEF-zinsaufwand 2020 +25,5 % bis 2025 +23,3 % (ESEF = Gesamt-Finanzaufwand;
  CSV = nur Zinsen auf Finanzschulden, Note 5.1.1.1).
- boerse.de-dividende_je_aktie ein Jahr versetzt (2020: 1,34 = Dividende für
  2019; CSV 2020: 1,42) bis 2025 (−5,0 bis −13,9 %); boerse-aktien_mio 2023
  +0,7 %.

**Saint-Gobain (SGO)** – ESEF 98 Punkte, 65 übereinstimmend, 32 abweichend,
1 CSV-leer; boerse.de 49 Punkte, 37 übereinstimmend, 11 abweichend, 1 CSV-leer.
- ESEF-operatives_ergebnis 2020 1.432 vs. CSV 2.855 (−49,8 %), 2021 3.936 vs.
  4.507 (−12,7 %), 2022 4.582 vs. 5.337 (−14,1 %): ESEF = Business Income;
  CSV = Operating Income.
- ESEF-capex 2020 +4,4 %; ESEF-Eigenkapital 2019 +1,9 %, 2021 +2,0 %,
  2023 +2,1 % (Gesamteigenkapital); ESEF-liquide_mittel 2025 −1,9 %.
- ESEF-schulden_lang 2021 −17,0 % bis 2025 −18,0 % (nur langfristig).
- ESEF-dividenden_gezahlt 2020 0 vs. CSV 697 (−100 %: ESEF 2020 gezahlt = 0,
  da Dividende für 2019 = 0; CSV 2020 = Ausschüttung für GJ 2020), 2021
  −16,3 %, 2022 −17,8 %, 2023 −3,1 %, 2024 −3,7 %; ESEF 2025 1.085 vs. CSV
  leer (CSV 2025 leer, da Dividende für GJ 2025 noch nicht gezahlt – bewusst
  **nicht** übernommen, §4).
- ESEF-aktien_verw 2020–2025 +1,1 bis +1,8 %; ESEF-eps_verw −0,6 bis −0,9 %.
- ESEF-dividende_je_aktie 2022 1,63 vs. CSV 2,00 (−18,5 %), 2023 2,00 vs.
  2,10, 2024 2,10 vs. 2,20 (Versatz).
- boerse.de-dividendenausschuettung 2019 749 vs. CSV 0 (boerse ordnet die 2019
  gezahlte Dividende für 2018 dem Jahr 2019 zu; CSV ordnet nach Geschäftsjahr);
  boerse 2020–2025 +0,7 bis +2,0 %; boerse-EPS 2020 +1,2 %; boerse-dividende
  2019 1,38 vs. CSV 0; boerse-aktien_mio 2021–2023 +0,5 bis +0,9 %.

**Orange (ORA)** – ESEF 100 Punkte, 69 übereinstimmend, 31 abweichend;
boerse.de: kein Eintrag.
- ESEF-Umsatz 2022 39.127 vs. CSV 43.471 (−10,0 %), 2023 39.678 vs. CSV
  44.122 (−10,1 %): Ursache nicht abschließend geklärt; CSV aus URD
  übernommen (§8).
- ESEF-Eigenkapital 2018 +8,8 %, 2019 +8,9 %, 2020 +7,6 %, 2021 +9,3 %
  (Gesamteigenkapital).
- ESEF-schulden_lang 2019 −10,6 % bis 2024 −17,2 % (nur langfristig).
- ESEF-dividenden_gezahlt 2019 +39,8 %, 2020 −33,4 %, 2021 +14,4 %,
  2023 −2,8 %, 2024 −3,9 %.
- ESEF-aktien_verw 2019 +11,1 %, 2020 +6,1 %, 2022 +10,6 %, 2023 +8,0 %,
  2024 +7,8 % (ESEF zählt offenbar ausgegebene inkl. eigener Aktien).
- ESEF-eps_verw 2019 −1,0 %, 2020 −0,6 %.
- ESEF-dividende_je_aktie nur Saldo/Teilbetrag (2019 0,40 vs. CSV 0,50; 2020
  0,20 vs. 0,90; 2021 0,50 vs. 0,70; 2022 0,40 vs. 0,70; 2023 0,40 vs. 0,72;
  2024 0,42 vs. 0,75).
- ESEF-Steuern 2022 +3,8 %.

**Publicis (PUB)** – ESEF 77 Punkte, 57 übereinstimmend, 20 abweichend;
boerse.de 49 Punkte, 28 übereinstimmend, 21 abweichend.
- ESEF-Umsatz 2020 +11,1 % bis 2024 +14,8 %: ESEF = Brutto-Umsatz; CSV =
  Netto-Umsatz (Net revenue, per Hinweis belegt).
- ESEF-dividenden_gezahlt 2020 −79,3 %, 2021 −62,4 %, 2022 −16,9 %,
  2023 −14,9 %, 2024 −5,5 % (nur Baranteil, CSV inkl. Scrip).
- ESEF-aktien_verw 2020 −1,5 %, 2021 +0,8 %, 2022 +0,6 %, 2023 +1,4 %,
  2024 +1,1 %; ESEF-eps_verw −0,8 bis −1,2 %.
- boerse.de-dividendenausschuettung 2019 544 vs. CSV 274 (+98,5 %:
  ursprünglich vorgeschlagene 2,30, COVID-gekürzt auf 1,15); boerse 2021–2025
  +0,8 bis +1,9 %; boerse-EPS 2019 −2,5 % bis 2025 −1,2 %; boerse-dividende
  2019 2,30 vs. CSV 1,15 (+100 %); boerse-aktien_mio 2019–2025 +0,9 bis +1,5 %.

## 4. Übernommene vorhandene Historie

**Keine.** Es gibt keine Repo-Jahre außerhalb 2016–2025, die wir nicht hätten:
ESEF und boerse.de decken nur 2018/2019–2025 ab, alles innerhalb unseres
Zeitraums und in den CSVs belegt. Die einzigen ESEF-Punkte, bei denen die CSV
leer ist, wurden bewusst **nicht** übernommen:

- Société Générale, `operatives_ergebnis` 2024 (6.786) und 2025 (8.439):
  Die Bank-Sonderregel lässt Umsatz/EBIT/Capex/FCF leer (wie bei den deutschen
  Banken); ESEF-EBIT wurde nicht übernommen.
- Saint-Gobain, `dividenden_gezahlt` 2025 (ESEF 1.085): Das ist die im
  Kalenderjahr 2025 gezahlte Dividende für GJ 2024; die CSV lässt die
  Ausschüttung für GJ 2025 leer, weil sie noch nicht gezahlt ist (andere
  Jahreszuordnung, keine fehlende Historie).

Auch ESEF-`dividende_je_aktie_ber` / `eps_ber` (nachgerechnete Reihen) wurden
nicht als Primärwerte übernommen.

## 5. Portal-Punkte und Fremdablagen

### 5.1 Weggefallene Portal-Punkte (Portalsperre)

5 Zeilen je Tabelle (beide Tabellen, alle Kennzahlen des Jahres). In den
Firmendateien entfallen **104 Reihenpunkte**; im Staging bleiben alle
belegten CSV-Felder dieser Jahre erhalten (126 Felder, davon 104 Repo-Punkte;
die übrigen 22 sind Staging-only-Felder wie EBIT_bereinigt, FCF, Leasing,
Nettoverschuldung).

| Firma | Jahr | Quelle | Weggefallene Repo-Punkte |
|---|---|---|---|
| EssilorLuxottica | 2016 | CentralCharts-Spiegel der Ergebnismitteilung 17.02.2017 | 6 (Umsatz, EBIT, Ergebnis, EPS, Dividende, Ausschüttung) |
| EssilorLuxottica | 2024 | Quartr/Reflexivity-Spiegel (`storage.googleapis.com/reflexivity-documents-prod/quartr/…`) | 24 |
| EssilorLuxottica | 2025 | Quartr/Reflexivity-Spiegel (wie 2024) | 24 |
| Legrand | 2024 | `db.srnav.com`-Spiegel | 25 |
| Legrand | 2025 | `db.srnav.com`-Spiegel | 25 |
| **Summe** | | | **104** |

Folge: EssilorLuxottica deckt in der Firmendatei nur 2017–2023 ab, Legrand
nur 2016–2023. Hinweis zu EssilorLuxottica 2016: Die Werte wurden laut
Hinweis durch das RD 2016 (AMF D.17-0264, eingesehen über eine Scribd-Kopie)
bestätigt – die Quellen-URL bleibt trotzdem ein Portalspiegel, die Zeile
fällt daher weg.

### 5.2 Fremdablagen je Firma (43 Zeilen je Tabelle, übernommen)

AMF-Ablagen (`echanges.dila.gouv.fr`, AMF/OPENDATA) sind wie in Paket A
nicht als Fremdablage gezählt (Legrand 3, Saint-Gobain 1 je Tabelle zusätzlich).

| Firma | Fremdablagen je Tabelle | Jahre / Hosts |
|---|---|---|
| Vinci | 0 | – |
| EssilorLuxottica | 6 | 2016 CentralCharts (Portal), 2017 GlobeNewswire, 2020 AMF, 2021 AMF, 2024 Quartr (Portal), 2025 Quartr (Portal) |
| Engie | 6 | 2018/2019 UAB-Mirror (`ddd.uab.cat`), 2021–2024 AMF |
| Danone | 0 | – |
| Société Générale | 9 | 2016/2017 `sg-zertifikate.de`, 2019 `gruppomps.it`, 2020–2025 HKMA (`vpr.hkma.gov.hk`) |
| Hermès | 4 | 2016/2017 `labrador.cld.bz`, 2020/2021 GlobeNewswire |
| Legrand | 2 | 2024/2025 `db.srnav.com` (Portal) |
| Saint-Gobain | 0 | – (2025 AMF, nicht gezählt) |
| Orange | 8 | 2016/2017 SEC EDGAR, 2018/2019 CloudFront-Mirror, 2020/2021 S3-Mirror, 2022/2023 Googleapis/Klimatkollen |
| Publicis | 8 | 2018–2025 `publispeak` (eigene Publikationsplattform von Publicis, URDs als AMF-eingereichte Dokumente) |
| **Summe** | **43** | davon 5 Portalspiegel (§5.1) |

### 5.3 Grenzfälle – Entscheidung von Der nötig

Die Aufgabe zählt explizit 5 Portalspiegel-Zeilen je Tabelle (§5.1). Zwei
weitere Hosts stehen in der Grauzone und wurden **übernommen, aber hier
ausdrücklich zur Entscheidung gestellt**:

- **Hermès 2016/2017, `labrador.cld.bz`** (RD 2017, im Hinweisedokument als
  Fremdablage/Dritthoster, Akzeptanz offen): `cld.bz` steht in der
  Aufgaben-Klammer als Portalspiegel-Beispiel. Labrador ist zugleich der
  offizielle Flipbook-Hoster, über den Hermès sein RD selbst veröffentlicht.
  Würde die Portalsperre hier greifen, fielen Hermès 2016/2017 (2 Jahre je
  Tabelle) weg; die Abdeckung wäre dann 2018–2025.
- **Orange 2022/2023, `storage.googleapis.com/klimatkollen-pdfs/…`**
  (Klimatkollen-Mirror): derselbe Host-Familie wie der Quartr-Spiegel
  (`storage.googleapis.com/reflexivity-documents-prod/`), aber ein anderer
  Herausgeber (schwedische Klima-NGO, kein Datenportal). Würde die
  Portalsperre hier greifen, fielen Orange 2022/2023 (2 Jahre je Tabelle)
  weg; die Abdeckung wäre dann 2016–2021 und 2024–2025.
- **Publicis publispeak (8 Zeilen je Tabelle):** eigene Publikationsplattform
  von Publicis; die Dokumente sind die AMF-eingereichten URDs. Akzeptanz
  offen.

## 6. Abgedeckte Jahre und Besonderheiten je Firma

- **Vinci (23 Reihen, 230 Punkte):** 2016–2025 vollständig. Kein
  Bruttogewinn, kein EBITDA (CSV leer). Leasing 2016–2018 leer.
- **EssilorLuxottica (24 Reihen, 145 Punkte):** 2017–2023 (2024/2025 und 2016
  Portal, §5.1). 2016/2017 nur GuV-Kopfzahlen (OCF, Capex, Finanzschulden,
  Leasing, liquide Mittel, Nettoverschuldung, Eigenkapital, Aktien, Rückkäufe
  leer; Bilanz/GuV 2016/2017 fast vollständig leer). EBITDA_bereinigt und FFO
  in allen Jahren leer. Negative Rückkäufe 2018: −15 Mio. (Nettoverkäufe,
  als solche übernommen).
- **Engie (23 Reihen, 230 Punkte):** 2016–2025 vollständig. EBIT_bereinigt
  und FCF ausgewiesen in allen Jahren leer; kein Bruttogewinn, kein
  EBITDA_bereinigt. Sonderdividende 2018: 0,37 → Dividende je Aktie 1,12
  (0,75 + 0,37).
- **Danone (24 Reihen, 240 Punkte):** 2016–2025 vollständig, einzige Firma
  mit allen 24 Reihen × 10 Jahren. Bruttogewinn berechnet belegt, EBITDA
  ausgewiesen belegt, kein EBITDA_bereinigt. Nur Sonderdividende leer.
- **Société Générale (14 Reihen, 140 Punkte):** Bank – Umsatz, EBIT, Capex,
  FCF, Finanzschulden, Leasing, liquide Mittel, Nettoverschuldung leer; nur
  Gewinn, EPS, OCF, Eigenkapital, Aktien, Rückkäufe, Dividende, Ausschüttung
  sowie Bilanzsumme, Verbindlichkeiten, Abschreibungen, Zinsen, Steuern.
  Umlaufvermögen, Vorräte, kurzfristige Verbindlichkeiten, Bruttogewinn,
  EBITDA, FFO leer.
- **Hermès (23 Reihen, 220 Punkte):** 2016–2025 vollständig. Bruttogewinn
  belegt, kein EBITDA, kein FFO. Sonderdividenden in der Dividende je Aktie
  enthalten: 2017 9,10 (4,10 + 5,00), 2023 25,00 (15 + 10), 2024 26,00
  (16 + 10).
- **Legrand (25 Reihen, 195 Punkte):** 2016–2023 (2024/2025 Portal, §5.1).
  Einzige Firma mit `ebitda_ber` (2021–2023 in der Datei; 2024/2025
  weggefallen). Negative Rückkäufe 2017: −1,8 Mio.
- **Saint-Gobain (24 Reihen, 235 Punkte):** 2016–2025. 2025 nur aus
  Pressemitteilung/AMF-Filing, mehrere Felder leer (Abschreibungen,
  Zinsaufwand, Zinsertrag, Bruttogewinn, Ausschüttung) – so übernommen.
  OCF/Capex 2025 sind aus der FCF-Brücke abgeleitet (im URD 2025 zu prüfen).
- **Orange (23 Reihen, 230 Punkte):** 2016–2025 vollständig. Kein
  Bruttogewinn, kein EBITDA_bereinigt. Sonderdividende 2020: 0,20 →
  Dividende je Aktie 0,90 (0,70 + 0,20). Rückkäufe belegt (2017: 4, 2018: 98,
  2019: 34, 2021: 199, 2023: 15, 2024: 8, 2025: 11 Mio.).
- **Publicis (23 Reihen, 230 Punkte):** 2016–2025 vollständig. Kein
  Bruttogewinn, kein EBITDA_bereinigt. Sonst fast vollständig belegt.

Gemeinsam: FFO_I / FFO_je_Aktie / AFFO ist in Paket B nirgends berichtet –
die Reihen entfallen überall. `aktienrueckkauf` folgt der Paket-5-Konvention
(volle Reihe inkl. Nulljahre, negative Werte als solche), außer bei Firmen
mit in allen Jahren 0 – das trifft in Paket B auf keine Firma zu (alle 10
haben die Reihe). Sonderdividende ist in `dividende_je_aktie` hineingerechnet
(Summe Dividende + Sonder).

## 7. Laufzeit-Hinweis (ESEF-Schatten)

**Wichtig für den Entscheider, nicht selbst gelöst:** Nach
`assets/firma-ansicht.js` lädt `firmaNachladen()` die Datei
`data/{de,esef,asien,americas}/firma/<TICKER>.json` nur, wenn die Firma in
`secLoad()` fehlt oder ihre Quelle mit „boerse.de" beginnt. Bei ESEF- oder
SEC-Quelle kehrt sie sofort zurück. **Alle 10 Paket-B-Firmen haben eine
`firma-ansicht`-Datei mit `sec.quelle` = „ESEF" – d. h. alle 10 neuen
`de/firma/*.PA.json` wären zur Laufzeit vom ESEF-Schatten betroffen und
würden nicht nachgeladen.** Die neuen Dateien enthalten dennoch die
quellenbelegten, definitionsgleichen Werte (Aktionärs-Anteil, volle Dividende
inkl. Sonder, Geschäftsjahr-Zuordnung der Ausschüttung), die ESEF/boerse.de
so nicht liefern.

## 8. Offene Punkte (Entscheidungen für Der)

1. **Fremdablagen-Akzeptanz:** 43 Zeilen je Tabelle (§5.2) – AMF/DILA,
   SEC EDGAR, Euronext, HKMA als offizielle Quellen übernommen; UAB-,
   CloudFront-, S3-, sg-zertifikate-, gruppomps-, GlobeNewswire- und
   publispeak-Ablagen zur Entscheidung.
2. **Portal-Abgrenzung:** Hermès `cld.bz` 2016/2017 und Orange
   Klimatkollen 2022/2023 (§5.3) – bei strenger Auslegung fielen je 2 weitere
   Jahre je Tabelle weg.
3. **ESEF-Schatten** (§7): `de/firma`-Dateien werden bei ESEF-Quelle zur
   Laufzeit nicht nachgeladen.
4. **Unerklärte Umsatz-Abweichungen (CSV übernommen):** Vinci ESEF-Umsatz
   +1,0–1,2 %; Engie ESEF-Umsatz 2020 −20,5 % (44.306 vs. 55.751); Orange
   ESEF-Umsatz 2022/2023 −10,0/−10,1 %.
5. **ESEF-`aktien_verw` defekt** bei Société Générale, Engie und Orange –
   ohne Auswirkung (CSV-Werte verwendet), aber Hinweis auf die
   ESEF-Datenqualität bei diesen Firmen.
6. **EssilorLuxottica 2024-Bilanz nur restated; Saint-Gobain OCF/Capex 2025
   aus der FCF-Brücke abgeleitet** – im URD 2025 zu prüfen.
7. **Mapping-Lücken** wie im deutschen Import (Einbau-Vorbereitung §3):
   EBIT_bereinigt, beide FCF-Felder, Leasing, Nettoverschuldung,
   Sonderdividende, Ex-/Zahltag, Quelle/Hinweis je Zeile haben kein
   Repo-Gegenstück und bleiben im Staging; `aktien_verw`/`eps_verw` tragen
   unverwässerte CSV-Werte (bekannter Definitionsbruch).
8. **`aktienrueckkauf`-Konvention:** Paket B folgt Paket 5 (volle Reihe inkl.
   Nulljahre). Die Paket-10-Dateien (MLP/MUX/PAT) enthalten dagegen nur
   Nicht-Null-Jahre – Inkonsistenz zwischen den Buildern, hier vermerkt.

## 9. Verifikation (per Skript, vor der Rückgabe)

- Alle 10 Firmendateien + Staging: gültiges JSON; Top-Level-Reihenfolge wie
  BOSS.DE.json (`n, isin, land, sektor, gj, w, std, quelle, url, k, belege,
  abgerufen, human_review`); `k`-Schlüssel in BOSS/Paket-5-Reihenfolge;
  `belege` deckt genau die vorhandenen Reihen ab; kein FFO.
- **Unabhängige Nachrechnung:** Jede Reihe wurde aus den CSVs neu abgeleitet
  (Mio. × 1.000.000, Aktien Mio. × 1.000.000, Dividende + Sonder) und mit der
  Firmendatei verglichen – **keine Abweichungen** (außer den bewusst
  weggelassenen Portal-Punkten, §5.1, und ohne übernommene Repo-Punkte, §4).
- **Staging-Audit:** 200 Zeilen inhaltlich verbatim gegen die CSVs geprüft
  (100 Finanzdaten + 100 Bilanz/GuV, 10 Firmen).
- **Portal-Drop-Audit:** Kein Punkt aus EL 2016/2024/2025 oder LR 2024/2025
  in einer Firmendatei; alle 5 Jahre im Staging enthalten.
- **Stichproben:** Hermès Dividende 2023 25,00 / 2024 26,00; Engie 2018 1,12;
  Orange 2020 0,90; Société Générale ohne Umsatz/EBIT; Saint-Gobain ohne
  Ausschüttung 2025; EssilorLuxottica/Legrand letzter Punkt 2023-12-31;
  negative Rückkäufe EL 2018 −15 Mio. / LR 2017 −1,8 Mio.; Orange Rückkäufe
  2017–2025.
- **Zeilenzahlen:** 200 Staging-Zeilen, 10 Firmendateien, 226 Reihen,
  2.095 Punkte, 104 weggefallene Portal-Punkte.

## 10. Dateien

- `data/de/firma/DG.PA.json`, `EL.PA.json`, `ENGI.PA.json`, `BN.PA.json`,
  `GLE.PA.json`, `RMS.PA.json`, `LR.PA.json`, `SGO.PA.json`, `ORA.PA.json`,
  `PUB.PA.json`
- `cac40-paket-b.json` (Staging)
- `cac40-paket-b-bericht.md` (dieser Bericht)
