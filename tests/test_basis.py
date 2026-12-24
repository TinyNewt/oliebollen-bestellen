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
        data = {"orders": [{"id": 9, "overdue": 0, "labels": [{"n": 1}, {"n": 2}]}, {"id": 2, "overdue": 0, "labels": [{"n": 1}]}]}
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


class TeLaat(unittest.TestCase):
    """Bestellingen die te laat zijn (blok begonnen, niet ingepakt) krijgen nooit een label: die klanten hebben hun bon al."""

    def data(self):
        lb = [{"n": 1, "of": 1, "items": [{"name": "Oliebol", "qty": 12}], "qr": "x"}]
        return {"now": 1798111000, "tzoff": 3600, "orders": [
            {"id": 1, "date": "2026-12-24", "slot": "10:00 - 10:30", "name": "te laat", "labels": lb, "overdue": 1},
            {"id": 2, "date": "2026-12-24", "slot": "23:00 - 23:30", "name": "komt nog", "labels": lb, "overdue": 0},
            {"id": 3, "date": "2026-12-23", "slot": "10:00 - 10:30", "name": "gisteren", "labels": lb, "overdue": 1}]}

    def test_te_late_bestellingen_worden_overgeslagen(self):
        d = self.data()
        self.assertEqual([o["id"] for o, _ in label_core.paren(d)], [2])
        self.assertEqual([o["id"] for o in label_core.te_laat_bestellingen(d)], [1, 3])
        self.assertEqual(label_core.paren(d, {1, 3}), [])  # ook bij een expliciete keuze
        self.assertEqual([o["id"] for o, _ in label_core.paren(d, {1}, ook_te_laat=True)], [1])  # alleen voor een voorbeeld op het scherm

    def test_oude_site_zonder_vlag_wordt_zelf_uitgerekend(self):
        d = self.data()
        for o in d["orders"]:
            del o["overdue"]
        # 1798111000 + 3600 = 24 dec 2026, 12:36 (Amsterdam)
        self.assertEqual([o["id"] for o, _ in label_core.paren(d)], [2])
        d["orders"][1]["slot"] = "oeps"  # blok niet te lezen: begin 00:00, dus te laat
        self.assertEqual(label_core.paren(d), [])

    def test_geen_vlag_en_geen_tijd_dan_niet_afdrukken(self):
        self.assertTrue(label_core.is_te_laat({"id": 9, "date": "2026-12-24", "slot": "23:00"}, {}))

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
