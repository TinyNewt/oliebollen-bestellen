"""Controleert de layout-motor en de sjablonen op de bestelsite (templates/site/bon-*.json)."""
import json
import os
import sys
import unittest

HIER = os.path.dirname(os.path.abspath(__file__))
WIN = os.path.dirname(HIER)
ROOT = os.path.dirname(WIN)
sys.path.insert(0, WIN)

import bonlayout  # noqa: E402


class Layout(unittest.TestCase):
    def test_motor_is_identiek_aan_die_van_de_pi(self):
        pi = os.path.join(ROOT, "linux-bonprinter", "bonlayout.py")
        if not os.path.exists(pi):
            self.skipTest("losse kopie zonder linux-bonprinter")
        self.assertEqual(open(pi, "rb").read(), open(os.path.join(WIN, "bonlayout.py"), "rb").read(), "bonlayout.py moet in beide mappen gelijk zijn")

    def test_sjablonen_op_de_site_zijn_de_standaard(self):
        for naam, f in (("kraam", "bon-kraam"), ("sticker", "bon-sticker"), ("label", "bon-label")):
            pad = os.path.join(ROOT, "templates", "site", f + ".json")
            if not os.path.exists(pad):
                self.skipTest("losse kopie zonder templates")
            with open(pad, encoding="utf-8") as fh:
                self.assertEqual(json.load(fh), bonlayout.STANDAARD[naam], f)

    def test_alle_standaardsjablonen_tekenen(self):
        import kraam_bon
        import label_render
        self.assertEqual(kraam_bon.teken_bon(kraam_bon.voorbeeld(), "Test", "voet").size[0], 696)
        self.assertEqual(kraam_bon.teken_sticker(kraam_bon.voorbeeld()).size[0], 696)
        self.assertEqual(label_render.teken_label(label_render.voorbeeld_order(), label_render.voorbeeld_label(), "Test").size[0], 696)

    def test_site_sjabloon_wordt_gebruikt_en_kapot_sjabloon_niet(self):
        import tempfile
        import kraam_bon
        pad = os.path.join(tempfile.mkdtemp(), "layout.json")
        sj = bonlayout.Sjablonen(pad, bonlayout.STANDAARD)
        eigen = {"breedte": 696, "rand": 10, "blokken": [{"tekst": "HALLO {nr}", "font": "sansvet", "grootte": 60}]}
        kapot = {"breedte": 696, "blokken": [{"type": "onzin"}]}
        self.assertTrue(sj.nodig("abc"))
        fout = sj.zet("abc", {"kraam": eigen, "sticker": kapot}, lambda n, s: kraam_bon.teken_bon(kraam_bon.voorbeeld(), "T", "v", bonlayout.Sjablonen("", {"kraam": s, "sticker": s})) if n == "kraam" else kraam_bon.teken_sticker(kraam_bon.voorbeeld(), None, bonlayout.Sjablonen("", {"sticker": s})))
        self.assertIn("sticker", fout)
        self.assertEqual(sj.kies("kraam"), eigen)
        self.assertEqual(sj.kies("sticker"), bonlayout.STANDAARD["sticker"])
        self.assertFalse(sj.nodig("abc"))
        self.assertEqual(bonlayout.Sjablonen(pad, bonlayout.STANDAARD).kies("kraam"), eigen)  # blijft bewaard na herstart
        kort = kraam_bon.teken_bon(kraam_bon.voorbeeld(), "T", "v", sj)
        self.assertLess(kort.size[1], 200)


if __name__ == "__main__":
    unittest.main()
