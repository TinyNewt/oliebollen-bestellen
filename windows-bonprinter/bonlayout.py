"""Kiest en tekent de layouts van bonnen, stickers en labels: SVG-ontwerpen (zie bonsvg.py en docs/bonnen-svg.md).

De ontwerpen staan op de bestelsite (templates/bon/bon-kraam.svg, bon-sticker.svg en bon-label.svg). De printers halen ze op,
bewaren ze lokaal en gebruiken ze zodra ze gewijzigd zijn. Zonder (geldig) ontwerp van de site gebruiken ze de ingebouwde
standaard (bonstandaard.py, hetzelfde als de bestanden op de site).

Dit bestand staat identiek in linux-bonprinter/ en windows-bonprinter/ (een test controleert dat). Pas het dus op beide plekken aan.

Copyright (C) Arnolds Fun & Foods. Licentie: AGPL-3.0.
"""
import hashlib
import json
import os

import bonsvg
from bonstandaard import STANDAARD  # noqa: F401  (de ingebouwde ontwerpen: {"kraam": {"svg": "..."}, ...})


def teken(sjabloon, data, fonts, logo=None, qr=None):
    """Tekent een ontwerp ({"svg": "<svg ...>"}). data: dict met de waarden voor {plaatshouders} en voorwaarden (als/als_niet), plus "items" [{name, qty}].
    fonts(soort, grootte) geeft een PIL-lettertype; logo is een PIL-afbeelding of None; qr(tekst) geeft een PIL-afbeelding.
    Geeft een afbeelding (modus L) terug die precies zo breed is als het ontwerp (696 stippen)."""
    return bonsvg.teken(sjabloon["svg"], data, fonts, logo, qr)


def controleer(sj):
    """True als dit er als een bruikbaar ontwerp uitziet: {"svg": "<svg ...>"}."""
    return isinstance(sj, dict) and bonsvg.controleer(sj.get("svg"))


def hash_van(sjablonen):
    return hashlib.sha1(json.dumps(sjablonen, sort_keys=True).encode("utf-8")).hexdigest()[:12]


class Sjablonen:
    """De ontwerpen die de printer gebruikt: eerst die van de bestelsite (lokaal bewaard), anders de ingebouwde standaard."""

    def __init__(self, pad, standaard):
        self.pad, self.standaard = pad, standaard
        self.site, self.hash, self.fout = {}, "", ""
        try:
            with open(pad, encoding="utf-8") as f:
                j = json.load(f)
            self.site, self.hash = {k: v for k, v in j.get("sjablonen", {}).items() if controleer(v)}, str(j.get("hash", ""))
        except (OSError, ValueError, AttributeError):
            pass

    def nodig(self, hash_van_site):
        """Moet er een nieuwe versie opgehaald worden? (de site stuurt bij elke ronde de hash mee)"""
        return bool(hash_van_site) and str(hash_van_site) != self.hash

    def zet(self, hash_van_site, sjablonen, test=None):
        """Bewaart de ontwerpen van de site (alleen geldige; test(naam, sjabloon) mag een fout geven: dan blijft de oude staan). Geeft de foutmelding of ''."""
        goed, fout = {}, ""
        for naam, sj in (sjablonen or {}).items():
            try:
                if not controleer(sj):
                    raise ValueError("geen geldig ontwerp")
                if test:
                    test(naam, sj)
                goed[naam] = sj
            except Exception as e:
                fout = "sjabloon %s: %s" % (naam, str(e)[:60])
        self.site, self.hash, self.fout = goed, str(hash_van_site), fout
        try:
            os.makedirs(os.path.dirname(self.pad) or ".", exist_ok=True)
            with open(self.pad, "w", encoding="utf-8") as f:
                json.dump({"hash": self.hash, "sjablonen": goed}, f)
        except OSError:
            pass
        return fout

    def kies(self, naam):
        return self.site.get(naam) or self.standaard[naam]
