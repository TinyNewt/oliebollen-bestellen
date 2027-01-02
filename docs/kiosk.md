# Kijkscherm `/kijkscherm`, kraambestellingen `/kraam` en klantscherm `/klantscherm`

Een scherm voor in de kraam (bijvoorbeeld een oude tablet) dat laat zien wat er nog ingepakt en gemaakt moet worden. Zonder aanraking: instellen en vergeten.

## Wat het toont

- **Links:** hoeveel bestellingen er vandaag nog ingepakt moeten worden, een voortgangsbalk, en per product hoeveel er nog te gaan is. Daaronder de volgende afhaalblokken.
- **Rechts:** het eerstvolgende afhaalblok met een kaart per bestelling (nummer, voornaam en wat erin moet). Staat er een opmerking bij, dan staat die geel op de kaart.
- Zodra een bestelling is **ingepakt** (scannen in `/prep`, of de knop daar), verdwijnt de kaart van het scherm. Is een blok klaar, dan springt het scherm naar het volgende blok.
- **Voor het blok begint:** alles moet ingepakt zijn voordat het afhaalblok begint. Boven de kaarten staat daarom hoe lang het nog duurt tot het blok begint ("begint over 12 min"), en oranje als dat nog maar 10 minuten of minder is.
- **Achterstallig:** is een blok al begonnen en staat er nog iets open, dan staat dat rood bovenaan, ook voor blokken die eerder waren.
- Is alles ingepakt, dan staat er een groen vinkje. Is er vandaag niets, dan staat er dat er geen online bestellingen voor vandaag zijn. Het scherm toont alleen de bestellingen van vandaag; bestellingen voor een latere dag verschijnen pas op die dag.
- Past een blok niet leesbaar op het scherm, dan wisselt het scherm elke 8 seconden van pagina ("Pagina 1 van 3").
- Het scherm ververst zichzelf elke 10 seconden. Valt de verbinding weg, dan blijven de laatste gegevens staan met een rode balk "Geen verbinding". Zodra de verbinding terug is, verdwijnt de balk vanzelf.

Meegeteld worden betaalde bestellingen en bestellingen die bij het afhalen worden betaald. Niet meegeteld: nog niet betaald, geannuleerd, verlopen en al afgehaald.

## Bestellingen aan de kraam (`/kraam`)

Naast de online bestellingen komen er klanten aan de kraam die iets willen wat er nog niet is. Die zet u op `/kraam` in een aparte wachtrij, die ook op het kijkscherm komt. Betalen blijft in uw kassa (bijvoorbeeld Zettle): dit systeem bewaart geen bedragen en raakt facturen, voorraad, tijdblokken en de CSV niet.

**Invoeren (op een telefoon):**
1. Tik op de producten (de knoppen +6, +12 enz. komen uit uw staffels) en kies **Nog afrekenen** of **Betaald**.
2. Tik op **Opslaan**. Het scherm toont groot het nummer, bijvoorbeeld **K5**. Geef dat nummer aan de klant. De nummers beginnen elke dag opnieuw bij K1.
3. Is de bestelling gemaakt, tik dan op **Klaar**. Geeft u hem mee, tik dan op **Meegegeven**. Daarna verdwijnt hij van het scherm.
4. Vergissing? **Terug** zet een klaar-bestelling terug naar "te maken". Onder "Laatst afgerond" staat **Terugzetten** voor de laatste vijf. **Verwijderen** gebruikt u als de klant weggelopen is. Rekent de klant toch eerder af, tik dan op het label "Nog afrekenen" om het op "Betaald" te zetten.

**Op het kijkscherm** staat rechts een aparte teal kolom **Aan de kraam** met het opschrift "geen online bestelling". De nummers hebben de voorletter **K** (of **S** voor snelle bestellingen, zie hieronder). Online bestellingen hebben een **A** (A65), zodat u ze nooit verwart. Daaronder staan eerst de bestellingen die nog gemaakt moeten worden, met hoe lang ze wachten (oranje na 10 minuten), en daarna de groene kaarten **Klaar - meegeven**. In het totaal links ("Nog te gaan, incl. kraam") staat het kraamdeel apart vermeld ("waarvan 18 kraam"). Bestellingen die al klaar zijn tellen daar niet meer mee, want die zijn gemaakt.

