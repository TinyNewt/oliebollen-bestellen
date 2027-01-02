# Mailing (bedankt + Google-review)

De pagina **`/mailing`** (alleen voor accounts met de rol beheerder; ook te vinden onder "Pagina's en links" in `/admin`) verstuurt eenmalig een mail aan klanten van het huidige seizoen, met beste wensen en een verzoek om een review op Google.

**Wie krijgt de mail:** iedereen met een **betaalde en afgehaalde** online bestelling (of via link, handmatig of voorrang) sinds "Nieuw seizoen", met een geldig e-mailadres. Elk adres krijgt de mail maar een keer (ook als er meerdere bestellingen zijn; de naam van de laatste bestelling wordt gebruikt). Kraambestellingen hebben geen e-mailadres en doen dus niet mee. Wie zich afmeldt (link onderaan de mail) wordt overgeslagen. Per seizoen is er een mailing: na een nieuw seizoen kan er weer een.

**Afzendernaam:** op de pagina kunt u de naam van de afzender aanpassen (bijvoorbeeld "Oliebollenkraam Arnolds Fun & Foods"), zodat klanten direct weten van wie de mail is. Het e-mailadres blijft dat uit `MAIL_FROM` in `config.php`; de naam geldt alleen voor deze mailing (ook voor de proefmail), niet voor de andere mails van het systeem. Laat u het veld leeg, dan blijft de naam uit `MAIL_FROM` gebruikt.

**Logo:** bovenaan de mail staat uw logo, ingesloten in de mail zelf (dus niet online gelinkt, het verschijnt ook als de ontvanger externe afbeeldingen blokkeert). Het logo wordt voor de mail opgeschoond: op een witte achtergrond gezet (geen grijze randen bij transparantie) en verkleind tot maximaal 480x160 pixels, dus scherp op telefoons en nooit opgerekt. Welk logo: het "Eigen logo-adres voor de mail" op de pagina, anders `LOGO_URL`, `INVOICE_LOGO`, `logo.png` in de map van de site en pas daarna het bonlogo (dat is soms een zwart-wit plaatje voor de printer). PNG, JPG, GIF of WebP (geen SVG); gebruik liefst minstens 480 pixels breed. Op de pagina kunt u het logo aan of uit zetten en ziet u of het gevonden is.

**Aanhef:** `{{naam}}` is de aanspreeknaam, niet de ingevulde naam. Bij "Jan Jansen" wordt het "Jan", bij "Mevr. de Vries" "mevrouw de Vries", bij "Fam. Bakker" "familie Bakker"; staan er alleen voorletters ("J. Jansen"), een bedrijfsnaam, een e-mailadres of twee namen ("Jan en Marie"), dan wordt het gewoon "klant" ("Beste klant,"). Hoofdletters worden gecorrigeerd ("piet" of "PIET" wordt "Piet"). Een enkel woord wordt als voornaam gezien.

**Werkwijze op de pagina**
1. Vul de **link naar uw Google-review** in (Google Bedrijfsprofiel, "Vraag om beoordelingen") en pas zo nodig onderwerp en bericht aan. Een lege regel begint een nieuwe alinea. Bovenaan de pagina staat een tabel met de variabelen: `{{naam}}`, `{{bedrijf}}`, `{{jaar}}`, `{{knop}}` (de reviewknop, overal te plaatsen; ontbreekt hij, dan komt de knop automatisch onder het bericht) en `{{reviewlink}}` (de link als tekst in een zin). Met **Voorbeeld tonen** ziet u de mail.
2. Stuur een **proefmail** naar uzelf.
3. Druk op **Verzenden**. De pagina verstuurt de mails in kleine groepjes en toont de voortgang. Houd de pagina open; met **Pauzeren** stopt u, met Verzenden gaat u later verder zonder dubbele mails.

**Concept bewaren:** uw tekst, onderwerp, link en uurlimiet worden vanzelf bewaard zodra u even stopt met typen (of met **Opslaan**); u kunt de pagina dus sluiten en later verder gaan. Er is maar een versie. Met **Standaardtekst terugzetten** haalt u onderwerp en bericht weer uit het sjabloon.

**Vooraf en onderweg:** bovenaan de pagina staat hoeveel mails er verstuurd gaan worden en ongeveer hoe lang dat duurt. Elk adres wordt genoteerd **voordat** de mail weggaat. Valt de verbinding weg of geeft PHP een time-out halverwege, dan staat dat ene adres als "onzeker" in de lijst en gaat er nooit een dubbele mail uit. Druk op Verzenden om verder te gaan met de rest; onzekere en mislukte adressen probeert u zo nodig opnieuw met de knop **Onzekere en mislukte opnieuw proberen** (onderbroken adressen komen na 2 minuten vrij).

**Limiet per uur:** veel webhosters beperken het aantal mails per uur. Stel het maximum in op de pagina (standaard 50). Is het bereikt, dan wacht de pagina en gaat zelf door zodra er weer ruimte is.

**Sjabloon:** de opmaak staat in `templates/mail/mailing-review.html` (de eerste regel "Onderwerp:" is het standaardonderwerp), de knop in `templates/mail/mailing-review-knop.html` en de standaardtekst in `templates/mail/mailing-review-bericht.txt`. Wat u op de pagina opslaat gaat voor op de standaardtekst.

**Afmelden:** elke mail heeft een afmeldlink en de header `List-Unsubscribe` (afmelden met een klik in het mailprogramma). Het openen van de link toont eerst een bevestiging; pas de knop meldt af. Afmeldingen staan in de tabel `mailing_optout`, wie al gemaild is in `mailing_sent` (beide in `data/orders.sqlite`).

De privacyverklaring (`templates/site/privacy.html`) noemt deze mail als doel.
