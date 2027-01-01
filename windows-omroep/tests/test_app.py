import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


class InstellingenTest(unittest.TestCase):
    def test_opslaan_en_laden(self):
        import omroep
        p = os.path.join(tempfile.mkdtemp(), "i.json")
        d = omroep.laad_instellingen(p)
        self.assertEqual(d["key"], "")
        d.update(key="k" * 16, naam="Kraam-pc", onbekend="x")
        omroep.bewaar_instellingen(d, p)
        d2 = omroep.laad_instellingen(p)
        self.assertEqual((d2["key"], d2["naam"]), ("k" * 16, "Kraam-pc"))
        self.assertNotIn("onbekend", d2)

    def test_kapot_bestand_geeft_standaard(self):
        import omroep
        p = os.path.join(tempfile.mkdtemp(), "i.json")
        open(p, "w").write("{kapot")
        self.assertEqual(omroep.laad_instellingen(p)["url"], omroep.STANDAARD_SITE)

    def test_zelftest(self):
        import omroep
        self.assertEqual(omroep.zelftest(), 0)


if __name__ == "__main__":
    unittest.main()