**Op een tablet:** vanaf ongeveer 740 px breed is `/kraam` een **vast scherm zonder scrollen**: links het invoerformulier, rechts de lopende bestellingen (op een brede tablet in twee kolommen). **Aantal snel invullen:** tik op het getal tussen de min- en plusknop van een product, dan opent een nummertoetsenbord zoals bij een pinautomaat (1 linksboven, onderaan wissen, 0 en OK). Typ het aantal (maximaal 3 cijfers) en tik op OK. OK zonder iets te typen laat het aantal zoals het was, Annuleren ook. Het opnieuw afdrukken van een bon vanuit de lijst bestaat niet meer. Heeft u veel producten, dan past het formulier zich aan zodat u niet hoeft te scrollen: eerst staat de naam boven de knoppen, past dat niet dan komen de producten als tegels in twee kolommen, en past dat nog niet dan in drie kolommen (het formulier wordt dan breder). Op een tablet van 1024x768 liggend (en op grotere of staande schermen) passen zo 12 producten, op een lager scherm iets minder. In de drie-kolommen-stand verdwijnt de titel boven het formulier om ruimte te winnen. De knoppen blijven minimaal 44 px en de namen minimaal 16 px. Past de lijst dan nog niet, dan scrolt alleen de productlijst. De lijst "Lopend" is compact: elke bestelling is een rij met nummer, wat er in zit en de knoppen Klaar en Verwijderen (op een smalle lijst een kruisje), zodat er 8 of 9 onder elkaar passen; op een staande tablet staan de knoppen onder de inhoud. Bestellingen die klaar zijn staan vooraan, daarna de rest op volgorde van binnenkomst. Past de lijst met bestellingen niet, dan staat er rechts bovenin een paginaknop (`1 / 3`) in plaats van scrollen. Er verspringt niets: een nieuw nummer ("Geef de klant het nummer") staat in een venster dat u wegtikt met OK (het sluit na 9 seconden ook zelf), fouten verschijnen als balk bovenin, de status van de bonnenprinter is een knopje bovenin (tikken geeft uitleg), en "Laatst afgerond" (terugzetten na een vergissing) en "Verwijderen?" openen ook als venster. Knoppen reageren direct: Klaar, Meegegeven, Verwijderen, Terug en het betaald-label passen het scherm meteen aan en de server volgt op de achtergrond (gaat het mis, dan komt de oude stand terug met een melding). Het scherm ververst zichzelf elke 5 seconden. Op een telefoon staat alles onder elkaar en mag de pagina scrollen. De pagina is bewust in oud, eenvoudig JavaScript (ES5) en CSS zonder variabelen, grid of gap geschreven, zodat `/kraam` ook op een oudere Android-tablet werkt. Tijden komen van de server, want de klok van een oude tablet loopt vaak fout.

**Kijkscherm en klantscherm** zijn ook vergrendeld: vegen, uitrekken en omlaag trekken (pagina verversen) doen niets, en de melding "Geen verbinding" komt over de bovenbalk heen in plaats van de rest op te schuiven. De kolom "Aan de kraam" op het kijkscherm blijft, zodra er die dag een kraambestelling is geweest, staan (dan met "Op dit moment niets"), zodat de kaarten niet steeds van breedte veranderen.

**Breedte van de kolommen (liggend scherm):** de kolom "Aan de kraam" krijgt meer of minder ruimte, afhankelijk van wat er te zien is. Zijn er online geen bestellingen voor vandaag, dan wordt de kraamkolom ongeveer 44% breed (met bij vier of meer bestellingen twee kolommen kaartjes naast elkaar). Staan er wel online bestellingen, dan krijgen de kraam en de online kaarten de ruimte naar verhouding van hun aantal (kraam tussen ongeveer 24% en 40%; bij zeven of meer kraambestellingen minstens 34%, met twee kolommen, zodat er niets buiten beeld valt). Ontbreken de kraambestellingen, dan blijft de breedte zoals die was. De linkerkolom blijft 27%. De lettergrootte past mee: regels als "Krenten/rozijnenbol" worden nooit afgekapt, maar het lettertype wordt zo nodig kleiner. Op een staand scherm blijven de vlakken onder elkaar staan.

**Totaalbedrag:** onder de producten staat het **totaal** van wat u invult, nog voor u opslaat, zodat u het direct in de kas kunt tikken. Het is berekend met dezelfde prijzen en staffels als de online bestelling. Op de kaarten rechts staat het bedrag bij elke bestelling, opvallend oranje zolang er nog afgerekend moet worden. Het bedrag wordt alleen getoond en niet bewaard: de kas blijft de kas.

**Betaald of nog afrekenen wisselen:** tikt u op het oranje of groene label naast het K-nummer op een kaart, dan vraagt een pop-up eerst om bevestiging (met het bedrag), zodat een misser met de vinger niets omzet.

**Meegegeven:** tikt u bij een klare bestelling op *Meegegeven* en is die nog niet betaald, dan verschijnt een pop-up met het bedrag groot in beeld om in de Zettle in te tikken. *Betaald, meegeven* zet de bestelling op betaald en geeft hem mee, *Annuleren* doet niets. Is de bestelling al betaald, dan komt er een groene melding "Mag meegegeven worden" (sluit na 5 seconden of met OK) en is de bestelling meteen afgerond.

**Producten alleen aan de kraam:** verkoopt u iets dat niet online te bestellen is (poffertjes, koffie), zet het dan in `/admin` onder **Kraamverkoop: statistiek en K-nummers** bij *Producten alleen aan de kraam* (naam, prijs per stuk en eventueel een staffel zoals `6=7,00 12=12,50`, *Opslaan*). Die producten staan op `/kraam` achter de online producten, tellen mee in het totaalbedrag, de statistiek, de bon en het kijkscherm, maar zijn online niet te bestellen en hebben geen limiet; de staffel geldt voor dat product alleen (groepen bestaan hier niet), en geeft ook snelknoppen (+6, +12) op `/kraam`. Vult u bij *Zak* een aantal in (bijvoorbeeld 10), dan komt daar ook een snelknop +10 bij (samen maximaal 3 knoppen). Een naam die al online bestaat wordt geweigerd. Verwijdert u zo'n product, dan blijven bestaande kraambestellingen en statistiek gewoon staan (met de naam van toen).

