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

BREEDTE = 696  # afdrukbare breedte van een 62 mm etiket (DK-22205) in stippen (300 dpi)
FONT_VET = os.environ.get("BON_FONT_BOLD", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
FONT_NORMAAL = os.environ.get("BON_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")


def env(naam, standaard=""):
    return os.environ.get(naam, standaard).strip()


def log(*a):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), *a, flush=True)


def font(pad, grootte):
    try:
        return ImageFont.truetype(pad, grootte)
    except OSError:
        return ImageFont.load_default(grootte)  # nooit zonder lettertype komen te zitten; installeer fonts-dejavu-core voor het nette uiterlijk


def breedte(d, tekst, f):
    return d.textlength(tekst, font=f)


def omwikkel(d, tekst, f, max_b):
    """Tekst in regels verdelen die binnen max_b stippen passen."""
    regels, huidig = [], ""
    for w in tekst.split():
        probeer = (huidig + " " + w).strip()
        if breedte(d, probeer, f) <= max_b or not huidig:
            huidig = probeer
        else:
            regels.append(huidig)
            huidig = w
    if huidig:
        regels.append(huidig)
    return regels or [""]


def teken_bon(job, merk, voet):
    """Geeft een PIL-afbeelding van 696 stippen breed terug. Geen bedragen: alleen nummer, producten en betaalstatus."""
    rand = 28
    b = BREEDTE
    im = Image.new("L", (b, 1800), 255)
    d = ImageDraw.Draw(im)
    y = 22

    def midden(tekst, f, y, vul=0):
        d.text(((b - breedte(d, tekst, f)) / 2, y), tekst, font=f, fill=vul)

    f_merk = font(FONT_VET, 40)
    for r in omwikkel(d, merk, f_merk, b - 2 * rand):
        midden(r, f_merk, y)
        y += 50
    y += 8
    d.line([(rand, y), (b - rand, y)], fill=0, width=3)
    y += 18

    midden("UW NUMMER", font(FONT_VET, 36), y)
    y += 52
    gr = 270
    f_nr = font(FONT_VET, gr)
    box = d.textbbox((0, 0), job["nr"], font=f_nr)
    while box[2] - box[0] > b - 2 * rand and gr > 60:  # lange nummers (K100 en hoger) kleiner maken zodat ze passen
        gr -= 10
        f_nr = font(FONT_VET, gr)
        box = d.textbbox((0, 0), job["nr"], font=f_nr)
    midden(job["nr"], f_nr, y - box[1])
    y += (box[3] - box[1]) + 26

    # betaalstatus: zwart vlak als er nog afgerekend moet worden (valt op), omlijnd als het al betaald is
    betaald = bool(job.get("paid"))
    tekst = "BETAALD" if betaald else "NOG AFREKENEN"
    f_st = font(FONT_VET, 58)
    tb = d.textbbox((0, 0), tekst, font=f_st)
    h = (tb[3] - tb[1]) + 40
    x0, x1 = rand + 40, b - rand - 40
    if betaald:
        d.rounded_rectangle([x0, y, x1, y + h], radius=22, outline=0, width=6, fill=255)
        kleur = 0
    else:
        d.rounded_rectangle([x0, y, x1, y + h], radius=22, fill=0)
        kleur = 255
    d.text(((b - (tb[2] - tb[0])) / 2 - tb[0], y + 20 - tb[1]), tekst, font=f_st, fill=kleur)
    y += h + 34

    f_it = font(FONT_VET, 50)
    f_aant = font(FONT_VET, 50)
    for it in job["items"]:
        aant = "%d x" % it["qty"]
        wa = breedte(d, aant, f_aant) + 20
        regels = omwikkel(d, it["name"], f_it, b - 2 * rand - wa)
        d.text((rand, y), aant, font=f_aant, fill=0)
        for r in regels:
            d.text((rand + wa, y), r, font=f_it, fill=0)
            y += 60
        y += 6
    y += 6
    d.line([(rand, y), (b - rand, y)], fill=0, width=3)
    y += 16

    t = datetime.fromtimestamp(job["created"] + job.get("tzoff", 0), timezone.utc)  # de tijd komt van de server, de klok van de Pi doet er niet toe
    f_k = font(FONT_NORMAAL, 34)
    midden("Besteld om " + t.strftime("%H:%M"), f_k, y)
    y += 52
    f_v = font(FONT_NORMAAL, 32)
    for r in omwikkel(d, voet, f_v, b - 2 * rand):
        midden(r, f_v, y)
        y += 42
    y += 24
    return im.crop((0, 0, b, y))


def laad_logo(url):
    """Haalt het logo van de bestelsite op (een keer per dag, daarna uit de cache) en maakt er zwart-wit van. Geeft None als er geen bruikbaar logo is."""
    if env("BON_LOGO", "1") == "0":
        return None
    bestand = env("BON_LOGO_FILE")
    cache = os.path.join(os.path.dirname(env("BON_STATE", "/var/lib/bonprinter/geprint.json")), "logo.img")
    try:
        if bestand:
            raw = open(bestand, "rb").read()
        elif url:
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
            log("logo is een SVG: dat kan niet geprint worden, zet een PNG of JPG als logo op de bestelsite (of BON_LOGO_FILE)")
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


