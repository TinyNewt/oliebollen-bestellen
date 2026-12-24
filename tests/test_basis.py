"""Basistests zonder printer en zonder internet: python -m unittest discover -s tests"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import label_config  # noqa: E402
import label_core  # noqa: E402
import label_render  # noqa: E402
import label_send  # noqa: E402


class Basis(unittest.TestCase):
    def test_label_is_62mm_breed_en_variabel_lang(self):
        o, l = label_render.voorbeeld_order(), label_render.voorbeeld_label()
        kort = label_render.teken_label(o, l, "Test")
        o2 = dict(o, note="x " * 200)
        lang = label_render.teken_label(o2, l, "Test")
        self.assertEqual(kort.size[0], 696)
        self.assertGreater(lang.size[1], kort.size[1])

    def test_volgorde_blijft_die_van_de_server(self):
        data = {"orders": [{"id": 9, "labels": [{"n": 1}, {"n": 2}]}, {"id": 2, "labels": [{"n": 1}]}]}
        self.assertEqual([(o["id"], lb["n"]) for o, lb in label_core.paren(data)], [(9, 1), (9, 2), (2, 1)])
        self.assertEqual([o["id"] for o, _ in label_core.paren(data, {2})], [2])

    def test_printopdracht_en_bestand(self):
        ims = label_core.testlabel() * 2
        data = label_send.instructies(ims)
        self.assertGreater(len(data), 10000)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "uit.bin")
            label_send.stuur("bestand:" + p, ims)
            self.assertEqual(open(p, "rb").read()[:1], b"\x00")

    def test_kraambon_en_sticker(self):
        import kraam_bon
        ims = kraam_bon.maak_afdrukken(kraam_bon.voorbeeld(), "Test", "voet", "beide", 2)
        self.assertEqual(len(ims), 3)  # 2 bonnen en een sticker
        self.assertTrue(all(i.size[0] == 696 for i in ims))
        self.assertEqual(len(kraam_bon.maak_afdrukken(kraam_bon.voorbeeld(), "Test", "voet", "sticker")), 1)

    def test_eigen_logo(self):
        from PIL import Image
        old = os.environ.get("HOME"), os.environ.get("APPDATA")
        with tempfile.TemporaryDirectory() as d:
            os.environ["HOME"] = os.environ["APPDATA"] = d
            try:
                self.assertEqual(label_config.lokaal_logo(), "")
                src = os.path.join(d, "bron.png")
                Image.new("RGB", (300, 100), (200, 0, 0)).save(src)
                label_config.zet_logo(src)
                self.assertTrue(label_config.lokaal_logo().endswith("logo.png"))
                logo, melding = label_core.zoek_logo({})
                self.assertIsNotNone(logo)
                self.assertEqual(melding, "")
                label_config.zet_logo("")
                self.assertEqual(label_config.lokaal_logo(), "")
                self.assertTrue(label_core.zoek_logo({"logo": ""})[1])
            finally:
                for k, v in zip(("HOME", "APPDATA"), old):
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v


if __name__ == "__main__":
    unittest.main()
