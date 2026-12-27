<?php
// Pas deze drie regels aan
const MOLLIE_KEY = '';                              // test_xxx of live_xxx; leeg = alleen contant
const ADMIN_PASS = 'kies-een-sterk-wachtwoord';     // wachtwoord voor /admin (gebruikersnaam mag leeg)
const BASE_URL   = 'https://www.jouwdomein.nl/bestellen'; // adres van deze map, zonder slash aan het eind
const PICKUP_PASS = 'kies-een-ander-wachtwoord';  // wachtwoord voor /pickup (personeel aan de kraam, mag alleen afhalen)
const PICKUP_LOCATION = 'Straatnaam 1, Plaats'; // afhaaladres zoals klanten het zien (bestelpagina, bon, mail, factuur)
// const PRIVACY_EMAIL = 'info@jouwdomein.nl'; // optioneel: adres voor privacyvragen (standaard het adres uit MAIL_FROM)
const MAPS_URL   = 'https://maps.app.goo.gl/uw-kaartlink'; // link naar de afhaallocatie (op de bestelpagina, bon en mail)
const LOGO_URL     = '';   // logo bovenaan de bestelpagina: pad t.o.v. BASE_URL, bijv. 'assets/logo.png' (bestand in uw map zetten), of https://... (leeg = geen logo)
const ICON_URL     = '';   // pictogram voor het tabblad en het beginscherm, vierkant, minstens 192x192, bijv. 'assets/icoon.png' (leeg = geen)
const FOOTER_PHONE = '06-12345678';                  // telefoonnummer in de voettekst van de bestelpagina (leeg laten = niet tonen)
const FOOTER_URL   = 'https://www.jouwdomein.nl';   // website in de voettekst, met https:// (leeg laten = niet tonen)
// const KLANT_KEY = '';   // optioneel: scherm voor klanten aan de kraam /klantscherm (alleen nummers: wordt gebakken en klaar). Eigen sleutel van minimaal 16 tekens; open /klantscherm?key=DEZE_SLEUTEL. Een KIOSK_KEY werkt hier ook.
// const PRINT_KEY = '';   // optioneel: bonnenprinter voor bestellingen aan de kraam (aparte Pi-software, zie docs/linux-bonprinter.md). Eigen sleutel van minimaal 16 tekens; leeg = geen bonnen. Dezelfde sleutel gebruikt ook het Windows-programma voor de overzak-labels (api/labels).
// const KIOSK_KEY = '';   // optioneel: kijkscherm /kiosk voor een tablet zonder aanraking. Bedenk een lange willekeurige sleutel (minimaal 16 tekens, bijv. 'php -r "echo bin2hex(random_bytes(16));"') en open op de tablet: /kiosk?key=DEZE_SLEUTEL
// const NOTIFY_EMAIL = 'u@voorbeeld.nl'; // optioneel: uw eigen adres voor een melding bij elke bestelling via een eenmalige link. U kunt het ook in het beheer instellen (Instellingen en prijzen); dat heeft voorrang
const MAIL_FROM   = 'Mijn Oliebollenkraam <bestel@jouwdomein.nl>'; // afzender bevestigingsmails (adres op je eigen domein)

// Bedrijfsgegevens voor op de bon (BTW). Vul KvK en BTW-nummer in; controleer het BTW-percentage met je boekhouder.
const COMPANY_NAME    = 'Mijn Oliebollenkraam'; // naam in titels, mails, bon en factuur
const COMPANY_KVK     = '';   // KvK-nummer
const COMPANY_BTW     = '';   // BTW-identificatienummer (NL…B01)
const INVOICE_PREFIX  = 'OB-';  // voorvoegsel factuurnummer, bijv. OB-2026-0001 (voorkomt dubbele nummers met uw boekhoudpakket)
const INVOICE_START   = 1;      // nummer van de eerste factuur van elk jaar (alleen nuttig als u wilt doortellen)
const INVOICE_LOGO    = '';   // internetadres van uw logo voor op de factuur (of leeg laten en logo.png in de map zetten)
const COMPANY_ADDRESS = '';   // adres van uw bedrijf; staat alleen op de factuur voor zakelijke klanten (niet op de bon)
const VAT_RATE        = 9;    // BTW-percentage op oliebollen e.d. (laag tarief)
// Onzichtbare controle tegen automatisch geplaatste bestellingen (bij elke bestelling die een klant zelf plaatst; niet bij bestellingen die u in het beheer invoert)
// const ORDER_BOT_CHECK  = true;  // false = uit
// const ORDER_CHECK_BITS = 16;    // moeilijkheid van de onzichtbare rekenopdracht (16 = ongeveer een halve seconde, maximaal 20)
// const ORDER_IP_MAX     = 6;     // maximaal zoveel bestellingen per uur vanaf hetzelfde IP-adres

// Timing van het klantscherm (/klantscherm), allemaal in seconden. Verwijder de // voor een regel om de waarde te veranderen.
// const KLANT_VERVERS       = 5;   // hoe vaak het scherm de nummers ophaalt (2 tot 60)
// const KLANT_BEURT_SEC     = 60;  // een beurt duurt zoveel seconden; elke beurt komt er een melding over het hele scherm (0 = nooit een melding)
// const KLANT_MELDING_DUUR  = 10;  // hoe lang een melding blijft staan
// const KLANT_OVERZICHT_DUUR = 45; // hoe lang het overzicht met de nummers blijft staan tussen twee meldingen. Vult u dit in, dan bepaalt dit samen met KLANT_MELDING_DUUR de lengte van een beurt en telt KLANT_BEURT_SEC niet meer mee (behalve 0 = nooit een melding)
// const KLANT_MELDING_PAUZE = 15;  // na een wijziging (nieuw nummer, klaar, afgehaald) komt er zoveel seconden geen melding
// const KLANT_TEKST_WISSEL  = 7;   // de tekst onderaan wisselt om de zoveel seconden
// const KLANT_NIEUW_DUUR    = 30;  // een nummer dat net klaar is, pulseert zoveel seconden (0 = niet)
// const KLANT_LEEG_MELDINGEN = true; // staat er niets in de wachtrij, dan wisselen alleen de meldingen elkaar af, elk KLANT_LEEG_DUUR seconden (false = gewoon om de KLANT_BEURT_SEC seconden)
// const KLANT_LEEG_DUUR       = 20;  // bij een lege wachtrij blijft elke melding zoveel seconden staan (3 tot 300)
// const KLANT_TELAAT_ONLINE_BEURTEN = 4;  // melding "online bestellingen te laat" (met excuses): om de zoveel beurten (hier: elke 4e), zolang er te late online bestellingen op het scherm staan (2 tot 100; 0 = nooit)
// const KLANT_TELAAT_ONLINE_VANAF = 1; // vanaf hoeveel te late online bestellingen die melding komt
// const KLANT_TELAAT_KRAAM_BEURTEN  = 5;  // melding met de verwachte wachttijd aan de kraam: om de zoveel beurten (hier: elke 5e), zolang een K-bestelling te lang openstaat (2 tot 100; 0 = nooit)
// const KLANT_TELAAT_KRAAM_MIN   = 15; // na hoeveel minuten een K-bestelling "te lang" openstaat
// const KLANT_MELDING_1_BEURTEN  = 3;   // melding 1 (afhalen voor online bestellingen) komt om de zoveel beurten terug (hier: elke 3e; 2 tot 100; 0 = gewoon om de beurt)
// const KLANT_MELDING_5_BEURTEN  = 5;   // dit kan voor elke melding: gebruik het nummer uit de bestandsnaam, hier melding 5 (opwarmen) om de 5 beurten
