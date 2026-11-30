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
