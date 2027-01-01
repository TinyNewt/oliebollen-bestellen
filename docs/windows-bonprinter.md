# Labels per overzak afdrukken (Windows)

Voor de voorbestellingen komt er een label op elke overzak. Dat kan via de CSV-export (P-touch Editor, mail merge), of met het aparte Windows-programma
[windows-bonprinter](../windows-bonprinter/README.md) (map `windows-bonprinter/` in deze repo). Dat programma haalt de labels op via deze site en print ze op de Brother QL-570, met afsnijden na elk label.

## Instellen op de site

1. Zet `PRINT_KEY` in `config.php` (minimaal 16 tekens). Het is dezelfde sleutel als voor de Pi-bonprinter.
2. Upload de nieuwste `api.php`.
3. Zet het adres van de site en dezelfde sleutel in de Instellingen van het Windows-programma.

Het logo op het label komt van `LOGO_URL` (of `INVOICE_LOGO`, of `logo.png`/`logo.jpg` naast `api.php`). Het moet een PNG, JPG of WebP zijn, geen SVG. Het logo en de teksten stelt u op de site in (`/admin`, Instellingen, *Bon en label: logo en teksten*); in het programma zelf zijn ze niet meer in te stellen.

## Het eindpunt

`GET api/labels` met de header `X-Print-Key: <PRINT_KEY>`. Zonder of met een foute sleutel volgt een 403.

| Parameter | Betekenis |
|---|---|
| `date=JJJJ-MM-DD` | de afhaaldag; standaard de eerste dag vanaf vandaag |
| `id=N` | alleen deze bestelling (ook als die al meegegeven is) |
| `q=tekst` | zoeken over alle dagen, ook al meegegeven: bestelnummer van het huidige seizoen (`17`, `A17` of `#17`), naam, bedrijfsnaam of telefoonnummer (vanaf 4 cijfers). Maximaal 40 resultaten |

Het antwoord bevat de lijst met dagen (met aantal bestellingen en labels) en de bestellingen van de gekozen dag, **op volgorde van afhalen**: tijdblok, dan bestelnummer. Per bestelling staan de overzakken (`labels`) met de producten, het zaknummer (`n` van `of`) en de QR-tekst. Dezelfde QR als in de CSV-export (`/zak?code=<zakcode>&nr=<zak>&van=<aantal>`, zonder token van de bestelling).

Meegenomen worden bestellingen met een afhaaldag die **betaald** zijn, of **onbetaald maar bij afhalen te betalen** (die krijgen op het label NOG AFREKENEN), en die nog niet zijn meegegeven. De indeling in overzakken is dezelfde als in de CSV-export (`packOrder` in `private/js/admin.js`; `packOrderBags` in `api.php` doet hetzelfde, getest op 400 willekeurige bestellingen zonder verschil).

## Layout en meerdere printers

De layout van de kraambon, de sticker en het online label komt van de bestelsite (`templates/bon/bon-*.svg`, zie [bonnen-svg.md](bonnen-svg.md)). Het programma haalt een gewijzigde layout vanzelf op bij het ophalen van bestellingen of bonnen en bewaart hem in de instellingenmap (`layout.json`). Bij twee printers vult u bij Instellingen een "Naam van deze printer" in; op /kraam kiest u per apparaat welke printer de bonnen krijgt.

