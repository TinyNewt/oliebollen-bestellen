# Layout van bonnen en labels aanpassen (Inkscape)

De layout van de kraambon, de sticker en het online label staat **op de bestelsite**, niet in de printerprogramma's, als SVG-ontwerp:

| Bestand in `templates/bon/` | Waarvoor |
|---|---|
| `bon-kraam.svg` | de bon voor de klant (nummer, producten, betaalstatus) |
| `bon-sticker.svg` | de sticker voor op de zak of doos |
| `bon-label.svg` | het online label per overzak (Windows-programma) |

Deze drie bestanden zijn precies de layout zoals die was; ze werken zonder aanpassing. U tekent de bon zoals hij eruit ziet, met voorbeeldtekst en `{plaatshouders}`. De printer vult die in en laat de bon **meegroeien**: lange tekst krijgt meer regels, alles eronder schuift naar beneden en kaders eromheen worden vanzelf hoger.

## In vier stappen

1. Open een van de drie bestanden in Inkscape.
2. Pas het aan. Houd de pagina op **696 eenheden breed** (dat is 62 mm papier); de hoogte van de pagina is een bon met een product, de echte hoogte volgt uit de inhoud.
3. Bewaar als **Inkscape SVG** (niet "Gewone SVG", want die gooit de namen weg die u in stap 2 geeft).
4. Zet het bestand onder dezelfde naam in `templates/bon/` op de site. Elke bonprinter (Pi en Windows) merkt binnen een paar seconden dat er een nieuwe layout is, haalt die op, bewaart hem lokaal en gebruikt hem vanaf de volgende bon. Daarna blijft het ook zonder internet werken. Er hoeft niets op de Pi of de pc geinstalleerd te worden.

- Ontbreekt een bestand of is het ongeldig, dan gebruikt de printer de ingebouwde layout (dezelfde als de bestanden die erbij zitten).
- Een nieuwe layout wordt eerst als voorbeeld getekend. Gaat dat mis, dan blijft de printer de ingebouwde layout gebruiken en staat de fout als melding op /kraam (bij de printerknop).
- Zonder printer uitproberen kan op uw computer: `python3 bonsvg.py bon-label.svg proef.png` (of met `onbetaald` erachter), met dezelfde motor als de printers. In het Windows-programma is er de knop Testlabel, op de Pi `python3 bonprinter.py --preview bon.png`.
- Wilt u dat de printers de nieuwe layout ook ingebouwd hebben (voor als de site even niet te bereiken is bij de eerste start), draai dan `python3 linux-bonprinter/maak_standaard.py` en installeer de printers opnieuw. Voor gewoon gebruik is dat niet nodig.

## Tekst

- Gebruik gewone tekst (het tekstgereedschap, klikken en typen; geen "tekst in kader" en niet omzetten naar pad).
- Typ `{plaatshouders}` in de tekst, ook gemengd: `Besteld om {tijd}`. Een regel waarvan alle plaatshouders leeg zijn verdwijnt, de rest schuift op.
- Lange tekst wordt afgebroken binnen het kader waarin hij staat, of anders binnen de papierbreedte, en niet over een plaatje of lijn naast de tekst heen. Wilt u het zelf bepalen: geef de tekst de naam `breed=380` (breedte in tekeneenheden).
- Lettertypen: **DejaVu Sans** (normaal of vet), **DejaVu Serif** (vet) en **DejaVu Serif Condensed** (vet). Andere lettertypen worden op de printer vervangen.
- Een tekst met meerdere regels (Enter in Inkscape) werkt: elke regel is een eigen sjabloonregel. De regelafstand is de `line-height` van de tekst (in Inkscape: regelafstand).
- Krimpt een tekst, dan blijft de bovenkant van de regel staan en worden de regels dichter op elkaar gezet.

## Namen (labels) op objecten

Geef een object of groep een naam in Inkscape: Objecteigenschappen (Ctrl+Shift+O), veld **Label**. Meerdere namen mag, gescheiden door een spatie.

