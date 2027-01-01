# Bonnenprinter voor bestellingen aan de kraam

Bij elke bestelling die u op `/kraam` invoert kan automatisch een bon geprint worden voor de wachtende klant, op een Brother QL-570 met DK-22205-etiket (62 mm) aan een Raspberry Pi. De Pi-software staat in dezelfde repo, in de map [`linux-bonprinter/`](../linux-bonprinter/README.md). Dit document beschrijft de kant van de bestelsite.

<p align="center"><img src="bon-voorbeeld.png" alt="Voorbeeldbon" width="280"></p>

Per bestelling worden standaard twee etiketten geprint: een **bon** voor de klant en een kleine **sticker** voor op de zak of doos. Wat er geprint wordt, stelt u op de Pi in (`BON_LAYOUT`: `beide`, `bon` of `sticker`).

<p align="center"><img src="sticker-voorbeeld.png" alt="Voorbeeldsticker" width="280"></p>

Op de sticker komt ook het logo. Het logo en de teksten (tip, groet en voettekst) stelt u **op de bestelsite** in, voor alle printers tegelijk: `/admin`, Instellingen, *Bon en label: logo en teksten*. Staat daar geen logo, dan zoekt de site het in deze volgorde: `LOGO_URL` in `config.php`, dan `INVOICE_LOGO`, dan een bestand `logo.png` (of `.jpg`, `.jpeg`, `.webp`) in de map van `api.php`, hetzelfde bestand dat de factuur gebruikt. De Pi haalt het zelf op. Een SVG-logo kan niet geprint worden en wordt overgeslagen.

Op de bon staan het nummer (K12), de producten, de betaalstatus (Betaald of Nog afrekenen) en de tijd. Er staan geen bedragen op: het is een wachtnummer, geen kassabon.

## Hoe het werkt

De Pi vraagt elke paar seconden aan de bestelsite of er een nieuwe bon is (`GET api/bon/next`), print die en meldt dat het gelukt is (`POST api/bon/done`). De Pi belt dus uit; de website hoeft de Pi nooit te kunnen bereiken en er hoeft geen poort open.

- Een bon blijft in de wachtrij tot de Pi meldt dat hij geprint is. Valt het internet even weg, dan komen de bonnen daarna alsnog.
- Een bestelling die al is meegegeven of verwijderd, wordt niet meer geprint.
- De knop **Bon** bij een bestelling op `/kraam` print de bon opnieuw. Via **Bonnen terugkijken** kan dat ook voor bestellingen die al zijn meegegeven.
- Naast kraambonnen kan de printer ook een **volgnummerbon** printen (alleen de bon, geen sticker) voor een klant die zich bij `/pickup` meldt terwijl de online bestelling nog niet is ingepakt. Dat zet u aan in `/admin` (zie [kiosk.md](kiosk.md)). Zo'n bon komt in dezelfde wachtrij (`api/bon/next`, met `kind` = `wacht`).
- Is de Pi niet verbonden, of meldt de printer een fout (papier op), dan staat er een rode melding boven aan `/kraam`.

## Instellen

1. Verzin een eigen sleutel van minimaal 16 tekens en zet die in `config.php`:
   ```php
   const PRINT_KEY = 'uw-eigen-lange-sleutel';
   ```
   Zonder `PRINT_KEY` staat de bonnenfunctie uit en zijn de endpoints dicht.
2. Zet dezelfde sleutel als `BON_KEY` op de Pi (zie de README van de Pi-repo).

De sleutel geeft alleen toegang tot de wachtrij met nummers, producten en betaalstatus van vandaag, zonder namen. De Pi stuurt hem mee in de header `X-Print-Key`, zodat hij niet in logbestanden van de webserver komt.

## Gegevens

Tabel `walkin_print` (alleen een teller per bestelling: hoe vaak een bon is gevraagd en hoe vaak de printer dat heeft afgehandeld) en `wacht_print` (hetzelfde voor de volgnummerbonnen). Oude regels worden samen met de kraambestellingen na 30 dagen opgeruimd.

## Layout en meerdere printers

De layout van de bon en de sticker komt van de bestelsite (`templates/bon/bon-kraam.svg` en `bon-sticker.svg`, zie [bonnen-svg.md](bonnen-svg.md)): de Pi haalt een gewijzigde layout zelf op en bewaart hem in `/var/lib/bonprinter/layout.json`. Zonder geldige layout van de site gebruikt hij de ingebouwde. Bij twee printers geeft u elke printer een naam met `BON_NAME` in `/etc/bonprinter.env`; op /kraam kiest u per apparaat welke printer de bonnen krijgt.

