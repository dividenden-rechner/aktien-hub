import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import de_geschaeftsberichte as D


def test_zahlen():
    assert D.zahl("34,176") == 34176
    assert D.zahl("–4,660") == -4660
    assert D.zahl("15,171.5") == 15171.5
    assert D.zahl("15.171,5") == 15171.5
    assert D.zahl("2.35") == 2.35 and D.zahl("6,73") == 6.73
    assert D.zahl("(1,234)") == -1234 and D.zahl("NA") is None


def test_seite_mit_veraenderungsspalte_und_fussnote():
    text = """Five-Year Summary
€ millions, unless otherwise stated 2021 2022 2023 2024 2025 Change in %
Net sales 19,687 22,232 20,993 21,156 21,102 -0.3
Total assets 49,000 51,000 52,000 53,000 54,000 1.9
Earnings per share, diluted (in €) 2.10 2.30 2.50 2.70 2.90 7.4
Dividend per share (in €) 1.85 2.20 2.20 2.20 2.302 4.5
"""
    r = D.seite_auswerten(text)
    z = r["zeilen"]
    assert z["umsatz"]["werte"][2025] == 21102e6
    assert z["bilanzsumme"]["werte"][2021] == 49000e6
    assert z["eps_verw"]["werte"][2023] == 2.5
    assert z["dividende_je_aktie"]["werte"][2025] == 2.30   # Fußnotenziffer entfernt
