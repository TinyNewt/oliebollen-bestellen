# Oliebollen bonprinter (Windows)

Klein programma om de **labels per overzak** van de online voorbestellingen af te drukken op een **Brother QL-570** (etiketten van 62 mm, met afsnijden na elk label). Het haalt de bestellingen op bij de bestelsite (de rest van deze repo, [oliebollen-bestellen](https://github.com/TinyNewt/oliebollen-bestellen)) en tekent dezelfde layout als in P-touch Editor: logo, bestelnummer, dag en tijdblok, naam, QR-code, pakbon met zaknummer, opmerking, tip en de nieuwjaarsgroet.

Een label is zo lang als nodig is (een lange opmerking of veel regels geven een langer label).

![voorbeeld](examples/voorbeeld-label.png)

## Wat het doet

- **Alle labels van een dag** afdrukken, alleen die van **één tijdblok** (kies bij Tijdblok, de knop verandert mee), of alleen de **geselecteerde bestellingen**.
  Bij het afdrukken kiest u **Achter elkaar** (alles in een keer) of **Een voor een**: na elk label wacht het programma met een venstertje (toont bestelling en zak, en welk label er daarna komt) tot u op Volgende klikt of Enter drukt, zodat u het label meteen op de zak plakt. Uw keuze wordt onthouden.
- **Een bestelling zoeken** op bestelnummer (`17`, `A17` of `#17`), naam, bedrijfsnaam of (een deel van het) telefoonnummer, over alle dagen heen. Ook bestellingen die al meegegeven zijn worden gevonden (maar nooit afgedrukt), handig voor een herdruk. Klik het resultaat aan en druk af (of dubbelklik). Een leeg zoekveld en *Zoeken* brengt u terug bij de dagen.
- Altijd in de **volgorde van afhalen**: tijdblok, dan bestelnummer, dan zaknummer.
- Per overzak een label, met `1/3`, `2/3` enzovoort. Op **elk label staat de hele bestelling** (alle zakken bij elkaar), niet alleen wat in die zak zit. Het zaknummer geeft aan welke zak het is. De indeling in overzakken is dezelfde als in de CSV-export van de beheerpagina.
- Bestellingen die aan de kraam nog afgerekend moeten worden, krijgen een zwarte balk **NOG AFREKENEN**.
- Bestellingen die al meegegeven zijn staan niet in de dagenlijst, maar zijn wel te vinden met zoeken.

## Installeren

1. Download `OliebollenBonprinter.exe` bij *Releases* (rechts op de startpagina van deze repo, "Bonprinter (Windows), nieuwste versie", onder *Assets*) en zet hem waar u wilt. Installeren is niet nodig. Alles gaat via het venster, een opdrachtregel is niet nodig.
2. De Brother QL-570 blijft gewoon geinstalleerd met het gewone Brother-stuurprogramma (P-touch Editor blijft dus werken). Het programma stuurt de afdruk als ruwe opdracht naar die Windows-printer.
3. **Belangrijk voor de QL-570:** de lamp van **Editor Lite** moet **uit** zijn (houd de Editor Lite-knop ingedrukt tot de groene lamp uit is). Anders wordt de printer als USB-stick gezien en accepteert hij geen afdrukopdracht.
4. Plaats de rol met 62 mm etiketten (de "DK-22205" doorlopende rol of vergelijkbaar).

## Bonnen van de kraam (in plaats van de Raspberry Pi)

Als de Raspberry Pi niet in de kraam staat maar deze pc wel, kan dit programma ook de **bonnen voor bestellingen aan de kraam** afdrukken, precies zoals de [bonprinter](../linux-bonprinter/README.md) (Raspberry Pi) dat doet: een bon voor de klant (wachtnummer, producten, "BETAALD" of "NOG AFREKENEN") en een sticker voor op de bestelling.

- Zet onderin het venster een vinkje bij **Automatisch afdrukken**. Het programma kijkt dan elke paar seconden of er een nieuwe bestelling is op `/kraam` en print die. Ook *Bon nog een keer* op `/kraam` werkt.
- **Laat het programma open** (en de pc aan) zolang de kraam open is. Het vinkje blijft bewaard en gaat bij de volgende start vanzelf weer aan.
- Bij Instellingen kiest u *Bon en sticker*, *Alleen bon* of *Alleen sticker*, en het aantal bonnen. De voettekst onderaan de bon past u aan bij *Teksten aanpassen*.
- Met **Testbon** drukt u een voorbeeldbon af.
- **Zet dit alleen op een plek aan: op de Pi of in dit programma.** Doen ze het allebei, dan komt elke bon dubbel. Daarom waarschuwt het programma: de regel onderin is **rood** en de titel zegt "KRAAMBONNEN STAAN AAN" zolang het aan staat, bij het starten vraagt het programma of het echt aan moet blijven, en bij afsluiten waarschuwt het dat er dan geen bonnen meer komen.
- De kraambonnen zijn een aparte wachtrij: ze bevatten alleen bestellingen die aan de kraam zijn ingevoerd (K1, K2 ...), **nooit een voorbestelling**, ook niet als die op het klantscherm als "te laat" in de wachtrij staat. Voor de zekerheid slaat het programma alles zonder K-nummer over.
- Een bon die al ouder is dan 15 minuten (printer of pc was uit) wordt overgeslagen. Gaat het afdrukken mis (papier op, klep open), dan staat dat onderin en probeert het programma het opnieuw. De melding komt ook op `/kraam` te staan.
- Dezelfde sleutel (`PRINT_KEY`) als voor de labels. De bonnen en de labels gebruiken dezelfde printer, ze wachten op elkaar.

## Eerste keer starten

Open **Instellingen**:

| Veld | Wat |
|---|---|
| Adres van de bestelsite | bijvoorbeeld `https://besteloliebol.nl` |
| Sleutel | dezelfde `PRINT_KEY` als in `config.php` (die gebruikt ook de Pi-bonprinter), minimaal 16 tekens. Plakken kan, met het vinkje *Sleutel zichtbaar maken* controleert u wat er staat |
| Printer | de naam in Windows, bijvoorbeeld `Brother QL-570` |
| Logo bovenaan | zie hieronder |

De sleutel staat alleen op deze computer, in `%APPDATA%\Oliebollen Bonprinter\config.json`.

Druk op **Verbinding testen** om te zien of adres en sleutel kloppen. Druk daarna eerst op **Testlabel** om te zien of de printer en het afsnijden werken.

## Het logo

Het programma gebruikt, in deze volgorde:

1. Een **eigen logo**: Instellingen > *Kies logo ...* (PNG of JPG, liefst breed en met witte of doorzichtige achtergrond). Dit is de zekerste manier en dezelfde afbeelding als in P-touch Editor.
2. Anders het **logo van de site**: `LOGO_URL` (of `INVOICE_LOGO`, of `logo.png` naast `api.php`) in `config.php`. Het moet een PNG, JPG of WebP zijn, een SVG kan niet geprint worden.
3. Anders staat bovenaan de bedrijfsnaam, en laat het programma weten dat er geen logo is.

Het logo wordt zwart-wit gemaakt (gerasterd), kleurenlogo's zijn dus prima.

## Eigen teksten

**Voor alle printers tegelijk:** staat er in `/admin` (Instellingen, *Bon en label: logo en teksten*) een logo-adres, tip, groet of voettekst, dan gebruikt dit programma die en gaan de eigen teksten hieronder niet mee. Laat u een veld in het beheer leeg, dan geldt de eigen tekst van deze printer.

Met de knop *Teksten aanpassen* opent een venster waarin u twee teksten wijzigt (en met een knop de standaardtekst terugzet):

- Tip: de tip over opwarmen. Een laatste regel die met `>` begint komt in het kader met het potlood.
- Groet: de groet onderaan. `{jaar}` wordt het nieuwe jaar (vanaf november het volgende jaar) en `{bedrijf}` de bedrijfsnaam.

## Opdrachtregel (alleen voor wie dat wil)

Het programma werkt volledig via het venster. Voor wie wil, kan het ook zonder venster (de `.exe` heeft geen consolevenster, dit werkt dus met `python bonprinter.py`):

```
python bonprinter.py --dag 2026-12-31 --een-voor-een   # na elk label wachten op Enter (u plakt het label meteen op de zak)
python bonprinter.py --dag 2026-12-31 --een-voor-een --printer usb://0x04f9:0x2028   # op Linux: met een usb-adres als printer
python bonprinter.py --dag 2026-12-31               # alle labels van die dag afdrukken
python bonprinter.py --bestelling 17                # alle labels van een bestelling
python bonprinter.py --zoek "de vries"              # zoeken op nummer, naam of telefoon en alles afdrukken wat gevonden is
python bonprinter.py --dag 2026-12-31 --naar-map uit  # niet printen, maar PNG-bestanden opslaan
python bonprinter.py --testlabel
python bonprinter.py --testbon                      # voorbeeldbon van de kraam (met --naar-map uit als PNG)
python bonprinter.py --lijst-printers
python bonprinter.py --logo C:\pad\logo.png         # eigen logo kiezen (--logo-weg verwijdert het)
python bonprinter.py --url https://... --sleutel ... --printer "Brother QL-570"
```

Instellingen die u meegeeft, gelden alleen voor die keer. Opgeslagen instellingen komen uit het venster.

## Als het niet werkt

| Melding of probleem | Oplossing |
|---|---|
| "De site weigert de sleutel" | `PRINT_KEY` in `config.php` en in de Instellingen zijn niet gelijk, of `PRINT_KEY` is niet ingesteld (min. 16 tekens). |
| Geen verbinding met de bestelsite | Controleer het adres (met `https://`) en de internetverbinding. |
| 404 op `api/labels` | Upload de nieuwste `api.php` van de bestelsite. |
| Printer doet niets | Is de Editor Lite-lamp uit? Staat de juiste printer gekozen? Is de rol 62 mm? |
| Geen logo | Kies een eigen logo (zie boven). |
| Alles lukt niet | Sla de labels op met `--naar-map uit` en print de PNG-bestanden met een ander programma (breedte 696 punten = 62 mm bij 300 dpi). |

## Let op: nog niet op echte hardware getest

De layout, de bestelkoppeling, de volgorde en de printopdracht (rasterdata voor de QL-570, met afsnijden) zijn getest, maar het eigenlijke afdrukken via de Windows-printerwachtrij en de `.exe` zijn nog **niet** op een echte Windows-pc met een QL-570 uitgeprobeerd. Begin dus met een **testlabel** en daarna een enkele bestelling.

## Zelf bouwen

Het pictogram van het programma is hetzelfde als het icoon van de website (`ICON_URL` in `config.php`). Het wordt bij het bouwen automatisch opgehaald (`tools/maak_icoon.py`). Lukt dat niet, dan staat er een waarschuwing in het bouwlogboek en krijgt u een vervangend icoon.

De `.exe` wordt automatisch gebouwd door GitHub Actions (`.github/workflows/windows-bonprinter.yml` in de hoofdmap van de repo) bij elke wijziging in de map `windows-bonprinter/` op `main`, en komt dan bij *Releases* als "Bonprinter (Windows), nieuwste versie". Handmatig starten kan ook: *Actions > Windows-programma bouwen > Run workflow*.

Zelf draaien (Windows of Linux, Python 3.10 of nieuwer):

```
pip install -r requirements.txt
python bonprinter.py
```

Tests: `python -m unittest discover -s tests`

## Licentie

AGPL-3.0, zie `LICENSE`. Lettertype DejaVu: zie `fonts/LICENSE-DejaVu.txt`. Copyright Arnolds Fun & Foods.
