# CAC-40-Einbau: Integrationsbericht

Stand: 2026-12-10. Repo-Stand geprüft gegen `main` @ `400e4eb5` (später auch per
Simulation live von `main` gelesen). **Nichts wurde ins GitHub-Repo geschrieben.**
Alle Dateien liegen lokal unter `~/workspace/aktien-hub-recherche/cac40/einbau/`
und sind spiegelbildlich zum Repo abgelegt, damit der PR sie 1:1 übernehmen kann.

## 1. Die gewählte Lösung (kurz)

**Gezielte Vorrangliste statt globaler Prioritätsänderung.**

Neue Datei `data/de/firma/_vorrang.json` mit genau 39 Tickern (alle CAC-40-Firmen
außer Thales). Nur für diese Ticker lädt `firmaNachladen()` in
`assets/firma-ansicht.js` die eigene Firmendatei unter `data/de/firma/` **vor**
SEC/ESEF/Asien/boerse.de. Die eigene Datei gewinnt je Geschäftsjahr, die
Sammeldatei füllt nur fehlende Jahre/Reihen (genau die Zusammenführung, die es
für boerse.de-Firmen heute schon gibt). Alle anderen Firmen laufen durch den
unveränderten alten Code – per Simulation bewiesen: **0 Änderungen bei 107
bestehenden Firmen.**

Dazu die gleiche Logik als Python-Spiegel in `tools/build_firma_ansicht.py`
(`firmen_daten()`), damit die statischen Firmenseiten-Snapshots
(`data/firma-ansicht/<T>.json`) bei der nächsten Neuerzeugung ebenfalls unsere
Werte enthalten. Und 39 neue Einträge in `data/de/firma/_index.json`
(60 → 99 Einträge), damit die 40 Firmen in der Hub-Suche gefunden werden.

Thales (`HO.PA.json`, 0 Punkte, komplett leer) wird **nicht** eingebaut – weder
Datei noch Vorrang- noch Index-Eintrag. Die Anzeige bleibt wie heute
(boerse.de-Eintrag).

## 2. Warum US- und deutsche Zahlen heute funktionieren

`secLoad()` in `assets/firma-ansicht.js` führt zusammen: SEC → ESEF (nur Firmen,
die noch fehlen) → Asien (nur fehlende) → boerse.de (neue Firmen komplett,
vorhandene nur um fehlende Reihen/Jahre ergänzt) → Vorab-Zahlen.
`firmaNachladen()` lädt eine Einzeldatei unter `data/<land>/firma/` nur nach,
wenn die Firma in `secLoad` fehlt **oder** ihre Quelle mit `boerse.de` beginnt.

Geprüft gegen die echten Dateien (SEC 603, ESEF 400, boerse.de 337, Asien 5 Firmen):

| Gruppe | In secLoad? | Warum sichtbar |
|---|---|---|
| US-Firmen (SEC) | nur SEC, keine Einzeldatei | Anzeige = SEC-Eintrag, kein Nachladen nötig |
| Deutsche MDAX/SDAX-Firmen (94 + Probe) | 81 von 102 `data/de/firma/`-Tickern gar nicht in secLoad | Einzeldatei lädt, weil die Firma fehlt |
| DAX-Werte ADS.DE, SAP.DE, SIE.DE u. a. (20 Ticker) | nur in boerse.de, Quelle beginnt mit `boerse.de` | Einzeldatei lädt und gewinnt je Jahr |
| CAC-40-Firmen | **28 von 40 in ESEF** mit Quelle `ESEF` | Einzeldatei wird **nicht** geladen → Schatten |
| CAC-40-Firmen, Rest (12) | nur boerse.de oder gar nicht in secLoad | Einzeldatei lädt schon heute |

Deutsche Zahlen funktionieren also, weil sie in `data/esef/fundamentals.json`
gar nicht vorkommen. Die CAC-Firmen sind die ersten eigenen Firmendateien, die
mit einem ESEF-Eintrag kollidieren.

## 3. Warum die globale Prioritätsänderung verworfen ist

