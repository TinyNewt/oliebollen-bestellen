# CSV, QR-codes, voorbereiden en afhalen

Hoe een bestelling van bon naar zak naar klant gaat: welke QR-codes er zijn, wat er in de CSV staat en wat de pagina's `/prep` en `/pickup` doen.

## Overzicht

| Wat | Waar gemaakt | Waar gebruikt |
|---|---|---|
| **Bon-QR** (van de klant) | in de bevestigingsmail, op de online bon en op de factuur | `/pickup`: de klant laat hem zien bij het afhalen |
| **Label-QR** (per overzak) | kolom `QR` in de CSV uit het beheer | `/prep` (inpakken) en `/pickup` (meegeven) |

Beide codes bevatten alleen een internetadres met een willekeurige code van 24 tekens. Er staan geen namen, bedragen of andere gegevens in, en de scanpagina's werken alleen na inloggen.

**De bon-QR en de label-QR hebben een verschillende code.** De bon-QR bevat het `token` van de bestelling: wie die scant ziet de bon (dat is de bedoeling, het is de bon van de klant). De label-QR op een overzak bevat een eigen **zakcode**, die niets opent van de bestelling. Scant een klant (of iemand anders) de zak, dan komt er een gewone pagina met "Smakelijk eten!", het zaknummer, een opwarmtip en "De oliebol op reis". Er staan geen naam, adres, telefoonnummer, bedrag of bestelinhoud op. Alleen `/prep`, `/pickup` en `/admin` (na inloggen) kunnen met de zakcode de bestelling vinden.

| Code | Inhoud |
|---|---|
| Bon-QR | `BASE_URL/?o=<token>` |
| Label-QR | `BASE_URL/zak?code=<zakcode>&nr=<zaknummer>&van=<aantal zakken>` |

De tekst op die pagina staat in `templates/site/zak.html` en is vrij aan te passen. Labels die u vóór deze wijziging heeft geprint (`?o=<token>&b=1&z=<zaknummer>&n=<aantal zakken>`) blijven in `/prep`, `/pickup` en `/admin` gewoon scanbaar. Scant een klant zo'n oud label, dan toont de site ook alleen de zakpagina. Print voor de zekerheid nieuwe labels, want de oude QR bevat nog wel het token.

`BASE_URL` komt uit `config.php`. Verandert u dat adres nadat er al bonnen zijn gemaild, dan werken de oude QR-codes niet meer op de nieuwe plek.

## De CSV uit het beheer

Beheer, onderdeel met de knop **CSV downloaden**: kies eventueel een dag en download het bestand. Het is bedoeld om labels of een pakbon mee af te drukken, bijvoorbeeld met een afdruk-samenvoeging (mail merge) in Word of een labelprogramma.

**Welke bestellingen.** Alleen betaalde bestellingen die nog niet zijn afgehaald, op volgorde van dag en tijdblok. Onbetaalde, geannuleerde en al meegegeven bestellingen staan er niet in. Bij een zakelijke bestelling staat de bedrijfsnaam in de kolom Naam.

**Eén regel per overzak.** Een bestelling met drie overzakken geeft dus drie regels, elk met een eigen label-QR.

| Kolom | Inhoud |
|---|---|
| Bestelnummer | het nummer van de bestelling |
| Naam, Telefoon | de klant (of het bedrijf) |
| Dag, Tijdblok | afhaaldag en -tijd |
| Pakbon | wat er in deze overzak zit, een product per regel (`12 x Oliebol`) |
| Betaling, Totaal | `Betaald` en het orderbedrag |
| QR | het label-adres (zie hierboven), te gebruiken als QR-code |
| Overzak | `1/3`, `2/3`, ...; leeg als alles in één overzak past |
| Opmerking | opmerking van de klant en wensen per zakje |

**Bestandsindeling.** Scheidingsteken `;`, UTF-8 met BOM, zodat Excel de tekens goed toont. Velden met een regeleinde staan tussen aanhalingstekens.

**Labelprogramma.** Laat het programma van de kolom `QR` een QR-code maken (veld van het type QR-code, niet van het type streepjescode). Print dan per regel een label en plak dat op de overzak.

### Labels afdrukken (algemeen)

Elk programma dat een CSV-bestand met een QR-veld kan samenvoegen, werkt. De stappen zijn overal vrijwel dezelfde:

1. **Bestand openen of importeren.** Kies als scheidingsteken de puntkomma (`;`) en als tekenset UTF-8. Opent Excel het bestand in één kolom, importeer het dan via *Gegevens, Uit tekst/CSV*.
2. **Labelformaat kiezen** dat bij uw etiketten past (bijvoorbeeld een A4-vel met etiketten, of een labelprinter met rol).
3. **Velden plaatsen.** Zet bijvoorbeeld het bestelnummer, de naam, het tijdblok en `Overzak` (`1/3`) op het label, en de `Pakbon` als vrije tekst.
4. **De QR-code maken van de kolom `QR`.** Kies in het programma een QR-code als veld, niet een gewone streepjescode, en koppel het aan de kolom `QR`. De kolom bevat een volledig internetadres; dat moet er ongewijzigd in komen.
5. **Eerst een proefafdruk** op gewoon papier en scan die met `/pickup` of `/prep`. Pas als dat werkt, print u alle labels.

