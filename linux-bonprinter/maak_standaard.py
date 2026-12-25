"""Maakt bonstandaard.py (in linux-bonprinter/ en windows-bonprinter/) uit templates/bon/bon-kraam.svg, bon-sticker.svg en bon-label.svg.

Draai dit na elke wijziging aan die drie bestanden als de printers de nieuwe versie ook als ingebouwde standaard moeten hebben:
    python3 linux-bonprinter/maak_standaard.py
Een test controleert dat bonstandaard.py hetzelfde is als de bestanden op de site.
"""
import os

HIER = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HIER)
NAMEN = [("kraam", "bon-kraam.svg"), ("sticker", "bon-sticker.svg"), ("label", "bon-label.svg")]

KOP = '''"""De ingebouwde bon- en labelontwerpen (SVG): die gebruikt de printer zolang de bestelsite er geen eigen ontwerp voor heeft.

Dit bestand wordt gemaakt door maak_standaard.py uit templates/bon/bon-*.svg. Niet met de hand aanpassen:
pas de SVG-bestanden aan (zie docs/bonnen-svg.md) en draai maak_standaard.py opnieuw.

Copyright (C) Arnolds Fun & Foods. Licentie: AGPL-3.0.
"""
STANDAARD = {
'''


def bouw():
    uit = KOP
    for naam, bestand in NAMEN:
        with open(os.path.join(REPO, "templates", "bon", bestand), encoding="utf-8", newline="") as f:
            svg = f.read()
        assert "'''" not in svg and "\\" not in svg, "%s bevat tekens die hier niet kunnen" % bestand
        uit += '    "%s": {"svg": r\'\'\'%s\'\'\'},\n' % (naam, svg)
    return uit + "}\n"


if __name__ == "__main__":
    tekst = bouw()
    for map_ in ("linux-bonprinter", "windows-bonprinter"):
        with open(os.path.join(REPO, map_, "bonstandaard.py"), "w", encoding="utf-8", newline="") as f:
            f.write(tekst)
    print("bonstandaard.py gemaakt voor linux-bonprinter en windows-bonprinter")
