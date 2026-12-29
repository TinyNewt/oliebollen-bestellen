"""Instellingen en eigen teksten van het programma (in uw gebruikersmap, niet naast het programma)."""
import json
import os
import shutil
import sys

from label_render import STANDAARD_GROET, STANDAARD_TIP


def map_pad():
    """Instellingenmap. Het programma heette eerder labelprinter: een oude map wordt bij het eerste gebruik overgenomen."""
    if sys.platform.startswith("win"):
        basis = os.environ.get("APPDATA") or os.path.expanduser("~")
        nieuw, oud = os.path.join(basis, "Oliebollen Bonprinter"), os.path.join(basis, "Oliebollen Labelprinter")
    else:
        basis = os.path.join(os.path.expanduser("~"), ".config")
        nieuw, oud = os.path.join(basis, "oliebollen-bonprinter"), os.path.join(basis, "oliebollen-labelprinter")
    if not os.path.isdir(nieuw) and os.path.isdir(oud):
        try:
            os.rename(oud, nieuw)
        except OSError:
            try:
                shutil.copytree(oud, nieuw)
            except (OSError, shutil.Error):
                return oud
    return nieuw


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
    ind = c.get("kraam_indeling", "beide")
    return {"url": c.get("url", ""), "sleutel": c.get("sleutel", ""), "printer": c.get("printer", ""), "bon_naam": str(c.get("bon_naam", "")).strip()[:30],
            "kraam_auto": bool(c.get("kraam_auto", False)), "kraam_indeling": ind if ind in ("beide", "bon", "sticker") else "beide",
            "kraam_kopieen": max(1, min(5, int(c.get("kraam_kopieen") or 1))),
            "druk_modus": "een" if c.get("druk_modus") == "een" else "samen"}


def bewaar(c):
    os.makedirs(map_pad(), exist_ok=True)
    with open(os.path.join(map_pad(), "config.json"), "w", encoding="utf-8") as f:
        json.dump({k: c.get(k, v) for k, v in (("url", ""), ("sleutel", ""), ("printer", ""), ("bon_naam", ""), ("kraam_auto", False), ("kraam_indeling", "beide"), ("kraam_kopieen", 1), ("druk_modus", "samen"))}, f, indent=2)


def voettekst():
    """Voettekst onderaan de kraambon (voet.txt); bij het eerste gebruik aangemaakt."""
    from kraam_bon import STANDAARD_VOET
    p = os.path.join(map_pad(), "voet.txt")
    if not os.path.exists(p):
        os.makedirs(map_pad(), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(STANDAARD_VOET + "\n")
    with open(p, encoding="utf-8-sig") as f:
        return f.read().strip() or STANDAARD_VOET


def bewaar_voettekst(tekst):
    from kraam_bon import STANDAARD_VOET
    os.makedirs(map_pad(), exist_ok=True)
    with open(os.path.join(map_pad(), "voet.txt"), "w", encoding="utf-8") as f:
        f.write((tekst.strip() or STANDAARD_VOET) + "\n")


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
