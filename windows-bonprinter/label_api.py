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


LH_HOOK = None  # krijgt (basis, sleutel, antwoord) als de site een layout-hash meestuurt: label_core haalt dan zo nodig de nieuwe layout op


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
    kop = {"X-Print-Key": sleutel.strip(), "User-Agent": "oliebollen-bonprinter/1.0"}
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        kop["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=kop)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            antwoord = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 403:
            raise ApiFout("De site weigert de sleutel. Controleer of de sleutel gelijk is aan PRINT_KEY in config.php.")
        if e.code == 404:
            raise ApiFout("De site kent deze functie nog niet. Upload de nieuwste api.php naar de bestelsite.")
        raise ApiFout("De site antwoordt met een fout (%s)." % e.code)
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise ApiFout("Geen verbinding met de bestelsite: %s" % (getattr(e, "reason", None) or e))
    if LH_HOOK and isinstance(antwoord, dict) and antwoord.get("lh"):
        try:
            LH_HOOK(basis, sleutel, antwoord)
        except Exception:  # een layout die niet op te halen is mag het printen nooit blokkeren
            pass
    return antwoord


def haal(basis, sleutel, pad="labels", **query):
    """GET basis/api/<pad> (standaard labels)."""
    return aanroep(basis, sleutel, pad, query)


def stuur(basis, sleutel, pad, data):
    """POST JSON naar basis/api/<pad>."""
    return aanroep(basis, sleutel, pad, None, data)


def zwart_wit(im):
    """Maakt van het logo een zwart-wit afbeelding op een witte achtergrond. Een wit logo op een doorzichtige achtergrond (bedoeld voor een donkere kop) zou onzichtbaar worden: dat wordt zwart."""
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        alfa = im.getchannel("A")
        zichtbaar = [(p, a) for p, a in zip(im.convert("L").getdata(), alfa.getdata()) if a > 128]
        if zichtbaar and sum(p for p, _ in zichtbaar) / len(zichtbaar) > 215:  # (bijna) wit logo op doorzichtig
            zwart = Image.new("RGBA", im.size, (0, 0, 0, 255))
            im = ImageOps.invert(Image.alpha_composite(zwart, im).convert("L")).convert("RGBA")
        achter = Image.new("RGBA", im.size, (255, 255, 255, 255))
        im = Image.alpha_composite(achter, im)
    g = ImageOps.autocontrast(im.convert("L"), cutoff=1)
    kader = ImageOps.invert(g).point(lambda v: 255 if v > 40 else 0).getbbox()  # lege rand rond het logo weghalen: dan wordt het logo zo groot mogelijk
    if kader:
        m = 6
        g = g.crop((max(0, kader[0] - m), max(0, kader[1] - m), min(g.size[0], kader[2] + m), min(g.size[1], kader[3] + m)))
    return g.convert("1")  # rasteren: ook gekleurde logo's blijven leesbaar


def laad_logo_bestand(pad):
    try:
        im = Image.open(pad)
        im.load()
        return zwart_wit(im)
    except Exception:
        return None


BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def haal_logo(url, cache_map):
    """Haalt het logo op (hoogstens een keer per dag, daarna uit de cache) en maakt er zwart-wit van. Geeft (logo, reden): bij mislukken (None, uitleg waarom)."""
    if not url:
        return None, "er is geen logo-adres"
    cache = os.path.join(cache_map, "logo.img")
    fout = ""
    try:
        vers = os.path.exists(cache) and os.path.exists(cache + ".url") and open(cache + ".url").read() == url and time.time() - os.path.getmtime(cache) < 86400
        if vers and open(cache, "rb").read(64).lstrip()[:1] == b"<":
            vers = False  # een foutpagina uit een eerdere versie van dit programma: opnieuw proberen
    except OSError:
        vers = False
    if not vers:
        try:
            # als een browser vragen: veel websites (WordPress-beveiliging, Cloudflare) weigeren programma's die zich niet zo gedragen
            req = urllib.request.Request(url, headers={"User-Agent": BROWSER_UA, "Accept": "image/avif,image/webp,image/png,image/*;q=0.8,*/*;q=0.5", "Accept-Language": "nl-NL,nl;q=0.9,en;q=0.5"})
            with urllib.request.urlopen(req, timeout=15) as r:
                data = r.read(3_000_000)
            if data.lstrip()[:1] == b"<":
                fout = "de website gaf een webpagina of een SVG in plaats van een PNG of JPG"
            else:
                Image.open(io.BytesIO(data)).load()  # alleen bewaren als het echt een afbeelding is (anders blijft een foutpagina een dag in de cache)
                os.makedirs(cache_map, exist_ok=True)
                open(cache, "wb").write(data)
                open(cache + ".url", "w").write(url)
        except urllib.error.HTTPError as e:
            fout = "de website antwoordt met fout %s%s" % (e.code, " (de website weigert dit programma)" if e.code in (401, 403, 406, 429) else "")
        except urllib.error.URLError as e:
            fout = "geen verbinding met die website (%s)" % (getattr(e, "reason", None) or e)
        except Exception as e:
            fout = "het gedownloade bestand is geen bruikbare afbeelding (%s)" % (str(e)[:60] or e.__class__.__name__)
    try:
        raw = open(cache, "rb").read() if os.path.exists(cache) else b""
        if not raw:
            return None, fout or "het logo is leeg"
        if raw.lstrip()[:1] == b"<":
            return None, fout or "het logo is een SVG: dat kan niet geprint worden"
        im = Image.open(io.BytesIO(raw))
        im.load()
        return zwart_wit(im), ""  # ook als verversen mislukte: dan het logo uit de cache
    except Exception as e:
        return None, "het logo kan niet gelezen worden (%s)" % (str(e)[:60] or e.__class__.__name__)


def laad_logo(url, cache_map):
    return haal_logo(url, cache_map)[0]
