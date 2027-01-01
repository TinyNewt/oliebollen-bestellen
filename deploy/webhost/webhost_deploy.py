#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Zet de bestelsite op de webhost (SFTP of FTPS) en maakt daarvoor een back-up van de database.

Gebruik (meestal via de GitHub-workflow "Site op de webhost zetten"):
    python deploy/webhost/webhost_deploy.py --modus controle   alleen kijken wat er zou veranderen, er wordt niets geschreven
    python deploy/webhost/webhost_deploy.py --modus live       back-up van de database, daarna de site bijwerken, daarna een test
    python deploy/webhost/webhost_deploy.py --modus backup     alleen een back-up van de database
    python deploy/webhost/webhost_deploy.py --lijst            toont welke bestanden naar de webhost gaan

Instellingen komen uit omgevingsvariabelen (in GitHub: secrets en variables, zie docs/webhost-deploy.md):
    DEPLOY_HOST, DEPLOY_USER, DEPLOY_PASS      verplicht (secrets)
    DEPLOY_PROTOCOL   sftp (standaard) of ftps
    DEPLOY_PORT       standaard 22 (sftp) of 21 (ftps)
    DEPLOY_DIR        map op de webhost, standaard public_html/bestel
    DEPLOY_HOSTKEY    vaste hostsleutel (SHA256:... of een regel uit known_hosts); leeg = onthouden en tonen
    SITE_URL          adres van de site voor de controles, standaard https://bestel.arnoldsfunenfoods.nl
    DEPLOY_BACKUPS    aantal back-ups dat bewaard blijft (standaard 30)

