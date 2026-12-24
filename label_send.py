"""Stuurt labels naar de Brother QL-570.

Op Windows gaat de opdracht als RAW-data via de printerwachtrij van het Windows-stuurprogramma (u hoeft dus geen
ander stuurprogramma te installeren en P-touch Editor blijft werken). De afbeeldingen worden omgezet naar de
rasteropdrachten van de QL-serie met het pakket brother_ql, met een snee na elk etiket.

Copyright (C) Arnolds Fun & Foods. Licentie: AGPL-3.0.
"""
import ctypes
import sys
import threading

MODEL = "QL-570"
ETIKET = "62"  # 62 = doorlopend 62 mm = DK-22205
PER_OPDRACHT = 10  # zoveel labels per afdrukopdracht, zodat een fout halverwege niet alles tegenhoudt


def instructies(afbeeldingen):
    """Rasteropdracht voor de printer: een snee na elk etiket."""
    from brother_ql.conversion import convert
    from brother_ql.raster import BrotherQLRaster

    qlr = BrotherQLRaster(MODEL)
    qlr.exception_on_warning = True
    return convert(qlr, [im.convert("RGB") for im in afbeeldingen], label=ETIKET, rotate="0", threshold=70.0, dither=False,
                   compress=False, red=False, dpi_600=False, hq=True, cut=True)


# --- Windows: RAW via de printerwachtrij (winspool.drv), zonder extra pakketten ---
class _DOC_INFO_1(ctypes.Structure):
    _fields_ = [("pDocName", ctypes.c_wchar_p), ("pOutputFile", ctypes.c_wchar_p), ("pDatatype", ctypes.c_wchar_p)]


class _PRINTER_INFO_4(ctypes.Structure):
    _fields_ = [("pPrinterName", ctypes.c_wchar_p), ("pServerName", ctypes.c_wchar_p), ("Attributes", ctypes.c_uint32)]


def _winspool():
    w = ctypes.WinDLL("winspool.drv", use_last_error=True)
    w.OpenPrinterW.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p]
    w.StartDocPrinterW.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p]
    w.StartPagePrinter.argtypes = [ctypes.c_void_p]
    w.WritePrinter.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)]
    w.EndPagePrinter.argtypes = [ctypes.c_void_p]
    w.EndDocPrinter.argtypes = [ctypes.c_void_p]
    w.ClosePrinter.argtypes = [ctypes.c_void_p]
    w.EnumPrintersW.argtypes = [ctypes.c_uint32, ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_uint32)]
    w.GetDefaultPrinterW.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_uint32)]
    return w


def _fout(tekst):
    code = ctypes.get_last_error() if hasattr(ctypes, "get_last_error") else 0
    return OSError("%s (Windows-foutcode %s)" % (tekst, code))


def stuur_windows(printer, data, naam="Label", lib=None):
    """Verstuurt bytes als RAW-opdracht naar de Windows-printer met deze naam."""
    w = lib or _winspool()
    h = ctypes.c_void_p()
    if not w.OpenPrinterW(printer, ctypes.byref(h), None):
        raise _fout("Printer '%s' niet gevonden of niet bereikbaar" % printer)
    try:
        di = _DOC_INFO_1(naam, None, "RAW")
        if not w.StartDocPrinterW(h, 1, ctypes.byref(di)):
            raise _fout("De printer wil de opdracht niet aannemen")
        try:
            w.StartPagePrinter(h)
            pos = 0
            while pos < len(data):
                stuk = data[pos:pos + 65536]
                buf = ctypes.create_string_buffer(stuk, len(stuk))
                geschreven = ctypes.c_uint32(0)
                if not w.WritePrinter(h, buf, len(stuk), ctypes.byref(geschreven)) or geschreven.value == 0:
                    raise _fout("Schrijven naar de printer mislukt")
                pos += geschreven.value
            w.EndPagePrinter(h)
        finally:
            w.EndDocPrinter(h)
    finally:
        w.ClosePrinter(h)


def printers_windows(lib=None):
    """Namen van de geinstalleerde printers (Windows)."""
    w = lib or _winspool()
    flags = 2 | 4  # PRINTER_ENUM_LOCAL | PRINTER_ENUM_CONNECTIONS
    nodig, aantal = ctypes.c_uint32(0), ctypes.c_uint32(0)
    w.EnumPrintersW(flags, None, 4, None, 0, ctypes.byref(nodig), ctypes.byref(aantal))
    if nodig.value == 0:
        return []
    buf = ctypes.create_string_buffer(nodig.value)
    if not w.EnumPrintersW(flags, None, 4, buf, nodig.value, ctypes.byref(nodig), ctypes.byref(aantal)):
        return []
    arr = (_PRINTER_INFO_4 * aantal.value).from_buffer(buf)
    return sorted(p.pPrinterName for p in arr if p.pPrinterName)


def standaard_printer_windows(lib=None):
    w = lib or _winspool()
    n = ctypes.c_uint32(0)
    w.GetDefaultPrinterW(None, ctypes.byref(n))
    if n.value == 0:
        return ""
    buf = ctypes.create_unicode_buffer(n.value)
    return buf.value if w.GetDefaultPrinterW(buf, ctypes.byref(n)) else ""


def lijst_printers():
    if sys.platform.startswith("win"):
        try:
            return printers_windows()
        except Exception:
            return []
    return []


def kies_printer(opgeslagen=""):
    """De opgeslagen printer, anders een printer met QL-570 in de naam, anders de standaardprinter."""
    namen = lijst_printers()
    if opgeslagen and (not namen or opgeslagen in namen):
        return opgeslagen
    for n in namen:
        if "QL-570" in n.upper() or "QL570" in n.upper():
            return n
    if sys.platform.startswith("win"):
        try:
            return standaard_printer_windows()
        except Exception:
            return ""
    return opgeslagen


SLOT = threading.Lock()  # een afdruk tegelijk: de kraambonnen en de handmatige labels delen de printer


def stuur(printer, afbeeldingen, voortgang=None):
    with SLOT:
        _stuur(printer, afbeeldingen, voortgang)


def _stuur(printer, afbeeldingen, voortgang=None):
    """Print de afbeeldingen (elk een etiket, met snee). printer = Windows-printernaam, 'usb://0x04f9:0x2028' (Linux/Mac) of 'bestand:PAD' (alleen opslaan)."""
    totaal = len(afbeeldingen)
    for start in range(0, totaal, PER_OPDRACHT):
        stuk = afbeeldingen[start:start + PER_OPDRACHT]
        data = instructies(stuk)
        if printer.startswith("bestand:"):
            with open(printer[8:], "ab") as f:
                f.write(data)
        elif printer.startswith("usb://"):
            from brother_ql.backends.helpers import send
            res = send(data, printer, backend_identifier="pyusb", blocking=True)
            if not res.get("did_print"):
                raise RuntimeError("printer meldt: niet geprint (%s)" % (res.get("printer_state") or res.get("outcome") or "onbekend"))
        elif sys.platform.startswith("win"):
            stuur_windows(printer, data, "Label %d-%d" % (start + 1, start + len(stuk)))
        else:
            raise RuntimeError("Afdrukken kan alleen op Windows, of met een usb://-adres of bestand:PAD als printer.")
        if voortgang:
            voortgang(min(totaal, start + len(stuk)), totaal)
