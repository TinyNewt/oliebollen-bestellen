# Raspberry Pi installeren: klantscherm, bonprinter en omroep

Een script voor Raspberry Pi OS **met bureaublad** (elke versie, X11 of Wayland):

Alleen met curl (geen git nodig):

```sh
curl -fsSL https://raw.githubusercontent.com/TinyNewt/oliebollen-bestellen/main/pi-installatie/installeer-pi.sh | sudo bash
```

Of met git:

```sh
git clone --depth 1 https://github.com/TinyNewt/oliebollen-bestellen.git
cd oliebollen-bestellen/pi-installatie
sudo bash installeer-pi.sh
```

Het script vraagt:

- het adres van de bestelsite en de sleutel van het klantscherm (`KLANT_KEY` of `KIJKSCHERM_KEY`);
- of het scherm staand moet (linksom of rechtsom gedraaid) of liggend;
- of de **bonprinter** (Brother QL-570) op deze Pi moet komen. Zo ja: de naam van de printer (bijv. Voor of Achter), het adres en de `PRINT_KEY`;
- of de **omroep** (muziek en nummers omroepen, zie [docs/omroep.md](../docs/omroep.md)) op deze Pi moet draaien. Zo ja: een naam voor deze speler, het adres en de `PRINT_KEY` (standaard dezelfde als voor de bonprinter), en of deze Pi bij het opstarten de omroep moet overnemen van een andere speler.

Daarna installeert het alle pakketten (Chromium, enz.), zet automatisch inloggen op het bureaublad aan, zorgt dat het scherm niet uitgaat en start het klantscherm bij elke opstart volledig scherm, zonder tussenkomst. De bonprinter draait als dienst die alleen start als de printer aangesloten en aan is. Staat de printer uit of ontbreekt hij, dan draait de dienst niet (en worden er dus geen bonnen opgehaald). Zodra de printer aan gaat, start de dienst vanzelf met uw instellingen. De omroep draait als dienst `omroep` onder de gebruiker van het bureaublad, zodat het geluid via dezelfde audioserver gaat als de rest van de Pi. Zet muziekbestanden in `/var/lib/omroep/muziek`; alles verder (volume, stem, tekst, inleidend geluid) stelt u in `/admin` in. Logboek: `journalctl -u omroep -f`.

- **Automatisch bijwerken:** het script vraagt of de Pi bij elke opstart (na ongeveer 45 seconden, op de achtergrond) moet controleren op een nieuwe versie. Zo ja, dan werkt hij zichzelf bij met dezelfde instellingen, zonder vragen (het klantscherm, de bonprinter en de omroep). De nieuwe versie werkt door vanaf de volgende opstart. Logboek: `/var/log/oliebollen-pi-update.log`. Uitzetten: script opnieuw draaien en bij de vraag nee antwoorden.
- **Naar het bureaublad:** `Alt+F4` sluit het klantscherm. Op het bureaublad staat ook een knop "Klantscherm starten".
- **Niet meer vanzelf starten:** `klantscherm uit`, weer aan met `klantscherm aan`.
- **Verkeerde kant op gedraaid?** Draai het script opnieuw en kies de andere richting. Antwoorden worden onthouden, u hoeft alleen Enter te drukken.
- Het script mag opnieuw gedraaid worden. Het vraagt dan wat u wilt: instellingen wijzigen (adres, sleutel, draairichting, printer toevoegen of een andere naam geven, de omroep aan- of uitzetten), alles verwijderen, of alleen het klantscherm, alleen de bonprinter of alleen de omroep verwijderen. Pakketten en automatisch inloggen blijven bij verwijderen staan.