Programma's die dit meestal kunnen: Word met afdruk-samenvoeging (de veldfunctie `DISPLAYBARCODE` ondersteunt QR-codes in recente versies), Excel of LibreOffice in combinatie met het programma van uw labelprinter, en losse labelprogramma's. De namen van de menu's verschillen per programma en versie.

Tips voor labels die goed scannen:

- Maak de QR-code minstens ongeveer 2 x 2 cm.
- Houd er witte ruimte omheen en gebruik zwart op wit.
- Plak het label op een vlak deel van de zak, niet in een vouw, en kies bij voorkeur mat papier om glans te voorkomen.
- Het adres in de code is lang. Een gemiddelde correctie van fouten is genoeg; een kleine afdruk op een rol werkt het best met een iets grotere code.

### Hoe de zakken worden ingedeeld

De indeling gebeurt bij het exporteren, per bestelling:

1. Producten gaan per **zakgroep** in zakken met een **maximum per zak**. Beide stelt u per product in bij Instellingen (kolommen Zakgroep en Max. per zak). Zonder instelling gelden standaardwaarden op basis van de productnaam: bollen 12 per zak, appelbeignets 5, wafels 5.
2. Een aantal zakken gaat samen in een **overzak**. Dat aantal staat bij Instellingen onder **Zakken per overzak** (standaard 3).
3. Kiest de klant bij het bestellen een aantal per zakje, dan gaat dat voor: dat product krijgt eigen zakken van die grootte, en een kleiner zakje telt voor een deel mee in de overzak.

**Wijzigt een bestelling na het exporteren** (of de instelling voor zakken), exporteer dan opnieuw en print de labels opnieuw. Labels van voor de wijziging kunnen een ander aantal zakken noemen. De scanner meldt dat dan: *Labels horen niet bij dezelfde zakkenset*.

## `/prep`: inpakken

Voor wie de bestellingen klaarzet. Inlog met het wachtwoord van pickup of beheer.

- Overzicht per tijdblok (ook op A4 af te drukken), met aantallen per product en een voortgangsbalk: *x van y bestellingen ingepakt*.
- Bestellingen die betaald zijn, of die bij het afhalen betaald worden (zonder deadline), staan op de inpaklijst.
- **Poedersuiker (alleen intern):** per bestelling 1 zakje per begonnen 6 stuks van de productgroep `bollen` (oliebollen en krentenbollen samen; 12 stuks = 2 zakjes, 7 stuks = 2 zakjes). Het aantal staat als kolom in het overzicht (per tijdblok en totaal), op de inpaklijst per bestelling en in de som per tijdblok. Het staat niet op de bon, de labels of in de pagina's voor de klant. Aantal per zakje en groepsnaam stelt u in bij *Instellingen, Producten en prijzen*; 0 zet het uit.
- **Scannen:** scan de label-QR van een zak. De hele bestelling staat dan als *ingepakt* met het tijdstip. Scan dus pas een label als de bestelling klaarstaat, en scan niet elke zak apart. Een tweede scan meldt *was al ingepakt*.
- De bon van de klant wordt hier niet geaccepteerd (alleen zaklabels), zodat een bon niet per ongeluk als ingepakt telt.

## `/pickup`: meegeven aan de klant

Voor het personeel aan de kraam. Inlog met het wachtwoord van pickup of beheer. Een pickup-account kan niets in het beheer.

1. **Scan de bon van de klant.** De bestelling verschijnt met naam, dag en tijd, de regels en het totaal. Een gekleurde balk waarschuwt bij: *niet betaald*, *online betaling nog niet afgerond*, *geannuleerd of verlopen*, *al afgehaald*, *afhaaldatum is niet vandaag*, *nog niet ingepakt* en *klant krijgt nog geld terug* (na een wijziging).
2. **Is de bestelling nog niet betaald?** Klik op **Betaald (contant ontvangen)**, na bevestiging.
3. **Scan de overzakken.** Elke zak telt mee in de teller (`1/3`, `2/3`, ...). Een label van een andere bestelling geeft *Verkeerde zak!*, een label dat al gescand is geeft *was al gescand*, en een oud label zonder zaknummer wordt geweigerd.
4. **Klaar.** Zijn alle zakken gescand en is de bestelling betaald, dan wordt hij **automatisch als meegegeven gemarkeerd**. Anders kunt u op **Bestelling meegegeven** klikken. Als niet alle zakken gescand zijn, vraagt het scherm om bevestiging.

**Klant heeft geen QR-code?** Kies *Klant heeft geen QR-code? Scan een zak van de bestelling* en scan een zak, of zoek de bestelling op naam in het zoekveld. Met **Gescande zakken wissen** begint de teller van een bestelling opnieuw.

### Handig om te weten

- De scanner gebruikt de camera van het apparaat (ook op `/prep`). Dat werkt alleen via **https** en na toestemming in de browser. `/pickup` houdt het scherm aan zolang de pagina openstaat.
- Dezelfde code twee keer binnen drie seconden telt als één scan. Zolang een vraagvenster open staat, worden scans genegeerd, zodat er niets per ongeluk wordt doorgegeven.
- Of de camera aan of uit moet staan, onthoudt `/pickup` per apparaat.
