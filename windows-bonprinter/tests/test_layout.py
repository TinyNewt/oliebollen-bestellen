"""Controleert de layout-motor en de sjablonen op de bestelsite (templates/bon/bon-*.json)."""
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

    def test_svg_motor_is_identiek_aan_die_van_de_pi(self):
        pi = os.path.join(ROOT, "linux-bonprinter", "bonsvg.py")
        if not os.path.exists(pi):
            self.skipTest("losse kopie zonder linux-bonprinter")
        self.assertEqual(open(pi, "rb").read(), open(os.path.join(WIN, "bonsvg.py"), "rb").read(), "bonsvg.py moet in beide mappen gelijk zijn")

    def test_voorbeeld_svgs_tekenen_en_groeien_mee(self):
        import label_render
        import kraam_bon
        map_ = os.path.join(ROOT, "templates", "bon", "voorbeeld")
        if not os.path.isdir(map_):
            self.skipTest("losse kopie zonder templates")
        order = label_render.voorbeeld_order()
        kort = dict(label_render.voorbeeld_label(), items=[{"name": "Oliebol", "qty": 6}])
        lang = label_render.voorbeeld_label()
        data = {}
        for naam in ("kraam", "sticker", "label"):
            with open(os.path.join(map_, "bon-%s.svg" % naam), encoding="utf-8") as f:
                data[naam] = f.read()
            self.assertTrue(bonlayout.controleer({"svg": data[naam]}), naam)
        sj = bonlayout.Sjablonen("", {n: {"svg": data[n]} for n in data})
        order = dict(order, labels=[])  # zonder overzakken: dan telt alleen de producten van dit label
        a = label_render.teken_label(order, kort, "Test", None, sj=sj)
        b = label_render.teken_label(order, lang, "Test", None, sj=sj)
        self.assertGreater(b.size[1], a.size[1], "meer producten moeten een hoger label geven")
        kleur = lambda paid: dict(kraam_bon.voorbeeld(), paid=paid)
        self.assertEqual(kraam_bon.teken_bon(kleur(1), "T", "v", sj).size[0], 696)
        self.assertEqual(kraam_bon.teken_sticker(kleur(0), None, sj).size[0], 696)
        eenmaal = kraam_bon.teken_bon(kleur(0), "T", "v", sj).size[1]
        veel = dict(kleur(0), items=[{"name": "Oliebol %d" % i, "qty": i + 1} for i in range(8)])
        self.assertGreater(kraam_bon.teken_bon(veel, "T", "v", sj).size[1], eenmaal)

    def test_ongeldige_svg_wordt_geweigerd(self):
        self.assertFalse(bonlayout.controleer({"svg": "<svg><kapot"}))
        self.assertFalse(bonlayout.controleer({"svg": "geen svg"}))

    def test_sjablonen_op_de_site_zijn_de_standaard(self):
        for naam, f in (("kraam", "bon-kraam"), ("sticker", "bon-sticker"), ("label", "bon-label")):
            pad = os.path.join(ROOT, "templates", "bon", f + ".json")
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
