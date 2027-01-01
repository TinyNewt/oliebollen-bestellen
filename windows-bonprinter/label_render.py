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

import bonlayout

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
    """QR-code als zwart-wit afbeelding met hele stippen per blokje (scherp, goed scanbaar). doel = de breedte van het vak in het sjabloon."""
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


_SJ = None


def sjablonen():
    """De sjablonen van de bestelsite (lokaal bewaard in de instellingenmap), met de ingebouwde standaard als terugval."""
    global _SJ
    if _SJ is None:
        import label_config
        _SJ = bonlayout.Sjablonen(os.path.join(label_config.map_pad(), "layout.json"), bonlayout.STANDAARD)
    return _SJ


def label_data(order, label, brand, tip, groet, jaar=None):
    """De waarden voor de plaatshouders in sjabloon bon-label."""
    jaar = jaar or nieuw_jaar()
    banner, tekst = "", []
    for r in str(tip or "").split("\n"):
        if r.strip().startswith(">"):
            banner = r.strip()[1:].strip()
        else:
            tekst.append(r)
    gr = [r for r in str(groet or "").replace("{jaar}", str(jaar)).replace("{bedrijf}", brand or "").split("\n") if r.strip()][:3]
    op = []
    nt = str(order.get("note") or "").strip()
    if nt:
        op.append(nt[:600])
    op += ["- " + w for w in order.get("wishes") or []]
    zak = "%d/%d" % (label["n"], label["of"]) if label.get("of", 1) > 1 else ""
    d = {"bedrijf": brand or "", "id": order["id"], "dag": dag_tekst(order["date"]), "tijd": tijd_tekst(order["slot"]), "naam": str(order.get("name") or ""),
         "qr": label["qr"], "zak": zak, "zakken": bool(zak), "betaald": bool(order.get("paid", 1)), "opmerking": "\n".join(op),
         "tip": "\n".join(tekst).strip(), "tip_banner": banner, "tip_aanwezig": bool(str(tip or "").strip()), "items": volledige_bestelling(order, label)}
    for i in range(3):
        d["groet%d" % (i + 1)] = gr[i] if i < len(gr) else ""
    return d


def teken_label(order, label, brand="", logo=None, tip=STANDAARD_TIP, groet=STANDAARD_GROET, jaar=None, sj=None):
    """order: dict van de server (id, name, date, slot, paid, note, wishes); label: {n, of, items, qr}. Geeft een L-afbeelding van BREEDTE breed. De layout staat in sjabloon bon-label."""
    d = label_data(order, label, brand, tip, groet, jaar)
    d["logo"] = logo is not None
    return bonlayout.teken((sj or sjablonen()).kies("label"), d, lettertype, logo, qr_afbeelding)


def voorbeeld_order():
    return {"id": 17, "name": "Jane Doe", "date": "%d-12-31" % _date.today().year, "slot": "20:00 - 20:30", "paid": 1,
            "note": "Graag niet te donker gebakken, bedankt!", "wishes": ["Oliebol: 6 per zakje"],
            "labels": [{"n": 1, "of": 3, "qr": "https://voorbeeld.nl/zak?code=0123456789abcdef01234567&nr=1&van=3", "items": [{"name": "Oliebol", "qty": 12}, {"name": "Krenten/rozijnenbol", "qty": 12}, {"name": "Appelbeignet", "qty": 5}]},
                       {"n": 2, "of": 3, "qr": "https://voorbeeld.nl/zak?code=0123456789abcdef01234567&nr=2&van=3", "items": [{"name": "Oliebol", "qty": 12}, {"name": "Appelbeignet", "qty": 3}]},
                       {"n": 3, "of": 3, "qr": "https://voorbeeld.nl/zak?code=0123456789abcdef01234567&nr=3&van=3", "items": [{"name": "Oliebol", "qty": 6}]}]}


def voorbeeld_label():
    return {"n": 1, "of": 3, "qr": "https://voorbeeld.nl/zak?code=0123456789abcdef01234567&nr=1&van=3",
            "items": [{"name": "Oliebol", "qty": 12}, {"name": "Krenten/rozijnenbol", "qty": 12}, {"name": "Appelbeignet", "qty": 5}]}