Veiligheid: config.php en alles in data/ (behalve data/.htaccess) worden nooit geschreven of gewist, er wordt niets
verwijderd dat niet door dit script zelf is gemaakt, en bestanden worden eerst onder een tijdelijke naam geupload.
"""
import argparse
import base64
import hashlib
import io
import json
import os
import posixpath
import re
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone

UITGESLOTEN_MAPPEN = ("linux-bonprinter/", "windows-bonprinter/", "linux-omroep/", "windows-omroep/", "pi-installatie/", ".github/", "docs/", "deploy/")
UITGESLOTEN_BESTANDEN = {"LICENSE", "README.md", ".gitignore", ".dockerignore", "config.example.php"}  # het voorbeeld hoort bij de code, niet op de webhost
DB = "data/orders.sqlite"
MAP_BACKUP = "data/backups"
RE_DB = re.compile(r"^orders-\d{8}-\d{6}\.sqlite$")
RE_OUD = re.compile(r"^site-vorige-\d{8}-\d{6}\.zip$")
LAATST = ("api.php", "index.html", ".htaccess")  # deze bestanden gaan als laatste, zodat de site pas omschakelt als de rest er staat
TIJDELIJK = ".deploy-tmp"
# Bestanden die vroeger bij de site hoorden en nu nergens meer worden gebruikt. Alleen deze namen worden van de webhost
# verwijderd (na een kopie in de zip met vorige versies), nooit iets anders.
VEROUDERD = (
    "config.example.php",  # werd per ongeluk meegestuurd; de echte config.php blijft ongemoeid
    "templates/site/zak-weetjes.txt",  # kort op de webhost gestaan; de zakpagina gebruikt nu een vast blok
    "templates/bon/bon-kraam.json",
    "templates/bon/bon-label.json",
    "templates/bon/bon-sticker.json",
    "templates/bon/voorbeeld/bon-kraam.svg",
    "templates/bon/voorbeeld/bon-label.svg",
    "templates/bon/voorbeeld/bon-sticker.svg",
    "templates/site/klantscherm-melding-5-weetjes.html",
    "templates/site/klantscherm-voorbestelling.html",
    # de klantschermteksten staan sinds kort in templates/klantscherm/; de kopieen in templates/site/ doen niets meer
    "templates/site/klantscherm-onderaan.html",
    "templates/site/klantscherm-onderaan-telaat.html",
    "templates/site/klantscherm-rechts.html",
    "templates/site/klantscherm-telaat-kraam.html",
    "templates/site/klantscherm-telaat-online.html",
) + tuple("templates/site/klantscherm-melding-%s.html" % n for n in (
    "1-afhalen", "2-koffie", "3-draaiorgel", "4-nieuwjaar", "5-opwarmen", "6-weetjes-geschiedenis", "7-weetjes-oudjaar",
    "8-weetjes-bakken", "9-weetjes-calorieen", "10-weetjes-krenten", "11-weetjes-wereld", "12-weetjes-donut",
    "13-weetjes-cijfers",
)) + (
    # melding over calorieen is uit het klantscherm gehaald
    "templates/klantscherm/klantscherm-melding-9-weetjes-calorieen.html",
    # uit eerdere zips: uitleg die niet op de webhost hoort
    "README.md",
    "docs/kiosk.md",
    # kijkscherm heette eerst kiosk
    "kiosk.html",
    "assets/js/kiosk.js",
    "assets/css/kiosk.css",
    # de omroep-bediening is een venster in /kraam geworden (eerst een eigen pagina)
    "omroep.html",
    "assets/css/omroep.css",
    "private/js/omroep.js",
    "docs/klantscherm-opwarmen.png",
    "docs/klantscherm-weetjes.png",
)


class Fout(Exception):
    pass


# ---------------------------------------------------------------- doelen (waar de site heen gaat)

class Doel:
    """Alle paden zijn relatief aan de map van de site op de webhost, met / als scheidingsteken."""

    def lees(self, pad):
        raise NotImplementedError

    def schrijf(self, pad, data):
        raise NotImplementedError

    def lijst(self, pad):
        raise NotImplementedError

    def verwijder(self, pad):
        raise NotImplementedError

    def sluit(self):
        pass


class Lokaal(Doel):
    """Een map op deze computer (voor de tests)."""

    def __init__(self, root):
        self.root = root

    def _p(self, pad):
        return os.path.join(self.root, *pad.split("/"))

    def lees(self, pad):
        try:
            with open(self._p(pad), "rb") as f:
                return f.read()
        except (FileNotFoundError, NotADirectoryError):
            return None

    def schrijf(self, pad, data):
        p = self._p(pad)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + TIJDELIJK
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, p)

    def lijst(self, pad):
        try:
            return sorted(os.listdir(self._p(pad)))
        except (FileNotFoundError, NotADirectoryError):
            return []

    def verwijder(self, pad):
        os.remove(self._p(pad))


class Sftp(Doel):
    def __init__(self, host, port, gebruiker, wachtwoord, root, hostsleutel="", log=print):
        import paramiko
        self.root = root.strip("/") if not root.startswith("/") else root.rstrip("/")
        sock = socket.create_connection((host, port), timeout=30)
        self.transport = paramiko.Transport(sock)
        self.transport.banner_timeout = 30
        self.transport.start_client(timeout=30)
        sleutel = self.transport.get_remote_server_key()
        vingerafdruk = "SHA256:" + base64.b64encode(hashlib.sha256(sleutel.asbytes()).digest()).decode().rstrip("=")
        if hostsleutel:
            if not _hostsleutel_klopt(hostsleutel, sleutel, vingerafdruk):
                self.transport.close()
                raise Fout("De hostsleutel van de webhost is anders dan DEPLOY_HOSTKEY. Er wordt niets verstuurd (ook geen wachtwoord). "
                           "Gevonden sleutel: " + vingerafdruk)
        else:
            log("Let op: DEPLOY_HOSTKEY is niet ingesteld. Hostsleutel van de webhost: " + vingerafdruk
                + "\n  Zet deze waarde als variable DEPLOY_HOSTKEY in GitHub om ervoor te zorgen dat u altijd met dezelfde server praat.")
        try:
            self.transport.auth_password(gebruiker, wachtwoord)
        except paramiko.AuthenticationException:
            self.transport.close()
            raise Fout("Inloggen op de webhost is mislukt (gebruikersnaam of wachtwoord onjuist).")
        self.sftp = paramiko.SFTPClient.from_transport(self.transport)

    def _p(self, pad):
        return posixpath.join(self.root, pad) if self.root else pad

    def lees(self, pad):
        try:
            with self.sftp.open(self._p(pad), "rb") as f:
                try:
                    f.prefetch()  # sneller voor grotere bestanden zoals de database
                except (IOError, OSError):
                    pass
                return f.read()
        except (FileNotFoundError, IOError, OSError) as e:
            if isinstance(e, FileNotFoundError) or getattr(e, "errno", None) == 2:
                return None  # bestaat niet
            raise

    def _mkdirs(self, map_):
        delen = [d for d in self._p(map_).split("/")]
        pad = "/" if self._p(map_).startswith("/") else ""
        for d in delen:
            if not d:
                continue
            pad = posixpath.join(pad, d) if pad else d
            try:
                self.sftp.stat(pad)
            except (FileNotFoundError, IOError, OSError):
                self.sftp.mkdir(pad)

    def schrijf(self, pad, data):
        doel = self._p(pad)
        self._mkdirs(posixpath.dirname(pad))
        tmp = doel + TIJDELIJK
        with self.sftp.open(tmp, "wb") as f:
            f.write(data)
        try:
            self.sftp.posix_rename(tmp, doel)
        except (IOError, OSError):
            try:
                self.sftp.remove(doel)
            except (IOError, OSError):
                pass
            self.sftp.rename(tmp, doel)

    def lijst(self, pad):
        try:
            return sorted(self.sftp.listdir(self._p(pad)))
        except (FileNotFoundError, IOError, OSError):
            return []

    def verwijder(self, pad):
        self.sftp.remove(self._p(pad))

    def sluit(self):
        try:
            self.sftp.close()
            self.transport.close()
        except Exception:
            pass


def _hostsleutel_klopt(vast, sleutel, vingerafdruk):
    """vast = 'SHA256:...' of een regel uit known_hosts ('host ssh-ed25519 AAAA...'), of alleen 'ssh-ed25519 AAAA...'."""
    vast = vast.strip()
    if vast.startswith("SHA256:"):
        return vast.rstrip("=") == vingerafdruk
    delen = vast.split()
    b64 = sleutel.get_base64()
    return any(d == b64 for d in delen)


class Ftps(Doel):
    def __init__(self, host, port, gebruiker, wachtwoord, root, tls=True):
        import ftplib
        import ssl
        self.ftplib = ftplib
        self.root = root.strip("/") if not root.startswith("/") else root.rstrip("/")
        # met controle van het certificaat: anders kan iemand tussen GitHub en de webhost het wachtwoord onderscheppen
        self.ftp = ftplib.FTP_TLS(context=ssl.create_default_context()) if tls else ftplib.FTP()
        self.ftp.encoding = "utf-8"
        try:
            self.ftp.connect(host, port, timeout=40)
            if tls:
                self.ftp.auth()
            self.ftp.login(gebruiker, wachtwoord)
        except ssl.SSLCertVerificationError as e:
            raise Fout("Het certificaat van de webhost klopt niet met de servernaam %s (%s). Er is niets verstuurd." % (host, e.verify_message))
        except ftplib.error_perm:
            raise Fout("Inloggen op de webhost is mislukt (gebruikersnaam of wachtwoord onjuist).")
        if tls:
            self.ftp.prot_p()
        self.ftp.voidcmd("TYPE I")

    def _p(self, pad):
        return posixpath.join(self.root, pad) if self.root else pad

    def lees(self, pad):
        buf = io.BytesIO()
        try:
            self.ftp.retrbinary("RETR " + self._p(pad), buf.write)
        except self.ftplib.error_perm as e:
            if str(e).startswith("550"):
                return None
            raise
        return buf.getvalue()

    def _mkdirs(self, map_):
        pad = "/" if self._p(map_).startswith("/") else ""
        for d in self._p(map_).split("/"):
            if not d:
                continue
            pad = posixpath.join(pad, d) if pad else d
            try:
                self.ftp.mkd(pad)
            except self.ftplib.error_perm:
                pass  # bestaat al

    def schrijf(self, pad, data):
        doel = self._p(pad)
        self._mkdirs(posixpath.dirname(pad))
        tmp = doel + TIJDELIJK
        self.ftp.storbinary("STOR " + tmp, io.BytesIO(data))
        try:
            self.ftp.rename(tmp, doel)
        except self.ftplib.error_perm:
            self.ftp.delete(doel)
            self.ftp.rename(tmp, doel)

    def lijst(self, pad):
        try:
            return sorted(posixpath.basename(n.rstrip("/")) for n in self.ftp.nlst(self._p(pad)))
        except self.ftplib.error_perm:
            return []

    def verwijder(self, pad):
        self.ftp.delete(self._p(pad))

    def sluit(self):
        try:
            self.ftp.quit()
        except Exception:
            pass


# ---------------------------------------------------------------- welke bestanden gaan mee

def verboden(pad):
    """Wat het script nooit schrijft, wat er ook in de bronmap staat."""
    return pad == "config.php" or (pad.startswith("data/") and pad != "data/.htaccess") or pad.endswith(TIJDELIJK)


def serverbestanden(bron):
    """Bestanden van de repo die op de webhost horen (git ls-files, of de hele map als dit geen git-map is)."""
    try:
        uit = subprocess.run(["git", "-C", bron, "ls-files", "-z"], capture_output=True, check=True).stdout
        paden = [p for p in uit.decode("utf-8").split("\0") if p]
    except (OSError, subprocess.CalledProcessError):
        paden = []
        for dirpad, _, namen in os.walk(bron):
            for n in namen:
                paden.append(os.path.relpath(os.path.join(dirpad, n), bron).replace(os.sep, "/"))
    uit = []
    for p in paden:
        if p in UITGESLOTEN_BESTANDEN or p.startswith(UITGESLOTEN_MAPPEN) or verboden(p):
            continue
        if os.path.isfile(os.path.join(bron, *p.split("/"))):
            uit.append(p)
    return sorted(uit, key=lambda p: (p in LAATST, p))


# ---------------------------------------------------------------- back-up van de database

def _controle_db(pad):
    """Opent de kopie en controleert hem. Geeft (ok, tekst)."""
    con = sqlite3.connect(pad)
    try:
        r = con.execute("pragma integrity_check").fetchall()
        if r != [("ok",)]:
            return False, "integrity_check: " + "; ".join(str(x[0]) for x in r[:3])
        n = con.execute("select count(*) from sqlite_master where type='table'").fetchone()[0]
        if n == 0:
            return False, "de database bevat geen tabellen"
        try:
            b = con.execute("select count(*) from orders").fetchone()[0]
        except sqlite3.Error:
            b = None
        return True, b
    finally:
        con.close()


def maak_backup(doel, stempel, bewaar, log=print):
    """Haalt de database van de webhost, controleert hem en zet een schone, losse kopie in data/backups/.
    Geeft de naam van de back-up of None als er (nog) geen database is."""
    if doel.lees(DB) is None:
        return None
    laatste = "onbekend"
    for poging in range(1, 4):
        with tempfile.TemporaryDirectory() as t:
            hoofd = os.path.join(t, "orders.sqlite")
            for ext in ("", "-wal", "-shm"):
                data = doel.lees(DB + ext)
                if data is not None:
                    with open(hoofd + ext, "wb") as f:
                        f.write(data)
            try:
                ok, info = _controle_db(hoofd)
            except sqlite3.Error as e:
                ok, info = False, "kan de kopie niet openen: %s" % e
            if ok:
                schoon = os.path.join(t, "schoon.sqlite")
                con = sqlite3.connect(hoofd)
                try:
                    con.execute("vacuum into ?", (schoon,))
                finally:
                    con.close()
                ok2, info2 = _controle_db(schoon)
                if ok2:
                    naam = "orders-%s.sqlite" % stempel
                    with open(schoon, "rb") as f:
                        gegevens = f.read()
                    doel.schrijf("%s/%s" % (MAP_BACKUP, naam), gegevens)
                    if doel.lees("%s/%s" % (MAP_BACKUP, naam)) != gegevens:
                        raise Fout("De back-up is niet goed aangekomen op de webhost (inhoud wijkt af). Er is niets bijgewerkt.")
                    log("Back-up gemaakt: %s/%s (%d bytes%s)" % (MAP_BACKUP, naam, len(gegevens),
                                                                  ", %s bestellingen" % info2 if info2 is not None else ""))
                    opruimen(doel, RE_DB, bewaar, naam, log)
                    return naam
                info = "de schone kopie klopt niet: %s" % info2
            laatste = info
        time.sleep(0.5 * poging)
    raise Fout("De database op de webhost kon niet goed worden gekopieerd (%s). Er is niets bijgewerkt." % laatste)


def opruimen(doel, patroon, bewaar, behoud, log=print):
    """Houdt de nieuwste `bewaar` bestanden met dit naampatroon; andere bestanden blijven altijd staan."""
    namen = sorted(n for n in doel.lijst(MAP_BACKUP) if patroon.match(n))
    if bewaar <= 0:
        return
    for n in namen[:-bewaar]:
        if n != behoud:
            doel.verwijder("%s/%s" % (MAP_BACKUP, n))
            log("Oude back-up verwijderd: %s" % n)


# ---------------------------------------------------------------- controles via de website

def web_haal(url, aantal=16):
    """(status, eerste bytes), of (None, b'') als de site niet bereikbaar is."""
    req = urllib.request.Request(url, headers={"User-Agent": "oliebollen-deploy"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, r.read(aantal)
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception:
        return None, b""


def controleer_afscherming(doel, site, naam, log=print):
    """De back-up en de database mogen niet via het web te downloaden zijn. Zo wel: back-up weghalen en stoppen."""
    site = site.rstrip("/")
    for url in ("%s/%s/%s" % (site, MAP_BACKUP, naam), "%s/%s" % (site, DB)):
        status, kop = web_haal(url)
        if status is None:
            doel.verwijder("%s/%s" % (MAP_BACKUP, naam))
            raise Fout("De site (%s) is niet bereikbaar, dus ik kan niet controleren of de back-up afgeschermd is. "
                       "De nieuwe back-up is weer verwijderd en er is niets bijgewerkt." % site)
        if kop.startswith(b"SQLite format 3"):
            doel.verwijder("%s/%s" % (MAP_BACKUP, naam))
            raise Fout("GEVAAR: %s is via het web te downloaden! Controleer data/.htaccess en de instellingen van de webserver. "
                       "De nieuwe back-up is weer verwijderd en er is niets bijgewerkt." % url)
    log("Controle: de database en de back-ups zijn niet via het web te downloaden.")


def smoke_test(site, log=print):
    url = site.rstrip("/") + "/api/config"
    laatste = ""
    for poging in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "oliebollen-deploy"})
            with urllib.request.urlopen(req, timeout=25) as r:
                js = json.loads(r.read().decode("utf-8"))
                if r.status == 200 and isinstance(js, dict) and "brand" in js:
                    log("Test na het bijwerken: %s antwoordt goed." % url)
                    return
                laatste = "onverwacht antwoord"
        except Exception as e:
            laatste = str(e)
        time.sleep(3)
    raise Fout("Test na het bijwerken mislukt voor %s (%s). De site is wel bijgewerkt; de vorige versies van de gewijzigde "
               "bestanden staan in data/backups/ (site-vorige-*.zip) en de database-back-up ook." % (url, laatste))


# ---------------------------------------------------------------- het bijwerken zelf

def onbekende_bestanden(doel, bestanden, map_="", diepte=0):
    """Bestanden op de webhost die niet in de repo staan (alleen om te melden; data/ en config.php tellen niet mee)."""
    bekend = set(bestanden)
    uit = []
    for n in doel.lijst(map_):
        pad = (map_ + "/" + n) if map_ else n
        if n in (".", "..") or n.endswith(TIJDELIJK) or pad == "config.php" or pad == "data" or pad in bekend:
            continue
        if diepte < 6 and doel.lijst(pad):
            uit.extend(onbekende_bestanden(doel, bestanden, pad, diepte + 1))
        elif not verboden(pad) and pad not in VEROUDERD and not any(v.startswith(pad + "/") for v in VEROUDERD):  # laatste: lege map waar alleen verouderde bestanden in stonden
            uit.append(pad)
    return uit


def maak_plan(doel, bron, bestanden):
    nieuw, gewijzigd, gelijk, oud = [], [], [], {}
    for p in bestanden:
        with open(os.path.join(bron, *p.split("/")), "rb") as f:
            nu = f.read()
        was = doel.lees(p)
        if was is None:
            nieuw.append((p, nu))
        elif was == nu:
            gelijk.append(p)
        else:
            gewijzigd.append((p, nu))
            oud[p] = was
    return nieuw, gewijzigd, gelijk, oud


def uitvoeren(doel, cfg, modus, bron, stempel, log=print):
    if doel.lees("config.php") is None and not cfg.get("nieuw"):
        raise Fout("In de map '%s' op de webhost staat geen config.php. Dit lijkt niet uw site, dus er is niets gedaan. "
                   "Controleer DEPLOY_DIR." % cfg.get("map", "?"))
    site = cfg.get("site", "")
    webcheck = cfg.get("webcheck", True)
    if webcheck and not site and modus != "controle":
        raise Fout("SITE_URL ontbreekt: zonder het adres van de site kan ik niet controleren of de back-up afgeschermd is.")
    bewaar = int(cfg.get("bewaar", 30))
    regels = []

    def meld(t):
        log(t)
        regels.append(t)

    if modus == "backup":
        naam = maak_backup(doel, stempel, bewaar, meld)
        if naam is None:
            raise Fout("Er staat nog geen database op de webhost (%s), dus er valt niets te back-uppen." % DB)
        if webcheck:
            controleer_afscherming(doel, site, naam, meld)
        return regels

    bestanden = serverbestanden(bron)
    if not bestanden:
        raise Fout("Geen bestanden gevonden om te versturen (bronmap: %s)." % bron)
    nieuw, gewijzigd, gelijk, oud = maak_plan(doel, bron, bestanden)
    meld("Plan: %d nieuw, %d gewijzigd, %d ongewijzigd." % (len(nieuw), len(gewijzigd), len(gelijk)))
    for p, _ in nieuw:
        meld("  nieuw      " + p)
    for p, _ in gewijzigd:
        meld("  gewijzigd  " + p)
    weg = {}
    for p in VEROUDERD:
        if p in bestanden or verboden(p):
            continue
        data = doel.lees(p)
        if data is not None:
            weg[p] = data
            meld("  verouderd  " + p + "  (wordt verwijderd)")
    onbekend = [p for p in onbekende_bestanden(doel, bestanden) if p not in weg]
    if onbekend:
        meld("Op de webhost staan %d bestanden die niet bij de site horen (blijven staan):" % len(onbekend))
        for p in onbekend[:60]:
            meld("  onbekend   " + p)
        if len(onbekend) > 60:
            meld("  ... en %d meer" % (len(onbekend) - 60))
    if modus == "controle":
        meld("Controle klaar: er is niets gewijzigd op de webhost.")
        return regels

    naam = maak_backup(doel, stempel, bewaar, meld)
    if naam is None:
        meld("Let op: er staat nog geen database op de webhost, dus er is geen back-up gemaakt.")
    elif webcheck:
        controleer_afscherming(doel, site, naam, meld)
    if not (nieuw or gewijzigd or weg):
        meld("Alles was al bijgewerkt: er is niets te versturen.")
    else:
        oud.update(weg)
        if oud:
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                for p in sorted(oud):
                    z.writestr(p, oud[p])
            zipnaam = "site-vorige-%s.zip" % stempel
            doel.schrijf("%s/%s" % (MAP_BACKUP, zipnaam), buf.getvalue())
            meld("Vorige versies van %d gewijzigde of verwijderde bestanden bewaard: %s/%s" % (len(oud), MAP_BACKUP, zipnaam))
            opruimen(doel, RE_OUD, bewaar, zipnaam, meld)
        volgorde = sorted(nieuw + gewijzigd, key=lambda x: (x[0] in LAATST, x[0]))
        for p, data in volgorde:
            doel.schrijf(p, data)
        meld("Bijgewerkt: %d bestanden verstuurd (config.php en data/ zijn niet aangeraakt)." % len(volgorde))
        for p in sorted(weg):
            doel.verwijder(p)
            meld("Verouderd bestand verwijderd: " + p)
    if site and webcheck:
        smoke_test(site, meld)
    return regels


# ---------------------------------------------------------------- opdrachtregel

def instellingen(env):
    protocol = (env.get("DEPLOY_PROTOCOL") or "sftp").strip().lower()
    cfg = {
        "protocol": protocol,
        "host": (env.get("DEPLOY_HOST") or "").strip(),
        "gebruiker": (env.get("DEPLOY_USER") or "").strip(),
        "wachtwoord": env.get("DEPLOY_PASS") or "",
        "poort": int(env.get("DEPLOY_PORT") or (22 if protocol == "sftp" else 21)),
        "map": (env.get("DEPLOY_DIR") or "public_html/bestel").strip(),
        "hostsleutel": (env.get("DEPLOY_HOSTKEY") or "").strip(),
        "site": (env.get("SITE_URL") or "https://bestel.arnoldsfunenfoods.nl").strip(),
        "bewaar": int(env.get("DEPLOY_BACKUPS") or 30),
        "nieuw": env.get("DEPLOY_NIEUW") == "1",
        "webcheck": env.get("DEPLOY_WEBCHECK") != "0",
    }
    if protocol not in ("sftp", "ftps", "lokaal"):
        raise Fout("DEPLOY_PROTOCOL moet sftp of ftps zijn (nu: %s)." % protocol)
    if protocol != "lokaal":
        for sleutel, naam in (("host", "DEPLOY_HOST"), ("gebruiker", "DEPLOY_USER"), ("wachtwoord", "DEPLOY_PASS")):
            if not cfg[sleutel]:
                raise Fout("%s ontbreekt. Zet hem als secret in GitHub (zie docs/webhost-deploy.md)." % naam)
    return cfg


def open_doel(cfg, log=print):
    if cfg["protocol"] == "lokaal":
        return Lokaal(cfg["map"])
    if cfg["protocol"] == "ftps":
        return Ftps(cfg["host"], cfg["poort"], cfg["gebruiker"], cfg["wachtwoord"], cfg["map"])
    return Sftp(cfg["host"], cfg["poort"], cfg["gebruiker"], cfg["wachtwoord"], cfg["map"], cfg["hostsleutel"], log)


def main(argv=None, env=None):
    env = os.environ if env is None else env
    ap = argparse.ArgumentParser(description="Site op de webhost zetten met back-up van de database.")
    ap.add_argument("--modus", choices=["controle", "live", "backup"], default="controle")
    ap.add_argument("--bron", default=os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
    ap.add_argument("--lijst", action="store_true", help="toon de bestanden die naar de webhost gaan en stop")
    a = ap.parse_args(argv)
    if a.lijst:
        print("\n".join(serverbestanden(a.bron)))
        return 0
    stempel = _stempel()
    doel = None
    try:
        cfg = instellingen(env)
        doel = open_doel(cfg)
        regels = uitvoeren(doel, cfg, a.modus, a.bron, stempel)
        samenvatting(a.modus, regels, env, True)
        return 0
    except Fout as e:
        print("FOUT: %s" % e, file=sys.stderr)
        samenvatting(a.modus, ["FOUT: %s" % e], env, False)
        return 1
    finally:
        if doel:
            doel.sluit()


def _stempel():
    try:
        from zoneinfo import ZoneInfo
        nu = datetime.now(ZoneInfo("Europe/Amsterdam"))
    except Exception:
        nu = datetime.now(timezone.utc)
    return nu.strftime("%Y%m%d-%H%M%S")


def samenvatting(modus, regels, env, ok):
    pad = env.get("GITHUB_STEP_SUMMARY")
    if not pad:
        return
    with open(pad, "a", encoding="utf-8") as f:
        f.write("### Webhost: %s %s\n\n```\n%s\n```\n" % (modus, "gelukt" if ok else "MISLUKT", "\n".join(regels)))


if __name__ == "__main__":
    sys.exit(main())
