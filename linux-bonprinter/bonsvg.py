"""SVG-sjablonen voor bonnen, stickers en etiketten: een ontwerp uit Inkscape dat meegroeit met de tekst.

U tekent de bon in Inkscape (breedte = papierbreedte, hoogte = de ruimte van een gemiddelde bon) en zet {plaatshouders} in gewone tekst.
De motor vult de teksten in, laat lange tekst over meer regels lopen en schuift alles eronder naar beneden. Vlakken, kaders en lijnen die om
die tekst heen staan worden vanzelf hoger. Zie docs/bonnen-svg.md voor de regels (namen van lagen en objecten).

Ondersteund: rect (ook afgerond), circle, ellipse, line, polyline, polygon, path (M L H V C S Q T A Z), text (met tspan-regels), image (ingesloten PNG/JPG),
groepen met transform. Niet ondersteund: verlopen, filters, maskers, geroteerde tekst.

Dit bestand staat identiek in linux-bonprinter/ en windows-bonprinter/ (een test controleert dat).

Copyright (C) Arnolds Fun & Foods. Licentie: AGPL-3.0.
"""
import base64
import bisect
import io
import math
import re
import xml.etree.ElementTree as ET

from PIL import Image, ImageChops, ImageDraw

BREEDTE = 696
SS = 3  # verfijning voor gladde randen
MAX_HOOGTE = 11000
STAP_AANTAL = 1.25  # regelafstand als de tekst maar een regel heeft (Inkscape-standaard)
OPKLIM, AFDAAL = 0.93, 0.25  # bovenkant en onderkant van een regel, als deel van de lettergrootte
NEGEER = {"defs", "metadata", "namedview", "style", "title", "desc", "clipPath", "mask", "marker", "pattern", "linearGradient", "radialGradient", "filter", "symbol", "script"}
KLEUREN = {"black": 0, "white": 255, "gray": 128, "grey": 128, "silver": 192, "red": 76, "blue": 29, "green": 75, "yellow": 226, "lime": 150, "orange": 173}


