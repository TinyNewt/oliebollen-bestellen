"""Omroep voor de oliebollenkraam: muziek afspelen en nummers omroepen (gedeelde kern voor Linux en Windows).

Deze kern haalt elke paar seconden de stand op bij de bestelsite (omroep/poll), speelt muziek uit een map of van
een stream, roept nummers om met een natuurlijke (neurale) stem en dempt de muziek zo lang als de omroep duurt.
Alle instellingen (volumes, herhalen, stem, tekst) staan in /admin op de bestelsite.

Dit bestand staat identiek in linux-omroep/ en windows-omroep/ (een test controleert dat).
Copyright (C) Arnolds Fun & Foods. Licentie: AGPL-3.0.
"""
import asyncio
import hashlib
import json
import os
import queue
import random
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from collections import deque

import numpy as np

RATE = 44100
KANALEN = 2
MUZIEK_EXT = (".mp3", ".ogg", ".flac", ".wav", ".m4a", ".opus")
STANDAARD_CFG = {"muziek": True, "omroep": True, "bron": "map", "stream": "", "vMuziek": 40, "vStem": 90, "dempen": 25,
                 "herhaal": 1, "interval": 60, "stem": "nl-NL-FennaNeural", "tekst": "Nummer {nummer}, uw bestelling is klaar. Kom ze maar halen!", "introAan": True,
                 "testtekst": "Dit is een test van de omroep. Nummer {nummer}, uw bestelling is klaar.", "eigen": []}


def _miniaudio():
    import miniaudio  # pas hier laden: de logica hieronder is zonder geluidsbibliotheek te testen
    return miniaudio


