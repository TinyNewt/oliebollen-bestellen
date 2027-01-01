"""Instellingen van het programma (in uw gebruikersmap, niet naast het programma). Logo en teksten komen van de bestelsite (beheer)."""
import json
import os
import shutil
import sys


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
