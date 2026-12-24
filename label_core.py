"""Verbindt ophalen, tekenen en printen. De volgorde is steeds die van afhalen: tijdblok, daarna bestelnummer, daarna zaknummer."""
import os
import re
from datetime import datetime, timezone

import label_api
import label_config
import label_render
import label_send


def is_te_laat(o, data):
    """Te laat: het afhaalblok is begonnen (of voorbij) en de bestelling is niet ingepakt, zoals op het kijk- en klantscherm. Die klanten hebben hun bon/nummer al van huis: er wordt geen label voor afgedrukt.
    De site meldt dit zelf ('overdue'). Bij een oude site rekent het programma het uit met de tijd van de site; bij twijfel geldt: te laat."""
    if "overdue" in o:
        return bool(o["overdue"])
    try:
        nu = datetime.fromtimestamp(int(data["now"]) + int(data.get("tzoff", 0)), timezone.utc)
        dag = nu.strftime("%Y-%m-%d")
        if o["date"] < dag:
            return True
        if o["date"] > dag:
            return False
        m = re.search(r"(\d{1,2})[.:](\d{2})", str(o.get("slot", "")))
        start = int(m.group(1)) * 60 + int(m.group(2)) if m else 0
        return start <= nu.hour * 60 + nu.minute
    except Exception:
        return True


def te_laat_bestellingen(data, ids=None):
    """De bestellingen (alle, of alleen deze nummers) die te laat zijn en dus geen label krijgen."""
    return [o for o in data.get("orders", []) if (ids is None or o["id"] in ids) and is_te_laat(o, data)]


def paren(data, ids=None, ook_te_laat=False):
    """[(bestelling, label)] in de volgorde van de server (tijdblok, bestelnummer, zak). ids = alleen deze bestelnummers.
    Bestellingen die te laat zijn worden **altijd** overgeslagen (alleen voor een voorbeeld op het scherm met ook_te_laat=True)."""
    uit = []
    for o in data.get("orders", []):
        if ids is not None and o["id"] not in ids:
            continue
        if not ook_te_laat and is_te_laat(o, data):
            continue
        for lb in o.get("labels", []):
            uit.append((o, lb))
    return uit


def zoek_logo(data):
    """(logo, melding). Eerst het eigen logo.png in de programmamap, anders het logo dat de site opgeeft. melding is leeg als het gelukt is."""
    pad = label_config.lokaal_logo()
    if pad:
        logo = label_api.laad_logo_bestand(pad)
        if logo is not None:
            return logo, ""
        return None, "Het eigen logo (%s) kan niet gelezen worden." % pad
    url = (data or {}).get("logo") or ""
    if not url:
        return None, "Er is geen logo: de site geeft er geen op (LOGO_URL in config.php, een PNG of JPG) en er is geen eigen logo gekozen (Instellingen > Logo kiezen)."
    logo, reden = label_api.haal_logo(url, label_config.map_pad())
    if logo is None:
        return None, "Het logo van de site (%s) kan niet geladen worden: %s.\n\nU kunt zelf een logo kiezen bij Instellingen > Kies logo." % (url, reden)
    return logo, ""


def afbeeldingen(data, lijst, jaar=None):
    """Tekent alle labels in de lijst. Het logo, de tip en de groet komen van de site en uit de eigen tekstbestanden."""
    tip, groet = label_config.teksten()
    logo = zoek_logo(data)[0]
    merk = data.get("brand") or ""
    return [label_render.teken_label(o, lb, merk, logo, tip, groet, jaar) for o, lb in lijst]


def site_gegevens(cfg):
    """Haalt de bedrijfsnaam en het logo-adres van de site op (voor testlabels). Lege dict als dat niet lukt."""
    try:
        return label_api.haal(cfg.get("url", ""), cfg.get("sleutel", ""))
    except label_api.ApiFout:
        return {}


def testlabel(data=None):
    """Een voorbeeldlabel met hetzelfde logo en dezelfde bedrijfsnaam als de echte labels (data = antwoord van de site)."""
    tip, groet = label_config.teksten()
    logo = zoek_logo(data or {})[0]
    return [label_render.teken_label(label_render.voorbeeld_order(), label_render.voorbeeld_label(), (data or {}).get("brand") or "Arnolds Fun & Foods", logo, tip, groet)]


def meervoud(n, een, meer):
    return "%d %s" % (n, een if n == 1 else meer)


def tekst_dag(d):
    return "%s (%s, %s)" % (label_render.dag_tekst(d["date"]), meervoud(d["orders"], "bestelling", "bestellingen"), meervoud(d["labels"], "label", "labels"))


def bewaar_png(ims, lijst, map_naam):
    os.makedirs(map_naam, exist_ok=True)
    pad = []
    for i, ((o, lb), im) in enumerate(zip(lijst, ims), 1):
        p = os.path.join(map_naam, "%03d-bestelling-%s-zak-%s.png" % (i, o["id"], lb["n"]))
        im.save(p)
        pad.append(p)
    return pad


def print_lijst(printer, ims, voortgang=None):
    label_send.stuur(printer, ims, voortgang)