def _naar_float(samples):
    """array('h') of bytes met 16-bit stereo naar float32 (n, 2)."""
    a = np.frombuffer(samples, dtype=np.int16)
    a = a[: len(a) // KANALEN * KANALEN].reshape(-1, KANALEN)
    return a.astype(np.float32) / 32768.0


# ------------------------------------------------------------------ mixer

class Mixer:
    """Mengt muziek en stem. render() levert de volgende blokken; het dempen van de muziek loopt geleidelijk (fade)."""

    def __init__(self, rate=RATE):
        self.rate = rate
        self.muziek_aan = False
        self.muziek_vol = 0.4      # 0..1
        self.stem_vol = 0.9        # 0..1
        self.dempen = 0.25         # 0..1: zoveel van het muziekvolume blijft over tijdens een omroep
        self.fade_neer = 0.8       # seconden om zachter te worden
        self.fade_op = 1.6         # seconden om weer harder te worden
        self.voorloop = 0.9        # seconden tussen zachter worden en beginnen met spreken
        self.naloop = 0.6          # seconden na het spreken voordat de muziek terugkomt
        self.pauze = 0.7           # seconden tussen twee omroepen achter elkaar
        self.muziek_q = queue.Queue(maxsize=40)
        self._rest = np.zeros((0, KANALEN), np.float32)
        self._gain = 0.0
        self._stem_q = deque()
        self._stem = None
        self._stem_pos = 0
        self._wacht = 0            # aantal frames wachten (voorloop/naloop/pauze)
        self._toestand = "stil"    # stil, voorloop, spreken, pauze, naloop
        self._slot = threading.Lock()

    # -- aanroepen van buiten
    def spreek(self, pcm):
        with self._slot:
            self._stem_q.append(pcm)

    @property
    def aan_het_omroepen(self):
        return self._toestand != "stil" or bool(self._stem_q)

    def wis_muziek(self):
        try:
            while True:
                self.muziek_q.get_nowait()
        except queue.Empty:
            pass
        self._rest = np.zeros((0, KANALEN), np.float32)

    # -- intern
    def _neem_muziek(self, n):
        delen, heeft = [self._rest], len(self._rest)
        while heeft < n:
            try:
                c = self.muziek_q.get_nowait()
            except queue.Empty:
                break
            delen.append(c)
            heeft += len(c)
        alles = np.concatenate(delen) if len(delen) > 1 else delen[0]
        if len(alles) >= n:
            self._rest = alles[n:]
            return alles[:n]
        self._rest = np.zeros((0, KANALEN), np.float32)
        uit = np.zeros((n, KANALEN), np.float32)  # te weinig muziek (stream haperde): stilte aanvullen
        uit[: len(alles)] = alles
        return uit

    def _stap_toestand(self, n):
        """Bepaalt of de muziek gedempt moet zijn en geeft de stem-frames voor dit blok (of None)."""
        stem = None
        if self._toestand == "stil":
            with self._slot:
                if self._stem_q:
                    self._toestand, self._wacht = "voorloop", int(self.voorloop * self.rate)
        if self._toestand in ("voorloop", "pauze", "naloop"):
            self._wacht -= n
            if self._wacht <= 0:
                if self._toestand == "naloop":
                    self._toestand = "stil"
                else:
                    with self._slot:
                        self._stem = self._stem_q.popleft() if self._stem_q else None
                    self._stem_pos = 0
                    self._toestand = "spreken" if self._stem is not None else "naloop"
                    if self._stem is None:
                        self._wacht = int(self.naloop * self.rate)
        if self._toestand == "spreken" and self._stem is not None:
            deel = self._stem[self._stem_pos:self._stem_pos + n]
            self._stem_pos += n
            stem = deel
            if self._stem_pos >= len(self._stem):
                self._stem = None
                with self._slot:
                    nog = bool(self._stem_q)
                self._toestand, self._wacht = ("pauze", int(self.pauze * self.rate)) if nog else ("naloop", int(self.naloop * self.rate))
        return stem

    def render(self, n):
        """n frames als int16 stereo (bytes-achtig)."""
        stem = self._stap_toestand(n)
        gedempt = self._toestand != "stil"
        doel = self.muziek_vol * (self.dempen if gedempt else 1.0) if self.muziek_aan else 0.0
        tijd = n / self.rate
        if doel < self._gain:
            nieuw = max(doel, self._gain - tijd / self.fade_neer)
        else:
            nieuw = min(doel, self._gain + tijd / self.fade_op)
        uit = np.zeros((n, KANALEN), np.float32)
        if self._gain > 0.0005 or nieuw > 0.0005:
            m = self._neem_muziek(n)
            g = np.linspace(self._gain, nieuw, n, endpoint=False, dtype=np.float32)[:, None]
            uit += m * g
        self._gain = nieuw
        if stem is not None and len(stem):
            uit[: len(stem)] += stem * self.stem_vol
        np.clip(uit, -1.0, 1.0, out=uit)
        return (uit * 32767.0).astype(np.int16).tobytes()


# ------------------------------------------------------------------ muziekbron

def vind_muziek(map_):
    uit = []
    for wortel, _d, bestanden in os.walk(map_ or ""):
        for b in bestanden:
            if b.lower().endswith(MUZIEK_EXT) and not b.startswith("."):
                uit.append(os.path.join(wortel, b))
    random.shuffle(uit)
    return uit


class MuziekBron(threading.Thread):
    """Decodeert muziek (map of stream) en vult de wachtrij van de mixer. Loopt in een eigen thread."""

    def __init__(self, mixer, log=print):
        super().__init__(daemon=True)
        self.mixer, self.log = mixer, log
        self.wens = ("map", "", "")  # (bron, map, stream)
        self.wil_spelen = False
        self.info = ""
        self._einde = threading.Event()

    def stop(self):
        self._einde.set()

    def _chunks(self, wens):
        ma = _miniaudio()
        bron, map_, stream = wens
        if bron == "stream":
            while not self._einde.is_set() and self.wens == wens:
                try:
                    src = ma.IceCastClient(stream)
                    self.info = "Stream: " + stream
                    gen = ma.stream_any(src, src.audio_format, ma.SampleFormat.SIGNED16, KANALEN, RATE, frames_to_read=4096)
                    try:
                        while True:
                            c = next(gen)
                            if len(c):
                                yield c
                    finally:
                        src.close()
                except StopIteration:
                    pass
                except Exception as e:
                    self.info = "Stream niet bereikbaar: %s" % e
                    self.log("stream:", e)
                    self._einde.wait(5)
            return
        while not self._einde.is_set() and self.wens == wens:
            lijst = vind_muziek(map_)
            if not lijst:
                self.info = "Geen muziekbestanden gevonden in: %s" % (map_ or "(geen map gekozen)")
                self._einde.wait(5)
                continue
            for pad in lijst:
                if self._einde.is_set() or self.wens != wens:
                    return
                self.info = "Speelt: " + os.path.basename(pad)
                try:
                    gen = ma.stream_file(pad, ma.SampleFormat.SIGNED16, KANALEN, RATE, frames_to_read=4096)
                    while True:
                        c = next(gen)
                        if len(c):
                            yield c
                except StopIteration:
                    continue
                except Exception as e:
                    self.log("muziek overgeslagen:", pad, e)

    def run(self):
        huidig, gen = None, None
        while not self._einde.is_set():
            if not self.wil_spelen:
                self._einde.wait(0.2)
                continue
            if self.wens != huidig or gen is None:
                huidig = self.wens
                gen = self._chunks(huidig)
                self.mixer.wis_muziek()
            try:
                c = next(gen)
            except StopIteration:
                gen = None
                self._einde.wait(1)
                continue
            except Exception as e:
                self.log("muziekbron:", e)
                gen = None
                self._einde.wait(3)
                continue
            f = _naar_float(c)
            while not self._einde.is_set() and self.wens == huidig:
                try:
                    self.mixer.muziek_q.put(f, timeout=0.3)
                    break
                except queue.Full:
                    if not self.wil_spelen:
                        break


# ------------------------------------------------------------------ stem

def decodeer(pad):
    """Een geluidsbestand (mp3, wav, ogg, flac) naar float32 stereo op de afspeelsnelheid."""
    ma = _miniaudio()
    d = ma.decode_file(pad, ma.SampleFormat.SIGNED16, KANALEN, RATE)
    return _naar_float(d.samples)


def _geen_venster():
    return {"creationflags": 0x08000000} if sys.platform == "win32" else {}


class Stem:
    """Maakt gesproken zinnen: eerst de online neurale stem (edge-tts), bij geen internet een stem op het apparaat zelf."""

    def __init__(self, cachemap, log=print, online=None, offline=None):
        self.cache = cachemap
        self.log = log
        os.makedirs(cachemap, exist_ok=True)
        self._online = online or self._edge
        self._offline = offline or self._lokaal
        self.laatste = ""  # "online", "offline" of foutmelding, voor de statusregel
        self._opruimen()

    def _opruimen(self):
        grens = time.time() - 14 * 86400
        for b in os.listdir(self.cache):
            p = os.path.join(self.cache, b)
            try:
                if os.path.isfile(p) and os.path.getmtime(p) < grens:
                    os.remove(p)
            except OSError:
                pass

    def _edge(self, tekst, stem, pad):
        import edge_tts

        async def go():
            await asyncio.wait_for(edge_tts.Communicate(tekst, stem, rate="-4%").save(pad), 12)

        asyncio.run(go())

    def _lokaal(self, tekst, stem, pad):
        if sys.platform == "win32":
            ps = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                  "foreach ($v in $s.GetInstalledVoices()) { if ($v.VoiceInfo.Culture.Name -like 'nl*') { $s.SelectVoice($v.VoiceInfo.Name); break } }; "
                  "$s.SetOutputToWaveFile($env:OMROEP_WAV); $s.Speak($env:OMROEP_TEKST); $s.Dispose()")
            env = dict(os.environ, OMROEP_WAV=pad, OMROEP_TEKST=tekst)
            subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], env=env, check=True, timeout=30, **_geen_venster())
            return
        for prog in ("espeak-ng", "espeak"):
            if shutil.which(prog):
                subprocess.run([prog, "-v", "nl", "-s", "140", "-w", pad, tekst], check=True, timeout=30)
                return
        raise RuntimeError("geen stem op dit apparaat (installeer espeak-ng)")

    def _pcm(self, pad):
        return decodeer(pad)

    def maak(self, tekst, stem):
        sleutel = hashlib.sha1(("%s|%s" % (stem, tekst)).encode("utf-8")).hexdigest()[:24]
        mp3 = os.path.join(self.cache, sleutel + ".mp3")
        if os.path.exists(mp3):
            try:
                self.laatste = "online"
                return self._pcm(mp3)
            except Exception:
                os.remove(mp3)
        tmp = mp3 + ".tmp"
        try:
            self._online(tekst, stem, tmp)
            os.replace(tmp, mp3)
            self.laatste = "online"
            return self._pcm(mp3)
        except Exception as e:
            self.log("online stem mislukt, lokale stem gebruikt:", e)
            try:
                os.remove(tmp)
            except OSError:
                pass
        wav = os.path.join(self.cache, sleutel + ".lokaal.wav")
        try:
            self._offline(tekst, stem, wav)
            self.laatste = "lokaal (geen internet, minder natuurlijk)"
            pcm = self._pcm(wav)
            os.remove(wav)
            return pcm
        except Exception as e:
            self.laatste = "geen stem mogelijk: %s" % e
            self.log(self.laatste)
            return None


