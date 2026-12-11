# Integrationsbericht: Asien Top 50 – Einbau ins Aktien-Hub-Repo

Stand: 2026-12-11. Lokaler Build unter `~/workspace/aktien-hub-recherche/asien/einbau/`.
Kein Push, kein Branch, kein PR, kein Merge. Klon-Stand: `76ba1031` (unverändert,
`git status` leer).

## 1. Umfang

- **50 Firmendateien** unter `einbau/data/asien/firma/*.json`, **9.107 Reihenpunkte**
  (nach EBITDA-Korrektur, s. Abschnitt 5).
- **5 Staging-JSONs** unter `einbau/data/import/asien-paket-0X.json`
  (Paket 1: 200 Zeilen, Paket 2: 182, Paket 3: 188, Paket 4: 198, Paket 5: 200;
  je 10 Firmen; alle Zeilen 2016–2025 inkl. aller Fremdablagen-Zeilen –
  Der: „Wir nehmen alles").
- **50 Snapshots** unter `einbau/data/firma-ansicht/*.json` (49 neu, 1 geändert).
- Vorrang-Mechanismus (nur 0019.HK): `einbau/data/de/firma/_vorrang.json`
  (39 → 40 Einträge), `einbau/assets/firma-ansicht.js`,
  `einbau/tools/build_firma_ansicht.py`, Diff in `einbau/vorrang-diff.txt`.
- Belege: `einbau/ladeweg-analyse.md`, `einbau/verify-werte.md`,
  `einbau/verify-run.log`, `einbau/snapshots-50.md`,
  je Paket `einbau/paket-0X-build-bericht.md`.

### Punktzahlen je Paket (nach Korrektur)

| Paket | Dateien | Punkte | Neu / Ersetzt |
|---|---|---|---|
| Asien-1 | 10 | 1.972 | 4 neu / 6 ersetzt |
| Asien-2 | 10 | 1.481 | 2 neu / 8 ersetzt |
| Asien-3 | 10 | 1.902 | 4 neu / 6 ersetzt |
| Asien-4 | 10 | 1.941 | 5 neu / 5 ersetzt |
| Asien-5 | 10 | 1.831 | 1 neu / 9 ersetzt |
| **Gesamt** | **50** | **9.107** | **16 neu / 34 ersetzt** |

### Neue Dateien (16)

0005.HK, 0941.HK, 0883.HK, 1211.HK, 688825.SS, 300750.SZ, PDD, 0300.HK,
2899.HK, 688256.SS, 300308.SZ, 9633.HK, 9999.HK, 6030.HK, 002371.SZ, 0728.HK.

### Ersetzte Dateien (34)

Alle übrigen 34 – die neuen Dateien enthalten nur die recherchierten Werte,
kein Merge mit den alten dünnen Dateien. Wichtigste Ersetzung:
**0019.HK (Swire)** – die alte Datei war falsch, nicht nur dünn
(Umsatz 2016–2021 ca. 11–16 Mrd. HKD statt 62–95 Mrd. HKD); neue Reihe
2016–2025: 62.389 / 80.289 / 84.606 / 85.652 / 80.032 / 90.802 / 91.169 /
94.823 / 81.969 / 90.467 Mio. HKD. SPD Bank ist der einzige Fall mit weniger
Punkten als vorher (87 → 75), weil die alte Datei Bank-Sonderregel-Werte
(Umsatz, `eps_ber`) enthielt, die in den CSVs bewusst leer sind.

### Währungen (w-Feld)

CNY 44 (RMB → CNY vereinheitlicht, nur Schreibweise), USD 3 (HSBC, AIA, SMIC),
HKD 3 (Swire, BOC Hong Kong, HKEX). **PDD: CNY statt USD** – der Bau-Auftrag
sagte USD, aber die CSVs weisen CNY aus und das 20-F berichtet in RMB
(USD nur Convenience-Translation). Korrigiert per Beleg, nicht per Entscheidung.

## 2. Ladeweg und Vorrang (nur 0019.HK)

Asien-Firmendateien werden **direkt** gelesen: live per `firmaNachladen`
(`assets/firma-ansicht.js` Z.118–126, Suchreihenfolge de → esef → asien →
americas) und im Build per `firmen_daten`/`einzeldatei`
(`tools/build_firma_ansicht.py` Z.110–135 / 79–86).
`data/asien/fundamentals.json` ist nur Zweitquelle (5 Firmen, erzeugt von
`tools/build_asien_fundamentals.py` aus `asia-equity-hub/reports/history/`,
nicht aus `data/asien/firma/`; manueller Lauf, Stand 2026-11-18).

**Shadowing: 1 von 50.** Nur 0019.HK steht in einer Sammeldatei
(`data/asien/fundamentals.json`, 104 Punkte, Quelle „Geschäftsbericht (PDF)").
SEC/ESEF/boerse.de enthalten 0 von 50 (exakter Ticker). Beinahe-Treffer ohne
Wirkung: BABA (SEC-ADR ≠ 9988.HK), 002594.SZ (BYD A ≠ 1211.HK).

**Mechanismus (vorbereitet, nicht im Klon angewendet):** `"0019.HK"` als 40.
Eintrag in `data/de/firma/_vorrang.json` + je eine Code-Zeile: JS Z.122
`vorrang?["de"]` → `["de","asien"]`, PY Z.116
`lade("data/de/firma/...")` → `... or lade("data/asien/firma/...")`
(jeweils mit Kommentar-/Docstring-Anpassung, s. `vorrang-diff.txt`).
Das bloße Eintragen in die Liste reichte nicht, weil der Vorrang-Zweig heute
nur unter `de/` sucht. **PDD bewusst nicht aufgenommen** (nur latentes Risiko,
falls PDD je in SEC auftaucht).

**Swire-Merge-Semantik nach dem Einbau:** Neue Datei gewinnt je Geschäftsjahr
2016–2025; die Sammeldatei füllt nur fehlende Jahre/Reihen: 2010–2015
(Umsatz, Gewinn, Eigenkapital, Dividende je Aktie), `eps_ber` komplett
(neue Datei hat die Reihe nicht), `schulden_kurz` 2024–2025. Anzeige Swire:
104 → 272 Punkte. 13 abweichende Werte (z. B. Umsatz 2020: 80.312 → 80.032
Mio.) gehen zugunsten der neuen Datei aus.

## 3. Simulation (Pflicht) – PASS

Skript `einbau/simuliere-einbau.py`, Log `einbau/verify-run.log`.
Universum 2.548 Ticker (Sammeldateien + alle de/asien-Firmendateien + 50 Ziele),
verglichen mit den echten Modulen aus `tools/build_firma_ansicht.py`
(VORHER Klon vs. NACHHER geänderte Fassung):

- **Geänderte Ticker: exakt 50 = die 50 Ziele. Unverändert: 2.498.**
  Keine bestehende Firma (de/US/CAC) ändert sich.
- Alle 50 zeigen nachher die neue Datei (Quelle + Punktzahl je Ticker geprüft,
  9.107 Punkte gesamt). Swire Umsatz 2016 = 62.389.000.000 ✓.
- Regression: AI.PA (CAC) und 0001.HK (Nicht-Vorrang-Asien) identisch; alle
  39 CAC-Vorrang-Ticker und alle 5 Asien-Sammeldatei-Ticker außer 0019.HK
  identisch.

## 4. Snapshots (nur die 50 Ziel-Firmen)

Gebaut mit `einbau/build-snapshots-50.py` (echte `build_firma_ansicht`-Funktionen
über ein Overlay, kein Voll-Lauf): **49 neu, 1 geändert (0019.HK:
sec 104 → 272 Punkte, Quelle jetzt die neue Datei).** Kein Kursrauschen
mitgenommen. kz (aus `data/kennzahlen.json`, Klon-Stand) vorhanden bei 34,
**fehlt bei 16** (0005.HK, 002371.SZ, 0300.HK, 0728.HK, 0883.HK, 0941.HK,
1211.HK, 2899.HK, 300308.SZ, 300750.SZ, 6030.HK, 688256.SS, 688825.SS,
9633.HK, 9999.HK, PDD) – `tools/kennzahlen.py` muss nach dem Einbau separat
laufen (nicht Teil dieses Builds).

## 5. Korrekturen bei der Integration (nicht in den Paket-Berichten)

1. **EBITDA-Key (8 Dateien, +38 Punkte, 9.069 → 9.107).** CAC-Präzedenz,
   verifiziert an TTE.PA.json (`ebitda_ber` = EBITDA_bereinigt 40555, 2025)
   und AI.PA.json (`ebitda` = EBITDA_ausgewiesen 8145.1, 2025):
   ausgewiesen → `ebitda`, bereinigt → `ebitda_ber`. Vor der Korrektur
   führten 5 Dateien ausgewiesenes EBITDA unter `ebitda_ber`
   (0700, 0728, 0941, 0981, 1276 = 44 Punkte) und HKEX/WuXi fehlte das
   ausgewiesene EBITDA. Korrigiert per Skript `einbau/fix-ebitda.py`,
   danach Vollprüfung der ebitda/ebitda_ber-Reihen: 0 Probleme.
   Hinweis: Der Paket-4-Builder hatte „EBITDA_ausgewiesen nur im Staging"
   als Regel genommen – das war falsch gegen die CAC-Konvention.
2. **land → Domizil-ISO (3 Dateien).** Xiaomi, SMIC und PDD von CN auf KY
   (Kaiman-Inkorporation primärquellenseitig belegt: Xiaomi HKEX-Mitteilung/
   GB 2025, SMIC SEC 20-F, PDD SEC 20-F Cover „Cayman Islands").
   Die Unternehmenstabelle führt Xiaomi/PDD unter Sitzland „China"
   (operativer Sitz); `land` folgt hier der Domizil-Konvention wie bei
   Tencent/Alibaba/Meituan/NetEase. Land-Verteilung jetzt: CN 36, KY 7, HK 6, GB 1.
3. **std → „CAS (China Accounting Standards)" (3 Dateien).** 002371.SZ,
   300308.SZ, 601166.SS von „CAS" auf die Langform – alle 48 SZ/SS-Dateien
   im Klon verwenden die Langform.
4. `sektor` in allen 50 Dateien leer (Branche nur im Staging) – so gelassen.
5. `gj` 2025-12-31 bei 49 Dateien, 2025-03-31 bei Alibaba (korrekt).

Verifikation der Werte (eigener Skript, `einbau/verify-werte.py`,
Bericht `einbau/verify-werte.md`): 9.079 gemappte CSV-Werte geprüft,
vor dem EBITDA-Fix 8 Abweichungen (alle EBITDA, s. Punkt 1), sonst 0.
Staging-Zeilen 200/182/188/198/200, je 10 Firmen. Alle Dateien parsen,
Reihen sortiert, keine Doppel-Stichtage, belege-Keys = k-Keys.

## 6. Fremdablagen (von Der akzeptiert, „Wir nehmen alles")

Zeilen je Tabelle: Paket 2: 3 (BOC/ABC/CMB 2022); Paket 3: 9
(BoCom 2018/2019 BankTrack, 2020/2021/2023 HKMA, Sinopec 2016/2017/2023
financialreports.eu/RNS, zusätzlich Yangtze Power 2024 LSE-RNS);
Paket 4: 1 (CITIC Bank 2023 HKMA); Paket 5: 8 (SPD 2020/2021 LSE-RNS,
SPD 2022–2025 HKMA, China Telecom 2024 Staging, CPIC 2022 LSE-RNS).
Hinweis Paket 2: In den 3 Zeilen nennt die Quelle-Spalte HKEXnews-Adressen,
gelesen wurde laut Notizen über die Spiegel.

## 7. Offene Entscheidungen für Der

1. **AIA: Dividende in HKD, Ausschüttung in USD** – passt das so in die
   Repo-Struktur? (Analog offenes USD-Thema TotalEnergies.)
2. **Swire 2010–2015:** Die Jahre bleiben per Sammeldatei-Fallback in der
   Anzeige (s. Abschnitt 2). Entfernung nur mit Entscheidung + Änderung an
   `tools/build_asien_fundamentals.py` (sonst stellt der nächste Lauf den
   Eintrag wieder her).
3. **Split-Basis (Air-Liquide-Klasse):** EPS/Dividende auf heutige Aktienzahl
   umgerechnet, Aktienzahl historisch – betrifft Zhongji/WuXi/NAURA
   (WuXi 2016 EPS × Aktien −55,8 %), Luxshare/Hengrui, Swire A/B-Gattungen,
   Cambricon-Umwandlung 4,9 je 10 (08.05.2026, Faktor 1,49). Nichts still
   geändert; Der muss entscheiden, ob die Aktienzahl auch umgerechnet wird.
4. **ISINs:** CXMT keine ISIN (Feld leer); Hengrui A- und H-Aktien angeblich
   gleiche ISIN (CNE100006XS6) – gegenprüfen; SMIC nur aus HKEX-Index-
   Factsheets; Sinopec CNE1000002Q2 aus der alten dünnen Datei übernommen
   (nicht aus der Recherche); Paket 4: 6 ISINs nur marktlistenbestätigt
   (CITIC Bank, CITIC Securities, Industrial Bank, NAURA, WuXi, NetEase).
5. **PDD als 41. Vorrang-Eintrag?** Nur latentes Risiko (SEC-Eintrag unter
   gleichem Ticker möglich); nicht aufgenommen, bis dahin beobachten.
6. **kennzahlen.py-Lauf nach dem Einbau** (16 Ticker ohne Eintrag, 34 veraltet).
7. **`data/asien/firma/_index.json` kennt keine HK/CN-Ticker** (nur 307 JP/KR).
   Die Hub-Suche findet die 50 darüber nicht, obwohl ihre Seiten Daten zeigen
   – Index ergänzen oder Suche auf direkten Lookup umstellen (eigener
   Folge-Schritt, nicht Teil dieses Builds).
8. **NetEase: Dividende in USD, Rest in RMB** (wie TotalEnergies).
9. Weitere Punkte aus den Paket-Notizen (nur vermerkt): HKEX liquide Mittel
   nur Corporate Funds (Treuhand/Clearing separat); Nongfu liquide Mittel
   inkl. Termineinlagen > 3 Monate; Moutai-Rückkäufe berichts intern
   widersprüchlich; BOC-Lücken 2016–2018; SPD-Lücken 2016–2021; Xiaomi 2025
   nur aus Ergebnisankündigung; Ex-/Zahltage großteils leer (in HK-Berichten
   nicht datiert); nächste Berichte/HVs 2027 überwiegend nur erwartet.

## 8. Nächste Schritte nach Freigabe

1. PR mit: 50 Firmendateien (`data/asien/firma/`), 5 Staging-JSONs
   (`data/import/asien-paket-0X.json`), `_vorrang.json` (40 Einträge),
   `assets/firma-ansicht.js`, `tools/build_firma_ansicht.py`,
   50 Snapshots (`data/firma-ansicht/`), dieser Bericht.
   (Dateien liegen unter `einbau/` in Repo-Struktur vor und können 1:1
   übernommen werden.)
2. Nach dem Merge: `tools/kennzahlen.py` laufen lassen (16 neue Einträge,
   34 Aktualisierungen), JS-Versionsnummer hochzählen
   (`firma-ansicht.js?v=...` in `aktien-hub/index.html` und
   `tools/build_firma_ansicht.py`).
3. Folge-Thema (separat): `_index.json` um HK/CN ergänzen (s. Punkt 7.7).
