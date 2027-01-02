import datetime, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import kursarchiv, tagespruefung as t

H = datetime.date(2027, 1, 1)
o = lambda **k: {"name": "X", "kurs_eur": 100.0, "fx": 1.0, "dividende": 4.0, "rendite": 4.0, "datum": "2026-12-30", "boerse": "Xetra", "waehrung": "EUR", **k}
ids = lambda *a: [x[0] for x in t.pruefe(*a)]


def test_alles_in_ordnung():
    assert ids({"A": o()}, {"A": o()}, {}, H) == []

def test_kurse_stehen_still():
    assert ids({"A": o(boerse="B3", datum="2026-12-13")}, {}, {}, H) == ["kurs-B3"]

def test_rendite_passt_nicht_und_sprung():
    assert ids({"A": o(rendite=1.5)}, {"A": o()}, {}, H) == ["passt-nicht-A"]
    assert ids({"A": o(dividende=1.0, rendite=1.0)}, {"A": o()}, {}, H) == ["sprung-A-1.0"]

def test_teilzahlung_wie_bei_kpn():
    b = {"A": {"k": {"dividende_je_aktie": [["2025-12-31", .073]], "dividenden_gezahlt": [["2025-12-31", 660e6]], "aktien_verw": [["2025-12-31", 3.9e9]]}}}
    assert ids({"A": o()}, {"A": o()}, b, H) == ["teil-A-2025"]

def test_boersentag():
    d = datetime.datetime
    assert kursarchiv.boersentag(d(2026, 12, 31, 22)).isoformat() == "2026-12-31"
    assert kursarchiv.boersentag(d(2027, 1, 1, 0, 10)).isoformat() == "2026-12-31"   # verspäteter Lauf nach Mitternacht
    assert kursarchiv.boersentag(d(2027, 1, 3, 15)).isoformat() == "2026-12-31"   # Sonntag, Freitag war Neujahr
    assert kursarchiv.boersentag(d(2027, 1, 10, 15)).isoformat() == "2027-01-08"

def test_viele_renditen_verschwunden():
    alt = {str(i): o() for i in range(12)}
    assert ids({k: o(rendite=None, dividende=None) for k in alt}, alt, {}, H) == ["weg-2027-01-01"]

def test_neujahr_blendet_nichts_aus():
    import dividenden_reihen as d
    assert d.aeltestes_jahr(H) == 2024 and d.aeltestes_jahr(datetime.date(2027, 5, 1)) == 2025


def test_marktreihe_stehen_geblieben():
    assert t.frische([("a", "A", "2026-12-28", 6), ("b", "B", "2026-10", 130)], H) == []
    assert [x[0] for x in t.frische([("a", "A", "2026-12-20", 6)], H)] == ["alt-a"]
