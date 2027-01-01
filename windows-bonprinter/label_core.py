"""Verbindt ophalen, tekenen en printen. De volgorde is steeds die van afhalen: tijdblok, daarna bestelnummer, daarna zaknummer."""
import os

import bonlayout
import label_api
import label_config
import label_render
import label_send


def paren(data, ids=None, slot=None):
    """[(bestelling, label)] in de volgorde van de server (tijdblok, bestelnummer, zak). ids = alleen deze bestelnummers, slot = alleen dit tijdblok.
    Bestellingen die al zijn meegegeven (afgehandeld) worden nooit meer afgedrukt."""
    uit = []
    for o in data.get("orders", []):
        if o.get("done"):
            continue
        if ids is not None and o["id"] not in ids:
            continue
        if slot is not None and o.get("slot") != slot:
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
    tip, groet = data.get("tip") or tip, data.get("groet") or groet  # de teksten uit het beheer gelden voor alle printers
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
    tip, groet = (data or {}).get("tip") or tip, (data or {}).get("groet") or groet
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


def sjabloon_test(naam, sj):
    """Tekent een voorbeeld met een nieuw sjabloon: een fout erin merken we nu, niet pas bij de eerste klant."""
    import kraam_bon
    kies = bonlayout.Sjablonen("", {naam: sj})
    if naam == "label":
        label_render.teken_label(label_render.voorbeeld_order(), label_render.voorbeeld_label(), "Voorbeeld", None, sj=kies)
    elif naam == "kraam":
        kraam_bon.teken_bon(kraam_bon.voorbeeld(), "Voorbeeld", "voet", kies)
    elif naam == "sticker":
        kraam_bon.teken_sticker(kraam_bon.voorbeeld(), None, kies)


def ververs_sjablonen(basis, sleutel, antwoord):
    """Heeft de bestelsite een andere layout dan wij gebruiken, dan halen we die op en gebruiken die vanaf nu (ook na een herstart)."""
    sj = label_render.sjablonen()
    if not sj.nodig(antwoord.get("lh")):
        return
    lay = label_api.aanroep(basis, sleutel, "bon/layout")
    sj.zet(lay.get("hash"), lay.get("sjablonen"), sjabloon_test)


label_api.LH_HOOK = ververs_sjablonen
