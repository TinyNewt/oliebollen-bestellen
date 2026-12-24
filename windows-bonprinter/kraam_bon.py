"""Bonnen voor bestellingen aan de kraam (walk-in), zoals de Raspberry Pi bonprinter ze maakt: een bon voor de klant en een sticker voor op de bestelling.

Het programma haalt ze zelf op bij de bestelsite (hetzelfde als de bonprinter in ../linux-bonprinter): het belt uit, de site hoeft de pc nooit te bereiken.
Zet dit maar op een plek aan: op de Pi of in dit programma, anders komen de bonnen dubbel.
Copyright (C) Arnolds Fun & Foods. Licentie: AGPL-3.0.
"""
import json
import os
import threading
import time
from datetime import datetime, timezone

from PIL import Image, ImageDraw

import label_api
import label_config
import label_core
import label_send
from label_render import BREEDTE, breedte, lettertype, omwikkel

STANDAARD_VOET = "Uw nummer verschijnt op het scherm bij Klaar. Dit is een wachtnummer, geen kassabon."
MAX_LEEFTIJD = 900  # een bon die ouder is dan 15 minuten (printer was uit) wordt overgeslagen
INDELINGEN = (("beide", "Bon en sticker"), ("bon", "Alleen bon"), ("sticker", "Alleen sticker"))


def teken_bon(job, merk, voet):
    """Geeft een PIL-afbeelding van 696 stippen breed terug. Geen bedragen: alleen nummer, producten en betaalstatus."""
    rand = 28
    b = BREEDTE
    im = Image.new("L", (b, 1800), 255)
    d = ImageDraw.Draw(im)
    y = 22

    def midden(tekst, f, y, vul=0):
        d.text(((b - breedte(d, tekst, f)) / 2, y), tekst, font=f, fill=vul)

    f_merk = lettertype("sansvet", 40)
    for r in omwikkel(d, merk, f_merk, b - 2 * rand):
        midden(r, f_merk, y)
        y += 50
    y += 8
    d.line([(rand, y), (b - rand, y)], fill=0, width=3)
    y += 18

    midden("UW NUMMER", lettertype("sansvet", 36), y)
    y += 52
    gr = 270
    f_nr = lettertype("sansvet", gr)
    box = d.textbbox((0, 0), job["nr"], font=f_nr)
    while box[2] - box[0] > b - 2 * rand and gr > 60:  # lange nummers (K100 en hoger) kleiner maken zodat ze passen
        gr -= 10
        f_nr = lettertype("sansvet", gr)
        box = d.textbbox((0, 0), job["nr"], font=f_nr)
    midden(job["nr"], f_nr, y - box[1])
    y += (box[3] - box[1]) + 26

    # betaalstatus: zwart vlak als er nog afgerekend moet worden (valt op), omlijnd als het al betaald is
    betaald = bool(job.get("paid"))
    tekst = "BETAALD" if betaald else "NOG AFREKENEN"
    f_st = lettertype("sansvet", 58)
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

    f_it = lettertype("sansvet", 50)
    f_aant = lettertype("sansvet", 50)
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
    f_k = lettertype("sans", 34)
    midden("Besteld om " + t.strftime("%H:%M"), f_k, y)
    y += 52
    f_v = lettertype("sans", 32)
    for r in omwikkel(d, voet, f_v, b - 2 * rand):
        midden(r, f_v, y)
        y += 42
    y += 24
    return im.crop((0, 0, b, y))


def teken_sticker(job, logo=None):
    """Compacte sticker om op de zak of doos te plakken: groot nummer links, betaalstatus en producten rechts."""
    b, rand = BREEDTE, 24
    zone = 230  # breedte van het nummer-vak links
    im = Image.new("L", (b, 1200), 255)
    d = ImageDraw.Draw(im)
    gr = 200
    f_nr = lettertype("sansvet", gr)
    box = d.textbbox((0, 0), job["nr"], font=f_nr)
    while box[2] - box[0] > zone and gr > 50:
        gr -= 8
        f_nr = lettertype("sansvet", gr)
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
    f_st = lettertype("sansvet", gs)
    tb = d.textbbox((0, 0), tekst, font=f_st)
    while tb[2] - tb[0] > breed_r - 30 and gs > 20:  # tekst moet in het vlak passen
        gs -= 2
        f_st = lettertype("sansvet", gs)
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
    f_it = lettertype("sansvet", gi)
    langste = max([breedte(d, "%d x " % it["qty"], f_it) + max(breedte(d, w, f_it) for w in it["name"].split() or [" "]) for it in job["items"]] or [0])
    while langste > breed_r and gi > 22:  # het langste woord moet op een regel passen
        gi -= 2
        f_it = lettertype("sansvet", gi)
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
    f_k = lettertype("sans", 28)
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