**Statistiek:** in `/admin` (alleen beheerder), onder **Kraamverkoop: statistiek en K-nummers**, staat wat er aan de kraam is verkocht, per dag en per product, met het aantal bestellingen en het bedrag volgens de prijslijst. Dat is handig omdat de Zettle alleen een bedrag kent. Er wordt geen K-nummer, naam of telefoonnummer bewaard, dus de statistiek blijft staan als u de K-nummers wist. Een kraambestelling telt mee zodra u hem opslaat en valt weer af als u hem verwijdert (en komt terug als u hem via *Laatst afgerond* herstelt). Met het vinkje *kraambestellingen bijhouden voor de statistiek* zet u dit aan of uit (standaard aan; wat al bewaard is blijft staan). Per bestelling worden ook de tijden bewaard: wanneer hij is ingevoerd, klaar gezet en meegegeven. Onder **Drukste uren** ziet u per heel uur hoeveel bestellingen en stuks er zijn ingevoerd, hoeveel er zijn meegegeven en de gemiddelde tijd tussen invoeren en meegeven (te kiezen per dag of alle dagen samen; het drukste uur is vet). *Download CSV per dag* en *Download CSV per uur* geven bestanden voor Excel, *Statistiek wissen* haalt alles weg, bijvoorbeeld de testbestellingen voor het seizoen. Bestellingen van vóór deze versie hebben nog geen tijden.

**Kaartjes opnieuw beginnen:** in hetzelfde blok staat onder **K-nummers resetten** een knop om de kraambestellingen van vandaag, of alle dagen, te wissen. De nummering begint daarna weer bij K1. Online bestellingen blijven ongemoeid. Wis dit niet zolang klanten nog een K-nummer vasthouden.

Iedereen met een inlog voor `/prep` of `/pickup` kan `/kraam` gebruiken. De kraamregels bewaart het systeem 30 dagen, zonder namen. In het logboek staat wie wat deed.

### Beschikbaarheid

In de blauwe balk bovenaan `/kraam` staan ook de knoppen **Omroep** (een venster om de muziek en de omroepen te bedienen, zie [omroep.md](omroep.md)) en **Beschikbaarheid**. Daarin zet u een product op "Productie loopt achter" of weer op normaal. Dat geldt direct voor alle kraamschermen. Het product blijft bestelbaar (met een oranje rand en de tekst "Productie loopt achter" op het product, zodat u weet dat de klant even moet wachten; er komt geen popup). Alleen **uitverkocht** blokkeert het bestellen: dat zijn de vaste aantallen (voorraad) uit het beheer.

### Extra aantalknoppen

Bij elk product staan op `/kraam` knoppen om snel een aantal toe te voegen (+6, +12, ...). Die komen uit de staffels en de zakgrootte. Veelvoorkomende aantallen van uzelf voegt u toe in `/admin` onder **Kraamverkoop: statistiek en K-nummers**, bij **Extra aantalknoppen** (bijvoorbeeld `3, 10, 24`; getallen van 2 tot 99, maximaal 4). Ze komen bij alle producten erbij en staan op volgorde van klein naar groot.

### Snelle bestellingen (S-nummers)

Een kleine bestelling aan de kraam (standaard maximaal 5 stuks in totaal) krijgt geen K-nummer maar een **S-nummer** (S1, S2, ...), zodat wie maar een paar bollen wil niet achter een grote bestelling hoeft te wachten. De S-bestellingen staan op `/kraam` en op het klantscherm **bovenaan**. K en S tellen elk apart, elke dag opnieuw vanaf 1. Bij het zoeken (zie Bonnen terugkijken) vindt `S2` alleen de S-serie, `K12` alleen de K-serie en `2` allebei. Aanzetten, uitzetten en het aantal stuks stelt u in `/admin` in, bij Instellingen onder **Snelle bestellingen aan de kraam**.

### Bonnen terugkijken

Op `/kraam` staat een knop **Bonnen terugkijken**. Daar vindt u alle kraambestellingen van vandaag (de laatste 150), ook als ze al zijn meegegeven of verwijderd, van elk apparaat. Zoek op het nummer (`12`, `K12` of `S3`), open de bon, **druk hem opnieuw af** op de bonprinter of **zet hem terug** op de lijst.

### Klantscherm zonder verbinding

Het klantscherm meldt zich bij elke verversing. Hoort `/kraam` langer dan ongeveer een minuut niets meer van het klantscherm (de tv of Pi heeft geen internet, of staat uit), dan staat er bovenaan een rode balk **Klantscherm geen verbinding (N min)**. Ze verschijnt alleen als het scherm die dag al eerder is gezien, dus niet in de ochtend voordat u het aanzet.

### Volgnummerbon en afhaalnummer

