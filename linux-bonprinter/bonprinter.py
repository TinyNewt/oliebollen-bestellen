#!/usr/bin/env python3
"""Bonnenprinter voor de oliebollenkraam (Brother QL-570, etiket DK-22205 van 62 mm).

Haalt zelf bestellingen aan de kraam op bij besteloliebol.nl (de Pi belt uit, er hoeft
niets openstaand te zijn op internet), tekent de bon en print die.

Gebruik:
  bonprinter.py                  draaien als dienst (haalt elke paar seconden nieuwe bonnen op)
  bonprinter.py --preview x.png  alleen een voorbeeldbon en -sticker tekenen (x.png en x-sticker.png, geen printer nodig)
  bonprinter.py --test-print     een voorbeeldbon printen
  bonprinter.py --once           een keer ophalen en printen, dan stoppen

Instellingen staan in omgevingsvariabelen (zie bonprinter.env.example).
Copyright (C) Arnolds Fun & Foods. Licentie: AGPL-3.0.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from PIL import Image, ImageDraw, ImageFont, ImageOps

import bonlayout

BREEDTE = 696  # afdrukbare breedte van een 62 mm etiket (DK-22205) in stippen (300 dpi)
FONT_VET = os.environ.get("BON_FONT_BOLD", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
FONT_NORMAAL = os.environ.get("BON_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")


def env(naam, standaard=""):
    return os.environ.get(naam, standaard).strip()


SJ = bonlayout.Sjablonen(os.path.join(os.path.dirname(os.environ.get("BON_STATE", "/var/lib/bonprinter/geprint.json")), "layout.json"), bonlayout.STANDAARD)


def log(*a):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), *a, flush=True)


def font(pad, grootte):
    try:
        return ImageFont.truetype(pad, grootte)
    except OSError:
        return ImageFont.load_default(grootte)  # nooit zonder lettertype komen te zitten; installeer fonts-dejavu-core voor het nette uiterlijk


def fonts(soort, grootte):
    """Lettertypen voor de sjablonen. Op de Pi alleen DejaVu (vet of normaal): serif en smal vallen terug op vet."""
    if soort in ("sans", "normaal"):
        return font(FONT_NORMAAL, grootte)
    if soort in ("serif", "smal"):  # met fonts-dejavu-core (en -extra voor smal) staan deze er; anders vet sans-serif
        pad = os.path.dirname(FONT_VET)
        for n in (["DejaVuSerifCondensed-Bold.ttf"] if soort == "smal" else []) + ["DejaVuSerif-Bold.ttf"]:
            if os.path.exists(os.path.join(pad, n)):
                return font(os.path.join(pad, n), grootte)
    return font(FONT_VET, grootte)


def bon_data(job, merk, voet):
    """De waarden voor de plaatshouders in de sjablonen bon-kraam en bon-sticker."""
    t = datetime.fromtimestamp(job["created"] + job.get("tzoff", 0), timezone.utc)  # de tijd komt van de server, de klok van de Pi doet er niet toe
    return {"nr": job["nr"], "bedrijf": merk, "voet": voet, "tijd": t.strftime("%H:%M"), "betaald": bool(job.get("paid")), "items": job["items"]}


def teken_bon(job, merk, voet, sj=None):
    """Geeft een PIL-afbeelding van 696 stippen breed terug. Geen bedragen: alleen nummer, producten en betaalstatus. De layout staat in sjabloon bon-kraam."""
    return bonlayout.teken((sj or SJ).kies("kraam"), bon_data(job, merk, voet), fonts)


def laad_logo(url):
    """Haalt het logo van de bestelsite op (een keer per dag, daarna uit de cache) en maakt er zwart-wit van. Geeft None als er geen bruikbaar logo is."""
    cache = os.path.join(os.path.dirname(env("BON_STATE", "/var/lib/bonprinter/geprint.json")), "logo.img")
    try:
        if url:
            vers = os.path.exists(cache) and os.path.exists(cache + ".url") and open(cache + ".url").read() == url and time.time() - os.path.getmtime(cache) < 86400
            if not vers:
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": "bonprinter/1.0"})
                    with urllib.request.urlopen(req, timeout=15) as r:
                        data = r.read(3_000_000)
                    os.makedirs(os.path.dirname(cache), exist_ok=True)
                    open(cache, "wb").write(data)
                    open(cache + ".url", "w").write(url)
                except Exception as e:  # geen internet of logo weg: liever de oude cache dan geen logo
                    log("logo ophalen mislukt:", e)
            raw = open(cache, "rb").read() if os.path.exists(cache) else b""
        else:
            return None
        if not raw:
            return None
        import io
        if raw.lstrip()[:1] == b"<":
            log("logo is een SVG: dat kan niet geprint worden, zet een PNG of JPG als logo op de bestelsite ")
            return None
        im = Image.open(io.BytesIO(raw))
        im.load()
        if im.mode in ("RGBA", "LA", "P"):  # doorzichtig wordt wit
            im = im.convert("RGBA")
            achter = Image.new("RGBA", im.size, (255, 255, 255, 255))
            im = Image.alpha_composite(achter, im)
        g = ImageOps.autocontrast(im.convert("L"), cutoff=1)
        return g.convert("1")  # rasteren (dither): ook gekleurde en grijze logo's blijven leesbaar op een zwart-wit printer
    except Exception as e:  # bijvoorbeeld een SVG of een kapot bestand: de sticker werkt gewoon zonder logo
        log("logo niet bruikbaar:", e)
        return None


def teken_sticker(job, logo=None, sj=None):
    """Compacte sticker om op de zak of doos te plakken: groot nummer links, betaalstatus en producten rechts. De layout staat in sjabloon bon-sticker."""
    d = bon_data(job, "", "")
    d["logo"] = logo is not None
    return bonlayout.teken((sj or SJ).kies("sticker"), d, fonts, logo)


def maak_afdrukken(job, merk, voet, indeling, kopieen=1, logo_url=""):
    """Lijst met afbeeldingen voor een bestelling: de bon voor de klant, de sticker voor op de bestelling, of beide."""
    ims = []
    if job.get("kind") == "wacht":  # bon met volgnummer voor een online bestelling die zich meldt: alleen de bon, geen sticker
        indeling = "bon"
    if indeling in ("bon", "beide"):
        ims += [teken_bon(job, merk, voet)] * max(1, kopieen)
    if indeling in ("sticker", "beide"):
        ims.append(teken_sticker(job, laad_logo(logo_url)))
    return ims


def stuur_naar_printer(ims):
    # pas hier importeren zodat --preview ook werkt op een computer zonder brother_ql
    from brother_ql.backends.helpers import send
    from brother_ql.conversion import convert
    from brother_ql.raster import BrotherQLRaster

    model = env("BON_MODEL", "QL-570")
    etiket = env("BON_LABEL", "62")  # 62 = endless 62 mm = DK-22205
    printer = env("BON_PRINTER", "usb://0x04f9:0x2028")
    backend = env("BON_BACKEND", "pyusb")
    qlr = BrotherQLRaster(model)  # alles van een bestelling in een opdracht, met een snee na elk etiket
    qlr.exception_on_warning = True
    instr = convert(qlr, [im.convert("RGB") for im in ims], label=etiket, rotate="0", threshold=70.0, dither=False, compress=False, red=False, dpi_600=False, hq=True, cut=True)
    res = send(instr, printer, backend_identifier=backend, blocking=True)
    if not res.get("did_print"):
        raise RuntimeError("printer meldt: niet geprint (%s)" % (res.get("printer_state") or res.get("outcome") or "onbekend"))


def api(pad, sleutel, basis, data=None, query=None):
    url = basis.rstrip("/") + "/api/" + pad
    if query:
        url += "?" + urllib.parse.urlencode(query)
    kop = {"X-Print-Key": sleutel, "User-Agent": "bonprinter/1.0"}
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        kop["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=kop)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode())


class Geprint:
    """Onthoudt wat al geprint is, zodat een bon nooit dubbel komt als het bevestigen even mislukt."""

    def __init__(self, pad):
        self.pad = pad
        try:
            with open(pad) as f:
                self.keys = json.load(f)
        except (OSError, ValueError):
            self.keys = []

    def heeft(self, key):
        return key in self.keys

    def voeg_toe(self, key):
        self.keys = (self.keys + [key])[-300:]
        try:
            os.makedirs(os.path.dirname(self.pad), exist_ok=True)
            with open(self.pad, "w") as f:
                json.dump(self.keys, f)
        except OSError as e:
            log("kan geprint-lijst niet bewaren:", e)


def voet(data=None):
    """De voettekst uit het beheer van de bestelsite (voor alle bonprinters gelijk), anders de standaardtekst."""
    if data and data.get("foot"):
        return data["foot"]
    return "Uw nummer verschijnt op het scherm bij Klaar. Dit is een wachtnummer, geen kassabon."


def site_info():
    """Bedrijfsnaam, logo en teksten van de bestelsite (beheer), voor --preview en --test-print. Lukt dat niet (geen BON_URL/BON_KEY of geen internet), dan een voorbeeld zonder logo."""
    basis, sleutel = env("BON_URL"), env("BON_KEY")
    if basis and len(sleutel) >= 16:
        try:
            return api("bon/info", sleutel, basis)
        except Exception as e:
            log("logo en teksten van de bestelsite ophalen mislukt, voorbeeld zonder:", e)
    return {}


def indeling():
    """BON_LAYOUT: bon (alleen de bon voor de klant), sticker (alleen de sticker voor de bestelling) of beide (standaard)."""
    x = env("BON_LAYOUT", "beide").lower()
    return x if x in ("bon", "sticker", "beide") else "beide"


def voorbeeld():
    return {"id": 0, "req": 1, "nr": "K12", "paid": 0, "created": int(time.time()), "tzoff": 3600,
            "items": [{"name": "Oliebollen", "qty": 12}, {"name": "Appelbeignets", "qty": 4}]}


def sjabloon_test(naam, sj):
    """Tekent een voorbeeld met een nieuw sjabloon: een fout erin merken we nu, niet pas bij de eerste klant."""
    if naam == "kraam":
        teken_bon(voorbeeld(), "Voorbeeld", voet(), bonlayout.Sjablonen("", {"kraam": sj}))
    elif naam == "sticker":
        teken_sticker(voorbeeld(), None, bonlayout.Sjablonen("", {"sticker": sj}))


def ververs_sjablonen(basis, sleutel, data):
    """Heeft de bestelsite een andere layout dan wij gebruiken, dan halen we die op en gebruiken die vanaf nu (ook na een herstart)."""
    if not SJ.nodig(data.get("lh")):
        return
    lay = api("bon/layout", sleutel, basis)
    fout = SJ.zet(lay.get("hash"), lay.get("sjablonen"), sjabloon_test)
    log("nieuwe layout van de bestelsite gebruikt" + ((", maar " + fout + " (standaard gebruikt)") if fout else ""))


def ronde(basis, sleutel, geprint, laatste_fout):
    """Een keer ophalen en printen. Geeft de laatste printfout terug (leeg = alles goed)."""
    q = {"printer": env("BON_NAME")}
    if laatste_fout or SJ.fout:
        q["err"] = laatste_fout or SJ.fout
    data = api("bon/next", sleutel, basis, query=q)
    try:
        ververs_sjablonen(basis, sleutel, data)
    except Exception as e:  # layout ophalen mislukt: gewoon met de huidige verder, de bonnen gaan voor
        log("layout ophalen mislukt:", e)
    max_leeftijd = int(env("BON_MAX_AGE", "900"))
    fout = ""
    for job in data.get("jobs", []):
        job["tzoff"] = data.get("tzoff", 0)
        key = "%s:%s" % (job["id"], job["req"])
        if geprint.heeft(key):
            api("bon/done", sleutel, basis, {"id": job["id"], "req": job["req"]})
            continue
        if data["now"] - job["created"] > max_leeftijd and job["req"] == 1:
            log("bon", job["nr"], "is te oud (printer was uit?), overgeslagen")
            api("bon/done", sleutel, basis, {"id": job["id"], "req": job["req"]})
            continue
        try:
            stuur_naar_printer(maak_afdrukken(job, data.get("brand") or "Bon", voet(data), indeling(), int(env("BON_COPIES", "1")), data.get("logo") or ""))
        except Exception as e:  # printer uit, papier op, klep open ...
            fout = str(e)[:80] or e.__class__.__name__
            log("printen van", job["nr"], "mislukt:", fout)
            break  # volgorde bewaren: eerst deze, later de rest
        geprint.voeg_toe(key)
        log("bon", job["nr"], "geprint")
        api("bon/done", sleutel, basis, {"id": job["id"], "req": job["req"]})
    return fout


def main():
    a = sys.argv[1:]
    if a[:1] == ["--preview"]:  # tekent bon en sticker naar PNG, bijvoorbeeld bon.png en bon-sticker.png
        naam = a[1] if len(a) > 1 else "bon-voorbeeld.png"
        d = site_info()
        teken_bon(voorbeeld(), d.get("brand") or "Voorbeeld", voet(d)).save(naam)
        teken_sticker(voorbeeld(), laad_logo(d.get("logo") or "")).save(os.path.splitext(naam)[0] + "-sticker.png")
        return
    if a[:1] == ["--test-print"]:
        d = site_info()
        stuur_naar_printer(maak_afdrukken(voorbeeld(), d.get("brand") or "Voorbeeld", voet(d), indeling(), 1, d.get("logo") or ""))
        log("testbon geprint (%s)" % indeling())
        return
    basis, sleutel = env("BON_URL"), env("BON_KEY")
    if not basis or len(sleutel) < 16:
        sys.exit("Zet BON_URL en BON_KEY (minimaal 16 tekens, gelijk aan PRINT_KEY in config.php) in bonprinter.env")
    geprint = Geprint(env("BON_STATE", "/var/lib/bonprinter/geprint.json"))
    pauze, wacht, fout = float(env("BON_POLL", "3")), 3.0, ""
    log("bonprinter gestart, haalt bonnen op bij", basis)
    while True:
        try:
            fout = ronde(basis, sleutel, geprint, fout)
            wacht = pauze if not fout else 10.0
        except urllib.error.HTTPError as e:
            log("server antwoordt", e.code, "(controleer BON_KEY / PRINT_KEY)")
            wacht = min(60.0, wacht * 2)
        except Exception as e:  # geen internet o.i.d.: rustig opnieuw proberen
            log("geen verbinding:", e)
            wacht = min(60.0, wacht * 2)
        if a[:1] == ["--once"]:
            return
        time.sleep(wacht)


if __name__ == "__main__":
    main()