| Naam | Betekent |
|---|---|
| `als:sleutel` | alleen tekenen als die waarde gevuld/waar is, bijvoorbeeld `als:opmerking` of `als:betaald` |
| `als_niet:sleutel` | alleen tekenen als de waarde leeg of onwaar is, bijvoorbeeld `als_niet:betaald` |
| `producten` | op een groep: de tekst(en) erin worden voor elk product herhaald, met `{aantal}` en `{product}`. Een onzichtbare rechthoek in de groep bepaalt de afstand tussen twee producten. |
| `logo` | op een rechthoek of plaatje: hier komt het logo (passend, niet groter dan het is; `opschalen` erbij laat het vergroten). Is het logo minder hoog dan het vak, dan schuift de rest op (bij `vast` niet). Zonder logo verdwijnt het vak. De rechthoek zelf wordt niet getekend. |
| `qr` | op een rechthoek: hier komt de QR-code (rechtsboven in het vak) |
| `krimp` | op een tekst: eerst kleinere letters tot hij op een regel past, pas daarna afbreken. Met `min=30` als kleinste grootte. |
| `krimpwoord` | als `krimp`, maar alleen tot het langste woord past (voor productnamen die over meer regels mogen) |
| `gelijk` | op de tekst in `producten`: alle producten krijgen dezelfde lettergrootte (anders krimpt elk product zelf) |
| `hang` | op een tekst met bijvoorbeeld `{aantal} x {product}`: vervolgregels beginnen onder de productnaam in plaats van onder het aantal |
| `spatie` | op een tekst: HOOFDLETTERS met een spatie tussen de letters (de regel onderaan het label) |
| `max=2` | op een tekst: hooguit zoveel regels |
| `breed=380` | op een tekst: de maximale breedte |
| `vast` | op een object of groep: wordt alleen verplaatst, nooit uitgerekt of weggehaald. Voor pictogrammen en de omgevouwen hoek. Bij `logo vast` blijft het vak leeg staan als er geen logo is (handig als er een kolom naast staat). |
| `onder` | op een `vast` object: blijft aan de onderkant van het kader hangen (de omgevouwen hoek) |
| `midden` | op een tekst of `vast` object: blijft halverwege staan als wat ernaast staat groeit (het nummer op de sticker, de pen in het tipkader) |

Een groep met `als:` of `als_niet:` neemt alles erin mee, ook het kader. Staan twee varianten op dezelfde plek (BETAALD en NOG AFREKENEN, merknaam of logo) dan blijft de ruimte van de getoonde variant staan.

## Zo groeit het mee

- Wordt een tekst langer, dan schuift alles eronder (het begin van die objecten ligt onder de tekst) naar beneden.
- Een vlak, kader of lijn dat om de tekst heen staat (of erlangs loopt) wordt uitgerekt. Dat werkt ook met een kader om een kader. Vormen uit meerdere punten (paden) worden meegerekt; zet `vast` op iets dat zijn vorm moet houden.
- Wat verdwijnt (door `als:` of een leeg logo) trekt de ruimte dicht, tot het eerstvolgende object eronder. Wilt u dat het dichttrekken precies stopt waar een blok begint, zet dan een onzichtbare rechthoek (geen vulling, geen lijn) van 1 eenheid hoog aan de bovenkant van dat blok; zo doen de standaardontwerpen het.
- Tekst naast een plaatje (naam naast de QR-code) groeit zonder dat de rij hoger wordt, tot hij het plaatje ontgroeit.
- Laat in een rij maar een kolom groeien. Staan er twee groeiende kolommen naast elkaar, dan telt de hoogte dubbel.
- Een tekening onderaan een kader (zaknummer, hoek) moet onder de groeiende tekst beginnen, anders schuift hij niet mee.

## Gegevens

**Kraambon en sticker** (`bon-kraam`, `bon-sticker`): `{nr}` (K12, of S3 voor een snelle bestelling), `{bedrijf}`, `{tijd}`, `{voet}`; voorwaarden `betaald`, `logo` (alleen sticker); groep `producten` met `{aantal}` en `{product}`.

**Online label** (`bon-label`): `{bedrijf}`, `{id}`, `{dag}`, `{tijd}`, `{naam}`, `{zak}` (1/3), `{opmerking}`, `{tip}`, `{tip_banner}`, `{groet1}` tot `{groet3}`; voorwaarden `logo`, `zakken` (meer dan een zak), `betaald`, `opmerking`, `tip_aanwezig`, `tip_banner`, `groet1`, `groet3`; `qr`; groep `producten`. De tekst van tip en groet stelt u in het Windows-programma in.

## Wat wordt ondersteund

Rechthoeken (ook afgerond), cirkels, ellipsen, lijnen, polylijnen, polygonen, paden (met bochten en bogen), tekst, ingesloten plaatjes (PNG of JPG), groepen en lagen met transformaties, doorzichtigheid, streeplijnen. Verlopen, filters, maskers, knippaden en geroteerde tekst worden niet ondersteund; kleuren worden grijs (de printer print zwart-wit). Verborgen lagen worden overgeslagen, zodat u hulplagen kunt houden.

## Twee printers (twee locaties)

Geef elke printer een naam: op de Pi `BON_NAME=Voor` in `/etc/bonprinter.env`, in het Windows-programma bij Instellingen "Naam van deze printer". Zodra de bestelsite twee of meer namen kent, verschijnt op /kraam een klein knopje met de gekozen printer. Tik erop om te kiezen: een van de printers of Automatisch (de eerste printer die vrij is pakt de bon, nooit twee). De keuze geldt voor dat apparaat en blijft bewaard. Met een enkele printer verandert er niets en is er geen knopje.
