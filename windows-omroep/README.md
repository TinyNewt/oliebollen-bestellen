# Omroep voor Windows

Een venster met de stand van de omroep en knoppen om de muziek of de omroep aan/uit te zetten, een testomroep te spelen of de omroep over te nemen van een andere speler. Zie `../docs/omroep.md` voor de werking; volumes, stem, tekst en herhalen stelt u in op /admin.

De `.exe` wordt automatisch gebouwd (`.github/workflows/windows-omroep.yml`) en staat bij Releases onder de tag `windows-omroep-nieuwste`. Installeren is niet nodig. Eerste keer: Instellingen, vul adres, sleutel (PRINT_KEY), naam en muziekmap in. Aanvinken "Met Windows meestarten" start hem bij het inloggen.

Zelf draaien: `pip install -r requirements.txt` en `python omroep.py`. Tests: `python -m unittest discover -s tests`. Bij het bouwen draait de `.exe` eerst met `--zelftest`, om te controleren dat alle onderdelen erin zitten.

`omroep_kern.py` is de gedeelde kern en staat identiek in `../linux-omroep/`.

Copyright (C) Arnolds Fun & Foods. Licentie: AGPL-3.0.
