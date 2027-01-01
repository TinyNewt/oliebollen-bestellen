#!/usr/bin/env python3
"""Omroep voor de oliebollenkraam (Linux, zonder scherm): speelt muziek en roept nummers om zodra ze op het klantscherm bij Klaar komen.

Alles wat u kunt instellen (volumes, herhalen, stem, tekst, muziekbron, aan/uit) staat in /admin op de bestelsite.
Hier staat alleen waar de app draait. Er is altijd maar een omroep-app tegelijk actief.

Gebruik:
  omroep.py            draaien als dienst
  omroep.py --test     een testomroep (nummer K 12) afspelen en stoppen

Instellingen staan in omgevingsvariabelen (zie omroep.env.example).
Copyright (C) Arnolds Fun & Foods. Licentie: AGPL-3.0.
"""
import os
import sys
import time

import omroep_kern as kern


def env(naam, standaard=""):
    return os.environ.get(naam, standaard).strip()


def log(*a):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), *a, flush=True)


def main():
    url, key = env("OMROEP_URL").rstrip("/"), env("OMROEP_KEY")
    if not url or len(key) < 16:
        log("Vul OMROEP_URL en OMROEP_KEY (minimaal 16 tekens, gelijk aan PRINT_KEY in config.php) in /etc/omroep.env in.")
        time.sleep(30)  # niet razendsnel herstarten
        return 1
    s = kern.Speler(url, key, env("OMROEP_NAME", "Pi"), env("OMROEP_MUSIC_DIR", "/var/lib/omroep/muziek"), env("OMROEP_STATE", "/var/lib/omroep"),
                    log=log, backend=env("OMROEP_BACKEND") or None, overnemen=env("OMROEP_OVERNEMEN") in ("1", "j", "ja", "true"))
    s.start()
    if "--test" in sys.argv:
        for _ in range(100):
            if s.status.get("verbonden") and s.status.get("apparaat") == "ok":
                break
            time.sleep(0.2)
        s.test_lokaal()
        time.sleep(1)
        while s.bezig or s.mixer.aan_het_omroepen or not s._zeg_q.empty():
            time.sleep(0.3)
        time.sleep(1)
        log("Klaar. Stem:", s.stem.laatste)
        s.stop()
        return 0
    laatste = None
    while True:
        r = s.regel()
        if r != laatste:
            log(r)
            laatste = r
        time.sleep(2)


if __name__ == "__main__":
    sys.exit(main())
