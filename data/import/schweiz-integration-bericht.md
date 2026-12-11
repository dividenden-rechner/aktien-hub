# Schweiz-Einbau (SMI, 20 Firmen) – Integrationsbericht

Stand: 2026-12-11, Klon `~/workspace/aktien-hub-clone` auf main `59917586` („Dividenden-Termine aktualisiert").
Lokal gebaut unter `~/workspace/aktien-hub-recherche/europa/schweiz/einbau/`. Kein Push, kein Branch, kein PR, kein Merge.

## 1. Was gebaut wurde

| Teil | Anzahl |
|---|---|
| Firmendateien `data/de/firma/*.SW.json` | 20, **2.099 Reihenpunkte** (CH-01: 1.194, CH-02: 905) |
| Staging `data/import/schweiz-paket-ch-0X.json` | 2 Dateien, 226 Zeilen (120 + 106) |
| `data/de/firma/_index.json` | 99 → **119 Einträge** (0 geändert, 0 entfernt, 20 hinzugefügt) |
| Snapshots `data/firma-ansicht/*.SW.json` | 20 (3 neu, 17 geändert) |
| Vorrang-Einträge / Code-Änderungen | **0** – `_vorrang.json` bleibt bei 40, keine JS/PY-Änderung |

Währungen je Datei wie berichtet: CHF 9, USD 10, EUR 1 (Richemont). Sonderdividende in
`dividende_je_aktie` hineingerechnet. `sektor` in allen 20 Dateien leer (Branche nur im Staging,
wie bei Asien). Alle 20 Dateien `human_review: pending`.

PR-Inhalt wäre: 20 Firmendateien + 2 Staging-JSONs + `_index.json` + 20 Snapshots +
Integrationsbericht = **44 Dateien**.

## 2. SMI-Zusammensetzung gegen SIX geprüft – ERLEDIGT

Geprüft am 2026-12-11 (Datei `smi-zusammensetzung-six-pruefung.md`): Die 20 Unternehmen sind
per 11.12.2026 korrekt im SMI. Swisscom, Kühne+Nagel, Sonova korrekt ausgeschlossen.
Änderungen bestätigt: 21.09.2026 Galderma/Sandoz rein, Swisscom/Kühne+Nagel raus
(SIX-Mitteilung 08.07.2026); Sept. 2025 Sonova raus; Juni 2025 Amrize per Spin-off rein.

**Eine Korrektur war nötig – Roche:** Die Genussscheine (ROG, ISIN CH0012032048) wurden am
17.03.2026 1:1 in Partizipationsscheine umgetauscht (neues Kürzel **ROP**, neue ISIN
**CH1499059983**, gleiche Dividende). Belegt durch Roche selbst (HV-Beschluss 10.03.2026,
Investor Update 16.03.2026, Eurex-Mitteilung 04.03.2026) und die SIX-Indexmitteilung 2026
(„ROCHE PS CH1499059983"). Die Recherche-CSVs führen noch ROG/CH0012032048 (unverändert
gelassen). Die Firmendatei heißt **ROP.SW.json** mit ISIN CH1499059983; der Umtausch ist im
Staging vermerkt. Der alte Snapshot ROG.SW.json (boerse.de, Genussscheine) bleibt auf main
bestehen und ist von diesem Einbau unberührt (Simulation: identisch).

## 3. Dateinamen und Ladeweg

- Regel: `data/de/firma/<Ticker>.SW.json` – `.SW` ist die im Repo etablierte Schweizer
  Kennzeichnung (boerse.de 20/20, Kennzahlen `werte` 20/20, Snapshots 18/20, Slugs 18/20,
  Kurse 20/20; ESEF-Präzedenz `DSFIR.SW.json`/`TEMN.SW.json`).
- Ablage `data/de/firma/` (nicht `data/esef/firma/`): CAC-Präzedenz für handrecherchierte
  Dateien, Kennzahlen-Vorrang des de-Zweigs, Seitengarantie für dividendenlose Firmen
  (wichtig für Amrize).
- Keine Ticker-Kollisionen: Keine `.SW`-Firmendatei existierte; nackte Schlüssel `NVS`/`UBS`
  (SEC-ADRs) und `CFR` (Cullen/Frost Bankers, US-Bank) sind andere Schlüssel und shadowen
  nichts. `CFR.SW.json` (Richemont) berührt die Cullen/Frost-Seite nicht.
- Vorrang: **0 Einträge nötig.** Alle 20 haben als einzigen Sammeldatei-Eintrag boerse.de
  (`quelle` beginnt mit `boerse.de`); die eigene Datei gewinnt je Geschäftsjahr ohne
  Listeneintrag (JS `firmaNachladen` Z. 120, PY `firmen_daten` Z. 125–126).
- Neu vs. ersetzt: **20/20 neu als Dateien** (keine Schweizer Firmendatei existierte).
  Inhaltlich ersetzen 18 davon eine heutige boerse.de-Anzeige; **UBSG.SW und AMRZ.SW sind
  auch in der Anzeige neu** (weder Snapshot noch Slug noch Seite bisher).

## 4. Simulation – PASS

`verify-run.log` (Skript `simuliere-einbau-ch.py`, Vorbild Asien-Skript, echte
`build_firma_ansicht`-Module): Universum 3.493 Ticker, **geändert = exakt die 20 Ziele,
unverändert = 3.473**. Alle 20 zeigen die neue Datei (Werte + Quelle je Geschäftsjahr
geprüft). Regression identisch: AI.PA (234 Pkt.), BOSS.DE (233), DSFIR.SW (86), TEMN.SW
(107), ROG.SW (103), alle 40 Vorrang-Ticker, alle übrigen 318 boerse.de-Ticker.

Bekanntes Verhalten (kein Fehler, wie Swire 2010–2015 bei Asien): boerse.de füllt fehlende
Jahre – meist 2019, bei AMRZ.SW 2021–2023, bei GALD.SW 2021–2022. Anzeige z. B. ABBN.SW
161 Punkte (Datei 137 + Fallback 2019).

## 5. Snapshots – 3 neu, 17 geändert, 0 ausgeschlossen

Gebaut mit der echten `schreiben()` aus dem Klon-Toolstand, explizite 20er-Firmenliste
(`snapshots-ch.md`, Skript `build-snapshots-ch.py`).

| Status | Ticker |
|---|---|
| Neu | AMRZ.SW (81 Pkt.), ROP.SW (134 Pkt.), UBSG.SW (116 Pkt.) |
| Geändert | ABBN.SW 112→161, ALC.SW 113→152, CFR.SW 88→154, GALD.SW 79→98, GEBN.SW 113→164, GIVN.SW 113→131, HOLN.SW 112→148, LOGN.SW 99→151, LONN.SW 113→170, NESN.SW 113→159, NOVN.SW 103→155, PGHN.SW 73→81, SDZ.SW 73→136, SIKA.SW 93→135, SLHN.SW 56→118, SREN.SW 56→101, ZURN.SW 56→125 |
| Ausgeschlossen | keine – kein Snapshot wird leer oder verliert Daten (kein BKH/CPB-Fall) |

Hinweise: Bei allen 17 geänderten Snapshots unterscheidet sich auch der kz-Teil – nicht
wegen der neuen Firmendateien, sondern weil die alten Snapshots kz vom 08.12.2026 tragen
und `kennzahlen.json` inzwischen Stand 10.12.2026 hat (kleine FX-/Kurs-Änderungen).
**kz fehlt bei 1 Ticker: ROP.SW** (kein Eintrag in `data/kennzahlen.json`; ROG.SW hat
einen). Alle anderen 19 haben kz.

## 6. Korrekturen bei der Integration

1. **Roche ROP/CH1499059983** (s. Abschnitt 2) – einziger Eingriff gegenüber den CSVs.
2. **Geberit EBIT 2022 = 755,0** und **Lonza Ergebnis 2025 = 949** – aus den reparierten
   CSVs übernommen (Drittquelle beim Geberit-EBIT hatte recht; Lonza-Drittquelle war
   falsch). Keine weiteren Wertkorrekturen.
3. Keine EBITDA-Key-Korrektur nötig (anders als bei Asien, +38 Punkte dort).

## 7. Offene Punkte für Der

1. **kennzahlen.py nach dem Einbau laufen lassen** (ROP.SW braucht einen kz-Eintrag; die
   19 anderen bekommen dann Kennzahlen aus den neuen Dateien statt aus dem boerse.de-Stand).
2. **boerse.de-Fallback-Jahre in der Anzeige** (meist 2019; AMRZ 2021–2023, GALD 2021–2022):
   Sollen sie stehen bleiben („Wir nehmen alles" wie bei Asien) oder soll die Anzeige auf
   2020–2025 eingegrenzt werden? Entscheidung wie bei Asien nötig.
3. **Fremdablagen-Akzeptanz:** Euroland 6+7 Zeilen (CH-01, Sika 2020/2023, Givaudan
   2020–2023 – Originale lägen inzwischen vor) und EQS 5 Zeilen (CH-02, Partners Group) –
   wie bei den deutschen Paketen, Entscheidung offen.
4. **Partners Group:** GB 2020/2025 nicht abrufbar (Cloudflare-blockiert, GB 2025 nur
   Quartr-Kopie); Bilanz/Cashflow/Schulden/EK/Aktien 2021–2025 leer, EQS-Korrekturen
   2022/2023 (EBIT 1.132/1.193) offen. Datei mit 37 Punkten die dünnste.
5. **Sandoz/Galderma Bilanz 2025 fehlt** (FR2025 nicht abrufbar); Holcim 2020–2023
   FinSch/Leasing/Aktien leer; Richemont EPS 2024/2025 + Abschreibungen leer.
6. **7 ISINs nur marktlistenbestätigt** (Swiss Re, Holcim, Partners Group, Alcon, Logitech,
   Sandoz, Amrize).
7. **Novartis Nettoverschuldung 2024:** berichtet 16.100 vs. berechnet 13.263 (ca. 1.034
   ungeklärt).
8. **Split-Basis (Air-Liquide-Klasse)** weiter offen; keine Splits 2020–2025 bei den
   Schweiz-Firmen belegt.
9. **Slugs/Seiten fehlen für UBSG.SW und AMRZ.SW** (kein Slug, kein Snapshot, keine Seite);
   `data/firmen-slugs.json` enthält 0/20 der neuen `.SW`-Ticker als neue Einträge – die
   18 bestehenden Slug-Einträge (z. B. `ROG-SW`, `NESN.SW`) verweisen auf die alten
   boerse.de-Seiten. Statische Seiten für die 20 sind Folgearbeit (wie bei Asien).
   Nebenbefund: Nestlé-Slug lautet im Repo `nestl` (Tippfehler) – NICHT stillschweigend
   umbenannt.
10. **Dividenden-Währung vs. Berichtswährung:** Bei fast allen Firmen ist die Dividende in
    einer anderen Währung deklariert als die Berichtswährung (Richemont CHF vs. EUR,
    Swiss Re CHF 2020–2024 bzw. USD 2025, Alcon/Sandoz/Galderma CHF vs. USD, Logitech CHF
    deklariert, in USD je Aktie) – wie berichtet übernommen, keine Umrechnung; Hinweise im
    Staging.

## 8. Vorfall (geklärt)

Während der Simulationsarbeit stand der Klon kurzzeitig mit einer modifizierten
`data/de/firma/_index.json` (119-Einträge-Version) im Working Tree, obwohl alle Skripte
nur in `einbau/` bzw. `/tmp` schreiben. Der Simulations-Agent hat die Datei per
`git checkout` wiederhergestellt; der Klon ist verifiziert sauber (`git status` leer,
HEAD 59917586). Der Mechanismus der zwischenzeitlichen Änderung ist nicht erklärbar –
möglicherweise schrieb ein anderer Prozess (Sync/weiterer Agent) in den Klon. Die
Einbau-Datei (119 Einträge) ist unberührt; Simulations- und Snapshot-Ergebnisse hängen
nicht von `_index.json` ab.

## 9. Dateien im Einbau-Ordner

- `data/de/firma/*.SW.json` (20), `data/de/firma/_index.json` (119 Einträge)
- `data/import/schweiz-paket-ch-01.json` (120 Zeilen), `data/import/schweiz-paket-ch-02.json` (106 Zeilen)
- `data/firma-ansicht/*.SW.json` (20 Snapshots)
- `schweiz-integration-bericht.md` (dieser Bericht), `verify-run.log`, `snapshots-ch.md`
- `ladeweg-analyse.md`, `smi-zusammensetzung-six-pruefung.md` (im Ordner `europa/schweiz/`)
- Build-Skripte: `build_paket_ch01.py`, `build_paket_ch02.py`, `build-index-ch.py`,
  `simuliere-einbau-ch.py`, `build-snapshots-ch.py`