Online bestellingen hebben op het klantscherm, het kijkscherm, `/pickup` en `/prep` een **A-nummer** (A65). Op de bon, in de mails en op de facturen blijft het bestelnummer met een `#` staan (#65); het afhaalnummer staat daar los van, als aparte regel "Uw afhaalnummer: A65". Hoort de klant bij de vooraf ingestelde afhaaldagen, dan staat er ook "Online besteld? Geen rij nodig" bij. In `/admin` stelt u in:

**Nummering per seizoen:** het bestelnummer (A65 / #65) begint bij "Nieuw seizoen" weer op 1. Het interne id in de database loopt gewoon door (kolom `snr` bevat het seizoensnummer; bestellingen van voor deze functie hebben geen `snr` en tonen hun id). Zoeken op nummer in `/pickup`, `/prep`, de labels-app en het beheer werkt alleen binnen het huidige seizoen; in `/admin` kan met het vinkje bij het zoekveld ook in vorige seizoenen gezocht worden. Factuurnummers (`OB-JJJJ-0001`) lopen per kalenderjaar door en staan los van het bestelnummer.

- **Afhaalnummer van tevoren uitgeven:** of het A-nummer al in de mail en op de bestelpagina staat.
- **Bon met volgnummer printen:** meldt een klant zich bij `/pickup` (QR-code scannen) terwijl de bestelling nog niet is ingepakt, dan print de bonprinter een bonnetje met het A-nummer (alleen de bon, geen sticker). De klant kijkt op het klantscherm en komt terug bij Klaar. U kiest op welke printer (leeg = automatisch). Op `/pickup` staat een knop om de bon opnieuw te printen.
- **Afhaalnummers altijd tonen** (klantscherm): zie hieronder.

## Scherm voor klanten (`/klantscherm`)

Een vrolijk oud-en-nieuw-scherm voor de klanten aan de kraam, met vuurwerk, confetti en oliebollen. Het laat alleen **nummers** zien, geen namen en geen producten:

- **Wordt gebakken:** de bestellingen die nog gemaakt worden. Aan de kraam bestelde nummers staan als **K7** (of **S3** voor een snelle bestelling), online bestellingen als **A21**. Online bestellingen staan hier normaal niet op: ze verschijnen pas als ze **te laat** zijn, dus als het afhaalblok al is begonnen en de bestelling nog niet is ingepakt.
- **Klaar! Kom ze halen:** kraambestellingen die op **Klaar** staan, in het groen. Staat een kraambestelling langer klaar dan de instelling **Klaar blijft staan (kraam)** (standaard 15 minuten, 0 = nooit) zonder dat hij als meegegeven is afgetikt, dan verdwijnt hij van het klantscherm; op `/kraam` blijft hij staan. Met **Afhaalnummers altijd tonen** staan online bestellingen (A-nummers) ook bij Klaar zodra ze zijn ingepakt, en bij Wordt gebakken zolang ze nog niet zijn ingepakt (vanaf 15 minuten voor het afhaalblok). Een online bestelling die te laat was en daarna alsnog is ingepakt, komt hier ook te staan, zodat de wachtende klant het ziet. Een nummer dat net klaar is, pulseert een halve minuut. Zodra een bestelling is afgehaald (`/pickup`) of meegegeven (`/kraam`), verdwijnt het nummer.
- **Animatie:** zodra een bestelling klaar is, vliegt het nummer van "Wordt gebakken" naar "Klaar" (en kleurt onderweg groen). Een nieuw nummer ploft erin. Is de bestelling afgehaald of meegegeven, dan ploft het nummer uiteen als vuurwerk. Als de animatie om wat voor reden ook niet kan, werkt het scherm gewoon door zonder.
- **Verdeling:** de twee vlakken zijn even breed. Staan er veel meer nummers in het ene vlak dan in het andere (bijvoorbeeld bij vertraging in "Wordt gebakken"), dan krijgt dat vlak in stappen meer ruimte, tot ongeveer 65%. Op een staand scherm geldt hetzelfde voor de hoogte.
- **Is er niets klaar?** Dan staat er rechts geen "niets klaar" maar een vrolijke tekst met een grote oliebol: "Bijna klaar, hier verschijnt uw nummer" als er wel besteld is, en "Geen wachtrij, bestel nu" als het rustig is.
- **Meldingen over het hele scherm:** af en toe verdwijnt het scherm een paar seconden achter een melding, bijvoorbeeld met een pijl: "Online besteld? Afhalen kan aan de linkerkant van de kraam". U kunt maximaal 20 meldingen maken; ze komen om de beurt. Heeft u er geen, dan komt er nooit een melding. Is de wachtrij helemaal leeg, dan ziet u alleen de meldingen, de een na de ander, met een zachte overgang (het gewone scherm schemert er niet tussendoor). Komt er een bestelling bij, dan verdwijnt de melding meteen en ziet u het gewone scherm. Verandert er iets in de nummers, dan verdwijnt een melding ook meteen, zodat u de animatie ziet. **Eigen duur per slide:** in het beheer (Klantscherm, per slide) kunt u bij een slide invullen hoeveel seconden hij in beeld blijft, bijvoorbeeld 30 voor de prijslijst. Leeg betekent de gewone slideduur. Een langere slide maakt alleen zijn eigen ronde langer; de andere slides en het overzicht met de nummers blijven even lang. De 'te laat'-meldingen hebben geen eigen duur.
- **Animatie:** zodra een bestelling klaar is, vliegt het nummer van "Wordt gebakken" naar "Klaar" (en kleurt onderweg groen). Is de bestelling afgehaald of meegegeven, dan ploft het nummer uiteen als vuurwerk. Als de animatie om wat voor reden ook niet kan, werkt het scherm gewoon door zonder.
- **Is er niets klaar?** Dan staat er rechts geen "niets klaar" maar een vrolijke tekst met een grote oliebol: "Bijna klaar, hier verschijnt uw nummer" als er wel besteld is, en "Geen wachtrij, bestel nu" als het rustig is.
- Onderaan wisselen vrolijke teksten en staat de uitleg "K of S = aan de kraam besteld, A = online bestelling". De titel is "Gelukkig *jaartal*!" (vanaf november het volgende jaar).

<p align="center"><img src="klantscherm.png" alt="Het klantscherm met testgegevens" width="520"> <img src="klantscherm-rustig.png" alt="Rechts: geen wachtrij" width="520"><br><img src="klantscherm-melding.png" alt="De melding voor online bestellingen" width="520"> <img src="klantscherm-koffie.png" alt="De melding voor koffie en warme chocolademelk" width="520"> <img src="klantscherm-draaiorgel.png" alt="De melding over het draaiorgel" width="520"> <img src="klantscherm-nieuwjaar.png" alt="De nieuwjaarswens" width="520"> <img src="klantscherm-opwarmen.png" alt="De tip om oliebollen thuis op te warmen" width="520"> <img src="klantscherm-weetjes.png" alt="De acht meldingen met oliebollen weetjes" width="520"></p>

### Meldingen bij vertraging

Twee meldingen komen **alleen** in beeld zolang er echt vertraging is, met excuses en een positieve draai (gratis koffie en warme chocolademelk op de tafel buiten en het draaiorgel). Ze gaan voor op de gewone meldingen en verdwijnen vanzelf zodra de situatie voorbij is (binnen een paar seconden, bij de volgende verversing).

- **Online bestellingen te laat** (`klantscherm-telaat-online.html`): zodra er online bestellingen als **A-nummer** bij "Wordt gebakken" staan (het afhaalblok is begonnen en de bestelling is nog niet ingepakt). Zijn ze ingepakt, dan verdwijnt de melding.
- **Wachttijd aan de kraam** (`klantscherm-telaat-kraam.html`): zodra een K-bestelling langer dan 15 minuten open staat. De melding toont de **verwachte wachttijd**: het gemiddelde van wat het de laatste uur duurde van invoeren tot klaar, minstens zo lang als de oudste bestelling nu al wacht, naar boven afgerond op 5 minuten (`{{wacht}}` in het bestand). Staat er niets meer langer dan 15 minuten open, dan verdwijnt de melding. Zolang die melding speelt, staan **onderaan het scherm** ook andere teksten (met dezelfde wachttijd), uit `klantscherm-onderaan-telaat.html`. Zodra het voorbij is komen de gewone teksten terug.

<p align="center"><img src="klantscherm-telaat-online.png" alt="Melding: online bestellingen te laat" width="520"> <img src="klantscherm-telaat-kraam.png" alt="Melding: wachttijd aan de kraam" width="520"></p>

Hoe vaak ze terugkomen stelt u in `config.php` in, net als bij de andere meldingen: niet in seconden maar **om de zoveel beurten** (`KLANT_TELAAT_ONLINE_BEURTEN` en `KLANT_TELAAT_KRAAM_BEURTEN`, 2 tot 100, 0 = nooit). Een beurt is een melding in de rij, dus zonder aanpassing duurt een beurt een minuut: met standaard 4 en 5 komt de online-melding om de ~4 minuten en de wachttijdmelding om de ~5 minuten, zolang die situatie speelt. Ze blijven net zo lang staan als de andere meldingen (`KLANT_MELDING_DUUR`) en schuiven een beurt op als ze met een andere vaste melding samenvallen. Anders dan de gewone meldingen blijven ze ook staan als er net iets in de nummers veranderde. Zet u de meldingen helemaal uit (`KLANT_BEURT_SEC` = 0), dan komen deze ook niet. Tekst aanpassen kan in de twee bestanden in `templates/klantscherm/`.

### Teksten aanpassen (templates)

De teksten staan in losse bestanten in `templates/klantscherm/`. U past ze aan met een tekstverwerker en uploadt ze. Het scherm neemt een wijziging binnen een paar seconden over, zonder opnieuw laden.

| Bestand | Wat |
|---|---|
| `klantscherm-onderaan.html` | De teksten onderaan, een per regel. Regels die met `#` beginnen of leeg zijn tellen niet mee. |
| `klantscherm-rechts.html` | De tekst rechts als er niets klaar is (twee standen: `leeg` en `wachten`). |
| `klantscherm-melding-1-afhalen.html` | Een melding over het hele scherm. Meer meldingen? Kopieer het bestand naar `klantscherm-melding-2-iets.html` (de naam moet beginnen met `klantscherm-melding-` en op `.html` eindigen; de volgorde is die van de bestandsnamen). Verwijder alle meldingbestanden en er komt nooit een melding. |
| `klantscherm-melding-2-koffie.html` | Melding over koffie en warme chocolademelk op de tafel buiten, met mokjes, stoom en sneeuw. Niet nodig? Verwijder het bestand. |
| `klantscherm-melding-3-draaiorgel.html` | Melding over het draaiorgel met vrolijke muziek, met slingers, dansend orgel, knipperende lampjes en zwevende noten. Niet nodig? Verwijder het bestand. |
| `klantscherm-melding-4-nieuwjaar.html` | Nieuwjaarswens met oliebollen, partyhoedje, vuurwerk en confetti. De groet springt in beeld en blijft af en toe hoppen. `{{bedrijf}}` wordt de bedrijfsnaam en `{{jaar}}` het nieuwe jaar (vanaf november het volgende jaar). Niet nodig? Verwijder het bestand. |
| `klantscherm-melding-5-opwarmen.html` | Tip om oliebollen thuis op te warmen: heteluchtoven, airfryer en gewone oven, bij voorkeur niet in de magnetron. |
| `klantscherm-melding-6-weetjes-geschiedenis.html` | Weetjes. 1652, 1667 en 1868, met een schilderijlijst en kaarslicht. |
| `klantscherm-melding-7-weetjes-oudjaar.html` | Weetjes. Waarom met oud en nieuw, met zingende oliebollen in de sneeuw. |
| `klantscherm-melding-8-weetjes-bakken.html` | Weetjes. Wat er in de pan gebeurt, in drie stappen. |
| `klantscherm-melding-10-weetjes-krenten.html` | Weetjes. Met of zonder krenten: 65% tegen 35%. |
| `klantscherm-melding-11-weetjes-wereld.html` | Weetjes. Namen in andere landen, met een wereldbol waarop de vijf landen met een stip staan (zelfde kleur als in de tekstballon). |
| `klantscherm-melding-12-weetjes-donut.html` | Weetjes. De oliekoek als opa van de donut. |
| `klantscherm-melding-13-weetjes-cijfers.html` | Weetjes. Drie kaarten met grote getallen. |
| `klantscherm-melding-14-bedankt-carnaval.html` | Bedankt voor de klandizie en in het nieuwe jaar nog tot carnaval, met een rood-gouden zegel, een oliebol met narrenkap, slingers, vlaggetjes en confetti. `{{bedrijf}}` wordt de bedrijfsnaam en `{{jaar}}` het nieuwe jaar. Is carnaval voorbij? Verwijder het bestand. |
| `klantscherm-melding-15-prijslijst.html` | Prijslijst in drie kaarten: oliebollen en krentenbollen (7 voor € 10, 12 voor € 15, los € 1,50), beignets en gebak, suikerwafels. De bedragen staan in het bestand zelf; veranderen de prijzen, pas ze daar aan. Niet nodig? Verwijder het bestand. |
| `klantscherm-onderaan-telaat.html` | De teksten onderaan zolang een K-bestelling te lang openstaat (`KLANT_TELAAT_KRAAM_MIN`), in plaats van `klantscherm-onderaan.html`. Zelfde opzet: een tekst per regel, `{{wacht}}` = verwachte wachttijd in minuten. Ontbreekt het bestand, dan blijven de gewone teksten staan. |
| `klantscherm-telaat-online.html` | Excuses voor online bestellingen die te laat zijn, met koffie en chocolademelk buiten. Komt alleen bij vertraging (zie hierboven), niet in de gewone rij. |
| `klantscherm-telaat-kraam.html` | Verwachte wachttijd aan de kraam (`{{wacht}}` = minuten), met excuses. Komt alleen bij vertraging. Zegt ook dat online bestellingen voorgaan. |

**Nummering:** 1 tot en met 5 zijn de gewone meldingen, 6 tot en met 13 de weetjes. Het scherm toont ze op volgorde van nummer (10 komt dus na 9). Een andere volgorde? Verander het nummer in de bestandsnaam.

**Weetjes:** de bronnen staan klein onderaan elke melding. Een weetje niet meer? Verwijder het bestand. De tekeningen (oliebol met of zonder krenten, gezichtje, muts, brood, donut, aardbol) staan in `klantscherm.html`, zodat de sjablonen klein blijven. Heeft u nog het oude bestand `klantscherm-melding-5-weetjes.html` op de server, verwijder dat dan: de inhoud zit in de nieuwe weetjes.

**Maximaal 20 meldingen:** het scherm gebruikt de eerste 20 bestanden op volgorde van nummer; het zijn er nu 13. Hernoemt u een bestand, verwijder dan het oude van de server, anders ziet u de melding dubbel. Melding 1 (afhalen) komt vaker: op elke derde beurt, dus om de 3 minuten met `KLANT_BEURT_SEC` op 60 (en elke minuut bij een lege wachtrij). De andere twaalf komen daartussen om de beurt, elk ongeveer eens in de 18 minuten. Aanpassen kan met `KLANT_MELDING_1_BEURTEN`. Voor de weetjes is `KLANT_MELDING_DUUR` op 15 prettiger om alles te kunnen lezen.

Gebruik in deze bestanden geen `style="..."`, want de beveiliging van de site blokkeert dat. Ontbreekt een bestand, dan gebruikt het scherm de standaardtekst (zonder meldingbestanden komt er geen melding).

### Timing (config.php)

De meeste instellingen van het klantscherm stelt u in `/admin` in, bij Instellingen onder **Klantscherm: slides en timing** (met live voorbeeld). Wat u daar invult gaat voor. Wat u daar niet invult, komt uit `config.php` (tijden in seconden) of is de standaardwaarde:

| Instelling | Standaard | Betekenis |
|---|---|---|
| `KLANT_VERVERS` | 5 | hoe vaak het scherm de nummers ophaalt (2 tot 60) |
| `KLANT_BEURT_SEC` | 60 | de lengte van een **beurt** in seconden: elke beurt komt er een melding in beeld, geteld van begin tot begin (0 = nooit een melding, ook niet bij een lege wachtrij) |
| `KLANT_MELDING_DUUR` | 10 | hoe lang een melding blijft staan |
| `KLANT_OVERZICHT_DUUR` | uit | hoe lang het overzicht met de nummers blijft staan tussen twee meldingen (3 tot 3600). Zonder deze instelling is dat `KLANT_BEURT_SEC` min `KLANT_MELDING_DUUR`. Vult u hem in, dan is de beurt `KLANT_OVERZICHT_DUUR` + `KLANT_MELDING_DUUR` en telt `KLANT_BEURT_SEC` niet meer mee (behalve 0 = nooit een melding) |
| `KLANT_MELDING_PAUZE` | 15 | na een wijziging in de nummers komt er zoveel seconden geen melding |
| `KLANT_TEKST_WISSEL` | 7 | de tekst onderaan wisselt om de zoveel seconden |
| `KLANT_NIEUW_DUUR` | 30 | een nummer dat net klaar is, pulseert zoveel seconden (0 = niet) |
| `KLANT_LEEG_MELDINGEN` | true | staat er niets in de wachtrij, dan wisselen alleen de meldingen elkaar af (false = altijd gewoon een melding per beurt van `KLANT_BEURT_SEC` seconden) |
| `KLANT_LEEG_DUUR` | 20 | bij een lege wachtrij blijft elke melding zoveel seconden staan (3 tot 300) |

#### Dataverbruik (mobiel internet)

De meldingen en de tekst rechts (samen ongeveer 60 KB) haalt het scherm maar één keer op en onthoudt het, met een versienummer. Daarna krijgt het bij elke verversing alleen de nummers terug: ongeveer 1,7 KB per keer inclusief de kopregels van het verzoek, bij 5 seconden dus ruim 1 MB per uur (voorheen ongeveer 60 KB per keer, dus zo'n 45 MB per uur zonder compressie). Past u een tekst in `templates/klantscherm/` aan, dan krijgt het scherm bij de eerstvolgende verversing alles opnieuw. De antwoorden worden ingepakt (gzip) als de browser dat aankan. De pagina zelf en `klantscherm.css` en `klantscherm.js` (samen zo'n 110 KB) worden alleen opnieuw geladen als u het scherm herlaadt, en het scherm herlaadt zichzelf elke 6 uur. Wilt u nog zuiniger zijn, zet dan `KLANT_VERVERS` hoger (bijvoorbeeld 10).
| `KLANT_MELDING_1_BEURTEN` | 3 | melding 1 (afhalen) komt om de 3 beurten terug (2 tot 100, 0 = gewoon om de beurt) |
| `KLANT_TELAAT_ONLINE_BEURTEN` | 4 | de melding "online bestellingen te laat" komt om de 4 beurten terug, zolang die situatie speelt (2 tot 100, 0 = nooit) |
| `KLANT_TELAAT_ONLINE_VANAF` | 1 | vanaf hoeveel te late online bestellingen die melding komt |
| `KLANT_TELAAT_KRAAM_BEURTEN` | 5 | de wachttijdmelding aan de kraam komt om de 5 beurten terug, zolang er een K-bestelling te lang openstaat (2 tot 100, 0 = nooit) |
| `KLANT_TELAAT_KRAAM_MIN` | 15 | na hoeveel minuten een K-bestelling "te lang" openstaat |
| `KLANT_MELDING_5_BEURTEN` enz. | uit | hetzelfde voor elke andere melding, met het nummer uit de bestandsnaam. Een beurt duurt `KLANT_BEURT_SEC` seconden, of `KLANT_LEEG_DUUR` bij een lege wachtrij. Vallen twee meldingen op dezelfde beurt, dan schuift er een op. Na twee zulke meldingen achter elkaar komt altijd eerst een gewone, zodat de rest ook aan bod komt |

**Namen:** instellingen met `_SEC` of `_DUUR` zijn seconden, instellingen met `_BEURTEN` zijn "om de zoveel beurten". De oude namen `KLANT_MELDING_ELKE`, `KLANT_MELDING_<nummer>_ELKE` en `KLANT_TELAAT_..._ELKE` werken nog, maar gebruik liever de nieuwe.

Voorbeeld: `const KLANT_BEURT_SEC = 90;`. Een wijziging werkt binnen een paar seconden door, zonder het scherm te herladen.

**Instellen:** zet in `config.php` een eigen sleutel van minimaal 16 tekens (`const KLANT_KEY = '...';`) en open op het scherm `https://uw-site.nl/klantscherm?key=...`. Een `KIJKSCHERM_KEY` werkt hier ook, maar dan geeft de link van het klantscherm ook toegang tot het personeelsscherm. Gebruik dus liever een aparte sleutel. De pagina werkt op dezelfde manier als het kijkscherm: zonder aanraking, voor oude tablets, en ze vernieuwt zichzelf elke 5 seconden.

### Slides bekijken in het beheer

In het beheer staat onder **Instellingen en prijzen** het uitklapmenu **Klantscherm: slides en timing**, met daaronder het live voorbeeld. Kies een slide (of de "te laat"-meldingen) en u ziet hem zoals het klantscherm hem toont, liggend of staand, met de teksten zoals ze nu op de website staan. Na het aanpassen van een bestand in `templates/klantscherm/` kiest u **Vernieuwen**. Het voorbeeld werkt alleen als u bent ingelogd en maakt geen verbinding met de bestellingen.

## Instellen

1. Bedenk een lange, willekeurige sleutel (minimaal 16 tekens) en zet die in `config.php`:

   ```php
   const KIJKSCHERM_KEY = 'hier-uw-lange-willekeurige-sleutel';
   ```

   Een sleutel maakt u bijvoorbeeld met `php -r "echo bin2hex(random_bytes(16));"`.
2. Open op de tablet: `https://uw-site.nl/kijkscherm?key=hier-uw-lange-willekeurige-sleutel`
3. Zet de pagina als bladwijzer, of kies in de browser "Toevoegen aan beginscherm" (dan opent hij zonder adresbalk).

Een tablet kan niet inloggen en de sessie van `/admin`, `/prep` en `/kraam` duurt 12 uur. Daarom werkt het kijkscherm met de sleutel in de link. Ingelogde medewerkers kunnen `/kijkscherm` ook zonder sleutel openen.

## Privacy en veiligheid

- De sleutel geeft alleen **lezen** van dit scherm, niets anders. Behandel de link toch als een wachtwoord: deel hem niet en zet hem niet op een website.
- Op het scherm staan alleen **voornamen met de beginletter van de achternaam** ("Piet V."), geen telefoonnummers, e-mailadressen of bedragen. Opmerkingen van klanten staan er wel op, omdat de inpakker die nodig heeft. Hang het scherm dus bij voorkeur zo dat alleen het personeel het ziet.
- Een andere sleutel? Wijzig `KIJKSCHERM_KEY` in `config.php`. De oude link werkt dan niet meer.

## Tips voor de tablet

- **Volledig scherm:** een browser staat dit nooit vanzelf toe, het moet na een aanraking. Op het kijkscherm, het klantscherm en `/kraam` is daarom **een keer ergens tikken** genoeg: de pagina gaat dan op volledig scherm (onderin staat kort "Tik op het scherm voor volledig scherm"). Veegt iemand het scherm terug, dan brengt de volgende tik het weer terug. Wilt u helemaal geen tik nodig hebben, voeg de pagina dan toe aan het beginscherm (in Chrome: menu, "Toevoegen aan startscherm" of "App installeren", doe dit vanaf de link met de sleutel). De pagina start dan zonder adresbalk. Dat werkt het best als `ICON_URL` in `config.php` staat. Voor een kioskopstelling die ook na een herstart zelf start is Fully Kiosk Browser (Android) de beste keuze.
- **Scherm aan houden:** nieuwere browsers doen dit nu zelf zodra u de eerste keer tikt (dezelfde tik als voor volledig scherm). Een oude browser kan dat niet. Zet in de Android-instellingen de schermtime-out op de langste duur, of kies in de ontwikkelaarsopties "Actief blijven" (scherm blijft aan tijdens het opladen), en laat de tablet aan de lader. Een kiosk-app zoals Fully Kiosk Browser doet dit en start de pagina ook na een herstart opnieuw.
- **Helderheid en geluid:** zet de helderheid zo dat het scherm van een afstand leesbaar is. Er komt geen geluid uit.
- **Staand of liggend:** beide werken. Liggend is het overzichtelijkst.
- **Zonder bediening:** de pagina verbergt de muisaanwijzer en heeft geen knoppen. Alleen de eerste keer moet u het adres intypen.
- De pagina vernieuwt zichzelf een keer per 6 uur (alleen als de verbinding dan werkt), zodat een nieuwe versie van het systeem vanzelf wordt opgepikt.

## Voor oude browsers

De pagina is geschreven voor oudere Android-browsers: eenvoudig JavaScript (ES5, zonder moderne functies), geen CSS-grid of variabelen, en de tijd komt van de server in plaats van de klok van de tablet (die loopt op oude tablets vaak fout). Nieuwe browsers werken natuurlijk ook.

## Bonprinter kiezen op /kraam

Heeft u twee bonprinters (elk met een eigen naam, zie [bonnen-svg.md](bonnen-svg.md)), dan toont /kraam bovenin een klein knopje "Printer: ..." zodra beide bekend zijn. Tik erop om voor dit apparaat een printer of Automatisch te kiezen. Bonnen van bestellingen die op dit apparaat worden ingevoerd gaan naar die printer. Is de gekozen printer niet verbonden, dan wordt het knopje rood en blijven de bonnen wachten tot hij weer aan staat. Met een enkele printer ziet u niets extra's.

