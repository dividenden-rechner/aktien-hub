"""Aktiensplits japanischer Firmen: Reihen aus den amtlichen Berichten angleichen."""
import json, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import jp_splits  # noqa: E402


def reihe(t, feld="dividende_je_aktie"):
    k = json.load(open(os.path.join(ROOT, f"data/asien/firma/{t}.json"), encoding="utf-8"))["k"]
    return {d[:4]: v for d, v in k[feld]}


class Splits(unittest.TestCase):
    def test_split_vor_dem_jahr(self):            # NTT 1:25 zum 01.07.2023
        r = reihe("9432.T")
        self.assertEqual((r["2023"], r["2024"]), (4.8, 5.1))

    def test_split_zwischen_den_zahlungen(self):  # Sony 1:5 zum 01.10.2024, Toyota 1:5 zum 01.10.2021
        self.assertEqual(reihe("6758.T")["2025"], 20)
        self.assertEqual(reihe("7203.T")["2022"], 52)

    def test_honda_belegt(self):
        self.assertEqual(reihe("7267.T")["2024"], 68)

    def test_rechnungslegung_ist_kein_split(self):   # Hitachi: US-GAAP zu IFRS, dann Zusammenlegung und Split
        roh = json.load(open(os.path.join(ROOT, "data/asien/roh/6501.T.json"), encoding="utf-8"))
        ev = jp_splits.ereignisse(sorted(roh["dok"].values(), key=lambda d: d["ende"]))
        self.assertEqual([round(f, 2) for _, _, f in ev], [0.2, 5])

    def test_ohne_split_unveraendert(self):       # Trend Micro: Sonderdividende 2023 ist kein Split
        self.assertEqual(reihe("4704.T")["2023"], 738)


if __name__ == "__main__":
    unittest.main()