def maak_afdrukken(job, merk, voet, indeling, kopieen=1, logo=None):
    """Lijst met afbeeldingen voor een bestelling: de bon voor de klant, de sticker voor op de bestelling, of beide."""
    ims = []
    if indeling in ("bon", "beide"):
        ims += [teken_bon(job, merk, voet)] * max(1, kopieen)
    if indeling in ("sticker", "beide"):
        ims.append(teken_sticker(job, logo))
    return ims


def voorbeeld():
    return {"id": 0, "req": 1, "nr": "K12", "paid": 0, "created": int(time.time()), "tzoff": 3600,
            "items": [{"name": "Oliebollen", "qty": 12}, {"name": "Appelbeignets", "qty": 4}]}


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
        except OSError:
            pass


def ronde(cfg, geprint, laatste_fout, melding=None):
    """Een keer ophalen en printen. Geeft (laatste printfout, aantal geprint) terug. Een lege fout betekent dat alles goed ging."""
    data = label_api.haal(cfg["url"], cfg["sleutel"], pad="bon/next", **({"err": laatste_fout} if laatste_fout else {}))
    fout, aantal = "", 0
    for job in data.get("jobs", []):
        job["tzoff"] = data.get("tzoff", 0)
        if not str(job.get("nr", "")).startswith("K"):  # alleen bestellingen aan de kraam (K1, K2 ...): nooit een voorbestelling (#17)
            continue
        key = "%s:%s" % (job["id"], job["req"])
        if geprint.heeft(key):
            label_api.stuur(cfg["url"], cfg["sleutel"], "bon/done", {"id": job["id"], "req": job["req"]})
            continue
        if data["now"] - job["created"] > MAX_LEEFTIJD and job["req"] == 1:
            if melding:
                melding("Bon %s was te oud (printer was uit?) en is overgeslagen." % job["nr"])
            label_api.stuur(cfg["url"], cfg["sleutel"], "bon/done", {"id": job["id"], "req": job["req"]})
            continue
        try:
            printer = label_send.kies_printer(cfg.get("printer", ""))
            if not printer:
                raise RuntimeError("geen printer gekozen")
            logo = label_core.zoek_logo(data)[0]
            ims = maak_afdrukken(job, data.get("brand") or "Bon", label_config.voettekst(), cfg.get("kraam_indeling", "beide"), int(cfg.get("kraam_kopieen") or 1), logo)
            label_send.stuur(printer, ims)
        except Exception as e:  # printer uit, papier op, klep open ...
            fout = (str(e) or e.__class__.__name__)[:80]
            break  # volgorde bewaren: eerst deze, later de rest
        geprint.voeg_toe(key)
        aantal += 1
        if melding:
            melding("Bon %s afgedrukt om %s." % (job["nr"], time.strftime("%H:%M:%S")))
        label_api.stuur(cfg["url"], cfg["sleutel"], "bon/done", {"id": job["id"], "req": job["req"]})
    return fout, aantal


class Poller(threading.Thread):
    """Haalt op de achtergrond elke paar seconden nieuwe kraambonnen op en print ze. melding(tekst, ok) wordt vanuit de thread aangeroepen."""

    def __init__(self, haal_cfg, melding, pauze=3.0):
        super().__init__(daemon=True)
        self.haal_cfg, self.melding, self.pauze = haal_cfg, melding, pauze
        self.stop = threading.Event()

    def run(self):
        geprint = Geprint(os.path.join(label_config.map_pad(), "kraam-geprint.json"))
        fout, wacht, laatste_ok = "", self.pauze, ""
        self.melding("wacht op bestellingen aan de kraam ...", True)
        while not self.stop.is_set():
            cfg = self.haal_cfg()
            try:
                fout, n = ronde(cfg, geprint, fout, lambda t: self.melding(t, True))
                if fout:
                    self.melding("Afdrukken mislukt: %s. Nieuwe poging volgt." % fout, False)
                    wacht = 10.0
                else:
                    wacht = self.pauze
                    if n == 0:
                        self.melding(laatste_ok or "wacht op bestellingen aan de kraam ...", True)
            except label_api.ApiFout as e:
                self.melding("%s" % e, False)
                wacht = min(60.0, max(wacht, 3.0) * 2)
            except Exception as e:
                self.melding("geen verbinding (%s)" % e, False)
                wacht = min(60.0, max(wacht, 3.0) * 2)
            self.stop.wait(wacht)
