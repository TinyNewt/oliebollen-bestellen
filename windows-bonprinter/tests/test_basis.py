"""Basistests zonder printer en zonder internet: python -m unittest discover -s tests"""
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import label_api  # noqa: E402
import label_config  # noqa: E402
import label_core  # noqa: E402
import label_render  # noqa: E402
import label_send  # noqa: E402


class Basis(unittest.TestCase):
    def _migratie(self, platform, oud, nieuw):
        """De oude labelprinter-instellingenmap wordt overgenomen onder de nieuwe naam"""
        with tempfile.TemporaryDirectory() as t:
            env = {"HOME": t, "USERPROFILE": t, "APPDATA": os.path.join(t, "AppData")}
            os.makedirs(os.path.join(t, oud))
            with open(os.path.join(t, oud, "config.json"), "w", encoding="utf-8") as f:
                f.write('{"url": "https://voorbeeld.nl"}')
            oude_env = {k: os.environ.get(k) for k in env}
            oud_platform = label_config.sys.platform
            try:
                os.environ.update(env)
                label_config.sys.platform = platform
                pad = label_config.map_pad()
                self.assertEqual(pad, os.path.join(t, nieuw))
                self.assertTrue(os.path.exists(os.path.join(pad, "config.json")))
                self.assertFalse(os.path.exists(os.path.join(t, oud)))
                self.assertEqual(label_config.map_pad(), pad)  # tweede keer: gewoon dezelfde map
            finally:
                label_config.sys.platform = oud_platform
                for k, v in oude_env.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v

    def test_instellingen_van_oude_naam_overgenomen_linux(self):
        self._migratie("linux", os.path.join(".config", "oliebollen-labelprinter"), os.path.join(".config", "oliebollen-bonprinter"))

    def test_instellingen_van_oude_naam_overgenomen_windows(self):
        self._migratie("win32", os.path.join("AppData", "Oliebollen Labelprinter"), os.path.join("AppData", "Oliebollen Bonprinter"))

    def test_label_is_62mm_breed_en_variabel_lang(self):
        o, l = label_render.voorbeeld_order(), label_render.voorbeeld_label()
        kort = label_render.teken_label(o, l, "Test")
        o2 = dict(o, note="x " * 200)
        lang = label_render.teken_label(o2, l, "Test")
        self.assertEqual(kort.size[0], 696)
        self.assertGreater(lang.size[1], kort.size[1])

    def test_volledige_bestelling_op_elk_label(self):
        o, l = label_render.voorbeeld_order(), label_render.voorbeeld_label()
        tot = label_render.volledige_bestelling(o, l)
        self.assertEqual({i["name"]: i["qty"] for i in tot}, {"Oliebol": 30, "Krenten/rozijnenbol": 12, "Appelbeignet": 8})
        een = dict(o, labels=[l])  # een zak: gewoon wat erin zit
        self.assertEqual(label_render.volledige_bestelling(een, l), l["items"])
        a = label_render.teken_label(o, o["labels"][0], "Test")
        b = label_render.teken_label(o, o["labels"][2], "Test")
        self.assertEqual(a.size[1], b.size[1])  # zelfde inhoud, dus even lang; alleen het zaknummer verschilt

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

    def test_logo_en_teksten_komen_van_de_site(self):
        logo, melding = label_core.zoek_logo({"logo": ""})
        self.assertIsNone(logo)
        self.assertIn("beheer", melding)
        ims = label_core.afbeeldingen({"tip": "Eigen tip", "groet": "Eigen groet", "brand": "Test"}, [(label_render.voorbeeld_order(), label_render.voorbeeld_label())])
        self.assertEqual(len(ims), 1)
        self.assertFalse(hasattr(label_config, "teksten") or hasattr(label_config, "zet_logo"))


if __name__ == "__main__":
    unittest.main()


class KraamAlleenK(unittest.TestCase):
    """De kraambonnen drukken alleen bestellingen aan de kraam (K-nummers) af, nooit een voorbestelling."""

    def test_kraam_alleen_k_nummers(self):
        import kraam_bon
        printed = []

        class G:
            def heeft(self, k):
                return False

            def voeg_toe(self, k):
                printed.append(k)
        import unittest.mock as mock
        antw = {"now": 100, "tzoff": 0, "brand": "x", "jobs": [{"id": 1, "req": 1, "nr": "#17", "paid": 1, "created": 100, "items": []}]}
        with mock.patch.object(label_api, "haal", return_value=antw), mock.patch.object(label_api, "stuur") as st, mock.patch.object(label_send, "stuur") as pr:
            fout, n = kraam_bon.ronde({"url": "u", "sleutel": "s" * 16, "printer": "bestand:/dev/null"}, G(), "")
        self.assertEqual((fout, n), ("", 0))
        pr.assert_not_called()  # een voorbestelling (#17) wordt nooit door de kraambonnen afgedrukt
        st.assert_not_called()


    def test_s_nummers_en_volgnummerbon_worden_wel_afgedrukt(self):
        import kraam_bon
        import unittest.mock as mock

        class G:
            def heeft(self, k):
                return False

            def voeg_toe(self, k):
                pass
        jobs = [{"id": 2, "req": 1, "nr": "S3", "paid": 1, "created": 100, "items": []},
                {"id": -5, "req": 1, "nr": "A65", "kind": "wacht", "created": 100, "items": []},
                {"id": 3, "req": 1, "nr": "#17", "paid": 1, "created": 100, "items": []}]
        antw = {"now": 100, "tzoff": 0, "brand": "x", "jobs": jobs}
        with mock.patch.object(label_api, "haal", return_value=antw), mock.patch.object(label_api, "stuur"), mock.patch.object(label_send, "stuur") as pr, \
                mock.patch.object(label_send, "kies_printer", return_value="p"), mock.patch.object(kraam_bon, "maak_afdrukken", return_value=[]):
            fout, n = kraam_bon.ronde({"url": "u", "sleutel": "s" * 16, "printer": "bestand:/dev/null"}, G(), "")
        self.assertEqual(pr.call_count, 2)  # S3 en de volgnummerbon wel, de voorbestelling #17 niet