# ------------------------------------------------------------------ wat moet er omgeroepen worden

class Omroeper:
    """Beslist welke zinnen nu omgeroepen worden. Puur logica, geen geluid: goed te testen.

    - Bij de eerste stand na het actief worden gelden de nummers die al klaar staan als al omgeroepen.
    - Een nieuw nummer wordt meteen omgeroepen, daarna nog (herhaal-1) keer met de ingestelde tijd ertussen.
    - Een nummer dat van het scherm verdwijnt wordt niet meer omgeroepen.
    - Eigen omroepen (cfg["eigen"]) klinken steeds na hun tussentijd in minuten, de eerste keer een tussentijd na het aanzetten
      (of na het starten). Ze volgen de schakelaar "omroepen" en beginnen opnieuw te tellen als ze uit en weer aan gaan.
    - Losse zinnen van /omroep (data["zeg"]) klinken een keer, ook als de omroep uit staat: wie ze intikt wil ze horen.
    """

    def __init__(self):
        self.toestand = {}
        self.eerste = True
        self.test_gezien = None
        self.eigen = {}
        self.zeg_gezien = set()

    def reset(self):
        self.toestand, self.eerste, self.eigen = {}, True, {}

    def _eigen(self, cfg, nu):
        uit, aan = [], set()
        for e in cfg.get("eigen") or []:
            tekst, minuten = str(e.get("tekst", "")).strip(), max(1, int(e.get("min", 15)))
            if not (cfg.get("omroep") and e.get("aan") and tekst):
                continue
            aan.add(e["id"])
            s = self.eigen.get(e["id"])
            if s is None or s["min"] != minuten:   # nieuw, of de tussentijd is gewijzigd: opnieuw tellen
                s = self.eigen[e["id"]] = {"min": minuten, "volgende": nu + minuten * 60}
            if nu >= s["volgende"]:
                uit.append(tekst)
                s["volgende"] = nu + minuten * 60
        for k in list(self.eigen):
            if k not in aan:
                del self.eigen[k]
        return uit

    def verwerk(self, data, nu):
        if not data.get("actief"):
            self.reset()
            return []
        cfg = data.get("cfg") or STANDAARD_CFG
        klaar = {"%s:%s" % (x["n"], x["ts"]): x for x in data.get("klaar", [])}
        herhaal = max(1, int(cfg.get("herhaal", 1)))
        interval = max(10, int(cfg.get("interval", 60)))
        test = data.get("test")
        zeg = data.get("zeg") or []
        if self.eerste:
            for k in klaar:
                self.toestand[k] = {"keer": herhaal, "volgende": nu}
            self.eerste = False
            if test:
                self.test_gezien = test["id"]
            self.zeg_gezien.update(z["id"] for z in zeg)   # wat al klonk voor deze speler actief werd, niet opnieuw
        for k in list(self.toestand):
            if k not in klaar:
                del self.toestand[k]
        uit = []
        for k in sorted(klaar, key=lambda k: klaar[k]["ts"]):
            if k not in self.toestand:
                self.toestand[k] = {"keer": 0, "volgende": nu} if cfg.get("omroep") else {"keer": herhaal, "volgende": nu}
            s = self.toestand[k]
            if s["keer"] < herhaal and nu >= s["volgende"]:
                if cfg.get("omroep"):
                    uit.append(klaar[k]["zeg"])
                    s["keer"] += 1
                    s["volgende"] = nu + interval
                else:
                    s["keer"] = herhaal  # omroep staat uit: het nummer telt als afgehandeld
        if test and test["id"] != self.test_gezien:
            self.test_gezien = test["id"]
            uit.append(test["zeg"])
        uit.extend(self._eigen(cfg, nu))
        for z in zeg:
            if z["id"] not in self.zeg_gezien:
                self.zeg_gezien.add(z["id"])
                uit.append(z["zeg"])
        if len(self.zeg_gezien) > 200:
            self.zeg_gezien = {z["id"] for z in zeg}
        return uit


