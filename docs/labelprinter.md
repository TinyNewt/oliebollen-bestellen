# Labels per overzak afdrukken (Windows)

Voor de voorbestellingen komt er een label op elke overzak. Dat kan via de CSV-export (P-touch Editor, mail merge), of met het aparte Windows-programma
[oliebollen-labelprinter](https://github.com/TinyNewt/oliebollen-labelprinter). Dat programma haalt de labels op via deze site en print ze op de Brother QL-570, met afsnijden na elk label.

## Instellen op de site

1. Zet `PRINT_KEY` in `config.php` (minimaal 16 tekens). Het is dezelfde sleutel als voor de Pi-bonprinter.
2. Upload de nieuwste `api.php`.
3. Zet het adres van de site en dezelfde sleutel in de Instellingen van het Windows-programma.

Het logo op het label komt van `LOGO_URL` (of `INVOICE_LOGO`, of `logo.png`/`logo.jpg` naast `api.php`). Het moet een PNG, JPG of WebP zijn, geen SVG. Het programma kan ook een eigen logo gebruiken.

## Het eindpunt

`GET api/labels` met de header `X-Print-Key: <PRINT_KEY>`. Zonder of met een foute sleutel volgt een 403.

| Parameter | Betekenis |
|---|---|
| `date=JJJJ-MM-DD` | de afhaaldag; standaard de eerste dag vanaf vandaag |
| `id=N` | alleen deze bestelling (ook als die al meegegeven is) |
| `q=tekst` | zoeken over alle dagen, ook al meegegeven: bestelnummer (`17` of `#17`), naam, bedrijfsnaam of telefoonnummer (vanaf 4 cijfers). Maximaal 40 resultaten |

Het antwoord bevat de lijst met dagen (met aantal bestellingen en labels) en de bestellingen van de gekozen dag, **op volgorde van afhalen**: tijdblok, dan bestelnummer. Per bestelling staan de overzakken (`labels`) met de producten, het zaknummer (`n` van `of`) en de QR-tekst. Dezelfde QR als in de CSV-export (`?o=<token>&b=1&z=<zak>&n=<aantal>`).

Meegenomen worden bestellingen met een afhaaldag die **betaald** zijn, of **onbetaald maar bij afhalen te betalen** (die krijgen op het label NOG AFREKENEN), en die nog niet zijn meegegeven. Per bestelling staan ook `overdue` en `packed`. **Te laat** (`overdue: 1`) is hetzelfde als op het kijk- en klantscherm: het afhaalblok is begonnen of voorbij en de bestelling is niet ingepakt (`packed_at` leeg). Die klanten hebben hun bon of nummer al van huis, dus het Windows-programma drukt er geen label voor af.

De indeling in overzakken is dezelfde als in de CSV-export (`packOrder` in `private/js/admin.js`; `packOrderBags` in `api.php` doet hetzelfde, getest op 400 willekeurige bestellingen zonder verschil).
