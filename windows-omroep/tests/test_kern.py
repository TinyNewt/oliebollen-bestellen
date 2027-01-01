import http.server
import json
import os
import sys
import tempfile
import threading
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import omroep_kern as k  # noqa: E402


def blok(mixer, seconden):
    n = int(seconden * mixer.rate)
    uit = []
    while n > 0:
        b = min(n, 1024)
        uit.append(np.frombuffer(mixer.render(b), dtype=np.int16).reshape(-1, 2).astype(np.float32) / 32768.0)
        n -= b
    return np.concatenate(uit)


def rms(a):
    return float(np.sqrt(np.mean(a ** 2))) if len(a) else 0.0


def vul_muziek(m, seconden, amp=0.5):
    n = int(seconden * m.rate)
    t = np.arange(n) / m.rate
    s = (amp * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
    for i in range(0, n, 4096):
        c = np.stack([s[i:i + 4096]] * 2, axis=1)
        m.muziek_q.put(c)


class MixerTest(unittest.TestCase):
    def maak(self):
        m = k.Mixer()
        m.muziek_q = __import__("queue").Queue()  # onbegrensd voor de test
        m.muziek_aan, m.muziek_vol, m.dempen, m.stem_vol = True, 0.5, 0.2, 1.0
        return m

    def test_muziek_volume_en_stilte_als_uit(self):
        m = self.maak()
        vul_muziek(m, 12)
        blok(m, 3)  # opstarten (fade omhoog)
        self.assertAlmostEqual(rms(blok(m, 1)), 0.5 * 0.5 / np.sqrt(2), delta=0.02)
        m.muziek_aan = False
        blok(m, 3)
        self.assertLess(rms(blok(m, 0.5)), 0.001)

    def test_dempen_tijdens_omroep_en_terug(self):
        m = self.maak()
        vul_muziek(m, 30)
        blok(m, 3)
        normaal = rms(blok(m, 0.5))
        stem = np.stack([0.0 * np.ones(int(2 * m.rate), np.float32)] * 2, axis=1)  # stille stem: we meten alleen de muziek
        m.spreek(stem)
        blok(m, 0.3)
        self.assertTrue(m.aan_het_omroepen)
        blok(m, 1.5)  # fade is klaar, de stem speelt
        gedempt = rms(blok(m, 0.5))
        self.assertAlmostEqual(gedempt / normaal, 0.2, delta=0.03)
        blok(m, 3)
        self.assertFalse(m.aan_het_omroepen)
        blok(m, 2)
        self.assertAlmostEqual(rms(blok(m, 0.5)) / normaal, 1.0, delta=0.03)

    def test_stem_begint_pas_na_het_zachter_worden_en_is_volledig(self):
        m = self.maak()
        m.muziek_aan = False
        stem = np.full((int(1.0 * m.rate), 2), 0.3, np.float32)
        m.spreek(stem)
        a = blok(m, m.voorloop - 0.1)
        self.assertLess(rms(a), 0.001)  # nog geen stem tijdens de voorloop
        b = blok(m, 1.3)
        self.assertAlmostEqual(float((np.abs(b[:, 0]) > 0.25).sum()) / m.rate, 1.0, delta=0.05)  # precies een seconde stem
        m.stem_vol = 0.5
        m.spreek(stem)
        c = blok(m, m.voorloop + 1.2)
        self.assertAlmostEqual(float(np.abs(c).max()), 0.15, delta=0.01)  # stemvolume werkt

    def test_twee_omroepen_achter_elkaar_blijven_gedempt(self):
        m = self.maak()
        vul_muziek(m, 40)
        blok(m, 3)
        stem = np.full((int(0.5 * m.rate), 2), 0.0, np.float32)
        m.spreek(stem)
        m.spreek(stem)
        blok(m, 0.2 + m.voorloop + 0.3)
        # tussen de twee omroepen komt de muziek niet terug
        tussen = rms(blok(m, 0.4))
        boven = 0.5 * 0.5 / np.sqrt(2)
        self.assertLess(tussen, boven * 0.4)

    def test_geen_muziek_genoeg_vult_met_stilte(self):
        m = self.maak()
        blok(m, 2)  # wachtrij leeg: geen fout


class TekstTest(unittest.TestCase):
    def test_testtekst_komt_van_de_site(self):
        self.assertIn("{nummer}", k.STANDAARD_CFG["testtekst"])
        s = k.Speler.__new__(k.Speler)
        s.cfg = dict(k.STANDAARD_CFG, testtekst="Proef {nummer}!", tekst="Echt {nummer}")
        self.assertEqual(s._zin("K12", "testtekst"), "Proef K 12!")
        self.assertEqual(s._zin("A9036"), "Echt A 9036")


class IntroTest(unittest.TestCase):
    def wav(self, pad, sec=0.5):
        import wave
        with wave.open(pad, "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(22050)
            w.writeframes((np.sin(np.arange(int(22050 * sec)) / 5) * 9000).astype(np.int16).tobytes())

    def maak(self):
        s = k.Speler.__new__(k.Speler)
        s.log = lambda *a: None
        s.intro_map = os.path.join(tempfile.mkdtemp(), "intro")
        s.intro_v, s.intro_pcm, s.cfg = None, None, dict(k.STANDAARD_CFG)
        tmp = tempfile.mkdtemp()
        s.bron_wav = os.path.join(tmp, "a.wav")
        self.wav(s.bron_wav)
        gehaald = []

        class A:
            def haal(_, pad):
                gehaald.append(pad)
                return open(s.bron_wav, "rb").read()
        s.api = A()
        return s, gehaald

    def test_een_keer_ophalen_en_bewaren(self):
        s, gehaald = self.maak()
        s.intro_bijwerken({"v": "abc123", "ext": "wav"})
        self.assertEqual(len(gehaald), 1)
        self.assertAlmostEqual(len(s.intro_pcm) / k.RATE, 0.5, delta=0.05)
        s.intro_bijwerken({"v": "abc123", "ext": "wav"})
        self.assertEqual(len(gehaald), 1)  # zelfde versie: niet opnieuw
        s.intro_v, s.intro_pcm = None, None  # programma opnieuw gestart: van schijf, niet van internet
        s.intro_bijwerken({"v": "abc123", "ext": "wav"})
        self.assertEqual(len(gehaald), 1)
        self.assertIsNotNone(s.intro_pcm)

    def test_nieuwe_versie_vervangt_de_oude_en_verwijderen_wist(self):
        s, gehaald = self.maak()
        s.intro_bijwerken({"v": "aaa111", "ext": "wav"})
        s.intro_bijwerken({"v": "bbb222", "ext": "wav"})
        self.assertEqual(len(gehaald), 2)
        self.assertEqual(os.listdir(s.intro_map), ["bbb222.wav"])
        s.intro_bijwerken(None)
        self.assertIsNone(s.intro_pcm)

    def test_voor_de_stem_en_uit_te_zetten(self):
        s, _ = self.maak()
        s.intro_bijwerken({"v": "abc123", "ext": "wav"})
        stem = np.ones((k.RATE, 2), np.float32)
        lang = len(s._met_intro(stem))
        self.assertAlmostEqual(lang / k.RATE, 1.0 + 0.5 + 0.3, delta=0.05)
        s.cfg["introAan"] = False
        self.assertEqual(len(s._met_intro(stem)), k.RATE)

    def test_tweede_omroep_wacht_en_krijgt_geen_inleiding(self):
        s, _ = self.maak()
        s.intro_bijwerken({"v": "abc123", "ext": "wav"})
        s.mixer = k.Mixer()
        zin = np.full((k.RATE, 2), 0.2, np.float32)
        s._plaats(zin)  # eerste omroep: met inleiding
        s._plaats(zin)  # tweede terwijl de eerste nog in de rij staat: zonder inleiding
        s._plaats(zin)
        lengtes = [len(x) / k.RATE for x in s.mixer._stem_q]
        self.assertAlmostEqual(lengtes[0], 1.0 + 0.3 + 0.5, delta=0.05)
        self.assertEqual([round(x, 2) for x in lengtes[1:]], [1.0, 1.0])
        # loopt de eerste al (muziek nog zacht), dan ook geen inleiding
        s.mixer = k.Mixer()
        s.mixer._toestand = "naloop"
        s._plaats(zin)
        self.assertAlmostEqual(len(s.mixer._stem_q[0]) / k.RATE, 1.0, delta=0.01)
        # en als het weer stil is, wel
        s.mixer = k.Mixer()
        s._plaats(zin)
        self.assertGreater(len(s.mixer._stem_q[0]) / k.RATE, 1.5)

    def test_kapotte_download_laat_omroep_werken(self):
        s, _ = self.maak()
        s.api.haal = lambda pad: (_ for _ in ()).throw(OSError("geen verbinding"))
        s.intro_bijwerken({"v": "zzz999", "ext": "mp3"})
        self.assertIsNone(s.intro_pcm)
        self.assertEqual(len(s._met_intro(np.ones((10, 2), np.float32))), 10)


class OmroeperTest(unittest.TestCase):
    def data(self, klaar, cfg=None, actief=1, test=None):
        c = dict(k.STANDAARD_CFG)
        c.update(cfg or {})
        return {"actief": actief, "cfg": c, "klaar": [{"n": n, "ts": ts, "zeg": "Nummer %s" % n} for n, ts in klaar], "test": test}

    def test_bestaande_nummers_bij_start_niet_omroepen(self):
        o = k.Omroeper()
        self.assertEqual(o.verwerk(self.data([("K1", 1), ("A2", 2)]), 100), [])
        self.assertEqual(o.verwerk(self.data([("K1", 1), ("A2", 2), ("K3", 3)]), 103), ["Nummer K3"])

    def test_eenmalig(self):
        o = k.Omroeper()
        o.verwerk(self.data([]), 0)
        self.assertEqual(o.verwerk(self.data([("K1", 1)]), 5), ["Nummer K1"])
        self.assertEqual(o.verwerk(self.data([("K1", 1)]), 500), [])

    def test_herhalen_met_interval_en_stoppen_als_weg(self):
        o = k.Omroeper()
        cfg = {"herhaal": 3, "interval": 30}
        o.verwerk(self.data([], cfg), 0)
        self.assertEqual(o.verwerk(self.data([("K1", 1)], cfg), 10), ["Nummer K1"])
        self.assertEqual(o.verwerk(self.data([("K1", 1)], cfg), 25), [])
        self.assertEqual(o.verwerk(self.data([("K1", 1)], cfg), 41), ["Nummer K1"])
        self.assertEqual(o.verwerk(self.data([], cfg), 75), [])  # klant heeft ze, geen derde keer
        self.assertEqual(o.verwerk(self.data([("K1", 1)], cfg), 200), ["Nummer K1"])  # zelfde nummer opnieuw klaar met nieuw tijdstip telt niet: zelfde sleutel is een nieuwe bestelling
        # (de sleutel bevat het tijdstip, dus een echt nieuwe bestelling is altijd een nieuwe sleutel)

    def test_omroep_uit_telt_als_afgehandeld(self):
        o = k.Omroeper()
        o.verwerk(self.data([], {"omroep": False}), 0)
        self.assertEqual(o.verwerk(self.data([("K1", 1)], {"omroep": False}), 5), [])
        self.assertEqual(o.verwerk(self.data([("K1", 1)], {"omroep": True}), 9), [])  # achteraf aanzetten roept oude nummers niet om

    def test_niet_actief_reset(self):
        o = k.Omroeper()
        o.verwerk(self.data([("K1", 1)]), 0)
        self.assertEqual(o.verwerk(self.data([("K1", 1)], actief=0), 1), [])
        self.assertEqual(o.verwerk(self.data([("K1", 1), ("K2", 2)]), 2), [])  # opnieuw actief: alles wat er staat is al gehoord

    def test_test_omroep_eenmaal_ook_als_omroep_uit(self):
        o = k.Omroeper()
        o.verwerk(self.data([]), 0)
        t = {"id": "abc", "zeg": "Nummer K 12"}
        self.assertEqual(o.verwerk(self.data([], {"omroep": False}, test=t), 2), ["Nummer K 12"])
        self.assertEqual(o.verwerk(self.data([], {"omroep": False}, test=t), 5), [])

    def test_volgorde_op_tijd(self):
        o = k.Omroeper()
        o.verwerk(self.data([]), 0)
        self.assertEqual(o.verwerk(self.data([("K2", 20), ("K1", 10)]), 30), ["Nummer K1", "Nummer K2"])


    def test_eigen_omroep_na_tussentijd_en_herhaald(self):
        o = k.Omroeper()
        e = [{"id": "e1", "tekst": "Verse bollen!", "aan": True, "min": 10}, {"id": "e2", "tekst": "Uit", "aan": False, "min": 1}]
        self.assertEqual(o.verwerk(self.data([], {"eigen": e}), 0), [])
        self.assertEqual(o.verwerk(self.data([], {"eigen": e}), 599), [])
        self.assertEqual(o.verwerk(self.data([], {"eigen": e}), 600), ["Verse bollen!"])
        self.assertEqual(o.verwerk(self.data([], {"eigen": e}), 1199), [])
        self.assertEqual(o.verwerk(self.data([], {"eigen": e}), 1200), ["Verse bollen!"])

    def test_eigen_omroep_uit_en_weer_aan_telt_opnieuw_en_volgt_de_omroepschakelaar(self):
        o = k.Omroeper()
        aan = [{"id": "e1", "tekst": "Hallo", "aan": True, "min": 1}]
        uit = [{"id": "e1", "tekst": "Hallo", "aan": False, "min": 1}]
        o.verwerk(self.data([], {"eigen": aan}), 0)
        self.assertEqual(o.verwerk(self.data([], {"eigen": uit}), 50), [])
        self.assertEqual(o.verwerk(self.data([], {"eigen": aan}), 70), [])      # telt opnieuw vanaf het aanzetten
        self.assertEqual(o.verwerk(self.data([], {"eigen": aan}), 130), ["Hallo"])
        self.assertEqual(o.verwerk(self.data([], {"eigen": aan, "omroep": False}), 200), [])   # omroepen uit: stil
        self.assertEqual(o.verwerk(self.data([], {"eigen": aan}), 230), [])

    def test_gewijzigde_tussentijd_telt_opnieuw(self):
        o = k.Omroeper()
        o.verwerk(self.data([], {"eigen": [{"id": "e1", "tekst": "X", "aan": True, "min": 60}]}), 0)
        e = [{"id": "e1", "tekst": "X", "aan": True, "min": 2}]
        self.assertEqual(o.verwerk(self.data([], {"eigen": e}), 100), [])
        self.assertEqual(o.verwerk(self.data([], {"eigen": e}), 220), ["X"])

    def test_losse_zin_eenmaal_ook_als_omroep_uit_en_niet_bij_start(self):
        o = k.Omroeper()
        d = self.data([], {"omroep": False}); d["zeg"] = [{"id": "oud", "zeg": "Was al"}]
        self.assertEqual(o.verwerk(d, 0), [])                                   # stond al klaar toen deze speler actief werd
        d = self.data([], {"omroep": False}); d["zeg"] = [{"id": "oud", "zeg": "Was al"}, {"id": "n1", "zeg": "Goedemiddag"}]
        self.assertEqual(o.verwerk(d, 3), ["Goedemiddag"])
        self.assertEqual(o.verwerk(d, 6), [])                                   # niet nog eens

    def test_niet_actief_geeft_niets(self):
        o = k.Omroeper()
        d = self.data([], {"eigen": [{"id": "e1", "tekst": "X", "aan": True, "min": 1}]}, actief=0); d["zeg"] = [{"id": "n", "zeg": "Y"}]
        self.assertEqual(o.verwerk(d, 1000), [])


class StemTest(unittest.TestCase):
    def test_cache_en_terugval(self):
        import wave
        d = tempfile.mkdtemp()
        aantal = {"online": 0, "lokaal": 0}

        def wav(pad):
            with wave.open(pad, "wb") as w:
                w.setnchannels(1), w.setsampwidth(2), w.setframerate(22050)
                w.writeframes((np.sin(np.arange(22050) / 10) * 8000).astype(np.int16).tobytes())

        def online(tekst, stem, pad):
            aantal["online"] += 1
            if aantal.get("stuk"):
                raise OSError("geen internet")
            wav(pad)  # (wav-inhoud onder de naam .tmp: de decoder herkent de inhoud)

        def lokaal(tekst, stem, pad):
            aantal["lokaal"] += 1
            wav(pad)

        s = k.Stem(d, log=lambda *a: None, online=online, offline=lokaal)
        p = s.maak("Nummer K 1", "nl-NL-FennaNeural")
        self.assertIsNotNone(p)
        self.assertEqual(p.shape[1], 2)
        self.assertAlmostEqual(len(p) / k.RATE, 1.0, delta=0.05)
        s.maak("Nummer K 1", "nl-NL-FennaNeural")
        self.assertEqual(aantal["online"], 1)  # tweede keer uit de cache
        aantal["stuk"] = True
        p2 = s.maak("Nummer K 2", "nl-NL-FennaNeural")
        self.assertIsNotNone(p2)
        self.assertEqual(aantal["lokaal"], 1)
        self.assertIn("lokaal", s.laatste)
        self.assertFalse([b for b in os.listdir(d) if b.endswith((".tmp", ".wav"))])  # geen rommel achtergelaten

    def test_geen_stem_mogelijk(self):
        def stuk(*a):
            raise OSError("nee")
        s = k.Stem(tempfile.mkdtemp(), log=lambda *a: None, online=stuk, offline=stuk)
        self.assertIsNone(s.maak("x", "y"))
        self.assertIn("geen stem", s.laatste)


class ApiTest(unittest.TestCase):
    def test_poll_en_set(self):
        gezien = []

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _uit(self, code, d):
                b = json.dumps(d).encode()
                self.send_response(code)
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def do_GET(self):
                gezien.append((self.path, self.headers.get("X-Print-Key")))
                if self.headers.get("X-Print-Key") != "geheim":
                    return self._uit(403, {"err": "Geen toegang"})
                self._uit(200, {"actief": 1})

            def do_POST(self):
                n = int(self.headers["Content-Length"])
                gezien.append((self.path, json.loads(self.rfile.read(n))))
                self._uit(200, {"ok": True, "cfg": {"muziek": False}})

        srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = "http://127.0.0.1:%d" % srv.server_port
        a = k.Api(url, "geheim", "Kraam pc", "abcdef123456")
        self.assertEqual(a.poll(True)["actief"], 1)
        self.assertIn("take=1", gezien[0][0])
        self.assertIn("naam=Kraam+pc", gezien[0][0])
        self.assertEqual(a.zet(muziek=False)["cfg"]["muziek"], False)
        with self.assertRaises(RuntimeError) as c:
            k.Api(url, "fout", "x", "abcdef123456").poll()
        self.assertIn("Geen toegang", str(c.exception))
        srv.shutdown()


class BestandenTest(unittest.TestCase):
    def test_muziek_vinden(self):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "sub"))
        for n in ("a.mp3", "sub/b.FLAC", "c.txt", ".verborgen.mp3"):
            open(os.path.join(d, n), "w").close()
        self.assertEqual(sorted(os.path.basename(p) for p in k.vind_muziek(d)), ["a.mp3", "b.FLAC"])
        self.assertEqual(k.vind_muziek(os.path.join(d, "bestaatniet")), [])

    def test_speler_id_blijft_gelijk(self):
        d = tempfile.mkdtemp()
        self.assertEqual(k.speler_id(d), k.speler_id(d))

    def test_kern_is_in_beide_mappen_identiek(self):
        hier = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        ander = os.path.join(os.path.dirname(hier), "windows-omroep" if hier.endswith("linux-omroep") else "linux-omroep", "omroep_kern.py")
        if os.path.exists(ander):
            self.assertEqual(open(os.path.join(hier, "omroep_kern.py"), "rb").read(), open(ander, "rb").read())


if __name__ == "__main__":
    unittest.main()
