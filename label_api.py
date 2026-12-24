"""Praat met de bestelsite: lijst met dagen en de labels per overzak ophalen, en het logo.

Copyright (C) Arnolds Fun & Foods. Licentie: AGPL-3.0.
"""
import io
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image, ImageOps


class ApiFout(Exception):
    """Een melding die zo aan de gebruiker getoond kan worden."""


def aanroep(basis, sleutel, pad, query=None, data=None):
    """Roept basis/api/<pad> aan met de sleutel in de header (GET, of POST met JSON als data is meegegeven). Geeft de JSON terug."""
    basis = (basis or "").strip().rstrip("/")
    if not basis.startswith("http"):
        raise ApiFout("Vul bij Instellingen het adres van de bestelsite in, bijvoorbeeld https://besteloliebol.nl")
    if len((sleutel or "").strip()) < 16:
        raise ApiFout("Vul bij Instellingen de sleutel in (PRINT_KEY uit config.php, minimaal 16 tekens).")
    url = basis + "/api/" + pad
    q = {k: v for k, v in (query or {}).items() if v not in (None, "")}
    if q:
        url += "?" + urllib.parse.urlencode(q)
    kop = {"X-Print-Key": sleutel.strip(), "User-Agent": "oliebollen-labelprinter/1.0"}
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        kop["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=kop)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 403:
            raise ApiFout("De site weigert de sleutel. Controleer of de sleutel gelijk is aan PRINT_KEY in config.php.")
        if e.code == 404:
            raise ApiFout("De site kent deze functie nog niet. Upload de nieuwste api.php naar de bestelsite.")
        raise ApiFout("De site antwoordt met een fout (%s)." % e.code)
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise ApiFout("Geen verbinding met de bestelsite: %s" % (getattr(e, "reason", None) or e))


def haal(basis, sleutel, pad="labels", **query):
    """GET basis/api/<pad> (standaard labels)."""
    return aanroep(basis, sleutel, pad, query)


def stuur(basis, sleutel, pad, data):
    """POST JSON naar basis/api/<pad>."""
    return aanroep(basis, sleutel, pad, None, data)


def zwart_wit(im):
    if im.mode in ("RGBA", "LA", "P"):  # doorzichtig wordt wit
        im = im.convert("RGBA")
        achter = Image.new("RGBA", im.size, (255, 255, 255, 255))
        im = Image.alpha_composite(achter, im)
    return ImageOps.autocontrast(im.convert("L"), cutoff=1).convert("1")  # rasteren: ook gekleurde logo's blijven leesbaar


def laad_logo_bestand(pad):
    try:
        im = Image.open(pad)
        im.load()
        return zwart_wit(im)
    except Exception:
        return None


def laad_logo(url, cache_map):
    """Haalt het logo op (een keer per dag, daarna uit de cache) en maakt er zwart-wit van. None als er geen bruikbaar logo is."""
    if not url:
        return None
    cache = os.path.join(cache_map, "logo.img")
    try:
        vers = os.path.exists(cache) and os.path.exists(cache + ".url") and open(cache + ".url").read() == url and time.time() - os.path.getmtime(cache) < 86400
        if not vers:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "oliebollen-labelprinter/1.0"})
                with urllib.request.urlopen(req, timeout=15) as r:
                    data = r.read(3_000_000)
                os.makedirs(cache_map, exist_ok=True)
                open(cache, "wb").write(data)
                open(cache + ".url", "w").write(url)
            except Exception:  # geen internet of logo weg: liever de oude cache dan geen logo
                pass
        raw = open(cache, "rb").read() if os.path.exists(cache) else b""
        if not raw or raw.lstrip()[:1] == b"<":  # leeg, of een SVG (kan niet geprint worden)
            return None
        im = Image.open(io.BytesIO(raw))
        im.load()
        return zwart_wit(im)
    except Exception:
        return None
