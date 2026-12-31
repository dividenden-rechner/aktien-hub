"""Prüfung auf Cent-statt-Euro-Fehler bei Werten je Aktie."""
import copy, glob, json, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import je_aktie_pruefung as jp  # noqa: E402


def firma(dps, eps, gezahlt=(), av=100e6):
    e = lambda r: [[f"{j}-12-31", v] for j, v in r]
    return {"w": "EUR", "k": {"dividende_je_aktie": e(dps), "eps_verw": e(eps), "gewinn": e([(j, v * av) for j, v in eps]),
                             "dividenden_gezahlt": e(gezahlt), "aktien_verw": e([(j, av) for j, _ in eps])}}


class Pruefung(unittest.TestCase):
    EPS = [(2021, 4.0), (2022, 5.0), (2023, 6.0), (2024, 6.5)]

    def test_cent_wird_korrigiert(self):
        fa = firma([(2022, 360.0), (2023, 4.15), (2024, 2.8)], self.EPS, [(2023, 360e6), (2024, 415e6)])
        jp.pruefe(fa)
        self.assertEqual([v for _, v in fa["k"]["dividende_je_aktie"]], [3.6, 4.15, 2.8])

    def test_richtige_werte_bleiben(self):
        fa = firma([(2022, 1.4), (2023, 0.05), (2024, 1.5)], self.EPS, [(2023, 140e6), (2024, 5e6)])
        vorher = copy.deepcopy(fa)
        self.assertEqual(jp.pruefe(fa), [])
        self.assertEqual(fa, vorher)

    def test_unbelegtes_wird_entfernt_statt_geraten(self):
        fa = firma([(2022, 27400.0), (2023, 1.7), (2024, 1.8)], self.EPS, [(2024, 170e6)])
        jp.pruefe(fa)
        self.assertEqual([d[:4] for d, _ in fa["k"]["dividende_je_aktie"]], ["2023", "2024"])

    def test_gewinn_als_dividende_getaggt(self):
        fa = firma([(2022, 5.0), (2023, 6.0)], self.EPS)
        jp.pruefe(fa)
        self.assertNotIn("dividende_je_aktie", fa["k"])

    def test_bestand_ist_sauber(self):
        offen = []
        firmen = dict(json.load(open(os.path.join(ROOT, "data/esef/fundamentals.json"), encoding="utf-8"))["firmen"])
        for p in glob.glob(os.path.join(ROOT, "data/esef/firma/*.json")):
            if not os.path.basename(p).startswith("_"):
                firmen[os.path.basename(p)[:-5]] = json.load(open(p, encoding="utf-8"))
        for t, fa in firmen.items():
            offen += [f"{t}: {h}" for h in jp.pruefe(copy.deepcopy(fa), t)]
        self.assertEqual(offen, [])


if __name__ == "__main__":
    unittest.main()
