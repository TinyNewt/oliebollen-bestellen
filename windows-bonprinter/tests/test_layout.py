"""Controleert de layout-motor en de ontwerpen op de bestelsite (templates/bon/bon-*.svg)."""
import os
import sys
import unittest

HIER = os.path.dirname(os.path.abspath(__file__))
WIN = os.path.dirname(HIER)
ROOT = os.path.dirname(WIN)
sys.path.insert(0, WIN)

import bonlayout  # noqa: E402

NAMEN = ("kraam", "sticker", "label")


def site_svg(naam):
    pad = os.path.join(ROOT, "templates", "bon", "bon-%s.svg" % naam)
    if not os.path.exists(pad):
        return None
    with open(pad, encoding="utf-8") as f:  # zonder newline="": Windows maakt van \n bij het uitchecken \r\n, dat telt hier niet mee
        return f.read()


class Layout(unittest.TestCase):
    def test_bestanden_zijn_identiek_aan_die_van_de_pi(self):
        for naam in ("bonlayout.py", "bonsvg.py", "bonstandaard.py"):
            pi = os.path.join(ROOT, "linux-bonprinter", naam)
            if not os.path.exists(pi):
                self.skipTest("losse kopie zonder linux-bonprinter")
            self.assertEqual(open(pi, "rb").read(), open(os.path.join(WIN, naam), "rb").read(), "%s moet in beide mappen gelijk zijn" % naam)

    def test_ingebouwde_standaard_is_hetzelfde_als_de_bestanden_op_de_site(self):
        for naam in NAMEN:
            svg = site_svg(naam)
            if svg is None:
                self.skipTest("losse kopie zonder templates")
            self.assertEqual(svg, bonlayout.STANDAARD[naam]["svg"], "bon-%s.svg: draai linux-bonprinter/maak_standaard.py" % naam)

    def test_alle_standaardontwerpen_tekenen(self):
        import kraam_bon
        import label_render
        self.assertEqual(kraam_bon.teken_bon(kraam_bon.voorbeeld(), "Test", "voet").size[0], 696)
        self.assertEqual(kraam_bon.teken_sticker(kraam_bon.voorbeeld()).size[0], 696)
        self.assertEqual(label_render.teken_label(label_render.voorbeeld_order(), label_render.voorbeeld_label(), "Test").size[0], 696)

    def test_afmetingen_zijn_nog_zoals_de_oude_layout(self):
        """Hoogtes die de oude (JSON) layout gaf voor dezelfde gegevens; de SVG's mogen er een paar stippen naast zitten."""
        import kraam_bon
        import label_render
        voet = "Uw nummer verschijnt op het scherm bij Klaar. Dit is een wachtnummer, geen kassabon."
        job = dict(kraam_bon.voorbeeld(), nr="K12", paid=0, items=[{"name": "Oliebollen", "qty": 12}])
        self.assertAlmostEqual(kraam_bon.teken_bon(job, "Arnolds Fun & Foods", voet).size[1], 784, delta=3)
        self.assertAlmostEqual(kraam_bon.teken_sticker(job).size[1], 200, delta=3)
        order = dict(label_render.voorbeeld_order())
        self.assertAlmostEqual(label_render.teken_label(order, label_render.voorbeeld_label(), "Arnolds Fun & Foods", None, jaar=2027).size[1], 1905, delta=12)

    def test_ontwerpen_groeien_mee_en_het_logo_past(self):
        import kraam_bon
        import label_render
        from PIL import Image
        order = dict(label_render.voorbeeld_order(), labels=[])  # zonder overzakken: dan telt alleen de producten van dit label
        kort = dict(label_render.voorbeeld_label(), items=[{"name": "Oliebol", "qty": 6}])
        a = label_render.teken_label(order, kort, "Test", None)
        b = label_render.teken_label(order, label_render.voorbeeld_label(), "Test", None)
        self.assertGreater(b.size[1], a.size[1], "meer producten moeten een hoger label geven")
        met_logo = label_render.teken_label(order, kort, "Test", Image.new("L", (400, 80), 0))
        self.assertLess(met_logo.size[1], a.size[1] + 150, "een laag logo mag het label niet onnodig hoog maken")
        kleur = lambda paid: dict(kraam_bon.voorbeeld(), paid=paid)
        eenmaal = kraam_bon.teken_bon(kleur(0), "T", "v").size[1]
        veel = dict(kleur(0), items=[{"name": "Oliebol %d" % i, "qty": i + 1} for i in range(8)])
        self.assertGreater(kraam_bon.teken_bon(veel, "T", "v").size[1], eenmaal)
        self.assertGreater(kraam_bon.teken_sticker(veel).size[1], kraam_bon.teken_sticker(kleur(0)).size[1])

    def test_ongeldig_ontwerp_wordt_geweigerd(self):
        self.assertFalse(bonlayout.controleer({"svg": "<svg><kapot"}))
        self.assertFalse(bonlayout.controleer({"svg": "geen svg"}))
        self.assertFalse(bonlayout.controleer({"breedte": 696, "blokken": []}))  # het oude JSON-formaat doet niet meer mee
        self.assertFalse(bonlayout.controleer("<svg></svg>"))

    def test_site_ontwerp_wordt_gebruikt_en_kapot_ontwerp_niet(self):
        import tempfile
        import kraam_bon
        pad = os.path.join(tempfile.mkdtemp(), "layout.json")
        sj = bonlayout.Sjablonen(pad, bonlayout.STANDAARD)
        eigen = {"svg": '<svg xmlns="http://www.w3.org/2000/svg" width="184mm" height="40mm" viewBox="0 0 696 150">'
                        '<text style="font-size:60px;font-family:\'DejaVu Sans\';font-weight:bold" x="20" y="90">HALLO {nr}</text></svg>'}
        kapot = {"svg": "<svg><kapot"}

        def test(naam, s):
            kraam_bon.teken_bon(kraam_bon.voorbeeld(), "T", "v", bonlayout.Sjablonen("", {"kraam": s}))

        self.assertTrue(sj.nodig("abc"))
        fout = sj.zet("abc", {"kraam": eigen, "sticker": kapot}, test)
        self.assertIn("sticker", fout)
        self.assertEqual(sj.kies("kraam"), eigen)
        self.assertEqual(sj.kies("sticker"), bonlayout.STANDAARD["sticker"])
        self.assertFalse(sj.nodig("abc"))
        self.assertEqual(bonlayout.Sjablonen(pad, bonlayout.STANDAARD).kies("kraam"), eigen)  # blijft bewaard na herstart
        kort = kraam_bon.teken_bon(kraam_bon.voorbeeld(), "T", "v", sj)
        self.assertLess(kort.size[1], 200)


if __name__ == "__main__":
    unittest.main()
