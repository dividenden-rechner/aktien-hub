"""Dividenden: aktuelle Jahresdividende, Wachstum und verschobene Zahltage."""
import datetime, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import dividenden_reihen as d

H = datetime.date(2027, 1, 1)
r = lambda **k: [[f"{j[1:]}-12-31", v] for j, v in k.items()]


def test_telenor_gemeldet_statt_gemischt():
    g = r(j2021=9.0, j2022=9.4, j2023=9.5, j2024=9.6, j2025=9.7)
    assert d.wachstum(d.reine_reihe(g, r(j2020=11.07))) == (1.9, 4)

def test_ausfall_und_kuerzungsjahr_ohne_wachstum():
    assert d.wachstum(r(j2019=.22, j2021=.08, j2022=.11, j2025=.22)) == (None, None)
    assert d.wachstum(r(j2019=.7, j2020=.18, j2022=.18, j2025=.72)) == (None, None)

def test_datenluecke_nimmt_kuerzeren_zeitraum():
    assert d.wachstum(r(j2019=1.0, j2021=1.2, j2023=1.4, j2025=1.6)) == (7.5, 4)

def test_geschaeftsjahr_bis_anfang_januar():
    assert d.wachstum([["2021-01-03", 3.98], ["2022-01-02", 4.19], ["2023-01-01", 4.45], ["2023-12-31", 4.7], ["2024-12-29", 4.91], ["2025-12-28", 5.14]]) == (5.2, 5)

def test_quartalsdividende():
    q = lambda *v: [[f"2026-{m}", x] for m, x in zip(("01-31", "03-31", "06-30", "09-30"), v)]
    assert d.jahresbetrag_aus_quartalen(q(.25, .25, .27, .27), 1.0, H) == 1.08
    assert d.jahresbetrag_aus_quartalen(q(.25, .25, .25, .27), 1.0, H) == 1.08
    assert d.jahresbetrag_aus_quartalen(q(.25, .25, .25, .125), 1.0, H) is None      # Halbierung oder Split: nicht raten
    assert d.jahresbetrag_aus_quartalen(q(.25, .25, .25, 1.25), 1.0, H) is None      # Sonderdividende
    assert d.jahresbetrag_aus_quartalen([["2025-06-30", .25], ["2025-09-30", .25]], 1.0, H) is None

def test_neues_niveau_nach_start_oder_kuerzung():
    q = [["2025-12-31", .14], ["2026-03-31", .14], ["2026-06-30", .14], ["2026-09-30", .14]]
    assert d.jahresbetrag_aus_quartalen(q, .14, H) == .56
    halb = [["2025-09-30", .5], ["2026-03-31", .5], ["2026-09-30", .5]]
    assert d.jahresbetrag_aus_quartalen(halb, 1.0, H) is None    # halbjährliche Zahler nicht verdoppeln

def test_coca_cola_fuenf_zahlungen():
    assert d.zahlungen_glaetten(11.23, 9.14, 8.78) == 9.14
    assert d.zahlungen_glaetten(9.0, 9.14, 8.78) == 9.0
    assert d.zahlungen_glaetten(15.0, 8.0, 14.5) == 15.0    # Dividende passt nicht zum Jahr: nichts ändern

def test_reihe_ersetzt_teilzahlung():
    f = d.anwenden({"k": {"umsatz": r(j2024=5, j2025=6), "dividende_je_aktie": r(j2025=.073), "dividende_je_aktie_ber": r(j2024=.12)}}, "KPN.AS")
    assert f["k"]["dividende_je_aktie"] == r(j2024=.17, j2025=.182) and "dividende_je_aktie_ber" not in f["k"]

def test_beschluss_der_falschen_firma():
    m = lambda *b: [{"betrag": x} for x in b]
    for rh in (12, 4, None):
        assert d.beschluss_waehlen(m(.3606, .895), rh, 1.3362) == (.3606, 4)
    assert d.beschluss_waehlen(m(.56), 4, 1.01) == (.56, 2)      # Halbjahreszahler
    assert d.beschluss_waehlen(m(1.05), 4, 2.68) == (1.05, 4)
    assert d.beschluss_waehlen(m(9.0), 4, 1.0) == (None, None)
