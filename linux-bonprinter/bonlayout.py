"""Layout-motor voor bonnen, stickers en etiketten: tekent een afbeelding uit een sjabloon (JSON).

De sjablonen staan op de bestelsite (templates/bon/bon-kraam.json, bon-sticker.json, bon-label.json). De printers halen ze op,
bewaren ze lokaal en gebruiken ze zodra ze gewijzigd zijn. Zonder (geldig) sjabloon van de site gebruiken ze de ingebouwde
standaard (STANDAARD hieronder, hetzelfde als de bestanden op de site).

Dit bestand staat identiek in linux-bonprinter/ en windows-bonprinter/ (een test controleert dat). Pas het dus op beide plekken aan.

Een sjabloon kan ook een SVG-ontwerp uit Inkscape zijn ({"svg": "..."}, zie bonsvg.py en docs/bonnen-svg.md). Een JSON-sjabloon is een JSON-object: {"breedte": 696, "rand": 28, "begin": 22, "eind": 24, "blokken": [ ... ]}
Elk blok is een object met "type" (standaard "tekst"). Blokken staan onder elkaar. Zie docs/bonnen-layout.md voor alle mogelijkheden.

Copyright (C) Arnolds Fun & Foods. Licentie: AGPL-3.0.
"""
import copy
import hashlib
import json
import os

from PIL import Image, ImageDraw

MAX_HOOGTE = 11000  # de QL-570 print maximaal ongeveer 1 meter


