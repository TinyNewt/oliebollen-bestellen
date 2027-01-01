#!/usr/bin/env python3
"""Maakt het pictogram van het Windows-programma: hetzelfde als het icoon van de website.

Gebruik (gebeurt automatisch bij het bouwen op GitHub):
  python tools/maak_icoon.py --site https://besteloliebol.nl

Het adres van het icoon komt uit <site>/api/config (brand.icon, dat is ICON_URL uit config.php).
Lukt dat niet, dan wordt een eenvoudig vervangend icoon gemaakt en meldt het programma dat (exit-code 0, de bouw gaat door).
Met --badge bon (bonprinter) of --badge toeter (omroep) komt er een ronde badge rechtsonder op het logo, zodat de programma's uit elkaar te houden zijn.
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
    f = next((ImageFont.truetype(p, 330) for p in kandidaten if os.path.exists(p)), ImageFont.load_default())
    d.text((s / 2, s / 2), "AFF", font=f, fill=(255, 255, 255, 255), anchor="mm")
    return im.resize((256, 256), Image.LANCZOS)


ROOD = (168, 22, 27, 255)  # donkerrood van het logo en de site
WIT = (255, 255, 255, 255)


def _bon(d, c, r):
    """Bonnetje: rood papier met een zigzagrand onderaan en witte regels."""
    cx, cy = c
    b, h = r * 0.80, r * 1.16                       # breedte en hoogte van het papier
    x0, x1, y0, y1 = cx - b / 2, cx + b / 2, cy - h / 2, cy + h / 2 - r * 0.14
    tanden, pts = 5, [(x0, y0), (x1, y0), (x1, y1)]
    for i in range(tanden):                          # zigzag van rechts naar links
        xa = x1 - (x1 - x0) * (i + 0.5) / tanden
        xb = x1 - (x1 - x0) * (i + 1) / tanden
        pts += [(xa, y1 + r * 0.14), (xb, y1)]
    d.polygon(pts, fill=ROOD)
    lw = r * 0.085
    for i, f in enumerate((0.0, 0.0, 0.0, 0.0)):    # vier witte regels, de laatste korter
        y = y0 + h * (0.17 + 0.17 * i)
        xe = x1 - b * 0.16 - (b * 0.32 if i == 3 else 0)
        d.rounded_rectangle([x0 + b * 0.16, y, xe, y + lw], radius=lw / 2, fill=WIT)


def _toeter(d, c, r):
    """Toeter (megafoon): mondstuk, kegel, rand, handvat en twee geluidsgolven."""
    cx, cy = c
    x0 = cx - r * 0.78
    d.rounded_rectangle([x0, cy - r * 0.20, x0 + r * 0.34, cy + r * 0.20], radius=r * 0.06, fill=ROOD)            # mondstuk
    d.polygon([(x0 + r * 0.30, cy - r * 0.20), (cx + r * 0.22, cy - r * 0.62), (cx + r * 0.22, cy + r * 0.62), (x0 + r * 0.30, cy + r * 0.20)], fill=ROOD)  # kegel
    d.rounded_rectangle([cx + r * 0.16, cy - r * 0.70, cx + r * 0.34, cy + r * 0.70], radius=r * 0.07, fill=ROOD)  # rand
    d.polygon([(x0 + r * 0.42, cy + r * 0.13), (x0 + r * 0.74, cy + r * 0.40), (x0 + r * 0.74, cy + r * 0.86), (x0 + r * 0.46, cy + r * 0.86)], fill=ROOD)  # handvat
    for k, (rad, br) in enumerate(((0.42, 0.08), (0.70, 0.08))):                                                   # geluidsgolven
        bx = cx + r * 0.38
        d.arc([bx - r * rad, cy - r * rad, bx + r * rad, cy + r * rad], -42, 42, fill=ROOD, width=int(r * br))


def met_badge(im, soort):
    """Zet een ronde badge (wit met rode rand) rechtsonder op het logo: 'bon' (bonnetje) of 'toeter' (omroep)."""
    im = im.convert("RGBA").resize((256, 256), Image.LANCZOS)
    k = 8                                            # zoveel keer groter tekenen en daarna verkleinen: gladde randen
    D = int(256 * 0.58 * k)
    b = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    d = ImageDraw.Draw(b)
    d.ellipse([0, 0, D - 1, D - 1], fill=ROOD)                                       # rode rand
    rand = D * 0.065
    d.ellipse([rand, rand, D - 1 - rand, D - 1 - rand], fill=WIT)
    r = D / 2 * 0.72
    (_bon if soort == "bon" else _toeter)(d, (D / 2, D / 2), r)
    b = b.resize((int(D / k), int(D / k)), Image.LANCZOS)
    uit = im.copy()
    schaduw = Image.new("RGBA", uit.size, (0, 0, 0, 0))
    m = Image.new("RGBA", b.size, (0, 0, 0, 90)); m.putalpha(b.getchannel("A").point(lambda a: a * 90 // 255))
    pos = (256 - b.size[0] - 2, 256 - b.size[1] - 2)
    schaduw.paste(m, (pos[0] + 3, pos[1] + 4), m)
    uit = Image.alpha_composite(uit, schaduw)
    uit.alpha_composite(b, pos)
    return uit


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--site", default=os.environ.get("SITE_URL", ""), help="adres van de bestelsite, bijvoorbeeld https://besteloliebol.nl")
    p.add_argument("--bestand", help="gebruik dit afbeeldingsbestand in plaats van het icoon van de site")
    p.add_argument("--badge", choices=("bon", "toeter"), help="zet een bonnetje (bonprinter) of een toeter (omroep) rechtsonder op het icoon")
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
    if a.badge:
        im = met_badge(im, a.badge)
    im.save(os.path.join(MAP, "icoon.png"))
    im.save(os.path.join(MAP, "icoon.ico"), sizes=FORMATEN)
    print("icoon gemaakt uit:", bron)
    return 0


if __name__ == "__main__":
    sys.exit(main())
