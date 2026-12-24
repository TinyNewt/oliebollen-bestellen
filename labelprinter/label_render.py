"""Tekent een label per overzak (62 mm breed, variabele lengte) in de layout van Arnolds Fun & Foods.

Van boven naar beneden: logo, bestelnummer met dag, tijdblok en naam naast de QR-code, kader met de pakbon
(en rechtsonder het zaknummer, bijvoorbeeld 1/3), een kader Opmerking (alleen als de klant iets heeft ingevuld),
een tip, en een groet met het jaar. Het label is zo lang als de inhoud nodig heeft.

Copyright (C) Arnolds Fun & Foods. Licentie: AGPL-3.0.
"""
import os
import sys
from datetime import date as _date

import segno
from PIL import Image, ImageDraw, ImageFont

BREEDTE = 696  # afdrukbare breedte van een 62 mm etiket (DK-22205) in stippen (300 dpi)
RAND = 16
MAX_HOOGTE = 11000  # de QL-570 print maximaal ongeveer 1 meter

DAGEN = ["ma", "di", "wo", "do", "vr", "za", "zo"]
MAANDEN = ["jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec"]

STANDAARD_TIP = (
    "U kunt de oliebollen en krentenbollen opwarmen in een voorverwarmde heteluchtoven op 160 graden "
    "gedurende 5 tot 8 minuten. In een airfryer op 160 graden zijn ze na 3 tot 4 minuten klaar en in een "
    "gewone oven op 180 graden duurt het 5 tot 8 minuten.\n"
    ">Bij voorkeur niet in de magnetron"
)
STANDAARD_GROET = "Gelukkig\n{jaar}\n{bedrijf}"


def pad_bij_programma(*delen):
    """Bestand naast het programma, ook als alles in een .exe zit (PyInstaller)."""
    basis = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(basis, *delen)


_FONTS = {
    "serif": "DejaVuSerif-Bold.ttf",
    "smal": "DejaVuSerifCondensed-Bold.ttf",
    "sans": "DejaVuSans.ttf",
    "sansvet": "DejaVuSans-Bold.ttf",
}
_cache = {}


def lettertype(soort, grootte):
    sleutel = (soort, grootte)
    if sleutel not in _cache:
        try:
            _cache[sleutel] = ImageFont.truetype(pad_bij_programma("fonts", _FONTS[soort]), grootte)
        except OSError:
            _cache[sleutel] = ImageFont.load_default(grootte)
    return _cache[sleutel]


def breedte(d, tekst, f):
    return d.textlength(tekst, font=f)


def hoogte_van(f):
    a, b = f.getmetrics()
    return a + b


def omwikkel(d, tekst, f, max_b):
    """Tekst in regels verdelen die in max_b stippen passen. Harde regeleinden blijven staan, te lange woorden worden afgebroken."""
    uit = []
    for stuk in str(tekst).split("\n"):
        huidig = ""
        for w in stuk.split():
            while breedte(d, w, f) > max_b and len(w) > 1:  # een woord dat nooit past: afbreken
                n = len(w)
                while n > 1 and breedte(d, w[:n], f) > max_b:
                    n -= 1
                if huidig:
                    uit.append(huidig)
                    huidig = ""
                uit.append(w[:n])
                w = w[n:]
            proef = (huidig + " " + w).strip()
            if breedte(d, proef, f) <= max_b or not huidig:
                huidig = proef
            else:
                uit.append(huidig)
                huidig = w
        uit.append(huidig)
    return uit or [""]


def pas(d, tekst, soort, groot, klein, max_b):
    """Grootste lettertype tussen groot en klein waarbij de tekst op een regel past (anders het kleinste)."""
    g = groot
    while g > klein:
        f = lettertype(soort, g)
        if breedte(d, tekst, f) <= max_b:
            return f
        g -= 2
    return lettertype(soort, klein)


def dag_tekst(datum):
    try:
        y, m, dd = [int(x) for x in str(datum).split("-")]
        return "%s %d %s" % (DAGEN[_date(y, m, dd).weekday()], dd, MAANDEN[m - 1])
    except (ValueError, IndexError):
        return str(datum)


