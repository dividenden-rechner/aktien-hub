import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import hongkong_hkex as h  # noqa: E402

TENCENT = """Financial Summary
Year ended 31 December
2020 2021 2022 2023 2024
RMB’Million RMB’Million RMB’Million RMB’Million RMB’Million
Revenues 482,064 560,118 554,552 609,015 660,257
Profit attributable to equity holders of the Company 159,847 224,822 188,243 115,216 194,073
Total assets 1,333,425 1,612,364 1,578,131 1,577,246 1,780,995"""

AIA = """CONSOLIDATED INCOME STATEMENT
US$m Notes
Year ended
31 December
2024
Year ended
31 December
2023
Insurance revenue 8, 24 19,314 17,514
Net profit attributable to:
Shareholders of AIA Group Limited 6,836 3,764
Basic 12 0.62 0.33"""

HIGHLIGHTS = """Financial highlights
US$m 2024 2023 Change
Total assets 305,454 286,319 7%"""


def test_fuenfjahresuebersicht():
    s = h.seite_auswerten(TENCENT, 4)
    assert s["waehrung"] == "CNY" and s["faktor"] == 1e6
    assert s["felder"]["umsatz"]["werte"][2020] == 482064e6 and s["felder"]["gewinn"]["werte"][2024] == 194073e6


def test_umgebrochener_kopf_und_anmerkungsnummern():
    s = h.seite_auswerten(AIA, 166)
    assert s["jahre"] == [2024, 2023]
    assert s["felder"]["umsatz"]["werte"] == {2024: 19314e6, 2023: 17514e6}   # "8, 24" = Anmerkungen
    assert s["felder"]["gewinn"]["werte"][2024] == 6836e6
    assert s["felder"]["eps_unv"]["werte"][2024] == 0.62                       # je Aktie nicht skaliert


def test_prozentspalte_wird_ignoriert():
    s = h.seite_auswerten(HIGHLIGHTS, 43)
    assert s["felder"]["bilanzsumme"]["werte"] == {2024: 305454e6, 2023: 286319e6}


def test_ohne_einheit_kein_ergebnis():
    assert h.seite_auswerten("Revenue 2024 2023\nRevenue 100 90", 1) is None


def test_dividende_aus_text_und_plausibel():
    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
    import hongkong_hkex as H
    t = [(7, "The Board has recommended the payment of a final dividend of HKD5.30 per Share (2024: HKD4.50 per Share) for the year"),
         (9, "an interim dividend of HK$0.70 per share (2024: HK$0.65 per share) for the year ended 31 December 2025")]
    d = H.dividenden_aus_text(t)
    assert d[2025]["wert"] == 6.0 and d[2025]["w"] == "HKD" and d[2024]["wert"] == 5.15
    t2 = [(3, "bringing the total dividend for 2025 to 193.08 Hong Kong cents per share; final dividend of 144.08 Hong Kong cents per share (2024: 130.98)")]
    assert H.dividenden_aus_text(t2)[2025]["wert"] == 1.9308
    r = H.plausibel({"umsatz": {2020: 266e9, 2021: 0.0, 2022: 262e9, 2023: 262e9, 2024: 270e9},
                     "bilanzsumme": {2020: 1081e9, 2021: 58e9, 2022: 971e9, 2023: 1000e9}})
    assert 2021 not in r["umsatz"] and 2022 not in r["umsatz"] and 2021 not in r["bilanzsumme"]


def test_bankdividende_je_zehn_aktien_und_cent_eps():
    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
    import hongkong_hkex as H
    t = [(2, "The cash dividend per ten shares (including tax) for 2025 will be RMB3.887, with cash dividends totalling"),
         (8, "Proposed final dividend for 2025 is RMB1.75 per share in cash. Full-year cash dividend will be RMB2.70 per share,")]
    d = H.dividenden_aus_text(t)
    assert abs(d[2025]["wert"] - 0.3887) < 1e-9 or abs(d[2025]["wert"] - 2.70) < 1e-9
    text = "Consolidated Income Statement\nHK$ million 2025 2024\nRevenue 5 54,326.3 55,472.8\nEarnings per share – basic, HK cents 15 30.5 30.6\n"
    r = H.seite_auswerten(text, 1)
    assert r["felder"]["eps_unv"]["werte"][2025] == 0.305
