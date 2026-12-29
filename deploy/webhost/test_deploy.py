# -*- coding: utf-8 -*-
"""Tests voor webhost_deploy.py: lokale doelmap, een nagebootste SFTP-server (paramiko) en een nagebootste FTP-server (pyftpdlib).
Draaien: python -m pytest -q deploy/webhost"""
import http.server
import json
import os
import socket
import sqlite3
import threading
import zipfile
import io

import paramiko
import pytest

import webhost_deploy as deploy

SQLITE_KOP = b"SQLite format 3\0"


# ---------------------------------------------------------------- hulpmiddelen

def schrijf(root, pad, data):
    p = os.path.join(root, *pad.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(data if isinstance(data, bytes) else data.encode("utf-8"))


def lees(root, pad):
    with open(os.path.join(root, *pad.split("/")), "rb") as f:
        return f.read()


def lees_tekst(pad):
    with open(pad, encoding="utf-8") as f:
        return f.read()


def boom(root):
    uit = {}
    for d, _, namen in os.walk(root):
        for n in namen:
            p = os.path.join(d, n)
            with open(p, "rb") as f:
                uit[os.path.relpath(p, root).replace(os.sep, "/")] = f.read()
    return uit


def maak_db(pad, n=5):
    con = sqlite3.connect(pad)
    con.execute("create table orders(id integer primary key, name text)")
    con.executemany("insert into orders(name) values(?)", [("klant %d" % i,) for i in range(n)])
    con.commit()
    con.close()


@pytest.fixture
def wereld(tmp_path):
    """Een bronmap (de repo) en een 'webhost' met een oudere versie van de site."""
    bron = tmp_path / "bron"
    host = tmp_path / "host"
    bron.mkdir()
    host.mkdir()
    b, h = str(bron), str(host)
    # bron: nieuwe versie (met dingen die er nooit op mogen)
    schrijf(b, "api.php", "<?php // nieuw\n")
    schrijf(b, "index.html", "nieuw")
    schrijf(b, "lib/a.php", "gelijk")
    schrijf(b, "templates/bon/bon-label.svg", "<svg>nieuw</svg>")
    schrijf(b, "templates/mail/nieuw.html", "helemaal nieuw")
    schrijf(b, "data/.htaccess", "Require all denied\n")
    schrijf(b, "config.php", "<?php // NIET UPLOADEN")
    schrijf(b, "data/orders.sqlite", "NIET UPLOADEN")
    schrijf(b, "docs/uitleg.md", "niet op de webhost")
    schrijf(b, "deploy/webhost/webhost_deploy.py", "niet op de webhost")
    schrijf(b, "windows-bonprinter/x.py", "niet op de webhost")
    schrijf(b, "README.md", "niet op de webhost")
    schrijf(b, "config.example.php", "<?php // voorbeeld, niet op de webhost")
    # webhost: oude versie met eigen config en database
    schrijf(h, "api.php", "<?php // oud\n")
    schrijf(h, "index.html", "oud")
    schrijf(h, "lib/a.php", "gelijk")
    schrijf(h, "templates/bon/bon-label.svg", "<svg>zelf aangepast</svg>")
    schrijf(h, "config.php", "<?php // MIJN GEHEIMEN")
    schrijf(h, "data/.htaccess", "Require all denied\n")
    maak_db(os.path.join(h, "data", "orders.sqlite"))
    return b, h


def cfg(host, **extra):
    c = {"map": host, "site": "", "webcheck": False, "bewaar": 30, "nieuw": False}
    c.update(extra)
    return c


# ---------------------------------------------------------------- lokaal

def test_live_werkt_bij_en_laat_config_en_database_met_rust(wereld):
    bron, host = wereld
    db_voor = lees(host, "data/orders.sqlite")
    deploy.uitvoeren(deploy.Lokaal(host), cfg(host), "live", bron, "20261227-153000", log=lambda t: None)
    assert lees(host, "api.php") == b"<?php // nieuw\n"
    assert lees(host, "templates/mail/nieuw.html") == b"helemaal nieuw"
    assert lees(host, "config.php") == b"<?php // MIJN GEHEIMEN"
    assert lees(host, "data/orders.sqlite") == db_voor
    assert not os.path.exists(os.path.join(host, "docs"))
    assert not os.path.exists(os.path.join(host, "deploy"))
    assert not os.path.exists(os.path.join(host, "windows-bonprinter"))
    assert not os.path.exists(os.path.join(host, "README.md"))
    assert not os.path.exists(os.path.join(host, "config.example.php"))
    assert not [p for p in boom(host) if p.endswith(deploy.TIJDELIJK)]


def test_backup_is_een_schone_werkende_kopie(wereld):
    bron, host = wereld
    deploy.uitvoeren(deploy.Lokaal(host), cfg(host), "live", bron, "20261227-153000", log=lambda t: None)
    kopie = os.path.join(host, "data", "backups", "orders-20261227-153000.sqlite")
    con = sqlite3.connect(kopie)
    assert con.execute("select count(*) from orders").fetchone()[0] == 5
    assert con.execute("pragma integrity_check").fetchone()[0] == "ok"
    con.close()


def test_vorige_versies_worden_bewaard_ook_een_zelf_aangepast_ontwerp(wereld):
    bron, host = wereld
    deploy.uitvoeren(deploy.Lokaal(host), cfg(host), "live", bron, "20261227-153000", log=lambda t: None)
    z = zipfile.ZipFile(io.BytesIO(lees(host, "data/backups/site-vorige-20261227-153000.zip")))
    assert z.read("templates/bon/bon-label.svg") == b"<svg>zelf aangepast</svg>"
    assert z.read("api.php") == b"<?php // oud\n"
    assert "lib/a.php" not in z.namelist()  # ongewijzigd
    assert "config.php" not in z.namelist()


def test_verouderde_bestanden_gaan_weg_na_een_kopie_en_niets_anders(wereld):
    bron, host = wereld
    schrijf(host, "templates/bon/bon-label.json", "oud json")
    schrijf(host, "templates/site/klantscherm-voorbestelling.html", "oud")
    schrijf(host, "templates/mail/mijn-eigen.html", "van mij")
    schrijf(host, "eigen-logo.png", "van mij")
    uit = deploy.uitvoeren(deploy.Lokaal(host), cfg(host), "live", bron, "20261227-153000", log=lambda t: None)
    assert not os.path.exists(os.path.join(host, "templates/bon/bon-label.json"))
    assert not os.path.exists(os.path.join(host, "templates/site/klantscherm-voorbestelling.html"))
    assert lees(host, "templates/mail/mijn-eigen.html") == b"van mij"
    assert lees(host, "eigen-logo.png") == b"van mij"
    assert lees(host, "config.php") == b"<?php // MIJN GEHEIMEN"
    z = zipfile.ZipFile(io.BytesIO(lees(host, "data/backups/site-vorige-20261227-153000.zip")))
    assert z.read("templates/bon/bon-label.json") == b"oud json"
    assert any("Verouderd bestand verwijderd" in r for r in uit)


def test_oud_voorbeeldbestand_op_de_webhost_wordt_opgeruimd_config_php_blijft(wereld):
    bron, host = wereld
    schrijf(host, "config.example.php", "<?php // oud voorbeeld")
    uit = deploy.uitvoeren(deploy.Lokaal(host), cfg(host), "live", bron, "20261227-153000", log=lambda t: None)
    assert not os.path.exists(os.path.join(host, "config.example.php"))
    assert lees(host, "config.php") == b"<?php // MIJN GEHEIMEN"
    z = zipfile.ZipFile(io.BytesIO(lees(host, "data/backups/site-vorige-20261227-153000.zip")))
    assert z.read("config.example.php") == b"<?php // oud voorbeeld"
    assert any("Verouderd bestand verwijderd" in r and "config.example.php" in r for r in uit)


def test_controle_meldt_verouderde_bestanden_maar_verwijdert_niets(wereld):
    bron, host = wereld
    schrijf(host, "templates/bon/bon-kraam.json", "oud json")
    voor = boom(host)
    uit = deploy.uitvoeren(deploy.Lokaal(host), cfg(host), "controle", bron, "20261227-153000", log=lambda t: None)
    assert any("verouderd" in r and "bon-kraam.json" in r for r in uit)
    assert boom(host) == voor


def test_onbekende_bestanden_worden_gemeld_en_blijven_staan(wereld):
    bron, host = wereld
    schrijf(host, "eigen-logo.png", "van mij")
    schrijf(host, "templates/mail/mijn-eigen.html", "van mij")
    uit = deploy.uitvoeren(deploy.Lokaal(host), cfg(host), "live", bron, "20261227-153000", log=lambda t: None)
    assert any("onbekend" in r and "eigen-logo.png" in r for r in uit)
    assert any("onbekend" in r and "templates/mail/mijn-eigen.html" in r for r in uit)
    assert not any("onbekend" in r and ("config.php" in r or "data/" in r) for r in uit)
    assert lees(host, "eigen-logo.png") == b"van mij"


def test_alleen_verouderd_opruimen_zonder_andere_wijzigingen(wereld):
    bron, host = wereld
    l = lambda t: None
    deploy.uitvoeren(deploy.Lokaal(host), cfg(host), "live", bron, "20261227-153000", log=l)
    schrijf(host, "templates/bon/voorbeeld/bon-label.svg", "oud")
    uit = deploy.uitvoeren(deploy.Lokaal(host), cfg(host), "live", bron, "20261227-153100", log=l)
    assert not os.path.exists(os.path.join(host, "templates/bon/voorbeeld/bon-label.svg"))
    assert not any("niets te versturen" in r for r in uit)


def test_tweede_keer_is_er_niets_te_doen(wereld):
    bron, host = wereld
    l = lambda t: None
    deploy.uitvoeren(deploy.Lokaal(host), cfg(host), "live", bron, "20261227-153000", log=l)
    voor = boom(host)
    uit = deploy.uitvoeren(deploy.Lokaal(host), cfg(host), "live", bron, "20261227-153100", log=l)
    assert any("niets te versturen" in r for r in uit)
    na = boom(host)
    nieuw = set(na) - set(voor)
    assert nieuw == {"data/backups/orders-20261227-153100.sqlite"}  # alleen weer een back-up
    assert {p: v for p, v in na.items() if p in voor} == voor


def test_controle_schrijft_niets(wereld):
    bron, host = wereld
    voor = boom(host)
    uit = deploy.uitvoeren(deploy.Lokaal(host), cfg(host), "controle", bron, "20261227-153000", log=lambda t: None)
    assert boom(host) == voor
    assert "Plan: 1 nieuw, 3 gewijzigd, 2 ongewijzigd." in uit
    assert any("api.php" in r and "gewijzigd" in r for r in uit)


def test_alleen_backup(wereld):
    bron, host = wereld
    deploy.uitvoeren(deploy.Lokaal(host), cfg(host), "backup", bron, "20261227-153000", log=lambda t: None)
    assert lees(host, "api.php") == b"<?php // oud\n"
    assert os.path.exists(os.path.join(host, "data", "backups", "orders-20261227-153000.sqlite"))


def test_oude_backups_worden_opgeruimd_maar_niets_anders(wereld):
    bron, host = wereld
    for i in range(35):
        schrijf(host, "data/backups/orders-2026%02d%02d-120000.sqlite" % (10 + i // 28, i % 28 + 1), b"x")
    schrijf(host, "data/backups/mijn-eigen-notitie.txt", b"blijft")
    deploy.uitvoeren(deploy.Lokaal(host), cfg(host, bewaar=10), "backup", bron, "20261227-153000", log=lambda t: None)
    namen = sorted(os.listdir(os.path.join(host, "data", "backups")))
    db = [n for n in namen if n.startswith("orders-")]
    assert len(db) == 10 and db[-1] == "orders-20261227-153000.sqlite"
    assert "mijn-eigen-notitie.txt" in namen


def test_database_met_wal_wordt_volledig_overgenomen(wereld):
    bron, host = wereld
    pad = os.path.join(host, "data", "orders.sqlite")
    con = sqlite3.connect(pad)
    con.execute("pragma journal_mode=wal")
    con.execute("pragma wal_autocheckpoint=0")
    con.execute("insert into orders(name) values('alleen in de wal')")
    con.commit()
    assert os.path.exists(pad + "-wal")
    try:
        deploy.uitvoeren(deploy.Lokaal(host), cfg(host), "backup", bron, "20261227-153000", log=lambda t: None)
    finally:
        con.close()
    kopie = sqlite3.connect(os.path.join(host, "data", "backups", "orders-20261227-153000.sqlite"))
    assert kopie.execute("select count(*) from orders where name='alleen in de wal'").fetchone()[0] == 1
    kopie.close()


def test_kapotte_database_stopt_voor_er_iets_wordt_bijgewerkt(wereld):
    bron, host = wereld
    schrijf(host, "data/orders.sqlite", os.urandom(8192))
    voor = boom(host)
    with pytest.raises(deploy.Fout, match="niet goed worden gekopieerd"):
        deploy.uitvoeren(deploy.Lokaal(host), cfg(host), "live", bron, "20261227-153000", log=lambda t: None)
    assert boom(host) == voor


def test_verkeerde_map_wordt_geweigerd(wereld, tmp_path):
    bron, _ = wereld
    leeg = str(tmp_path / "ergens-anders")
    os.makedirs(leeg)
    with pytest.raises(deploy.Fout, match="geen config.php"):
        deploy.uitvoeren(deploy.Lokaal(leeg), cfg(leeg), "live", bron, "20261227-153000", log=lambda t: None)
    assert os.listdir(leeg) == []


def test_eerste_installatie_zonder_config_mag_alleen_met_nieuw(wereld, tmp_path):
    bron, _ = wereld
    leeg = str(tmp_path / "nieuw")
    os.makedirs(leeg)
    deploy.uitvoeren(deploy.Lokaal(leeg), cfg(leeg, nieuw=True), "live", bron, "20261227-153000", log=lambda t: None)
    assert lees(leeg, "api.php") == b"<?php // nieuw\n"
    assert not os.path.exists(os.path.join(leeg, "config.php"))


def test_verboden_paden_nooit_naar_de_webhost(wereld):
    bron, _ = wereld
    lijst = deploy.serverbestanden(bron)
    assert "config.php" not in lijst and "data/orders.sqlite" not in lijst
    assert "config.example.php" not in lijst
    assert "data/.htaccess" in lijst
    assert lijst[-2:] == ["api.php", "index.html"]  # de bestanden waar de site van afhangt gaan als laatste


# ---------------------------------------------------------------- controle via het web

class _Site:
    """Kleine webserver die de site nabootst; bloot=True zet ook data/ open (zoals een kapotte .htaccess)."""

    def __init__(self, root, bloot, config_ok=True):
        site = self
        site.root, site.bloot, site.config_ok = root, bloot, config_ok

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                pad = self.path.split("?")[0].lstrip("/")
                if pad == "api/config":
                    if site.config_ok:
                        body = json.dumps({"brand": {"name": "x"}}).encode()
                        self.send_response(200)
                    else:
                        body = b"kapot"
                        self.send_response(500)
                    self.end_headers()
                    self.wfile.write(body)
                    return
                if pad.startswith("data/") and not site.bloot:
                    self.send_response(403)
                    self.end_headers()
                    return
                f = os.path.join(site.root, *pad.split("/"))
                if os.path.isfile(f):
                    self.send_response(200)
                    self.end_headers()
                    with open(f, "rb") as fh:
                        self.wfile.write(fh.read())
                else:
                    self.send_response(404)
                    self.end_headers()

        self.httpd = http.server.HTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d" % self.httpd.server_port
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def stop(self):
        self.httpd.shutdown()


def test_goed_afgeschermde_site_gaat_door_en_smoke_test_slaagt(wereld):
    bron, host = wereld
    site = _Site(host, bloot=False)
    try:
        uit = deploy.uitvoeren(deploy.Lokaal(host), cfg(host, site=site.url, webcheck=True), "live", bron, "20261227-153000", log=lambda t: None)
    finally:
        site.stop()
    assert any("niet via het web te downloaden" in r for r in uit)
    assert any("antwoordt goed" in r for r in uit)


def test_database_via_het_web_bereikbaar_stopt_alles_en_haalt_de_backup_weg(wereld):
    bron, host = wereld
    site = _Site(host, bloot=True)
    try:
        with pytest.raises(deploy.Fout, match="GEVAAR"):
            deploy.uitvoeren(deploy.Lokaal(host), cfg(host, site=site.url, webcheck=True), "live", bron, "20261227-153000", log=lambda t: None)
    finally:
        site.stop()
    assert lees(host, "api.php") == b"<?php // oud\n"  # niets bijgewerkt
    assert not os.path.exists(os.path.join(host, "data", "backups", "orders-20261227-153000.sqlite"))


def test_site_onbereikbaar_dan_geen_deploy(wereld):
    bron, host = wereld
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    poort = s.getsockname()[1]
    s.close()
    with pytest.raises(deploy.Fout, match="niet bereikbaar"):
        deploy.uitvoeren(deploy.Lokaal(host), cfg(host, site="http://127.0.0.1:%d" % poort, webcheck=True), "live", bron, "20261227-153000", log=lambda t: None)
    assert lees(host, "api.php") == b"<?php // oud\n"
    assert not os.path.exists(os.path.join(host, "data", "backups", "orders-20261227-153000.sqlite"))


def test_mislukte_smoke_test_wijst_naar_de_vorige_versies(wereld, monkeypatch):
    bron, host = wereld
    monkeypatch.setattr(deploy.time, "sleep", lambda s: None)
    site = _Site(host, bloot=False, config_ok=False)
    try:
        with pytest.raises(deploy.Fout, match="site-vorige"):
            deploy.uitvoeren(deploy.Lokaal(host), cfg(host, site=site.url, webcheck=True), "live", bron, "20261227-153000", log=lambda t: None)
    finally:
        site.stop()
    assert lees(host, "api.php") == b"<?php // nieuw\n"  # wel bijgewerkt, zoals de melding zegt


def test_opdrachtregel_schrijft_samenvatting_voor_github(wereld, tmp_path):
    bron, host = wereld
    samenv = str(tmp_path / "samenvatting.md")
    env = {"DEPLOY_PROTOCOL": "lokaal", "DEPLOY_DIR": host, "DEPLOY_WEBCHECK": "0", "GITHUB_STEP_SUMMARY": samenv}
    assert deploy.main(["--modus", "controle", "--bron", bron], env=env) == 0
    assert "controle gelukt" in lees_tekst(samenv)
    env["DEPLOY_DIR"] = str(tmp_path / "leeg")
    os.makedirs(env["DEPLOY_DIR"])
    assert deploy.main(["--modus", "live", "--bron", bron], env=env) == 1
    assert "MISLUKT" in lees_tekst(samenv)


def test_instellingen_vragen_om_ontbrekende_geheimen():
    with pytest.raises(deploy.Fout, match="DEPLOY_HOST"):
        deploy.instellingen({})
    c = deploy.instellingen({"DEPLOY_HOST": "h", "DEPLOY_USER": "u", "DEPLOY_PASS": "p"})
    assert (c["protocol"], c["poort"], c["map"], c["site"]) == ("sftp", 22, "public_html/bestel", "https://bestel.arnoldsfunenfoods.nl")
    c = deploy.instellingen({"DEPLOY_HOST": "h", "DEPLOY_USER": "u", "DEPLOY_PASS": "p", "DEPLOY_PROTOCOL": "ftps"})
    assert c["poort"] == 21
    with pytest.raises(deploy.Fout):
        deploy.instellingen({"DEPLOY_HOST": "h", "DEPLOY_USER": "u", "DEPLOY_PASS": "p", "DEPLOY_PROTOCOL": "ftp"})


# ---------------------------------------------------------------- SFTP (nagebootste server)

class _Handle(paramiko.SFTPHandle):
    def __init__(self, f, flags=0):
        super().__init__(flags)
        self.readfile = f
        self.writefile = f


class _SftpServer(paramiko.SFTPServerInterface):
    ROOT = None

    def _p(self, pad):
        return os.path.join(self.ROOT, pad.lstrip("/"))

    def list_folder(self, pad):
        try:
            return [paramiko.SFTPAttributes.from_stat(os.stat(os.path.join(self._p(pad), n)), n) for n in os.listdir(self._p(pad))]
        except OSError as e:
            return paramiko.SFTPServer.convert_errno(e.errno)

    def stat(self, pad):
        try:
            return paramiko.SFTPAttributes.from_stat(os.stat(self._p(pad)))
        except OSError as e:
            return paramiko.SFTPServer.convert_errno(e.errno)

    lstat = stat

    def open(self, pad, flags, attr):
        try:
            binary = os.O_BINARY if hasattr(os, "O_BINARY") else 0
            fd = os.open(self._p(pad), flags | binary, 0o644)
        except OSError as e:
            return paramiko.SFTPServer.convert_errno(e.errno)
        if flags & os.O_WRONLY:
            mode = "wb"
        elif flags & os.O_RDWR:
            mode = "r+b"
        else:
            mode = "rb"
        return _Handle(os.fdopen(fd, mode), flags)

    def remove(self, pad):
        try:
            os.remove(self._p(pad))
        except OSError as e:
            return paramiko.SFTPServer.convert_errno(e.errno)
        return paramiko.SFTP_OK

    def rename(self, oud, nieuw):
        if os.path.exists(self._p(nieuw)):
            return paramiko.SFTP_FAILURE  # zoals een echte server: gewone rename overschrijft niet
        os.rename(self._p(oud), self._p(nieuw))
        return paramiko.SFTP_OK

    def posix_rename(self, oud, nieuw):
        os.replace(self._p(oud), self._p(nieuw))
        return paramiko.SFTP_OK

    def mkdir(self, pad, attr):
        try:
            os.mkdir(self._p(pad))
        except OSError as e:
            return paramiko.SFTPServer.convert_errno(e.errno)
        return paramiko.SFTP_OK


class _Auth(paramiko.ServerInterface):
    def check_auth_password(self, user, pw):
        return paramiko.AUTH_SUCCESSFUL if (user, pw) == ("kees", "geheim") else paramiko.AUTH_FAILED

    def get_allowed_auths(self, user):
        return "password"

    def check_channel_request(self, kind, chanid):
        return paramiko.OPEN_SUCCEEDED


class _SftpHost:
    def __init__(self, root):
        _SftpServer.ROOT = root
        self.key = paramiko.RSAKey.generate(2048)
        self.sock = socket.socket()
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(5)
        self.poort = self.sock.getsockname()[1]
        self.actief = True
        threading.Thread(target=self._luister, daemon=True).start()

    def _luister(self):
        while self.actief:
            try:
                c, _ = self.sock.accept()
            except OSError:
                return
            t = paramiko.Transport(c)
            t.add_server_key(self.key)
            t.set_subsystem_handler("sftp", paramiko.SFTPServer, _SftpServer)
            t.start_server(server=_Auth())

    def vingerafdruk(self):
        import base64, hashlib
        return "SHA256:" + base64.b64encode(hashlib.sha256(self.key.asbytes()).digest()).decode().rstrip("=")

    def stop(self):
        self.actief = False
        self.sock.close()


def test_sftp_hele_deploy_met_vaste_hostsleutel(wereld):
    bron, host = wereld
    srv = _SftpHost(host)
    try:
        doel = deploy.Sftp("127.0.0.1", srv.poort, "kees", "geheim", "", srv.vingerafdruk(), log=lambda t: None)
        try:
            db_voor = lees(host, "data/orders.sqlite")
            deploy.uitvoeren(doel, cfg(host), "live", bron, "20261227-153000", log=lambda t: None)
        finally:
            doel.sluit()
    finally:
        srv.stop()
    assert lees(host, "api.php") == b"<?php // nieuw\n"
    assert lees(host, "templates/mail/nieuw.html") == b"helemaal nieuw"
    assert lees(host, "config.php") == b"<?php // MIJN GEHEIMEN"
    assert lees(host, "data/orders.sqlite") == db_voor
    kopie = sqlite3.connect(os.path.join(host, "data", "backups", "orders-20261227-153000.sqlite"))
    assert kopie.execute("select count(*) from orders").fetchone()[0] == 5
    kopie.close()
    assert not [p for p in boom(host) if p.endswith(deploy.TIJDELIJK)]


def test_sftp_zonder_posix_rename_valt_terug_op_verwijderen_en_hernoemen(wereld, monkeypatch):
    bron, host = wereld
    monkeypatch.setattr(_SftpServer, "posix_rename", lambda self, a, b: paramiko.SFTP_OP_UNSUPPORTED)
    srv = _SftpHost(host)
    try:
        doel = deploy.Sftp("127.0.0.1", srv.poort, "kees", "geheim", "", "", log=lambda t: None)
        try:
            deploy.uitvoeren(doel, cfg(host), "live", bron, "20261227-153000", log=lambda t: None)
        finally:
            doel.sluit()
    finally:
        srv.stop()
    assert lees(host, "api.php") == b"<?php // nieuw\n"
    assert not [p for p in boom(host) if p.endswith(deploy.TIJDELIJK)]


def test_sftp_onder_een_submap_van_de_inlogmap(wereld, tmp_path):
    bron, host = wereld
    thuis = str(tmp_path / "thuis")
    os.makedirs(os.path.join(thuis, "public_html"))
    os.rename(host, os.path.join(thuis, "public_html", "bestel"))
    srv = _SftpHost(thuis)
    try:
        doel = deploy.Sftp("127.0.0.1", srv.poort, "kees", "geheim", "public_html/bestel", "", log=lambda t: None)
        try:
            deploy.uitvoeren(doel, cfg("public_html/bestel"), "live", bron, "20261227-153000", log=lambda t: None)
        finally:
            doel.sluit()
    finally:
        srv.stop()
    assert lees(os.path.join(thuis, "public_html", "bestel"), "api.php") == b"<?php // nieuw\n"


def test_sftp_verkeerde_hostsleutel_stuurt_geen_wachtwoord(wereld):
    _, host = wereld
    srv = _SftpHost(host)
    try:
        with pytest.raises(deploy.Fout, match="hostsleutel"):
            deploy.Sftp("127.0.0.1", srv.poort, "kees", "geheim", "", "SHA256:" + "A" * 43, log=lambda t: None)
    finally:
        srv.stop()


def test_sftp_hostsleutel_als_known_hosts_regel(wereld):
    _, host = wereld
    srv = _SftpHost(host)
    try:
        regel = "[127.0.0.1]:%d ssh-rsa %s" % (srv.poort, srv.key.get_base64())
        deploy.Sftp("127.0.0.1", srv.poort, "kees", "geheim", "", regel, log=lambda t: None).sluit()
    finally:
        srv.stop()


def test_sftp_fout_wachtwoord_geeft_duidelijke_melding(wereld):
    _, host = wereld
    srv = _SftpHost(host)
    try:
        with pytest.raises(deploy.Fout, match="Inloggen"):
            deploy.Sftp("127.0.0.1", srv.poort, "kees", "fout", "", "", log=lambda t: None)
    finally:
        srv.stop()


# ---------------------------------------------------------------- FTP(S) (nagebootste server, zonder TLS)

def test_ftp_hele_deploy(wereld):
    pyftpdlib = pytest.importorskip("pyftpdlib")
    from pyftpdlib.authorizers import DummyAuthorizer
    from pyftpdlib.handlers import FTPHandler
    from pyftpdlib.servers import FTPServer
    bron, host = wereld
    auth = DummyAuthorizer()
    auth.add_user("kees", "geheim", host, perm="elradfmw")
    H = type("H", (FTPHandler,), {"authorizer": auth})
    srv = FTPServer(("127.0.0.1", 0), H)
    poort = srv.address[1]
    threading.Thread(target=srv.serve_forever, kwargs={"timeout": 0.2}, daemon=True).start()
    try:
        doel = deploy.Ftps("127.0.0.1", poort, "kees", "geheim", "", tls=False)
        try:
            db_voor = lees(host, "data/orders.sqlite")
            deploy.uitvoeren(doel, cfg(host), "live", bron, "20261227-153000", log=lambda t: None)
        finally:
            doel.sluit()
    finally:
        srv.close_all()
    assert lees(host, "api.php") == b"<?php // nieuw\n"
    assert lees(host, "templates/mail/nieuw.html") == b"helemaal nieuw"
    assert lees(host, "config.php") == b"<?php // MIJN GEHEIMEN"
    assert lees(host, "data/orders.sqlite") == db_voor
    kopie = sqlite3.connect(os.path.join(host, "data", "backups", "orders-20261227-153000.sqlite"))
    assert kopie.execute("select count(*) from orders").fetchone()[0] == 5
    kopie.close()
