# Oliebollen bestellen

Online voorbestellen voor een oliebollenkraam (gemaakt voor Arnolds Fun & Foods, maar met eigen naam en logo in te stellen): klanten bestellen vooraf, kiezen een afhaalmoment en betalen online of contant bij de kraam. Vervangt het papieren bestelformulier. Draait op gewone shared hosting: puur PHP en SQLite, zonder WordPress en zonder externe diensten behalve Mollie voor betalingen.

<p align="center"><img src="docs/bestelformulier.png" alt="Bestelformulier op een telefoon" width="320"><br><sub>Het bestelformulier (voorbeeldproducten en -prijzen)</sub></p>

## Wat kan het?

**Voor klanten**
- Bestelformulier met staffelkortingen, afhaaldag en tijdvak, online betalen via Mollie (iDEAL e.a.) of contant bij de kraam
- Bon per e-mail en online, met QR-code
- Zakelijke bestellingen met factuur (pdf)
- Eigen naam, logo, pictogram en voettekst via `config.php`, geen aanpassing van de code nodig
- Eenmalige bestellinks die u zelf aan een klant stuurt (mailen is niet verplicht), met op wens een melding in uw eigen mailbox zodra erop besteld is. Een wizard stelt de vragen stap voor stap, het formulier kan ook. Een link die nog niet gebruikt is, kunt u later bewerken (knop "Bewerk" bij de link). De klant kan een vaste tijd krijgen, zelf een dag en tijdblok kiezen, of een afwijkende dag buiten de ingestelde dagen krijgen, met een vaste tijd of een tijd die de klant zelf opgeeft tussen twee tijden die u instelt (bijvoorbeeld de openingstijden)

**Voor de kraam**
- `/admin`: bestellingen, capaciteit per tijdvak, productlimieten, voorraad, seizoenen, terugbetalingen, creditfacturen, facturenoverzicht, gebruikersbeheer met rollen en auditlog; ververst zichzelf elke 30 seconden
- `/pickup`: QR-scanner voor het afhalen en afrekenen aan de kraam
- `/zak`: wat een klant ziet na het scannen van de QR-code op een overzak (alleen een vriendelijke tekst, geen bestelgegevens)
- `/prep`: overzicht voor het inpakken en bakken
- `/kraam`: bestellingen van klanten aan de kraam (zonder online bestelling) invoeren, klaarzetten en meegeven, met eigen K-nummers; ze verschijnen op het kijkscherm
- Bonnenprinter (optioneel): bij elke kraambestelling een bon op een Brother QL-570 via een Raspberry Pi, zie [docs/linux-bonprinter.md](docs/linux-bonprinter.md); de Pi-software staat in de map [linux-bonprinter/](linux-bonprinter/)
- Labels per overzak (optioneel): Windows-programma dat de labels van voorbestellingen op de Brother QL-570 afdrukt, op volgorde van afhalen, zie [docs/windows-bonprinter.md](docs/windows-bonprinter.md); het programma staat in de map [windows-bonprinter/](windows-bonprinter/)
- Omroep (optioneel): muziek bij de kraam en nummers omroepen met een natuurlijke stem zodra ze bij Klaar komen, als Windows-programma of op de Raspberry Pi, instellingen in /admin, zie [docs/omroep.md](docs/omroep.md).
- `/klantscherm`: vrolijk oud-en-nieuw-scherm voor klanten aan de kraam met alleen nummers (wordt gebakken en klaar)
- `/kijkscherm`: kijkscherm voor een tablet in de kraam: wat er nog ingepakt moet worden, zonder aanraking (met een eigen sleutel in de link)

De website zelf staat in de hoofdmap. De mappen `linux-bonprinter/` (Linux, Raspberry Pi), `windows-bonprinter/` (Windows-programma), `linux-omroep/` en `windows-omroep/` horen niet op de webserver: upload ze niet mee (ze zijn ook via `.htaccess` afgesloten).

**Beveiliging**
- Strikte Content-Security-Policy (geen inline scripts of stijlen). Afbeeldingen mogen van `https:` komen, zodat een logo van een andere site werkt. Staat uw logo op uw eigen site, dan kunt u `https:` in `img-src` (`.htaccess`, nginx-config) weghalen.
- Eigen, onzichtbare botcontrole bij bestellingen (honeypot, rekenopdracht, limiet per IP), zonder Google of Cloudflare
- Ondertekende sessiecookie, rollen, inlogblokkade per gebruikersnaam
- Geen database of configuratie in de repository

## Vereisten

- PHP 8 met `pdo_sqlite` en `curl`, Apache met `mod_rewrite` (en bij voorkeur `mod_headers`)
- Een Mollie-account (optioneel: zonder sleutel kan alleen contant besteld worden)
- Een domein met HTTPS

## Installeren

1. Zet de bestanden in een map op uw hosting.
2. Kopieer `config.example.php` naar `config.php` en vul het in: Mollie-sleutel, wachtwoorden, `BASE_URL`, `MAIL_FROM`, bedrijfsnaam en -gegevens (KvK, BTW, adres), afhaallocatie, logo (`LOGO_URL`) en pictogram (`ICON_URL`). Een logo of pictogram kunt u als pad opgeven (bijvoorbeeld `assets/logo.png`, bestand in uw eigen map) of als `https://`-adres.
3. Zorg dat de map `data/` schrijfbaar is voor PHP. Daarin wordt `orders.sqlite` aangemaakt. Die map is afgeschermd met `.htaccess`.
4. Open `https://uwdomein.nl/admin` en stel producten, dagen en tijdvakken in.

`config.php` en alles in `data/` horen **niet** in Git (staan in `.gitignore`).

