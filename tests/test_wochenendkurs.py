import datetime, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import wochenendkurs as w

U = lambda *a: datetime.datetime(*a, tzinfo=datetime.timezone.utc)


def test_offen():
    assert not w.offen(U(2027, 1, 2, 11)) and not w.offen(U(2027, 1, 1, 15))      # Samstag, Neujahr
    assert w.offen(U(2026, 12, 31, 15)) and w.offen(U(2027, 1, 3, 23)) and not w.offen(U(2027, 1, 3, 22, 59))
    assert w.karfreitag(2027) == datetime.date(2027, 3, 26) and not w.offen(U(2027, 3, 26, 12))

def test_grenzen():
    assert w.grenze(U(2027, 1, 2, 11, 30), 1) == U(2027, 1, 3, 23)
    assert w.grenze(U(2027, 1, 2, 11, 30), -1) == U(2026, 12, 31, 22)
