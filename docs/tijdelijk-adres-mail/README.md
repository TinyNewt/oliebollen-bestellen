# Tijdelijk adres mailen (domein besteloliebol.nl geblokkeerd)

Eenmalig script om twee groepen te mailen over het tijdelijke adres `https://bestel.arnoldsfunenfoods.nl`:

1. **Zakelijke klanten** met een bevestigde bestelling (betaald of nog te betalen): per bestelling een knop naar de **bon** (met QR-code) en de **factuur** (PDF) op het nieuwe adres.
2. **Mensen met een nog niet gebruikte eenmalige bestel-link** (bij de link is een e-mailadres bewaard, de afhaaldatum is nog niet voorbij): de nieuwe link `/?k=...`.

Wie in beide groepen valt, krijgt **een** mail met **alleen de nieuwe bestel-link** (om verwarring te voorkomen); de zakelijke bestelling wordt dan niet in die mail genoemd. Links zonder e-mailadres worden onderaan het overzicht genoemd, met de nieuwe link om zelf door te sturen.

Dit script staat in `docs/` en wordt dus nooit door de deploy meegestuurd. U uploadt het zelf.

## Gebruik

1. Open `tijdelijk_adres_mail.php` en vul bovenin in: `SLEUTEL` (een lang wachtwoord, alleen voor de browser), controleer `VAN` en `ANTWOORD`.
   Gebruik als afzender een adres op een domein dat **wel** werkt (bijv. @arnoldsfunenfoods.nl). Een afzender @besteloliebol.nl kan nu niet goed worden gecontroleerd en belandt eerder in de spam.
2. Upload het naar dezelfde map als `config.php` (`public_html/bestel`).
3. **Proefdraai** (verstuurt niets): `https://bestel.arnoldsfunenfoods.nl/tijdelijk_adres_mail.php?sleutel=UW_SLEUTEL`
4. **Proefmail naar uzelf**: voeg `&test=uw@adres.nl` toe.
5. **Versturen**: voeg `&versturen=1` toe. Er gaan maximaal 40 mails per keer (instelbaar); start opnieuw voor de rest.
   Wie al een mail kreeg, staat in `data/tijdelijk-adres-verstuurd.txt` en krijgt er geen tweede.
6. **Verwijder het script en het logbestand** van de webhost als u klaar bent.

Via SSH kan ook: `php tijdelijk_adres_mail.php`, `--test=adres`, `--versturen`.
