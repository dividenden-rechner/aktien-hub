import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_av_etf as b  # noqa: E402


class EtfSuche(unittest.TestCase):
    def setUp(self):
        with open(b.DATA, encoding="utf-8") as f:
            self.d = json.load(f)

    def test_alle_etf_eintraege_im_block(self):
        n = sum(len(a.get("etfs") or []) for a in self.d["anbieter"])
        self.assertEqual(len(b.etf_zeilen(self.d)), n)
        self.assertGreater(n, 0)

    def test_block_enthaelt_nur_daten_als_json_ohne_script_ende(self):
        blk = b.block(self.d)
        self.assertNotIn("</script><", blk.split('id="etf-data">')[1].split("</script>")[0])
        self.assertIn('id="etf-data"', blk)

    def test_stichworte_sind_normalisiert(self):
        for k, aliase in b.STICHWORTE.items():
            for a in aliase:
                self.assertEqual(a, b.norm(a))

    def test_normalisierung(self):
        self.assertEqual(b.norm("S&P 500"), "sp500")
        self.assertEqual(b.norm("Europe 600"), "europe600")

    def test_seite_enthaelt_block_genau_einmal(self):
        with open(b.PAGE, encoding="utf-8") as f:
            seite = f.read()
        self.assertEqual(seite.count(b.START), 1)
        self.assertEqual(seite.count(b.END), 1)


if __name__ == "__main__":
    unittest.main()
