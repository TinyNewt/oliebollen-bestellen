"""Instellingen en eigen teksten van het programma (in uw gebruikersmap, niet naast het programma)."""
import json
import os
import shutil
import sys

from label_render import STANDAARD_GROET, STANDAARD_TIP


def map_pad():
    if sys.platform.startswith("win"):
        basis = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(basis, "Oliebollen Labelprinter")
    return os.path.join(os.path.expanduser("~"), ".config", "oliebollen-labelprinter")


LOGO_BESTANDEN = ("logo.png", "logo.jpg", "logo.jpeg", "logo.webp", "logo.bmp", "logo.gif")


def lokaal_logo():
    """Eigen logo in de programmamap (logo.png of logo.jpg): dat gaat voor het logo van de site."""
    for n in LOGO_BESTANDEN:
        p = os.path.join(map_pad(), n)
        if os.path.isfile(p):
            return p
    return ""


def zet_logo(bron):
    """Kopieert een gekozen afbeelding als eigen logo (en ruimt een eerder logo op). bron leeg = eigen logo verwijderen."""
    os.makedirs(map_pad(), exist_ok=True)
    for n in LOGO_BESTANDEN:
        try:
            os.remove(os.path.join(map_pad(), n))
        except OSError:
            pass
    if bron:
        ext = os.path.splitext(bron)[1].lower()
        doel = "logo" + (ext if ("logo" + ext) in LOGO_BESTANDEN else ".png")
        from PIL import Image
        Image.open(bron).load()  # geeft een fout als het geen afbeelding is
        shutil.copyfile(bron, os.path.join(map_pad(), doel))


def laad():
    try:
        with open(os.path.join(map_pad(), "config.json"), encoding="utf-8") as f:
            c = json.load(f)
    except (OSError, ValueError):
        c = {}
    return {"url": c.get("url", ""), "sleutel": c.get("sleutel", ""), "printer": c.get("printer", "")}


def bewaar(c):
    os.makedirs(map_pad(), exist_ok=True)
    with open(os.path.join(map_pad(), "config.json"), "w", encoding="utf-8") as f:
        json.dump({k: c.get(k, "") for k in ("url", "sleutel", "printer")}, f, indent=2)


def bewaar_teksten(tip, groet):
    """Schrijft tip en groet weg. Leeg = standaardtekst terug."""
    os.makedirs(map_pad(), exist_ok=True)
    for naam, tekst, std in (("tip.txt", tip, STANDAARD_TIP), ("groet.txt", groet, STANDAARD_GROET)):
        with open(os.path.join(map_pad(), naam), "w", encoding="utf-8") as f:
            f.write((tekst.strip() or std) + "\n")


def teksten():
    """tip.txt en groet.txt: bij het eerste gebruik aangemaakt met de standaardtekst, daarna kunt u ze in Kladblok aanpassen."""
    os.makedirs(map_pad(), exist_ok=True)
    uit = []
    for naam, std in (("tip.txt", STANDAARD_TIP), ("groet.txt", STANDAARD_GROET)):
        p = os.path.join(map_pad(), naam)
        if not os.path.exists(p):
            with open(p, "w", encoding="utf-8") as f:
                f.write(std + "\n")
        with open(p, encoding="utf-8-sig") as f:
            uit.append(f.read().strip("\r\n"))
    return uit[0], uit[1]