# ------------------------------------------------------------------ contact met de bestelsite

class Api:
    def __init__(self, url, key, naam, spelerid, timeout=10):
        self.url, self.key, self.naam, self.id, self.timeout = url.rstrip("/"), key, naam, spelerid, timeout

    def _vraag(self, pad, data=None):
        req = urllib.request.Request(self.url + "/api/" + pad, headers={"X-Print-Key": self.key, "User-Agent": "OliebollenOmroep/1"})
        if data is not None:
            req.data = json.dumps(data).encode()
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            try:
                msg = json.loads(e.read()).get("err")
            except Exception:
                msg = None
            raise RuntimeError(msg or "Fout %s van de bestelsite" % e.code)

    def poll(self, overnemen=False):
        q = {"id": self.id, "naam": self.naam}
        if overnemen:
            q["take"] = "1"
        return self._vraag("omroep/poll?" + urllib.parse.urlencode(q))

    def zet(self, **kw):
        return self._vraag("omroep/set", kw)

    def haal(self, pad):
        """Binair bestand ophalen (het inleidende geluid)."""
        req = urllib.request.Request(self.url + "/api/" + pad, headers={"X-Print-Key": self.key, "User-Agent": "OliebollenOmroep/1"})
        with urllib.request.urlopen(req, timeout=max(self.timeout, 30)) as r:
            return r.read()


