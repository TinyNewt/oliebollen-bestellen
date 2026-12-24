# Oliebollen bestellen

Online voorbestellen voor een oliebollenkraam (Arnolds Fun & Foods): klanten bestellen vooraf, kiezen een afhaalmoment en betalen online of contant bij de kraam. Vervangt het papieren bestelformulier. Draait op gewone shared hosting: puur PHP en SQLite, zonder WordPress en zonder externe diensten behalve Mollie voor betalingen.

<p align="center"><img src="docs/bestelformulier.png" alt="Bestelformulier op een telefoon" width="320"><br><sub>Het bestelformulier (voorbeeldproducten en -prijzen)</sub></p>

## Wat kan het?

**Voor klanten**
- Bestelformulier met staffelkortingen, afhaaldag en tijdvak, online betalen via Mollie (iDEAL e.a.) of contant bij de kraam
- Bon per e-mail en online, met QR-code
- Zakelijke bestellingen met factuur (pdf)
- Eenmalige bestellinks die u zelf aan een klant mailt

**Voor de kraam**
- `/admin`: bestellingen, capaciteit per tijdvak, productlimieten, voorraad, seizoenen, terugbetalingen, creditfacturen, facturenoverzicht, gebruikersbeheer met rollen en auditlog; ververst zichzelf elke 30 seconden
- `/pickup`: QR-scanner voor het afhalen en afrekenen aan de kraam
- `/prep`: overzicht voor het inpakken en bakken

**Beveiliging**
- Strikte Content-Security-Policy (geen inline scripts of stijlen)
- Eigen, onzichtbare botcontrole bij bestellingen (honeypot, rekenopdracht, limiet per IP), zonder Google of Cloudflare
- Ondertekende sessiecookie, rollen, inlogblokkade per gebruikersnaam
- Geen database of configuratie in de repository

## Vereisten

- PHP 8 met `pdo_sqlite` en `curl`, Apache met `mod_rewrite` (en bij voorkeur `mod_headers`)
- Een Mollie-account (optioneel: zonder sleutel kan alleen contant besteld worden)
- Een domein met HTTPS

## Installeren

1. Zet de bestanden in een map op uw hosting.
2. Kopieer `config.example.php` naar `config.php` en vul het in: Mollie-sleutel, wachtwoorden, `BASE_URL`, `MAIL_FROM`, bedrijfsgegevens (KvK, BTW, adres), afhaallocatie.
3. Zorg dat de map `data/` schrijfbaar is voor PHP. Daarin wordt `orders.sqlite` aangemaakt. Die map is afgeschermd met `.htaccess`.
4. Open `https://uwdomein.nl/admin` en stel producten, dagen en tijdvakken in.

`config.php` en alles in `data/` horen **niet** in Git (staan in `.gitignore`).

## Andere webservers

De map `deploy/` bevat voorbeeldconfiguraties voor als de site niet op Apache draait. Op Apache werkt `.htaccess` zoals het is.

- **nginx + PHP-FPM:** `deploy/nginx/besteloliebol.conf` doet hetzelfde als `.htaccess`: routes (`/api/`, `/admin`, `/pickup`, `/prep`), beveiligingsheaders, en geen toegang tot `data/`, `templates/`, `lib/` en `config.php`. Alleen `api.php` wordt door PHP uitgevoerd.
- **Docker achter Traefik:** `deploy/docker/` heeft een Dockerfile (Apache + PHP + msmtp voor e-mail), een `docker-compose.yml` met Traefik-labels (HTTPS via Let's Encrypt) en een minimale `traefik.example.yml`. `config.php`, `data/` en de mailinstellingen blijven buiten de image, als volumes.
- **Achter een reverse proxy:** zorg dat PHP het echte IP-adres van de klant ziet (in de Docker-opzet is dat al ingesteld). Anders telt de bestellimiet per IP alle klanten als een adres.

De voorbeelden zijn niet op een draaiende server getest; controleer ze met `nginx -t` en `docker compose config`.

## Mappen

| Pad | Inhoud |
|---|---|
| `api.php` | Alle serverlogica en routes (`/api/...`) |
| `index.html`, `assets/` | Bestelpagina voor klanten |
| `admin.html`, `pickup.html`, `prep.html`, `private/js/` | Beheer, afhalen, inpakken (alleen na inloggen via `api.php`) |
| `templates/mail/` | E-mailtemplates (bon, betalingen, links) |
| `templates/site/` | Paginatemplates (factuur, privacyverklaring, gesloten) |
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

De licentie geldt voor de broncode. Niet meegeleverd onder deze licentie, en dus niet vrij te gebruiken:

- de naam, het merk en het logo van **Arnolds Fun & Foods**
- de favicons en afbeeldingen die vanaf `arnoldsfunenfoods.nl` worden geladen
- de teksten, producten, prijzen en contactgegevens van die onderneming

Gebruikt u de code voor een eigen kraam, vervang dan het logo en de favicons (zie `index.html`, `admin.html`, `pickup.html`, `prep.html`, `login.html` en `templates/site/favicons.html`), de bedrijfsnaam en alle gegevens in `config.php`, en de afbeeldingsbron in de beveiligingsheaders (`.htaccess`, `api.php`, nginx-config).

### Onderdelen van derden

Deze behouden hun eigen licentie: [FPDF](http://www.fpdf.org/) (`lib/fpdf/license.txt`), de QR-code- en scannerbibliotheken in `assets/js/` (`qr-scanner-LICENSE.txt` en de licentiekoppen in de bestanden zelf).
