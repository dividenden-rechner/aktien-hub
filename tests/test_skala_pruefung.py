"""Größenordnung der Aktienzahl, Berichte in Tausend, Dividende in fremder Währung."""
import copy, json, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import skala_pruefung as sp  # noqa: E402


def r(*w):
    return [[f"{2020 + i}-12-31", v] for i, v in enumerate(w)]


class Skala(unittest.TestCase):
    def test_millionen(self):
        fa = {"w": "USD", "k": {"aktien_verw": r(750.1e6, 751.8, 741.3, 732.3), "gewinn": r(4.7e9, 7.5e9, 6.2e9, 8.5e9), "eps_verw": r(6.31, 10.04, 8.33, 11.56)}}
        sp.pruefe(fa)
        self.assertEqual([v for _, v in fa["k"]["aktien_verw"]], [750100000, 751800000, 741300000, 732300000])
        self.assertEqual(fa["k"]["eps_verw"], r(6.31, 10.04, 8.33, 11.56))
        self.assertEqual(sp.pruefe(fa), [])

    def test_ganzer_bericht_in_tausend(self):
        fa = {"w": "EUR", "k": {"umsatz": r(5.2e9, 5.8e9, 6.0e6, 6.2e9), "gewinn": r(36e6, 64e6, 85000, 89e6), "eps_verw": r(1.18, 1.65, 2.21, 2.32),
                                "aktien_verw": r(30.5e6, 38.8e6, 38462, 38.4e6)}}
        sp.pruefe(fa)
        self.assertEqual((fa["k"]["umsatz"][2][1], fa["k"]["gewinn"][2][1], fa["k"]["eps_verw"][2][1]), (6000000000, 85000000, 2.21))

    def test_echter_split_bleibt(self):
        fa = {"w": "USD", "cik": 1, "k": {"aktien_verw": r(900e6, 9e6, 9.5e6, 10e6), "gewinn": r(90e6, 90e6, 95e6, 100e6), "eps_verw": r(.1, 10., 10., 10.)}}
        alt = copy.deepcopy(fa)
        self.assertEqual(sp.pruefe(fa), [])
        self.assertEqual(fa, alt)

    def test_waehrung(self):
        x = json.load(open(os.path.join(ROOT, "data/esef/fundamentals.json"), encoding="utf-8"))["firmen"]["MAERSK-B.CO"]
        y = sp.dividende_umrechnen(x)
        self.assertEqual(y["k"]["dividende_je_aktie"][-1][1] < 100, True)     # 480 DKK sind rund 75 USD
        self.assertNotIn("dps_w", y)

    def test_bestand_ist_sauber(self):
        for p in ("data/sec/fundamentals.json", "data/esef/fundamentals.json"):
            for t, fa in json.load(open(os.path.join(ROOT, p), encoding="utf-8"))["firmen"].items():
                self.assertEqual(sp.pruefe(fa, t), [], t)


if __name__ == "__main__":
    unittest.main()