# ---------------------------------------------------------------- tekenen
class _Tekenaar:
    def __init__(self, sj, data, fonts, logo, qr):
        self.sj, self.data, self.fonts, self.logo, self.qr = sj, data, fonts, logo, qr
        self.b = int(sj.get("breedte", 696))
        self.hoogte_max = MAX_HOOGTE
        self.nieuw(self.hoogte_max)

    def nieuw(self, h):
        self.im = Image.new("L", (self.b, h), 255)
        self.d = ImageDraw.Draw(self.im)

    # -- hulpjes
    def vul(self, tekst):
        t = str(tekst)
        for k, v in self.data.items():
            if isinstance(v, (str, int, float)) and ("{" + k + "}") in t:
                t = t.replace("{" + k + "}", str(v))
        return t

    def waar(self, bl):
        als, niet = bl.get("als"), bl.get("als_niet")
        if als and not self.data.get(als):
            return False
        if niet and self.data.get(niet):
            return False
        return True

    def breedte(self, tekst, f):
        return self.d.textlength(tekst, font=f)

    @staticmethod
    def hoogte_van(f):
        a, b = f.getmetrics()
        return a + b

    def omwikkel(self, tekst, f, max_b):
        """Tekst in regels verdelen die in max_b stippen passen. Harde regeleinden blijven staan, te lange woorden worden afgebroken."""
        uit = []
        for stuk in str(tekst).split("\n"):
            huidig = ""
            for w in stuk.split():
                while self.breedte(w, f) > max_b and len(w) > 1:
                    n = len(w)
                    while n > 1 and self.breedte(w[:n], f) > max_b:
                        n -= 1
                    if huidig:
                        uit.append(huidig)
                        huidig = ""
                    uit.append(w[:n])
                    w = w[n:]
                proef = (huidig + " " + w).strip()
                if self.breedte(proef, f) <= max_b or not huidig:
                    huidig = proef
                else:
                    uit.append(huidig)
                    huidig = w
            uit.append(huidig)
        return uit or [""]

    def font_voor(self, bl, tekst, max_b, bbox=False):
        """Grootste lettertype tussen grootte en min waarbij de tekst op een regel past (anders het kleinste)."""
        soort, g = bl.get("font", "sansvet"), int(bl.get("grootte", 40))
        mn, krimp = int(bl.get("min", g)), max(1, int(bl.get("krimp", 2)))
        start = g
        while g > mn:
            f = self.fonts(soort, g)
            br = (lambda bb: bb[2] - bb[0])(self.d.textbbox((0, 0), tekst, font=f)) if bbox else self.breedte(tekst, f)
            if br <= max_b:
                return f
            g -= krimp
        return self.fonts(soort, mn if mn < start else start)

    def stap_van(self, bl, f):
        if "stap" in bl:
            return int(bl["stap"])
        if "stap_grootte" in bl:
            return int(f.size) + int(bl["stap_grootte"])
        return self.hoogte_van(f) + int(bl.get("stap_extra", 0))

    # -- blokken onder elkaar
    def blokken(self, lijst, x, y, w):
        for bl in lijst or []:
            if not self.waar(bl):
                continue
            soort = bl.get("type", "tekst")
            fn = getattr(self, "b_" + soort, None)
            if fn is None:
                raise ValueError("onbekend bloktype: %s" % soort)
            y = fn(bl, x, y, w)
        return y

    def meet(self, lijst, w):
        """Hoogte van een rij blokken, door ze op een kladblok te tekenen."""
        oud = (self.im, self.d)
        self.im = Image.new("L", (self.b, self.hoogte_max), 255)
        self.d = ImageDraw.Draw(self.im)
        try:
            return self.blokken(lijst, 0, 0, w)
        finally:
            self.im, self.d = oud

    def b_ruimte(self, bl, x, y, w):
        return y + int(bl.get("hoogte", 0))

    def b_lijn(self, bl, x, y, w):
        y += int(bl.get("boven", 0))
        x0, x1 = x + int(bl.get("links", 0)), x + w - int(bl.get("rechts", 0))
        br = int(bl.get("dikte", 3))
        if bl.get("stijl") == "streep":
            self.streep((x0, y), (x1, y))
        else:
            self.d.line([(x0, y), (x1, y)], fill=0, width=br)
        return y + int(bl.get("onder", 0))

    def b_tekst(self, bl, x, y, w):
        tekst = self.vul(bl.get("tekst", ""))
        if not tekst.strip():
            return y  # lege tekst (bijvoorbeeld geen opmerking): geen regel en ook geen witruimte
        y += int(bl.get("boven", 0))
        x0, bw = x + int(bl.get("links", 0)), w - int(bl.get("links", 0)) - int(bl.get("rechts", 0))
        if bl.get("spatie"):
            tekst = " ".join(tekst.upper()).replace("   ", "  ")
        kleur = 255 if bl.get("kleur") == "wit" else 0
        uitl = bl.get("uitlijning", "links")
        bbox = bool(bl.get("bbox"))
        f = self.font_voor(bl, tekst, bw, bbox)
        if bbox:  # grote cijfers: hoogte van de letters zelf, niet van de regel
            bb = self.d.textbbox((0, 0), tekst, font=f)
            tx = x0 - bb[0] if uitl == "links" else (x0 + (bw - self.breedte(tekst, f)) / 2 if uitl == "midden" else x0 + bw - self.breedte(tekst, f))
            self.d.text((tx, y - bb[1]), tekst, font=f, fill=kleur)
            return y + (bb[3] - bb[1]) + int(bl.get("onder", 0))
        stap = self.stap_van(bl, f)
        alinea = int(bl.get("alinea", 0))
        stukken = tekst.split("\n") if alinea else [tekst]
        max_r = int(bl.get("max_regels", 0))
        for st in stukken:
            regels = [st] if (bl.get("omwikkel") is False or bl.get("spatie")) else self.omwikkel(st, f, bw)
            if max_r:
                regels = regels[:max_r]
            for r in regels:
                tx = x0 if uitl == "links" else (x0 + (bw - self.breedte(r, f)) / 2 if uitl == "midden" else x0 + bw - self.breedte(r, f))
                self.d.text((tx, y), r, font=f, fill=kleur)
                y += stap
            y += alinea
        return y + int(bl.get("onder", 0))

    def b_vlak(self, bl, x, y, w):
        """Tekst in een afgerond vlak: gevuld (zwart, witte tekst) of omlijnd."""
        tekst = self.vul(bl.get("tekst", ""))
        y += int(bl.get("boven", 0))
        mx = int(bl.get("marge", 0))
        x0, pw = x + mx, w - 2 * mx
        f = self.font_voor(dict(bl, **{}), tekst, pw - int(bl.get("binnen", 30)))
        pady = int(bl.get("pad_y", 20))
        if bl.get("meting") == "font":
            h = self.hoogte_van(f) + 2 * pady
            tx, ty = x0 + (pw - self.breedte(tekst, f)) / 2, y + pady
        else:
            tb = self.d.textbbox((0, 0), tekst, font=f)
            h = (tb[3] - tb[1]) + 2 * pady
            tx, ty = x0 + (pw - (tb[2] - tb[0])) / 2 - tb[0], y + pady - tb[1]
        r = int(bl.get("straal", 22))
        if bl.get("vulling", "zwart") == "omlijnd":
            self.d.rounded_rectangle([x0, y, x0 + pw, y + h], radius=r, outline=0, width=int(bl.get("dikte", 6)), fill=255)
            kleur = 0
        else:
            self.d.rounded_rectangle([x0, y, x0 + pw, y + h], radius=r, fill=0)
            kleur = 255
        self.d.text((tx, ty), tekst, font=f, fill=kleur)
        return y + h + int(bl.get("onder", 0))

    def b_producten(self, bl, x, y, w):
        items = self.data.get("items") or []
        soort, g = bl.get("font", "sansvet"), int(bl.get("grootte", 50))
        mn = int(bl.get("min", g))
        fmt = bl.get("aantal", "{qty} x")
        y += int(bl.get("boven", 0))
        hang = bl.get("opmaak", "hangend") == "hangend"
        gap = int(bl.get("gat", 20))
        if bl.get("gelijk") and items:  # een lettergrootte voor alles: het langste woord moet op een regel passen
            f = self.fonts(soort, g)
            def langste(f):
                return max([self.breedte(fmt.replace("{qty}", str(it["qty"])) + " ", f) + max(self.breedte(wd, f) for wd in (it["name"].split() or [" "])) for it in items] or [0])
            while langste(f) > w and g > mn:
                g -= 2
                f = self.fonts(soort, g)
        for it in items:
            aant = fmt.replace("{qty}", str(it["qty"]))
            if hang:
                f = self.fonts(soort, g)
                wa = self.breedte(aant, f) + gap
                regels = self.omwikkel(it["name"], f, w - wa)
                self.d.text((x, y), aant, font=f, fill=0)
                for r in regels:
                    self.d.text((x + wa, y), r, font=f, fill=0)
                    y += self.stap_van(bl, f)
            else:  # "aantal naam" als een tekst, per product op maat gemaakt
                tekst = "%s %s" % (aant, it["name"])
                f = self.font_voor(bl, tekst, w)
                for r in self.omwikkel(tekst, f, w):
                    self.d.text((x, y), r, font=f, fill=0)
                    y += self.stap_van(bl, f)
            y += int(bl.get("tussen", 0))
        return y + int(bl.get("onder", 0))

    def maak_afbeelding(self, bl, w):
        """De afbeelding van een blok (logo of QR), op maat gemaakt. None als die er niet is."""
        bron = bl.get("bron", "logo")
        if bron == "qr":
            return self.qr(self.vul(bl.get("tekst", ""))) if self.qr else None
        if self.logo is None:
            return None
        lw, lh = self.logo.size
        mb, mh = min(int(bl.get("max_breed", w)), w), int(bl.get("max_hoog", 300))
        if bl.get("opschalen", True):
            sc = min(mb / lw, mh / lh)
            return self.logo.convert("L").resize((max(1, int(lw * sc)), max(1, int(lh * sc))), Image.LANCZOS)
        lg = self.logo.copy()
        lg.thumbnail((mb, mh), Image.LANCZOS)
        lg = lg.convert("1", dither=Image.NONE) if lg.mode != "1" else lg
        return lg.convert("L")

    def b_afbeelding(self, bl, x, y, w):
        im = self.maak_afbeelding(bl, w)
        if im is None:
            return y
        y += int(bl.get("boven", 0))
        uitl = bl.get("uitlijning", "midden")
        px = x if uitl == "links" else (x + w - im.size[0] if uitl == "rechts" else x + (w - im.size[0]) // 2)
        self.im.paste(im, (int(px), int(y)))
        return y + im.size[1] + int(bl.get("onder", 0))

    def b_kolommen(self, bl, x, y, w):
        cols = bl.get("kolommen", [])
        tussen = int(bl.get("tussen", 20))
        y0 = y
        y += int(bl.get("boven", 0))
        # breedtes: getal, "afbeelding" (breedte van de eerste afbeelding in de kolom) of "rest"
        bre = []
        for c in cols:
            wd = c.get("breedte", "rest")
            if wd == "afbeelding":
                ims = [self.maak_afbeelding(b2, w) for b2 in c.get("blokken", []) if b2.get("type") == "afbeelding" and self.waar(b2)]
                wd = ims[0].size[0] if ims and ims[0] is not None else 0
            bre.append(wd)
        vast = sum(v for v in bre if v != "rest") + tussen * (len(cols) - 1)
        rest = max(10, w - vast)
        bre = [rest if v == "rest" else int(v) for v in bre]
        hs = [self.meet(c.get("blokken", []), bw) for c, bw in zip(cols, bre)]
        hoog = max([int(bl.get("min_hoogte", 0))] + hs)
        cx = x
        for c, bw, h in zip(cols, bre, hs):
            off = (hoog - h) // 2 if c.get("uitlijning_vert") == "midden" else 0
            self.blokken(c.get("blokken", []), cx, y + off, bw)
            cx += bw + tussen
        eind = y + hoog + int(bl.get("onder", 0))
        sc = bl.get("scheiding")
        if sc and len(cols) > 1:
            lx = x + bre[0] + tussen // 2
            self.d.line([(lx, y0 + int(sc.get("boven", 22))), (lx, eind - int(sc.get("onder", 22)))], fill=0, width=int(sc.get("dikte", 3)))
        return eind + int(bl.get("na", 0))

    def b_kader(self, bl, x, y, w):
        pad = int(bl.get("pad", 16))
        padx = int(bl.get("pad_x", pad))
        y += int(bl.get("boven", 0))
        top = y
        y += int(bl.get("pad_boven", pad))
        y = self.blokken(bl.get("blokken", []), x + padx, y, w - 2 * padx)
        bodem = y + int(bl.get("pad_onder", pad))
        x0, x1 = x, x + w
        stijl, br = bl.get("stijl", "recht"), int(bl.get("dikte", 5))
        d = self.d
        if stijl == "vouw":  # kader met een omgevouwen hoek rechtsonder (en eventueel een vergrootglas)
            fold = int(bl.get("hoek", 54))
            d.rectangle([x0, top, x1, bodem], outline=0, width=br)
            d.polygon([(x1 - fold, bodem), (x1, bodem), (x1, bodem - fold)], fill=255)
            d.line([(x1 - fold, bodem), (x1 - fold, bodem - fold + 18), (x1, bodem - fold)], fill=0, width=5)
            d.line([(x1 - fold, bodem), (x1, bodem - fold)], fill=0, width=5)
            if bl.get("icoon") == "vergrootglas":
                self.vergrootglas(x1 - 26, top + 2)
        elif stijl == "rond":
            d.rounded_rectangle([x0, top, x1, bodem], radius=int(bl.get("straal", 10)), outline=0, width=br)
        elif stijl == "dubbel":
            d.rounded_rectangle([x0, top, x1, bodem], radius=int(bl.get("straal", 26)), outline=0, width=br)
            d.rounded_rectangle([x0 + 11, top + 11, x1 - 11, bodem - 11], radius=max(1, int(bl.get("straal", 26)) - 8), outline=0, width=2)
        elif stijl == "streep":
            self.streep((x0, top), (x1, top))
            self.streep((x0, bodem), (x1, bodem))
            self.streep((x0, top), (x0, bodem))
            self.streep((x1, top), (x1, bodem))
        else:
            d.rectangle([x0, top, x1, bodem], outline=0, width=br)
        return bodem + int(bl.get("onder", 0))

    def b_banner(self, bl, x, y, w):
        """Kadertje met een pen links en een gecentreerde tekst (bijvoorbeeld 'Bij voorkeur niet in de magnetron')."""
        tekst = self.vul(bl.get("tekst", ""))
        if not tekst.strip():
            return y
        y += int(bl.get("boven", 0))
        f = self.fonts(bl.get("font", "serif"), int(bl.get("grootte", 36)))
        reserve = int(bl.get("icoon_breed", 76))
        rb = self.omwikkel(tekst, f, w - reserve - 34)
        stap = self.hoogte_van(f) - 2
        h = len(rb) * stap + 20
        self.d.rectangle([x, y, x + w, y + h], outline=0, width=5)
        self.pen(x + 18, y + h // 2 - 22)
        ty = y + 10
        for r in rb:
            self.d.text((x + reserve + (w - reserve - self.breedte(r, f)) / 2, ty), r, font=f, fill=0)
            ty += stap
        return y + h + int(bl.get("onder", 0))

    def b_sierlijn(self, bl, x, y, w):
        """Streep met een rondje in het midden."""
        mx = x + w / 2
        inz = int(bl.get("inzet", 60))
        self.d.line([(x + inz, y + 8), (mx - 22, y + 8)], fill=0, width=3)
        self.d.line([(mx + 22, y + 8), (x + w - inz, y + 8)], fill=0, width=3)
        self.d.ellipse([mx - 14, y - 6, mx + 14, y + 22], outline=0, width=4)
        return y + 34

    # -- pictogrammen
    def streep(self, p0, p1, streep=9, gat=7, breed=4):
        (x0, y0), (x1, y1) = p0, p1
        if y0 == y1:
            xx = x0
            while xx < x1:
                self.d.line([(xx, y0), (min(xx + streep, x1), y0)], fill=0, width=breed)
                xx += streep + gat
        else:
            yy = y0
            while yy < y1:
                self.d.line([(x0, yy), (x0, min(yy + streep, y1))], fill=0, width=breed)
                yy += streep + gat

    def vergrootglas(self, x, y):
        d = self.d
        d.ellipse([x - 22, y - 22, x + 22, y + 22], fill=0)
        d.arc([x - 13, y - 13, x + 13, y + 13], 200, 280, fill=255, width=4)
        d.line([(x - 18, y + 18), (x - 40, y + 46)], fill=0, width=11)

    def pen(self, x, y):
        self.d.polygon([(x, y + 34), (x + 8, y + 40), (x + 40, y + 6), (x + 32, y)], fill=0)
        self.d.polygon([(x, y + 34), (x + 8, y + 40), (x - 4, y + 46)], fill=0)


def teken(sjabloon, data, fonts, logo=None, qr=None):
    """Tekent een sjabloon. data: dict met de waarden voor {plaatshouders} en voorwaarden (als/als_niet), plus "items" [{name, qty}].
    fonts(soort, grootte) geeft een PIL-lettertype; logo is een PIL-afbeelding of None; qr(tekst) geeft een PIL-afbeelding.
    Geeft een afbeelding (modus L) terug die precies zo breed is als het sjabloon."""
    if isinstance(sjabloon, dict) and "svg" in sjabloon:  # een SVG-ontwerp uit Inkscape
        import bonsvg
        return bonsvg.teken(sjabloon["svg"], data, fonts, logo, qr)
    t = _Tekenaar(sjabloon, data, fonts, logo, qr)
    rand = int(sjabloon.get("rand", 28))
    y = t.blokken(sjabloon.get("blokken", []), rand, int(sjabloon.get("begin", 0)), t.b - 2 * rand)
    h = max(int(sjabloon.get("min_hoogte", 1)), min(int(y) + int(sjabloon.get("eind", 0)), MAX_HOOGTE))
    return t.im.crop((0, 0, t.b, h))


# ---------------------------------------------------------------- sjablonen controleren, bewaren en kiezen
def controleer(sj):
    """True als dit er als een sjabloon uitziet (een dict met een lijst blokken, of {"svg": "<svg ...>"})."""
    if isinstance(sj, dict) and "svg" in sj:
        import bonsvg
        return bonsvg.controleer(sj["svg"])
    return isinstance(sj, dict) and isinstance(sj.get("blokken"), list) and all(isinstance(b, dict) for b in sj["blokken"])


def hash_van(sjablonen):
    return hashlib.sha1(json.dumps(sjablonen, sort_keys=True).encode("utf-8")).hexdigest()[:12]


class Sjablonen:
    """De sjablonen die de printer gebruikt: eerst die van de bestelsite (lokaal bewaard), anders de ingebouwde standaard."""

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
        """Bewaart de sjablonen van de site (alleen geldige; test(naam, sjabloon) mag een fout geven: dan blijft de oude staan). Geeft de foutmelding of ''."""
        goed, fout = {}, ""
        for naam, sj in (sjablonen or {}).items():
            try:
                if not controleer(sj):
                    raise ValueError("geen geldig sjabloon")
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


# ---------------------------------------------------------------- ingebouwde standaard
# Zelfde inhoud als templates/bon/bon-kraam.json, bon-sticker.json en bon-label.json (een test controleert dat).
STANDAARD = {
    "kraam": {
        "breedte": 696, "rand": 28, "begin": 22, "eind": 0,
        "blokken": [
            {"tekst": "{bedrijf}", "font": "sansvet", "grootte": 40, "uitlijning": "midden", "stap": 50},
            {"type": "lijn", "boven": 8, "onder": 18, "dikte": 3},
            {"tekst": "UW NUMMER", "font": "sansvet", "grootte": 36, "uitlijning": "midden", "stap": 52, "omwikkel": False},
            {"tekst": "{nr}", "font": "sansvet", "grootte": 270, "min": 60, "krimp": 10, "uitlijning": "midden", "bbox": True, "onder": 26},
            {"type": "vlak", "als": "betaald", "tekst": "BETAALD", "vulling": "omlijnd", "marge": 40, "pad_y": 20, "straal": 22, "dikte": 6, "onder": 34, "font": "sansvet", "grootte": 58},
            {"type": "vlak", "als_niet": "betaald", "tekst": "NOG AFREKENEN", "vulling": "zwart", "marge": 40, "pad_y": 20, "straal": 22, "onder": 34, "font": "sansvet", "grootte": 58},
            {"type": "producten", "font": "sansvet", "grootte": 50, "stap": 60, "tussen": 6, "gat": 20},
            {"type": "lijn", "boven": 6, "onder": 16, "dikte": 3},
            {"tekst": "Besteld om {tijd}", "font": "sans", "grootte": 34, "uitlijning": "midden", "stap": 52},
            {"tekst": "{voet}", "font": "sans", "grootte": 32, "uitlijning": "midden", "stap": 42},
            {"type": "ruimte", "hoogte": 24},
        ],
    },
    "sticker": {
        "breedte": 696, "rand": 24, "begin": 0, "eind": 0,
        "blokken": [
            {"type": "kolommen", "tussen": 36, "boven": 22, "onder": 8, "min_hoogte": 170,
             "scheiding": {"dikte": 3, "boven": 22, "onder": 22},
             "kolommen": [
                 {"breedte": 230, "uitlijning_vert": "midden", "blokken": [
                     {"type": "afbeelding", "bron": "logo", "max_breed": 230, "max_hoog": 100, "opschalen": False, "uitlijning": "midden", "onder": 14, "als": "logo"},
                     {"tekst": "{nr}", "font": "sansvet", "grootte": 200, "min": 50, "krimp": 8, "bbox": True, "uitlijning": "links"},
                 ]},
                 {"breedte": "rest", "blokken": [
                     {"type": "vlak", "als": "betaald", "tekst": "BETAALD", "vulling": "omlijnd", "pad_y": 13, "straal": 14, "dikte": 5, "onder": 20, "font": "sansvet", "grootte": 40, "min": 20, "binnen": 30},
                     {"type": "vlak", "als_niet": "betaald", "tekst": "NOG AFREKENEN", "vulling": "zwart", "pad_y": 13, "straal": 14, "onder": 20, "font": "sansvet", "grootte": 40, "min": 20, "binnen": 30},
                     {"type": "producten", "font": "sansvet", "grootte": 40, "min": 22, "gelijk": True, "stap_grootte": 8, "tussen": 4, "gat": 14},
                     {"tekst": "{tijd}", "font": "sans", "grootte": 28, "boven": 4, "stap": 40, "omwikkel": False},
                 ]},
             ]},
        ],
    },
    "label": {
        "breedte": 696, "rand": 16, "begin": 14, "eind": 4,
        "blokken": [
            {"type": "afbeelding", "bron": "logo", "als": "logo", "max_hoog": 330, "uitlijning": "midden", "onder": 12},
            {"tekst": "{bedrijf}", "als_niet": "logo", "font": "serif", "grootte": 64, "min": 36, "uitlijning": "midden", "onder": 12},
            {"type": "kolommen", "tussen": 30, "onder": 22, "kolommen": [
                {"breedte": "rest", "blokken": [
                    {"tekst": "Bestelling", "font": "serif", "grootte": 54, "stap_extra": -2},
                    {"tekst": "#{id}", "font": "serif", "grootte": 112, "min": 60, "stap_extra": 2},
                    {"tekst": "{dag}", "font": "serif", "grootte": 50, "min": 30},
                    {"tekst": "{tijd}", "font": "serif", "grootte": 50, "min": 30},
                    {"tekst": "{naam}", "font": "serif", "grootte": 48, "min": 36, "max_regels": 2},
                ]},
                {"breedte": "afbeelding", "blokken": [
                    {"type": "afbeelding", "bron": "qr", "tekst": "{qr}", "boven": 4, "uitlijning": "rechts"},
                ]},
            ]},
            {"type": "kader", "stijl": "vouw", "icoon": "vergrootglas", "dikte": 7, "pad": 16, "pad_onder": 12, "onder": 22, "blokken": [
                {"type": "producten", "opmaak": "inline", "font": "smal", "grootte": 54, "min": 42, "stap_extra": -2, "tussen": 4},
                {"type": "ruimte", "hoogte": 4},
                {"tekst": "{zak}", "als": "zakken", "font": "sansvet", "grootte": 38, "uitlijning": "rechts", "rechts": 52, "stap_extra": 2, "omwikkel": False},
            ]},
            {"type": "vlak", "als_niet": "betaald", "tekst": "NOG AFREKENEN", "font": "sansvet", "grootte": 54, "meting": "font", "pad_y": 11, "straal": 18, "onder": 22},
            {"type": "kader", "stijl": "rond", "als": "opmerking", "dikte": 5, "straal": 10, "pad": 16, "pad_boven": 12, "pad_onder": 12, "onder": 24, "blokken": [
                {"tekst": "OPMERKING", "font": "sansvet", "grootte": 34, "stap_extra": 4},
                {"tekst": "{opmerking}", "font": "smal", "grootte": 42, "stap_extra": -2, "alinea": 4},
            ]},
            {"type": "kader", "stijl": "streep", "als": "tip_aanwezig", "pad": 16, "pad_boven": 12, "pad_onder": 16, "onder": 26, "blokken": [
                {"tekst": "TIP!", "font": "serif", "grootte": 58, "stap_extra": -4},
                {"tekst": "{tip}", "font": "smal", "grootte": 33, "stap_extra": -3, "onder": 8},
                {"type": "banner", "tekst": "{tip_banner}", "font": "serif", "grootte": 36},
            ]},
            {"type": "kader", "stijl": "dubbel", "als": "groet1", "dikte": 7, "straal": 26, "pad_x": 30, "pad_boven": 18, "pad_onder": 18, "onder": 16, "blokken": [
                {"tekst": "{groet1}", "font": "sans", "grootte": 74, "min": 40, "uitlijning": "midden", "stap_extra": -6},
                {"tekst": "{groet2}", "font": "sansvet", "grootte": 140, "min": 70, "uitlijning": "midden", "stap_extra": -6},
                {"type": "sierlijn", "als": "groet3", "inzet": 30},
                {"tekst": "{groet3}", "font": "sansvet", "grootte": 26, "min": 18, "uitlijning": "midden", "spatie": True},
            ]},
        ],
    },
}
