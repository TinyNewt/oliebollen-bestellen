# Bonnen en labels ontwerpen in Inkscape

U kunt de layout van de kraambon, de sticker en het online label tekenen in Inkscape (of een ander SVG-programma) in plaats van JSON te schrijven. U tekent de bon zoals hij eruit ziet met voorbeeldtekst en `{plaatshouders}`. De printer vult die in en laat de bon **meegroeien**: lange tekst krijgt meer regels, alles eronder schuift naar beneden en kaders eromheen worden vanzelf hoger.

## In vier stappen

1. Kopieer een voorbeeld uit `templates/bon/voorbeeld/` (`bon-kraam.svg`, `bon-sticker.svg` of `bon-label.svg`) en open het in Inkscape.
2. Pas het aan. Houd de pagina op **696 eenheden breed** (dat is 62 mm papier); de hoogte van de pagina is een bon met een product, de echte hoogte volgt uit de inhoud.
3. Bewaar als **Inkscape SVG** (niet "Gewone SVG", want die gooit de namen weg die u in stap 2 geeft).
4. Zet het bestand als `bon-kraam.svg`, `bon-sticker.svg` of `bon-label.svg` in `templates/bon/` op de site. Een SVG gaat voor op het JSON-bestand met dezelfde naam. De printers pakken het binnen een paar seconden op. Is het ontwerp onbruikbaar, dan gebruikt de printer de ingebouwde layout en komt de fout op /kraam.

Zonder printer uitproberen kan op uw computer: `python3 bonsvg.py bon-label.svg proef.png` (of met `onbetaald` erachter). Dat tekent het ontwerp met voorbeeldgegevens, met dezelfde motor als de printers.

## Tekst

- Gebruik gewone tekst (het tekstgereedschap, klikken en typen; geen "tekst in kader" en niet omzetten naar pad).
- Typ `{plaatshouders}` in de tekst, ook gemengd: `Besteld om {tijd}`. Een regel waarvan alle plaatshouders leeg zijn verdwijnt, de rest schuift op.
- Lange tekst wordt afgebroken binnen het kader waarin hij staat, of anders binnen de papierbreedte, en niet over een plaatje of lijn naast de tekst heen. Wilt u het zelf bepalen: geef de tekst de naam `breed=380` (breedte in tekeneenheden).
- Lettertypen: **DejaVu Sans** (normaal of vet), **DejaVu Serif** (vet) en **DejaVu Serif Condensed** (vet). Andere lettertypen worden op de printer vervangen.
- Een tekst met meerdere regels (Enter in Inkscape) werkt: elke regel is een eigen sjabloonregel.

## Namen (labels) op objecten

Geef een object of groep een naam in Inkscape: Objecteigenschappen (Ctrl+Shift+O), veld **Label**. Meerdere namen mag, gescheiden door een spatie.

| Naam | Betekent |
|---|---|
| `als:sleutel` | alleen tekenen als die waarde gevuld/waar is, bijvoorbeeld `als:opmerking` of `als:betaald` |
| `als_niet:sleutel` | alleen tekenen als de waarde leeg of onwaar is, bijvoorbeeld `als_niet:betaald` |
| `producten` | op een groep: de tekst(en) erin worden voor elk product herhaald, met `{aantal}` en `{product}` |
| `logo` | op een rechthoek of plaatje: hier komt het logo (passend, niet groter dan het is; `opschalen` erbij laat het vergroten). Zonder logo verdwijnt het vak. De rechthoek zelf wordt niet getekend. |
| `qr` | op een rechthoek: hier komt de QR-code |
| `krimp` | op een tekst: eerst kleinere letters tot hij op een regel past, pas daarna afbreken. Met `min=30` als kleinste grootte. |
| `max=2` | op een tekst: hooguit zoveel regels |
| `breed=380` | op een tekst: de maximale breedte |
| `vast` | op een object of groep: wordt alleen verplaatst, nooit uitgerekt of weggehaald. Voor pictogrammen en de omgevouwen hoek. Bij `logo vast` blijft het vak leeg staan als er geen logo is (handig als er een kolom naast staat). |

Een groep met `als:` of `als_niet:` neemt alles erin mee, ook het kader. Staan twee varianten op dezelfde plek (BETAALD en NOG AFREKENEN, merknaam of logo) dan blijft de ruimte van de getoonde variant staan.

## Zo groeit het mee

- Wordt een tekst langer, dan schuift alles eronder (het begin van die objecten ligt onder de tekst) naar beneden.
- Een vlak, kader of lijn dat om de tekst heen staat (of erlangs loopt) wordt uitgerekt. Dat werkt ook met een kader om een kader. Vormen uit meerdere punten (paden) worden meegerekt; zet `vast` op iets dat zijn vorm moet houden.
- Wat verdwijnt (door `als:` of een leeg logo) trekt de ruimte dicht, inclusief de witruimte eronder.
- Tekst naast een plaatje (naam naast de QR-code) groeit zonder dat de rij hoger wordt, tot hij het plaatje ontgroeit.
- Laat in een rij maar een kolom groeien. Staan er twee groeiende kolommen naast elkaar, dan telt de hoogte dubbel.
- Een tekening onderaan een kader (zaknummer, hoek) moet onder de groeiende tekst beginnen, anders schuift hij niet mee.

## Gegevens

**Kraambon en sticker** (`bon-kraam`, `bon-sticker`): `{nr}` (K12), `{bedrijf}`, `{tijd}`, `{voet}`; voorwaarden `betaald`, `logo` (alleen sticker); groep `producten` met `{aantal}` en `{product}`.

**Online label** (`bon-label`): `{bedrijf}`, `{id}`, `{dag}`, `{tijd}`, `{naam}`, `{zak}` (1/3), `{opmerking}`, `{tip}`, `{tip_banner}`, `{groet1}` tot `{groet3}`; voorwaarden `logo`, `zakken` (meer dan een zak), `betaald`, `opmerking`, `tip_aanwezig`, `tip_banner`, `groet1`, `groet3`; `qr`; groep `producten`. De tekst van tip en groet stelt u in het Windows-programma in.

## Wat wordt ondersteund

Rechthoeken (ook afgerond), cirkels, ellipsen, lijnen, polylijnen, polygonen, paden (met bochten en bogen), tekst, ingesloten plaatjes (PNG of JPG), groepen en lagen met transformaties, doorzichtigheid, streeplijnen. Verlopen, filters, maskers, knippaden en geroteerde tekst worden niet ondersteund; kleuren worden grijs (de printer print zwart-wit). Verborgen lagen worden overgeslagen, zodat u hulplagen kunt houden.
