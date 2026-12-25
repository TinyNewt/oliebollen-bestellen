# Layout van bonnen en labels aanpassen

De layout van de kraambon, de sticker en het online label staat **op de bestelsite**, niet in de printerprogramma's:

| Bestand op de site | Wat het tekent |
|---|---|
| `templates/bon/bon-kraam.json` | de bon voor de klant aan de kraam (wachtnummer) |
| `templates/bon/bon-sticker.json` | de sticker voor op de zak of doos |
| `templates/bon/bon-label.json` | het label per overzak van een online bestelling |

**Liever tekenen dan JSON schrijven?** Dat kan in Inkscape: zie [bonnen-svg.md](bonnen-svg.md). Een `bon-*.svg` op de site gaat voor op het JSON-bestand met dezelfde naam.

Pas een bestand aan, upload het naar de site en klaar: elke bonprinter (Pi en Windows) merkt binnen een paar seconden dat er een nieuwe layout is, haalt die op, bewaart hem lokaal en gebruikt hem vanaf de volgende bon. Daarna blijft het ook zonder internet werken. Er hoeft niets op de Pi of de pc geinstalleerd te worden.

- Ontbreekt een bestand of is het ongeldig, dan gebruikt de printer de ingebouwde layout (dezelfde als de bestanden die erbij zitten).
- Een nieuwe layout wordt eerst als voorbeeld getekend. Gaat dat mis, dan blijft de printer de ingebouwde layout gebruiken en staat de fout als melding op /kraam (bij de printerknop).
- Een voorbeeld bekijken kan zonder printer: `python3 bonprinter.py --preview bon.png` (Pi) of de knop Testlabel in het Windows-programma. Dat gebruikt de laatst opgehaalde layout.

## Opbouw van een sjabloon

```json
{"breedte": 696, "rand": 28, "begin": 22, "eind": 0, "blokken": [ ... ]}
```

`breedte` is de breedte in stippen (696 = 62 mm), `rand` de marge links en rechts, `begin` en `eind` de ruimte boven en onder. De `blokken` staan van boven naar beneden onder elkaar. Elk blok heeft een `type` (standaard `tekst`).

Bij elk blok kan staan: `"als": "sleutel"` (alleen tekenen als die waarde gevuld is) of `"als_niet": "sleutel"`, en `"boven"` / `"onder"` (extra ruimte in stippen).

### Lettertypen

`sansvet` (DejaVu Sans Bold), `sans` (DejaVu Sans), `serif` (DejaVu Serif Bold), `smal` (DejaVu Serif Condensed Bold). Op de Pi vallen `serif` en `smal` terug op `sansvet`.

### Blokken

| type | wat | belangrijkste velden |
|---|---|---|
| `tekst` | een of meer regels | `tekst` (met `{plaatshouders}`), `font`, `grootte`, `min` (kleinste grootte), `krimp` (stap waarmee de letter kleiner wordt als de tekst niet past), `uitlijning` (links, midden, rechts), `stap` of `stap_extra` (regelafstand), `max_regels`, `alinea`, `spatie` (letterafstand), `omwikkel` (false = nooit afbreken), `bbox` (nummer exact uitlijnen). Een lege tekst wordt overgeslagen. |
| `lijn` | horizontale lijn | `dikte`, `boven`, `onder` |
| `vlak` | afgeronde balk met tekst (BETAALD, NOG AFREKENEN) | `vulling` (zwart of omlijnd), `tekst`, `marge`, `pad_y`, `straal`, `dikte`, `meting` (bbox of font) |
| `producten` | de productregels | `opmaak` (hangend of inline), `font`, `grootte`, `stap`, `tussen`, `gat`, `aantal` (standaard `{qty} x`) |
| `afbeelding` | logo of QR-code | `bron` (logo of qr), `max_breed`, `max_hoog`, `uitlijning`, `opschalen` |
| `kolommen` | blokken naast elkaar | `kolommen`: lijst met `breedte` (getal, `afbeelding` of `rest`) en eigen `blokken`; `tussen`, `uitlijning_vert`, `scheiding`, `min_hoogte` |
| `kader` | omlijning om blokken | `stijl` (recht, rond, vouw, streep, dubbel), `icoon` (vergrootglas bij vouw), `pad`, `pad_x`, `pad_boven`, `pad_onder`, `dikte`, `straal`, `hoek`, `blokken` |
| `banner` | tekstbanner met pen | `tekst`, `font`, `grootte` |
| `sierlijn` | lijn met rondje in het midden | `inzet` |
| `ruimte` | lege ruimte | `hoogte` |

Verder bestaan nog: `kleur` (tekst), `links` / `rechts` (extra inspringing van een tekst), `na` (ruimte na een kolommenblok), `gelijk` (producten: aantallen netjes onder elkaar), `binnen` (vlak: tekst binnen de balk) en `icoon_breed` (kader).

### Plaatshouders per sjabloon

- **bon-kraam**: `{nr}` (K12), `{bedrijf}`, `{tijd}`, `{voet}`, de voorwaarden `betaald`, en het blok `producten`.
- **bon-sticker**: zoals bon-kraam, plus de voorwaarde `logo` (er is een logo) en het blok `afbeelding` met `bron: logo`.
- **bon-label**: `{bedrijf}`, `{id}`, `{dag}`, `{tijd}`, `{naam}`, `{zak}` (1/3), `{opmerking}`, `{tip}`, `{tip_banner}`, `{groet1}` tot `{groet3}`, het blok `producten` (de pakbon van deze zak) en de voorwaarden `logo`, `zakken`, `betaald`, `opmerking`, `tip_aanwezig`, `groet1`, `groet3`. De tekst van tip en groet komt uit de bestanden in het Windows-programma.

Begin met een kopie van het bestaande bestand en pas een waarde per keer aan: de standaardbestanden laten alle mogelijkheden zien.

## Twee printers (twee locaties)

Geef elke printer een naam: op de Pi `BON_NAME=Voor` in `/etc/bonprinter.env`, in het Windows-programma bij Instellingen "Naam van deze printer". Zodra de bestelsite twee of meer namen kent, verschijnt op /kraam een klein knopje met de gekozen printer. Tik erop om te kiezen: een van de printers of Automatisch (de eerste printer die vrij is pakt de bon, nooit twee). De keuze geldt voor dat apparaat en blijft bewaard. Met een enkele printer verandert er niets en is er geen knopje.