Eine globale Änderung („eigene Datei schlägt immer ESEF") scheidet aus, weil
**drei bereits funktionierende Firmen** dadurch andere angezeigte Werte bekämen
(alle drei geprüft, Dateien gelesen):

- **BFSA.DE (Befesa, Muse Paket 7):** hat eine eigene Datei
  (`quelle: Muse Paket 7 …`, 22 Reihen) **und** einen ESEF-Eintrag. Heute zeigt
  die Seite ESEF. Globaler Vorrang würde auf die Muse-Werte umschalten.
- **SRT3.DE (Sartorius, handgebaute Datei aus Geschäftsberichten, 19 Reihen):**
  boerse.de-Eintrag mit Quelle `boersengefluester.de, Cashflow aus Aggregator`
  (nur 5 Reihen). Der Regex `/^boerse\.de/` erfasst `boersengefluester.de`
  **nicht** – die Datei wird heute nicht geladen. Globaler Vorrang würde die
  Anzeige von 5 auf 19 Reihen ändern.
- **TKA.DE (thyssenkrupp, handgebaute Datei aus Geschäftsberichten, 18 Reihen):**
  gleicher Fall, boerse.de-Eintrag nur `eps_verw` (1 Reihe), Quelle
  `boersengefluester.de`.

Das ist genau die harte Vorgabe: Eine funktionierende Firma darf sich nicht
ändern. Die drei Firmen sind deshalb **absichtlich unverändert** gelassen.
Nebenbemerkung (nicht geändert, nur zur Kenntnis): Bei SRT3.DE und TKA.DE
liegt heute eine reiche, aus Geschäftsberichten gebaute Datei im Repo, die
wegen des Regex nicht angezeigt wird – das ist ein vorbestehender Zustand,
keine Folge dieses Einbaus. Ob Der das separat beheben will, ist eine eigene
Entscheidung.

## 4. Warum die anderen Alternativen ausscheiden

- **(b) Die 28 CAC-Firmen aus `data/esef/fundamentals.json` löschen:** Die Datei
  wird von `tools/esef_fundamentals.py` (feste Firmenliste `FIRMEN`, Quelle
  filings.xbrl.org) neu erzeugt – handgelöschte Einträge wären beim nächsten
  Lauf wieder da. Außerdem würden die Firmen damit auch aus dem ESEF-Universum
  (`data/esef/firma/`, Europa-Hub) verschwinden. Kein sauberer Mechanismus,
  keine Ausschlussliste im Erzeugerskript vorhanden.
- **(c) Dateien unter `data/esef/firma/` ablegen:** `firmaNachladen()` kehrt bei
  Quelle `ESEF` vor jedem Dateizugriff zurück – der Ablageort ändert daran
  nichts. Zudem werden `data/esef/firma/`-Dateien von `tools/esef_universum.py`
  erzeugt und würden überschrieben.
- **Nur die 12 Dateien einbauen, die heute schon laden:** Würde 28 Firmen
  (darunter LVMH, Airbus, Sanofi, BNP Paribas, Kering) unsichtbar lassen und
  widerspricht Ders Vorgabe, dass der Einbau im System auch wirklich
  funktionieren muss.

## 5. Geänderte und neue Dateien (PR-Umfang)

Spiegelbildlich zum Repo unter `einbau/` (bestehende 40 Firmendateien, 4 Stagings
und 4 Berichte bleiben wie gebaut; `HO.PA.json` bleibt lokal und geht **nicht**
in den PR):

| Datei im Repo | Änderung |
|---|---|
| `assets/firma-ansicht.js` | `firmaNachladen()` + neue Funktion `vorrangLaden()` (s. §6). Sonst unverändert. |
| `tools/build_firma_ansicht.py` | `firmen_daten()` + neue Funktion `vorrang_liste()` (gleiche Logik, Python-Spiegel). Docstring ergänzt. |
| `data/de/firma/_vorrang.json` | **Neu.** JSON-Array mit 39 Tickern (alle CAC außer HO.PA). Einziger Schalter. |
| `data/de/firma/_index.json` | **Neue Fassung:** 60 alte Einträge unverändert + 39 CAC-Einträge `[Name, ISIN, Land, gj]` aus den Firmendateien (EL.PA und LR.PA mit `gj 2023-12-31`, weil ihre Dateien nur bis 2023 reichen; RI.PA mit `2025-06-30`). |
| `data/de/firma/<TICKER>.PA.json` (39) + `MT.AS.json` | Neu, wie gebaut (7.778 Punkte abzüglich Thales = 7.778, da HO 0 Punkte hat). |
| `data/import/cac40-paket-a.json` … `-d.json` + `cac40-paket-a-bericht.md` … `-d-bericht.md` | Neu, wie gebaut (je 10 Firmen, 200 Zeilen). |

## 6. Der Fix im Detail

`assets/firma-ansicht.js`, Funktion `firmaNachladen()` – der Diff ist zwei Zeilen
plus eine kleine Hilfsfunktion:

```js
let VORRANG=null;
function vorrangLaden(){if(VORRANG)return VORRANG;const v=Math.floor(Date.now()/864e5);
  return VORRANG=fetch(FA_ROOT+"data/de/firma/_vorrang.json?v="+v).then(r=>r.ok?r.json():[]).catch(()=>[]).then(a=>new Set((Array.isArray(a)?a:[]).map(s=>String(s).toUpperCase())))}

async function firmaNachladen(S,sym){if(!S||!S.firmen)return;const t=String(sym).toUpperCase(),o=S.firmen[t];
  const vorrang=(await vorrangLaden()).has(t);
  if(!vorrang&&o&&!/^boerse\.de/.test(o.quelle||""))return;   // <- geändert: nur ein !vorrang&& dazu
  if(!(t in FIRMA)){FIRMA[t]=null;const v=Math.floor(Date.now()/864e5);
    for(const d of (vorrang?["de"]:["de","esef","asien","americas"])){ /* <- geändert: Vorrang lädt nur aus de */
      const r=await fetch(FA_ROOT+`data/${d}/firma/${encodeURIComponent(t)}.json?v=${v}`).catch(()=>null);
      if(r&&r.ok){FIRMA[t]=await r.json().catch(()=>null);if(FIRMA[t])break}}}
  /* Zusammenführung darunter unverändert: eigene Datei gewinnt je Geschäftsjahr,
     Sammeldatei füllt nur fehlende Jahre/Reihen. */
```

Eigenschaften:

- Für Ticker **außerhalb** der Liste ist der Codepfad buchstäblich der alte
  (`!vorrang` ist wahr, Schleife über alle vier Verzeichnisse). Die Simulation
  beweist das, statt es zu behaupten (§7).
- Fehlt die `_vorrang.json` (z. B. alter Stand) oder die Firmendatei, fällt der
  Code auf das bisherige Verhalten zurück – die bisherige Anzeige bleibt.
- Die Liste wird einmal je Seitenaufruf geladen (gecachter Promise), ein
  zusätzlicher kleiner Fetch.
- `tools/build_firma_ansicht.py` spiegelt die Logik: `firmen_daten()` prüft
  zuerst die Vorrangliste (aus derselben `_vorrang.json`), lädt dann
  `data/de/firma/<T>.json` und führt mit `zusammen()` (fehlende Jahre/Reihen)
  zusammen. Firmenseiten (`data/firma-ansicht/<T>.json`) brauchen den Spiegel,
  weil `faStart()` die Snapshot-Daten als `SECP` setzt und `firmaAnsicht()`
  danach `firmaNachladen()` auf dem Snapshot aufruft – der JS-Fix allein würde
  dort zwar auch greifen, aber der Snapshot wäre bei der nächsten
  Neuerzeugung wieder ESEF-lastig.

**Warum die Übersicht die Firmen findet:** Die Hub-Übersichtstabelle wird aus
`data/kennzahlen.json` gespeist (37 von 40 CAC-Tickern sind dort schon drin;
ENX.PA, URW.PA, STLAP.PA fehlen dort – s. Restrisiken). Die Suche nutzt
`firmaIndex()`, das die Indizes ESEF/Asien/Americas/DE zusammenführt, DE zuletzt
(gewinnt bei Konflikten). Im ESEF-Index stehen nur 8 der 40 CAC-Ticker, im
DE-Index bisher keiner – die 39 neuen DE-Einträge schließen diese Lücke. Der
DE-Index wird nach bisheriger Praxis von Hand gepflegt (kein erzeugendes Tool
gefunden; die 60 alten Einträge sind unverändert übernommen).

## 7. Nachweis per Simulation (ausgeführt, nicht behauptet)

Skript: `einbau/verify_integration.py` (Python, liest Repo-Dateien live von
`main`, nur lesend; Cache unter `/tmp/cac40-verify-cache`). Es implementiert
`secLoad()` und `firmaNachladen()` ALT und NEU exakt nach und vergleicht die
angezeigten Firmendaten (alle k-Reihen je Jahr, Währung, Quelle, Name).

Ergebnis (Lauf 2026-12-10, Exit-Code 0):

- **Regression: 0 Änderungen bei 107 geprüften Firmen** – alle 102
  `data/de/firma/`-Ticker plus 5 US-Ticker (AAPL, MSFT, NVDA, AMZN, META).
  Ausdrücklich einzeln geprüft und unverändert: BFSA.DE, SRT3.DE, TKA.DE,
  BOSS.DE, AIXA.DE, ADS.DE, SAP.DE, SIE.DE.
- **CAC: 39/39 Dateien laden und gewinnen.** Jeder Punkt unserer Datei ist in
  der Anzeige enthalten (0 fehlende Punkte bei allen 39). Währung stimmt
  (TTE/STMPA/MT.AS = USD, Rest EUR). Vorher-Quelle: 28× ESEF, 9× boerse.de,
  3× fehlt in secLoad (ENX, FGR, STLAP).
- **Thales (HO.PA):** keine Datei im PR, Anzeige unverändert wie heute.
- **Python-Spiegel:** 46-Ticker-Stichprobe (39 CAC + BFSA/SRT3/TKA/BOSS/AIXA +
  AAPL/MSFT) liefert **identische** Ergebnisse wie die JS-Simulation.

Gap-Füller (Punkte aus der Sammeldatei für Jahre/Reihen, die unsere Datei
nicht abdeckt – nur dort, wo unsere Datei leer ist):

| Firma | Unsere Punkte | Gap-Füller | Hinweis |
|---|---|---|---|
| ACA.PA (Crédit Agricole) | 27 | 90 | Datei sehr dünn – Anzeige mischt unsere Aktionärswerte mit ESEF-Gesamtwerten für fehlende Jahre |
| LR.PA (Legrand) | 195 | 66 | nur bis 2023 belegt |
| DSY.PA (Dassault Systèmes) | 119 | 63 | |
| EL.PA (EssilorLuxottica) | 145 | 53 | nur bis 2023 belegt |
| ML.PA (Michelin) | 166 | 46 | |
| VIE.PA (Veolia) | 121 | 41 | |
| AIR.PA (Airbus) | 211 | 35 | |
| CS.PA, BNP.PA, DG.PA, OR.PA, SAF.PA, SGO.PA, SU.PA, AI.PA, GLE.PA, PUB.PA, MC.PA, RMS.PA, BVI.PA, EN.PA, AC.PA, CA.PA, RNO.PA | 140–246 | 17–25 | |
| TTE.PA, STMPA.PA, MT.AS | 226–239 | 14–19 | USD, unverändert |
| ENX.PA, FGR.PA, STLAP.PA | 119–220 | 0 | keine Sammeldatei vorhanden |
| SAN.PA, ORA.PA, ENGI.PA, BN.PA, RI.PA, ERF.PA, URW.PA, KER.PA | 189–246 | 1–16 | |

Wichtig zur Deutung der Gap-Füller: ESEF-Werte haben teils andere Definitionen
als unsere CSVs (z. B. `gewinn`/`eigenkapital` gesamt inkl. Minderheiten statt
Aktionärs-Anteil, `eps_verw`/`aktien_verw` verwässert/gewichtet). Das ist kein
neues Problem – genau diese Werte zeigt die Seite für ESEF-Firmen heute schon
an. Der Fix ändert daran nichts, er ersetzt sie nur dort, wo unsere Datei
eigene Werte hat. Wo unsere Datei dünn ist (v. a. ACA.PA), bleibt die Anzeige
entsprechend ESEF-geprägt; die Nachbeschaffung offizieller Zahlen (offener
Punkt aus Paket B/C) würde die Füller schrittweise verdrängen.

## 8. Nach dem Merge noch zu tun (PR-Anleger / Der)

1. **Versionsnummer des JS hochzählen:** `assets/firma-ansicht.js` wird mit
   `?v=20261202a` eingebunden (`aktien-hub/index.html` und
   `tools/build_firma_ansicht.py::ansicht_html()`). Nach dem Merge auf z. B.
   `20261210a` erhöhen, damit Browser die neue Datei laden statt der
   gecachten alten. (Nicht in diesem PR enthalten, weil die Versionsnummer in
   allen Firmenseiten steckt und vom Repo-Eigner gepflegt wird.)
2. **Firmenseiten-Snapshots neu erzeugen:** `tools/build_firma_ansicht.py`
   laufen lassen, damit `data/firma-ansicht/<T>.PA.json` für die 39 CAC-Firmen
   mit der neuen Logik gebaut wird. (Die Live-Ansicht funktioniert auch ohne
   diesen Schritt durch den JS-Fix; der Snapshot sollte aber nicht dauerhaft
   ESEF-lastig bleiben.)
3. **ESEF-Neuerzeugung ist kein Risiko:** `tools/esef_fundamentals.py` kann
   weiterlaufen – der Fix hängt nicht an gelöschten ESEF-Einträgen, sondern an
   der Vorrangliste. Neue ESEF-Einträge für CAC-Firmen würden weiterhin von
   unseren Dateien je Jahr geschlagen.
4. **Kennzahlen-Lücke:** ENX.PA, URW.PA und STLAP.PA stehen nicht in
   `data/kennzahlen.json` – sie erscheinen deshalb (vorerst) nicht in der
   Hub-Übersichtstabelle, sind aber über die Suche (Index) und ihre
   Firmenseite erreichbar. Das ist eine Aufgabe für die Kennzahlen-Pipeline,
   nicht für diesen PR.
5. **Thales:** bleibt offen – Datei ist leer (alle Zeilen waren Portalspiegel).
   Nachbeschaffung aus offiziellen Quellen (AMF/DILA) wie am Ende der
   Paket-Arbeit besprochen, danach Datei + Vorrang- + Index-Eintrag in einem
   Folge-PR.

## 9. Restrisiken

- Die Gap-Füller-Definitionen (s. §7): Bei dünnen Dateien (ACA.PA, CAP.PA,
  VIE.PA, DSY.PA) zeigt die Seite für fehlende Jahre ESEF-Werte mit anderen
  Definitionen. Das ist der heutige Systemzustand für ESEF-Firmen, wird durch
  den Fix aber für mehr Jahre sichtbar, weil unsere Dateien Jahre abdecken,
  die ESEF nicht hat, und umgekehrt.
- `data/esef/firma/_index.json` und `data/firma-ansicht/` werden von anderen
  Tools erzeugt; dieser PR berührt sie nicht. Falls dort künftig CAC-Ticker
  auftauchen, gewinnt der DE-Index (wird zuletzt gemischt).
- Die Vorrangliste ist eine neue Datei, die gepflegt werden muss: Wer künftig
  eine eigene Firmendatei vor SEC/ESEF stellen will, trägt den Ticker dort
  ein. Ohne Eintrag ändert sich für keine Firma etwas.
