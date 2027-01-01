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

import bonlayout
import label_api
import label_config
import label_core
import label_send
from label_render import lettertype, sjablonen

STANDAARD_VOET = "Uw nummer verschijnt op het scherm bij Klaar. Dit is een wachtnummer, geen kassabon."
MAX_LEEFTIJD = 900  # een bon die ouder is dan 15 minuten (printer was uit) wordt overgeslagen
INDELINGEN = (("beide", "Bon en sticker"), ("bon", "Alleen bon"), ("sticker", "Alleen sticker"))


def bon_data(job, merk, voet):
    """De waarden voor de plaatshouders in de sjablonen bon-kraam en bon-sticker."""
    t = datetime.fromtimestamp(job["created"] + job.get("tzoff", 0), timezone.utc)  # de tijd komt van de server, de klok van de pc doet er niet toe
    return {"nr": job["nr"], "bedrijf": merk, "voet": voet, "tijd": t.strftime("%H:%M"), "betaald": bool(job.get("paid")), "items": job["items"]}


def teken_bon(job, merk, voet, sj=None):
    """Geeft een PIL-afbeelding van 696 stippen breed terug. Geen bedragen: alleen nummer, producten en betaalstatus. De layout staat in sjabloon bon-kraam."""
    return bonlayout.teken((sj or sjablonen()).kies("kraam"), bon_data(job, merk, voet), lettertype)


def teken_sticker(job, logo=None, sj=None):
    """Compacte sticker om op de zak of doos te plakken: groot nummer links, betaalstatus en producten rechts. De layout staat in sjabloon bon-sticker."""
    d = bon_data(job, "", "")
    d["logo"] = logo is not None
    return bonlayout.teken((sj or sjablonen()).kies("sticker"), d, lettertype, logo)


def maak_afdrukken(job, merk, voet, indeling, kopieen=1, logo=None):
    """Lijst met afbeeldingen voor een bestelling: de bon voor de klant, de sticker voor op de bestelling, of beide."""
    ims = []
    if job.get("kind") == "wacht":  # bon met volgnummer voor een online bestelling die zich meldt: alleen de bon, geen sticker
        indeling = "bon"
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
    sj = sjablonen()
    q = {"printer": cfg.get("bon_naam", "")}
    if laatste_fout or sj.fout:
        q["err"] = laatste_fout or sj.fout
    data = label_api.haal(cfg["url"], cfg["sleutel"], pad="bon/next", **q)
    fout, aantal = "", 0
    for job in data.get("jobs", []):
        job["tzoff"] = data.get("tzoff", 0)
        if not (str(job.get("nr", ""))[:1] in ("K", "S") or job.get("kind") == "wacht"):  # bestellingen aan de kraam (K1, S1 ...) en volgnummerbonnen; nooit de bon van een voorbestelling (#17)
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
            ims = maak_afdrukken(job, data.get("brand") or "Bon", data.get("foot") or STANDAARD_VOET, cfg.get("kraam_indeling", "beide"), int(cfg.get("kraam_kopieen") or 1), logo)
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
