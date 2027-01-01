# Omroep voor Linux (Raspberry Pi), zonder scherm

Speelt muziek en roept nummers om zodra ze op het klantscherm bij Klaar komen. Zie `../docs/omroep.md` voor de werking en alle instellingen (die staan in /admin).

Installeren kan met het Pi-installatiescript (`../pi-installatie/installeer-pi.sh`, antwoord ja op de omroep-vraag) of los:

    sudo OMROEP_GEBRUIKER=pi sh install.sh

Vul daarna `/etc/omroep.env` in (zie `omroep.env.example`) en start:  `sudo systemctl restart omroep`. Muziekbestanden komen in `/var/lib/omroep/muziek`.

Testen: `sudo -u pi env $(cat /etc/omroep.env | xargs) /opt/omroep/venv/bin/python /opt/omroep/omroep.py --test` speelt een testomroep af.

Tests: `python3 -m unittest discover -s tests`. `omroep_kern.py` is de gedeelde kern en staat identiek in `../windows-omroep/` (een test controleert dat).

Copyright (C) Arnolds Fun & Foods. Licentie: AGPL-3.0.