def _naam(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _attr(node, naam):
    """Attribuut met of zonder naamruimte (inkscape:label, xlink:href, ...)."""
    for k, v in node.attrib.items():
        if k == naam or k.rsplit("}", 1)[-1] == naam:
            return v
    return None


def _getal(s, standaard=0.0):
    m = re.match(r"\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)", str(s if s is not None else ""))
    return float(m.group(1)) if m else standaard


def _grijs(c):
    """Kleur als grijswaarde 0-255, of None voor geen kleur."""
    c = (c or "").strip().lower()
    if c in ("", "none", "transparent", "currentcolor") or c.startswith("url("):
        return None
    if c in KLEUREN:
        return KLEUREN[c]
    try:
        if c.startswith("#"):
            h = c[1:]
            if len(h) == 3:
                h = "".join(ch * 2 for ch in h)
            r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        elif c.startswith("rgb"):
            p = [float(x[:-1]) * 2.55 if x.endswith("%") else float(x) for x in re.findall(r"[-\d.]+%?", c)[:3]]
            r, g, b = p
        else:
            return 0
    except (ValueError, IndexError):
        return 0
    return int(round(0.299 * r + 0.587 * g + 0.114 * b))


ERFELIJK = ("fill", "fill-opacity", "fill-rule", "stroke", "stroke-width", "stroke-opacity", "stroke-dasharray", "stroke-dashoffset", "stroke-linecap", "stroke-linejoin",
            "font-family", "font-size", "font-weight", "font-style", "text-anchor", "letter-spacing", "line-height", "-inkscape-font-specification", "font-variation-settings")


def _stijl(node, erf):
    s = dict(erf)
    eigen = {}
    for k in ERFELIJK + ("display", "visibility", "opacity"):
        v = node.get(k)
        if v is not None:
            eigen[k] = v
    for deel in (node.get("style") or "").split(";"):
        if ":" in deel:
            k, v = deel.split(":", 1)
            eigen[k.strip()] = v.strip()
    for k, v in eigen.items():
        if k in ERFELIJK:
            s[k] = v
    return s, eigen


# ---------------------------------------------------------------- matrices en paden
def _mul(p, q):
    return (p[0] * q[0] + p[2] * q[1], p[1] * q[0] + p[3] * q[1], p[0] * q[2] + p[2] * q[3], p[1] * q[2] + p[3] * q[3],
            p[0] * q[4] + p[2] * q[5] + p[4], p[1] * q[4] + p[3] * q[5] + p[5])


def _mat(t):
    m = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
    for naam, args in re.findall(r"(\w+)\s*\(([^)]*)\)", t or ""):
        a = [float(x) for x in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", args)]
        if naam == "matrix" and len(a) == 6:
            n = tuple(a)
        elif naam == "translate" and a:
            n = (1, 0, 0, 1, a[0], a[1] if len(a) > 1 else 0)
        elif naam == "scale" and a:
            n = (a[0], 0, 0, a[1] if len(a) > 1 else a[0], 0, 0)
        elif naam == "rotate" and a:
            r = math.radians(a[0])
            c, s = math.cos(r), math.sin(r)
            n = (c, s, -s, c, 0, 0)
            if len(a) == 3:
                n = _mul(_mul((1, 0, 0, 1, a[1], a[2]), n), (1, 0, 0, 1, -a[1], -a[2]))
        elif naam == "skewX" and a:
            n = (1, 0, math.tan(math.radians(a[0])), 1, 0, 0)
        elif naam == "skewY" and a:
            n = (1, math.tan(math.radians(a[0])), 0, 1, 0, 0)
        else:
            continue
        m = _mul(m, n)
    return m


def _pt(m, x, y):
    return (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])


def _schaal(m):
    return math.sqrt(abs(m[0] * m[3] - m[1] * m[2])) or 1.0


def _boog(x1, y1, rx, ry, phi, fa, fs, x2, y2):
    """Punten van een SVG-boog (F.6.5 uit de specificatie)."""
    if rx == 0 or ry == 0 or (x1 == x2 and y1 == y2):
        return [(x2, y2)]
    rx, ry = abs(rx), abs(ry)
    p = math.radians(phi)
    cp, sp = math.cos(p), math.sin(p)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = cp * dx + sp * dy, -sp * dx + cp * dy
    lam = x1p ** 2 / rx ** 2 + y1p ** 2 / ry ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx ** 2 * ry ** 2 - rx ** 2 * y1p ** 2 - ry ** 2 * x1p ** 2
    den = rx ** 2 * y1p ** 2 + ry ** 2 * x1p ** 2
    co = math.sqrt(max(0, num / den)) * (-1 if fa == fs else 1) if den else 0
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx, cy = cp * cxp - sp * cyp + (x1 + x2) / 2, sp * cxp + cp * cyp + (y1 + y2) / 2

    def hoek(ux, uy, vx, vy):
        a = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        return a
    t1 = hoek(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dt = hoek((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not fs and dt > 0:
        dt -= 2 * math.pi
    elif fs and dt < 0:
        dt += 2 * math.pi
    n = max(6, int(abs(dt) / (math.pi / 2) * 10))
    uit = []
    for i in range(1, n + 1):
        t = t1 + dt * i / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        uit.append((cp * x - sp * y + cx, sp * x + cp * y + cy))
    return uit


def _pad(d):
    """Een pad als lijst van (punten, gesloten), in de eigen coordinaten van het pad."""
    delen = re.findall(r"[MmZzLlHhVvCcSsQqTtAa]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", d or "")
    i, cmd = 0, ""
    x = y = sx = sy = 0.0
    laatste_c = laatste_q = None
    subs, huidig = [], []

    def getal(n):
        nonlocal i
        w = [float(v) for v in delen[i:i + n]]
        i += n
        if len(w) < n:
            raise ValueError("pad is afgebroken")
        return w
    while i < len(delen):
        if re.match(r"[A-Za-z]", delen[i]):
            cmd = delen[i]
            i += 1
            if cmd in "Zz":
                if huidig:
                    subs.append((huidig, True))
                huidig, x, y = [], sx, sy
                laatste_c = laatste_q = None
                continue
        rel = cmd.islower()
        c = cmd.upper()
        if c == "M":
            a, b = getal(2)
            x, y = (x + a, y + b) if rel else (a, b)
            if huidig:
                subs.append((huidig, False))
            huidig, sx, sy = [(x, y)], x, y
            cmd = "l" if rel else "L"
            laatste_c = laatste_q = None
        elif c == "L":
            a, b = getal(2)
            x, y = (x + a, y + b) if rel else (a, b)
            huidig.append((x, y))
            laatste_c = laatste_q = None
        elif c == "H":
            a, = getal(1)
            x = x + a if rel else a
            huidig.append((x, y))
            laatste_c = laatste_q = None
        elif c == "V":
            a, = getal(1)
            y = y + a if rel else a
            huidig.append((x, y))
            laatste_c = laatste_q = None
        elif c in "CS":
            if c == "C":
                x1, y1, x2, y2, x3, y3 = getal(6)
                if rel:
                    x1, y1, x2, y2, x3, y3 = x1 + x, y1 + y, x2 + x, y2 + y, x3 + x, y3 + y
            else:
                x2, y2, x3, y3 = getal(4)
                if rel:
                    x2, y2, x3, y3 = x2 + x, y2 + y, x3 + x, y3 + y
                x1, y1 = (2 * x - laatste_c[0], 2 * y - laatste_c[1]) if laatste_c else (x, y)
            for k in range(1, 15):
                t = k / 14.0
                u = 1 - t
                huidig.append((u ** 3 * x + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t ** 3 * x3, u ** 3 * y + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t ** 3 * y3))
            laatste_c, laatste_q = (x2, y2), None
            x, y = x3, y3
        elif c in "QT":
            if c == "Q":
                x1, y1, x2, y2 = getal(4)
                if rel:
                    x1, y1, x2, y2 = x1 + x, y1 + y, x2 + x, y2 + y
            else:
                x2, y2 = getal(2)
                if rel:
                    x2, y2 = x2 + x, y2 + y
                x1, y1 = (2 * x - laatste_q[0], 2 * y - laatste_q[1]) if laatste_q else (x, y)
            for k in range(1, 11):
                t = k / 10.0
                u = 1 - t
                huidig.append((u * u * x + 2 * u * t * x1 + t * t * x2, u * u * y + 2 * u * t * y1 + t * t * y2))
            laatste_q, laatste_c = (x1, y1), None
            x, y = x2, y2
        elif c == "A":
            rx, ry, phi, fa, fs, a, b = getal(7)
            x2, y2 = (x + a, y + b) if rel else (a, b)
            huidig.extend(_boog(x, y, rx, ry, phi, int(fa), int(fs), x2, y2))
            x, y = x2, y2
            laatste_c = laatste_q = None
        else:
            raise ValueError("onbekend padcommando " + cmd)
    if huidig:
        subs.append((huidig, False))
    return subs


def _afgerond(x0, y0, x1, y1, rx, ry):
    """Een rechthoek met afgeronde hoeken als lijst punten."""
    rx, ry = max(0.0, min(rx, (x1 - x0) / 2)), max(0.0, min(ry, (y1 - y0) / 2))
    if rx <= 0 or ry <= 0:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    p = []
    for cx, cy, a0 in ((x1 - rx, y0 + ry, -90), (x1 - rx, y1 - ry, 0), (x0 + rx, y1 - ry, 90), (x0 + rx, y0 + ry, 180)):
        for k in range(0, 11):
            a = math.radians(a0 + 9 * k)
            p.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    return p


def _streepjes(pts, patroon, start=0.0):
    """Knipt een lijn in stukken volgens een streeppatroon [streep, gat, ...]."""
    if not patroon or sum(patroon) <= 0:
        return [pts]
    uit, cur = [], []
    i, rest, aan = 0, patroon[0], True
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        l = math.hypot(bx - ax, by - ay)
        pos = 0.0
        if aan and not cur:
            cur = [(ax, ay)]
        while l - pos > 1e-9:
            stap = min(rest, l - pos)
            pos += stap
            rest -= stap
            px, py = ax + (bx - ax) * pos / l, ay + (by - ay) * pos / l
            if aan:
                cur.append((px, py))
            if rest <= 1e-9:
                if aan and len(cur) > 1:
                    uit.append(cur)
                cur = []
                aan = not aan
                i = (i + 1) % len(patroon)
                rest = patroon[i]
                if aan:
                    cur = [(px, py)]
    if aan and len(cur) > 1:
        uit.append(cur)
    return uit


# ---------------------------------------------------------------- onderdelen van het ontwerp
class _E:
    """Een onderdeel van het ontwerp, in uitvoer-coordinaten van het ontwerp (voor het meegroeien)."""

    def __init__(self, soort):
        self.soort = soort  # vorm | rechthoek | tekst | plaatje | slot
        self.wortels = []
        self.weg = False
        self.vast = False
        self.slot = ""
        self.lagen = 0
        self.x0 = self.y0 = self.x1 = self.y1 = 0.0

    def bbox(self):
        return self.x0, self.y0, self.x1, self.y1


class _Wortel:
    """Een groep onderdelen met een voorwaarde (als:/als_niet:) of een herhaling (producten)."""

    def __init__(self, soort, voorwaarden=()):
        self.soort, self.voorwaarden, self.delen = soort, list(voorwaarden), []

    def bbox(self):
        d = [e for e in self.delen]
        if not d:
            return 0, 0, 0, 0
        return min(e.x0 for e in d), min(e.y0 for e in d), max(e.x1 for e in d), max(e.y1 for e in d)


def _tokens(node):
    uit = set()
    for bron in (_attr(node, "label"), node.get("id")):
        for w in (bron or "").split():
            if w.startswith(("als:", "als_niet:", "min=", "max=", "breed=")) or w in ("vast", "producten", "logo", "qr", "krimp", "krimpwoord", "opschalen", "hang", "midden", "onder", "spatie", "gelijk"):
                uit.add(w)
    return uit


class _Tekenaar:
    def __init__(self, svg, data, fonts, logo, qr):
        self.data, self.fonts, self.logo, self.qr_fn = data, fonts, logo, qr
        self._fc = {}
        try:
            wortel = ET.fromstring(svg)
        except ET.ParseError as e:
            raise ValueError("geen geldige SVG: %s" % e)
        if _naam(wortel.tag) != "svg":
            raise ValueError("geen SVG")
        vb = [float(v) for v in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)", wortel.get("viewBox") or "")]
        if len(vb) == 4 and vb[2] > 0 and vb[3] > 0:
            vx, vy, vw, vh = vb
        else:
            vx, vy, vw, vh = 0.0, 0.0, _getal(wortel.get("width"), BREEDTE), _getal(wortel.get("height"), 100)
        if vw <= 0 or vh <= 0:
            raise ValueError("de SVG heeft geen afmetingen")
        self.k = BREEDTE / vw
        self.b = BREEDTE
        self.h = vh * self.k
        self.delen, self.wortels = [], []
        self._lees(wortel, (self.k, 0.0, 0.0, self.k, -vx * self.k, -vy * self.k), {}, [], False)
        if not self.delen:
            raise ValueError("de SVG is leeg")

    # -- inlezen
    def _lees(self, node, M, erf, wortels, vast):
        naam = _naam(node.tag)
        if naam in NEGEER:
            return
        st, eigen = _stijl(node, erf)
        if eigen.get("display") == "none" or eigen.get("visibility") == "hidden":
            return
        if naam not in ("svg", "g", "a", "switch"):
            if naam in ("rect", "circle", "ellipse", "line", "polyline", "polygon", "path", "text", "image"):
                self._blad(node, naam, M, st, wortels, vast)
            return
        M2 = _mul(M, _mat(node.get("transform"))) if naam != "svg" else M
        tk = _tokens(node)
        nieuw = []
        for t in sorted(tk):
            if t.startswith("als:"):
                nieuw.append(_Wortel("als", [(t[4:], True)]))
            elif t.startswith("als_niet:"):
                nieuw.append(_Wortel("als", [(t[9:], False)]))
        if "producten" in tk and naam == "g":
            nieuw.append(_Wortel("producten"))
        self.wortels.extend(nieuw)
        for kind in node:
            self._lees(kind, M2, st, wortels + nieuw, vast or "vast" in tk)

    def _blad(self, node, naam, M, st, wortels, vast):
        M = _mul(M, _mat(node.get("transform")))
        tk = _tokens(node)
        eig = {k.strip(): v.strip() for k, v in (p.split(":", 1) for p in (node.get("style") or "").split(";") if ":" in p)}
        alfa = _getal(eig.get("opacity", node.get("opacity")), 1.0)
        sch = _schaal(M)
        slot = "logo" if "logo" in tk else ("qr" if "qr" in tk else "")
        if naam == "text":
            e = self._tekst(node, M, st, sch)
        elif naam == "image":
            e = self._plaatje(node, M)
        else:
            e = self._vorm(node, naam, M, st, sch, alfa)
        if e is None:
            return
        e.vast, e.slot, e.tokens = vast or "vast" in tk, slot, tk
        if slot:
            e.soort = "slot"
        eigen = []
        for t in sorted(tk):
            if t.startswith(("als:", "als_niet:")):
                eigen.append(_Wortel("als", [(t.split(":", 1)[1], t.startswith("als:"))]))
        self.wortels.extend(eigen)
        e.wortels = list(wortels) + eigen
        for w in e.wortels:
            w.delen.append(e)
        self.delen.append(e)

    def _vorm(self, node, naam, M, st, sch, alfa):
        g = lambda k, d=0.0: _getal(node.get(k), d)
        fill = _grijs(st.get("fill", "black"))
        streek = _grijs(st.get("stroke", "none"))
        e = _E("vorm")
        e.fill = fill
        e.streek = streek
        e.dikte = _getal(st.get("stroke-width"), 1.0) * sch if streek is not None else 0.0
        e.alfa_v = _getal(st.get("fill-opacity"), 1.0) * alfa
        e.alfa_s = _getal(st.get("stroke-opacity"), 1.0) * alfa
        dash = [float(v) * sch for v in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)", st.get("stroke-dasharray", "")) if float(v) >= 0]
        e.dash = dash if sum(dash) > 0 and len(dash) >= 1 else []
        if len(e.dash) % 2:
            e.dash = e.dash * 2
        e.kap = st.get("stroke-linecap", "butt")
        subs = []
        axis = abs(M[1]) < 1e-9 and abs(M[2]) < 1e-9 and M[0] > 0 and M[3] > 0
        if naam == "rect":
            x, y, w, h = g("x"), g("y"), g("width"), g("height")
            rx, ry = node.get("rx"), node.get("ry")
            rx = _getal(rx, _getal(ry, 0.0)) if rx is not None or ry is not None else 0.0
            ry = _getal(node.get("ry"), rx)
            if w <= 0 or h <= 0:
                return None
            if axis:
                x0, y0 = _pt(M, x, y)
                x1, y1 = _pt(M, x + w, y + h)
                e.soort = "rechthoek"
                e.rect = [x0, y0, x1, y1, rx * M[0], ry * M[3]]
                e.x0, e.y0, e.x1, e.y1 = x0 - e.dikte / 2, y0 - e.dikte / 2, x1 + e.dikte / 2, y1 + e.dikte / 2
                return e
            subs = [(_afgerond(x, y, x + w, y + h, rx, ry), True)]
        elif naam in ("circle", "ellipse"):
            cx, cy = g("cx"), g("cy")
            rx, ry = (g("r"), g("r")) if naam == "circle" else (g("rx"), g("ry"))
            if rx <= 0 or ry <= 0:
                return None
            subs = [([(cx + rx * math.cos(2 * math.pi * i / 48), cy + ry * math.sin(2 * math.pi * i / 48)) for i in range(48)], True)]
        elif naam == "line":
            subs = [([(g("x1"), g("y1")), (g("x2"), g("y2"))], False)]
        elif naam in ("polyline", "polygon"):
            w = [float(v) for v in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", node.get("points") or "")]
            p = list(zip(w[0::2], w[1::2]))
            if len(p) < 2:
                return None
            subs = [(p, naam == "polygon")]
        else:
            subs = _pad(node.get("d"))
        subs = [([_pt(M, x, y) for x, y in p], c) for p, c in subs if len(p) >= 2]
        if not subs:
            return None
        e.subs = subs
        pad = e.dikte / 2
        xs = [x for p, _ in subs for x, _ in p]
        ys = [y for p, _ in subs for _, y in p]
        e.x0, e.x1, e.y0, e.y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
        e.evenodd = st.get("fill-rule") == "evenodd"
        return e

    def _tekst(self, node, M, st, sch):
        e = _E("tekst")
        regels = []
        lijst = [t for t in node if _naam(t.tag) == "tspan"]
        if lijst:
            for t in lijst:
                ts, _ = _stijl(t, st)
                tekst = "".join(t.itertext())
                x = _getal(t.get("x"), _getal(node.get("x")))
                y = _getal(t.get("y"), _getal(node.get("y")))
                if not tekst.strip() and not regels:
                    continue
                regels.append([tekst, x, y, ts, _mat(t.get("transform"))])
        else:
            regels.append(["".join(node.itertext()), _getal(node.get("x")), _getal(node.get("y")), st, (1, 0, 0, 1, 0, 0)])
        if not regels:
            return None
        e.regels = []
        for tekst, x, y, ts, m2 in regels:
            mm = _mul(M, m2)
            px, py = _pt(mm, x, y)
            groot = _getal(ts.get("font-size"), 16.0) * _schaal(mm)
            fam = (ts.get("font-family", "") + " " + ts.get("-inkscape-font-specification", "")).lower()
            gew = (ts.get("font-weight", "") + " " + ts.get("-inkscape-font-specification", "")).lower()
            vet = "bold" in gew or _getal(ts.get("font-weight"), 400) >= 600
            soort = "smal" if ("condensed" in fam or "smal" in fam) else ("serif" if ("serif" in fam and "sans" not in fam) else ("sansvet" if vet else "sans"))
            lh = _getal(ts.get("line-height"), 0.0)
            e.regels.append({"t": tekst, "x": px, "y": py, "gr": max(4.0, groot), "soort": soort, "gr0": max(4.0, groot), "kleur": _grijs(ts.get("fill", "black")),
                             "anker": ts.get("text-anchor", "start"), "ls": _getal(ts.get("letter-spacing"), 0.0) * _schaal(mm), "lh": lh if 0 < lh < 10 else 0.0})
        n = len(e.regels)
        for i, r in enumerate(e.regels):
            if n > 1:
                r["stap"] = abs((e.regels[i + 1]["y"] - r["y"]) if i + 1 < n else (r["y"] - e.regels[i - 1]["y"])) or r["gr"] * STAP_AANTAL
            else:
                r["stap"] = r["gr"] * (r["lh"] or STAP_AANTAL)
        e.dynamisch = any(re.search(r"\{\w+\}", r["t"]) for r in e.regels)
        r0, r1 = e.regels[0], e.regels[-1]
        e.y0, e.y1 = r0["y"] - OPKLIM * r0["gr"], r1["y"] + AFDAAL * r1["gr"]
        lo = hi = None  # horizontale uitstrekking van het ontwerp, geschat met het lettertype
        for r in e.regels:
            b = self._lengte(r["t"], r)
            a = r["anker"]
            l = r["x"] if a == "start" else (r["x"] - b / 2 if a == "middle" else r["x"] - b)
            lo = l if lo is None else min(lo, l)
            hi = l + b if hi is None else max(hi, l + b)
        e.x0, e.x1 = lo, hi
        return e

    def _plaatje(self, node, M):
        href = _attr(node, "href") or ""
        x, y, w, h = _getal(node.get("x")), _getal(node.get("y")), _getal(node.get("width")), _getal(node.get("height"))
        if w <= 0 or h <= 0:
            return None
        e = _E("plaatje")
        x0, y0 = _pt(M, x, y)
        x1, y1 = _pt(M, x + w, y + h)
        e.x0, e.y0, e.x1, e.y1 = min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)
        e.im = None
        m = re.match(r"data:image/[\w+.-]+;base64,(.*)", href, re.S)
        if m:
            try:
                e.im = Image.open(io.BytesIO(base64.b64decode(m.group(1))))
                e.im.load()
            except Exception:
                e.im = None
        return e

    # -- tekst meten
    def _font(self, r, gr=None):
        sleutel = (r["soort"], max(4, int(round(gr or r["gr"]))))
        if sleutel not in self._fc:
            self._fc[sleutel] = self.fonts(*sleutel)
        return self._fc[sleutel]

    def _lengte(self, tekst, r, gr=None):
        try:
            f = self._font(r, gr)
        except Exception:
            return len(tekst) * (gr or r["gr"]) * 0.55
        if r.get("ls"):
            return sum(f.getlength(c) + r["ls"] for c in tekst)
        return f.getlength(tekst)

    def vul(self, t, extra=None):
        d = self.data if not extra else dict(self.data, **extra)
        return re.sub(r"\{(\w+)\}", lambda m: str(d[m.group(1)]) if isinstance(d.get(m.group(1)), (str, int, float)) and not isinstance(d.get(m.group(1)), bool) else "", t)

    def waar(self, w):
        return all(bool(self.data.get(k)) == wil for k, wil in w.voorwaarden)

    # -- indeling
    def indeling(self):
        data = self.data
        # 1. wat is er weg (voorwaarden, ontbrekend logo of QR)
        for w in self.wortels:
            if w.soort == "als" and not self.waar(w):
                for e in w.delen:
                    e.weg = True
        for e in self.delen:
            if e.slot == "logo" and self.logo is None:
                e.weg = True
            if e.slot == "qr" and not (self.qr_fn and data.get("qr")):
                e.weg = True
        self.items = list(data.get("items") or [])
        events = []  # (a, b, delta)
        for e in self.delen:  # een logo dat minder hoog is dan het vak: de rest schuift op (behalve bij vast)
            if e.slot == "logo" and not e.weg and not e.vast and self.logo is not None:
                lw, lh = self.logo.size
                w, h = e.x1 - e.x0, e.y1 - e.y0
                nh = lh * min(w / lw, h / lh, 99.0 if "opschalen" in e.tokens else 1.0)
                if nh < h - 0.5:
                    events.append((e.y0 + int(nh), e.y1, -(e.y1 - e.y0 - int(nh))))

        # 2. weggevallen delen: de ruimte sluit zich (samen met de witruimte erna)
        verw = []
        gedaan = set()
        kand = [("w", w) for w in self.wortels if w.soort == "als" and not self.waar(w) and w.delen]
        kand += [("w", w) for w in self.wortels if w.soort == "producten" and not self.items and w.delen]
        kand += [("e", e) for e in self.delen if e.slot and e.weg and not e.vast and not any((not self.waar(w)) for w in e.wortels)]
        sets = []
        for soort, o in kand:
            delen = o.delen if soort == "w" else [o]
            a = min(e.y0 for e in delen)
            b = max(e.y1 for e in delen)
            sets.append((a, b, set(id(e) for e in delen)))
        sets.sort()
        keep = []  # binnenste weggevallen delen vallen onder een buitenste, dubbele tellen een keer
        for a, b, ids in sets:
            if any(ids < o[2] or (ids == o[2] and (a, b) != (o[0], o[1])) for o in sets) or any(k[2] == ids for k in keep):
                continue
            keep.append((a, b, ids))
        zichtbaar = [e for e in self.delen if not e.weg and not any(id(e) in k[2] for k in keep)]
        containers = [e for e in zichtbaar if self._container(e)]
        def bedekt(a, b, ids):  # een variant op dezelfde plek (BETAALD / NOG AFREKENEN, merknaam i.p.v. logo) die wel getoond wordt houdt die ruimte vast
            cov = a
            gd = [e for e in self.delen if id(e) in ids]
            gx0, gx1 = min(e.x0 for e in gd) - 8, max(e.x1 for e in gd) + 8  # alleen wat er (bijna) boven of onder staat; een kolom ernaast houdt de ruimte niet vast
            for u in zichtbaar:
                if id(u) in ids or self._container(u) or u.x0 >= gx1 or u.x1 <= gx0:
                    continue
                if u.y0 < b - 1 and u.y1 > a + 1:
                    cov = max(cov, min(b, u.y1))
            return cov
        gedeeltelijk = []
        for a, b, ids in keep:
            cov = bedekt(a, b, ids)
            if cov > a + 0.5:
                if b - cov > 0.5:
                    gedeeltelijk.append((cov, b))
        keep = [k for k in keep if bedekt(*k) <= k[0] + 0.5]
        for a, b, ids in keep:
            volgende = [e.y0 for e in zichtbaar if e.y0 >= b - 1 and not self._container(e)]
            omhul = [c for c in containers if c.y0 <= a + 1 and c.y1 >= b - 1]
            if volgende:
                eind = min(volgende)
                if omhul:
                    kl = min(omhul, key=lambda c: (c.x1 - c.x0) * (c.y1 - c.y0))
                    if eind > kl.y1:
                        voor = [e.y1 for e in zichtbaar if e.y1 <= a + 1 and not self._container(e) and e.y0 >= kl.y0 - 1]
                        eind = b + (a - (max(voor) if voor else kl.y0))
                eind = max(eind, b)
            else:
                eind = self.h if not omhul else b + (a - min(c.y0 for c in omhul))
            verw.append([a, eind])
        verw.sort()
        samen = []
        for a, b in verw:
            if samen and a <= samen[-1][1] + 0.5:
                samen[-1][1] = max(samen[-1][1], b)
            else:
                samen.append([a, b])
        for a, b in samen:
            events.append((a, b, -(b - a)))
        for e in self.delen:
            if e.weg or any(id(e) in k[2] for k in keep):
                e.weg = True

        # 3. tekst die langer of korter wordt, en producten die herhaald worden
        self.tekst_uit = {}
        for e in self.delen:
            if e.weg or e.soort != "tekst" or any(w.soort == "producten" for w in e.wortels):
                continue
            if not e.dynamisch and not (e.tokens & {"krimp", "krimpwoord"}):
                continue
            uit, groei, kr = self._tekst_regels(e, self._breedte_voor(e, zichtbaar, containers))
            groei += kr  # kleinere letters: ook de eerste regel wordt lager
            self.tekst_uit[id(e)] = uit
            if groei:
                events.append(self._effectief(e, groei, zichtbaar, containers))
        self.rep = {}
        for w in self.wortels:
            if w.soort != "producten" or not self.items or any(e.weg for e in w.delen[:1]):
                continue
            x0, y0, x1, y1 = w.bbox()
            gelijk = any("gelijk" in e.tokens for e in w.delen if e.soort == "tekst")  # alle regels even groot (anders krimpt elk product zelf)
            cap, ratio, hoogtes = {}, 1.0, []
            for ronde in ((0, 1) if gelijk else (0,)):
                hoogtes = []
                for it in self.items:
                    ex = {"aantal": it.get("qty", ""), "product": it.get("name", ""), "qty": it.get("qty", ""), "name": it.get("name", "")}
                    uit, extra, rat = {}, 0.0, 1.0
                    for e in w.delen:
                        if e.soort == "tekst":
                            u, gr, _kr = self._tekst_regels(e, self._breedte_voor(e, zichtbaar, containers), ex, cap.get(id(e)))
                            uit[id(e)] = u
                            extra = max(extra, gr)
                            for i, st, g, ins in u:
                                rat = min(rat, g / e.regels[i]["gr"])
                    ratio = min(ratio, rat) if ronde == 0 else ratio
                    hoogtes.append(((y1 - y0) * rat + extra, uit))  # kleinere letters: kleinere afstand tussen de producten
                if gelijk and ronde == 0:
                    cap = {id(e): {i: r["gr"] * ratio for i, r in enumerate(e.regels)} for e in w.delen if e.soort == "tekst"}
            self.rep[id(w)] = hoogtes
            events.append((y0, y1, sum(h for h, _ in hoogtes) - (y1 - y0)))
        events += [(c, b, -(b - c)) for c, b in gedeeltelijk]
        events = [ev for ev in events if abs(ev[2]) > 0.01]
        events.sort()
        self.events = events

    def _container(self, e):
        return e.soort in ("rechthoek", "vorm") and not e.vast and not e.slot and (e.fill is not None or e.streek is not None) and (e.y1 - e.y0) > 3

    def _marge(self, c, zichtbaar):
        """De binnenmarge van een kader (of van het papier als c None is): afstand van de rand tot wat erin staat."""
        if c is None:
            m = [u.x0 for u in zichtbaar if u.soort != "tekst" or True]
            return max(8.0, min(m + [60.0]))
        m = [u.x0 - c.x0 for u in zichtbaar if u is not c and u.x0 >= c.x0 - 1 and u.x1 <= c.x1 + 1 and u.y0 >= c.y0 - 1 and u.y1 <= c.y1 + 1 and u.soort != "tekst"]
        return max(6.0, min(m + [24.0]))

    def _breedte_voor(self, e, zichtbaar, containers):
        """Hoe breed mag deze tekst worden? Binnen het kader waarin hij staat, en niet over plaatjes of lijnen naast hem heen. Met breed=N op de tekst stelt u het zelf in."""
        r = e.regels[0]
        expliciet = next((float(t[6:]) for t in e.tokens if re.match(r"breed=[\d.]+$", t)), 0.0)
        if expliciet:
            return expliciet * self.k
        x, a = r["x"], r["anker"]
        omhul = [c for c in containers if c.x0 - 1 <= x <= c.x1 + 1 and c.y0 - 1 <= e.y0 and c.y1 + 1 >= e.y1 and c is not e]
        if omhul:
            c = min(omhul, key=lambda c: (c.x1 - c.x0) * (c.y1 - c.y0))
            L, R, pad = c.x0, c.x1, self._marge(c, zichtbaar)
        else:
            L, R, pad = 0.0, float(self.b), self._marge(None, zichtbaar)
        L2, R2 = L + pad, R - pad
        for o in zichtbaar:
            if o is e or o.soort == "tekst" or (o in containers and o.x0 - 1 <= x <= o.x1 + 1):
                continue
            if o.y0 < e.y1 - 1 and o.y1 > e.y0 + 1:
                if o.x0 >= x - 1 and o.x0 < R2:
                    R2 = min(R2, o.x0 - 12)
                elif o.x1 <= x + 1 and o.x1 > L2:
                    L2 = max(L2, o.x1 + 12)
        if a == "start":
            return max(20.0, R2 - x)
        if a == "end":
            return max(20.0, x - L2)
        return max(20.0, 2 * min(x - L2, R2 - x))

    def _effectief(self, e, groei, zichtbaar, containers):
        """Een kolom naast een hoger plaatje (QR) mag groeien zonder dat de rij hoger wordt."""
        a, b = e.y0, e.y1
        x = e.regels[0]["x"]
        andere = [o.y1 for o in zichtbaar if o is not e and o.y0 < b - 1 and o.y1 > a + 1 and not (o in containers and o.x0 <= x <= o.x1) and (o.x0 >= x + 1 or o.x1 <= x - 1) and o.soort != "tekst"]
        B = max(andere) if andere else a
        oud, nieuw = max(b, B), max(b + groei, B)
        return (a, b, nieuw - oud)

    def _tekst_regels(self, e, breed, extra=None, cap=None):
        """De regels van een tekst na invullen en afbreken: [(ontwerpregel, [tekst, ...])] en hoeveel hoger (+) of lager (-) de tekst wordt."""
        uit, groei, kr = [], 0.0, 0.0
        maxr = next((int(t[4:]) for t in e.tokens if t.startswith("max=") and t[4:].isdigit()), 0)
        krimp, krimpwoord = "krimp" in e.tokens, "krimpwoord" in e.tokens
        mn = next((float(t[4:]) for t in e.tokens if t.startswith("min=") and re.match(r"min=[\d.]+$", t)), 0.0)
        totaal = 0
        for i, r in enumerate(e.regels):
            sl = re.findall(r"\{(\w+)\}", r["t"])
            if sl:
                dd = dict(self.data, **extra) if extra else self.data
                if all(not (isinstance(dd.get(k), (str, int, float)) and not isinstance(dd.get(k), bool) and str(dd.get(k)) != "") for k in sl):
                    uit.append((i, [], r["gr"], 0.0))
                    groei -= r["stap"]
                    continue
                tekst = self.vul(r["t"], extra)
            else:
                tekst = r["t"]
            if "spatie" in e.tokens:  # HOOFDLETTERS met een spatie tussen de letters
                tekst = " ".join(tekst.upper()).replace("   ", "  ")
            gr = min(r["gr"], cap.get(i, r["gr"])) if cap else r["gr"]
            hang = "hang" in e.tokens and sl
            if hang:  # hangend: vervolgregels beginnen onder wat na het voorvoegsel ("12 x ") komt
                p = r["t"].rfind("{" + sl[-1] + "}")
                voor, na = self.vul(r["t"][:p], extra), self.vul(r["t"][p:], extra)
            if krimp or krimpwoord:  # eerst kleinere letters: tot de regel past (krimp) of tot het langste woord past (krimpwoord), daarna pas afbreken
                lim = mn or r["gr"] / 2
                def nodig(g):
                    if krimpwoord:
                        w = max(tekst.replace("\n", " ").split(" "), key=lambda a: self._lengte(a, r, g))
                        return (self._lengte(voor, r, g) if hang else 0.0) + self._lengte(w, r, g)
                    return max(self._lengte(a, r, g) for a in tekst.split("\n"))
                while gr > lim and nodig(gr) > breed:
                    gr -= 2
            stukken, inspring = [], 0.0
            if hang:
                inspring = self._lengte(voor, r, gr)
                stukken = self._breek(na, r, max(20.0, breed - inspring), gr)
                stukken[0] = voor + stukken[0]
            else:
                for alinea in tekst.split("\n"):
                    stukken.extend(self._breek(alinea, r, breed, gr))
            if maxr:
                stukken = stukken[:max(1, maxr - totaal)] if totaal < maxr else []
            totaal += len(stukken)
            uit.append((i, stukken, gr, inspring))
            groei += (len(stukken) - 1) * r["stap"] * gr / r["gr"]
            kr += r["stap"] * (gr / r["gr"] - 1)
        return uit, groei, kr

    def _breek(self, tekst, r, breed, gr=None):
        regels, cur = [], ""
        for w in tekst.split(" "):
            proef = (cur + " " + w) if cur else w
            if cur and self._lengte(proef, r, gr) > breed:
                regels.append(cur)
                cur = w
            else:
                cur = proef
        regels.append(cur)
        uit = []
        for rg in regels:
            while len(rg) > 1 and self._lengte(rg, r, gr) > breed:  # een woord dat niet past: op de letter afbreken
                lo, hi = 1, len(rg)
                while lo < hi:
                    mid = (lo + hi + 1) // 2
                    if self._lengte(rg[:mid], r, gr) <= breed:
                        lo = mid
                    else:
                        hi = mid - 1
                uit.append(rg[:lo])
                rg = rg[lo:]
            uit.append(rg)
        return uit

    # -- de verschuiving: F(y) rekt vlakken, Fs(y) verschuift vaste onderdelen
    def F(self, y):
        t = y
        for a, b, d in self.events:
            t += d * (1.0 if y >= b else (0.0 if y <= a else (y - a) / max(b - a, 1e-6)))
        return t

    def Fs(self, y):
        return sum(d for a, b, d in self.events if b <= y + 0.5)

    # -- tekenen
    def teken(self):
        self.indeling()
        H = int(min(MAX_HOOGTE, max(1, math.ceil(self.F(self.h)))))
        self.im = Image.new("L", (self.b, H), 255)
        self.d = ImageDraw.Draw(self.im)
        for e in self.delen:
            if e.weg:
                continue
            rep = next((w for w in e.wortels if w.soort == "producten" and id(w) in self.rep), None)
            if rep is not None:
                x0, y0, x1, y1 = rep.bbox()
                dy = self.Fs(y0)
                for h, uit in self.rep[id(rep)]:
                    self._teken_een(e, dy, uit.get(id(e)), 0.0)
                    dy += h
                continue
            dy = self.Fs(e.y0)
            if "midden" in e.tokens:  # blijft halverwege staan als wat ernaast staat hoger wordt (bijvoorbeeld door extra productregels)
                dy += 0.5 * sum(d for a, b, d in self.events if d > 0 and a < e.y1 and b > e.y0 + 0.5)
            elif "onder" in e.tokens:  # blijft aan de onderkant van een kader hangen
                dy = self.F(e.y1) - e.y1
            self._teken_een(e, dy, self.tekst_uit.get(id(e)), 1.0)
        return self.im

    def _teken_een(self, e, dy, uit, stretch):
        if e.soort == "tekst":
            self._teken_tekst(e, dy, uit)
        elif e.soort == "vorm" or e.soort == "rechthoek":
            f = (lambda y: y + dy) if (e.vast or not stretch) else self.F
            self._teken_vorm(e, f)
        elif e.soort == "plaatje" or e.soort == "slot":
            self._teken_plaatje(e, dy)

    def _masker(self, x0, y0, x1, y1):
        X0, Y0 = max(0, int(math.floor(x0)) - 1), max(0, int(math.floor(y0)) - 1)
        X1, Y1 = min(self.b, int(math.ceil(x1)) + 1), min(self.im.size[1], int(math.ceil(y1)) + 1)
        if X1 <= X0 or Y1 <= Y0:
            return None
        return X0, Y0, X1 - X0, Y1 - Y0

    def _zet(self, kader, masker, grijs, alfa):
        x, y, w, h = kader
        m = masker.resize((w, h), Image.BOX)
        if alfa < 0.999:
            m = m.point(lambda v: int(v * alfa))
        self.im.paste(grijs, (x, y), m)

    def _teken_vorm(self, e, f):
        if e.soort == "rechthoek":
            x0, y0, x1, y1, rx, ry = e.rect
            y0, y1 = f(y0), f(y1)
            subs = [(_afgerond(x0, y0, x1, y1, rx, ry), True)]
        else:
            subs = [([(x, f(y)) for x, y in p], c) for p, c in e.subs]
        xs = [x for p, _ in subs for x, _ in p]
        ys = [y for p, _ in subs for _, y in p]
        pad = e.dikte / 2 + 1
        kader = self._masker(min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)
        if kader is None:
            return
        ox, oy, w, h = kader
        if e.fill is not None:
            m = Image.new("L", (w * SS, h * SS), 0)
            for p, _ in subs:
                if len(p) < 3:
                    continue
                s = Image.new("L", m.size, 0)
                ImageDraw.Draw(s).polygon([((x - ox) * SS, (y - oy) * SS) for x, y in p], fill=255)
                m = ImageChops.difference(m, s)
            self._zet(kader, m, e.fill, e.alfa_v)
        if e.streek is not None and e.dikte > 0:
            m = Image.new("L", (w * SS, h * SS), 0)
            dm = ImageDraw.Draw(m)
            br = max(1, int(round(e.dikte * SS)))
            for p, gesloten in subs:
                lijn = p + [p[0]] if gesloten else p
                for stuk in _streepjes(lijn, [v for v in e.dash]) if e.dash else [lijn]:
                    pts = [((x - ox) * SS, (y - oy) * SS) for x, y in stuk]
                    dm.line(pts, fill=255, width=br, joint="curve")
                    if e.kap == "round":
                        for qx, qy in (pts[0], pts[-1]):
                            dm.ellipse((qx - br / 2, qy - br / 2, qx + br / 2, qy + br / 2), fill=255)
            self._zet(kader, m, e.streek, e.alfa_s)

    def _teken_tekst(self, e, dy, uit):
        if uit is None:  # vaste tekst: de ontwerpregels zoals getekend
            uit = [(i, [r["t"]], r["gr"], 0.0) for i, r in enumerate(e.regels)]
        verschuiving = 0.0
        for i, stukken, gr, inspring in uit:
            r = e.regels[i]
            stap = r["stap"] * gr / r["gr"]  # kleinere letters, kleinere regelafstand
            for k, s in enumerate(stukken):
                kl = OPKLIM * (r["gr"] - gr)  # krimpt de tekst, dan blijft de bovenkant van de regel staan
                self._schrijf(s, r, r["x"] + (inspring if k and r["anker"] == "start" else 0.0), r["y"] + dy + verschuiving + k * stap - kl, gr)
            verschuiving += (len(stukken) - 1) * stap

    def _schrijf(self, s, r, x, y, gr):
        if not s.strip():
            return
        f = self._font(r, gr)
        v = r["kleur"] if r["kleur"] is not None else 0
        a = {"start": "ls", "middle": "ms", "end": "rs"}.get(r["anker"], "ls")
        if r.get("ls"):
            tot = sum(f.getlength(c) + r["ls"] for c in s) - r["ls"]
            cx = x if a == "ls" else (x - tot / 2 if a == "ms" else x - tot)
            for c in s:
                self.d.text((cx, y), c, font=f, fill=v, anchor="ls")
                cx += f.getlength(c) + r["ls"]
        else:
            self.d.text((x, y), s, font=f, fill=v, anchor=a)

    def _teken_plaatje(self, e, dy):
        w, h = int(round(e.x1 - e.x0)), int(round(e.y1 - e.y0))
        if w < 1 or h < 1:
            return
        if e.soort == "slot":
            if e.slot == "logo":
                im = self.logo
                if im is None:
                    return
                s = min(w / im.size[0], h / im.size[1], 99.0 if "opschalen" in e.tokens else 1.0)
                im = im.resize((max(1, int(im.size[0] * s)), max(1, int(im.size[1] * s))), Image.LANCZOS)
            else:
                im = self.qr_fn(self.data.get("qr", ""), min(w, h))  # de QR-code vult het vak zo groot mogelijk (hele stippen per blokje)
                if im.size[0] > min(w, h):
                    s = min(w, h)
                    im = im.resize((s, s), Image.NEAREST)
        else:
            im = e.im
            if im is None:
                return
            im = im.resize((w, h), Image.LANCZOS)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            ach = Image.new("RGBA", im.size, (255, 255, 255, 255))
            im = Image.alpha_composite(ach, im)
        im = im.convert("L")
        px, py = e.x0 + (w - im.size[0]) / 2, e.y0 + dy + (h - im.size[1]) / 2
        if e.soort == "slot":  # logo: bovenaan en in het midden; QR: rechtsboven
            px, py = (e.x1 - im.size[0] if e.slot == "qr" else px), e.y0 + dy
        self.im.paste(im, (int(round(px)), int(round(py))))


def teken(svg, data, fonts, logo=None, qr=None):
    """Tekent een SVG-sjabloon. data, fonts, logo en qr zoals bij bonlayout.teken. Geeft een afbeelding (modus L) van 696 stippen breed."""
    return _Tekenaar(svg, data, fonts, logo, qr).teken()


def controleer(svg):
    """True als dit er als een bruikbare SVG uitziet (groot genoeg, goed gevormd)."""
    if not isinstance(svg, str) or len(svg) > 3_000_000 or "<svg" not in svg:
        return False
    try:
        _Tekenaar(svg, {}, lambda s, g: __import__("PIL.ImageFont", fromlist=["x"]).load_default(), None, None)
    except Exception:
        return False
    return True


# ---------------------------------------------------------------- zelf proberen: python3 bonsvg.py ontwerp.svg voorbeeld.png [paid|unpaid]
def _voorbeeld_fonts():
    import os
    from PIL import ImageFont
    hier = os.path.dirname(os.path.abspath(__file__))
    mappen = [os.environ.get("BON_FONTS", ""), os.path.join(hier, "fonts"), os.path.join(hier, "..", "windows-bonprinter", "fonts"),
              "/usr/share/fonts/truetype/dejavu", "C:\\Windows\\Fonts"]
    namen = {"sansvet": ["DejaVuSans-Bold.ttf"], "sans": ["DejaVuSans.ttf"], "serif": ["DejaVuSerif-Bold.ttf", "DejaVuSans-Bold.ttf"],
             "smal": ["DejaVuSerifCondensed-Bold.ttf", "DejaVuSerif-Bold.ttf", "DejaVuSans-Bold.ttf"]}

    def fonts(soort, grootte):
        for n in namen[soort]:
            for m in mappen:
                if m and os.path.exists(os.path.join(m, n)):
                    return ImageFont.truetype(os.path.join(m, n), grootte)
        return ImageFont.load_default(grootte)
    return fonts


def _voorbeeld_data(betaald):
    items = [{"name": "Oliebol", "qty": 30}, {"name": "Krenten/rozijnenbol", "qty": 12}, {"name": "Appelbeignet", "qty": 8}]
    return {"bedrijf": "Arnolds Fun & Foods", "nr": "K12", "voet": "Uw nummer verschijnt op het scherm bij Klaar. Dit is een wachtnummer, geen kassabon.", "tijd": "14:05",
            "id": 17, "dag": "do 31 dec", "naam": "Jane Doe", "qr": "https://voorbeeld.nl/?o=1", "zak": "1/3", "zakken": True, "betaald": betaald,
            "opmerking": "Graag niet te donker gebakken, bedankt!\n- Oliebol: 6 per zakje", "tip_aanwezig": True, "tip_banner": "Bij voorkeur niet in de magnetron",
            "tip": "U kunt de oliebollen en krentenbollen opwarmen in een voorverwarmde heteluchtoven op 160 graden gedurende 5 tot 8 minuten.",
            "groet1": "Gelukkig", "groet2": "2027", "groet3": "Arnolds Fun & Foods", "logo": False, "items": items}


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3:
        print("Gebruik: python3 bonsvg.py ontwerp.svg voorbeeld.png [onbetaald]")
        sys.exit(1)
    from PIL import ImageDraw as _D
    data = _voorbeeld_data(not (len(sys.argv) > 3 and sys.argv[3].startswith("onbet")))

    def _qr(tekst, doel=0):
        im = Image.new("L", (29, 29), 255)
        _D.Draw(im).rectangle((0, 0, 6, 6), fill=0)
        _D.Draw(im).rectangle((22, 0, 28, 6), fill=0)
        _D.Draw(im).rectangle((0, 22, 6, 28), fill=0)
        return im
    with open(sys.argv[1], encoding="utf-8") as _f:
        uit = teken(_f.read(), data, _voorbeeld_fonts(), None, _qr)
    uit.save(sys.argv[2])
    print("Klaar: %d x %d stippen" % uit.size)
