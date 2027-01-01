# Oliebollen bonprinter

Raspberry Pi-software die voor elke bestelling aan de kraam automatisch een bon print op een **Brother QL-570** met **DK-22205**-etiket (62 mm, wit, doorlopend). Hoort bij de bestelsite in deze repo, [oliebollen-bestellen](https://github.com/TinyNewt/oliebollen-bestellen) (pagina `/kraam`), en staat daar in de map `linux-bonprinter/`. Het bevat alleen wat op de Pi draait.

<p align="center"><img src="examples/bon-voorbeeld.png" alt="Voorbeeldbon" width="300"><br><sub>Voorbeeldbon (echte maat 62 x 70 mm)</sub></p>

Per bestelling print de Pi standaard **twee etiketten**, met een snee ertussen: een **bon** voor de klant en een kleine **sticker** voor op de zak of doos, zodat u bij het meegeven ziet bij welke bestelling het hoort.

<p align="center"><img src="examples/sticker-voorbeeld.png" alt="Voorbeeldsticker" width="300"><br><sub>De sticker (circa 62 x 20 mm, wordt langer bij meer producten)</sub></p>

In `/admin` (Instellingen, *Bon en label: logo en teksten*) stelt u het logo-adres en de voettekst voor alle bonprinters tegelijk in. Dat gebeurt dus niet op de Pi zelf. Laat u een tekst daar leeg, dan geldt de ingebouwde standaardtekst, en voor het logo `LOGO_URL` van de bestelsite.

Heeft de bestelsite een logo, dan komt dat linksboven op de sticker, boven het nummer. De Pi haalt het logo zelf op, bewaart het een dag en maakt er zwart-wit van (met raster, zodat ook gekleurde logo's leesbaar blijven). De bestelsite zoekt het logo in deze volgorde: `LOGO_URL`, dan `INVOICE_LOGO`, dan een bestand `logo.png` (of `.jpg`, `.jpeg`, `.webp`) in de map van de bestelsite, hetzelfde bestand dat de factuur gebruikt. Het moet een **PNG of JPG** zijn, een SVG kan de printer niet gebruiken. Zonder logo blijft de sticker zoals hierboven.

Kies met `BON_LAYOUT` in `/etc/bonprinter.env` wat er geprint wordt: `beide` (standaard), `bon` of `sticker`.

Op de bon staat het **nummer** (K12, of S3 voor een snelle bestelling), de **producten**, of er **nog afgerekend** moet worden of het al **betaald** is, en de tijd. Er staan geen bedragen op: het is een wachtnummer, geen kassabon (de kassa blijft het betaalbewijs geven).

## Hoe het werkt

```
 /kraam (tablet of telefoon)          besteloliebol.nl               Raspberry Pi 2
 medewerker tikt "Opslaan"  ----->  bon komt in de wachtrij  <-----  vraagt elke 3 s: "is er een nieuwe bon?"
                                                                      tekent de bon, print en meldt "gedaan"
```

- **De Pi belt uit.** Op de Pi hoeft geen poort open, en de website hoeft de Pi nooit te kunnen bereiken. Een gewone internetverbinding (ethernet of wifi) is genoeg.
- **Geen bon kwijt, geen bon dubbel.** De server bewaart de bon tot de Pi meldt dat hij geprint is. Valt het internet even weg, dan komen de bonnen daarna alsnog. Meldt de Pi niet door (netwerk weg na het printen), dan onthoudt hij lokaal wat al geprint is.
- **Oude bonnen worden overgeslagen.** Stond de Pi een tijd uit, dan worden bonnen ouder dan 15 minuten niet meer geprint (instelbaar met `BON_MAX_AGE`), anders krijgt u opeens een stapel bonnen voor klanten die al weg zijn.
- **U ziet het als het misgaat.** Is de Pi niet verbonden, dan staat er op `/kraam` een rode melding. Meldt de printer een fout (papier op, klep open), dan staat die er ook. Bestellingen invoeren blijft gewoon werken.
- **Herdrukken** kan met de knop **Bon** bij een bestelling op `/kraam`.

## Installeren op de Pi

Aanbevolen: Raspberry Pi OS (Bullseye of nieuwer), Pi met ethernet of wifi.

1. **Printer klaarzetten.** Zet de schakelaar **Editor Lite** (lampje) op de QL-570 **uit** (het lampje moet uit zijn). Anders meldt de printer zich als USB-schijf en kan er niet geprint worden. Plaats de DK-22205-rol en sluit de printer met USB aan op de Pi.
2. **Software installeren:**
   ```sh
   git clone --depth 1 https://github.com/TinyNewt/oliebollen-bestellen.git
   cd oliebollen-bestellen/linux-bonprinter
   sudo sh install.sh
   ```
3. **Instellen.** Bewerk `/etc/bonprinter.env`: zet `BON_URL` op het adres van de bestelsite en `BON_KEY` op een eigen sleutel van minimaal 16 tekens. Zet **dezelfde** sleutel in `config.php` van de bestelsite:
   ```php
   const PRINT_KEY = 'dezelfde-sleutel-als-BON_KEY';
   ```
4. **Testbon printen:**
   ```sh
   sudo -u bonprinter /opt/bonprinter/venv/bin/python /opt/bonprinter/bonprinter.py --test-print
   ```
5. **Dienst starten:** de dienst start vanzelf zodra de printer aangesloten en aan is (en stopt als hij weg is of uitstaat), ook na een stroomstoring. Staat de printer al aan, dan start hij na `sudo sh install.sh` meteen. Handmatig: `sudo systemctl start bonprinter`. Meekijken: `journalctl -u bonprinter -f`.

Zet daarna op `/kraam` een bestelling neer: na een paar seconden komt de bon.

## Voorbeeldbon tekenen zonder printer

```sh
python3 bonprinter.py --preview bon.png     # tekent bon.png en bon-sticker.png (met BON_URL en BON_KEY in de omgeving met de bedrijfsnaam, het logo en de teksten van de bestelsite, anders een voorbeeld zonder logo)
```

## Instellingen

Zie [`bonprinter.env.example`](bonprinter.env.example): onder meer wat er geprint wordt (`BON_LAYOUT`: `beide`, `bon` of `sticker`), het aantal afdrukken per bon (`BON_COPIES`) en het poll-interval. Logo en teksten staan niet in dit bestand: die komen van de bestelsite. De bedrijfsnaam bovenaan de bon komt van de bestelsite (`COMPANY_NAME` in `config.php`).

## Problemen oplossen

| Melding | Oplossing |
|---|---|
| `printer niet gevonden` / `Device not found` | Lampje Editor Lite uit? Printer aan? Kabel stevig? Controleer met `lsusb`: er moet `04f9:2028 Brother Industries` staan. |
| `Access denied` / `Permission` | Draai `sudo sh install.sh` nog eens (zet de udev-regel) en trek de USB-kabel er even uit. |
| `server antwoordt 403` | `BON_KEY` is niet gelijk aan `PRINT_KEY` in `config.php`, of `PRINT_KEY` is korter dan 16 tekens. |
| Bon komt niet, geen melding | Staat `PRINT_KEY` in `config.php`? De bestelsite print alleen bonnen als die sleutel is ingesteld. |
| Printer doet niets en pyusb lukt niet | Probeer het kernel-alternatief: `BON_BACKEND=linux_kernel` en `BON_PRINTER=file:///dev/usb/lp0` in `/etc/bonprinter.env` (de gebruiker `bonprinter` moet dan in groep `lp` zitten: `sudo usermod -aG lp bonprinter`). |
| Bon te donker of te licht | Dat is een kwestie van de printkop en het papier; de bon is zwart-wit zonder grijstinten. Reinig de printkop met het reinigingsvel van Brother. |

## Licentie

AGPL-3.0, zie [LICENSE](../LICENSE) in de hoofdmap van de repo. Copyright (C) 2026 Arnolds Fun & Foods. De naam en het merk blijven eigendom van de onderneming.