## Andere webservers

De map `deploy/` bevat voorbeeldconfiguraties voor als de site niet op Apache draait. Op Apache werkt `.htaccess` zoals het is.

- **nginx + PHP-FPM:** `deploy/nginx/besteloliebol.conf` doet hetzelfde als `.htaccess`: routes (`/api/`, `/admin`, `/pickup`, `/prep`, `/kraam`, `/kijkscherm`, `/klantscherm`, `/zak`), beveiligingsheaders, en geen toegang tot `data/`, `templates/`, `lib/` en `config.php`. Alleen `api.php` wordt door PHP uitgevoerd.
- **Docker achter Traefik:** `deploy/docker/` heeft een Dockerfile (Apache + PHP + msmtp voor e-mail), een `docker-compose.yml` met Traefik-labels (HTTPS via Let's Encrypt) en een minimale `traefik.example.yml`. `config.php`, `data/` en de mailinstellingen blijven buiten de image, als volumes.
- **Achter een reverse proxy:** zorg dat PHP het echte IP-adres van de klant ziet (in de Docker-opzet is dat al ingesteld). Anders telt de bestellimiet per IP alle klanten als een adres.

De voorbeelden zijn niet op een draaiende server getest; controleer ze met `nginx -t` en `docker compose config`.

## Documentatie

- [Kijkscherm `/kijkscherm`, kraambestellingen `/kraam` en klantscherm `/klantscherm`](docs/kiosk.md): instellen van het scherm voor in de kraam, wat erop staat, de kraamwachtrij en tips voor een oude tablet.
- [Site op de webhost zetten, met back-up van de database](docs/webhost-deploy.md): een GitHub-workflow die de site via SFTP bijwerkt en eerst `orders.sqlite` veiligstelt.
- [CSV, QR-codes, voorbereiden en afhalen](docs/csv-en-qr-codes.md): wat er in de CSV staat, hoe de zakken en labels werken, en hoe `/prep` en `/pickup` scannen.

## Mappen

| Pad | Inhoud |
|---|---|
| `api.php` | Alle serverlogica en routes (`/api/...`) |
| `index.html`, `assets/` | Bestelpagina voor klanten |
| `admin.html`, `pickup.html`, `prep.html`, `private/js/` | Beheer, afhalen, inpakken (alleen na inloggen via `api.php`) |
| `kraam.html`, `private/js/kraam.js` | Bestellingen aan de kraam (alleen na inloggen) |
| `klantscherm.html`, `assets/js/klantscherm.js` | Klantscherm (alleen nummers; sleutel `KLANT_KEY` of `KIJKSCHERM_KEY`) |
| `kijkscherm.html`, `assets/js/kijkscherm.js` | Kijkscherm (gegevens alleen met de sleutel `KIJKSCHERM_KEY` of na inloggen) |
| `templates/mail/` | E-mailtemplates (bon, betalingen, links, melding aan u bij een bestelling via een eenmalige link, mail aan de klant bij een gewijzigde bestelling) |
| `templates/site/` | Paginatemplates (factuur, privacyverklaring, gesloten) |
| `templates/klantscherm/` | Teksten en slides van het klantscherm |
| `templates/bon/` | Layout van bon, sticker en label (SVG, te bewerken in Inkscape, zie `docs/bonnen-svg.md`) |
| `lib/` | QR-code, factuur-pdf en [FPDF](http://www.fpdf.org/) |
| `data/` | SQLite-database (niet in Git) |
| `deploy/` | Voorbeeldconfiguraties voor nginx en Docker/Traefik |

## Ontwikkelen en testen

Er is geen build-stap. Controleer syntaxis met `php -l api.php` en `node --check` op de scripts in `assets/js/` en `private/js/`. Wijzigingen aan het databaseschema gaan als `ALTER TABLE` in de lijst in `api.php`. Gegevensmigraties horen in een apart eenmalig script met een back-up vooraf.

## Licentie

Copyright (C) 2026 Arnolds Fun & Foods

Dit programma is vrije software onder de **GNU Affero General Public License, versie 3** (AGPL-3.0-only); zie [LICENSE](LICENSE). In het kort:

- U mag het gebruiken, aanpassen en delen, ook voor commerciele doeleinden.
- De copyrightvermelding en de licentie moeten behouden blijven, en wijzigingen moeten als zodanig herkenbaar zijn.
- Biedt u een aangepaste versie als online dienst aan (zoals een eigen bestelsite), dan moet u de broncode van die aangepaste versie beschikbaar stellen aan de gebruikers van die dienst, onder dezelfde licentie.

### Merk en logo

De licentie geldt voor de broncode. Naam, logo en pictogram zijn **geen onderdeel van de code**: ze staan in `config.php` (`COMPANY_NAME`, `LOGO_URL`, `ICON_URL`, `FOOTER_PHONE`, `FOOTER_URL`) en de repository bevat geen logo of pictogram.

De naam, het merk en het logo van **Arnolds Fun & Foods**, en de bijbehorende teksten, producten, prijzen en contactgegevens, blijven eigendom van die onderneming. Ze vallen niet onder de AGPL en mogen niet gebruikt worden om een eigen dienst als die van Arnolds Fun & Foods te laten lijken. Wie de code voor een eigen kraam gebruikt, vult in `config.php` de eigen naam, het eigen logo en de eigen gegevens in.

### Onderdelen van derden

Deze behouden hun eigen licentie: [FPDF](http://www.fpdf.org/) (`lib/fpdf/license.txt`), de QR-code- en scannerbibliotheken in `assets/js/` (`qr-scanner-LICENSE.txt` en de licentiekoppen in de bestanden zelf).
