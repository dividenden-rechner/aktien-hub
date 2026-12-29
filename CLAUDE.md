# Hinweise für Agenten im Repo aktien-hub

## Datenquellen Pharma-Kurzmeldungen

Für Pharma-Studien und Zulassungen gibt es zwei kostenlose Schnittstellen ohne Schlüssel: ClinicalTrials.gov API v2 (Studien) und openFDA (US-Zulassungen). Endpunkte und Tipps stehen in `data/pharma-quellen.json`. Jede Studienmeldung wird damit eingeordnet: Phase, Teilnehmerzahl, weitere Studien in der Pipeline, Markt und Chancen. Die Quellen werden im Artikeltext nicht genannt.

## Grafiken in Artikeln

Alle Artikel-Charts im Hub-Stil: Grün `#99e6b1` (Dividendenrechner-Grün der Story-Vorlage, Schrift in `#2e7d4f`), Zweitfarbe Blau (kein Gold), Seitenlogo (`assets/logo.png`) mit Schriftzug „Dividenden-Rechner / Aktien-Hub“ oben rechts und die Firmenlogos (`assets/logos/<kürzel>.png`) direkt an den Items (Balken, Zeilen, Legende), damit man die Firma sofort wiedererkennt. Vorlage: `tools/artikel_charts_banken.py`.
