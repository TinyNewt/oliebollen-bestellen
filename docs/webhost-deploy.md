# Site op de webhost zetten (met back-up van de database)

Een GitHub-workflow zet de site in de map van de webhost (standaard `public_html/bestel`) en maakt daarvoor eerst een back-up van de database. U hoeft geen zip meer te uploaden. De workflow draait alleen als u hem zelf start.

## Eenmalig instellen

1. Ga in GitHub naar de repo, dan **Settings > Secrets and variables > Actions > New repository secret** en maak drie secrets:

   | Naam | Waarde |
   |---|---|
   | `DEPLOY_HOST` | de servernaam van de webhost, bijvoorbeeld `www123.your-server.de` (bij Hetzner staat die in konsoleH bij de FTP- of SFTP-gegevens) |
   | `DEPLOY_USER` | de gebruikersnaam voor SFTP |
   | `DEPLOY_PASS` | het wachtwoord daarvan |

   Zet deze gegevens nooit in een chatbericht, in een bestand in de repo of in een issue.

2. Optioneel, onder **Variables** op dezelfde pagina. Zonder variabelen geldt wat hier tussen haakjes staat:

   | Naam | Betekenis |
   |---|---|
   | `DEPLOY_DIR` | map op de webhost (`public_html/bestel`) |
   | `DEPLOY_PROTOCOL` | `sftp` (standaard) of `ftps` |
   | `DEPLOY_PORT` | poort (22 voor sftp, 21 voor ftps) |
   | `SITE_URL` | adres van de site voor de controles (`https://bestel.arnoldsfunenfoods.nl`) |
   | `DEPLOY_BACKUPS` | hoeveel back-ups bewaard blijven (30) |
   | `DEPLOY_HOSTKEY` | de vaste hostsleutel van de server, zie hieronder |

3. Start de workflow voor het eerst met **Actions > Site op de webhost zetten > Run workflow** en kies **controle**. Dat schrijft niets: u ziet welke bestanden nieuw of gewijzigd zijn en, bij SFTP, de hostsleutel van de server (`SHA256:...`). Zet die waarde als variable `DEPLOY_HOSTKEY`. Daarna praat de workflow alleen nog met precies die server en wordt het wachtwoord nooit naar een andere server gestuurd.

## Live zetten

**Actions > Site op de webhost zetten > Run workflow > live.** Dit gebeurt, in deze volgorde:

1. Er wordt gecontroleerd of de map een `config.php` bevat. Zo niet, dan stopt alles (dan wijst `DEPLOY_DIR` naar de verkeerde map).
2. De database `data/orders.sqlite` wordt van de webhost gehaald en gecontroleerd. Daarna komt een schone, losse kopie in `data/backups/orders-JJJJMMDD-UUMMSS.sqlite`. Is de database kapot of de kopie niet goed aangekomen, dan stopt alles voordat er iets is bijgewerkt.
3. Er wordt via de website gecontroleerd dat de database en de back-ups **niet** te downloaden zijn. Lukt dat wel, dan wordt de nieuwe back-up weer verwijderd en stopt alles.
4. Van elk bestand dat verandert wordt de vorige versie bewaard in `data/backups/site-vorige-JJJJMMDD-UUMMSS.zip`. Daar staan dus ook ontwerpen in die u op de server zelf had aangepast.
5. Nieuwe en gewijzigde bestanden worden verstuurd, onder een tijdelijke naam en daarna hernoemd. `api.php` en `index.html` gaan als laatste.
6. Een test controleert of `/api/config` goed antwoordt.

Wat nooit gebeurt: `config.php` en alles in `data/` (behalve `data/.htaccess` en de back-ups) worden niet overschreven, en er wordt niets van de webhost verwijderd, behalve (1) de oudste back-ups die dit script zelf heeft gemaakt (de nieuwste 30 blijven staan) en (2) een vaste lijst oude bestanden die de site niet meer gebruikt (`VEROUDERD` bovenin het script: o.a. de oude `bon-*.json`, de oude klantschermteksten in `templates/site/`, `README.md` en `docs/` uit eerdere zips, en `config.example.php`). Die worden eerst bewaard in de zip `site-vorige-….zip`. Uw eigen bestanden blijven altijd staan. Bestanden die niet op de webhost horen (`docs/`, `deploy/`, `linux-bonprinter/`, `windows-bonprinter/`, `linux-omroep/`, `windows-omroep/`, `pi-installatie/`, `README.md`, `LICENSE`, `config.example.php`) gaan niet mee. Welke bestanden meegaan ziet u met `python deploy/webhost/webhost_deploy.py --lijst`.

De back-up staat op dezelfde server als de database. Download af en toe een kopie naar uw eigen computer (webftp: map `data/backups`), voor het geval er met de hele server iets misgaat.

## Alleen een back-up maken

Kies bij Run workflow **backup**. Handig vlak voor een drukke dag of voor u zelf iets in de database verandert.

## Terugzetten

- **Database:** zet de site zo kort mogelijk op slot (of doe dit buiten openingstijd), hernoem `data/orders.sqlite` naar `orders-kapot.sqlite` en kopieer de gewenste back-up uit `data/backups/` naar `data/orders.sqlite`. Bestellingen die na de back-up zijn gemaakt staan er dan niet in.
- **Site-bestanden:** pak `data/backups/site-vorige-....zip` uit en zet de bestanden die u terug wilt op hun plek.

## Als er iets misgaat

| Melding | Wat te doen |
|---|---|
| Inloggen op de webhost is mislukt | Controleer `DEPLOY_USER` en `DEPLOY_PASS`. |
| De hostsleutel is anders dan `DEPLOY_HOSTKEY` | Dat kan kloppen na een serververhuizing; anders niet doorgaan. Er is dan nog niets verstuurd. Haal de nieuwe sleutel op met een controle-run en pas de variable aan als u zeker weet dat de server echt is veranderd. |
| Geen `config.php` in de map | `DEPLOY_DIR` klopt niet. De standaard is `public_html/bestel`, ten opzichte van de map waarin SFTP inlogt. |
| GEVAAR: ... via het web te downloaden | `data/.htaccess` werkt niet op deze server. Laat de database niet in `data/` staan voordat dit is opgelost. |
| Test na het bijwerken mislukt | De site is wel bijgewerkt. Zet de vorige versies terug uit `site-vorige-....zip`, of vraag om hulp met de melding uit de workflow. |

Bij Hetzner is de SFTP-poort 22 en de FTPS-poort 21 (poort 222 is alleen voor SSH op de grotere pakketten en wordt hier niet gebruikt). Werkt SFTP niet op uw pakket, zet dan `DEPLOY_PROTOCOL` op `ftps`. U kunt in konsoleH ook een extra FTP-gebruiker maken met alleen toegang tot de map van de site; zet dan `DEPLOY_DIR` op wat die gebruiker als hoofdmap ziet (de controle-run meldt het als de map niet klopt).

## Zelf draaien

`python deploy/webhost/webhost_deploy.py --modus controle` met de omgevingsvariabelen uit het schema hierboven. De tests staan in `deploy/webhost/test_deploy.py` en draaien met `python -m pytest deploy/webhost` (vereist `pip install -r deploy/webhost/requirements.txt`).