def teken_sticker(job, logo=None):
    """Compacte sticker om op de zak of doos te plakken: groot nummer links, betaalstatus en producten rechts."""
    b, rand = BREEDTE, 24
    zone = 230  # breedte van het nummer-vak links
    im = Image.new("L", (b, 1200), 255)
    d = ImageDraw.Draw(im)
    gr = 200
    f_nr = font(FONT_VET, gr)
    box = d.textbbox((0, 0), job["nr"], font=f_nr)
    while box[2] - box[0] > zone and gr > 50:
        gr -= 8
        f_nr = font(FONT_VET, gr)
        box = d.textbbox((0, 0), job["nr"], font=f_nr)
    nr_h = box[3] - box[1]
    lg = None
    if logo is not None:  # logo boven het nummer, past in het vak links
        lh = 100
        lg = logo.copy()
        lg.thumbnail((zone, lh), Image.LANCZOS)
        lg = lg.convert("1", dither=Image.NONE) if lg.mode != "1" else lg

    x0 = rand + zone + 36  # rechterkant begint na het nummer en een streep
    breed_r = b - rand - x0
    y = 22
    betaald = bool(job.get("paid"))
    tekst = "BETAALD" if betaald else "NOG AFREKENEN"
    gs = 40
    f_st = font(FONT_VET, gs)
    tb = d.textbbox((0, 0), tekst, font=f_st)
    while tb[2] - tb[0] > breed_r - 30 and gs > 20:  # tekst moet in het vlak passen
        gs -= 2
        f_st = font(FONT_VET, gs)
        tb = d.textbbox((0, 0), tekst, font=f_st)
    h = (tb[3] - tb[1]) + 26
    if betaald:
        d.rounded_rectangle([x0, y, x0 + breed_r, y + h], radius=14, outline=0, width=5, fill=255)
        kleur = 0
    else:
        d.rounded_rectangle([x0, y, x0 + breed_r, y + h], radius=14, fill=0)
        kleur = 255
    d.text((x0 + (breed_r - (tb[2] - tb[0])) / 2 - tb[0], y + 13 - tb[1]), tekst, font=f_st, fill=kleur)
    y += h + 20
    gi = 40
    f_it = font(FONT_VET, gi)
    langste = max([breedte(d, "%d x " % it["qty"], f_it) + max(breedte(d, w, f_it) for w in it["name"].split() or [" "]) for it in job["items"]] or [0])
    while langste > breed_r and gi > 22:  # het langste woord moet op een regel passen
        gi -= 2
        f_it = font(FONT_VET, gi)
        langste = max([breedte(d, "%d x " % it["qty"], f_it) + max(breedte(d, w, f_it) for w in it["name"].split() or [" "]) for it in job["items"]] or [0])
    for it in job["items"]:
        aant = "%d x" % it["qty"]
        wa = breedte(d, aant, f_it) + 14
        regels = omwikkel(d, it["name"], f_it, breed_r - wa)
        d.text((x0, y), aant, font=f_it, fill=0)
        for r in regels:
            d.text((x0 + wa, y), r, font=f_it, fill=0)
            y += gi + 8
        y += 4
    t = datetime.fromtimestamp(job["created"] + job.get("tzoff", 0), timezone.utc)
    f_k = font(FONT_NORMAAL, 28)
    d.text((x0, y + 4), t.strftime("%H:%M"), font=f_k, fill=0)
    y += 44
    lg_h = (lg.size[1] + 14) if lg is not None else 0
    hoogte = max(y, nr_h + 60 + lg_h, 190 + lg_h) + 8
    nr_y = lg_h + (hoogte - lg_h - nr_h) / 2
    d.text((rand - box[0], nr_y - box[1]), job["nr"], font=f_nr, fill=0)
    if lg is not None:
        im.paste(lg.convert("L"), (rand + (zone - lg.size[0]) // 2, 22))
    d.line([(rand + zone + 18, 22), (rand + zone + 18, hoogte - 22)], fill=0, width=3)
    return im.crop((0, 0, b, hoogte))


def maak_afdrukken(job, merk, voet, indeling, kopieen=1, logo_url=""):
    """Lijst met afbeeldingen voor een bestelling: de bon voor de klant, de sticker voor op de bestelling, of beide."""
    ims = []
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


def voet():
    return env("BON_FOOTER", "Uw nummer verschijnt op het scherm bij Klaar. Dit is een wachtnummer, geen kassabon.")


def indeling():
    """BON_LAYOUT: bon (alleen de bon voor de klant), sticker (alleen de sticker voor de bestelling) of beide (standaard)."""
    x = env("BON_LAYOUT", "beide").lower()
    return x if x in ("bon", "sticker", "beide") else "beide"


def voorbeeld():
    return {"id": 0, "req": 1, "nr": "K12", "paid": 0, "created": int(time.time()), "tzoff": 3600,
            "items": [{"name": "Oliebollen", "qty": 12}, {"name": "Appelbeignets", "qty": 4}]}


def ronde(basis, sleutel, geprint, laatste_fout):
    """Een keer ophalen en printen. Geeft de laatste printfout terug (leeg = alles goed)."""
    data = api("bon/next", sleutel, basis, query={"err": laatste_fout} if laatste_fout else None)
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
            stuur_naar_printer(maak_afdrukken(job, data.get("brand") or "Bon", voet(), indeling(), int(env("BON_COPIES", "1")), data.get("logo") or ""))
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
    merk = env("BON_BRAND", "Arnolds Fun & Foods")
    if a[:1] == ["--preview"]:  # tekent bon en sticker naar PNG, bijvoorbeeld bon.png en bon-sticker.png
        naam = a[1] if len(a) > 1 else "bon-voorbeeld.png"
        teken_bon(voorbeeld(), merk, voet()).save(naam)
        teken_sticker(voorbeeld(), laad_logo(env("BON_LOGO_URL"))).save(os.path.splitext(naam)[0] + "-sticker.png")
        return
    if a[:1] == ["--test-print"]:
        stuur_naar_printer(maak_afdrukken(voorbeeld(), merk, voet(), indeling(), 1, env("BON_LOGO_URL")))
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
