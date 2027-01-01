#!/usr/bin/env python3
"""Maakt het pictogram van het Windows-programma: hetzelfde als het icoon van de website.

Gebruik (gebeurt automatisch bij het bouwen op GitHub):
  python tools/maak_icoon.py --site https://besteloliebol.nl

Het adres van het icoon komt uit <site>/api/config (brand.icon, dat is ICON_URL uit config.php).
Lukt dat niet, dan wordt een eenvoudig vervangend icoon gemaakt en meldt het programma dat (exit-code 0, de bouw gaat door).
Resultaat: assets/icoon.ico (voor het .exe-bestand) en assets/icoon.png (voor het venster).
Copyright (C) Arnolds Fun & Foods. Licentie: AGPL-3.0.
"""
import argparse
import io
import json
import os
import sys
import urllib.request

from PIL import Image, ImageDraw, ImageFont

BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
MAP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
FORMATEN = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]


def haal(url):
    req = urllib.request.Request(url, headers={"User-Agent": BROWSER_UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read(5_000_000)


def vierkant(im, zijde=256):
    """Doorzichtige marge eromheen zodat het icoon vierkant is, dan op 256 x 256."""
    im = im.convert("RGBA")
    z = max(im.size)
    doek = Image.new("RGBA", (z, z), (0, 0, 0, 0))
    doek.paste(im, ((z - im.size[0]) // 2, (z - im.size[1]) // 2))
    return doek.resize((zijde, zijde), Image.LANCZOS)


def vervanger():
    """Eenvoudig icoon (donkerrode cirkel met AFF) voor als het icoon van de site niet op te halen is."""
    s = 1024
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([20, 20, s - 20, s - 20], fill=(168, 22, 27, 255))
    d.ellipse([90, 90, s - 90, s - 90], outline=(255, 255, 255, 255), width=24)
    kandidaten = [os.path.join(os.path.dirname(MAP), "fonts", "DejaVuSerif-Bold.ttf")]
    f = next((ImageFont.truetype(p, 330) for p in kandidaten if os.path.exists(p)), None) or ImageFont.load_default(330)
    d.text((s / 2, s / 2), "AFF", font=f, fill=(255, 255, 255, 255), anchor="mm")
    return im.resize((256, 256), Image.LANCZOS)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--site", default=os.environ.get("SITE_URL", ""), help="adres van de bestelsite, bijvoorbeeld https://besteloliebol.nl")
    p.add_argument("--bestand", help="gebruik dit afbeeldingsbestand in plaats van het icoon van de site")
    a = p.parse_args()
    os.makedirs(MAP, exist_ok=True)
    im, bron = None, ""
    try:
        if a.bestand:
            im, bron = Image.open(a.bestand), a.bestand
        elif a.site:
            cfg = json.loads(haal(a.site.rstrip("/") + "/api/config").decode("utf-8"))
            url = ((cfg.get("brand") or {}).get("icon")) or ""
            if not url:
                raise RuntimeError("de site geeft geen icoon op (ICON_URL in config.php is leeg)")
            im, bron = Image.open(io.BytesIO(haal(url))), url
        if im is not None:
            im.load()
            im = vierkant(im)
    except Exception as e:
        print("::warning::Icoon van de site niet op te halen (%s). Er wordt een vervangend icoon gebruikt." % e)
        im = None
    if im is None:
        im, bron = vervanger(), "vervangend icoon"
    im.save(os.path.join(MAP, "icoon.png"))
    im.save(os.path.join(MAP, "icoon.ico"), sizes=FORMATEN)
    print("icoon gemaakt uit:", bron)
    return 0


if __name__ == "__main__":
    sys.exit(main())
