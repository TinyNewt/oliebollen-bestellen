# Omroep: muziek en nummers omroepen

Een aparte app (Windows of Raspberry Pi) speelt muziek bij de kraam en roept een nummer om zodra het op het klantscherm bij **Klaar om mee te nemen** komt. Tijdens de omroep gaat de muziek zachter en daarna weer terug.

## Hoe het werkt

- De app belt elke paar seconden naar de bestelsite (net als de bonprinter). Er hoeft dus niets open te staan op internet.
- Er is **altijd maar een speler actief**. Start u een tweede app, dan blijft die stil en toont dat een andere speler actief is. Kies dan **Overnemen** (Windows) of zet `OMROEP_OVERNEMEN=1` (Pi). Een speler die 15 seconden niets laat horen wordt automatisch vervangen.
- Alles wat u instelt staat in **/admin, Instellingen, Omroep**: muziek aan/uit, omroepen aan/uit, volume van muziek en stem, hoeveel zachter de muziek tijdens een omroep wordt, hoe vaak een nummer wordt omgeroepen (1 = eenmalig), de tijd tussen herhalingen, de stem, de tekst, en de muziekbron (map of internetstream). De app volgt binnen enkele seconden.
- Bij het starten geldt wat er al bij Klaar staat als al omgeroepen. Een nummer dat van het scherm verdwijnt wordt niet meer herhaald. Staat de omroep uit op het moment dat een nummer klaar komt, dan wordt het ook later niet meer omgeroepen.
- De stem is een natuurlijke neurale stem (Microsoft Edge, `nl-NL-FennaNeural` en andere). Die heeft internet nodig. Zonder internet valt de app terug op een stem van het apparaat zelf (Windows: de Nederlandse stem van Windows, Pi: espeak-ng). Die klinkt minder natuurlijk. Gesproken zinnen worden bewaard zodat een herhaling niet opnieuw opgehaald hoeft te worden.
- Een **inleidend geluid** (bijvoorbeeld een gong, mp3/wav/ogg/flac tot 2 MB) uploadt u in /admin. Het staat op de server (`data/omroep/`); de apps halen het een keer op, bewaren het en halen het alleen opnieuw op bij een nieuw bestand. Het klinkt vóór de stem, op het volume van de stem, en is in /admin uit te zetten. Komt er een omroep terwijl de vorige nog klinkt, dan wacht die in de rij (de muziek blijft zacht) en klinkt het geluid niet nog een keer: alleen voor de eerste omroep van een reeks.
- Op **`/omroep`** staat een kleine bedieningspagina voor aan de kraam: muziek aan/uit, volume muziek, volume stem, hoe zacht de muziek tijdens een omroep staat, de eigen omroepen en een invoerveld. Er is geen opslaan-knop: elke wijziging gaat direct naar de app. Toegang zoals `/kraam` (inloggen, of de kraamsleutel in de link, bijvoorbeeld `/omroep?key=...`). Alle andere instellingen blijven in /admin.
- **Eigen omroepen** (max. 10) stelt u in /admin in: een zin, een tussentijd in minuten en aan of uit. Zo'n zin klinkt steeds na de tussentijd, de eerste keer een tussentijd na het aanzetten (of na het starten van de app). Ze volgen de schakelaar Omroepen in /admin (uit = stil). Op `/omroep` zet u ze per zin aan of uit, past u de tussentijd aan, of laat u er een direct omroepen met **Nu**. De tekst zelf wijzigt u alleen in /admin. De eigen omroepen die er standaard staan zijn uitgezet.
- Het veld **Nu omroepen** op `/omroep` roept een zin die u intikt (maximaal 200 tekens) één keer om, meteen of zodra de vorige omroep klaar is, ook als Omroepen uit staat. Hij klinkt met het inleidende geluid en de gekozen stem.
- De **omroeptekst** en de **testtekst** (voor een testomroep, ook vanuit de app) staan in /admin. De knop **Opslaan en testomroep** slaat het formulier eerst op, zodat u hoort wat er op het scherm staat. De stem kiest u daar ook, uit alle Nederlandse en Vlaamse Microsoft-stemmen.
- Omgeroepen worden de nummers die op het klantscherm bij Klaar komen (K, S en, als die optie aanstaat, A). Ze worden uitgesproken als letter en getal: `K12` wordt "K 12".

## Instellen

1. Zet in `config.php` een `PRINT_KEY` van minimaal 16 tekens (dezelfde sleutel als voor de bonprinters).
2. **Windows:** download `OliebollenOmroep.exe` bij Releases (tag `windows-omroep-nieuwste`), start hem, klik op Instellingen en vul adres, sleutel, een naam en de map met muziek in.
3. **Raspberry Pi:** draai het Pi-installatiescript (`pi-installatie/installeer-pi.sh`) en antwoord ja op de vraag over de omroep. Zet muziekbestanden in `/var/lib/omroep/muziek`.
4. Stel alles verder in op /admin en probeer het met **Opslaan en testomroep**.

## Muziek

Bestanden (mp3, ogg, flac, wav, m4a, opus; ook in submappen) worden in willekeurige volgorde afgespeeld. Of kies in /admin **Internetradio of stream-link** en vul het adres van een stream in. Zorg dat u de rechten hebt om de muziek openbaar af te spelen (denk aan Buma/Stemra).

## Problemen

- **Windows:** logboek in `%APPDATA%\OliebollenOmroep\omroep.log`.
- **Pi:** `journalctl -u omroep -f`. Geen geluid? Controleer de uitgang van de Pi (HDMI of koptelefoonaansluiting) en het volume in het bureaublad. De dienst draait als de gebruiker van het bureaublad, zodat het geluid via dezelfde audioserver gaat als de rest.
