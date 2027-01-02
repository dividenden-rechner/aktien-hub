import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import kennzahlen as k


def test_aktienzahl():
    assert k.aktienzahl(143e6, 542e6, 3.8) == 143e6
    assert k.aktienzahl(143e3, 542e6, 3.8) == 143e6          # in Tausend gemeldet
    assert k.aktienzahl(20e6, 542e6, 3.8) is None            # Widerspruch
    assert k.aktienzahl(None, 542e6, 3.8) == 542e6 / 3.8
    assert k.aktienzahl(143e6, -5e6, -0.001) == 143e6


def test_unplausibel():
    o = {"A": {"boersenwert_usd": 5e5, "boersenwert_eur": 4e5}, "B": {"boersenwert_usd": 1e9, "ek_usd": 1e9, "ev_usd": -5},
         "C": {"boersenwert_usd": 4e7, "ek_usd": 4e10}}
    k.boersenwert_pruefen(o)
    assert o["A"]["boersenwert_usd"] is None and o["B"]["boersenwert_usd"] == 1e9 and o["B"]["ev_usd"] is None and o["C"]["boersenwert_usd"] is None