class IcoonBadge(unittest.TestCase):
    def test_badge_bon_en_toeter_staan_rechtsonder_en_laten_de_rest_staan(self):
        import importlib.util
        from PIL import Image
        spec = importlib.util.spec_from_file_location("maak_icoon", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "maak_icoon.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        basis = Image.new("RGBA", (300, 300), (10, 120, 30, 255))
        a, b = m.met_badge(basis, "bon"), m.met_badge(basis, "toeter")
        for im in (a, b):
            self.assertEqual(im.size, (256, 256))
            self.assertEqual(im.getpixel((10, 10)), (10, 120, 30, 255))            # linksboven blijft het logo
            self.assertEqual(im.getpixel((230, 230))[:3] != (10, 120, 30), True)    # rechtsonder ligt de badge
        self.assertNotEqual(a.tobytes(), b.tobytes())                                # bonnetje en toeter zijn verschillend


class WitLogo(unittest.TestCase):
    def test_wit_logo_op_doorzichtig_blijft_zichtbaar(self):
        from PIL import Image, ImageDraw
        im = Image.new("RGBA", (200, 80), (0, 0, 0, 0))
        ImageDraw.Draw(im).rectangle([20, 20, 180, 60], fill=(255, 255, 255, 255))
        res = label_api.zwart_wit(im).convert("L")
        zwart = sum(1 for p in res.getdata() if p == 0)
        self.assertGreater(zwart, 200 * 80 * 0.2)  # het logo is zwart geworden, niet wit op wit

    def test_kleurenlogo_op_doorzichtig_blijft_zoals_het_was(self):
        from PIL import Image, ImageDraw
        im = Image.new("RGBA", (200, 80), (0, 0, 0, 0))
        ImageDraw.Draw(im).rectangle([20, 20, 180, 60], fill=(180, 20, 20, 255))
        res = label_api.zwart_wit(im).convert("L")
        self.assertGreater(sum(1 for p in res.getdata() if p == 0), 200 * 80 * 0.2)
        self.assertEqual(res.getpixel((2, 2)), 255)  # achtergrond wit


class LogoRand(unittest.TestCase):
    def test_lege_rand_wordt_weggehaald(self):
        from PIL import Image, ImageDraw
        im = Image.new("RGB", (400, 400), (255, 255, 255))
        ImageDraw.Draw(im).rectangle([150, 180, 250, 220], fill=(0, 0, 0))
        res = label_api.zwart_wit(im)
        self.assertLess(res.size[0], 130)
        self.assertLess(res.size[1], 70)


class LogoOphalen(unittest.TestCase):
    """Logo van een andere website: browser-agent, foutmeldingen en geen foutpagina in de cache."""

    def setUp(self):
        import http.server
        import threading
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGBA", (200, 80), (200, 0, 0, 255)).save(buf, "PNG")
        png = buf.getvalue()

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                ua = self.headers.get("User-Agent", "")
                if self.path == "/logo.png":
                    ok = ua.startswith("Mozilla/")  # weigert alles wat geen browser lijkt
                    self.send_response(200 if ok else 403)
                    self.send_header("Content-Type", "image/png")
                    self.end_headers()
                    self.wfile.write(png if ok else b"nee")
                elif self.path == "/pagina.png":  # 200 met een webpagina (bijvoorbeeld een beveiligingscontrole)
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html")
                    self.end_headers()
                    self.wfile.write(b"<html>even controleren</html>")
                else:
                    self.send_response(404)
                    self.end_headers()

            def log_message(self, *a):
                pass
        self.srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.base = "http://127.0.0.1:%d" % self.srv.server_port
        self.map = tempfile.mkdtemp()

    def tearDown(self):
        self.srv.shutdown()

    def test_browser_agent_werkt(self):
        logo, reden = label_api.haal_logo(self.base + "/logo.png", self.map)
        self.assertIsNotNone(logo, reden)
        self.assertEqual(reden, "")

    def test_webpagina_komt_niet_in_de_cache(self):
        logo, reden = label_api.haal_logo(self.base + "/pagina.png", self.map)
        self.assertIsNone(logo)
        self.assertIn("webpagina", reden)
        self.assertFalse(os.path.exists(os.path.join(self.map, "logo.img")))

    def test_oude_foutpagina_in_de_cache_wordt_vervangen(self):
        url = self.base + "/logo.png"
        open(os.path.join(self.map, "logo.img"), "wb").write(b"<html>oude foutpagina</html>")
        open(os.path.join(self.map, "logo.img.url"), "w").write(url)
        logo, reden = label_api.haal_logo(url, self.map)
        self.assertIsNotNone(logo, reden)

    def test_foutcode_in_de_melding(self):
        logo, reden = label_api.haal_logo(self.base + "/bestaat-niet.png", self.map)
        self.assertIsNone(logo)
        self.assertIn("404", reden)

    def test_oude_cache_blijft_bruikbaar_als_de_site_even_weg_is(self):
        label_api.haal_logo(self.base + "/logo.png", self.map)
        os.utime(os.path.join(self.map, "logo.img"), (1, 1))  # oud: er wordt opnieuw geprobeerd
        self.srv.shutdown()
        logo, reden = label_api.haal_logo(self.base + "/logo.png", self.map)
        self.assertIsNotNone(logo)