# ------------------------------------------------------------------ de speler zelf

def speler_id(statemap):
    os.makedirs(statemap, exist_ok=True)
    p = os.path.join(statemap, "speler-id")
    try:
        with open(p) as f:
            v = f.read().strip()
        if len(v) >= 8:
            return v
    except OSError:
        pass
    v = uuid.uuid4().hex
    with open(p, "w") as f:
        f.write(v)
    return v


class Speler:
    def __init__(self, url, key, naam, muziekmap, statemap, log=print, backend=None, overnemen=False, poll=3.0):
        self.log = log
        self.muziekmap = muziekmap
        self.poll_sec = poll
        self.api = Api(url, key, naam, speler_id(statemap))
        self.mixer = Mixer()
        self.bron = MuziekBron(self.mixer, log)
        self.stem = Stem(os.path.join(statemap, "stemcache"), log)
        self.omroeper = Omroeper()
        self.backend = backend
        self._overnemen = overnemen
        self._stop = threading.Event()
        self._zeg_q = queue.Queue()
        self.cfg = dict(STANDAARD_CFG)
        self.status = {"verbonden": False, "fout": "Starten...", "actief": False, "door": "", "apparaat": ""}
        self.bezig = ""
        self._device = None
        self.intro_map = os.path.join(statemap, "intro")
        self.intro_v = None   # versie van het inleidende geluid dat nu geladen is
        self.intro_pcm = None

    # -- starten en stoppen
    def start(self):
        self.bron.start()
        for doel in (self._poll_lus, self._zeg_lus, self._apparaat_lus):
            threading.Thread(target=doel, daemon=True).start()

    def stop(self):
        self._stop.set()
        self.bron.stop()
        if self._device:
            try:
                self._device.close()
            except Exception:
                pass

    def overnemen(self):
        self._overnemen = True

    # -- knoppen in de app (werken via de bestelsite, zodat /admin dezelfde stand toont)
    def zet(self, **kw):
        try:
            self.cfg.update(self.api.zet(**kw).get("cfg", {}))
            self._pas_toe()
        except Exception as e:
            self.status["fout"] = str(e)

    def test_lokaal(self):
        self._zeg_q.put(self._zin("K12", "testtekst"))

    def _zin(self, nr, sleutel="tekst"):
        z = "%s %s" % (nr[0], nr[1:]) if len(nr) > 1 and nr[0].isalpha() and nr[1:].isdigit() else nr
        return self.cfg.get(sleutel, STANDAARD_CFG[sleutel]).replace("{nummer}", z)

    # -- draden
    def _apparaat_lus(self):
        ma = _miniaudio()
        while not self._stop.is_set() and not self._device:
            try:
                kw = {}
                if self.backend:
                    kw["backends"] = [getattr(ma.Backend, self.backend.upper())]
                dev = ma.PlaybackDevice(output_format=ma.SampleFormat.SIGNED16, nchannels=KANALEN, sample_rate=RATE, buffersize_msec=150, **kw)

                def gen():
                    nodig = yield b""
                    while True:
                        nodig = yield self.mixer.render(nodig)

                g = gen()
                next(g)
                dev.start(g)
                self._device = dev
                self.status["apparaat"] = "ok"
            except Exception as e:
                self.status["apparaat"] = "Geen geluidsuitgang: %s" % e
                self.log(self.status["apparaat"])
                self._stop.wait(10)

    def _pas_toe(self):
        c, m = self.cfg, self.mixer
        m.muziek_vol = max(0, min(100, int(c.get("vMuziek", 40)))) / 100.0
        m.stem_vol = max(0, min(100, int(c.get("vStem", 90)))) / 100.0
        m.dempen = max(0, min(100, int(c.get("dempen", 25)))) / 100.0
        actief = bool(self.status.get("actief"))
        m.muziek_aan = actief and bool(c.get("muziek"))
        self.bron.wens = (c.get("bron", "map"), self.muziekmap, c.get("stream", ""))
        self.bron.wil_spelen = m.muziek_aan or m._gain > 0.001

    def _poll_lus(self):
        while not self._stop.is_set():
            try:
                d = self.api.poll(self._overnemen)
                self._overnemen = False
                self.cfg = dict(STANDAARD_CFG, **(d.get("cfg") or {}))
                self.status.update(verbonden=True, fout="", actief=bool(d.get("actief")), door=d.get("door", ""))
                self._pas_toe()
                if d.get("actief"):
                    self.intro_bijwerken(d.get("intro"))
                for zin in self.omroeper.verwerk(d, time.time()):
                    self._zeg_q.put(zin)
            except Exception as e:
                self.status.update(verbonden=False, fout=str(e))
            self._stop.wait(self.poll_sec)

    def intro_bijwerken(self, info):
        """Het inleidende geluid van de bestelsite: een keer ophalen en bewaren, alleen opnieuw bij een nieuwe versie."""
        if not info:
            if self.intro_v:
                self.intro_v, self.intro_pcm = None, None
            return
        if info.get("v") == self.intro_v:
            return
        try:
            os.makedirs(self.intro_map, exist_ok=True)
            pad = os.path.join(self.intro_map, "%s.%s" % (info["v"], info.get("ext", "mp3")))
            if not os.path.exists(pad):
                data = self.api.haal("omroep/intro")
                with open(pad + ".tmp", "wb") as f:
                    f.write(data)
                os.replace(pad + ".tmp", pad)
            self.intro_pcm = decodeer(pad)
            self.intro_v = info["v"]
            for b in os.listdir(self.intro_map):  # oude versies opruimen
                if not b.startswith(info["v"]):
                    try:
                        os.remove(os.path.join(self.intro_map, b))
                    except OSError:
                        pass
        except Exception as e:
            self.log("inleidend geluid ophalen mislukt:", e)

    def _plaats(self, pcm):
        """Zet een omroep in de rij van de mixer. Komt hij terwijl er nog een omroep klinkt (of de muziek nog zacht staat),
        dan wacht hij zijn beurt af en klinkt het inleidende geluid niet nog een keer."""
        self.mixer.spreek(pcm if self.mixer.aan_het_omroepen else self._met_intro(pcm))

    def _met_intro(self, pcm):
        if self.intro_pcm is not None and self.cfg.get("introAan", True):
            stilte = np.zeros((int(0.3 * RATE), KANALEN), np.float32)
            return np.concatenate([self.intro_pcm, stilte, pcm])
        return pcm

    def _zeg_lus(self):
        while not self._stop.is_set():
            try:
                zin = self._zeg_q.get(timeout=0.5)
            except queue.Empty:
                continue
            self.bezig = zin
            pcm = self.stem.maak(zin, self.cfg.get("stem", STANDAARD_CFG["stem"]))
            if pcm is not None:
                self._plaats(pcm)
            self.bezig = ""

    def regel(self):
        """Een korte statusregel voor het scherm of het logboek."""
        s = self.status
        if s["apparaat"] not in ("ok", ""):
            return s["apparaat"]
        if not s["verbonden"]:
            return "Geen verbinding met de bestelsite: %s" % s["fout"]
        if not s["actief"]:
            return "Niet actief: %s speelt al. Gebruik Overnemen om hier te spelen." % (s["door"] or "een andere speler")
        return "Actief. %s" % (self.bron.info if self.mixer.muziek_aan else "Muziek staat uit.")