def tijd_tekst(slot):
    s = str(slot).replace(".", ":").strip()
    if s.lower().endswith(" uur"):
        s = s[:-4].strip()
    return s.replace(" - ", " - ")


def nieuw_jaar(vandaag=None):
    """Het jaar voor de groet: vanaf november het volgende jaar (net als het klantscherm)."""
    t = vandaag or _date.today()
    return t.year + (1 if t.month >= 11 else 0)


def qr_afbeelding(tekst, doel=250):
    """QR-code als zwart-wit afbeelding met hele stippen per blokje (scherp, goed scanbaar)."""
    q = segno.make(tekst, error="m", boost_error=False)
    matrix = list(q.matrix)
    n = len(matrix)
    s = max(4, doel // n)
    im = Image.new("L", (n * s, n * s), 255)
    px = ImageDraw.Draw(im)
    for r, rij in enumerate(matrix):
        for c, v in enumerate(rij):
            if v:
                px.rectangle([c * s, r * s, c * s + s - 1, r * s + s - 1], fill=0)
    return im


def _streeplijn(d, p0, p1, streep=9, gat=7, breed=4):
    (x0, y0), (x1, y1) = p0, p1
    if y0 == y1:
        x = x0
        while x < x1:
            d.line([(x, y0), (min(x + streep, x1), y0)], fill=0, width=breed)
            x += streep + gat
    else:
        y = y0
        while y < y1:
            d.line([(x0, y), (x0, min(y + streep, y1))], fill=0, width=breed)
            y += streep + gat


def _vergrootglas(d, x, y):
    d.ellipse([x - 22, y - 22, x + 22, y + 22], fill=0)
    d.arc([x - 13, y - 13, x + 13, y + 13], 200, 280, fill=255, width=4)
    d.line([(x - 18, y + 18), (x - 40, y + 46)], fill=0, width=11)


def _pen(d, x, y):
    d.polygon([(x, y + 34), (x + 8, y + 40), (x + 40, y + 6), (x + 32, y)], fill=0)
    d.polygon([(x, y + 34), (x + 8, y + 40), (x - 4, y + 46)], fill=0)


def volledige_bestelling(order, label):
    """Op elk label staat de hele bestelling (alle overzakken bij elkaar), niet alleen wat in deze zak zit. Het zaknummer (1/3) blijft staan."""
    labels = order.get("labels") or []
    if len(labels) <= 1:
        return label["items"]
    totaal = {}
    for lb in labels:
        for it in lb["items"]:
            totaal[it["name"]] = totaal.get(it["name"], 0) + it["qty"]
    return [{"name": n, "qty": q} for n, q in totaal.items()]


def teken_label(order, label, brand="", logo=None, tip=STANDAARD_TIP, groet=STANDAARD_GROET, jaar=None):
    """order: dict van de server (id, name, date, slot, paid, note, wishes); label: {n, of, items, qr}. Geeft een L-afbeelding van BREEDTE breed."""
    b = BREEDTE
    im = Image.new("L", (b, 6000), 255)
    d = ImageDraw.Draw(im)
    y = 14

    # logo (of de bedrijfsnaam als er geen logo is)
    if logo is not None:
        lw, lh = logo.size
        sc = min((b - 2 * RAND) / lw, 330 / lh)
        lg = logo.convert("L").resize((max(1, int(lw * sc)), max(1, int(lh * sc))), Image.LANCZOS)
        im.paste(lg, ((b - lg.size[0]) // 2, y))
        y += lg.size[1] + 12
    elif brand:
        f = pas(d, brand, "serif", 64, 36, b - 2 * RAND)
        d.text(((b - breedte(d, brand, f)) / 2, y), brand, font=f, fill=0)
        y += hoogte_van(f) + 12

    # nummer, dag, tijd en naam links; QR rechts
    qr = qr_afbeelding(label["qr"])
    qx = b - RAND - qr.size[0]
    links = qx - RAND - 14
    yy = y
    f = lettertype("serif", 54)
    d.text((RAND, yy), "Bestelling", font=f, fill=0)
    yy += hoogte_van(f) - 2
    nr = "#%s" % order["id"]
    f = pas(d, nr, "serif", 112, 60, links)
    d.text((RAND, yy), nr, font=f, fill=0)
    yy += hoogte_van(f) + 2
    for tekst, groot in ((dag_tekst(order["date"]), 50), (tijd_tekst(order["slot"]), 50)):
        f = pas(d, tekst, "serif", groot, 30, links)
        d.text((RAND, yy), tekst, font=f, fill=0)
        yy += hoogte_van(f)
    naam = str(order.get("name") or "")
    f = pas(d, naam, "serif", 48, 36, links)
    for r in omwikkel(d, naam, f, links)[:2]:
        d.text((RAND, yy), r, font=f, fill=0)
        yy += hoogte_van(f)
    im.paste(qr, (qx, y + 4))
    y = max(yy, y + 4 + qr.size[1]) + 22

    # kader met de pakbon
    x0, x1, pad = RAND, b - RAND, 16
    top = y
    y += pad
    for it in volledige_bestelling(order, label):
        tekst = "%d x %s" % (it["qty"], it["name"])
        f = pas(d, tekst, "smal", 54, 42, x1 - x0 - 2 * pad)
        for r in omwikkel(d, tekst, f, x1 - x0 - 2 * pad):
            d.text((x0 + pad, y), r, font=f, fill=0)
            y += hoogte_van(f) - 2
        y += 4
    zak = "%d/%d" % (label["n"], label["of"]) if label.get("of", 1) > 1 else ""
    y += 4
    fold = 54
    if zak:  # zaknummer op een eigen regel onder de producten, links van de omgevouwen hoek
        fz = lettertype("sansvet", 38)
        d.text((x1 - fold - 14 - breedte(d, zak, fz), y), zak, font=fz, fill=0)
        y += hoogte_van(fz) + 2
    bodem = y + pad - 4
    d.rectangle([x0, top, x1, bodem], outline=0, width=7)
    d.polygon([(x1 - fold, bodem), (x1, bodem), (x1, bodem - fold)], fill=255)  # omgevouwen hoek rechtsonder
    d.line([(x1 - fold, bodem), (x1 - fold, bodem - fold + 18), (x1, bodem - fold)], fill=0, width=5)
    d.line([(x1 - fold, bodem), (x1, bodem - fold)], fill=0, width=5)
    _vergrootglas(d, x1 - 26, top + 2)
    y = bodem + 22

    # betaalstatus: alleen als er nog afgerekend moet worden
    if not order.get("paid", 1):
        f = lettertype("sansvet", 54)
        t = "NOG AFREKENEN"
        h = hoogte_van(f) + 22
        d.rounded_rectangle([x0, y, x1, y + h], radius=18, fill=0)
        d.text(((b - breedte(d, t, f)) / 2, y + 11), t, font=f, fill=255)
        y += h + 22

    # opmerking van de klant en wensen per zakje
    regels = []
    nt = str(order.get("note") or "").strip()
    if nt:
        regels.append(nt[:600])
    regels += ["- " + w for w in order.get("wishes") or []]
    if regels:
        top = y
        y += pad - 4
        f = lettertype("sansvet", 34)
        d.text((x0 + pad, y), "OPMERKING", font=f, fill=0)
        y += hoogte_van(f) + 4
        f = lettertype("smal", 42)
        for blok in regels:
            for r in omwikkel(d, blok, f, x1 - x0 - 2 * pad):
                d.text((x0 + pad, y), r, font=f, fill=0)
                y += hoogte_van(f) - 2
            y += 4
        y += pad - 4
        d.rounded_rectangle([x0, top, x1, y], radius=10, outline=0, width=5)
        y += 24

    # tip met (stippel)kader; een regel die met > begint komt in een eigen kadertje
    if str(tip or "").strip():
        top = y
        y += pad - 4
        f = lettertype("serif", 58)
        d.text((x0 + pad, y), "TIP!", font=f, fill=0)
        y += hoogte_van(f) - 4
        banner = ""
        tekst = []
        for r in str(tip).split("\n"):
            if r.strip().startswith(">"):
                banner = r.strip()[1:].strip()
            else:
                tekst.append(r)
        f = lettertype("smal", 33)
        for r in omwikkel(d, "\n".join(tekst).strip(), f, x1 - x0 - 2 * pad):
            d.text((x0 + pad, y), r, font=f, fill=0)
            y += hoogte_van(f) - 3
        y += 8
        if banner:
            f = lettertype("serif", 36)
            rb = omwikkel(d, banner, f, x1 - x0 - 2 * pad - 110)
            h = len(rb) * (hoogte_van(f) - 2) + 20
            d.rectangle([x0 + pad, y, x1 - pad, y + h], outline=0, width=5)
            _pen(d, x0 + pad + 18, y + h // 2 - 22)
            ty = y + 10
            for r in rb:
                d.text((x0 + pad + 76 + (x1 - x0 - 2 * pad - 76 - breedte(d, r, f)) / 2, ty), r, font=f, fill=0)
                ty += hoogte_van(f) - 2
            y += h
        y += pad
        _streeplijn(d, (x0, top), (x1, top))
        _streeplijn(d, (x0, y), (x1, y))
        _streeplijn(d, (x0, top), (x0, y))
        _streeplijn(d, (x1, top), (x1, y))
        y += 26

    # groet in een dubbel kader: regel 1 klein, regel 2 groot (het jaar), regel 3 de bedrijfsnaam in kapitalen
    gr = [r for r in str(groet or "").replace("{jaar}", str(jaar or nieuw_jaar())).replace("{bedrijf}", brand or "").split("\n")]
    gr = [r for r in gr if r.strip()]
    if gr:
        top = y
        y += 18
        spec = [("sans", 74, 40), ("sansvet", 140, 70), ("sansvet", 26, 18)]
        for k, r in enumerate(gr[:3]):
            soort, groot, klein = spec[k]
            if k == 2:
                r = " ".join(r.upper())  # kapitalen met ruimte tussen de letters
                r = r.replace("   ", "  ")
            f = pas(d, r, soort, groot, klein, x1 - x0 - 60)
            d.text(((b - breedte(d, r, f)) / 2, y), r, font=f, fill=0)
            y += hoogte_van(f) - (6 if k < 2 else 0)
            if k == 1 and len(gr) > 2:  # streep met een rondje in het midden
                d.line([(x0 + 60, y + 8), (b / 2 - 22, y + 8)], fill=0, width=3)
                d.line([(b / 2 + 22, y + 8), (x1 - 60, y + 8)], fill=0, width=3)
                d.ellipse([b / 2 - 14, y - 6, b / 2 + 14, y + 22], outline=0, width=4)
                y += 34
        y += 18
        d.rounded_rectangle([x0, top, x1, y], radius=26, outline=0, width=7)
        d.rounded_rectangle([x0 + 11, top + 11, x1 - 11, y - 11], radius=18, outline=0, width=2)
        y += 16

    return im.crop((0, 0, b, min(y + 4, MAX_HOOGTE)))


def voorbeeld_order():
    return {"id": 17, "name": "Jane Doe", "date": "%d-12-31" % _date.today().year, "slot": "20:00 - 20:30", "paid": 1,
            "note": "Graag niet te donker gebakken, bedankt!", "wishes": ["Oliebol: 6 per zakje"],
            "labels": [{"n": 1, "of": 3, "qr": "https://voorbeeld.nl/?o=0123456789abcdef01234567&b=1&z=1&n=3", "items": [{"name": "Oliebol", "qty": 12}, {"name": "Krenten/rozijnenbol", "qty": 12}, {"name": "Appelbeignet", "qty": 5}]},
                       {"n": 2, "of": 3, "qr": "https://voorbeeld.nl/?o=0123456789abcdef01234567&b=1&z=2&n=3", "items": [{"name": "Oliebol", "qty": 12}, {"name": "Appelbeignet", "qty": 3}]},
                       {"n": 3, "of": 3, "qr": "https://voorbeeld.nl/?o=0123456789abcdef01234567&b=1&z=3&n=3", "items": [{"name": "Oliebol", "qty": 6}]}]}


def voorbeeld_label():
    return {"n": 1, "of": 3, "qr": "https://voorbeeld.nl/?o=0123456789abcdef01234567&b=1&z=1&n=3",
            "items": [{"name": "Oliebol", "qty": 12}, {"name": "Krenten/rozijnenbol", "qty": 12}, {"name": "Appelbeignet", "qty": 5}]}
