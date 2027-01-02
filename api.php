<?php
ini_set('display_errors', '0'); // geen foutmeldingen in JSON/PNG laten lekken
// Oliebollen bestelsysteem (PHP + SQLite + Mollie). Instellingen staan in config.php
require __DIR__ . '/config.php';
if (!defined('PICKUP_LOCATION')) define('PICKUP_LOCATION', 'Praxis Nijmegen, Van Rosenburgweg 108'); // afhaaladres zoals klanten het zien
if (!defined('PRIVACY_EMAIL')) define('PRIVACY_EMAIL', preg_match('/<([^>]+)>/', MAIL_FROM, $mm) ? $mm[1] : trim(MAIL_FROM)); // contactadres voor privacyvragen
if (!defined('MAPS_URL')) define('MAPS_URL', 'https://maps.app.goo.gl/9DzkwbegL5rzXUby5'); // link naar de afhaallocatie (Google Maps)
if (!defined('KLANT_KEY')) define('KLANT_KEY', ''); // sleutel voor het klantscherm /klantscherm?key=... (minimaal 16 tekens; de KIJKSCHERM_KEY werkt hier ook)
if (!defined('PRINT_KEY')) define('PRINT_KEY', ''); // sleutel voor de bonnenprinter (aparte Pi-software, zie docs/linux-bonprinter.md); minimaal 16 tekens, leeg = bonnen uit
foreach (['KLANT_MELDING_ELKE' => 'KLANT_BEURT_SEC', 'KLANT_TELAAT_ONLINE_ELKE' => 'KLANT_TELAAT_ONLINE_BEURTEN', 'KLANT_TELAAT_KRAAM_ELKE' => 'KLANT_TELAAT_KRAAM_BEURTEN', 'KLANT_MELDING_1_ELKE' => 'KLANT_MELDING_1_BEURTEN'] as $old => $new) if (defined($old) && !defined($new)) define($new, constant($old)); // oude namen uit een eerdere versie blijven werken
if (!defined('KRAAM_KEY')) define('KRAAM_KEY', ''); // sleutel voor het kraamscherm /kraam?key=... op een tablet zonder inlog (minimaal 16 tekens; leeg = alleen met inlog)
if (!defined('KIJKSCHERM_KEY')) define('KIJKSCHERM_KEY', ''); // sleutel voor het kijkscherm /kijkscherm?key=... (minimaal 16 tekens; leeg = alleen voor ingelogde medewerkers)
if (!defined('FOOTER_PHONE')) define('FOOTER_PHONE', ''); // telefoonnummer in de voettekst van de bestelpagina (leeg = niet tonen)
if (!defined('FOOTER_URL')) define('FOOTER_URL', ''); // website in de voettekst, met https:// (leeg = niet tonen)
if (!defined('LOGO_URL')) define('LOGO_URL', ''); // logo bovenaan de bestelpagina: https://... of een pad t.o.v. BASE_URL, bijv. assets/logo.png (leeg = geen logo)
if (!defined('ICON_URL')) define('ICON_URL', ''); // pictogram voor het tabblad en het beginscherm (leeg = geen)
if (!defined('STOP_URL')) define('STOP_URL', FOOTER_URL); // waar klanten heen gaan als het seizoen gestopt is (standaard de website uit de voettekst; leeg = niet doorsturen)
if (!defined('STOP_SECS')) define('STOP_SECS', 20);
if (!defined('ORDER_BOT_CHECK')) define('ORDER_BOT_CHECK', true); // onzichtbare controle bij elke bestelling die een klant zelf plaatst (contant of online, ook via een eenmalige link; niet bij bestellingen die u in het beheer invoert)
if (!defined('ORDER_CHECK_BITS')) define('ORDER_CHECK_BITS', 16); // moeilijkheid van de rekenopdracht; 16 = ongeveer een halve seconde. Elke +1 is dubbel zo zwaar (maximaal 20)
if (!defined('ORDER_IP_MAX')) define('ORDER_IP_MAX', 6); // maximaal zoveel bestellingen per uur vanaf hetzelfde IP-adres (gedeeld wifi: ruim genoeg)
if (!defined('INVOICE_PREFIX')) define('INVOICE_PREFIX', 'OB-'); // voorvoegsel factuurnummer, zodat het niet botst met uw eigen boekhoudpakket
if (!defined('INVOICE_START')) define('INVOICE_START', 1);   // eerste factuurnummer van elk jaar
if (!defined('INVOICE_LOGO')) define('INVOICE_LOGO', ''); // volledige internetadres van uw logo voor op de factuur; leeg = logo.png in de map zelf
if (!defined('COMPANY_ADDRESS')) define('COMPANY_ADDRESS', ''); // adres op de factuur (verplicht op een factuur); komt NIET op de bon
defined('MAIL_FROM') || define('MAIL_FROM', 'bestel@' . preg_replace('/^www\./', '', $_SERVER['HTTP_HOST'] ?? 'localhost'));
defined('PICKUP_PASS') || define('PICKUP_PASS', ''); // wachtwoord voor /pickup (personeel aan de kraam); leeg = alleen het beheerwachtwoord werkt
defined('COMPANY_NAME') || define('COMPANY_NAME', 'Arnolds Fun & Foods');
defined('COMPANY_KVK') || define('COMPANY_KVK', '');
defined('COMPANY_BTW') || define('COMPANY_BTW', '');
defined('VAT_RATE') || define('VAT_RATE', 9); // BTW-percentage dat op nieuwe bestellingen wordt vastgelegd
date_default_timezone_set('Europe/Amsterdam');
$dir = __DIR__ . '/data';
if (!is_dir($dir)) {
    mkdir($dir, 0755);
    file_put_contents("$dir/.htaccess", "<IfModule mod_authz_core.c>\nRequire all denied\n</IfModule>\n<IfModule !mod_authz_core.c>\nDeny from all\n</IfModule>\n");
}
$db = new PDO('sqlite:' . $dir . '/orders.sqlite');
$db->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
$db->exec("create table if not exists settings(k text primary key,v text)");
$db->exec("create table if not exists users(id integer primary key autoincrement,username text unique collate nocase,hash text,role text,active integer default 1,created integer,last_login integer)");
$db->exec("create table if not exists loginfail(k text primary key,n integer,ts integer,until integer)"); // foute inlogpogingen per gebruiker (niet per IP-adres)
$db->exec("create table if not exists mailing_sent(campaign text,email text,ts integer,ok integer,tries integer,primary key(campaign,email))"); // mailing: wie is al gemaild
$db->exec("create table if not exists mailing_optout(email text primary key,ts integer)"); // afgemeld via de link in de mailing
$db->exec("create table if not exists audit(id integer primary key autoincrement,ts integer,user text,role text,action text,detail text)");
$db->exec("create table if not exists orders(id integer primary key autoincrement,name text,phone text,date text,slot text,
 items text,total integer,method text,status text,source text,pay_id text,created integer)");
foreach (['arrived integer default 0', 'done integer default 0', 'token text', 'email text', 'discount integer default 0', 'mailed integer default 0', 'adjust integer default 0', 'cancel_reason text', 'vat integer', 'done_at integer', 'note text', 'paypick integer default 0', 'perbag text', 'packed_at integer', 'link text', 'biz text', 'refunded integer default 0', 'paid_amt integer', 'snr integer', 'pay_extra text', 'top_id text', 'invno text', 'invdate integer', 'paid_at integer', 'ownmail integer default 0', 'zakcode text', 'invsup text'] as $c) {
    try { $db->exec("alter table orders add column $c"); } catch (Exception $e) {} // migraties
}
// zakcode: een eigen, willekeurige code per bestelling voor de QR-code op de overzakken. Anders dan 'token' geeft deze code geen toegang tot de bestelling: alleen de medewerkerspagina's (/prep, /pickup, /admin) kunnen er iets mee.
$db->exec("create index if not exists orders_zakcode on orders(zakcode)");
$db->exec("create trigger if not exists orders_zakcode_nieuw after insert on orders when new.zakcode is null or new.zakcode='' begin update orders set zakcode=lower(hex(randomblob(12))) where id=new.id; end");
if ($db->query("select 1 from orders where zakcode is null or zakcode='' limit 1")->fetchColumn()) $db->exec("update orders set zakcode=lower(hex(randomblob(12))) where zakcode is null or zakcode=''"); // bestaande bestellingen krijgen er alsnog een
$db->exec("create table if not exists lookups(k text,ts integer)");
$db->exec("create table if not exists invdocs(id integer primary key autoincrement,order_id integer,no text,kind text,ref text,ts integer,data text)"); // eerdere facturen en creditfacturen (vaste momentopname)
$db->exec("create table if not exists refunds(id integer primary key autoincrement,order_id integer,rid text,amount integer,status text,ts integer,user text,reason text)"); // terugbetalingen via Mollie
$db->exec("create table if not exists links(token text primary key, date text, slot text, label text, created integer)"); // eenmalige bestel-links met vaste datum/tijd
foreach (['message text', 'email text', 'sent integer', 'dtype text', 'dval integer', 'cashmode text', 'choose integer default 0', 'caps integer default 0', 'cdates text', 'cslots text', 'closing integer default 0', 'tfrom text', 'tto text', 'fonly integer default 0'] as $c) { try { $db->exec("alter table links add column $c"); } catch (Exception $e) {} }
try { $db->exec("alter table links add column xdates text"); $db->exec("update links set tfrom=null, tto=null, fonly=0 where tfrom is not null"); } catch (Exception $e) {} // extra dagen met eigen tijd; een eerdere versie van 'eigen tijd' (op de gewone dagen) is vervangen
$db->exec("create table if not exists pickup_scans(order_id integer, bag integer, total integer, ts integer, primary key(order_id, bag))"); // gescande overzakken per bestelling
try { $db->exec("alter table walkin add column kind text default ''"); } catch (Exception $e) {} // '' = gewone bestelling (K-nummer), 'S' = snelle kleine bestelling (S-nummer, eigen reeks, voorrang)
$db->exec("create table if not exists walkin_print(wid integer primary key, req integer default 1, done_req integer default 0, printer text default '')"); // wachtrij voor de bonnenprinter: req = aantal keer dat een bon is gevraagd, done_req = hoeveel daarvan de printer heeft afgehandeld
try { $db->exec("alter table walkin_print add column printer text default ''"); } catch (Exception $e) {} // oudere installaties: printer = naam van de bonprinter die deze bon moet printen ('' = de eerste die ophaalt)
$db->exec("create table if not exists wacht_print(oid integer primary key, req integer default 1, done_req integer default 0, printer text default '', ts integer default 0)"); // bon met volgnummer voor een online bestelling die zich meldt terwijl hij nog niet klaarstaat (zelfde bonprinter als de K-bonnen); oid = bestelnummer
$db->exec("create table if not exists bon_printers(name text primary key, seen integer default 0, err text default '')"); // bonprinters met een naam (BON_NAME), voor de keuze op /kraam
$db->exec("create table if not exists walkin_stat(wid integer, created integer, day text, items text, total integer, primary key(wid, created))"); // statistiek van de kraamverkoop: zonder K-nummer, blijft bestaan na een reset van de K-nummers
foreach (['ready_at', 'done_at'] as $c) if (!in_array($c, array_column($db->query('pragma table_info(walkin_stat)')->fetchAll(PDO::FETCH_ASSOC), 'name'), true)) $db->exec("alter table walkin_stat add column $c integer"); // tijden voor de uurstatistiek
$db->exec("create table if not exists walkin(id integer primary key autoincrement,day text,nr integer,items text,paid integer default 0,status text default 'open',created integer,ready_at integer,done_at integer)"); // bestellingen aan de kraam (wachtrij naast de online bestellingen; geen bedragen, de kassa blijft in Zettle)
$db->exec("update orders set token=lower(hex(randomblob(12))) where token is null or token=''");

// Standaardinstellingen (prijzen in cent). Producten met dezelfde 'group' tellen samen voor de staffel.
const DEF = '{"cap":15,"deadline":"2026-12-29 16:00","dates":["2026-12-30","2026-12-31"],"slots":["10:30 - 11:00","11:30 - 12:00","12:30 - 13:00","13:30 - 14:00","14:30 - 15:00","15:30 - 16:00"],"products":[{"id":"olie","name":"Oliebol","price":125,"group":"bollen","deals":[{"qty":12,"price":1250},{"qty":6,"price":700}],"bag":"bollen","bagcap":12},{"id":"krent","name":"Krenten/rozijnenbol","price":125,"group":"bollen","deals":[],"bag":"bollen","bagcap":12},{"id":"appel","name":"Appelbeignet","price":250,"group":"","deals":[{"qty":5,"price":1100}],"bag":"appel","bagcap":5},{"id":"berl","name":"Berlinerbol","price":350,"group":"","deals":[],"bag":"","bagcap":0}],"overbag":3}';

function q($sql, $a = []) { global $db; $s = $db->prepare($sql); $s->execute($a); return $s; }
function getS() { $r = q("select v from settings where k='s2'")->fetchColumn(); return json_decode($r ?: DEF, true); }
// Maximum per dag + tijdblok: eigen waarde uit de instellingen, anders het standaardmaximum
function toColon($s) { return preg_replace('/(\d{1,2})\.(\d{2})/', '$1:$2', (string)$s); } // 10.30 -> 10:30
// Tijdblokken staan in de database zonder 'uur' (10:30 - 11:00); alleen bij het tonen wordt ' uur' toegevoegd
function normSlot($s) { return trim(preg_replace('/\s*(?:uur|u)$/iu', '', trim(preg_replace('/\s+/u', ' ', preg_replace('/\s*[\x{2013}\x{2014}]\s*/u', ' - ', toColon($s)))))); } // een lange streep tussen de tijden wordt een koppelstreepje
function fslot($s) { $s = (string)$s; return preg_match('/^\d{1,2}:\d{2} - \d{1,2}:\d{2}$/', $s) ? $s . ' uur' : $s; }
function capOf($s, $d, $t) { return isset($s['caps'][$d][$t]) ? (int)$s['caps'][$d][$t] : (int)$s['cap']; }
function used($d, $t) {
    return (int)q("select count(*) from orders where date=? and slot=? and
      (status in ('paid','unpaid') or (status='pending' and created>?))", [$d, $t, time() - 1200])->fetchColumn();
}
// Maximaal aantal stuks per tijdblok per productgroep (producten met dezelfde 'group' tellen samen; anders het product zelf)
function groupMap($s) { $m = []; foreach ($s['products'] as $p) $m[$p['id']] = $p['group'] ?: $p['id']; return $m; }
// Poedersuiker (alleen intern, op /prep): per bestelling 1 zakje per begonnen N stuks van de ingestelde productgroep (standaard 6 stuks van de groep 'bollen').
// Instellingen: sugarPer (0 = uit) en sugarGroup. Staat niet op de bon, de labels of de klantpagina's.
function sugarFor($items, $s) {
    $per = (int)($s['sugarPer'] ?? 6); $grp = mb_strtolower(trim((string)($s['sugarGroup'] ?? 'bollen')));
    if ($per < 1 || $grp === '') return 0;
    $gm = groupMap($s); $n = 0;
    foreach ($items as $i) if (mb_strtolower((string)($gm[(string)($i['id'] ?? '')] ?? '')) === $grp) $n += (int)($i['qty'] ?? 0);
    return $n > 0 ? (int)ceil($n / $per) : 0;
}
function groupLimits($s) {
    $l = [];
    foreach ($s['products'] as $p) { $g = $p['group'] ?: $p['id']; $mx = (int)($p['slotmax'] ?? 0); if ($mx > 0 && !isset($l[$g])) $l[$g] = $mx; }
    return $l;
}
// Totale voorraad (over alle dagen heen): per product ('stock') en/of per groep ('gstock', één waarde voor de hele groep)
function stockLimits($s) {
    $p = []; $g = [];
    foreach ($s['products'] as $x) {
        if ((int)($x['stock'] ?? 0) > 0) $p[$x['id']] = (int)$x['stock'];
        $gr = $x['group'] ?: $x['id']; if ((int)($x['gstock'] ?? 0) > 0 && !isset($g[$gr])) $g[$gr] = (int)$x['gstock'];
    }
    return ['p' => $p, 'g' => $g];
}
function stockUsed($s) { // verkochte stuks (betaald, contant of net gestarte online betaling) per product en per groep
    $gm = groupMap($s); $p = []; $g = [];
    // alleen bestellingen van het huidige seizoen (sinds 'Nieuw seizoen starten' in het beheer); oudere bestellingen blijven bewaard voor de administratie
    $rows = q("select items from orders where created>=? and (status in ('paid','unpaid') or (status='pending' and created>?))", [(int)($s['seasonStart'] ?? 0), time() - 1200])->fetchAll(PDO::FETCH_COLUMN);
    foreach ($rows as $it) foreach (json_decode($it, true) ?: [] as $l) { $n = (int)$l['qty']; $p[$l['id']] = ($p[$l['id']] ?? 0) + $n; $gr = $gm[$l['id']] ?? $l['id']; $g[$gr] = ($g[$gr] ?? 0) + $n; }
    return ['p' => $p, 'g' => $g];
}
function soldOut($s) { // producten die niet meer te bestellen zijn (alleen id's, nooit aantallen)
    $lim = stockLimits($s); if (!$lim['p'] && !$lim['g']) return [];
    $u = stockUsed($s); $gm = groupMap($s); $out = [];
    foreach ($s['products'] as $x) { $gr = $gm[$x['id']] ?? $x['id'];
        if ((isset($lim['p'][$x['id']]) && ($u['p'][$x['id']] ?? 0) >= $lim['p'][$x['id']]) || (isset($lim['g'][$gr]) && ($u['g'][$gr] ?? 0) >= $lim['g'][$gr])) $out[] = $x['id']; }
    return $out;
}
function stockError($s, $lines, $manual) { // null als er genoeg voorraad is
    $lim = stockLimits($s); if (!$lim['p'] && !$lim['g']) return null;
    $u = stockUsed($s); $gm = groupMap($s); $mp = []; $mg = []; $names = [];
    foreach ($lines as $l) { $n = (int)$l['qty']; $mp[$l['id']] = ($mp[$l['id']] ?? 0) + $n; $gr = $gm[$l['id']] ?? $l['id']; $mg[$gr] = ($mg[$gr] ?? 0) + $n; $names[$l['id']] = $l['name']; }
    foreach ($mp as $id => $n) if (isset($lim['p'][$id]) && ($u['p'][$id] ?? 0) + $n > $lim['p'][$id])
        return $manual ? 'Van ' . $names[$id] . ' zijn nog maar ' . max(0, $lim['p'][$id] - ($u['p'][$id] ?? 0)) . ' stuks op voorraad. Bestel minder, of vink "volle tijdblok toch toestaan" aan.' : 'Helaas, ' . mb_strtolower($names[$id]) . ' is niet meer in deze hoeveelheid beschikbaar. Kies een kleiner aantal of een ander product.';
    foreach ($mg as $gr => $n) if (isset($lim['g'][$gr]) && ($u['g'][$gr] ?? 0) + $n > $lim['g'][$gr])
        return $manual ? 'Van ' . groupLabel($s, $gr) . ' zijn samen nog maar ' . max(0, $lim['g'][$gr] - ($u['g'][$gr] ?? 0)) . ' stuks op voorraad. Bestel minder, of vink "volle tijdblok toch toestaan" aan.' : 'Helaas, ' . groupLabel($s, $gr) . ' is niet meer in deze hoeveelheid beschikbaar. Kies een kleiner aantal of een ander product.';
    return null;
}
function groupLabel($s, $g) {
    $n = [];
    foreach ($s['products'] as $p) if (($p['group'] ?: $p['id']) === $g) $n[] = mb_strtolower($p['name']);
    return implode(' / ', $n);
}
// Aantal stuks per groep dat in een tijdblok al besteld is (betaald, contant of openstaande betaling binnen 20 min)
function usedPieces($d, $t) {
    $gm = groupMap(getS()); $out = [];
    $rows = q("select items from orders where date=? and slot=? and (status in ('paid','unpaid') or (status='pending' and created>?))", [$d, $t, time() - 1200])->fetchAll(PDO::FETCH_COLUMN);
    foreach ($rows as $it) foreach (json_decode($it, true) ?: [] as $l) { $g = $gm[$l['id']] ?? $l['id']; $out[$g] = ($out[$g] ?? 0) + (int)$l['qty']; }
    return $out;
}
// Beveiligingsheaders voor alle antwoorden van de app (de .htaccess zet dezelfde headers voor losse bestanden zoals index.html)
function securityHeaders() {
    header("Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; img-src " . imgSrc() . "; connect-src 'self'; worker-src 'self' blob:; child-src 'self' blob:; frame-ancestors 'self'; form-action 'self'; base-uri 'self'; object-src 'none'");
    header('X-Frame-Options: SAMEORIGIN');
    header('X-Content-Type-Options: nosniff');
    header('Referrer-Policy: strict-origin-when-cross-origin');
    if ((!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off') || strtolower($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '') === 'https') header('Strict-Transport-Security: max-age=31536000');
}
securityHeaders();
function out($d, $code = 200) { http_response_code($code); header('Content-Type: application/json'); echo json_encode($d); exit; }
// Zoals out(), maar ingepakt (gzip) als de browser dat aankan: een JSON-antwoord wordt daar zo'n vijf keer kleiner van
function outGz($d, $code = 200) {
    $j = json_encode($d); http_response_code($code); header('Content-Type: application/json'); header('Vary: Accept-Encoding');
    if (strlen($j) > 600 && function_exists('gzencode') && !ini_get('zlib.output_compression') && !headers_sent() && stripos((string)($_SERVER['HTTP_ACCEPT_ENCODING'] ?? ''), 'gzip') !== false && ($z = gzencode($j, 6)) !== false) { header('Content-Encoding: gzip'); $j = $z; }
    echo $j; exit;
}
function h($s) { return htmlspecialchars((string)$s, ENT_QUOTES, 'UTF-8'); }
function eur($c) { return '€ ' . number_format($c / 100, 2, ',', '.'); }
// Uiterste betaaldatum (Y-m-d): standaard de sluitingsdatum uit de instellingen; bij een afwijkende afhaaldatum/-tijd de dag vóór het afhalen
// Algemene instelling 'betaaldeadline opschorten': voor iedereen geldt dan betalen bij het afhalen (terug uitzetten brengt de deadline weer terug)
function payAtPick($r) { return !empty($r['paypick']) || !empty(getS()['noPayDeadline']); }
// Is er na een wijziging een verschil met wat de klant al betaalde? paid_amt (alleen dan gevuld) = netto ontvangen bedrag; leeg = alles verrekend.
function dueOf($r) { if (($r['status'] ?? '') !== 'unpaid') return 0; return isset($r['paid_amt']) && $r['paid_amt'] !== null ? max(0, (int)$r['total'] - (int)$r['paid_amt']) : (int)$r['total']; }
function creditOf($r) { return (($r['status'] ?? '') === 'paid' && isset($r['paid_amt']) && $r['paid_amt'] !== null) ? max(0, (int)$r['paid_amt'] - (int)$r['total']) : 0; }
function payDeadlineDate($r) {
    $s = getS();
    if (($r['date'] ?? '') === '') return substr($s['deadline'], 0, 10); // link waarbij de klant zelf kiest
    if (!in_array($r['date'], $s['dates'], true) || !in_array($r['slot'], $s['slots'], true)) return date('Y-m-d', strtotime($r['date'] . ' 12:00 -1 day'));
    return substr($s['deadline'], 0, 10);
}
// Eenmalige link: een link is 'gebruikt' zolang er een betaalde, contante of net gestarte online bestelling aan hangt
function klantSlides() { // [bestandsnaam => etiket]: de meldingen van het klantscherm in dezelfde volgorde als op het scherm, plus de 'te laat'-meldingen (voor het voorbeeld in het beheer)
    $mel = [];
    foreach (glob(__DIR__ . '/templates/klantscherm/klantscherm-melding-*.html') ?: [] as $f) { $b = basename($f, '.html'); if (preg_match('/^klantscherm-melding-[\w-]+$/', $b)) $mel[] = $b; }
    sort($mel, SORT_NATURAL);
    $out = [];
    foreach (array_slice($mel, 0, 20) as $b) { preg_match('/^klantscherm-melding-0*(\d+)-?(.*)$/', $b, $x); $out[$b] = ($x[1] ?? '') . '. ' . ucfirst(trim(str_replace('-', ' ', $x[2] ?? $b))); }
    $out['klantscherm-telaat-online'] = 'Te laat: online bestelling';
    $out['klantscherm-telaat-kraam'] = 'Te laat: kraambestelling (voorbeeld: 15 minuten)';
    return $out;
}
// ---- Klantscherm: timing en per slide in/uit en herhaling, instelbaar in het beheer (tabel settings, sleutel 'klant'). Waarden uit een oudere config.php (KLANT_*) gelden alleen nog als beginwaarde. ----
function klantDef() {
    $c = function ($n, $d) { return defined($n) ? constant($n) : $d; };
    $eo = (int)$c('KLANT_TELAAT_ONLINE_BEURTEN', 4); $ek = (int)$c('KLANT_TELAAT_KRAAM_BEURTEN', 5);
    return ['poll' => (int)$c('KLANT_VERVERS', 5), 'beurt' => (int)$c('KLANT_BEURT_SEC', 60), 'duur' => (int)$c('KLANT_MELDING_DUUR', 10), 'overzicht' => (int)$c('KLANT_OVERZICHT_DUUR', 0),
        'pauze' => (int)$c('KLANT_MELDING_PAUZE', 15), 'wissel' => (int)$c('KLANT_TEKST_WISSEL', 7), 'nieuw' => (int)$c('KLANT_NIEUW_DUUR', 30), 'klaarmax' => 15, 'leeg' => (bool)$c('KLANT_LEEG_MELDINGEN', true), 'leegduur' => (int)$c('KLANT_LEEG_DUUR', 20),
        'online' => ['on' => $eo > 0, 'k' => max(2, min(100, $eo ?: 4)), 'vanaf' => max(1, (int)$c('KLANT_TELAAT_ONLINE_VANAF', 1)), 'altijd' => false],
        'kraam' => ['on' => $ek > 0, 'k' => max(2, min(100, $ek ?: 5)), 'min' => max(1, (int)$c('KLANT_TELAAT_KRAAM_MIN', 15)), 'vanaf' => max(1, (int)$c('KLANT_TELAAT_KRAAM_VANAF', 1))], 'slides' => []];
}
function klantSlideDef($b) { // beginwaarde van een slide: aan; herhaling uit config.php (KLANT_MELDING_<nr>_BEURTEN) of, voor slide 1, om de 3 beurten
    $n = preg_match('/^klantscherm-melding-0*(\d+)-/', $b, $x) ? $x[1] : ''; $k = 0;
    if ($n !== '') $k = defined("KLANT_MELDING_{$n}_BEURTEN") ? constant("KLANT_MELDING_{$n}_BEURTEN") : (defined("KLANT_MELDING_{$n}_ELKE") ? constant("KLANT_MELDING_{$n}_ELKE") : ($n === '1' ? 3 : 0));
    return ['on' => true, 'k' => (int)$k, 'd' => 0]; // d: eigen duur in seconden, 0 = de gewone slideduur
}
function wachtInfo($kc, $open) { // geschatte wachttijd aan de kraam: $open = openstaande kraambestellingen als [x, aangemaakt]. 'on' = dezelfde voorwaarde als de te-laat-slide op het klantscherm
    $now = time(); $oud = 0; $laat = 0; $grens = max(1, (int)$kc['kraam']['min']) * 60;
    foreach ($open as $x) { $oud = max($oud, $now - (int)$x[1]); if ($now - (int)$x[1] >= $grens) $laat++; } // $laat: aantal kraambestellingen dat al te lang openstaat
    $dur = []; foreach (q("select created,ready_at from walkin where day=? and ready_at>=? and status in ('ready','done')", [date('Y-m-d'), $now - 3600])->fetchAll(PDO::FETCH_ASSOC) as $r) if ((int)$r['ready_at'] > (int)$r['created']) $dur[] = (int)$r['ready_at'] - (int)$r['created']; // zo lang duurde het de afgelopen uur
    $wacht = max($dur ? array_sum($dur) / count($dur) : 0, $oud); // verwacht: het gemiddelde van het afgelopen uur, minstens zo lang als de oudste bestelling nu al wacht
    return ['laat' => $laat, 'min' => max(5, (int)(ceil($wacht / 60 / 5) * 5)), 'on' => !empty($kc['kraam']['on']) && $open && $laat >= max(1, (int)$kc['kraam']['vanaf'])]; // minuten naar boven afgerond op 5
}
function wachtScherm() { // voor het kijkscherm en het kraamscherm: ['on' => 1 zodra de te-laat-slide speelt (of altijd, als dat in het beheer staat), 'min' => verwachte wachttijd]
    $open = []; foreach (q("select created from walkin where day=? and status='open'", [date('Y-m-d')])->fetchAll(PDO::FETCH_COLUMN) as $c) $open[] = [0, (int)$c];
    $wi = wachtInfo(klantCfg(), $open); $altijd = !empty(getS()['wachtAltijd']);
    return ['on' => ($wi['on'] || $altijd) ? 1 : 0, 'min' => $wi['min']];
}
function klantCfg() {
    $d = klantDef(); $v = json_decode((string)q("select v from settings where k='klant'")->fetchColumn(), true);
    if (!is_array($v)) return $d;
    foreach (['poll', 'beurt', 'duur', 'overzicht', 'pauze', 'wissel', 'nieuw', 'klaarmax', 'leeg', 'leegduur'] as $k) if (array_key_exists($k, $v)) $d[$k] = $v[$k];
    foreach (['online', 'kraam'] as $k) if (isset($v[$k]) && is_array($v[$k])) $d[$k] = array_intersect_key($v[$k], $d[$k]) + $d[$k];
    if (isset($v['slides']) && is_array($v['slides'])) foreach ($v['slides'] as $n => $x) if (is_array($x)) $d['slides'][$n] = ['on' => !empty($x['on']), 'k' => (int)($x['k'] ?? 0), 'd' => (int)($x['d'] ?? 0)];
    return $d;
}
function klantParse($body) { // controleert en schoont de klantscherm-instellingen (opslaan en live voorbeeld); stopt met een foutmelding als iets niet klopt
    $n = function ($v, $lo, $hi) { return max($lo, min($hi, (int)$v)); };
    $o = ['poll' => $n($body['poll'] ?? 5, 2, 60), 'beurt' => $n($body['beurt'] ?? 60, 0, 3600), 'duur' => $n($body['duur'] ?? 10, 3, 300), 'overzicht' => (int)($body['overzicht'] ?? 0) > 0 ? $n($body['overzicht'], 3, 3600) : 0,
        'pauze' => $n($body['pauze'] ?? 15, 0, 300), 'wissel' => $n($body['wissel'] ?? 7, 3, 60), 'nieuw' => $n($body['nieuw'] ?? 30, 0, 300), 'klaarmax' => $n($body['klaarmax'] ?? 15, 0, 240), 'leeg' => !empty($body['leeg']), 'leegduur' => $n($body['leegduur'] ?? 20, 3, 300),
        'online' => ['on' => !empty($body['online']['on']), 'k' => $n($body['online']['k'] ?? 4, 2, 100), 'vanaf' => $n($body['online']['vanaf'] ?? 1, 1, 50), 'altijd' => !empty($body['online']['altijd'])],
        'kraam' => ['on' => !empty($body['kraam']['on']), 'k' => $n($body['kraam']['k'] ?? 5, 2, 100), 'min' => $n($body['kraam']['min'] ?? 15, 1, 240), 'vanaf' => $n($body['kraam']['vanaf'] ?? 1, 1, 50)], 'slides' => []];
    if ($o['beurt'] > 0 && $o['overzicht'] === 0 && $o['duur'] >= $o['beurt']) out(['err' => 'Een slide moet korter duren dan een beurt (nu duurt een slide ' . $o['duur'] . ' en een beurt ' . $o['beurt'] . ' seconden).'], 400);
    foreach (klantSlides() as $nm => $l) if (strpos($nm, 'klantscherm-melding-') === 0 && isset($body['slides'][$nm]) && is_array($body['slides'][$nm])) {
        $k = $n($body['slides'][$nm]['k'] ?? 0, 0, 100); $dd = (int)($body['slides'][$nm]['d'] ?? 0); $o['slides'][$nm] = ['on' => !empty($body['slides'][$nm]['on']), 'k' => $k >= 2 ? $k : 0, 'd' => $dd >= 3 ? $n($dd, 3, 300) : 0];
    }
    return $o;
}
function klantSlideCfg($kc, $b) { return $kc['slides'][$b] ?? klantSlideDef($b); }
function linkXdates($a) { // extra dagen uit het beheer: geldige datums, zonder dubbelen, op volgorde
    $o = []; foreach ((array)$a as $x) { $n = normDate((string)$x); if ($n !== null) $o[$n] = $n; }
    $o = array_values($o); sort($o); return $o;
}
function linkHm($t) { $t = normTime((string)$t); return preg_match('/^\d{2}:\d{2}$/', (string)$t) ? $t : ''; } // een tijd als 09:30, of leeg als dat niet lukt
function linkRow($t) { return preg_match('/^[0-9a-f]{20}$/', (string)$t) ? q("select * from links where token=?", [$t])->fetch(PDO::FETCH_ASSOC) : false; }
function linkDiscAmt($type, $val, $total) { // extra korting via de link, in centen (percentage van het totaal of vast bedrag)
    $val = max(0, (int)$val);
    if ($type === 'pct') return (int)round($total * min(100, $val) / 100);
    if ($type === 'eur') return min($val, (int)$total);
    return 0;
}
function linkDiscText($type, $val) { return $type === 'pct' && $val > 0 ? (int)$val . '%' : ($type === 'eur' && $val > 0 ? eur((int)$val) : ''); }
// Sluitmoment voor bestellen: de sluitingstijd uit de instellingen, of bij een afwijkende dag/tijd (buiten de lijsten) het einde van de dag vóór het afhalen
// Eigen tijd normaliseren: 12.00, 12;00, 12,00, 12-00, 12 00, 1200, 12u00, 12h, 12 uur -> '12:00'. Vrije tekst blijft ongemoeid; een onmogelijke tijd (25:00) geeft null.
function normTime($t) {
    $t = trim((string)$t);
    if (preg_match('/^(\d{1,2})\s*(?:[.:;,\-\/hHuU]|\s)\s*(\d{2})\s*(?:uur|u|h)?$/iu', $t, $m) || preg_match('/^(\d{1,2})(\d{2})\s*(?:uur|u|h)?$/iu', $t, $m)) $hm = [(int)$m[1], (int)$m[2]];
    elseif (preg_match('/^(\d{1,2})\s*(?:uur|u|h)?$/iu', $t, $m)) $hm = [(int)$m[1], 0];
    else return $t;
    return ($hm[0] > 23 || $hm[1] > 59) ? null : sprintf('%02d:%02d', $hm[0], $hm[1]);
}
// Datum normaliseren naar JJJJ-MM-DD: accepteert 30-12-2026, 30/12/2026, 30.12.2026, 30122026, 30-12-26 en JJJJ-MM-DD; anders null
function normDate($d) {
    $d = trim((string)$d);
    if (preg_match('/^(\d{4})-(\d{1,2})-(\d{1,2})$/', $d, $m)) [$y, $mo, $da] = [$m[1], $m[2], $m[3]];
    elseif (preg_match('/^(\d{1,2})\s*[-\/.\s]\s*(\d{1,2})\s*[-\/.\s]\s*(\d{2}|\d{4})$/', $d, $m) || preg_match('/^(\d{2})(\d{2})(\d{4})$/', $d, $m)) [$da, $mo, $y] = [$m[1], $m[2], strlen($m[3]) === 2 ? '20' . $m[3] : $m[3]];
    else return null;
    return checkdate((int)$mo, (int)$da, (int)$y) ? sprintf('%04d-%02d-%02d', $y, $mo, $da) : null;
}
function closingAt($date, $slot) {
    $s = getS();
    if ($date === '' || (in_array($date, $s['dates'], true) && in_array($slot, $s['slots'], true))) return $s['deadline'];
    return payDeadlineDate(['date' => $date, 'slot' => $slot]) . ' 23:59';
}
function linkDays($lk) { // [gewone dagen, extra dagen] waarop met deze link nu nog besteld kan worden
    $s = getS(); $now = date('Y-m-d H:i');
    $std = !empty($lk['fonly']) ? [] : (json_decode((string)($lk['cdates'] ?? ''), true) ?: $s['dates']);
    $xd = json_decode((string)($lk['xdates'] ?? ''), true) ?: [];
    if (!empty($lk['closing'])) { // sluitingstijd geldt: de gewone dagen sluiten op de sluitingstijd, een extra dag de dag ervoor om 23:59
        if ($now > $s['deadline']) $std = [];
        $xd = array_values(array_filter($xd, function ($d) use ($now) { return $now <= closingAt($d, ''); }));
    }
    return [$std, $xd];
}
function linkClosed($lk) { // is de link verlopen (alleen als de sluitingstijd bij de link geldt)?
    if (empty($lk['closing'])) return false;
    if (empty($lk['choose'])) return date('Y-m-d H:i') > closingAt((string)$lk['date'], (string)$lk['slot']);
    [$std, $xd] = linkDays($lk); return !$std && !$xd;
}
function linkCash($lk) { // contantmodus van de link; 'default' volgt de algemene instelling (contant aan/uit)
    $c = (string)($lk['cashmode'] ?? '');
    if ($c === 'default') return (getS()['allowCash'] ?? true) ? (!empty(getS()['noPayDeadline']) ? 'pickup' : 'deadline') : 'off';
    return in_array($c, ['pickup', 'off'], true) ? $c : (!empty(getS()['noPayDeadline']) ? 'pickup' : 'deadline');
}
function linkOrder($t) { return q("select id,name,status from orders where link=? and (status in ('paid','unpaid') or (status='pending' and created>?)) order by id limit 1", [$t, time() - 1200])->fetch(PDO::FETCH_ASSOC); }
function linkParse($body) { // gemeenschappelijke controle voor een nieuwe en een gewijzigde eenmalige link; stopt met een foutmelding (out) als iets niet klopt
    $choose = !empty($body['choose']); $cd = []; $cs = []; $xd = []; $tf = ''; $tt = ''; $fonly = 0; $s0 = getS();
    if ($choose) { // klant kiest zelf: toegestane dagen en tijdblokken, en eventueel extra dagen buiten de ingestelde dagen met een eigen tijd
        $cd = array_values(array_intersect($s0['dates'], (array)($body['cdates'] ?? [])));
        $want = array_map('normSlot', (array)($body['cslots'] ?? [])); $cs = array_values(array_filter($s0['slots'], function ($t) use ($want) { return in_array(normSlot($t), $want, true); })); // tolerant voor 10.30 / 10:30
        $xd = linkXdates($body['xdates'] ?? []);
        foreach ((array)($body['xdates'] ?? []) as $x) if (normDate((string)$x) === null) out(['err' => 'Ongeldige dag "' . h(mb_substr((string)$x, 0, 20)) . '". Gebruik dag-maand-jaar, bijvoorbeeld 31-12-2026.'], 400);
        foreach ($xd as $x) {
            if ($x < date('Y-m-d')) out(['err' => 'De dag ' . nl($x) . ' ' . substr($x, 0, 4) . ' is al voorbij.'], 400);
            if (in_array($x, $s0['dates'], true)) out(['err' => nl($x) . ' staat al bij de ingestelde dagen. Kies dan "De klant kiest zelf een tijdblok" en vink die dag aan.'], 400);
        }
        if (count($xd) > 10) out(['err' => 'Kies hooguit 10 afwijkende dagen.'], 400);
        if ($xd) { // afwijkende dag(en): de gewone dagen en tijdblokken vervallen; een vaste tijd, of een tijd die de klant zelf invult tussen twee tijden
            $cd = []; $cs = []; $fonly = 1;
            $tf = linkHm($body['tfrom'] ?? '');
            if (!empty($body['xfix'])) {
                if ($tf === '') out(['err' => 'Vul bij de afwijkende dag een geldige vaste tijd in, bijvoorbeeld 13:15.'], 400);
                $tt = $tf;
            } else {
                $tt = linkHm($body['tto'] ?? '');
                if ($tf === '' || $tt === '') out(['err' => 'Vul bij "de klant vult zelf een tijd in" een geldige begin- en eindtijd in, bijvoorbeeld 11:30 en 17:30.'], 400);
                if ($tf >= $tt) out(['err' => 'De begintijd moet vóór de eindtijd liggen.'], 400);
            }
        }
        if (!$cd && !$xd) out(['err' => 'Kies minstens één dag.'], 400);
        if ($cd && !$cs) out(['err' => 'Kies minstens één tijdblok.'], 400);
        $d = ''; $t = '';
    } else {
    $d = trim((string)($body['date'] ?? '')); $t = normSlot(mb_substr((string)($body['slot'] ?? ''), 0, 40));
    if (($d = normDate($d)) === null) out(['err' => 'Vul een geldige datum in (dag-maand-jaar).'], 400);
    if ($t === '') out(['err' => 'Kies een tijdblok, vul een tijd in, of laat de klant zelf een tijd invullen tussen twee tijden.'], 400);
    if (($t = normTime($t)) === null) out(['err' => 'Ongeldige tijd. Gebruik bijvoorbeeld 12:00.'], 400);
    }
    if (!empty($body['closing']) && $choose && $xd && linkClosed(['closing' => 1, 'choose' => 1, 'fonly' => $fonly, 'cdates' => $cd ? json_encode($cd) : null, 'xdates' => json_encode($xd)]))
        out(['err' => 'Bestellen op deze dag kan niet meer: de sluitingstijd daarvoor (de dag ervoor om 23:59) is al verstreken, de link zou meteen gesloten zijn. Controleer de datum en het jaar, of zet "sluitingstijd geldt" uit.'], 400);
    if (!empty($body['closing']) && !($choose && $xd) && date('Y-m-d H:i') > closingAt($d, $t)) // een link die meteen gesloten is, heeft geen zin
        out(['err' => $d === '' ? 'De sluitingstijd uit de instellingen is al verstreken, de link zou meteen gesloten zijn. Pas eerst de sluitingstijd aan, of zet "sluitingstijd geldt" uit.' : 'Afhalen op ' . nl($d) . ' ' . substr($d, 0, 4) . ' kan niet meer: de sluitingstijd daarvoor (de dag ervoor om 23:59) is al verstreken, de link zou meteen gesloten zijn. Controleer de datum en het jaar, of zet "sluitingstijd geldt" uit.'], 400);
    $cmode = in_array($body['cashmode'] ?? '', ['pickup', 'off', 'default', 'deadline'], true) ? $body['cashmode'] : 'default';
    $dt = in_array($body['dtype'] ?? '', ['pct', 'eur'], true) ? $body['dtype'] : ''; $dv = max(0, (int)($body['dval'] ?? 0)); if ($dt === 'pct') $dv = min(100, $dv); if ($dv < 1) { $dt = ''; $dv = 0; }
    return ['choose' => $choose, 'cd' => $cd, 'cs' => $cs, 'xd' => $xd, 'tf' => $tf, 'tt' => $tt, 'fonly' => $fonly, 'd' => $d, 't' => $t, 'cmode' => $cmode, 'dt' => $dt, 'dv' => $dv,
        'label' => trim(mb_substr((string)($body['label'] ?? ''), 0, 60)), 'message' => trim(mb_substr((string)($body['message'] ?? ''), 0, 1000)), 'caps' => !empty($body['caps']) ? 1 : 0, 'closing' => ($body['closing'] ?? 1) ? 1 : 0];
}
function linkMailParts($lk) { // [onderwerp, html] van de linkmail
    $ch = !empty($lk['choose']); $xd = $ch ? (json_decode((string)($lk['xdates'] ?? ''), true) ?: []) : [];
    $dd = $ch && !empty($lk['fonly']) && $xd ? payDeadlineDate(['date' => $xd[0], 'slot' => '']) : payDeadlineDate(['date' => $lk['date'], 'slot' => $lk['slot']]);
    $fr = $xd && !empty($lk['tfrom']) && !empty($lk['tto']) ? ' tussen ' . h($lk['tfrom']) . ' en ' . h($lk['tto']) . ' uur' : '';
    $xt = $xd ? implode(' of ', array_map(function ($d) { return h(nl($d)); }, $xd)) : '';
    $fixT = $xd && !empty($lk['tfrom']) && $lk['tfrom'] === ($lk['tto'] ?? ''); // vaste tijd op de afwijkende dag(en)
    $kz = !$ch ? '' : ($fixT && count($xd) > 1 ? 'en daarbij zelf uw afhaaldag kiezen: op ' . $xt . ', telkens om ' . h($lk['tfrom']) . ' uur.'
        : (!empty($lk['fonly']) && $xd ? 'en daarbij zelf uw afhaaltijd kiezen: op ' . $xt . $fr . '.'
        : 'en daarbij zelf uw afhaaldag en tijdblok kiezen.' . ($xd ? ' Op ' . $xt . ' kunt u zelf uw afhaaltijd kiezen' . $fr . '.' : '')));
    $v = ['afhaaltekst' => $fixT && count($xd) === 1 ? 'voor afhalen op <b>' . h(nl($xd[0])) . ', ' . h($lk['tfrom']) . '</b> bij <a href="' . h(MAPS_URL) . '" style="color:inherit">' . h(PICKUP_LOCATION) . '</a>.'
        : ($ch ? $kz . ' Afhalen kan bij <a href="' . h(MAPS_URL) . '" style="color:inherit">' . h(PICKUP_LOCATION) . '</a>.'
            : 'voor afhalen op <b>' . nl($lk['date']) . ', ' . h(fslot($lk['slot'])) . '</b> bij <a href="' . h(MAPS_URL) . '" style="color:inherit">' . h(PICKUP_LOCATION) . '</a>.'),
        'bericht' => trim((string)($lk['message'] ?? '')) !== '' ? '<p>' . nl2br(h(trim($lk['message']))) . '</p>' : '',
        'link' => h(BASE_URL . '/?k=' . $lk['token']),
        'korting' => ($kt = linkDiscText($lk['dtype'] ?? '', $lk['dval'] ?? 0)) !== '' ? '<p>Met deze link krijgt u <b>' . h($kt) . '</b> korting op uw bestelling.</p>' : '',
        'betaaltekst' => ($cm = linkCash($lk)) === 'off' ? 'U kunt online betalen.' : ($cm === 'pickup' ? 'U kunt online betalen, of bij het afhalen contant of met pin.'
            : 'U kunt online betalen, of bij de kraam contant of met pin' . (date('Y-m-d') <= $dd ? ' (uiterlijk ' . nl($dd) . ')' : '') . '.')];
    return tplMail('mail/link', $v);
}
function dupOrders($em) { // eerdere bestellingen van dit e-mailadres (dit seizoen), als regels voor de waarschuwing bij het mailen van een bestel-link
    $rows = q("select id, snr, name, status, total, date, slot from orders where lower(email)=? and created>=? and (status in ('paid','unpaid') or (status='pending' and created>?)) order by id", [mb_strtolower(trim($em)), (int)(getS()['seasonStart'] ?? 0), time() - 1200])->fetchAll(PDO::FETCH_ASSOC);
    $st = ['paid' => 'betaald', 'unpaid' => 'nog te betalen', 'pending' => 'wacht op betaling'];
    return array_map(function ($r) use ($st) { return '#' . onr($r) . ' ' . $r['name'] . ', ' . eur((int)$r['total']) . ', ' . ($st[$r['status']] ?? $r['status']) . ', afhalen ' . nl($r['date']) . ' ' . substr($r['date'], 0, 4) . ', ' . fslot($r['slot']); }, $rows);
}
function mailLink($lk, $email) { // eenmalige link per mail, met eigen begeleidende tekst
    [$subject, $html] = linkMailParts($lk);
    $ok = sendMail($email, $subject ?: 'Uw persoonlijke bestellink', $html);
    if ($ok) q("update links set email=?, sent=? where token=?", [$email, time(), $lk['token']]);
    return $ok;
}
function nl($d) {
    $t = strtotime($d . ' 12:00');
    $w = ['zondag', 'maandag', 'dinsdag', 'woensdag', 'donderdag', 'vrijdag', 'zaterdag'];
    $m = ['', 'januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus', 'september', 'oktober', 'november', 'december'];
    return $w[date('w', $t)] . ' ' . date('j', $t) . ' ' . $m[(int)date('n', $t)];
}
function nlKort($d) { // kort, voor onderwerpregels: 'ma 28 dec'
    $t = strtotime($d . ' 12:00'); if ($t === false) return (string)$d;
    $w = ['zo', 'ma', 'di', 'wo', 'do', 'vr', 'za'];
    $m = ['', 'jan', 'feb', 'mrt', 'apr', 'mei', 'jun', 'jul', 'aug', 'sep', 'okt', 'nov', 'dec'];
    return $w[date('w', $t)] . ' ' . date('j', $t) . ' ' . $m[(int)date('n', $t)];
}
// ---- Inloggen: HTTP Basic met gebruikersnaam + wachtwoord. Rollen: admin, staff (medewerker kraam), pickup (alleen /prep en /pickup), readonly.
// Noodtoegang blijft bestaan: ADMIN_PASS (met elke gebruikersnaam) = beheerder, PICKUP_PASS = pickup. ----
const ROLES = ['admin' => 'Beheerder', 'staff' => 'Medewerker kraam', 'pickup' => 'Alleen inpakken/afhalen', 'readonly' => 'Alleen lezen'];
$ME = null;
// ---- Inloggen via een eigen inlogpagina (formulier) en een ondertekend sessie-cookie (12 uur, HttpOnly, SameSite=Strict) ----
// Bcrypt controleren is bewust traag en gebeurt daarom alleen bij het inloggen; elk volgend verzoek kost alleen een snelle controle van het cookie.
const SESS = 'ob_sess';
function sessPath() { return rtrim((string)(parse_url(BASE_URL, PHP_URL_PATH) ?: '/'), '/') . '/'; }
function authSecret() {
    $v = q("select v from settings where k='authsecret'")->fetchColumn();
    if (!$v) { q("insert or ignore into settings values('authsecret',?)", [bin2hex(random_bytes(32))]); $v = q("select v from settings where k='authsecret'")->fetchColumn(); }
    return (string)$v;
}
// Controle bij elke bestelling door een klant: eenmalige code + kleine rekenopdracht, verborgen valstrikveld, minimale wachttijd en een limiet per IP-adres.
function orderCheck($body) {
    if (!ORDER_BOT_CHECK) return null;
    $bad = 'De controle is niet gelukt. Ververs de pagina en probeer het opnieuw.';
    if (trim((string)($body['website'] ?? '')) !== '') return $bad; // valstrikveld: alleen een robot vult dit in
    $pr = $body['proof'] ?? null; $t = is_array($pr) ? (string)($pr['t'] ?? '') : ''; $n = is_array($pr) ? (string)($pr['n'] ?? '') : '';
    if (!preg_match('/^v1\.(\d{9,11})\.([0-9a-f]{12})\.([0-9a-f]{24})$/', $t, $m) || !preg_match('/^\d{1,12}$/', $n)) return $bad;
    if (!hash_equals(substr(hash_hmac('sha256', "v1.$m[1].$m[2]", authSecret()), 0, 24), $m[3])) return $bad;
    $age = time() - (int)$m[1]; if ($age < 4 || $age > 1800) return $bad;
    $bits = max(8, min(20, (int)ORDER_CHECK_BITS));
    $w = unpack('N', substr(hash('sha256', $t . ':' . $n, true), 0, 4))[1];
    if (($w >> (32 - $bits)) !== 0) return $bad;
    q("delete from lookups where ts<?", [time() - 3600]);
    if ((int)q("select count(*) from lookups where k=?", ['p:' . $m[2] . $m[3]])->fetchColumn()) return $bad; // elke code werkt maar een keer
    $ip = $_SERVER['REMOTE_ADDR'] ?? '';
    if ((int)q("select count(*) from lookups where k=?", ['c:' . $ip])->fetchColumn() >= (int)ORDER_IP_MAX) return 'Vanaf uw verbinding zijn al meerdere bestellingen geplaatst. Probeer het later opnieuw, of kom langs bij de kraam.';
    q("insert into lookups values(?,?)", ['p:' . $m[2] . $m[3], time()]); // de code is nu gebruikt; de IP-teller loopt pas op bij een gelukte bestelling
    return null;
}
function b64u($s) { return rtrim(strtr(base64_encode((string)$s), '+/', '-_'), '='); }
function b64d($s) { return (string)base64_decode(strtr((string)$s, '-_', '+/')); }
// de sleutel wijzigt mee met het wachtwoord: wachtwoord of config aangepast = bestaande sessies ongeldig
function sessKey($kind, $row) { return $kind === 'a' ? sha1(ADMIN_PASS) : ($kind === 'p' ? sha1(PICKUP_PASS) : substr((string)$row['hash'], -20)); }
function sessSig($kind, $exp, $nm, $row) { return hash_hmac('sha256', $kind . '.' . $exp . '.' . $nm . '.' . sessKey($kind, $row), authSecret()); }
function sessSet($kind, $name, $row = null) {
    $exp = time() + 43200; $nm = b64u($name);
    @setcookie(SESS, $kind . '.' . $exp . '.' . $nm . '.' . sessSig($kind, $exp, $nm, $row), ['expires' => $exp, 'path' => sessPath(), 'httponly' => true, 'samesite' => 'Strict', 'secure' => !empty($_SERVER['HTTPS'])]);
}
function sessClear() { @setcookie(SESS, '', ['expires' => 1, 'path' => sessPath(), 'httponly' => true, 'samesite' => 'Strict']); }
// Controleert gebruikersnaam + wachtwoord (alleen bij het inloggen): [naam, rol, id, kind, rij] of null. Het config-wachtwoord werkt met elke gebruikersnaam.
function checkCreds($u, $pw) {
    if ($pw === '') return null;
    $r = $u !== '' ? q("select * from users where username=?", [$u])->fetch(PDO::FETCH_ASSOC) : false;
    if ($r) { // bestaande gebruikersnaam: alleen het wachtwoord van dat account telt (het algemene wachtwoord werkt hier niet)
        if ($r['active'] && password_verify($pw, (string)$r['hash'])) {
            try { // oude hash met hogere kosten (PHP 8.4: 12) vervangen door kosten 10
                if (password_needs_rehash((string)$r['hash'], PASSWORD_BCRYPT, ['cost' => 10])) { $r['hash'] = password_hash($pw, PASSWORD_BCRYPT, ['cost' => 10]); q("update users set hash=? where id=?", [$r['hash'], $r['id']]); }
                q("update users set last_login=? where id=?", [time(), $r['id']]);
            } catch (Exception $e) {}
            return [$r['username'], $r['role'], (int)$r['id'], (string)$r['id'], $r];
        }
        return null;
    }
    if (ADMIN_PASS !== '' && hash_equals(ADMIN_PASS, $pw)) return [$u !== '' ? $u : 'beheer (config)', 'admin', 0, 'a', null];
    if (PICKUP_PASS !== '' && hash_equals(PICKUP_PASS, $pw)) return [$u !== '' ? $u : 'afhalen (config)', 'pickup', 0, 'p', null];
    return null;
}
// Blokkade na foute pogingen: per gebruikersnaam (veel mensen delen één IP-adres). Alle onbekende of lege namen delen één emmer ("*"),
// zodat het algemene wachtwoord niet met steeds een andere naam te raden is.
const LOCK_AFTER = 5, LOCK_SECS = 900;
function lockKey($u) { return q("select 1 from users where username=?", [$u])->fetchColumn() ? mb_strtolower($u) : '*'; }
function lockLeft($k) { $f = q("select until from loginfail where k=?", [$k])->fetch(PDO::FETCH_ASSOC); return $f ? max(0, (int)$f['until'] - time()) : 0; }
function auditAs($user, $role, $action, $detail = '') { q("insert into audit(ts,user,role,action,detail) values(?,?,?,?,?)", [time(), $user, $role, $action, mb_substr($detail, 0, 300)]); }
function whoAmI() { // [naam, rol, id] uit het sessie-cookie, of null
    $c = explode('.', (string)($_COOKIE[SESS] ?? ''));
    if (count($c) !== 4 || !ctype_digit($c[1]) || (int)$c[1] <= time()) return null;
    [$kind, $exp, $nm, $sig] = $c; $name = b64d($nm); $row = null;
    if (ctype_digit($kind)) { $row = q("select * from users where id=? and active=1", [(int)$kind])->fetch(PDO::FETCH_ASSOC); if (!$row) return null; $who = [$row['username'], $row['role'], (int)$row['id']]; }
    elseif ($kind === 'a' && ADMIN_PASS !== '') $who = [$name, 'admin', 0];
    elseif ($kind === 'p' && PICKUP_PASS !== '') $who = [$name, 'pickup', 0];
    else return null;
    if (!hash_equals(sessSig($kind, $exp, $nm, $row), $sig)) return null;
    if ((int)$exp - time() < 21600) sessSet($kind, $who[0], $row); // verlengen als de helft voorbij is
    return $who;
}
function login($roles) { // stopt met 401 (niet ingelogd) of 403 (geen rechten); alleen JSON, nooit een browser-prompt
    global $ME;
    $w = whoAmI();
    if (!$w) out(['err' => 'Inloggen vereist'], 401);
    $ME = $w;
    if (!in_array($w[1], $roles, true)) out(['err' => 'Geen toegang met dit account (' . $w[0] . ').'], 403);
}
function pageGate($roles) { // beveiligde pagina: zonder (voldoende) sessie volgt de inlogpagina
    global $ME;
    $w = whoAmI();
    if ($w && in_array($w[1], $roles, true)) { $ME = $w; return; }
    header('Content-Type: text/html; charset=utf-8'); header('Cache-Control: no-store'); servePage('login.html'); exit;
}
function auth($roles = ['admin', 'staff', 'readonly']) { login($roles); }
function authAdmin() { login(['admin']); }
// Logboek: wie deed wat (alleen geslaagde wijzigingen), de laatste 5000 regels blijven bewaard
function audit($action, $detail = '') {
    global $ME; if (!$ME) return;
    q("insert into audit(ts,user,role,action,detail) values(?,?,?,?,?)", [time(), $ME[0], $ME[1], $action, mb_substr($detail, 0, 300)]);
    q("delete from audit where id <= (select max(id) from audit) - 5000");
}
function mollie($path, $body = null) {
    $c = curl_init('https://api.mollie.com/v2/' . $path);
    curl_setopt_array($c, [CURLOPT_RETURNTRANSFER => 1, CURLOPT_TIMEOUT => 20,
        CURLOPT_HTTPHEADER => ['Authorization: Bearer ' . MOLLIE_KEY, 'Content-Type: application/json']]);
    if ($body) { curl_setopt($c, CURLOPT_POST, 1); curl_setopt($c, CURLOPT_POSTFIELDS, json_encode($body)); }
    return json_decode(curl_exec($c), true);
}

// Prijs op basis van aantallen: per groep wordt de goedkoopste combinatie van staffels + losse stuks gekozen.
// Statistiek kraamverkoop (optie in beheer, standaard aan): per bestelling alleen producten, aantallen en het bedrag volgens de prijslijst. Geen K-nummer, naam of telefoon.
function walkStatOn() { return q("select v from settings where k='walkstats'")->fetchColumn() !== '0'; }
function walkStatAdd($r) {
    if (!walkStatOn()) return;
    $qt = []; $ls = [];
    foreach ((json_decode((string)$r['items'], true) ?: []) as $l) { $k = (string)($l['id'] ?? ''); $qt[$k] = ($qt[$k] ?? 0) + (int)$l['qty']; $ls[] = ['name' => (string)$l['name'], 'qty' => (int)$l['qty']]; }
    q("insert or ignore into walkin_stat(wid,created,day,items,total) values(?,?,?,?,?)", [(int)$r['id'], (int)$r['created'], (string)$r['day'], json_encode($ls), price(getSW(), $qt)['total']]);
}
function walkStatTime($r, $col, $v) { q("update walkin_stat set $col=? where wid=? and created=?", [$v, (int)$r['id'], (int)$r['created']]); } // $col komt alleen uit deze code
// Producten die alleen aan de kraam verkocht worden (niet online te bestellen): eigen lijst in de instellingen, alleen naam en prijs. Voor het kraamscherm komen ze achter de online producten.
function walkProducts() { $v = json_decode((string)q("select v from settings where k='walkprods'")->fetchColumn(), true); return is_array($v) ? $v : []; }
function getSW() { $s = getS(); foreach (walkProducts() as $w) $s['products'][] = ['id' => $w['id'], 'name' => $w['name'], 'price' => (int)$w['price'], 'group' => '', 'deals' => $w['deals'] ?? [], 'bagcap' => (int)($w['bagcap'] ?? 0), 'walk' => 1]; return $s; }
// Voorraad aan de kraam (optioneel per product; geen voorraad ingevuld = niet bijhouden, bijv. wat ter plekke wordt gemaakt). Bewaard als resterend aantal, los van de voorraad voor online bestellingen.
function kraamStock() { $v = json_decode((string)q("select v from settings where k='kraamstock'")->fetchColumn(), true); return is_array($v) ? array_map('intval', $v) : []; }
function kraamStockSave($v) { q("insert or replace into settings values('kraamstock',?)", [json_encode((object)$v)]); }
function kraamExtraNorm($v) { // extra aantalknoppen op /kraam: getallen van 2 tot 99, uniek, maximaal 4; invoer als tekst (3, 10, 24) of lijst
    $l = array_filter(array_map('intval', preg_split('/[^0-9]+/', is_array($v) ? implode(',', $v) : (string)$v, -1, PREG_SPLIT_NO_EMPTY)), function ($x) { return $x > 1 && $x < 100; });
    return array_slice(array_values(array_unique($l)), 0, 4);
}
function kraamOut() { $v = json_decode((string)q("select v from settings where k='kraamout'")->fetchColumn(), true); return is_array($v) ? array_values($v) : []; } // producten die tijdelijk niet beschikbaar zijn (productie loopt achter)
function kraamStockMove($items, $sign) { // $sign -1: verkocht, +1: terug (verwijderd). Alleen producten met een voorraad.
    $st = kraamStock(); if (!$st) return; $ch = false;
    foreach ((array)$items as $l) { $id = (string)($l['id'] ?? ''); if ($id !== '' && isset($st[$id])) { $st[$id] += $sign * (int)($l['qty'] ?? 0); $ch = true; } }
    if ($ch) kraamStockSave($st);
}
function walkStatDel($r) { q("delete from walkin_stat where wid=? and created=?", [(int)$r['id'], (int)$r['created']]); }
function price($s, $qty) {
    $groups = []; $lines = []; $single = 0; $gd = [];
    // Staffels van een groep gelden voor alle producten in die groep, ook als alleen een ander product is besteld
    foreach ($s['products'] as $p) {
        $g = $p['group'] ?: $p['id'];
        foreach (($p['deals'] ?? []) as $d) if (!isset($gd[$g][(int)$d['qty']])) $gd[$g][(int)$d['qty']] = (int)$d['price'];
    }
    foreach ($s['products'] as $p) {
        $n = (int)($qty[$p['id']] ?? 0);
        if ($n < 1 || $n > 999) continue;
        $lines[] = ['id' => $p['id'], 'name' => $p['name'], 'qty' => $n, 'price' => $p['price']];
        $single += $n * $p['price'];
        $g = $p['group'] ?: $p['id'];
        for ($i = 0; $i < $n; $i++) $groups[$g]['pieces'][] = $p['price'];
    }
    $total = 0;
    foreach ($groups as $gk => $g) {
        $pc = $g['pieces']; rsort($pc); $n = count($pc); $D = [0 => 0];
        for ($k = 1; $k <= $n; $k++) foreach (($gd[$gk] ?? []) as $dq => $dp)
            if ($dq > 0 && $k >= $dq && isset($D[$k - $dq])) { $c = $D[$k - $dq] + $dp; if (!isset($D[$k]) || $c < $D[$k]) $D[$k] = $c; }
        $best = null;
        foreach ($D as $k => $c) { $c += array_sum(array_slice($pc, $k)); if ($best === null || $c < $best) $best = $c; }
        $total += $best;
    }
    return ['lines' => $lines, 'total' => $total, 'discount' => $single - $total];
}
function vatOf($total, $rate) { return (int)round($total * $rate / (100 + $rate)); }
// Merk: logo en pictogram uit config.php. Een pad zonder https:// wordt gelezen t.o.v. BASE_URL.
function brandUrl($u) {
    $u = trim((string)$u);
    if (preg_match('#^https?://[^\s"<>\'\\\\]+$#i', $u)) return $u;
    if (preg_match('#^[A-Za-z0-9_./-]+$#', $u) && strpos($u, '..') === false) return rtrim(BASE_URL, '/') . '/' . ltrim($u, '/');
    return '';
}
function iconUrl() { $u = mb_substr(trim((string)(getS()['iconUrl'] ?? '')), 0, 500); return brandUrl($u !== '' ? $u : ICON_URL); } // pictogram: het adres uit het beheer gaat voor ICON_URL
function faviconTags() { $i = iconUrl(); return $i === '' ? '' : tpl('site/favicons', ['icon' => h($i)]); }
function brandInfo() { return ['name' => COMPANY_NAME, 'logo' => brandUrl(LOGO_URL), 'icon' => iconUrl()]; }
function imgSrc() { // toegestane afbeeldingsbronnen in de Content-Security-Policy: eigen site plus de host van logo en pictogram
    $o = ["'self'"];
    foreach ([brandUrl(LOGO_URL), iconUrl()] as $u) if (preg_match('#^(https?://[^/]+)#i', $u, $m) && !in_array($m[1], $o, true)) $o[] = $m[1];
    return implode(' ', $o);
}
function servePage($f) { // beheerpagina's: pictogrammen en bedrijfsnaam uit config.php invullen
    echo strtr((string)file_get_contents(__DIR__ . '/' . $f), ['<!--ICONS-->' => faviconTags(), '{{bedrijf}}' => h(COMPANY_NAME)]);
}
function footerInfo() { // gegevens voor de voettekst van de bestelpagina (uit config.php)
    $p = trim(FOOTER_PHONE); $d = preg_replace('/[^0-9+]/', '', $p);
    if (preg_match('/^0[1-9]/', $d)) $d = '+31' . substr($d, 1); elseif (strpos($d, '00') === 0) $d = '+' . substr($d, 2); // 06-... wordt +316...
    $u = trim(FOOTER_URL); if (!preg_match('#^https?://[^\s"<>]+$#i', $u)) $u = '';
    return ['name' => COMPANY_NAME, 'phone' => $p, 'tel' => $p !== '' ? $d : '', 'url' => $u, 'site' => $u !== '' ? preg_replace('#^https?://(www\.)?#i', '', rtrim($u, '/')) : ''];
}
function company() { return ['name' => COMPANY_NAME, 'kvk' => COMPANY_KVK, 'btw' => COMPANY_BTW]; }
function view($r) {
    $rate = ($r['vat'] === null || $r['vat'] === '') ? (int)VAT_RATE : (int)$r['vat'];
    $t = (int)$r['total']; $v = vatOf($t, $rate);
    return ['token' => $r['token'], 'id' => (int)$r['id'], 'nr' => onr($r), 'name' => $r['name'], 'email' => $r['email'], 'date' => $r['date'], 'slot' => $r['slot'],
        'lines' => json_decode($r['items'], true), 'discount' => (int)$r['discount'], 'adjust' => (int)($r['adjust'] ?? 0), 'total' => $t,
        'note' => (string)($r['note'] ?? ''), 'perbag' => json_decode((string)($r['perbag'] ?? ''), true) ?: new stdClass, 'due' => dueOf($r), 'credit' => creditOf($r), 'vatRate' => $rate, 'vat' => $v, 'excl' => $t - $v, 'created' => (int)$r['created'], 'status' => $r['status'], 'biz' => json_decode((string)($r['biz'] ?? ''), true) ?: null];
}
// Inhoud van de QR-code op een overzak: een gewone pagina van de site (/zak) met de aparte zakcode, zaknummer (nr) en aantal zakken (van). Geen token van de bestelling: wie de zak scant ziet niets van de bestelling.
function zakUrl($r, $nr, $van) { return rtrim(BASE_URL, '/') . '/zak?code=' . $r['zakcode'] . '&nr=' . (int)$nr . '&van=' . (int)$van; }
// QR-code als PNG (zonder GD): matrix uit qrcode.php (MIT, Kazuhiko Arase), PNG zelf opgebouwd
function qrPng($text) {
    if (!is_file(__DIR__ . '/lib/qrcode.php')) throw new Exception('qrcode.php ontbreekt');
    require_once __DIR__ . '/lib/qrcode.php';
    $qr = QRCode::getMinimumQRCode($text, QR_ERROR_CORRECT_LEVEL_M);
    $n = $qr->getModuleCount(); $scale = 6; $margin = 4;
    $size = ($n + 2 * $margin) * $scale; $rb = intdiv($size + 7, 8); $raw = '';
    for ($y = 0; $y < $size; $y++) {
        $row = str_repeat("\xFF", $rb); $my = intdiv($y, $scale) - $margin;
        if ($my >= 0 && $my < $n) {
            for ($x = 0; $x < $size; $x++) {
                $mx = intdiv($x, $scale) - $margin;
                if ($mx >= 0 && $mx < $n && $qr->isDark($my, $mx)) $row[$x >> 3] = chr(ord($row[$x >> 3]) & ~(0x80 >> ($x & 7)));
            }
        }
        $raw .= "\0" . $row;
    }
    $ch = function ($t, $d) { return pack('N', strlen($d)) . $t . $d . pack('N', crc32($t . $d)); };
    return "\x89PNG\r\n\x1a\n" . $ch('IHDR', pack('NNCCCCC', $size, $size, 1, 0, 0, 0, 0)) . $ch('IDAT', gzcompress($raw, 9)) . $ch('IEND', '');
}
// HTML-blok + PNG voor in een e-mail (leeg als het maken mislukt; de mail gaat dan gewoon zonder QR)
function qrCid($r, $cid) { // $r: de bestelling; 'Geen rij nodig' staat er alleen bij voor klanten op een vooraf ingestelde afhaaldag
    $token = $r['token'];
    try { $png = qrPng(BASE_URL . '/?o=' . $token); } catch (Throwable $e) { return ['', null]; }
    return [tpl('mail/qr-blok', ['cid' => $cid, 'geenrij' => afhaalInfoOn($r) ? ' Geen rij nodig.' : '']), $png];
}
// Verstuurt een HTML-mail, optioneel met ingesloten afbeeldingen (cid => png-bytes)
function mailAddress() { return preg_match('/<([^>]+)>/', MAIL_FROM, $mm) ? trim($mm[1]) : trim(MAIL_FROM); } // het adres uit MAIL_FROM, zonder naam
function sendMail($to, $subject, $html, $imgs = [], $extra = '', $fromName = '') { // $extra: extra headers, elk eindigend op \r\n (bijvoorbeeld List-Unsubscribe); $fromName: andere afzendernaam (het adres blijft dat uit MAIL_FROM)
    $from = MAIL_FROM;
    if ($fromName !== '') $from = (preg_match('/[^\x20-\x7e]/', $fromName) ? '=?UTF-8?B?' . base64_encode($fromName) . '?=' : '"' . addcslashes($fromName, '"\\') . '"') . ' <' . mailAddress() . '>';
    $h = "From: " . $from . "\r\nReply-To: " . $from . "\r\nMIME-Version: 1.0\r\n" . $extra;
    $subject = '=?UTF-8?B?' . base64_encode($subject) . '?=';
    if (!$imgs) return (bool)@mail($to, $subject, $html, $h . "Content-Type: text/html; charset=UTF-8\r\n");
    $b = 'b' . bin2hex(random_bytes(8));
    $body = "--$b\r\nContent-Type: text/html; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n" . chunk_split(base64_encode($html));
    foreach ($imgs as $cid => $png) {
        $bi = @getimagesizefromstring($png); $mt = $bi && !empty($bi['mime']) ? $bi['mime'] : 'image/png'; $ext = preg_replace('/^image\//', '', $mt);
        $body .= "--$b\r\nContent-Type: $mt; name=\"$cid.$ext\"\r\nContent-Transfer-Encoding: base64\r\nContent-ID: <$cid>\r\nContent-Disposition: inline; filename=\"$cid.$ext\"\r\n\r\n" . chunk_split(base64_encode($png));
    }
    return (bool)@mail($to, $subject, $body . "--$b--\r\n", $h . "Content-Type: multipart/related; boundary=\"$b\"\r\n");
}

// ---- Sjablonen met {{plaatshouders}}: templates/mail/ = e-mails, templates/site/ = pagina's van de website (privacyverklaring, factuur, gesloten- en seizoenpagina) ----
// Eerste regel van een mailsjabloon: "Onderwerp: ..." gevolgd door een lege regel en daarna de HTML.
function tpl($name, $vars = []) {
    $f = __DIR__ . '/templates/' . $name . '.html';
    if (!is_file($f)) return '';
    $vars += ['bedrijf' => h(COMPANY_NAME), 'bedrijf_tekst' => COMPANY_NAME]; // {{bedrijf}} voor html, {{bedrijf_tekst}} voor onderwerpregels
    return preg_replace_callback('/\{\{(\w+)\}\}/', function ($m) use ($vars) { return (string)($vars[$m[1]] ?? ''); }, rtrim(file_get_contents($f), "\r\n"));
}
// Gezamenlijke afsluiting van de mails die niet uit een sjabloon komen (zelfde als in de sjablonen)
function mailEnd() { return '<p>Met vriendelijke groet,<br>Team ' . h(COMPANY_NAME) . '</p>'; }
function tplMail($name, $vars) { // geeft [onderwerp, html]
    $t = tpl($name, $vars);
    if (preg_match('/^Onderwerp:[ \t]*(.*?)\r?\n\r?\n?(.*)$/s', $t, $m)) return [trim($m[1]), $m[2]];
    return ['', $t];
}
// Waarden voor sjabloon bon.html (alles wat HTML kan bevatten wordt hier al ge-escaped)
function receiptVars($r, $v, $qrHtml, $paidNow) {
    $regels = ''; $kort = '';
    foreach ($v['lines'] as $l) $regels .= tpl('mail/bon-regel', ['aantal' => (int)$l['qty'], 'naam' => h($l['name']), 'bedrag' => eur($l['qty'] * $l['price'])]);
    if ($v['discount']) $kort .= tpl('mail/bon-korting', ['omschrijving' => 'Staffelkorting', 'bedrag' => eur($v['discount'])]);
    if ($v['adjust']) $kort .= tpl('mail/bon-korting', ['omschrijving' => 'Korting', 'bedrag' => eur($v['adjust'])]);
    // Bewust geen bedrijfsadres op de bon: het afhaaladres (Nijmegen) is het enige adres dat de klant nodig heeft
    $co = '<b>' . h(COMPANY_NAME) . '</b>' . ((COMPANY_KVK || COMPANY_BTW) ? '<br>' : '') . (COMPANY_KVK ? 'KvK ' . h(COMPANY_KVK) : '') . (COMPANY_KVK && COMPANY_BTW ? ' · ' : '') . (COMPANY_BTW ? 'BTW-nr ' . h(COMPANY_BTW) : '');
    $link = h(BASE_URL . '/?o=' . $r['token']);
    $dd = payDeadlineDate($r); $pp = payAtPick($r);
    $when = !$pp && date('Y-m-d') <= $dd ? ' uiterlijk <b>' . nl($dd) . '</b>' : '';
    $betaling = $r['status'] === 'paid' ? ((int)$v['total'] === 0 ? 'Er is niets te betalen.' : tpl('mail/betaling-betaald') . ($v['credit'] > 0 ? '<br>U krijgt nog <b>' . eur($v['credit']) . '</b> van ons terug (bij het afhalen).' : ''))
        : tpl('mail/betaling-open', ['totaal' => eur($v['due']), 'uiterlijk' => $when, 'waar' => $pp ? 'bij het afhalen' : 'bij de kraam',
            'letop' => $pp ? '' : '<br><b>Let op:</b> de bestelling moet' . $when . ' betaald zijn.', 'online' => MOLLIE_KEY !== '' ? tpl('mail/betaling-online', ['link' => $link]) : '']);
    return ['onderwerp' => $paidNow ? 'Betaling ontvangen - bon' : 'Bevestiging en bon', 'nr' => $v['nr'], 'naam' => h($r['name']),
        'betaald_melding' => $paidNow ? tpl('mail/betaling-ontvangen') : '', 'afhaaldag' => nl($r['date']), 'tijdblok' => h(fslot($r['slot'])),
        'bedrijf' => $co, 'datum' => date('d-m-Y H:i', $v['created']), 'regels' => $regels, 'kortingen' => $kort, 'totaal' => eur($v['total']),
        'btw_percentage' => $v['vatRate'], 'excl' => eur($v['excl']), 'btw' => eur($v['vat']), 'betaling' => $betaling, 'qr' => $qrHtml, 'link' => $link,
        'afhaalbox' => afhaalBox($r), 'kaartlink' => h(MAPS_URL), 'afhaaladres' => h(PICKUP_LOCATION), 'factuur' => !empty($r['biz']) ? tpl('mail/bon-factuur', ['link' => h(BASE_URL . '/api/invoice/' . $r['token'])]) : ''];
}
function receipt($id, $force = false, $paidNow = false) { // verstuurt de bevestiging precies één keer (of opnieuw met $force); $paidNow = betalingsbevestiging
    $r = q("select * from orders where id=?", [$id])->fetch(PDO::FETCH_ASSOC);
    if (!$r || !$r['email'] || !in_array($r['status'], ['paid', 'unpaid'])) return false;
    if ($force) q("update orders set mailed=1 where id=?", [$id]);
    elseif (q("update orders set mailed=1 where id=? and mailed=0", [$id])->rowCount() !== 1) return false;
    $qr = qrCid($r, 'qr');
    [$subject, $html] = tplMail('mail/bon', receiptVars($r, view($r), $qr[0], $paidNow));
    if ($html === '') return false; // sjabloon ontbreekt
    return sendMail($r['email'], $subject, $html, $qr[1] ? ['qr' => $qr[1]] : []);
}
// Adres voor meldingen aan de eigenaar: instelling in het beheer (Instellingen en prijzen), anders NOTIFY_EMAIL uit config.php; leeg = geen meldingen
function notifyMail() {
    $v = json_decode((string)q("select v from settings where k='notify'")->fetchColumn(), true);
    $e = trim((string)($v['email'] ?? ''));
    if ($e === '' && defined('NOTIFY_EMAIL')) $e = trim((string)NOTIFY_EMAIL);
    return filter_var($e, FILTER_VALIDATE_EMAIL) ? $e : '';
}
// Waarden voor sjabloon melding-link.html (alles wat tekst van een klant bevat wordt ge-escaped)
function ownerNoteVars($r, $label) {
    $v = view($r); $regels = '';
    foreach ($v['lines'] as $l) $regels .= tpl('mail/melding-link-regel', ['aantal' => (int)$l['qty'], 'naam' => h($l['name'])]);
    if ($r['status'] === 'paid') $betaling = (int)$v['total'] === 0 ? 'Niets te betalen' : 'Betaald';
    elseif (payAtPick($r)) $betaling = 'Nog te betalen: <b>' . eur($v['due']) . '</b>, contant of met pin bij het afhalen';
    else $betaling = 'Nog te betalen: <b>' . eur($v['due']) . '</b>, contant of met pin bij de kraam, uiterlijk ' . h(nl(payDeadlineDate($r)));
    $label = trim(preg_replace('/\s+/', ' ', (string)$label));
    return ['nr' => $v['nr'], 'voorwie' => $label !== '' ? h($label) : '(zonder naam)', 'naam' => h($r['name']), 'telefoon' => h($r['phone'] ?: '-'), 'email' => h($r['email'] ?: '-'),
        'afhaaldag' => h(nl($r['date'])), 'afhaaldag_kort' => nlKort($r['date']), 'tijdblok' => h(fslot($r['slot'])), 'regels' => $regels, 'totaal' => eur($v['total']), 'betaling' => $betaling,
        'opmerking' => $v['note'] !== '' ? tpl('mail/melding-link-opmerking', ['opmerking' => nl2br(h($v['note']))]) : '', 'beheerlink' => h(BASE_URL . '/admin' . (preg_match('/^[0-9a-f]{24}$/', (string)($r['token'] ?? '')) ? '?c=' . $r['token'] : ''))]; // met ?c= opent het beheer meteen deze bestelling
}
// Meldt de eigenaar dat er via een eenmalige link is besteld (precies één keer per bestelling; pas als de bestelling echt geplaatst is: contant of betaald)
function ownerNote($id) {
    $to = notifyMail(); if ($to === '') return false;
    $r = q("select * from orders where id=?", [$id])->fetch(PDO::FETCH_ASSOC);
    if (!$r || ($r['source'] ?? '') !== 'link' || !in_array($r['status'], ['paid', 'unpaid'])) return false;
    if (q("update orders set ownmail=1 where id=? and ownmail=0", [$id])->rowCount() !== 1) return false;
    $label = (string)q("select label from links where token=?", [(string)$r['link']])->fetchColumn();
    [$subject, $html] = tplMail('mail/melding-link', ownerNoteVars($r, $label));
    if ($html === '') return false; // sjabloon ontbreekt
    return sendMail($to, $subject, $html);
}
// Mailt alle actieve bestellingen van één e-mailadres (voor als iemand zijn bevestiging kwijt is)
function lookupMail($email) {
    $rows = q("select * from orders where lower(email)=? and status in ('paid','unpaid') and created>=? order by date,slot,id", [$email, (int)(getS()['seasonStart'] ?? 0)])->fetchAll(PDO::FETCH_ASSOC); // alleen het huidige seizoen
    if (!$rows) return;
    $list = ''; $imgs = [];
    foreach ($rows as $r) {
        $v = view($r); $it = [];
        $cid = 'qr' . $v['id']; $qr = qrCid($r, $cid); if ($qr[1]) $imgs[$cid] = $qr[1];
        foreach ($v['lines'] as $l) $it[] = (int)$l['qty'] . '× ' . h($l['name']);
        $list .= tpl('mail/bestelling-item', ['nr' => $v['nr'], 'naam' => h($r['name']), 'afhaaldag' => nl($r['date']), 'tijdblok' => h(fslot($r['slot'])),
            'producten' => implode(', ', $it), 'totaal' => eur($v['total']),
            'status' => ($r['status'] === 'paid' ? 'betaald' : 'nog te betalen') . (!empty($r['done']) ? ' (afgehaald)' : ''),
            'qr' => $qr[0], 'link' => h(BASE_URL . '/?o=' . $r['token'])]);
    }
    [$subject, $html] = tplMail('mail/bestellingen', ['bestellingen' => $list]);
    if ($html !== '') sendMail($email, $subject, $html, $imgs);
}
// Controleert en berekent een bestelling (online of handmatig). Handmatig mag: afwijkende datum/tijd, extra korting, geen e-mail.
function parseOrder($b, $manual) {
    $s = getS();
    $name = trim(mb_substr((string)($b['name'] ?? ''), 0, 80)); $phone = trim(mb_substr((string)($b['phone'] ?? ''), 0, 30));
    $email = trim((string)($b['email'] ?? '')); $date = $b['date'] ?? ''; $slot = normSlot($b['slot'] ?? ''); $custom = false;
    $linked = !$manual && !empty($b['_link']); // door de server gezet na controle van een geldige eenmalige link
    if (!$name || (!$phone && !$manual)) return ['err' => $manual ? 'Vul een naam in.' : 'Vul naam en telefoonnummer in.']; // telefoon is alleen bij handmatige bestellingen optioneel
    if (($email || !$manual) && !filter_var($email, FILTER_VALIDATE_EMAIL)) return ['err' => 'Vul een geldig e-mailadres in.'];
    if ($manual || $linked) {
        $cd = trim((string)($b['custom_date'] ?? '')); $ct = trim(mb_substr((string)($b['custom_time'] ?? ''), 0, 30));
        if ($cd !== '') {
            if (($cd = normDate($cd)) === null) return ['err' => 'Ongeldige datum. Gebruik dag-maand-jaar, bijvoorbeeld 30-12-2026.'];
            $date = $cd; $custom = true;
        }
        if ($ct !== '') { $slot = normTime($ct); if ($slot === null) return ['err' => 'Ongeldige tijd. Gebruik bijvoorbeeld 12:00.']; $custom = true; }
    }
    if (!$custom && empty($b['_keep']) && (!in_array($date, $s['dates'], true) || !in_array($slot, $s['slots'], true))) return ['err' => 'Kies een afhaaldag en tijdblok.'];
    if (!$date || !$slot) return ['err' => 'Vul datum en tijd in.'];
    if (!$manual && (!$linked || !empty($b['_closing'])) && date('Y-m-d H:i') > closingAt($date, $slot)) return ['err' => 'Bestellen is gesloten.'];
    // Zakelijke bestelling: bedrijfsgegevens voor de factuur
    $biz = '';
    if (!empty($b['biz']) && is_array($b['biz'])) {
        $c = function ($k, $n) use ($b) { return trim(preg_replace('/\s+/u', ' ', mb_substr((string)($b['biz'][$k] ?? ''), 0, $n))); };
        $bz = ['company' => $c('company', 80), 'attn' => $c('attn', 80), 'street' => $c('street', 80), 'zip' => $c('zip', 12), 'city' => $c('city', 60),
            'kvk' => $c('kvk', 20), 'btw' => strtoupper(str_replace(' ', '', $c('btw', 20))), 'ref' => $c('ref', 60)];
        if (preg_match('/^(\d{4})\s?([A-Za-z]{2})$/', $bz['zip'], $zm)) $bz['zip'] = $zm[1] . ' ' . strtoupper($zm[2]); // 6604la → 6604 LA
        if ($bz['company'] === '' || $bz['street'] === '' || $bz['zip'] === '' || $bz['city'] === '') return ['err' => 'Zakelijke bestelling: vul bedrijfsnaam en adres (straat, postcode en plaats) in.'];
        $biz = json_encode($bz, JSON_UNESCAPED_UNICODE);
    }
    $pr = price($s, $b['items'] ?? []);
    if (!$pr['lines']) return ['err' => 'Kies minstens één product.'];
    $adj = $manual ? max(0, min((int)($b['adjust'] ?? 0), $pr['total'])) : ($linked ? linkDiscAmt($b['_ldt'] ?? '', $b['_ldv'] ?? 0, $pr['total']) : 0);
    // Opmerking en aantal per zakje: alleen via de verborgen pagina /opmerking (de pagina stuurt ext mee)
    $note = ''; $pb = [];
    if ($manual || !empty($b['ext'])) { // handmatig (beheer) altijd; klanten alleen via het uitklapveld/ de pagina /opmerking
        $viaPage = ($b['ext'] ?? '') === 'page'; // de pagina /opmerking staat altijd open, ongeacht de instelling
        if ($manual || $viaPage || ($s['allowNote'] ?? true)) $note = trim(preg_replace('/\s+/u', ' ', mb_substr((string)($b['note'] ?? ''), 0, 500)));
        if ($manual || $viaPage || ($s['allowPerbag'] ?? true)) foreach ($pr['lines'] as $l) { $n = (int)(is_array($b['perbag'] ?? null) ? ($b['perbag'][$l['id']] ?? 0) : 0); if ($n >= 1 && $n <= $l['qty']) $pb[$l['id']] = $n; }
    }
    return ['note' => $note, 'perbag' => $pb ? json_encode($pb) : '', 'name' => $name, 'phone' => $phone, 'email' => $email, 'date' => $date, 'slot' => $slot, 'custom' => $custom, 'biz' => $biz, 'lines' => $pr['lines'],
        'discount' => $pr['discount'], 'adjust' => $adj, 'total' => max(0, $pr['total'] - $adj)];
}
function create($b, $manual, $method, $status, $source) {
    global $db;
    $o = parseOrder($b, $manual);
    if (isset($o['err'])) return $o;
    if ((int)$o['total'] < 1 && $status === 'unpaid') $status = 'paid'; // niets te betalen (bijv. door korting): altijd als betaald vastleggen
    $s = getS();
    $ovr = !$manual && !empty($b['override']) && ($s['allowOverride'] ?? true); // klant via de verborgen pagina /voorrang: limieten worden genegeerd
    $force = ($manual && !empty($b['force'])) || $ovr;
    if ($ovr) $source = 'voorrang';
    $lcaps = false; $lfix = false;
    if (!$manual && !empty($b['_link'])) { $source = 'link'; $lcaps = !empty($b['_caps']); $lfix = !empty($b['_fixed']); if (!$lcaps) $force = true; } // link: limieten alleen als dat bij de link is aangevinkt
    $capMsg = $lfix ? 'Dit tijdblok is vol. Neem contact met ons op.' : 'Dit tijdblok is vol, kies een ander blok.';
    $db->exec('begin immediate'); // capaciteitscheck + insert in één stap
    $real = in_array($o['date'], $s['dates'], true) && in_array($o['slot'], $s['slots'], true); // limieten per tijdblok bestaan alleen voor echte tijdblokken; bij een eigen tijd of een afwijkende dag bewaakt 'limieten' alleen de voorraad
    if ((!$o['custom'] || ($lcaps && $real)) && !$force && used($o['date'], $o['slot']) >= capOf($s, $o['date'], $o['slot'])) {
        $db->exec('rollback'); return ['err' => $capMsg];
    }
    if ((!$o['custom'] || ($lcaps && $real)) && !$force) { // productlimiet per tijdblok (bijv. max. aantal bollen)
        $gl = groupLimits($s); $now = usedPieces($o['date'], $o['slot']); $gm = groupMap($s); $mine = [];
        foreach ($o['lines'] as $l) { $g = $gm[$l['id']] ?? $l['id']; $mine[$g] = ($mine[$g] ?? 0) + (int)$l['qty']; }
        foreach ($mine as $g => $n) if (isset($gl[$g]) && ($now[$g] ?? 0) + $n > $gl[$g]) {
            $db->exec('rollback');
            return ['err' => !$manual ? ($lfix ? 'Dit tijdblok is niet beschikbaar voor deze bestelling. Neem contact met ons op.' : 'Dit tijdblok is niet beschikbaar voor deze bestelling. Kies een ander tijdblok.') : 'Voor dit tijdblok zijn nog maar ' . max(0, $gl[$g] - ($now[$g] ?? 0)) . ' stuks ' . groupLabel($s, $g) . ' beschikbaar. Kies een ander tijdblok of bestel minder.'];
        }
    }
    if (!$force && ($se = stockError($s, $o['lines'], $manual)) !== null) { $db->exec('rollback'); return ['err' => $se]; }
    $token = bin2hex(random_bytes(12));
    $snr = 1 + (int)q("select coalesce(max(coalesce(snr,id)),0) from orders where created>=?", [(int)($s['seasonStart'] ?? 0)])->fetchColumn(); // bestelnummer voor klant en kraam: begint bij elk nieuw seizoen weer op 1 (het interne id loopt gewoon door)
    q("insert into orders(name,phone,email,date,slot,items,total,discount,adjust,vat,method,status,source,token,created,note,perbag,biz,paid_at,snr) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [$o['name'], $o['phone'], $o['email'], $o['date'], $o['slot'], json_encode($o['lines']), $o['total'], $o['discount'], $o['adjust'], (int)VAT_RATE, $method, $status, $source, $token, time(), $o['note'], $o['perbag'], $o['biz'], $status === 'paid' ? time() : null, $snr]);
    $id = (int)$db->lastInsertId();
    $db->exec('commit');
    invEnsure($id); // zakelijk en direct bevestigd (contant, handmatig of link): meteen een factuurnummer
    return ['id' => $id, 'token' => $token, 'total' => $o['total']];
}
// Bestelling corrigeren (admin): herberekent met de huidige prijzen; capaciteit wordt niet gecontroleerd
function updateOrder($id, $b, $auto = false) { // $auto: door de klant zelf gestart (de server bepaalt dan zelf hoe het verschil wordt verrekend)
    global $ME;
    $o = parseOrder($b, true);
    if (isset($o['err'])) return $o;
    $cur = q("select * from orders where id=?", [$id])->fetch(PDO::FETCH_ASSOC);
    $o = bizSuppAdjust($cur, $o);
    $old = $cur['status']; $req = (string)($b['status'] ?? ''); $new = (int)$o['total'];
    // Is er al geld ontvangen en wijkt het nieuwe totaal daarvan af? Dan moet de beheerder kiezen hoe het verschil wordt verrekend.
    $got = $old === 'paid' ? (($cur['paid_amt'] ?? null) !== null ? (int)$cur['paid_amt'] : (int)$cur['total']) : (($old === 'unpaid' && ($cur['paid_amt'] ?? null) !== null) ? (int)$cur['paid_amt'] : null);
    // Zakelijke bestelling met al uitgegeven factuur en een inhoudelijke wijziging: oude factuur crediteren en een nieuwe maken
    $reinv = false; $sup = null;
    if (!empty($cur['biz']) && !empty($cur['invno'])) {
        $sig = function ($lines, $disc, $adj, $tot, $biz) { return json_encode([array_map(function ($l) { return [$l['id'] ?? '', (int)$l['qty'], (int)$l['price'], (string)$l['name']]; }, $lines ?: []), (int)$disc, (int)$adj, (int)$tot, $biz ?: null]); };
        $reinv = $sig(json_decode((string)$cur['items'], true), $cur['discount'], $cur['adjust'], $cur['total'], json_decode((string)$cur['biz'], true)) !== $sig($o['lines'], $o['discount'], $o['adjust'], $o['total'], is_string($o['biz']) ? json_decode($o['biz'], true) : $o['biz']);
        if ($reinv) $sup = supplementOf($cur, $o); // alleen extra producten erbij: aanvullende factuur, de bestaande factuur blijft geldig
        if ($reinv && empty($b['reinvoice'])) return ['need' => 'invoice', 'invno' => $cur['invno'], 'sup' => $sup ? 1 : 0];
    }
    $set = null; $diff = 0; $how = ''; $mailed = false;
    if ($got !== null && $new !== (int)$cur['total'] && ($req === '' || $req === $old)) { // totaal gewijzigd en status niet bewust aangepast; bij een gelijk totaal blijft een openstaand verschil gewoon staan
        $diff = $new - $got;
        if ($diff === 0) $set = ['paid', null];
        else {
            $how = (string)($b['settle'] ?? '');
            $isAdmin = $auto || ($ME[1] ?? '') === 'admin'; $mi = null;
            if ($diff < 0 && $isAdmin) { $mi = mollieInfo($cur); if (isset($mi['err']) || $mi['max'] < -$diff) $mi = null; }
            if ($how === '') return ['need' => 'settle', 'paid' => $got, 'total' => $new, 'diff' => $diff, 'mollie' => (bool)$mi];
            if ($diff > 0 && $how === 'cash') $set = ['paid', null];
            elseif ($diff > 0 && $how === 'open') $set = ['unpaid', $got];
            elseif ($diff < 0 && $how === 'cash') $set = ['paid', null];
            elseif ($diff < 0 && $how === 'mollie') {
                if (!$mi) return ['err' => 'Terugbetalen via Mollie kan niet (alleen beheerder, en niet meer dan er nog terug kan). Kies een andere manier.'];
                $rf = mollieRefundDo($cur, -$diff, 'wijziging bestelling'); if (isset($rf['err'])) return ['err' => $rf['err']];
                $set = ['paid', null];
            } else return ['err' => 'Kies hoe het verschil wordt verrekend.'];
        }
    }
    if (!$set && $new < 1 && $req !== 'cancelled') $b['status'] = 'paid'; // niets te betalen: altijd betaald
    q("update orders set name=?,phone=?,email=?,date=?,slot=?,items=?,total=?,discount=?,adjust=?,note=?,perbag=?,biz=? where id=?",
        [$o['name'], $o['phone'], $o['email'], $o['date'], $o['slot'], json_encode($o['lines']), $o['total'], $o['discount'], $o['adjust'], $o['note'], $o['perbag'], $o['biz'], $id]);
    if ($set) {
        q("update orders set status=?, paid_amt=? where id=? and status!='cancelled'", [$set[0], $set[1], $id]);
        if ($set[0] === 'unpaid') q("update orders set paypick=1 where id=?", [$id]);
        elseif (isset($b['paypick'])) q("update orders set paypick=? where id=?", [(int)!!$b['paypick'], $id]);
        $inv = $reinv ? reinvoice($cur, $o, $sup) : null;
        if (!empty($b['mailchange']) && ($diff !== 0 || $reinv)) { changeMail($id, $how, $diff, $got, $inv); $mailed = true; }
        return ['ok' => true, 'mailed' => $mailed];
    }
    if (isset($b['paypick'])) q("update orders set paypick=? where id=?", [(int)!!$b['paypick'], $id]);
    if (in_array($b['status'] ?? '', ['paid', 'unpaid'])) { q("update orders set status=?, paid_amt=case when status=? then paid_amt else null end where id=? and status!='cancelled'", [$b['status'], $b['status'], $id]); q("update orders set paid_at=? where id=? and status='paid' and paid_at is null", [time(), $id]); }
    if (($b['status'] ?? '') === 'paid' && $old === 'unpaid') receipt($id, true, true); // betalingsbevestiging per mail
    $inv = $reinv ? reinvoice($cur, $o, $sup) : null;
    invEnsure($id); // bestelling is zakelijk geworden of hersteld: nog geen nummer? dan nu
    if ($reinv && !empty($b['mailchange'])) { changeMail($id, '', 0, 0, $inv); $mailed = true; }
    return ['ok' => true, 'mailed' => $mailed];
}
// Oude factuur crediteren en (bij een zakelijke bestelling) direct een nieuwe factuur laten maken; geeft [creditnummer, nieuw nummer]
function reinvoice($cur, $o, $sup = null) {
    if ($sup) return [null, invoiceSupplement($cur, $sup), 'sup' => true];
    $cn = invoiceVoid($cur); $nn = '';
    if ($o['biz']) { $f = q("select * from orders where id=?", [$cur['id']])->fetch(PDO::FETCH_ASSOC); if ($f) $nn = invoiceNo($f)[0]; }
    return [$cn, $nn];
}
// Mail naar de klant na een wijziging van een al (deels) betaalde bestelling: wat er veranderd is en wat nog moet worden betaald of teruggegeven
function changeMail($id, $how, $diff, $got, $inv = null) {
    $r = q("select * from orders where id=?", [$id])->fetch(PDO::FETCH_ASSOC);
    if (!$r || !filter_var((string)$r['email'], FILTER_VALIDATE_EMAIL)) return false;
    $v = view($r); $a = eur(abs($diff)); $regels = ''; $kort = ''; $link = h(BASE_URL . '/?o=' . $r['token']);
    foreach ($v['lines'] as $l) $regels .= tpl('mail/bon-regel', ['aantal' => (int)$l['qty'], 'naam' => h($l['name']), 'bedrag' => eur($l['qty'] * $l['price'])]);
    if ($v['discount']) $kort .= tpl('mail/bon-korting', ['omschrijving' => 'Staffelkorting', 'bedrag' => eur($v['discount'])]);
    if ($v['adjust']) $kort .= tpl('mail/bon-korting', ['omschrijving' => 'Korting', 'bedrag' => eur($v['adjust'])]);
    $knop = ''; $open = $diff > 0 && $how !== 'cash'; // verschil staat open: de klant kan het afhalen contant betalen of online (Mollie, als aparte betaling van alleen het restbedrag)
    $pay = '';
    if ($diff === 0) $pay = '';
    elseif ($diff > 0) $pay = $how === 'cash' ? 'Het totaal is <b>' . $a . '</b> hoger geworden. Dit verschil heeft u contant betaald; uw bestelling is volledig betaald.' : 'Het totaal is <b>' . $a . '</b> hoger geworden. U betaalt het resterende bedrag van <b>' . $a . '</b> contant of met pin bij het afhalen' . (MOLLIE_KEY !== '' ? ', of direct online met de knop hieronder' : '') . '.';
    else $pay = $how === 'cash' ? 'Het totaal is <b>' . $a . '</b> lager geworden. Dit verschil heeft u contant terug gekregen.' : ($how === 'mollie' ? 'Het totaal is <b>' . $a . '</b> lager geworden. Wij hebben dit bedrag teruggestort; het staat meestal binnen enkele werkdagen op de rekening waarmee u heeft betaald.' : 'Het totaal is <b>' . $a . '</b> lager geworden. U krijgt dit bedrag van ons terug bij het afhalen.');
    if ($open && MOLLIE_KEY !== '' && $v['due'] > 0) $knop = tpl('mail/wijziging-knop', ['link' => $link, 'bedrag' => eur($v['due'])]);
    $ib = rtrim(BASE_URL, '/') . '/api/invoice/' . $r['token'];
    $fac = !empty($inv['sup']) ? '<p>Voor de extra producten hebben wij een aanvullende factuur gemaakt. Uw eerdere factuur blijft geldig.<br>&bull; <a href="' . h($ib) . '">Aanvullende factuur ' . h($inv[1]) . '</a></p>' : (($inv && ($inv[0] || $inv[1])) ? '<p>Omdat uw bestelling is gewijzigd, hebben wij uw factuur vervangen:' . ($inv[0] ? '<br>&bull; <a href="' . h($ib . '?no=' . urlencode($inv[0])) . '">Creditfactuur ' . h($inv[0]) . '</a> (vervangt de eerdere factuur)' : '') . ($inv[1] ? '<br>&bull; <a href="' . h($ib) . '">Nieuwe factuur ' . h($inv[1]) . '</a>' : '') . '</p>' : '');
    [$subject, $html] = tplMail('mail/wijziging', ['nr' => onr($r), 'naam' => h($r['name']), 'regels' => $regels, 'kortingen' => $kort, 'totaal' => eur($v['total']),
        'btw_percentage' => $v['vatRate'], 'excl' => eur($v['excl']), 'btw' => eur($v['vat']), 'betaling' => $pay !== '' ? '<p>' . $pay . '</p>' : '', 'knop' => $knop, 'factuur' => $fac,
        'afhaaldag' => nl($r['date']), 'tijdblok' => h(fslot($r['slot'])), 'kaartlink' => h(MAPS_URL), 'afhaaladres' => h(PICKUP_LOCATION), 'link' => $link]);
    if ($html === '') return false; // sjabloon ontbreekt
    return sendMail($r['email'], $subject !== '' ? $subject : 'Uw bestelling #' . onr($r) . ' is gewijzigd', $html);
}
// Alle betaalde Mollie-betalingen van een bestelling: de eerste (pay_id) plus eventuele aanvullende betalingen voor een bijbetaling
function molPays($r) {
    $ids = []; if (($r['method'] ?? '') === 'mollie' && (string)($r['pay_id'] ?? '') !== '') $ids[] = $r['pay_id'];
    foreach (json_decode((string)($r['pay_extra'] ?? ''), true) ?: [] as $x) if (!in_array($x, $ids, true)) $ids[] = $x;
    return $ids;
}
// Wat kan er nog via Mollie worden terugbetaald (alle betalingen samen)? ['max','paid','refunded','status','per'] of ['err','code']
function mollieInfo($r) {
    $ids = molPays($r);
    if (MOLLIE_KEY === '' || !$ids) return ['err' => 'Alleen online betaalde bestellingen (via Mollie) kunnen hier worden terugbetaald. Contante betalingen geeft u zelf terug.', 'code' => 400];
    $c = function ($a) { return (int)round(((float)($a['value'] ?? 0)) * 100); };
    $paid = 0; $gone = 0; $max = 0; $per = []; $st = '';
    foreach ($ids as $id) {
        $p = mollie('payments/' . $id);
        if (empty($p['id'])) return ['err' => 'Geen verbinding met Mollie of betaling niet gevonden. Probeer het zo nog eens.', 'code' => 502];
        $a = $c($p['amount'] ?? []); $g = $c($p['amountRefunded'] ?? []);
        $left = isset($p['amountRemaining']) ? $c($p['amountRemaining']) : $a - $g;
        $ok = (($p['status'] ?? '') === 'paid' || $g > 0); $rem = $ok ? max(0, $left) : 0;
        $paid += $a; $gone += $g; $max += $rem; $per[] = [$id, $rem]; $st = $st ?: ($p['status'] ?? '');
    }
    return ['max' => $max, 'paid' => $paid, 'refunded' => $gone, 'status' => $st, 'per' => $per];
}
// Vraagt Mollie om een (deel)terugbetaling, verdeeld over de betalingen (nieuwste eerst), en legt die vast; ['ok','status'] of ['err']
function mollieRefundDo($r, $amt, $why = '') {
    global $ME;
    $mi = mollieInfo($r); if (isset($mi['err'])) return ['err' => $mi['err']];
    if ($mi['max'] < $amt) return ['err' => 'Via Mollie kan nog maximaal ' . eur($mi['max']) . ' worden terugbetaald.'];
    $why = trim(mb_substr((string)$why, 0, 100)); $left = $amt; $done = 0; $status = '';
    foreach (array_reverse($mi['per']) as [$id, $rem]) {
        if ($left < 1) break; $x = min($rem, $left); if ($x < 1) continue;
        $rf = mollie('payments/' . $id . '/refunds', ['amount' => ['currency' => 'EUR', 'value' => number_format($x / 100, 2, '.', '')],
            'description' => 'Terugbetaling bestelling #' . onr($r) . ($why !== '' ? ' - ' . $why : '')]);
        if (empty($rf['id'])) return ['err' => 'Mollie weigerde de terugbetaling: ' . ((string)($rf['detail'] ?? 'onbekende fout')) . '. ' . ($done > 0 ? 'Let op: ' . eur($done) . ' is al wel teruggestort; controleer het in Mollie.' : 'Er is niets terugbetaald.')];
        q("insert into refunds(order_id,rid,amount,status,ts,user,reason) values(?,?,?,?,?,?,?)", [$r['id'], $rf['id'], $x, (string)($rf['status'] ?? ''), time(), $ME[0] ?? '', $why]);
        q("update orders set refunded=coalesce(refunded,0)+? where id=?", [$x, $r['id']]);
        $left -= $x; $done += $x; $status = $rf['status'] ?? '';
    }
    return ['ok' => true, 'status' => $status];
}
// Maakt een Mollie-betaling voor het bedrag van de bestelling en geeft de betaalpagina terug (of null)
function startPayment($r) {
    $top = ($r['paid_amt'] ?? null) !== null; // bijbetaling na een wijziging: alleen het restbedrag, als aparte betaling
    $amt = $top ? dueOf($r) : (int)$r['total'];
    if ($amt < 1) return null;
    $p = mollie('payments', [
        'amount' => ['currency' => 'EUR', 'value' => number_format($amt / 100, 2, '.', '')],
        'description' => 'Oliebollen bestelling #' . onr($r) . ($top ? ' (restbedrag)' : ''),
        'redirectUrl' => BASE_URL . '/?o=' . $r['token'], 'webhookUrl' => BASE_URL . '/api/webhook']);
    if (empty($p['_links']['checkout']['href'])) return null;
    q($top ? "update orders set top_id=? where id=?" : "update orders set pay_id=? where id=?", [$p['id'], $r['id']]);
    return $p['_links']['checkout']['href'];
}
// Bijbetaling afgehandeld? Verwerkt een betaalde aanvullende betaling (top_id) en rekent het ontvangen bedrag mee.
function syncTop($r) {
    if ((string)($r['top_id'] ?? '') === '') return ['failed'];
    $p = mollie('payments/' . $r['top_id']); $st = $p['status'] ?? '';
    if ($st === 'paid') {
        if (q("update orders set top_id=null where id=? and top_id=?", [$r['id'], $r['top_id']])->rowCount() !== 1) return ['paid']; // al verwerkt (webhook en klantpagina tegelijk)
        $amt = (int)round(((float)($p['amount']['value'] ?? 0)) * 100);
        $cur = q("select * from orders where id=?", [$r['id']])->fetch(PDO::FETCH_ASSOC);
        $ex = json_decode((string)($cur['pay_extra'] ?? ''), true) ?: []; $ex[] = $p['id'];
        $base = ($cur['paid_amt'] ?? null) !== null ? (int)$cur['paid_amt'] : ($cur['status'] === 'paid' ? (int)$cur['total'] : 0);
        $got = $base + $amt; $tot = (int)$cur['total'];
        if ($cur['status'] === 'cancelled') q("update orders set pay_extra=?, paid_amt=? where id=?", [json_encode($ex), $got, $r['id']]); // geannuleerd maar toch betaald: vastleggen zodat het terug te betalen is
        else q("update orders set pay_extra=?, status=?, paid_amt=?, paid_at=coalesce(paid_at,?) where id=?", [json_encode($ex), $got < $tot ? 'unpaid' : 'paid', $got === $tot ? null : $got, time(), $r['id']]);
        if ($cur['status'] !== 'cancelled' && $got >= $tot) receipt((int)$r['id'], true, true); // betalingsbevestiging met bon
        return ['paid'];
    }
    if ($st === 'pending') return ['checking'];
    return ['failed', $p['_links']['checkout']['href'] ?? null];
}
// Vraagt de betaalstatus aan Mollie en werkt de bestelling bij. Geeft paid | failed | checking terug.
function syncPay($r) {
    if (($r['paid_amt'] ?? null) !== null || (string)($r['top_id'] ?? '') !== '') return syncTop($r); // bijbetaling: de eerste betaling is al verwerkt
    $p = mollie('payments/' . $r['pay_id']); $st = $p['status'] ?? '';
    if ($st === 'paid') { // ook voor handmatige bestellingen ('unpaid') die later via de betaallink zijn betaald; die krijgen opnieuw een bon, nu als betaald
        if (q("update orders set status='paid', paid_amt=null, method='mollie', paid_at=? where id=? and status in ('pending','unpaid')", [(!empty($p['paidAt']) && strtotime($p['paidAt'])) ? strtotime($p['paidAt']) : time(), $r['id']])->rowCount() === 1) { invEnsure((int)$r['id']); receipt($r['id'], $r['status'] === 'unpaid', $r['status'] === 'unpaid'); ownerNote((int)$r['id']); }
        return ['paid'];
    }
    if ($st === 'pending') return ['checking'];
    if (in_array($st, ['failed', 'canceled', 'expired'])) { q("update orders set status='expired' where id=? and status='pending'", [$r['id']]); return ['failed']; }
    return ['failed', $p['_links']['checkout']['href'] ?? null]; // 'open': klant heeft niet afgerond
}

// ---- Afhaaltool (/pickup): eigen wachtwoord (PICKUP_PASS); het beheerwachtwoord werkt hier ook, andersom niet ----
function authPickup() { login(['admin', 'staff', 'pickup']); }
// Kraamscherm met sleutel: een geldige KRAAM_KEY in de link zet een cookie (alleen voor het kraamscherm, niet voor de rest van het beheer).
function kraamCookie() { return hash_hmac('sha256', 'kraamscherm', KRAAM_KEY); }
function kraamKeyOk() { // geldige sleutel in de link of het bijbehorende cookie
    if (strlen(KRAAM_KEY) < 16) return false;
    $g = (string)($_GET['key'] ?? '');
    if ($g !== '' && hash_equals(KRAAM_KEY, $g)) { @setcookie('ob_kraam', kraamCookie(), ['expires' => time() + 86400 * 365, 'path' => sessPath(), 'httponly' => true, 'secure' => !empty($_SERVER['HTTPS'])]); return true; }
    return isset($_COOKIE['ob_kraam']) && hash_equals(kraamCookie(), (string)$_COOKIE['ob_kraam']);
}
function authKraam() { global $ME; if (!whoAmI() && kraamKeyOk()) { $ME = ['kraamscherm', 'pickup', 0]; return; } authPickup(); }
function afhaalnrVooraf() { return (getS()['afhaalnrVooraf'] ?? true) !== false; } // beheer: het afhaalnummer (A65) staat al op de bon in de mail en op de bestelpagina; uit = de klant krijgt het pas aan de kraam
function onr($r) { return (int)(!empty($r['snr']) ? $r['snr'] : $r['id']); } // bestelnummer zoals klant en medewerkers het zien (A65); bestellingen van voor de invoering hebben geen snr en tonen hun id
function walkNr($r) { return (($r['kind'] ?? '') === 'S' ? 'S' : 'K') . (int)$r['nr']; } // nummer aan de kraam: K12 (gewoon) of S3 (snelle kleine bestelling)
function afhaalInfoOn($r) { return in_array((string)($r['date'] ?? ''), getS()['dates'], true); } // 'Online besteld? Geen rij nodig' alleen voor klanten die op een vooraf ingestelde afhaaldag komen
function afhaalBox($r) { // kader in de bon-mail met de afhaalinfo en/of het afhaalnummer; leeg als beide niet van toepassing zijn
    $p = [];
    if (afhaalInfoOn($r)) $p[] = '<b>Online besteld? Geen rij nodig.</b> Loop direct naar het afhaalloket en laat uw QR-code zien. U hoeft niet aan te sluiten in de rij voor bestellingen ter plekke.';
    if (afhaalnrVooraf()) $p[] = '<b>Uw afhaalnummer: A' . onr($r) . '</b>';
    return $p ? '<p style="background:#fff7dc;border:2px solid #e0b000;padding:8px 10px;margin:0 0 12px">' . implode('<br>', $p) . '</p>' : '';
}
function wachtbonQueue($r) { // zet een bon met het volgnummer in de wachtrij van de bonprinter (opnieuw printen kan ook): true = in de wachtrij
    if (!printOn() || !in_array($r['status'], ['paid', 'unpaid'], true) || !empty($r['done'])) return false;
    $pn = printerNaam(getS()['wachtbonPrinter'] ?? ''); $o = (int)$r['id'];
    if (q("select 1 from wacht_print where oid=?", [$o])->fetchColumn()) q("update wacht_print set req=req+1, ts=?, printer=? where oid=?", [time(), $pn, $o]);
    else q("insert into wacht_print(oid,req,done_req,printer,ts) values(?,1,0,?,?)", [$o, $pn, time()]);
    return true;
}
function pickupState($r) { // bestelling + voortgang van de gescande overzakken (zonder telefoon/e-mail)
    $rows = q("select bag,total from pickup_scans where order_id=? order by bag", [$r['id']])->fetchAll(PDO::FETCH_ASSOC);
    $tot = array_values(array_unique(array_map(function ($x) { return (int)$x['total']; }, $rows)));
    return ['order' => ['token' => $r['token'], 'zak' => (string)($r['zakcode'] ?? ''), 'id' => (int)$r['id'], 'nr' => onr($r), 'name' => $r['name'], 'company' => (string)(json_decode((string)($r['biz'] ?? ''), true)['company'] ?? ''), 'date' => $r['date'], 'slot' => $r['slot'],
            'lines' => array_map(function ($l) { return ['id' => $l['id'] ?? null, 'name' => $l['name'], 'qty' => (int)$l['qty']]; }, json_decode($r['items'], true) ?: []),
            'note' => (string)($r['note'] ?? ''), 'perbag' => json_decode((string)($r['perbag'] ?? ''), true) ?: new stdClass,
            'total' => (int)$r['total'], 'due' => dueOf($r), 'credit' => creditOf($r), 'status' => $r['status'], 'paypick' => (int)payAtPick($r), 'done' => (int)$r['done'], 'done_at' => (int)($r['done_at'] ?? 0), 'packed_at' => (int)($r['packed_at'] ?? 0)],
        'bags' => ['total' => $tot ? max($tot) : null, 'scanned' => array_map(function ($x) { return (int)$x['bag']; }, $rows), 'mismatch' => count($tot) > 1]];
}
function ndigits($t) { // telefoonnummer vergelijkbaar maken (+31 / 0031 → 0)
    $d = preg_replace('/\D/', '', (string)$t);
    if (strpos($d, '0031') === 0) return '0' . substr($d, 4);
    if (strpos($d, '31') === 0 && strlen($d) > 9) return '0' . substr($d, 2);
    return $d;
}

$path = trim($_GET['path'] ?? '', '/');
$m = $_SERVER['REQUEST_METHOD'];
$body = json_decode(file_get_contents('php://input'), true) ?: $_POST;
register_shutdown_function(function () use (&$path, &$m, &$body) { // logboek: alleen geslaagde wijzigingen door een ingelogde gebruiker
    global $ME; if (!$ME || $m === 'GET' || http_response_code() >= 400 || strpos($path, 'admin/users') === 0 || $path === 'admin/link/preview' || $path === 'admin/log') return; // voorbeeld/lezen is geen wijziging
    $b = is_array($body) ? $body : []; $id = 0; $t = '';
    if (preg_match('#^admin/order/(\d+)#', $path, $x)) $id = (int)$x[1];
    elseif (!empty($b['token']) && preg_match('/^[0-9a-f]{24}$/', (string)$b['token'])) $id = (int)q("select id from orders where token=?", [$b['token']])->fetchColumn();
    elseif (!empty($b['id'])) $id = (int)$b['id'];
    $n = $id ? '#' . (int)(q("select coalesce(snr,id) from orders where id=?", [$id])->fetchColumn() ?: $id) : '';
    if ($path === 'admin/order' && $m === 'POST') $a = ['Bestelling handmatig ingevoerd', (string)($b['name'] ?? '')];
    elseif (preg_match('#^admin/order/\d+/resend$#', $path)) $a = ['Bevestiging opnieuw gemaild ' . $n, ''];
    elseif (preg_match('#^admin/order/\d+/refund$#', $path)) $a = [(($b['how'] ?? '') === 'cash' ? 'Contant terugbetaald en geannuleerd ' : 'Terugbetaald via Mollie ') . $n, (string)($b['reason'] ?? '')];
    elseif (preg_match('#^admin/order/\d+$#', $path) && $m === 'PUT') $a = ['Bestelling gewijzigd ' . $n, (string)($b['name'] ?? '') . (!empty($b['settle']) ? ' (verschil: ' . $b['settle'] . ')' : '')];
    elseif (preg_match('#^admin/order/\d+/settle$#', $path)) $a = ['Tegoed verrekend ' . $n, (string)($b['how'] ?? '')];
    elseif (preg_match('#^admin/order/\d+/maildoc$#', $path)) $a = ['Factuur gemaild ' . $n, (string)($b['no'] ?? '')];
    elseif (preg_match('#^admin/order/\d+$#', $path) && $m === 'PATCH') $a = isset($b['done']) ? [$b['done'] ? 'Bestelling afgehaald ' . $n : 'Afhalen ongedaan gemaakt ' . $n, ''] : ['Betaalstatus gewijzigd ' . $n, (string)($b['status'] ?? '') . (!empty($b['reason']) ? ': ' . mb_substr((string)$b['reason'], 0, 100) : '')];
    elseif ($path === 'admin/settings') $a = ['Instellingen gewijzigd', ''];
    elseif ($path === 'admin/settings/notify' && $m === 'PUT') $a = ['Meldingsadres gewijzigd', trim((string)($b['email'] ?? '')) !== '' ? trim((string)$b['email']) : 'uitgezet'];
    elseif ($path === 'admin/settings/notify/test') $a = ['Testmelding verstuurd', ''];
    elseif ($path === 'admin/klant-instellingen' && $m === 'PUT') $a = ['Klantscherm-instellingen gewijzigd', ''];
    elseif ($path === 'admin/omroep' && $m === 'PUT') $a = ['Omroep-instellingen gewijzigd', ''];
    elseif ($path === 'admin/omroep/intro') $a = [$m === 'PUT' ? 'Omroep: inleidend geluid geupload' : 'Omroep: inleidend geluid verwijderd', ''];
    elseif ($path === 'admin/season/stop') $a = [!empty($b['stopped']) ? 'Seizoen gestopt' : 'Seizoen heropend', ''];
    elseif ($path === 'admin/season/new') $a = ['Nieuw seizoen gestart', ''];
    elseif ($path === 'admin/walkin/stock') $a = ['Kraamvoorraad gewijzigd', ''];
    elseif ($path === 'admin/walkin/products') $a = ['Kraamproducten gewijzigd', ''];
    elseif ($path === 'admin/walkin/aantallen') $a = ['Extra aantalknoppen aan de kraam gewijzigd', ''];
    elseif ($path === 'admin/walkin/track') $a = ['Kraamstatistiek bijhouden', !empty($b['on']) ? 'aan' : 'uit'];
    elseif ($path === 'admin/walkin/stats-reset') $a = ['Kraamstatistiek gewist', ''];
    elseif ($path === 'admin/walkin/reset') $a = ['Kraambestellingen gewist', ($b['scope'] ?? '') === 'all' ? 'alle dagen' : 'vandaag'];
    elseif (strpos($path, 'admin/link') === 0) $a = [$m === 'DELETE' ? 'Bestel-link verwijderd' : (strpos($path, '/mail') ? 'Bestel-link gemaild' : ($m === 'PUT' ? 'Bestel-link gewijzigd' : 'Bestel-link aangemaakt')), (string)($b['label'] ?? '')];
    elseif ($path === 'pickup/paid') $a = ['Contant betaald gezet ' . $n, ''];
    elseif ($path === 'pickup/done') $a = ['Afgehaald ' . $n, ''];
    elseif ($path === 'pickup/reset') $a = ['Overzakken gereset ' . $n, ''];
    elseif ($path === 'kraam/out') $a = [!empty($b['out']) ? 'Kraamproduct tijdelijk niet beschikbaar' : 'Kraamproduct weer beschikbaar', (string)($b['id'] ?? '')];
    elseif (strpos($path, 'kraam/') === 0 && $path !== 'kraam/data') { $w = !empty($b['id']) ? (string)q("select (case when kind='S' then 'S' else 'K' end)||nr from walkin where id=?", [(int)$b['id']])->fetchColumn() : ''; $a = ['Kraambestelling ' . ['kraam/add' => 'aangemaakt', 'kraam/ready' => 'klaar', 'kraam/done' => 'meegegeven', 'kraam/remove' => 'verwijderd', 'kraam/restore' => 'teruggezet', 'kraam/back' => 'terug naar te maken', 'kraam/paid' => 'betaalstatus gewijzigd', 'kraam/print' => 'bon opnieuw gevraagd'][$path] . ($w !== '' ? ' ' . $w : ''), $path === 'kraam/add' ? mb_substr(implode(', ', array_map(function ($x) { return (int)($x['qty'] ?? 0) . ' ' . (string)($x['id'] ?? ''); }, (array)($b['items'] ?? []))), 0, 200) : '']; }
    elseif ($path === 'prep/pack') $a = [(!array_key_exists('packed', $b) || $b['packed']) ? 'Ingepakt ' . $n : 'Inpakken ongedaan ' . $n, ''];
    else return;
    audit($a[0], $a[1]);
});

// Optie 'forceBase' (beheer): bezoek via een ander adres (www, tweede domein) gaat door naar BASE_URL. ?nobase=1 slaat dit over (noodgreep).
function forceBaseRedirect($page) {
    if (!(getS()['forceBase'] ?? false) || isset($_GET['nobase']) || BASE_URL === '') return;
    $bh = strtolower((string)parse_url(BASE_URL, PHP_URL_HOST)); $bp = parse_url(BASE_URL, PHP_URL_PORT);
    $hh = strtolower((string)($_SERVER['HTTP_HOST'] ?? ''));
    if ($bh === '' || $hh === '' || $hh === $bh . ($bp ? ':' . $bp : '') || $hh === $bh) return;
    header('Cache-Control: no-store, no-cache, must-revalidate, max-age=0'); header('Pragma: no-cache');
    header('Location: ' . rtrim(BASE_URL, '/') . ($page !== '' ? '/' . $page : '/'), true, 302); exit;
}
if ($path === 'privacy' && $m === 'GET') { // privacyverklaring (openbaar)
    header('Content-Type: text/html; charset=utf-8');
    echo tpl('site/privacy', ['favicons' => faviconTags(), 'bedrijf' => h(COMPANY_NAME), 'kvk' => COMPANY_KVK ? ' (KvK ' . h(COMPANY_KVK) . ')' : '', 'mail' => h(PRIVACY_EMAIL), 'css' => h(BASE_URL . '/assets/css/index.css'), 'terug' => h(BASE_URL . '/'), 'datum' => '23 december 2026']); exit;
}
if ($path === 'override-page') { forceBaseRedirect('voorrang'); // /voorrang: staat het uit in het beheer, dan tijdelijk (302, niet te cachen) door naar het gewone formulier
    header('Cache-Control: no-store, no-cache, must-revalidate, max-age=0'); header('Pragma: no-cache');
    if (!(getS()['allowOverride'] ?? true)) {
        $base = preg_replace('#/voorrang/?$#', '/', strtok($_SERVER['REQUEST_URI'] ?? '/voorrang', '?'));
        header('Location: ' . $base, true, 302); exit;
    }
    header('Content-Type: text/html; charset=utf-8'); servePage('index.html'); exit;
}
if (strpos($path, 'asset/') === 0 && $m === 'GET') { // scripts van de beheerpagina's: alleen met het juiste wachtwoord
    $n = substr($path, 6);
    if ($n === 'admin.js') auth(); elseif ($n === 'pickup.js' || $n === 'prep.js') authPickup(); elseif ($n === 'kraam.js') authKraam(); elseif ($n === 'mailing.js') authAdmin(); else out(['err' => 'Niet gevonden'], 404);
    header('Content-Type: application/javascript; charset=utf-8'); header('Cache-Control: no-cache'); readfile(__DIR__ . '/private/js/' . $n); exit;
}
if ($path === 'prep-page') { pageGate(['admin', 'staff', 'pickup']); header('Content-Type: text/html; charset=utf-8'); servePage('prep.html'); exit; }
if ($path === 'kraam-page') { if (!whoAmI() && kraamKeyOk()) $ME = ['kraamscherm', 'pickup', 0]; else pageGate(['admin', 'staff', 'pickup']); header('Content-Type: text/html; charset=utf-8'); servePage('kraam.html'); exit; }
if ($path === 'klantscherm-page') { header('Content-Type: text/html; charset=utf-8'); header('Cache-Control: no-store'); servePage('klantscherm.html'); exit; } // geen inlog: de pagina bevat geen gegevens
function klantLijsten($kc) { // wat er nu op het klantscherm staat: [open (kraam), klaar, te-laat-online]; ook voor de omroep-app
    $today = date('Y-m-d'); $nowMin = (int)date('G') * 60 + (int)date('i'); $open = []; $ready = [];
    foreach (q("select nr,kind,status,created,ready_at from walkin where day=? and status in ('open','ready') order by (kind='S') desc,created,id", [$today])->fetchAll(PDO::FETCH_ASSOC) as $r) { // aan de kraam besteld: K-nummer
        if ($r['status'] === 'ready') { if ((int)$kc['klaarmax'] > 0 && time() - (int)$r['ready_at'] > (int)$kc['klaarmax'] * 60) continue; $ready[] = [(int)$r['ready_at'], ['n' => walkNr($r), 't' => 'k']]; } // staat al te lang klaar (niet meegegeven gemeld): van het scherm
        else $open[] = [0, (int)$r['created'], ['n' => walkNr($r), 't' => 'k']];
    }
    $po = [];
    foreach (q("select id,snr,slot,status,packed_at,paypick from orders where date=? and done=0 and status in ('paid','unpaid') order by id", [$today])->fetchAll(PDO::FETCH_ASSOC) as $r) { // online bestellingen: #-nummer
        if ($r['status'] === 'unpaid' && !payAtPick($r)) continue;
        $st = preg_match('/(\d{1,2})[.:](\d{2})/', (string)$r['slot'], $x) ? (int)$x[1] * 60 + (int)$x[2] : 0;
        $startTs = strtotime($today . ' ' . sprintf('%02d:%02d', intdiv($st, 60), $st % 60)); // begin van het afhaalblok
        // Online bestellingen horen niet op dit scherm, behalve als ze te laat zijn: blok is begonnen en nog niet ingepakt. Zodra zo'n bestelling alsnog is ingepakt, staat hij bij 'Klaar' tot hij is afgehaald.
        if ($r['packed_at']) { if ((int)$r['packed_at'] >= $startTs || (!empty($kc['online']['altijd']) && $st <= $nowMin + 15)) $ready[] = [(int)$r['packed_at'], ['n' => 'A' . onr($r), 't' => 'p']]; continue; }
        if ($st <= $nowMin + (!empty($kc['online']['altijd']) ? 15 : 0)) $po[] = [$st, (int)$r['id'], ['n' => 'A' . onr($r), 't' => 'p']]; // met 'altijd tonen' ook 15 minuten voor het blok
    }
    usort($po, function ($a, $b) { return [$a[0], $a[1]] <=> [$b[0], $b[1]]; });
    usort($ready, function ($a, $b) { return $a[0] <=> $b[0]; });
    return [$open, $ready, $po, $today];
}
// ---- Omroep: muziek en nummers omroepen (aparte app voor Windows en Linux/Pi, docs/omroep.md). Instellingen in het beheer (tabel settings, sleutel 'omroep'); er is altijd maar een speler actief. ----
function omroepDef() {
    return ['muziek' => true, 'omroep' => true, 'bron' => 'map', 'stream' => '', 'vMuziek' => 40, 'vStem' => 90, 'dempen' => 25, 'herhaal' => 1, 'interval' => 60,
        'stem' => 'nl-NL-FennaNeural', 'tekst' => 'Nummer {nummer}, uw bestelling is klaar. Kom ze maar halen!', 'introAan' => true, 'testtekst' => 'Dit is een test van de omroep. Nummer {nummer}, uw bestelling is klaar.',
        'eigen' => [ // eigen omroepen die steeds na een ingestelde tussentijd (minuten) worden omgeroepen; standaard uit
            ['id' => 'e1', 'tekst' => 'Heerlijk verse oliebollen, nog warm uit de pan!', 'aan' => false, 'min' => 15],
            ['id' => 'e2', 'tekst' => 'Wist u dat u de volgende keer ook vooraf online kunt bestellen? Dan slaat u de rij over.', 'aan' => false, 'min' => 30],
            ['id' => 'e3', 'tekst' => 'Let op het scherm: zodra uw nummer bij Klaar staat, kunt u uw bestelling ophalen.', 'aan' => false, 'min' => 20]]];
}
function omroepTekst($t) { return trim(preg_replace('/[\x00-\x1f]+/u', ' ', (string)$t)); }
function omroepEigen($l, $cur) { // lijst eigen omroepen controleren (max 10): id, tekst 1 tot 200 tekens, aan, tussentijd 1 tot 720 minuten; lege regels vervallen
    if (!is_array($l)) return $cur;
    $uit = []; $ids = [];
    foreach (array_values($l) as $x) {
        if (!is_array($x) || count($uit) >= 10) continue;
        $t = omroepTekst($x['tekst'] ?? ''); if ($t === '') continue;
        if (mb_strlen($t) > 200) out(['err' => 'Een eigen omroep mag maximaal 200 tekens lang zijn.'], 400);
        $id = (string)($x['id'] ?? ''); if (!preg_match('/^e[0-9a-f]{1,12}$/', $id) || isset($ids[$id])) $id = 'e' . bin2hex(random_bytes(4));
        $ids[$id] = 1; $uit[] = ['id' => $id, 'tekst' => $t, 'aan' => !empty($x['aan']), 'min' => max(1, min(720, (int)($x['min'] ?? 15)))];
    }
    return $uit;
}
function omroepZegPush($t) { // een zin die zo snel mogelijk wordt omgeroepen (vrij invoerveld en de knop Nu in het venster Omroep op /kraam); de actieve speler haalt hem bij de volgende poll op
    $l = json_decode((string)q("select v from settings where k='omroep_zeg'")->fetchColumn(), true); $l = is_array($l) ? $l : [];
    $l = array_values(array_filter($l, function ($x) { return time() - (int)$x['ts'] < 120; })); $l[] = ['id' => bin2hex(random_bytes(6)), 'ts' => time(), 'zeg' => $t];
    q("insert or replace into settings(k,v) values('omroep_zeg',?)", [json_encode(array_slice($l, -10))]);
}
function omroepStemmen() { return ['nl-NL-FennaNeural' => 'Fenna (vrouw, Nederland)', 'nl-NL-ColetteNeural' => 'Colette (vrouw, Nederland)', 'nl-NL-MaartenNeural' => 'Maarten (man, Nederland)', 'nl-BE-DenaNeural' => 'Dena (vrouw, Belgie)', 'nl-BE-ArnaudNeural' => 'Arnaud (man, Belgie)']; }
function omroepNorm($b, $cur) { // controleert en schoont de instellingen; velden die ontbreken houden hun huidige waarde (de speler kan zo alleen muziek aan/uit zetten)
    $n = function ($k, $lo, $hi) use ($b, $cur) { return max($lo, min($hi, (int)($b[$k] ?? $cur[$k]))); };
    $st = (string)($b['stem'] ?? $cur['stem']); $tk = trim(str_replace(["\r", "\n"], ' ', (string)($b['tekst'] ?? $cur['tekst']))); $tt = trim(str_replace(["\r", "\n"], ' ', (string)($b['testtekst'] ?? $cur['testtekst']))); $sr = trim((string)($b['stream'] ?? $cur['stream']));
    if ($sr !== '' && !preg_match('#^https?://\S{4,480}$#i', $sr)) out(['err' => 'Ongeldig adres van de stream. Gebruik bijvoorbeeld https://stream.voorbeeld.nl/radio.mp3.'], 400);
    if ($tk === '' || mb_strlen($tk) > 200) out(['err' => 'De omroeptekst moet tussen 1 en 200 tekens lang zijn.'], 400);
    if ($tt === '' || mb_strlen($tt) > 200) out(['err' => 'De testtekst moet tussen 1 en 200 tekens lang zijn.'], 400);
    $ia = array_key_exists('introAan', $b) ? !empty($b['introAan']) : (bool)$cur['introAan'];
    return ['introAan' => $ia, 'muziek' => array_key_exists('muziek', $b) ? !empty($b['muziek']) : (bool)$cur['muziek'], 'omroep' => array_key_exists('omroep', $b) ? !empty($b['omroep']) : (bool)$cur['omroep'],
        'bron' => (($b['bron'] ?? $cur['bron']) === 'stream') ? 'stream' : 'map', 'stream' => $sr, 'vMuziek' => $n('vMuziek', 0, 100), 'vStem' => $n('vStem', 0, 100), 'dempen' => $n('dempen', 0, 100),
        'herhaal' => $n('herhaal', 1, 10), 'interval' => $n('interval', 10, 600), 'stem' => isset(omroepStemmen()[$st]) ? $st : $cur['stem'], 'tekst' => $tk, 'testtekst' => $tt,
        'eigen' => array_key_exists('eigen', $b) ? omroepEigen($b['eigen'], $cur['eigen']) : $cur['eigen']];
}
function omroepIntro() { // het inleidende geluid (jingle): [v, naam, ext, size] of null; het bestand staat in data/omroep/
    $v = json_decode((string)q("select v from settings where k='omroep_intro'")->fetchColumn(), true);
    return is_array($v) && !empty($v['v']) && is_file(__DIR__ . '/data/omroep/intro-' . $v['v'] . '.' . $v['ext']) ? $v : null;
}
function omroepIntroWeg() { foreach (glob(__DIR__ . '/data/omroep/intro-*') ?: [] as $f) @unlink($f); q("delete from settings where k='omroep_intro'"); }
function omroepCfg() { $v = json_decode((string)q("select v from settings where k='omroep'")->fetchColumn(), true); $d = omroepDef(); return is_array($v) ? array_intersect_key($v, $d) + $d : $d; }
function omroepSpreek($nr, $cfg, $tekst = null) { // 'K12' wordt 'K 12' (de stem leest dan de letter en het getal apart), daarna de tekst uit het beheer
    $z = preg_replace('/^([A-Za-z])(\d+)$/', '$1 $2', (string)$nr);
    return str_replace('{nummer}', $z, (string)($tekst ?? $cfg['tekst']));
}
function omroepActief() { $v = json_decode((string)q("select v from settings where k='omroep_actief'")->fetchColumn(), true); return is_array($v) ? $v : ['id' => '', 'naam' => '', 'seen' => 0]; }
function omroepKey() { // de spelers gebruiken dezelfde sleutel als de bonprinters (PRINT_KEY)
    header('Cache-Control: no-store');
    $given = (string)($_SERVER['HTTP_X_PRINT_KEY'] ?? ($_GET['key'] ?? ''));
    if (!printOn() || !hash_equals(PRINT_KEY, $given)) { usleep(400000); out(['err' => printOn() ? 'Geen toegang: controleer de sleutel.' : 'De omroep staat uit. Zet PRINT_KEY (minimaal 16 tekens) in config.php.'], 403); }
}
if ($path === 'omroep/poll' && $m === 'GET') { // de speler belt elke paar seconden: wie is actief, de instellingen en wat er klaar staat
    omroepKey();
    $id = preg_replace('/[^a-z0-9]/i', '', (string)($_GET['id'] ?? '')); $naam = printerNaam($_GET['naam'] ?? '') ?: 'onbekend';
    if (strlen($id) < 8) out(['err' => 'Ongeldige speler.'], 400);
    $act = omroepActief(); $vrij = $act['id'] === '' || $act['id'] === $id || time() - (int)$act['seen'] > 15 || !empty($_GET['take']);
    if ($vrij) { $act = ['id' => $id, 'naam' => $naam, 'seen' => time()]; q("insert or replace into settings(k,v) values('omroep_actief',?)", [json_encode($act)]); }
    $cfg = omroepCfg(); $uit = ['now' => time(), 'tzoff' => (int)date('Z'), 'actief' => $vrij ? 1 : 0, 'door' => $vrij ? $naam : (string)$act['naam'], 'cfg' => $cfg];
    if ($vrij) {
        list($o, $ready) = klantLijsten(klantCfg()); $uit['klaar'] = [];
        foreach ($ready as $x) $uit['klaar'][] = ['n' => $x[1]['n'], 'ts' => (int)$x[0], 'zeg' => omroepSpreek($x[1]['n'], $cfg)];
        $ig = omroepIntro(); $uit['intro'] = $ig ? ['v' => $ig['v'], 'ext' => $ig['ext'], 'size' => (int)$ig['size']] : null;
        $t = json_decode((string)q("select v from settings where k='omroep_test'")->fetchColumn(), true);
        $uit['test'] = (is_array($t) && time() - (int)$t['ts'] < 60) ? ['id' => (string)$t['id'], 'zeg' => omroepSpreek('K12', $cfg, $cfg['testtekst'])] : null;
        $zl = json_decode((string)q("select v from settings where k='omroep_zeg'")->fetchColumn(), true); $uit['zeg'] = [];
        foreach (is_array($zl) ? $zl : [] as $x) if (time() - (int)$x['ts'] < 60) $uit['zeg'][] = ['id' => (string)$x['id'], 'zeg' => (string)$x['zeg']];
    }
    out($uit);
}
if ($path === 'omroep/intro' && $m === 'GET') { // de speler haalt het inleidende geluid een keer op (en onthoudt het tot er een nieuwe versie is)
    omroepKey(); $ig = omroepIntro(); if (!$ig) out(['err' => 'Er is geen inleidend geluid.'], 404);
    $f = __DIR__ . '/data/omroep/intro-' . $ig['v'] . '.' . $ig['ext'];
    while (ob_get_level()) ob_end_clean();
    header('Content-Type: application/octet-stream'); header('Content-Length: ' . filesize($f)); readfile($f); exit;
}
if ($path === 'omroep/panel' && ($m === 'GET' || $m === 'POST')) { // bedieningsvenster Omroep in /kraam: alleen muziek aan/uit, volume muziek, volume stem en muziek tijdens een omroep; elke wijziging geldt direct
    authKraam(); header('Cache-Control: no-store'); $cfg = omroepCfg();
    if ($m === 'POST') {
        $b = array_intersect_key((array)$body, ['muziek' => 1, 'vMuziek' => 1, 'vStem' => 1, 'dempen' => 1]);
        if (isset($body['eigen']) && is_array($body['eigen'])) { // alleen aan/uit en tussentijd van bestaande eigen omroepen; de tekst wijzigt u in /admin
            $w = []; foreach ($body['eigen'] as $x) if (is_array($x) && isset($x['id'])) $w[(string)$x['id']] = $x;
            $b['eigen'] = array_map(function ($e) use ($w) { $x = $w[$e['id']] ?? null; if ($x) { if (array_key_exists('aan', $x)) $e['aan'] = !empty($x['aan']); if (array_key_exists('min', $x)) $e['min'] = (int)$x['min']; } return $e; }, $cfg['eigen']);
        }
        $cfg = omroepNorm($b, $cfg); q("insert or replace into settings(k,v) values('omroep',?)", [json_encode($cfg)]);
        $z = omroepTekst($body['zeg'] ?? '');
        if ($z !== '') { if (mb_strlen($z) > 200) out(['err' => 'De omroep mag maximaal 200 tekens lang zijn.'], 400); omroepZegPush($z); }
        if (!empty($body['nu'])) foreach ($cfg['eigen'] as $e) if ($e['id'] === (string)$body['nu']) omroepZegPush($e['tekst']);
    }
    $a = omroepActief(); out(['cfg' => array_intersect_key($cfg, ['muziek' => 1, 'vMuziek' => 1, 'vStem' => 1, 'dempen' => 1, 'eigen' => 1]), 'speler' => ['naam' => (string)$a['naam'], 'sec' => $a['seen'] ? time() - (int)$a['seen'] : null], 'print' => printOn() ? 1 : 0]);
}
if ($path === 'omroep/set' && $m === 'POST') { omroepKey(); $cur = omroepCfg(); $new = omroepNorm(array_intersect_key((array)$body, ['muziek' => 1, 'omroep' => 1]), $cur); q("insert or replace into settings(k,v) values('omroep',?)", [json_encode($new)]); out(['ok' => true, 'cfg' => $new]); } // knoppen in de speler: alleen muziek en omroep aan/uit
if ($path === 'klant/data' && $m === 'GET') { // scherm voor klanten aan de kraam: alleen nummers (geen namen, geen producten). Sleutel KLANT_KEY of KIJKSCHERM_KEY in de link, of een ingelogde medewerker.
    header('Cache-Control: no-store');
    $w = whoAmI(); $given = (string)($_GET['key'] ?? ''); $keyOk = false;
    foreach ([KLANT_KEY, KIJKSCHERM_KEY] as $k) if (strlen($k) >= 16 && hash_equals($k, $given)) $keyOk = true;
    if (!$keyOk && !($w && in_array($w[1], ['admin', 'staff', 'pickup'], true))) { usleep(400000); out(['err' => (strlen(KLANT_KEY) < 16 && strlen(KIJKSCHERM_KEY) < 16) ? 'Het klantscherm staat uit. Zet KLANT_KEY (minimaal 16 tekens) in config.php.' : 'Geen toegang: controleer de sleutel in de link.'], 403); }
    $kc = klantCfg(); // timing en slides uit het beheer
    $demo = ($w && $w[1] === 'admin' && in_array((string)($_GET['demo'] ?? ''), ['nummers', 'telaat', 'leeg'], true)) ? (string)$_GET['demo'] : ''; // live voorbeeld in het beheer: nepnummers, en eventueel de instellingen zoals ze nu in het formulier staan
    if (!$demo) { $lk = (int)q("select v from settings where k='klantpoll'")->fetchColumn(); if (time() - $lk >= 10) q("insert or replace into settings(k,v) values('klantpoll',?)", [(string)time()]); } // levensteken van het klantscherm, voor de melding op /kraam (het voorbeeld in het beheer telt niet mee)
    if ($demo && isset($_GET['kc']) && strlen((string)$_GET['kc']) < 8000 && is_array($dj = json_decode((string)$_GET['kc'], true))) $kc = klantParse($dj);
    list($open, $ready, $po, $today) = klantLijsten($kc); $nowMin = (int)date('G') * 60 + (int)date('i');
    if ($demo) { // voorbeeld: alleen nepnummers, de echte bestellingen doen niet mee
        $nu = time(); $open = []; $po = []; $ready = [];
        if ($demo !== 'leeg') {
            $ready = [[$nu - 120, ['n' => 'K39', 't' => 'k']], [$nu - 60, ['n' => 'A110', 't' => 'p']]];
            $ouder = $demo === 'telaat' ? max(1, (int)$kc['kraam']['min']) * 60 + 300 : 20; // 'telaat': zo lang aan het wachten dat de te-laat-melding meespeelt
            for ($i = 0, $nk = $demo === 'telaat' ? max(2, (int)$kc['kraam']['vanaf']) : 3; $i < $nk; $i++) $open[] = [0, $nu - $ouder - $i, ['n' => 'K' . (41 + $i), 't' => 'k']];
            if ($demo === 'telaat') for ($i = 0, $np = max(2, (int)$kc['online']['vanaf']); $i < $np; $i++) $po[] = [0, 112 + $i, ['n' => 'A' . (112 + $i), 't' => 'p']];
        }
    }
    $out = array_merge(array_map(function ($x) { return $x[2]; }, $open), array_map(function ($x) { return $x[2]; }, $po));
    $onder = array_values(array_filter(array_map('trim', preg_split('/\R/', tpl('klantscherm/klantscherm-onderaan'))), function ($l) { return $l !== '' && $l[0] !== '#'; })); // teksten zijn aanpasbaar in templates/klantscherm/klantscherm-*.html
    $mel = []; // meldingen over het hele scherm: elk bestand templates/klantscherm/klantscherm-melding-*.html is er een; geen bestanden = nooit een melding
    foreach (glob(__DIR__ . '/templates/klantscherm/klantscherm-melding-*.html') ?: [] as $f) { $b = basename($f, '.html'); if (preg_match('/^klantscherm-melding-[\w-]+$/', $b)) $mel[] = $b; }
    sort($mel, SORT_NATURAL); // op nummer: 10 komt na 9
    $meldingen = []; $dx = []; $beurt = []; // beurt: welke meldingen vaker terugkomen, als [plaats in de lijst, elke zoveelste beurt] (instelbaar per slide in het beheer)
    foreach (array_slice($mel, 0, 20) as $b) {
        if (!klantSlideCfg($kc, $b)['on']) continue; // uitgeschakeld in het beheer
        $h = trim(tpl('klantscherm/' . $b, ['jaar' => (int)date('Y') + ((int)date('n') >= 11 ? 1 : 0)]));
        if ($h === '') continue;
        $k = (int)klantSlideCfg($kc, $b)['k'];
        if ($k >= 2) $beurt[] = [count($meldingen), min(100, $k)];
        $dx[] = (int)(klantSlideCfg($kc, $b)['d'] ?? 0); // eigen duur van deze slide (seconden, 0 = gewoon)
        $meldingen[] = $h;
    }
    $cl = function ($v, $lo, $hi) { return max($lo, min($hi, (int)$v)); };
    $elke = $cl($kc['beurt'], 0, 3600);
    if ($elke && (int)$kc['overzicht'] > 0) $elke = $cl($kc['overzicht'], 3, 3600) + $cl($kc['duur'], 3, 300); // vaste duur voor het overzicht: de beurtlengte telt dan niet mee
    $inst = ['poll' => $cl($kc['poll'], 2, 60), 'elke' => $elke, 'duur' => $elke ? $cl($kc['duur'], 3, max(3, $elke - 1)) : 0, 'pauze' => $cl($kc['pauze'], 0, 300), 'wissel' => $cl($kc['wissel'], 3, 60), 'nieuw' => $cl($kc['nieuw'], 0, 300), 'leeg' => $kc['leeg'] ? 1 : 0, 'leegduur' => $cl($kc['leegduur'], 3, 300), 'beurt' => $beurt, 'dx' => array_map(function ($d) use ($cl, $kc) { return $d > 0 ? max(0, $cl($d, 3, 300) - $cl($kc['duur'], 3, 300)) : 0; }, $dx)]; // dx: extra seconden per slide, boven op de gewone duur
    // 'Te laat'-meldingen: alleen zolang het speelt. Online bestellingen te laat (staan als #nummer bij 'Wordt gebakken'), of kraambestellingen die al langer dan KLANT_TELAAT_KRAAM_MIN minuten openstaan (met de verwachte wachttijd).
    $extra = []; $eo = $kc['online']['on'] ? (int)$kc['online']['k'] : 0; $ek = $kc['kraam']['on'] ? (int)$kc['kraam']['k'] : 0; // elke zoveelste beurt van de meldingen (2 tot 100, 0 = nooit), zoals KLANT_MELDING_<nummer>_BEURTEN
    if ($eo > 0 && count(array_filter($po, function ($x) use ($nowMin) { return $x[0] <= $nowMin; })) >= max(1, (int)$kc['online']['vanaf']) && ($h = trim(tpl('klantscherm/klantscherm-telaat-online'))) !== '') $extra[] = ['h' => $h, 'k' => max(2, min(100, $eo))];
    if ($ek > 0 && $open) {
        $wi = wachtInfo($kc, $open);
        if ($wi['on']) {
            $min = $wi['min'];
            $tl = array_values(array_filter(array_map('trim', preg_split('/\R/', tpl('klantscherm/klantscherm-onderaan-telaat', ['wacht' => $min]))), function ($l) { return $l !== '' && $l[0] !== '#'; })); if ($tl) $onder = $tl; // onderaan: andere teksten zolang het te druk is
            if (($h = trim(tpl('klantscherm/klantscherm-telaat-kraam', ['wacht' => $min]))) !== '') $extra[] = ['h' => $h, 'k' => max(2, min(100, $ek))];
        }
    }
    // Zuinig met mobiel internet: de meldingen en de tekst rechts (samen zo'n 60 KB) veranderen bijna nooit. Het scherm onthoudt ze en geeft in ?tv= het versienummer door; klopt dat, dan blijven ze weg uit het antwoord. Een ouder scherm zonder tv krijgt alles.
    $vast = ['rechts' => tpl('klantscherm/klantscherm-rechts'), 'meldingen' => $meldingen];
    $tv = substr(md5(json_encode($vast)), 0, 12);
    $wi2 = $open ? wachtInfo($kc, $open) : null; $wachtOn = $wi2 && ($wi2['on'] || !empty(getS()['wachtAltijd']));
    $tekst = ['onderaan' => array_slice($onder, 0, 30)];
    if ((string)($_GET['tv'] ?? '') !== $tv) $tekst += $vast;
    outGz(['now' => time(), 'tzoff' => (int)date('Z'), 'today' => $today, 'inst' => $inst, 'tv' => $tv, 'tekst' => $tekst, 'open' => array_slice($out, 0, 60), 'ready' => array_slice(array_map(function ($x) { return $x[1]; }, $ready), 0, 60), 'extra' => $extra, 'wacht' => ['on' => $wachtOn ? 1 : 0, 'min' => $wi2 ? $wi2['min'] : 0]]);
}
if ($path === 'manifest' && $m === 'GET') { // app-gegevens, zodat "Toevoegen aan startscherm" een app zonder adresbalk maakt. Geen gegevens: het geeft alleen de link terug die de pagina zelf opgaf.
    $u = (string)($_GET['u'] ?? '');
    $pg = ['kijkscherm' => 'Inpakken', 'klantscherm' => 'Uw bestelling', 'kraam' => 'Kraam'];
    $seg = basename((string)parse_url($u, PHP_URL_PATH));
    if (!preg_match('#^/(?!/)[A-Za-z0-9/_.-]*(\?[^\s"<>\\\\\x00-\x1f]*)?$#', $u) || !isset($pg[$seg]) || strlen($u) > 300) out(['err' => 'Ongeldige link'], 400);
    $ic = iconUrl(); $icons = [];
    if ($ic !== '') $icons[] = ['src' => $ic, 'sizes' => 'any', 'type' => preg_match('#\.(jpe?g)(\?|$)#i', $ic) ? 'image/jpeg' : (preg_match('#\.webp(\?|$)#i', $ic) ? 'image/webp' : 'image/png'), 'purpose' => 'any'];
    header('Content-Type: application/manifest+json; charset=utf-8'); header('Cache-Control: no-store');
    echo json_encode(['name' => $pg[$seg] . ' - ' . COMPANY_NAME, 'short_name' => $pg[$seg], 'start_url' => $u, 'display' => 'fullscreen', 'display_override' => ['fullscreen', 'standalone'], 'orientation' => 'any', 'background_color' => '#1f5f8b', 'theme_color' => '#1f5f8b', 'icons' => $icons], JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE);
    exit;
}
if ($path === 'zak-page') { // wat een klant (of een voorbijganger) ziet na het scannen van de QR-code op een overzak: alleen een vriendelijke tekst. Er wordt niets opgezocht, dus geen naam, adres, telefoonnummer of bedrag.
    header('Content-Type: text/html; charset=utf-8'); header('Cache-Control: no-store'); header('X-Robots-Tag: noindex');
    $nr = (int)($_GET['nr'] ?? 0); $van = (int)($_GET['van'] ?? 0);
    $zak = ($nr >= 1 && $van >= 1 && $nr <= $van && $van <= 50) ? 'Dit is zak ' . $nr . ' van ' . $van . ' van een online bestelling.' : 'Dit is een zak met een online bestelling.';
    echo strtr((string)file_get_contents(__DIR__ . '/zak.html'), ['<!--ICONS-->' => faviconTags(), '{{bedrijf}}' => h(COMPANY_NAME), '<!--INHOUD-->' => tpl('site/zak', ['zak' => h($zak), 'link' => h(rtrim(BASE_URL, '/') . '/')])]);
    exit;
}
if ($path === 'kijkscherm-page') { header('Content-Type: text/html; charset=utf-8'); header('Cache-Control: no-store'); servePage('kijkscherm.html'); exit; } // geen inlog: de pagina zelf bevat geen gegevens, die komen via kijkscherm/data
if ($path === 'kijkscherm/data' && $m === 'GET') { // kijkscherm zonder aanraking: sleutel in de link (KIJKSCHERM_KEY) of een ingelogde medewerker. Alleen lezen, alleen korte namen.
    header('Cache-Control: no-store');
    $w = whoAmI(); $keyOk = strlen(KIJKSCHERM_KEY) >= 16 && hash_equals(KIJKSCHERM_KEY, (string)($_GET['key'] ?? ''));
    if (!$keyOk && !($w && in_array($w[1], ['admin', 'staff', 'pickup'], true))) { usleep(400000); out(['err' => strlen(KIJKSCHERM_KEY) < 16 ? 'Het kijkscherm staat uit. Zet KIJKSCHERM_KEY (minimaal 16 tekens) in config.php.' : 'Geen toegang: controleer de sleutel in de link.'], 403); }
    $s = getS(); $today = date('Y-m-d');
    $rows = q("select id,snr,name,date,slot,items,status,done,packed_at,note,perbag,paypick,arrived from orders where status in ('paid','unpaid') and date=? order by slot,id", [$today])->fetchAll(PDO::FETCH_ASSOC); // alleen vandaag: geen bestellingen van volgende dagen
    $res = [];
    foreach ($rows as $r) {
        if ($r['status'] === 'unpaid' && !payAtPick($r)) continue; // nog niet betaald en niet 'betalen bij afhalen': nog niet inpakken
        if ($r['done']) { $res[] = ['id' => (int)$r['id'], 'date' => $r['date'], 'slot' => $r['slot'], 'packed' => 1, 'done' => 1]; continue; } // al afgehaald: telt alleen mee voor de voortgang
        $pb = json_decode((string)($r['perbag'] ?? ''), true) ?: [];
        $nm = preg_split('/\s+/u', trim((string)$r['name'])); $short = $nm[0] . (count($nm) > 1 ? ' ' . mb_strtoupper(mb_substr(end($nm), 0, 1)) . '.' : ''); // 'Piet de Vries' wordt 'Piet V.'
        $res[] = ['id' => (int)$r['id'], 'nr' => onr($r), 'name' => $short, 'date' => $r['date'], 'slot' => $r['slot'], 'packed' => (int)!empty($r['packed_at']), 'done' => 0, 'arr' => (int)!empty($r['arrived']), 'note' => mb_substr((string)($r['note'] ?? ''), 0, 120),
            'items' => array_map(function ($l) use ($pb) { return ['name' => $l['name'], 'qty' => (int)$l['qty'], 'bag' => (int)($pb[$l['id'] ?? ''] ?? 0)]; }, json_decode($r['items'], true) ?: [])];
    }
    $wk = array_map(function ($r) { return ['nr' => (int)$r['nr'], 'st' => $r['status'], 'paid' => (int)$r['paid'], 'created' => (int)$r['created'], 'items' => array_map(function ($l) { return ['name' => $l['name'], 'qty' => (int)$l['qty']]; }, json_decode((string)$r['items'], true) ?: [])]; },
        q("select nr,items,paid,status,created from walkin where day=? and status in ('open','ready') order by created,id", [$today])->fetchAll(PDO::FETCH_ASSOC));
    out(['now' => time(), 'tzoff' => (int)date('Z'), 'today' => $today, 'ahead' => max(0, min(600, (int)($s['kijkVooruit'] ?? 45))), 'wacht' => wachtScherm(), 'orders' => $res, 'walkin' => $wk, 'products' => array_values(array_map(function ($p) { return $p['name']; }, $s['products']))]);
}
if ($path === 'pickup-page') { pageGate(['admin', 'staff', 'pickup']); header('Content-Type: text/html; charset=utf-8'); servePage('pickup.html'); exit; }
if ($path === 'login' && $m === 'POST') {
    $u = trim((string)($body['username'] ?? '')); $k = lockKey($u); $left = lockLeft($k);
    $wait = function ($sec) { return 'Te veel foute pogingen. Probeer het over ' . max(1, (int)ceil($sec / 60)) . ' minuut/minuten opnieuw, of vraag een beheerder de blokkade op te heffen.'; };
    if ($left > 0) { usleep(300000); out(['err' => $wait($left), 'locked' => true], 429); }
    $w = checkCreds($u, (string)($body['password'] ?? ''));
    if (!$w) {
        $f = q("select n,ts from loginfail where k=?", [$k])->fetch(PDO::FETCH_ASSOC);
        $n = ($f && (int)$f['ts'] > time() - LOCK_SECS ? (int)$f['n'] : 0) + 1; $until = $n >= LOCK_AFTER ? time() + LOCK_SECS : 0;
        q("insert or replace into loginfail(k,n,ts,until) values(?,?,?,?)", [$k, $n, time(), $until]);
        if ($until) { auditAs($k === '*' ? '(onbekende naam)' : $k, '-', 'Inloggen geblokkeerd', $n . ' foute pogingen, ' . (LOCK_SECS / 60) . ' minuten'); out(['err' => $wait(LOCK_SECS), 'locked' => true], 429); }
        usleep(500000); out(['err' => 'Onjuiste gebruikersnaam of wachtwoord.' . ($n >= 3 ? ' Nog ' . (LOCK_AFTER - $n) . ' poging(en) voordat de blokkade ingaat.' : '')], 401);
    }
    q("delete from loginfail where k=?", [$k]);
    sessSet($w[3], $w[0], $w[4]); out(['ok' => true, 'name' => $w[0], 'role' => $w[1]]);
}
if ($path === 'logout') { sessClear(); out(['ok' => true]); }
// Pagina's per rol, voor de melding 'geen toegang tot deze pagina' (alleen de pagina's waar dit account wel bij mag)
const PAGES = [
    ['path' => 'prep', 'name' => '/prep', 'desc' => 'voorbereiden: overzicht per tijdblok (A4), grafieken en inpakken scannen', 'roles' => ['admin', 'staff', 'pickup']],
    ['path' => 'pickup', 'name' => '/pickup', 'desc' => 'afhalen: bon en overzakken scannen', 'roles' => ['admin', 'staff', 'pickup']],
    ['path' => 'kraam', 'name' => '/kraam', 'desc' => 'bestellingen aan de kraam invoeren, op klaar zetten, meegeven en de bon nog een keer printen', 'roles' => ['admin', 'staff', 'pickup']],
    ['path' => 'kijkscherm', 'name' => '/kijkscherm', 'desc' => 'kijkscherm voor het personeel: online bestellingen en kraambestellingen per tijdblok', 'roles' => ['admin', 'staff', 'pickup']],
    ['path' => 'mailing', 'name' => '/mailing', 'desc' => 'mailing: eenmalig bericht met verzoek om een Google-review aan klanten van dit seizoen', 'roles' => ['admin']],
    ['path' => 'admin', 'name' => '/admin', 'desc' => 'beheer: bestellingen bekijken en beheren', 'roles' => ['admin', 'staff', 'readonly']],
    ['path' => '', 'name' => 'Bestelformulier', 'desc' => 'hier bestellen klanten', 'roles' => ['admin', 'staff', 'pickup', 'readonly']],
];
if ($path === 'me') {
    $w = whoAmI(); $pg = [];
    if ($w) foreach (PAGES as $x) if (in_array($w[1], $x['roles'], true)) $pg[] = ['url' => BASE_URL . '/' . $x['path'], 'name' => $x['name'], 'desc' => $x['desc']];
    out($w ? ['name' => $w[0], 'role' => $w[1], 'roleName' => ROLES[$w[1]] ?? '', 'pages' => $pg] : ['name' => null]);
}
// ---- Mailing: eenmalig bericht (bedankt + Google-review) aan klanten met een afgeronde bestelling in het huidige seizoen; alleen voor de beheerder (pagina /mailing) ----
function mailingNaamCase($w) { // Jansen, PIET of piet wordt Jansen, Piet; een naam die al hoofd- en kleine letters door elkaar heeft (McDonald) blijft zoals hij is
    $tv = ['van', 'de', 'der', 'den', 'ter', 'te', 'ten', 'von', 'het', "'t", 'el', 'la', 'le', 'du', 'op', 'in'];
    $o = [];
    foreach (explode(' ', $w) as $x) {
        $l = mb_strtolower($x);
        if (in_array($l, $tv, true)) $o[] = $l;
        elseif ($x === $l || $x === mb_strtoupper($x)) $o[] = preg_replace('/^Ij/u', 'IJ', mb_convert_case($l, MB_CASE_TITLE));
        else $o[] = $x;
    }
    return implode(' ', $o);
}
// Aanhef voor "Beste ...": een voornaam als die duidelijk is, anders veilig "klant" (geen voorletters, bedrijfsnamen, e-mailadressen of "Jan en Marie")
function mailingAanspreek($naam) {
    $n = trim(preg_replace('/\s+/u', ' ', (string)$naam));
    if ($n === '' || !preg_match('/\p{L}{2}/u', $n) || preg_match('/[@\d&\/()]/u', $n) || preg_match('/\b(b\.?v\.?|n\.?v\.?|v\.?o\.?f\.?|stichting|bedrijf|restaurant|caf[eé]|school|gemeente|vereniging|club|bakkerij|snackbar|slagerij|kantoor)\b/iu', $n) || preg_match('/ (en|of) /iu', $n)) return 'klant';
    $w = explode(' ', $n); $f = mb_strtolower(rtrim($w[0], '.'));
    $tit = ['mevr' => 'mevrouw', 'mevrouw' => 'mevrouw', 'mw' => 'mevrouw', 'dhr' => 'meneer', 'meneer' => 'meneer', 'hr' => 'meneer', 'heer' => 'meneer', 'fam' => 'familie', 'familie' => 'familie'];
    if (isset($tit[$f])) return count($w) > 1 ? $tit[$f] . ' ' . mailingNaamCase(implode(' ', array_slice($w, 1))) : 'klant';
    if (preg_match('/^(\p{L}\.)+$/u', $w[0]) || mb_strlen($w[0]) < 2) return 'klant'; // voorletters (J. of J.P.): dan weten wij niet hoe we iemand moeten aanspreken
    if (in_array($f, ['van', 'de', 'der', 'den', 'ter', 'te', 'ten', 'von', 'het', "'t", 'el', 'la', 'le', 'du'], true)) return 'klant'; // alleen een achternaam met voorvoegsel
    return mailingNaamCase($w[0]);
}
// Logo voor in de mail (ingesloten in de mail zelf, niet online gelinkt): hetzelfde logo als op de bon (bonLogoUrl: logo-adres uit het beheer, LOGO_URL, INVOICE_LOGO of logo.png in de map). PNG, JPG, GIF of WebP tot 400 kB; een dag onthouden.
function mailingLogoUrl() { // welk logo: het eigen adres van de mailingpagina, anders het logo van de site, de factuur, logo.png in de map, en pas als laatste het bonlogo (dat is soms een zwart-wit plaatje voor de printer)
    $c = json_decode((string)q("select v from settings where k='mailing'")->fetchColumn(), true) ?: [];
    foreach ([brandUrl((string)($c['logoUrl'] ?? '')), brandUrl(LOGO_URL), brandUrl(INVOICE_LOGO)] as $u) if ($u !== '' && !preg_match('/\.svg(\?|$)/i', $u)) return $u;
    foreach (['png', 'jpg', 'jpeg', 'webp'] as $ext) if (is_file(__DIR__ . '/logo.' . $ext)) return rtrim(BASE_URL, '/') . '/logo.' . $ext . '?v=' . filemtime(__DIR__ . '/logo.' . $ext);
    return bonLogoUrl();
}
function mailingLogoMaak($bytes) { // logo netjes maken voor de mail: op wit gezet (geen rare grijze randen bij transparantie), op dubbele grootte voor scherpte op telefoons, nooit opgerekt
    if (!function_exists('imagecreatefromstring') || !($im = @imagecreatefromstring($bytes))) return $bytes;
    if (function_exists('imagepalettetotruecolor')) @imagepalettetotruecolor($im);
    $w = imagesx($im); $h = imagesy($im); $s = min(1, 480 / $w, 160 / $h); $nw = max(1, (int)round($w * $s)); $nh = max(1, (int)round($h * $s));
    $o = imagecreatetruecolor($nw, $nh); imagefill($o, 0, 0, imagecolorallocate($o, 255, 255, 255)); imagealphablending($o, true); imagealphablending($im, true);
    imagecopyresampled($o, $im, 0, 0, 0, 0, $nw, $nh, $w, $h);
    ob_start(); imagepng($o, null, 9); $p = (string)ob_get_clean();
    return $p !== '' ? $p : $bytes;
}
function mailingLogo($force = false) { // [afbeelding of '', adres of '']
    static $mem = []; $u = mailingLogoUrl(); if ($u === '') return ['', ''];
    if (!$force && isset($mem[$u])) return [$mem[$u], $u];
    $raw = json_decode((string)q("select v from settings where k='mailing_logo'")->fetchColumn(), true);
    if (!$force && $raw && ($raw['u'] ?? '') === $u && ($raw['p'] ?? 0) === 2 && time() - (int)($raw['t'] ?? 0) < 86400) return [$mem[$u] = (string)base64_decode((string)($raw['b'] ?? '')), $u];
    $bytes = ''; $base = rtrim(BASE_URL, '/') . '/'; $rel = strpos($u, $base) === 0 ? strtok(substr($u, strlen($base)), '?') : '';
    if ($rel !== '' && strpos($rel, '..') === false && is_file(__DIR__ . '/' . $rel)) $bytes = (string)file_get_contents(__DIR__ . '/' . $rel);
    elseif (preg_match('#^https?://#i', $u)) {
        $cu = curl_init($u); curl_setopt_array($cu, [CURLOPT_RETURNTRANSFER => 1, CURLOPT_TIMEOUT => 8, CURLOPT_FOLLOWLOCATION => 1, CURLOPT_MAXREDIRS => 3, CURLOPT_PROTOCOLS => CURLPROTO_HTTP | CURLPROTO_HTTPS]);
        $bytes = (string)curl_exec($cu); if (curl_getinfo($cu, CURLINFO_HTTP_CODE) !== 200) $bytes = ''; curl_close($cu);
    }
    $bi = $bytes !== '' && strlen($bytes) <= 2000000 ? @getimagesizefromstring($bytes) : false;
    if (!$bi || !in_array($bi['mime'] ?? '', ['image/png', 'image/jpeg', 'image/gif', 'image/webp'], true)) $bytes = '';
    if ($bytes !== '') $bytes = mailingLogoMaak($bytes);
    q("insert or replace into settings values('mailing_logo',?)", [json_encode(['u' => $u, 'p' => 2, 't' => time(), 'b' => base64_encode($bytes)])]);
    return [$mem[$u] = $bytes, $u];
}
function mailingJaar() { return (int)date('Y') + ((int)date('n') >= 11 ? 1 : 0); } // in november/december: het komende jaar
function mailingDef() {
    $t = tplMail('mail/mailing-review', ['jaar' => '{{jaar}}', 'bedrijf_tekst' => '{{bedrijf_tekst}}']); // onderwerpregel uit het sjabloon, plaatshouders blijven staan
    $f = __DIR__ . '/templates/mail/mailing-review-bericht.txt';
    return ['onderwerp' => $t[0], 'bericht' => is_file($f) ? trim(file_get_contents($f)) : '', 'reviewlink' => '', 'perUur' => 50, 'logo' => 1, 'logoUrl' => '', 'afzender' => ''];
}
function mailingCfg() {
    $c = json_decode((string)q("select v from settings where k='mailing'")->fetchColumn(), true) ?: []; $d = mailingDef();
    foreach ($d as $k => $v) if (!isset($c[$k]) || (is_string($v) && $k !== 'reviewlink' && trim((string)$c[$k]) === '')) $c[$k] = $v;
    $c['perUur'] = max(1, min(500, (int)$c['perUur'])); return $c;
}
function mailingUnsub($email) { return rtrim(BASE_URL, '/') . '/api/mailing/afmelden?e=' . rtrim(strtr(base64_encode($email), '+/', '-_'), '=') . '&h=' . substr(hash_hmac('sha256', 'afmelden.' . $email, authSecret()), 0, 24); }
function mailingRender($c, $naam, $email, $preview = false) { // [onderwerp, html, ingesloten afbeeldingen]; in het voorbeeld staat het logo als data-adres in de pagina, in de mail als bijlage (cid)
    $lg = !empty($c['logo']) ? mailingLogo()[0] : ''; $imgs = $lg !== '' && !$preview ? ['logo' => $lg] : [];
    if ($lg !== '') { $lgi = getimagesizefromstring($lg); $ls = min(1, 240 / max(1, $lgi[0]), 80 / max(1, $lgi[1])); $lgw = max(1, (int)round($lgi[0] * $ls)); $lgh = max(1, (int)round($lgi[1] * $ls)); } // weergavegrootte: past in 240x80 en wordt nooit opgerekt (de afbeelding zelf is tot 480x160, dus scherp op telefoons)
    $logoHtml = $lg === '' ? '' : '<p style="margin:0 0 18px"><img src="' . ($preview ? 'data:' . $lgi['mime'] . ';base64,' . base64_encode($lg) : 'cid:logo') . '" alt="' . h(COMPANY_NAME) . '" width="' . $lgw . '" height="' . $lgh . '" style="display:block;border:0"></p>';
    $link = h($c['reviewlink']); $knopA = tpl('mail/mailing-review-knop', ['reviewlink' => $link]);
    $naam = mailingAanspreek($naam);
    $v = ['{{naam}}' => h($naam), '{{bedrijf}}' => h(COMPANY_NAME), '{{jaar}}' => (string)mailingJaar(), '{{reviewlink}}' => '<a href="' . $link . '">' . $link . '</a>', '{{knop}}' => $knopA]; // {{knop}} en {{reviewlink}} mogen overal in het bericht staan
    $bericht = '';
    foreach (preg_split('/\R\s*\R/', trim((string)$c['bericht'])) as $p) if (trim($p) !== '') $bericht .= '<p>' . nl2br(strtr(h(trim($p)), $v)) . '</p>';
    $html = tplMail('mail/mailing-review', ['bericht' => $bericht, 'logo' => $logoHtml, 'knop' => strpos((string)$c['bericht'], '{{knop}}') !== false ? '' : '<p style="margin:22px 0">' . $knopA . '</p>', 'afmelden' => h(mailingUnsub($email)), 'jaar' => (string)mailingJaar()])[1]; // staat {{knop}} niet in het bericht, dan komt de knop automatisch eronder
    $onderwerp = strtr((string)$c['onderwerp'], ['{{naam}}' => $naam, '{{bedrijf_tekst}}' => COMPANY_NAME, '{{bedrijf}}' => COMPANY_NAME, '{{jaar}}' => (string)mailingJaar()]);
    return [$onderwerp, $html, $imgs];
}
function mailingCampaign() { return 'review-' . (int)(getS()['seasonStart'] ?? 0); } // een mailing per seizoen: niemand krijgt hem twee keer
function mailingOntvangers() { // e-mailadres => naam (van de laatste bestelling): betaalde en afgehaalde bestellingen van dit seizoen, elk adres een keer
    $st = (int)(getS()['seasonStart'] ?? 0); $res = [];
    foreach (q("select name,email from orders where created>=? and done=1 and status='paid' and trim(coalesce(email,''))<>'' order by id", [$st])->fetchAll(PDO::FETCH_ASSOC) as $r) {
        $e = strtolower(trim($r['email'])); if (!filter_var($e, FILTER_VALIDATE_EMAIL)) continue;
        $res[$e] = trim((string)$r['name']) !== '' ? trim($r['name']) : 'klant';
    }
    return $res;
}
function mailingStand() { // lijst met status per ontvanger en totalen
    $camp = mailingCampaign(); $sent = []; $opt = [];
    foreach (q("select email,ok,tries from mailing_sent where campaign=?", [$camp])->fetchAll(PDO::FETCH_ASSOC) as $r) $sent[$r['email']] = $r;
    foreach (q("select email from mailing_optout")->fetchAll(PDO::FETCH_COLUMN) as $e) $opt[$e] = 1;
    $list = []; $t = ['totaal' => 0, 'verstuurd' => 0, 'afgemeld' => 0, 'mislukt' => 0, 'onzeker' => 0, 'open' => 0];
    foreach (mailingOntvangers() as $e => $n) {
        $ok = isset($sent[$e]) ? (int)$sent[$e]['ok'] : -1; // -1 = nog niet geprobeerd, 2 = bezig of onderbroken (niet bekend of de mail weg is)
        $st = isset($opt[$e]) ? 'afgemeld' : ($ok === 1 ? 'verstuurd' : ($ok === 2 ? 'onzeker' : ($ok === 0 && (int)$sent[$e]['tries'] >= 2 ? 'mislukt' : 'open')));
        $t['totaal']++; $t[$st]++; $list[] = ['naam' => $n, 'email' => $e, 'status' => $st];
    }
    $t['lastHour'] = (int)q("select count(*) from mailing_sent where ok=1 and ts>=?", [time() - 3600])->fetchColumn();
    return ['totals' => $t, 'list' => $list];
}
if ($path === 'mailing/afmelden') { // publiek: link onderaan de mailing. Openen toont alleen een bevestiging (mailprogramma's openen links vooraf); pas een POST meldt af (ook "één klik afmelden" van het mailprogramma zelf)
    $e = strtolower(trim((string)base64_decode(strtr((string)($_GET['e'] ?? ''), '-_', '+/'))));
    $ok = filter_var($e, FILTER_VALIDATE_EMAIL) && hash_equals(substr(hash_hmac('sha256', 'afmelden.' . $e, authSecret()), 0, 24), (string)($_GET['h'] ?? ''));
    header('Content-Type: text/html; charset=utf-8'); header('Cache-Control: no-store');
    $kop = '<!doctype html><html lang="nl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Afmelden - ' . h(COMPANY_NAME) . '</title><link rel="stylesheet" href="' . h(rtrim(BASE_URL, '/')) . '/assets/css/admin.css"></head><body><h1>' . h(COMPANY_NAME) . '</h1>';
    if (!$ok) { http_response_code(400); echo $kop . '<p>Deze afmeldlink is niet geldig.</p></body></html>'; exit; }
    if ($m === 'POST') { q("insert or ignore into mailing_optout(email,ts) values(?,?)", [$e, time()]); echo $kop . '<p><b>U bent afgemeld.</b> U ontvangt geen mailings meer van ons.</p></body></html>'; exit; }
    echo $kop . '<p>Wilt u geen mail meer van ons ontvangen?</p><form method="post" action="' . h(rtrim(BASE_URL, '/')) . '/api/mailing/afmelden?e=' . h((string)$_GET['e']) . '&amp;h=' . h((string)$_GET['h']) . '"><button class="pri" type="submit">Ja, afmelden</button></form></body></html>'; exit;
}
if ($path === 'mailing-page') { pageGate(['admin']); header('Content-Type: text/html; charset=utf-8'); servePage('mailing.html'); exit; }
if ($path === 'admin/mailing' && $m === 'GET') { authAdmin(); $lg = mailingLogo(); out(['cfg' => mailingCfg(), 'def' => mailingDef(), 'stand' => mailingStand(), 'from' => MAIL_FROM, 'adres' => mailAddress(), 'logo' => ['url' => $lg[1], 'ok' => $lg[0] !== '']]); }
if ($path === 'admin/mailing' && $m === 'PUT') {
    authAdmin(); $c = mailingCfg(); $l = trim((string)($body['reviewlink'] ?? ''));
    if ($l !== '' && !preg_match('#^https://[^\s"<>]+$#i', $l)) { if (empty($body['auto'])) out(['err' => 'De reviewlink moet met https:// beginnen.'], 400); $l = (string)$c['reviewlink']; } // bij automatisch bewaren (tijdens het typen) wordt een half ingevulde link genegeerd
    $c['reviewlink'] = $l; $c['onderwerp'] = mb_substr(trim((string)($body['onderwerp'] ?? '')), 0, 150); $c['bericht'] = mb_substr(trim((string)($body['bericht'] ?? '')), 0, 3000); $c['perUur'] = (int)($body['perUur'] ?? 50); $c['logo'] = empty($body['logo']) ? 0 : 1; $c['afzender'] = mb_substr(trim(preg_replace('/\s+/u', ' ', preg_replace('/[\x00-\x1f<>"\\\\,;:]+/u', ' ', (string)($body['afzender'] ?? '')))), 0, 60); $lu = trim((string)($body['logoUrl'] ?? '')); $c['logoUrl'] = brandUrl($lu) !== '' ? mb_substr($lu, 0, 500) : '';
    q("insert or replace into settings values('mailing',?)", [json_encode($c)]); if (empty($body['auto'])) mailingLogo(true); /* met Opslaan wordt het logo opnieuw opgehaald */ out(['ok' => true, 'cfg' => mailingCfg()]);
}
if ($path === 'admin/mailing/preview' && $m === 'GET') {
    authAdmin(); $c = mailingCfg(); $r = mailingRender($c, 'Jan Jansen', 'voorbeeld@example.com', true);
    header('Content-Type: text/html; charset=utf-8'); header("Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; img-src https: data:; frame-ancestors 'self'; base-uri 'none'; form-action 'none'");
    echo '<!doctype html><html lang="nl"><head><meta charset="utf-8"><base target="_blank"></head><body style="margin:12px;background:#fff">' . $r[1] . '</body></html>'; exit;
}
if ($path === 'admin/mailing/test' && $m === 'POST') {
    authAdmin(); $to = trim((string)($body['to'] ?? '')); $c = mailingCfg();
    if (!filter_var($to, FILTER_VALIDATE_EMAIL)) out(['err' => 'Vul een geldig e-mailadres in voor de proefmail.'], 400);
    $r = mailingRender($c, 'Jan Jansen', $to);
    if (!sendMail($to, '[PROEF] ' . $r[0], $r[1], $r[2], '', $c['afzender'])) out(['err' => 'De proefmail kon niet verstuurd worden (mail() van de server gaf een fout).'], 500);
    audit('Mailing: proefmail verstuurd', $to); out(['ok' => true]);
}
if ($path === 'admin/mailing/opnieuw' && $m === 'POST') { // onzekere (onderbroken) en mislukte adressen weer klaarzetten; onzekere pas na 2 minuten, zodat een groep die nog bezig is niet wordt overschreven
    authAdmin(); $n = q("update mailing_sent set ok=0, tries=0 where campaign=? and ((ok=2 and ts<?) or (ok=0 and tries>=2))", [mailingCampaign(), time() - 120])->rowCount();
    audit('Mailing: opnieuw proberen', $n . ' adressen'); out(['ok' => true, 'n' => $n, 'stand' => mailingStand()]);
}
if ($path === 'admin/mailing/send' && $m === 'POST') { // verstuurt de volgende paar mails; de pagina roept dit herhaald aan tot alles klaar is (of het uurlimiet bereikt is)
    authAdmin(); $c = mailingCfg();
    if (!preg_match('#^https://[^\s"<>]+$#i', (string)$c['reviewlink'])) out(['err' => 'Vul eerst de link naar uw Google-review in (en sla op).'], 400);
    $camp = mailingCampaign(); $st = mailingStand(); $open = array_values(array_filter($st['list'], function ($x) { return $x['status'] === 'open'; }));
    if (!empty($body['start'])) audit('Mailing gestart', count($open) . ' ontvangers');
    ignore_user_abort(true); @set_time_limit(120); // de lopende groep maakt af, ook als de pagina dichtgaat
    $room = (int)$c['perUur'] - (int)$st['totals']['lastHour']; $wait = 0; $n = 0;
    if ($open && $room <= 0) $wait = max(30, (int)q("select min(ts) from mailing_sent where ok=1 and ts>=?", [time() - 3600])->fetchColumn() + 3600 - time());
    else foreach (array_slice($open, 0, min(5, max(0, $room))) as $x) {
        $r = mailingRender($c, $x['naam'], $x['email']); $un = mailingUnsub($x['email']);
        q("insert into mailing_sent(campaign,email,ts,ok,tries) values(?,?,?,2,1) on conflict(campaign,email) do update set ts=excluded.ts, ok=2, tries=tries+1", [$camp, $x['email'], time()]); // eerst noteren, dan versturen: stopt het script halverwege, dan weten we dat dit adres onzeker is en gaat er nooit een dubbele mail uit
        $ok = sendMail($x['email'], $r[0], $r[1], $r[2], "List-Unsubscribe: <" . $un . ">\r\nList-Unsubscribe-Post: List-Unsubscribe=One-Click\r\n", $c['afzender']);
        q("update mailing_sent set ts=?, ok=? where campaign=? and email=?", [time(), $ok ? 1 : 0, $camp, $x['email']]);
        $n++; usleep(200000);
    }
    out(['ok' => true, 'sent' => $n, 'wait' => $wait, 'stand' => mailingStand()]);
}
if ($path === 'admin-page') { pageGate(['admin', 'staff', 'readonly']); header('Content-Type: text/html; charset=utf-8'); servePage('admin.html'); exit; }
// ---- Factuur voor zakelijke bestellingen: eigen nummer (JJJJ-NNNN) zodra de factuur voor het eerst wordt opgevraagd ----
// Volgend factuurnummer (JJJJ-NNNN); alleen aanroepen binnen een lopende transactie
function invSeqNext() {
    $y = date('Y'); $seq = json_decode((string)q("select v from settings where k='invseq'")->fetchColumn(), true) ?: [];
    $seq[$y] = (int)($seq[$y] ?? max(0, (int)INVOICE_START - 1)) + 1;
    q("insert or replace into settings values('invseq',?)", [json_encode($seq)]);
    return INVOICE_PREFIX . $y . '-' . str_pad((string)$seq[$y], 4, '0', STR_PAD_LEFT);
}
function invoiceNo($r) {
    global $db;
    if (!empty($r['invno'])) return [$r['invno'], (int)$r['invdate']];
    $db->exec('begin immediate');
    $c = q("select invno,invdate from orders where id=?", [$r['id']])->fetch(PDO::FETCH_ASSOC);
    if (!empty($c['invno'])) { $db->exec('commit'); return [$c['invno'], (int)$c['invdate']]; }
    $no = invSeqNext(); $now = time();
    q("update orders set invno=?,invdate=? where id=?", [$no, $now, $r['id']]);
    $db->exec('commit');
    return [$no, $now];
}
// Zakelijke bestelling die bevestigd is (betaald of nog te betalen): direct een factuurnummer geven, zodat de nummering gelijk loopt met de bestellingen
function invEnsure($id) {
    $r = q("select * from orders where id=?", [$id])->fetch(PDO::FETCH_ASSOC);
    if ($r && !empty($r['biz']) && empty($r['invno']) && in_array($r['status'], ['paid', 'unpaid'], true)) invoiceNo($r);
}
// Momentopname van een factuur zoals die was (regels, bedragen, gegevens van de klant)
function invSnap($r) {
    $v = view($r);
    return ['lines' => $v['lines'], 'discount' => $v['discount'], 'adjust' => $v['adjust'], 'total' => $v['total'], 'vatRate' => $v['vatRate'], 'vat' => $v['vat'], 'excl' => $v['excl'], 'biz' => $v['biz'], 'date' => $r['date'], 'slot' => $r['slot'], 'orderId' => onr($r)];
}
// Nummers van facturen die al gecrediteerd zijn (een creditfactuur kan meerdere facturen tegelijk crediteren: ref = "nr1, nr2")
function custDocs($r) { // alle facturen en creditfacturen van deze bestelling voor de bestelpagina van de klant (oudste eerst, de actuele factuur laatst)
    $cr = invCredited($r['id']); $o = []; $seen = [];
    foreach (q("select no,kind,ref from invdocs where order_id=? order by id", [$r['id']])->fetchAll(PDO::FETCH_ASSOC) as $d) {
        $seen[$d['no']] = true;
        $o[] = ['no' => $d['no'], 'kind' => $d['kind'], 'credited' => $d['kind'] === 'invoice' && isset($cr[$d['no']]) ? 1 : 0, 'live' => 0];
    }
    if (!empty($r['invno']) && empty($seen[$r['invno']])) $o[] = ['no' => $r['invno'], 'kind' => 'invoice', 'credited' => isset($cr[$r['invno']]) ? 1 : 0, 'live' => 1];
    return empty($r['biz']) && !$o ? [] : $o;
}
function invCredited($id) {
    $set = [];
    foreach (q("select ref from invdocs where order_id=? and kind='credit'", [$id])->fetchAll(PDO::FETCH_COLUMN) as $ref) foreach (explode(', ', (string)$ref) as $n) $set[$n] = true;
    return $set;
}
// Is de wijziging een zuivere toevoeging (alleen extra producten; klantgegevens, prijzen en kortingen ongewijzigd)? Dan de momentopname van de aanvullende factuur, anders null
// Zakelijke bestelling met al een factuur en alleen extra producten erbij: de staffelkorting wordt berekend over de extra producten (de aanvullende factuur), niet opnieuw over alles.
// Geeft $o terug met het totaal en de staffelkorting van de bestelling zoals dat dan op factuur + aanvulling staat.
function bizSuppAdjust($cur, $o) {
    if (empty($cur['biz']) || empty($cur['invno']) || ($cur['status'] ?? '') === 'cancelled') return $o;
    $biz = is_string($o['biz']) ? json_decode($o['biz'], true) : $o['biz'];
    if (json_encode($biz ?: null) !== json_encode(json_decode((string)$cur['biz'], true) ?: null) || (int)$o['adjust'] !== (int)($cur['adjust'] ?? 0)) return $o;
    $agg = function ($lines) { $a = []; foreach ($lines ?: [] as $l) { $k = ($l['id'] ?? '') . '|' . (int)$l['price'] . '|' . (string)$l['name']; $a[$k] = ($a[$k] ?? 0) + (int)$l['qty']; } return $a; };
    $old = $agg(json_decode((string)$cur['items'], true)); $new = $agg($o['lines']); $dq = [];
    foreach ($old as $k => $n) if (($new[$k] ?? 0) < $n) return $o;
    foreach ($o['lines'] as $l) { $k = ($l['id'] ?? '') . '|' . (int)$l['price'] . '|' . (string)$l['name']; $x = $new[$k] - ($old[$k] ?? 0); if ($x > 0 && empty($dq[$k])) { $dq[$k] = 1; $id = $l['id'] ?? ''; $q2[$id] = ($q2[$id] ?? 0) + $x; } }
    if (empty($q2)) return $o;
    $p = price(getS(), $q2);
    $o['total'] = (int)$cur['total'] + (int)$p['total']; $o['discount'] = (int)$cur['discount'] + (int)$p['discount'];
    return $o;
}
function supplementOf($cur, $o) {
    if (empty($cur['biz']) || empty($cur['invno'])) return null;
    $biz = is_string($o['biz']) ? json_decode($o['biz'], true) : $o['biz'];
    if (json_encode($biz ?: null) !== json_encode(json_decode((string)$cur['biz'], true) ?: null)) return null;
    if ((int)$o['adjust'] !== (int)($cur['adjust'] ?? 0)) return null; // korting gewijzigd: creditfactuur en nieuwe factuur
    $agg = function ($lines) { $a = []; foreach ($lines ?: [] as $l) { $k = ($l['id'] ?? '') . '|' . (int)$l['price'] . '|' . (string)$l['name']; if (!isset($a[$k])) $a[$k] = ['l' => $l, 'q' => 0]; $a[$k]['q'] += (int)$l['qty']; } return $a; };
    $old = $agg(json_decode((string)$cur['items'], true)); $new = $agg($o['lines']);
    foreach ($old as $k => $x) if (!isset($new[$k]) || $new[$k]['q'] < $x['q']) return null;
    $delta = []; $dq = [];
    foreach ($new as $k => $x) { $n = $x['q'] - (isset($old[$k]) ? $old[$k]['q'] : 0); if ($n > 0) { $l = $x['l']; $l['qty'] = $n; $delta[] = $l; $dq[$l['id'] ?? ''] = ($dq[$l['id'] ?? ''] ?? 0) + $n; } }
    $p = price(getS(), $dq); $t = (int)$p['total']; // staffelkorting alleen over de extra producten
    if (!$delta || (int)$o['total'] - (int)$cur['total'] !== $t || (int)$o['discount'] - (int)$cur['discount'] !== (int)$p['discount']) return null;
    $rate = ($cur['vat'] === null || $cur['vat'] === '') ? (int)VAT_RATE : (int)$cur['vat']; $v = vatOf($t, $rate);
    return ['lines' => $delta, 'discount' => (int)$p['discount'], 'adjust' => 0, 'total' => $t, 'vatRate' => $rate, 'vat' => $v, 'excl' => $t - $v, 'biz' => $biz, 'date' => $o['date'], 'slot' => $o['slot'], 'orderId' => onr($cur), 'sup' => true, 'ref' => (string)$cur['invno']];
}
// Extra producten op een aanvullende factuur met eigen nummer; de bestaande factuur wordt vastgelegd en blijft geldig (geen creditfactuur). Geeft het nieuwe nummer.
function invoiceSupplement($cur, $snap) {
    global $db;
    $db->exec('begin immediate');
    $c = q("select invno,invdate,invsup from orders where id=?", [$cur['id']])->fetch(PDO::FETCH_ASSOC);
    if (empty($c['invno'])) { $db->exec('commit'); return ''; }
    $prev = !empty($c['invsup']) ? (string)$c['invsup'] : json_encode(invSnap($cur)); // de actuele factuur zoals die was
    q("insert into invdocs(order_id,no,kind,ref,ts,data) values(?,?,?,?,?,?)", [$cur['id'], $c['invno'], 'invoice', '', (int)$c['invdate'], $prev]);
    $nn = invSeqNext(); $now = time(); $pv = json_decode($prev, true) ?: []; $snap['ref'] = !empty($pv['ref']) ? (string)$pv['ref'] : (string)$c['invno']; // de aanvulling verwijst naar de eerste factuur
    q("update orders set invno=?, invdate=?, invsup=? where id=?", [$nn, $now, json_encode($snap), $cur['id']]);
    $db->exec('commit');
    return $nn;
}
// Een al uitgegeven factuur laten vervallen: de oude factuur wordt vastgelegd en er komt een creditfactuur (eigen nummer). Geeft het nummer van de creditfactuur of null.
function invoiceVoid($r) {
    global $db;
    if (empty($r['invno']) || empty($r['biz'])) return null;
    $db->exec('begin immediate');
    $c = q("select invno,invdate,invsup from orders where id=?", [$r['id']])->fetch(PDO::FETCH_ASSOC);
    if (empty($c['invno'])) { $db->exec('commit'); return null; }
    $snap = json_encode(invSnap($r)); $cn = invSeqNext(); $now = time();
    $cred = invCredited($r['id']); $geldig = [];
    foreach (q("select no from invdocs where order_id=? and kind='invoice' order by id", [$r['id']])->fetchAll(PDO::FETCH_COLUMN) as $n) if (empty($cred[$n])) $geldig[] = $n; // eerdere facturen die nog gelden (bij aanvullende facturen)
    q("insert into invdocs(order_id,no,kind,ref,ts,data) values(?,?,?,?,?,?)", [$r['id'], $c['invno'], 'invoice', '', (int)$c['invdate'], !empty($c['invsup']) ? (string)$c['invsup'] : $snap]);
    $geldig[] = $c['invno'];
    q("insert into invdocs(order_id,no,kind,ref,ts,data) values(?,?,?,?,?,?)", [$r['id'], $cn, 'credit', implode(', ', $geldig), $now, $snap]); // een creditfactuur voor het hele bedrag van alle geldige facturen
    q("update orders set invno=null, invdate=null, invsup=null where id=?", [$r['id']]);
    $db->exec('commit');
    return $cn;
}
function voidInvoiceOf($id) { $r = q("select * from orders where id=?", [$id])->fetch(PDO::FETCH_ASSOC); return $r ? invoiceVoid($r) : null; }
function invoicePage($token) {
    header('Content-Type: text/html; charset=utf-8'); header('Cache-Control: no-store'); header('X-Robots-Tag: noindex');
    header("Content-Security-Policy: default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data: https:; frame-ancestors 'self'; form-action 'none'; base-uri 'none'; object-src 'none'"); // alleen deze afdrukbare pagina gebruikt een inline stijl en de knop Afdrukken
    $r = q("select * from orders where token=?", [(string)$token])->fetch(PDO::FETCH_ASSOC);
    $msg = function ($t) { echo '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><body style="font:16px Arial,sans-serif;max-width:560px;margin:40px auto;padding:0 16px"><p>' . $t . '</p>'; exit; };
    $docs = $r ? q("select * from invdocs where order_id=? order by id", [$r['id']])->fetchAll(PDO::FETCH_ASSOC) : [];
    if (!$r || (empty($r['biz']) && !$docs)) { http_response_code(404); $msg('Er is geen factuur bij deze bestelling.'); }
    if (!in_array($r['status'], ['paid', 'unpaid', 'cancelled'], true)) $msg('De factuur is beschikbaar zodra de bestelling is bevestigd.');
    // Welk document? Standaard de actuele factuur; met ?no=NUMMER een eerdere factuur of creditfactuur
    $want = (string)($_GET['no'] ?? ''); $D = null;
    if ($want !== '' && $want !== (string)$r['invno']) { foreach ($docs as $d) if ($d['no'] === $want) $D = $d; if (!$D) { http_response_code(404); $msg('Dit document is niet gevonden.'); } }
    elseif (empty($r['invno']) && $r['status'] === 'cancelled') { foreach (array_reverse($docs) as $d) if ($d['kind'] === 'credit') { $D = $d; break; } if (!$D) $msg('Deze bestelling is geannuleerd; er is geen factuur.'); }
    $v = view($r);
    if ($D) { $S = json_decode($D['data'], true); $kind = $D['kind']; $no = $D['no']; $ts = (int)$D['ts']; $live = false; }
    else { $S = !empty($r['invsup']) ? (json_decode((string)$r['invsup'], true) ?: invSnap($r)) : invSnap($r); [$no, $ts] = invoiceNo($r); $kind = 'invoice'; $live = true; }
    $cred = $kind === 'credit'; $z = $S['biz'] ?: ['company' => '', 'attn' => '', 'street' => '', 'zip' => '', 'city' => '', 'kvk' => '', 'btw' => '', 'ref' => ''];
    $m = function ($c) use ($cred) { return ($cred ? '-' : '') . eur($c); };
    $titel = $cred ? 'Creditfactuur' : (!empty($S['sup']) ? 'Aanvullende factuur' : 'Factuur');
    $regels = '';
    foreach ($S['lines'] as $l) $regels .= tpl('site/factuur-regel', ['aantal' => (int)$l['qty'], 'naam' => h($l['name']), 'prijs' => $m($l['price']), 'bedrag' => $m($l['qty'] * $l['price'])]);
    $kort = ''; $teken = $cred ? '+' : '−';
    if ($S['discount']) $kort .= tpl('site/factuur-korting', ['omschrijving' => 'Staffelkorting', 'bedrag' => eur($S['discount']), 'teken' => $teken]);
    if ($S['adjust']) $kort .= tpl('site/factuur-korting', ['omschrijving' => 'Korting', 'bedrag' => eur($S['adjust']), 'teken' => $teken]);
    $verk = '<b>' . h(COMPANY_NAME) . '</b>' . (COMPANY_ADDRESS !== '' ? '<br>' . implode('<br>', array_map('h', preg_split('/\s*(?:\R|,\s+)\s*/u', trim(COMPANY_ADDRESS), -1, PREG_SPLIT_NO_EMPTY))) : '') . (COMPANY_KVK ? '<br>KvK ' . h(COMPANY_KVK) : '') . (COMPANY_BTW ? '<br>BTW-nr ' . h(COMPANY_BTW) : '');
    $koper = '<b>' . h($z['company']) . '</b>' . ($z['attn'] !== '' ? '<br>t.a.v. ' . h($z['attn']) : '') . '<br>' . h($z['street']) . '<br>' . h($z['zip']) . ' ' . h($z['city'])
        . ($z['kvk'] !== '' ? '<br>KvK ' . h($z['kvk']) : '') . ($z['btw'] !== '' ? '<br>BTW-nr ' . h($z['btw']) : '');
    $dd = payDeadlineDate($r); $pp = payAtPick($r); $sred = false;
    if ($live) {
        if ($r['status'] === 'cancelled') { $stat = 'Deze bestelling is geannuleerd. Deze factuur is vervallen.'; $sred = true; }
        elseif ($r['status'] === 'paid') $stat = (int)$v['total'] === 0 ? 'Er is niets te betalen.' : 'Reeds voldaan. Dank u wel.';
        else $stat = 'Te betalen: ' . eur($v['due']) . ' ' . ($pp ? 'bij het afhalen' : 'contant of met pin bij de kraam' . (date('Y-m-d') <= $dd ? ', uiterlijk ' . nl($dd) : '')) . '.';
    } elseif ($cred) $stat = 'Creditfactuur bij ' . (strpos((string)$D['ref'], ',') !== false ? 'facturen ' : 'factuur ') . $D['ref'] . '. Hiermee vervalt die factuur.' . (!empty($r['invno']) ? ' De vervangende factuur is ' . $r['invno'] . '.' : '');
    else { $cn = ''; foreach ($docs as $dd2) if ($dd2['kind'] === 'credit' && in_array($no, explode(', ', (string)$dd2['ref']), true)) $cn = $dd2['no'];
        $stat = $cn !== '' ? 'Deze factuur is gecrediteerd met creditfactuur ' . $cn . '.' . (!empty($r['invno']) ? ' De vervangende factuur is ' . $r['invno'] . '.' : '') : 'Deze factuur blijft geldig. Voor extra producten is een aanvullende factuur gemaakt' . (!empty($r['invno']) ? ' (nu ' . $r['invno'] . ')' : '') . '.'; }
    $statHtml = $live && $r['status'] === 'unpaid' ? str_replace(eur($v['due']), '<b>' . eur($v['due']) . '</b>', h($stat)) . (MOLLIE_KEY !== '' && dueOf($r) > 0 ? '. Online betalen kan via <a href="' . h(BASE_URL . '/?o=' . $r['token']) . '">de bestelpagina</a>.' : '') : ($sred ? '<b style="color:#a8161b">' . h($stat) . '</b>' : (($live && $r['status'] === 'paid' && (int)$v['total'] !== 0) ? '<b>Reeds voldaan.</b> Dank u wel.' : h($stat)));
    if ($live && $r['status'] === 'unpaid') $statHtml = '<b>' . h('Te betalen: ' . eur($v['due'])) . '</b> ' . h($pp ? 'bij het afhalen' : 'contant of met pin bij de kraam' . (date('Y-m-d') <= $dd ? ', uiterlijk ' . nl($dd) : '')) . (MOLLIE_KEY !== '' && dueOf($r) > 0 ? '. Online betalen kan via <a href="' . h(BASE_URL . '/?o=' . $r['token']) . '">de bestelpagina</a>' : '') . '.';
    if ($live && !empty($S['sup'])) { $pre = 'Aanvulling op factuur ' . $S['ref'] . '. '; $stat = $pre . $stat; $statHtml = h($pre) . $statHtml; }
    // Overzicht van alle documenten bij deze bestelling (alleen op de webpagina)
    $base = rtrim(BASE_URL, '/') . '/api/invoice/' . $r['token']; $nav = '';
    if ($docs) {
        $nav = '<p class="np" style="font-size:13px">Documenten bij deze bestelling: ';
        $items = [];
        foreach ($docs as $d) $items[] = '<a href="' . h($base . '?html=1&no=' . urlencode($d['no'])) . '">' . ($d['kind'] === 'credit' ? 'Creditfactuur ' : 'Factuur ') . h($d['no']) . '</a>';
        if (!empty($r['invno'])) $items[] = '<a href="' . h($base . '?html=1') . '">Factuur ' . h($r['invno']) . ' (actueel)</a>';
        $nav .= implode(' &middot; ', $items) . '</p>';
    }
    // Standaard een echte PDF; met ?html=1 (of als de PDF-bibliotheek ontbreekt/faalt) de afdrukbare webpagina
    if (!isset($_GET['html']) && is_file(__DIR__ . '/lib/fpdf/fpdf.php') && is_file(__DIR__ . '/lib/factuur-pdf.php')) {
        try {
            require_once __DIR__ . '/lib/factuur-pdf.php';
            $png = null; if ($live && $r['status'] !== 'cancelled') { try { $png = qrPng(BASE_URL . '/?o=' . $r['token']); } catch (Throwable $e) {} }
            $adr = COMPANY_ADDRESS !== '' ? preg_split('/\s*(?:\R|,\s+)\s*/u', trim(COMPANY_ADDRESS), -1, PREG_SPLIT_NO_EMPTY) : [];
            $buyer = array_values(array_filter([$z['company'], $z['attn'] !== '' ? 't.a.v. ' . $z['attn'] : '', $z['street'], trim($z['zip'] . ' ' . $z['city']), $z['kvk'] !== '' ? 'KvK ' . $z['kvk'] : '', $z['btw'] !== '' ? 'BTW-nr ' . $z['btw'] : ''], 'strlen'));
            $seller = array_merge([COMPANY_NAME], $adr, COMPANY_KVK ? ['KvK ' . COMPANY_KVK] : [], COMPANY_BTW ? ['BTW-nr ' . COMPANY_BTW] : []);
            $disc = []; if ($S['discount']) $disc[] = ['Staffelkorting', eur($S['discount'])]; if ($S['adjust']) $disc[] = ['Korting', eur($S['adjust'])];
            $pdf = invoicePdf(['title' => $titel, 'discSign' => $cred ? '+' : '-', 'no' => $no, 'date' => date('d-m-Y', $ts), 'orderId' => $S['orderId'], 'pickup' => nl($S['date']) . ', ' . fslot($S['slot']), 'ref' => $z['ref'],
                'buyer' => $buyer, 'seller' => $seller, 'lines' => array_map(function ($l) use ($m) { return [(int)$l['qty'], $l['name'], $m($l['price']), $m($l['qty'] * $l['price'])]; }, $S['lines']),
                'disc' => $disc, 'excl' => $m($S['excl']), 'vatRate' => $S['vatRate'], 'vat' => $m($S['vat']), 'total' => $m($S['total']), 'status' => $stat, 'statusRed' => $sred,
                'qr' => $png, 'logo' => pdfLogo(), 'payUrl' => ($live && $r['status'] === 'unpaid' && MOLLIE_KEY !== '' && dueOf($r) > 0) ? BASE_URL . '/?o=' . $r['token'] : '']);
            header("Content-Security-Policy: frame-ancestors 'self'"); header('Content-Type: application/pdf'); $fn = trim(preg_replace('/[^A-Za-z0-9]+/', '-', str_replace('&', ' en ', (string)@iconv('UTF-8', 'ASCII//TRANSLIT//IGNORE', COMPANY_NAME))), '-'); // bijv. Arnolds-Fun-en-Foods
            header('Content-Disposition: inline; filename="' . $titel . '-' . ($fn !== '' ? $fn . '-' : '') . preg_replace('/[^A-Za-z0-9._-]/', '', $no) . '.pdf"'); header('Content-Length: ' . strlen($pdf));
            echo $pdf; exit;
        } catch (Throwable $e) { header('Content-Type: text/html; charset=utf-8'); header_remove('Content-Length'); } // val terug op de webpagina
    }
    $qrBlok = ''; // QR-code voor het afhalen (dezelfde code als op de bon), ingesloten in de pagina
    if ($live && $r['status'] !== 'cancelled') { try { $qrBlok = tpl('site/factuur-qr', ['qr' => 'data:image/png;base64,' . base64_encode(qrPng(BASE_URL . '/?o=' . $r['token'])), 'afhaaldag' => nl($r['date']), 'tijdblok' => h($r['slot']), 'kaartlink' => h(MAPS_URL), 'afhaaladres' => h(PICKUP_LOCATION)]); } catch (Throwable $e) {} }
    $logo = '';
    if (INVOICE_LOGO !== '') $logo = '<img src="' . h(INVOICE_LOGO) . '" alt="' . h(COMPANY_NAME) . '" style="max-height:80px;max-width:240px">';
    else // logo: zet logo.png (of .jpg, .jpeg, .webp, .svg) in dezelfde map als api.php
    foreach (['png', 'jpg', 'jpeg', 'webp', 'svg'] as $ext) if (is_file(__DIR__ . '/logo.' . $ext)) { $logo = '<img src="' . h(rtrim(BASE_URL, '/') . '/logo.' . $ext) . '?v=' . filemtime(__DIR__ . '/logo.' . $ext) . '" alt="' . h(COMPANY_NAME) . '" style="max-height:80px;max-width:240px">'; break; }
    echo tpl('site/factuur', ['favicons' => faviconTags(), 'titel' => $titel, 'docs' => $nav, 'factuurnummer' => h($no), 'factuurdatum' => date('d-m-Y', $ts), 'bestelnr' => $S['orderId'], 'afhaaldag' => nl($S['date']), 'tijdblok' => h(fslot($S['slot'])),
        'qr' => $qrBlok, 'logo' => $logo, 'verkoper' => $verk, 'koper' => $koper, 'referentie' => $z['ref'] !== '' ? 'Uw referentie: <b>' . h($z['ref']) . '</b><br>' : '',
        'regels' => $regels, 'kortingen' => $kort, 'excl' => $m($S['excl']), 'btw_percentage' => $S['vatRate'], 'btw' => $m($S['vat']), 'totaal' => $m($S['total']), 'betaalstatus' => $statHtml]);
    exit;
}
if (strpos($path, 'invoice/') === 0 && $m === 'GET') invoicePage(substr($path, 8));
if ($path === 'check' && $m === 'GET') { // eenmalige code voor de controle bij contant bestellen
    header('Cache-Control: no-store');
    $a = 'v1.' . time() . '.' . bin2hex(random_bytes(6));
    out(['t' => $a . '.' . substr(hash_hmac('sha256', $a, authSecret()), 0, 24), 'bits' => max(8, min(20, (int)ORDER_CHECK_BITS)), 'wait' => 5]);
}
if ($path === 'config') {
    $s = getS(); $u = []; $lim = [];
    foreach ($s['dates'] as $d) foreach ($s['slots'] as $t) { $u[$d][$t] = used($d, $t); $lim[$d][$t] = capOf($s, $d, $t); }
    $s['products'] = array_map(function ($p) { unset($p['slotmax'], $p['stock'], $p['gstock']); return $p; }, $s['products']); // limieten en voorraad zijn niet voor klanten bedoeld
    unset($s['kijkVooruit'], $s['wachtAltijd'], $s['snelMax'], $s['snelAan'], $s['kraamExtra'], $s['wachtbon'], $s['wachtbonPrinter'], $s['afhaalnrVooraf'], $s['sugarPer'], $s['sugarGroup'], $s['bonLogo'], $s['bonTip'], $s['bonGroet'], $s['bonFoot']); // poedersuiker en de bonprinterinstellingen zijn alleen intern
    out($s + ['footer' => footerInfo(), 'brand' => brandInfo(), 'maps' => MAPS_URL, 'pickup' => PICKUP_LOCATION, 'soldout' => soldOut(getS()), 'used' => $u, 'limits' => $lim, 'base' => BASE_URL, 'closed' => date('Y-m-d H:i') > $s['deadline'], 'mollie' => MOLLIE_KEY !== '', 'stopHtml' => !empty($s['seasonStopped']) ? tpl('site/seizoen-afgelopen', ['doorsturen' => STOP_URL === '' ? '' : tpl('site/seizoen-doorsturen', ['teller' => '<b id="cd">' . STOP_SECS . '</b>', 'website' => '<a href="' . h(STOP_URL) . '" style="color:#a8161b">' . h(preg_replace('#^https?://#', '', STOP_URL)) . '</a>'])]) : '', 'closedHtml' => tpl('site/gesloten'), 'stopUrl' => STOP_URL, 'stopSecs' => STOP_SECS]);
}
if ($path === 'quote' && $m === 'POST') {
    $r = price(getS(), $body['items'] ?? []); $adj = 0;
    if (!empty($body['token']) && ($qo = q("select * from orders where token=?", [(string)$body['token']])->fetch(PDO::FETCH_ASSOC))) { // bestaande zakelijke bestelling met factuur: staffel alleen over de extra producten
        $fo = bizSuppAdjust($qo, ['lines' => $r['lines'], 'biz' => $qo['biz'], 'adjust' => (int)($qo['adjust'] ?? 0), 'total' => max(0, $r['total'] - (int)($qo['adjust'] ?? 0)), 'discount' => $r['discount']]);
        out(['total' => $fo['total'] + (int)($qo['adjust'] ?? 0), 'discount' => $fo['discount'], 'adjust' => 0]);
    }
    if (!empty($body['link']) && ($lk = linkRow($body['link'])) && !linkOrder($lk['token'])) $adj = linkDiscAmt($lk['dtype'] ?? '', $lk['dval'] ?? 0, $r['total']);
    out(['total' => max(0, $r['total'] - $adj), 'discount' => $r['discount'], 'adjust' => $adj]);
}
if ($path === 'availability' && $m === 'POST') {
    // Welke tijdblokken zijn geblokkeerd door een productlimiet, gegeven wat de klant nu in zijn bestelling heeft. Geeft nooit aantallen terug.
    $s = getS(); $gl = groupLimits($s); $gm = groupMap($s); $mine = []; $blocked = [];
    foreach (price($s, $body['items'] ?? [])['lines'] as $l) { $g = $gm[$l['id']] ?? $l['id']; $mine[$g] = ($mine[$g] ?? 0) + (int)$l['qty']; }
    if ($gl) foreach ($s['dates'] as $d) foreach ($s['slots'] as $t) {
        $now = usedPieces($d, $t);
        foreach ($gl as $g => $mx) if (($now[$g] ?? 0) >= $mx || ($now[$g] ?? 0) + ($mine[$g] ?? 0) > $mx) { $blocked[$d][$t] = true; break; }
    }
    out(['blocked' => (object)$blocked]);
}
if (preg_match('#^link/([0-9a-f]{20})$#', $path, $x) && $m === 'GET') { // gegevens van een eenmalige link
    $lk = linkRow($x[1]);
    if (!$lk) out(['err' => 'Deze link is niet geldig.'], 404);
    if (linkOrder($lk['token'])) out(['err' => 'Deze link is al gebruikt.'], 410);
    [$std, $xd] = !empty($lk['choose']) ? linkDays($lk) : [[], []];
    $px = []; foreach ($xd as $d) $px[$d] = payDeadlineDate(['date' => $d, 'slot' => '']);
    $pb = !empty($lk['choose']) && !empty($lk['fonly']) && $xd ? $px[$xd[0]] : payDeadlineDate(['date' => $lk['date'], 'slot' => $lk['slot']]);
    out(['ok' => true, 'choose' => !empty($lk['choose']), 'caps' => !empty($lk['caps']), 'dates' => $std, 'xdates' => $xd, 'slots' => json_decode((string)($lk['cslots'] ?? ''), true) ?: [], 'free' => (!empty($lk['choose']) && $xd && !empty($lk['tfrom']) && !empty($lk['tto'])) ? ['from' => $lk['tfrom'], 'to' => $lk['tto'], 'fixed' => $lk['tfrom'] === $lk['tto']] : null, 'date' => $lk['date'], 'slot' => $lk['slot'], 'label' => $lk['label'], 'email' => (string)($lk['email'] ?? ''), 'disc' => linkDiscText($lk['dtype'] ?? '', $lk['dval'] ?? 0), 'message' => (string)($lk['message'] ?? ''), 'cashmode' => linkCash($lk), 'closing' => !empty($lk['closing']), 'closed' => linkClosed($lk), 'payBy' => $pb, 'payByX' => (object)$px]);
}
if ($path === 'order' && $m === 'POST') {
    if ((getS()['seasonStopped'] ?? false) && empty($body['link']) && (empty($body['override']) || !(getS()['allowOverride'] ?? true))) out(['err' => 'Het seizoen is afgelopen. Bestellen is niet meer mogelijk.'], 400);
    if ($e = orderCheck($body)) out(['err' => $e, 'retry' => strpos($e, 'controle is niet gelukt') !== false], 400); // onzichtbare controle: elke bestelling die een klant plaatst
    unset($body['website'], $body['proof']);
    unset($body['_link'], $body['_free'], $body['_ldt'], $body['_ldv'], $body['_caps'], $body['_fixed'], $body['_closing']); $lk = null;
    if (!empty($body['link'])) { // eenmalige link: datum/tijd liggen vast, geen limieten, beide betaalopties
        $lk = linkRow($body['link']);
        if (!$lk || linkOrder($lk['token'])) out(['err' => 'Deze link is niet meer geldig of al gebruikt.'], 400);
        $body['_link'] = 1; $body['_ldt'] = $lk['dtype'] ?? ''; $body['_ldv'] = (int)($lk['dval'] ?? 0); $body['_caps'] = !empty($lk['caps']) ? 1 : 0; $body['_closing'] = !empty($lk['closing']) ? 1 : 0; unset($body['custom_date'], $body['custom_time']);
        if (!empty($lk['choose'])) { // klant kiest zelf uit de toegestane dagen en tijdblokken (uit de instellingen), of een eigen tijd op een extra dag
            [$ad, $xd] = linkDays($lk); $as = json_decode((string)($lk['cslots'] ?? ''), true) ?: getS()['slots'];
            $dd = (string)($body['date'] ?? '');
            if (in_array($dd, json_decode((string)($lk['xdates'] ?? ''), true) ?: [], true) && !in_array($dd, $xd, true)) out(['err' => 'Bestellen voor deze dag is gesloten.'], 400);
            if (in_array($dd, $xd, true) && !empty($lk['tfrom']) && !empty($lk['tto'])) { // afwijkende dag buiten de ingestelde dagen: de vaste tijd van de link, of een eigen tijd binnen het door u ingestelde venster (op 5 minuten nauwkeurig); limieten per tijdblok gelden niet
                $ft = $lk['tfrom'] === $lk['tto'] ? $lk['tfrom'] : normTime(trim((string)($body['free'] ?? '')));
                if ($lk['tfrom'] !== $lk['tto'] && (!preg_match('/^\d{2}:\d{2}$/', (string)$ft) || $ft < $lk['tfrom'] || $ft > $lk['tto'] || (int)substr($ft, 3) % 5)) out(['err' => 'Kies een tijd tussen ' . $lk['tfrom'] . ' en ' . $lk['tto'] . ' uur (op 5 minuten nauwkeurig).'], 400);
                $body['slot'] = $ft; $body['custom_time'] = $ft; $body['custom_date'] = $dd; $body['_free'] = 1;
            } else {
                $body['slot'] = normSlot($body['slot'] ?? '');
                if (!in_array($dd, $ad, true) || !in_array($body['slot'], $as, true)) out(['err' => 'Kies een afhaaldag en tijdblok.'], 400);
            }
        } else { $body['_fixed'] = 1; $body['custom_date'] = $lk['date']; $body['custom_time'] = $lk['slot']; $body['date'] = $lk['date']; $body['slot'] = $lk['slot']; }
    }
    $claim = function ($id) use ($lk) { // dubbel versturen: alleen de eerste bestelling houdt de link
        if (!$lk) return true;
        q("update orders set link=? where id=?", [$lk['token'], $id]);
        if ((int)(linkOrder($lk['token'])['id'] ?? 0) === (int)$id) return true;
        q("update orders set status='cancelled' where id=?", [$id]); return false;
    };
    $free = false; // 100% korting via de link: niets te betalen, dus geen Mollie en geen contantkeuze nodig
    if ($lk) { $p0 = price(getS(), $body['items'] ?? []); if ($p0['lines'] && $p0['total'] - linkDiscAmt($lk['dtype'] ?? '', $lk['dval'] ?? 0, $p0['total']) < 1) { $free = true; $body['pay'] = 'cash'; } }
    // De klant kiest: online betalen (Mollie) of contant bij de kraam (status 'unpaid' = nog te betalen, uiterlijk voor de deadline)
    if (($body['pay'] ?? '') === 'cash') {
        if (!$lk && (empty($body['override']) || !(getS()['allowOverride'] ?? true)) && !(getS()['allowCash'] ?? true)) out(['err' => 'Contant betalen is bij een bestelling vooraf niet mogelijk. Kies online betalen.'], 400);
        if ($lk && !$free && linkCash($lk) === 'off') out(['err' => 'Bij deze link is alleen online betalen mogelijk.'], 400);
        $r = create($body, false, 'cash', 'unpaid', 'online');
        if (isset($r['err'])) out($r, 400);
        if (ORDER_BOT_CHECK) q("insert into lookups values(?,?)", ['c:' . ($_SERVER['REMOTE_ADDR'] ?? ''), time()]);
        if (!$claim($r['id'])) out(['err' => 'Deze link is al gebruikt.'], 400);
        if ($lk && !$free && linkCash($lk) === 'pickup') q("update orders set paypick=1 where id=?", [$r['id']]);
        if ($lk && (int)$r['total'] < 1) { q("update orders set status='paid', paid_at=coalesce(paid_at,?) where id=?", [time(), $r['id']]); invEnsure((int)$r['id']); } // 100% korting: niets te betalen
        receipt((int)$r['id']); // bevestiging met bon en betaaldeadline per mail
        if ($lk) ownerNote((int)$r['id']); // melding aan de eigenaar
        out(['ok' => true, 'token' => $r['token']]);
    }
    if (MOLLIE_KEY === '') out(['err' => 'Online bestellen is nu niet mogelijk. Kom gerust langs bij de kraam.'], 503);
    $r = create($body, false, 'mollie', 'pending', 'online');
    if (isset($r['err'])) out($r, 400);
    if (ORDER_BOT_CHECK) q("insert into lookups values(?,?)", ['c:' . ($_SERVER['REMOTE_ADDR'] ?? ''), time()]);
    if (!$claim($r['id'])) out(['err' => 'Deze link is al gebruikt.'], 400);
    if ($lk && (int)$r['total'] < 1) { q("update orders set status='paid', paid_at=coalesce(paid_at,?) where id=?", [time(), $r['id']]); invEnsure((int)$r['id']); receipt((int)$r['id']); ownerNote((int)$r['id']); out(['ok' => true, 'token' => $r['token']]); } // 100% korting: niets te betalen
    $p = mollie('payments', [
        'amount' => ['currency' => 'EUR', 'value' => number_format($r['total'] / 100, 2, '.', '')],
        'description' => 'Oliebollen bestelling #' . onr($r),
        'redirectUrl' => BASE_URL . '/?o=' . $r['token'], 'webhookUrl' => BASE_URL . '/api/webhook']);
    if (empty($p['_links']['checkout']['href'])) {
        q("update orders set status='expired' where id=?", [$r['id']]);
        out(['err' => 'Online betalen lukt nu niet, kies contant of probeer later.'], 502);
    }
    q("update orders set pay_id=? where id=?", [$p['id'], $r['id']]);
    out(['ok' => true, 'token' => $r['token'], 'checkoutUrl' => $p['_links']['checkout']['href']]);
}
if (preg_match('#^pay/([0-9a-f]{24})$#', $path, $x) && $m === 'POST') { // klant betaalt een nog openstaande bestelling alsnog online
    if (MOLLIE_KEY === '') out(['err' => 'Online betalen is nu niet mogelijk.'], 503);
    $r = q("select * from orders where token=?", [$x[1]])->fetch(PDO::FETCH_ASSOC);
    if (!$r || $r['status'] !== 'unpaid' || dueOf($r) < 1) out(['err' => 'Deze bestelling kan niet online betaald worden.'], 400);
    $url = startPayment($r);
    $url ? out(['ok' => true, 'checkoutUrl' => $url]) : out(['err' => 'Online betalen lukt nu niet. Probeer het later opnieuw of betaal bij de kraam.'], 502);
}
if ($path === 'lookup' && $m === 'POST') {
    // Antwoord is altijd hetzelfde, zodat niemand kan nagaan welke e-mailadressen een bestelling hebben. Max 3 mails per adres/uur.
    $email = strtolower(trim((string)($body['email'] ?? '')));
    if (!filter_var($email, FILTER_VALIDATE_EMAIL)) out(['err' => 'Vul een geldig e-mailadres in.'], 400);
    $ip = $_SERVER['REMOTE_ADDR'] ?? '';
    q("delete from lookups where ts<?", [time() - 3600]);
    $ne = (int)q("select count(*) from lookups where k=?", ['e:' . $email])->fetchColumn();
    $ni = (int)q("select count(*) from lookups where k=?", ['i:' . $ip])->fetchColumn();
    q("insert into lookups values(?,?)", ['e:' . $email, time()]);
    q("insert into lookups values(?,?)", ['i:' . $ip, time()]);
    if ($ne < 3 && $ni < 10) lookupMail($email);
    out(['ok' => true]);
}
if ($path === 'webhook' && $m === 'POST') {
    $row = preg_match('/^tr_\w+$/', $body['id'] ?? '') ? q("select * from orders where pay_id=? or top_id=?", [$body['id'], $body['id']])->fetch(PDO::FETCH_ASSOC) : null;
    if ($row) syncPay($row);
    http_response_code(200); exit;
}
// --- Klant wijzigt of annuleert zelf (tot de bestel-deadline) ---
function customerState($r) { // [mag wijzigen, mag annuleren, tot wanneer]
    $until = closingAt((string)$r['date'], (string)$r['slot']);
    $open = in_array($r['status'], ['paid', 'unpaid'], true) && empty($r['done']) && in_array($r['source'] ?? '', ['online', 'link', 'manual'], true) && date('Y-m-d H:i') <= $until; // gewone, eenmalige-link- en handmatige bestellingen; niet 'voorrang' (bestelling buiten de limieten om)
    $cancel = $open && (count(molPays($r)) > 0 || ($r['status'] === 'unpaid' && (int)($r['paid_amt'] ?? 0) === 0)); // alleen als er niets is betaald of online is betaald: wat aan de kraam (contant) is betaald kan niet online worden terugbetaald
    return [$open && !(getS()['seasonStopped'] ?? false), $cancel, $until];
}
function customerLimit($kind) { // zelfde soort rem als bij het opzoeken: niet te vaak per uur, per adres
    $ip = $_SERVER['REMOTE_ADDR'] ?? ''; q("delete from lookups where ts<?", [time() - 3600]);
    if ((int)q("select count(*) from lookups where k=?", [$kind . ':' . $ip])->fetchColumn() >= 30) out(['err' => 'Te veel pogingen. Probeer het later nog eens.'], 429);
    q("insert into lookups values(?,?)", [$kind . ':' . $ip, time()]);
}
function buitenVast($r) { // bestelling buiten de vooraf ingestelde afhaaldagen en -blokken of niet via het gewone formulier gemaakt: de eigenaar wil daar meer over weten
    $s = getS(); $src = (string)($r['source'] ?? '');
    $vast = in_array((string)$r['date'], $s['dates'], true) && in_array(normSlot($r['slot']), $s['slots'], true);
    if ($src === 'link') return 'besteld met een eenmalige link';
    if ($src === 'manual') return $vast ? 'met de hand ingevoerd in het beheer' : 'met de hand ingevoerd in het beheer, op een eigen dag of tijd';
    return $vast ? '' : 'afhaaldag of tijdblok buiten de vaste keuzes';
}
function ownerChange($id, $wat, $extra = '') { // meldt wijzigen of annuleren door de klant; uitgebreid als de bestelling buiten de vaste blokken valt, anders kort
    $r = q("select * from orders where id=?", [(int)$id])->fetch(PDO::FETCH_ASSOC); if (!$r) return;
    $herk = buitenVast($r); $nr = onr($r);
    if ($herk === '') { ownerSimple('Bestelling #' . $nr . ' ' . $wat . ' door klant', '<p>' . h($r['name']) . ' heeft bestelling #' . $nr . ' zelf ' . $wat . ' (afhalen ' . h($r['date']) . ', ' . h($r['slot']) . '; totaal ' . eur((int)$r['total']) . ').' . h($extra) . '</p>'); return; }
    $to = notifyMail(); if ($to === '') return;
    $label = (string)q("select label from links where token=?", [(string)($r['link'] ?? '')])->fetchColumn();
    $v = ownerNoteVars($r, $label);
    if ($r['status'] === 'cancelled') $v['betaling'] = 'Geannuleerd' . ($extra !== '' ? '. ' . h($extra) : '');
    $v['wat'] = $wat; $v['herkomst'] = h($herk); $v['extra'] = '';
    [$subject, $html] = tplMail('mail/melding-klantwijziging', $v);
    if ($html !== '') sendMail($to, $subject, $html);
}
function ownerSimple($subject, $html) { $to = notifyMail(); if ($to !== '') sendMail($to, $subject, $html . mailEnd()); }
function custEdit($token, $b) {
    global $ME;
    $r = q("select * from orders where token=?", [$token])->fetch(PDO::FETCH_ASSOC);
    if (!$r) out(['err' => 'Bestelling niet gevonden.'], 404);
    [$ed, , $until] = customerState($r);
    if (!$ed) out(['err' => 'Wijzigen is niet meer mogelijk. Neem contact met ons op.'], 400);
    customerLimit('w');
    $ME = ['klant', 'klant', 0];
    $items = []; foreach ((is_array($b['items'] ?? null) ? $b['items'] : []) as $id => $n) if ((int)$n > 0) $items[(string)$id] = (int)$n;
    $in = ['name' => $r['name'], 'phone' => $r['phone'], 'email' => $r['email'], 'date' => (string)($b['date'] ?? ''), 'slot' => normSlot($b['slot'] ?? ''), 'items' => $items,
        'biz' => json_decode((string)($r['biz'] ?? ''), true) ?: null, 'adjust' => (int)$r['adjust'], 'ext' => 'page', 'note' => (string)($b['note'] ?? $r['note'] ?? ''), 'perbag' => is_array($b['perbag'] ?? null) ? $b['perbag'] : (json_decode((string)($r['perbag'] ?? ''), true) ?: [])];
    $zelfde = $in['date'] === (string)$r['date'] && $in['slot'] === normSlot($r['slot']);
    if (!$zelfde) { // een andere dag of tijd kiezen: niet in het verleden (vandaag alleen blokken die nog niet begonnen zijn)
        $stm = preg_match('/(\d{1,2})[.:](\d{2})/', (string)$in['slot'], $mm) ? (int)$mm[1] * 60 + (int)$mm[2] : 0;
        if ((string)$in['date'] < date('Y-m-d') || ((string)$in['date'] === date('Y-m-d') && $stm <= (int)date('G') * 60 + (int)date('i'))) out(['err' => 'Kies een afhaaldag en tijdblok dat nog niet voorbij is.'], 400);
    }
    if ($zelfde) $in['_keep'] = 1; // dag en tijd van de bestelling zelf mogen blijven, ook als ze niet bij de vaste dagen en blokken horen (handmatig of via een link gekozen)
    $o = parseOrder($in, false); // controle van producten, datum, tijdblok en of bestellen nog kan
    if (isset($o['err'])) out(['err' => $o['err']], 400);
    $s = getS(); $same = $o['date'] === $r['date'] && $o['slot'] === $r['slot'];
    $old = []; foreach (json_decode((string)$r['items'], true) ?: [] as $l) $old[$l['id']] = ($old[$l['id']] ?? 0) + (int)$l['qty'];
    if (used($o['date'], $o['slot']) - ($same ? 1 : 0) >= capOf($s, $o['date'], $o['slot'])) out(['err' => 'Dit tijdblok is vol, kies een ander blok.'], 400);
    $gl = groupLimits($s); $now = usedPieces($o['date'], $o['slot']); $gm = groupMap($s); $mine = []; $delta = [];
    foreach ($o['lines'] as $l) { $g = $gm[$l['id']] ?? $l['id']; $mine[$g] = ($mine[$g] ?? 0) + (int)$l['qty']; $dq = (int)$l['qty'] - ($old[$l['id']] ?? 0); if ($dq > 0) { $l['qty'] = $dq; $delta[] = $l; } }
    if ($same) foreach ($old as $id => $n) { $g = $gm[$id] ?? $id; $now[$g] = max(0, ($now[$g] ?? 0) - $n); } // de eigen bestelling telt niet dubbel
    foreach ($mine as $g => $n) if (isset($gl[$g]) && ($now[$g] ?? 0) + $n > $gl[$g]) out(['err' => 'Dit tijdblok is niet beschikbaar voor deze bestelling. Kies een ander tijdblok.'], 400);
    if ($delta && ($se = stockError($s, $delta, false)) !== null) out(['err' => $se], 400);
    $o = bizSuppAdjust($r, $o); $new = (int)$o['total']; $st = $r['status'];
    $got = $st === 'paid' ? (($r['paid_amt'] ?? null) !== null ? (int)$r['paid_amt'] : (int)$r['total']) : (($st === 'unpaid' && ($r['paid_amt'] ?? null) !== null) ? (int)$r['paid_amt'] : null);
    $settle = '';
    if ($got !== null && $new !== (int)$r['total']) {
        $diff = $new - $got;
        if ($diff > 0) $settle = 'open'; // het verschil betaalt de klant nog (online of bij het afhalen)
        elseif ($diff < 0) { // minder: automatisch terug via Mollie
            $mi = mollieInfo($r);
            if (isset($mi['err']) || $mi['max'] < -$diff) out(['err' => 'Het bedrag van deze bestelling kan online niet lager worden gemaakt, omdat er niet online voor is betaald. Neem contact met ons op.'], 400);
            $settle = 'mollie';
        } else $settle = 'cash';
    }
    $pay = $in; $pay['settle'] = $settle; $pay['reinvoice'] = true; $pay['mailchange'] = true;
    $u = updateOrder((int)$r['id'], $pay, true);
    if (isset($u['err'])) out($u, 400);
    if (isset($u['need'])) out(['err' => 'Wijzigen is nu niet gelukt. Probeer het later nog eens.'], 409);
    if ($settle === 'open') { // verschil nog te betalen: bij een wijziging kort voor de deadline mag dat ook bij de kraam, eerder moet het online (of vóór de deadline bij de kraam)
        $uren = (int)($s['wijzigKraamUren'] ?? 24); $left = (strtotime((string)$until) - time()) / 3600;
        q("update orders set paypick=? where id=?", [($uren > 0 && $left <= $uren) || !empty($r['paypick']) ? 1 : 0, $r['id']]);
    }
    if (empty($u['mailed'])) receipt((int)$r['id'], true); // geen wijzigingsmail verstuurd: dan de bijgewerkte bevestiging met bon
    auditAs('klant', 'klant', 'Klant wijzigt bestelling', '#' . onr($r) . ' ' . $r['name']);
    ownerChange((int)$r['id'], 'gewijzigd');
    out(['ok' => true]);
}
function custCancel($token, $b = []) {
    global $ME;
    $r = q("select * from orders where token=?", [$token])->fetch(PDO::FETCH_ASSOC);
    if (!$r) out(['err' => 'Bestelling niet gevonden.'], 404);
    [, $ca] = customerState($r);
    if (!$ca) out(['err' => 'Annuleren is niet meer mogelijk. Neem contact met ons op.'], 400);
    $reden = trim(preg_replace('/\s+/', ' ', mb_substr((string)($b['reason'] ?? ''), 0, 200)));
    if (mb_strlen($reden) < 2) out(['err' => 'Vul kort in waarom u de bestelling annuleert.'], 400);
    customerLimit('w');
    $ME = ['klant', 'klant', 0]; $refund = 0;
    if (molPays($r)) {
        $mi = mollieInfo($r);
        if (isset($mi['err'])) out(['err' => 'Annuleren lukt nu niet (geen verbinding met de betaaldienst). Probeer het zo nog eens.'], 502);
        if ($mi['max'] > 0) { $rf = mollieRefundDo($r, $mi['max'], 'geannuleerd door klant'); if (isset($rf['err'])) out(['err' => 'Terugbetalen lukt nu niet, de bestelling is niet geannuleerd. Probeer het later nog eens of neem contact met ons op.'], 502); $refund = $mi['max']; }
    }
    q("update orders set status='cancelled', paid_amt=null, cancel_reason=? where id=?", ['Geannuleerd door klant: ' . $reden, $r['id']]);
    $cn = voidInvoiceOf((int)$r['id']);
    if (filter_var((string)$r['email'], FILTER_VALIDATE_EMAIL)) {
        $ib = rtrim(BASE_URL, '/') . '/api/invoice/' . $r['token'];
        sendMail($r['email'], 'Bestelling #' . onr($r) . ' geannuleerd', '<p>Beste ' . h($r['name']) . ',</p><p>Uw bestelling #' . onr($r) . ' is geannuleerd.</p>'
            . ($refund > 0 ? '<p>Wij hebben <b>' . eur($refund) . '</b> teruggestort. Het staat meestal binnen enkele werkdagen weer op de rekening waarmee u heeft betaald; dit hangt af van uw bank.</p>' : '')
            . ($cn ? '<p><a href="' . h($ib . '?no=' . urlencode($cn)) . '">Creditfactuur ' . h($cn) . '</a></p>' : '') . '<p>Heeft u vragen? Neem gerust contact met ons op.</p>' . mailEnd());
    }
    auditAs('klant', 'klant', 'Klant annuleert bestelling', '#' . onr($r) . ' ' . $r['name'] . ' (reden: ' . $reden . ')' . ($refund > 0 ? ' terugbetaald ' . eur($refund) : ''));
    ownerChange((int)$r['id'], 'geannuleerd', ($refund > 0 ? 'Terugbetaald: ' . eur($refund) . '. ' : '') . 'Reden: ' . $reden);
    out(['ok' => true, 'refunded' => $refund]);
}
if (preg_match('#^order/([0-9a-f]{24})/cancel$#', $path, $x) && $m === 'POST') custCancel($x[1], $body);
if (preg_match('#^order/([0-9a-f]{24})$#', $path, $x) && $m === 'PUT') custEdit($x[1], $body);
if ($path === 'emailcheck' && $m === 'POST') { // is met dit e-mailadres al besteld? Alleen een ja/nee; afgeremd per IP-adres
    $email = strtolower(trim((string)($body['email'] ?? '')));
    if (!filter_var($email, FILTER_VALIDATE_EMAIL)) out(['exists' => false]);
    customerLimit('m');
    out(['exists' => (int)q("select count(*) from orders where lower(email)=? and status in ('paid','unpaid') and created>=?", [$email, (int)(getS()['seasonStart'] ?? 0)])->fetchColumn() > 0]);
}
// Bestelling opvragen kan alleen met de geheime code (24 willekeurige tekens) uit de link/QR
if (preg_match('#^order/([0-9a-f]{24})$#', $path, $x)) {
    $r = q("select * from orders where token=?", [$x[1]])->fetch(PDO::FETCH_ASSOC);
    if (!$r) out(['state' => 'unknown'], 404);
    if (($r['pay_id'] || $r['top_id']) && in_array($r['status'], ['pending', 'unpaid'])) {
        [$res, $retry] = syncPay($r) + [1 => null];
        if ($res === 'paid') { $r['status'] = 'paid'; $r['paid_at'] = q('select paid_at from orders where id=?', [$r['id']])->fetchColumn(); }
        elseif ($r['status'] === 'pending') out(['state' => $res, 'retryUrl' => $retry]); // bij 'unpaid' blijft de bestelling gewoon open staan
    }
    if ($r['status'] === 'paid' || $r['status'] === 'unpaid')
        out(['state' => $r['status'], 'order' => view($r), 'company' => company(), 'deadline' => payDeadlineDate($r), 'payAtPickup' => payAtPick($r),
            'canPay' => $r['status'] === 'unpaid' && MOLLIE_KEY !== '' && dueOf($r) > 0, 'afhaalnr' => afhaalnrVooraf() ? 1 : 0, 'afhaalinfo' => afhaalInfoOn($r) ? 1 : 0, 'canEdit' => customerState($r)[0], 'canCancel' => customerState($r)[1], 'editUntil' => customerState($r)[2],
            'docs' => custDocs($r), 'done' => !empty($r['done']), 'doneAt' => (int)($r['done_at'] ?? 0), 'paidAt' => (int)($r['paid_at'] ?? 0)]);
    out(['state' => $r['status'] === 'cancelled' ? 'cancelled' : 'failed']);
}

function bonTekst($k, $max) { return mb_substr(trim(str_replace("\r", '', (string)(getS()[$k] ?? ''))), 0, $max); }
function bonTeksten() { return ['tip' => bonTekst('bonTip', 1500), 'groet' => bonTekst('bonGroet', 300), 'foot' => bonTekst('bonFoot', 300)]; } // gezamenlijke teksten voor alle bonprinters (leeg = de eigen tekst van de printersoftware)
function bonLogoUrl() { // logo voor de sticker (moet PNG, JPG of WebP zijn, een SVG kan niet geprint worden): LOGO_URL, anders INVOICE_LOGO, anders logo.png/jpg in de map van api.php (hetzelfde bestand als voor de factuur)
    foreach ([brandUrl(bonTekst('bonLogo', 500)), brandUrl(LOGO_URL), brandUrl(INVOICE_LOGO)] as $u) if ($u !== '' && !preg_match('/\.svg(\?|$)/i', $u)) return $u; // eerst het logo-adres uit het beheer
    foreach (['png', 'jpg', 'jpeg', 'webp'] as $ext) if (is_file(__DIR__ . '/logo.' . $ext)) return rtrim(BASE_URL, '/') . '/logo.' . $ext . '?v=' . filemtime(__DIR__ . '/logo.' . $ext);
    return '';
}
function printOn() { return strlen(PRINT_KEY) >= 16; }
function printerNaam($x) { return mb_substr(trim((string)preg_replace('/[^\p{L}\p{N} ._-]/u', '', (string)$x)), 0, 30); } // naam van een bonprinter: letters, cijfers, spatie . _ -
function bonLayouts() { // de bon- en labelontwerpen uit templates/bon/bon-*.svg: [hash, [naam => ['svg' => ...]]]. Ontbrekend of ongeldig = die printer gebruikt het ingebouwde ontwerp.
    $uit = []; $h = '';
    foreach (['kraam' => 'bon-kraam', 'sticker' => 'bon-sticker', 'label' => 'bon-label'] as $naam => $f) {
        $svg = @file_get_contents(__DIR__ . '/templates/bon/' . $f . '.svg');
        if ($svg !== false && strlen($svg) < 3000000 && stripos($svg, '<svg') !== false) { $uit[$naam] = ['svg' => $svg]; $h .= $naam . md5($svg); }
    }
    return [$h === '' ? 'standaard' : substr(md5($h), 0, 12), $uit];
}
if ($path === 'bon/info' && $m === 'GET') { // bedrijfsnaam, logo en teksten (beheer) zonder bonnen op te halen: voor --preview en --test-print van de Pi-software
    header('Cache-Control: no-store');
    $given = (string)($_SERVER['HTTP_X_PRINT_KEY'] ?? ($_GET['key'] ?? ''));
    if (!printOn() || !hash_equals(PRINT_KEY, $given)) { usleep(400000); out(['err' => 'Geen toegang: controleer de sleutel.'], 403); }
    out(['brand' => COMPANY_NAME, 'logo' => bonLogoUrl()] + bonTeksten());
}
if ($path === 'bon/layout' && $m === 'GET') { // de printer vergelijkt de hash uit bon/next met wat hij heeft en haalt dit alleen op als die anders is
    header('Cache-Control: no-store');
    $given = (string)($_SERVER['HTTP_X_PRINT_KEY'] ?? ($_GET['key'] ?? ''));
    if (!printOn() || !hash_equals(PRINT_KEY, $given)) { usleep(400000); out(['err' => 'Geen toegang: controleer de sleutel.'], 403); }
    list($lh, $sj) = bonLayouts();
    out(['hash' => $lh, 'sjablonen' => (object)$sj]);
}
if (($path === 'bon/next' && $m === 'GET') || ($path === 'bon/done' && $m === 'POST')) { // bonnenprinter (Raspberry Pi) haalt zelf op: de Pi belt uit, de server hoeft de Pi nooit te bereiken
    header('Cache-Control: no-store');
    $given = (string)($_SERVER['HTTP_X_PRINT_KEY'] ?? ($_GET['key'] ?? ''));
    if (!printOn() || !hash_equals(PRINT_KEY, $given)) { usleep(400000); out(['err' => printOn() ? 'Geen toegang: controleer de sleutel.' : 'Bonnen staan uit. Zet PRINT_KEY (minimaal 16 tekens) in config.php.'], 403); }
    if ($path === 'bon/done' && (int)($body['id'] ?? 0) < 0) { q("update wacht_print set done_req=? where oid=? and done_req<?", [(int)($body['req'] ?? 1), -(int)$body['id'], (int)($body['req'] ?? 1)]); out(['ok' => true]); }
    if ($path === 'bon/done') { q("update walkin_print set done_req=? where wid=? and done_req<?", [(int)($body['req'] ?? 1), (int)($body['id'] ?? 0), (int)($body['req'] ?? 1)]); out(['ok' => true]); }
    $lp = (int)q("select v from settings where k='printpoll'")->fetchColumn(); // levensteken van de printer, voor de melding op /kraam
    if (time() - $lp >= 10) q("insert or replace into settings(k,v) values('printpoll',?)", [(string)time()]);
    $perr = mb_substr(trim((string)($_GET['err'] ?? '')), 0, 80); $pn = printerNaam($_GET['printer'] ?? '');
    q("insert or replace into settings(k,v) values('printerr',?)", [$perr]);
    if ($pn !== '') q("insert or replace into bon_printers(name,seen,err) values(?,?,?)", [$pn, time(), $perr]); // deze printer is er en hoort in de keuze op /kraam
    $jobs = [];
    foreach (q("select w.*,p.req,p.printer as pr from walkin_print p join walkin w on w.id=p.wid where p.req>p.done_req and w.day=? and w.status in ('open','ready','done') and (p.printer=? or p.printer='') order by w.id limit 5", [date('Y-m-d'), $pn])->fetchAll(PDO::FETCH_ASSOC) as $r) {
        if ($r['pr'] === '' && $pn !== '') { // 'automatisch': de eerste printer die ophaalt krijgt de bon, zodat hij nooit dubbel komt
            $cl = $db->prepare("update walkin_print set printer=? where wid=? and printer=''"); $cl->execute([$pn, (int)$r['id']]);
            if ($cl->rowCount() < 1) continue;
        }
        $jobs[] = ['id' => (int)$r['id'], 'req' => (int)$r['req'], 'nr' => walkNr($r), 'paid' => (int)$r['paid'], 'created' => (int)$r['created'], 'items' => array_map(function ($l) { return ['name' => $l['name'], 'qty' => (int)$l['qty']]; }, json_decode((string)$r['items'], true) ?: [])];
    }
    foreach (q("select o.id,o.snr,o.items,o.status,p.req,p.ts,p.printer as pr from wacht_print p join orders o on o.id=p.oid where p.req>p.done_req and p.ts>? and o.done=0 and o.packed_at is null and o.status in ('paid','unpaid') and (p.printer=? or p.printer='') order by p.ts limit 5", [time() - 7200, $pn])->fetchAll(PDO::FETCH_ASSOC) as $r) { // volgnummerbon: kind 'wacht' (alleen de bon, geen sticker)
        if ($r['pr'] === '' && $pn !== '') { $cl = $db->prepare("update wacht_print set printer=? where oid=? and printer=''"); $cl->execute([$pn, (int)$r['id']]); if ($cl->rowCount() < 1) continue; }
        $jobs[] = ['id' => -(int)$r['id'], 'req' => (int)$r['req'], 'nr' => 'A' . onr($r), 'kind' => 'wacht', 'paid' => $r['status'] === 'paid' ? 1 : 0, 'created' => (int)$r['ts'], 'items' => array_map(function ($l) { return ['name' => (string)($l['name'] ?? ''), 'qty' => (int)($l['qty'] ?? 0)]; }, json_decode((string)$r['items'], true) ?: [])];
    }
    out(['now' => time(), 'tzoff' => (int)date('Z'), 'brand' => COMPANY_NAME, 'logo' => bonLogoUrl(), 'lh' => bonLayouts()[0], 'jobs' => $jobs] + bonTeksten());
}
function sortSlot($t) { return preg_match('/(\d{1,2})[:.](\d{2})/', (string)$t, $m) ? sprintf('%02d:%02d', $m[1], $m[2]) : (string)$t; }
// Overzakken van een bestelling: dezelfde indeling als packOrder() in private/js/admin.js (CSV-export). Geeft per overzak een lijst [naam => aantal].
function bagOfProduct($p) {
    if (array_key_exists('bag', $p)) return [(string)$p['bag'], (int)($p['bagcap'] ?? 0)];
    $n = mb_strtolower((string)($p['name'] ?? ''));
    if (preg_match('/oliebol|krentenbol|rozijnenbol|krenten/', $n)) return ['bollen', 12];
    if (preg_match('/appelbeignet/', $n)) return ['appel', 5];
    if (preg_match('/wafel/', $n)) return ['wafel', 5];
    return ['', 0];
}
function packOrderBags($items, $perbag, $products, $overbag) {
    $byId = []; foreach ($products as $p) $byId[(string)($p['id'] ?? '')] = $p;
    $groups = [];
    foreach ($items as $i) {
        $id = (string)($i['id'] ?? '');
        $p = $byId[$id] ?? ['id' => $id, 'name' => $i['name']];
        [$bag0, $cap0] = bagOfProduct($p);
        $pbn = (int)(is_array($perbag) ? ($perbag[$id] ?? 0) : 0);
        $bag = $pbn > 0 ? '' : $bag0; $cap = $pbn > 0 ? ($cap0 > 0 ? min($pbn, $cap0) : $pbn) : $cap0;
        $key = $bag !== '' ? 'b:' . $bag : 'p:' . $id;
        if ($pbn > 0) {
            if (!isset($groups[$key])) $groups[$key] = ['cap' => $cap, 'w' => $cap0 > 0 ? min(1, $cap / $cap0) : 1, 'items' => []];
            $groups[$key]['items'][] = ['name' => (string)$i['name'], 'qty' => (int)$i['qty']];
            continue;
        }
        if (!isset($groups[$key])) $groups[$key] = ['cap' => INF, 'w' => 1, 'items' => []];
        if ($bag !== '' && $cap > 0 && $groups[$key]['cap'] === INF) $groups[$key]['cap'] = $cap;
        $groups[$key]['items'][] = ['name' => (string)$i['name'], 'qty' => (int)$i['qty']];
    }
    $bags = [];
    foreach ($groups as $g) {
        $cur = []; $room = $g['cap'];
        foreach ($g['items'] as $it) {
            $left = $it['qty'];
            while ($left > 0) {
                if ($room == 0) { $bags[] = ['it' => $cur, 'w' => $g['w']]; $cur = []; $room = $g['cap']; }
                $take = min($left, $room); $cur[] = ['name' => $it['name'], 'qty' => $take]; $left -= $take; $room -= $take;
            }
        }
        if ($cur) $bags[] = ['it' => $cur, 'w' => $g['w']];
    }
    $per = max(1, (float)$overbag ?: 3); $overs = []; $m = []; $load = 0;
    $flush = function () use (&$m, &$load, &$overs) { if ($m) { $o = []; foreach ($m as $k => $q) $o[] = ['name' => (string)$k, 'qty' => $q]; $overs[] = $o; } $m = []; $load = 0; };
    foreach ($bags as $b) {
        if ($load > 0 && $load + $b['w'] > $per + 1e-9) $flush();
        foreach ($b['it'] as $x) { $k = (string)$x['name']; $m[$k] = ($m[$k] ?? 0) + $x['qty']; }
        $load += $b['w'];
    }
    $flush();
    return $overs;
}
// Labels per overzak voor het Windows-programma (map windows-bonprinter/). Zelfde sleutel als de bonnenprinter (PRINT_KEY, header X-Print-Key).
// ?date=JJJJ-MM-DD: de bestellingen van die dag; ?id=N: een bestelling; ?q=tekst: zoeken (nummer, naam, bedrijf, telefoon). Zonder parameters: de eerstvolgende dag met bestellingen.
if ($path === 'labels' && $m === 'GET') {
    header('Cache-Control: no-store');
    $given = (string)($_SERVER['HTTP_X_PRINT_KEY'] ?? '');
    if (!printOn() || !hash_equals(PRINT_KEY, $given)) { usleep(400000); out(['err' => printOn() ? 'Geen toegang: controleer de sleutel.' : 'Zet PRINT_KEY (minimaal 16 tekens) in config.php.'], 403); }
    $s = getS();
    $cols = 'id,snr,created,name,date,slot,items,status,done,note,perbag,biz,token,zakcode,paypick'; $sst = (int)($s['seasonStart'] ?? 0); // 'id' in het antwoord is het bestelnummer (A65) zoals de klant het kent; het interne id blijft op de server
    $okRow = function ($r) { return ($r['date'] ?? '') !== '' && ($r['status'] === 'paid' || ($r['status'] === 'unpaid' && payAtPick($r))); };
    $dates = [];
    foreach (q("select $cols from orders where status in ('paid','unpaid') and done=0 and date<>'' order by date,slot,id")->fetchAll(PDO::FETCH_ASSOC) as $r) if ($okRow($r)) {
        $n = count(packOrderBags(json_decode((string)$r['items'], true) ?: [], json_decode((string)($r['perbag'] ?? ''), true) ?: [], $s['products'], $s['overbag'] ?? 3));
        $dates[$r['date']] = ['date' => $r['date'], 'orders' => ($dates[$r['date']]['orders'] ?? 0) + 1, 'labels' => ($dates[$r['date']]['labels'] ?? 0) + $n];
    }
    ksort($dates);
    if (isset($_GET['id'])) $rows = q("select $cols from orders where coalesce(snr,id)=cast(? as integer) and created>=? and status in ('paid','unpaid') and date<>''", [(int)$_GET['id'], $sst])->fetchAll(PDO::FETCH_ASSOC);
    elseif (isset($_GET['q'])) { // zoeken over alle dagen, ook al meegegeven: bestelnummer (17 of #17), naam, bedrijf, e-mail of telefoonnummer
        $qq = mb_strtolower(trim(preg_replace('/^[#aA](?=\d)/', '', trim((string)$_GET['q'])))); $dg = preg_replace('/\D/', '', $qq); $rows = [];
        if ($qq !== '') foreach (q("select $cols,phone from orders where status in ('paid','unpaid') and date<>'' order by date,id")->fetchAll(PDO::FETCH_ASSOC) as $r) {
            if (!$okRow($r)) continue;
            $biz = json_decode((string)($r['biz'] ?? ''), true) ?: [];
            $hit = ($dg !== '' && $dg === $qq && onr($r) === (int)$dg && (int)$r['created'] >= $sst)
                || mb_stripos((string)$r['name'], $qq) !== false || mb_stripos((string)($biz['company'] ?? ''), $qq) !== false
                || (strlen($dg) >= 4 && strpos(preg_replace('/\D/', '', (string)$r['phone']), $dg) !== false);
            if ($hit) $rows[] = $r;
        }
        usort($rows, function ($a, $b) { return strcmp($a['date'], $b['date']) ?: strcmp(sortSlot($a['slot']), sortSlot($b['slot'])) ?: $a['id'] <=> $b['id']; });
        $rows = array_slice($rows, 0, 40);
    } else {
        $want = (string)($_GET['date'] ?? '');
        if (!preg_match('/^\d{4}-\d{2}-\d{2}$/', $want)) { $want = ''; foreach ($dates as $d => $_) if ($d >= date('Y-m-d')) { $want = $d; break; } if ($want === '' && $dates) $want = array_key_first($dates); }
        $rows = $want === '' ? [] : array_values(array_filter(q("select $cols from orders where date=? and status in ('paid','unpaid') and done=0 order by slot,id", [$want])->fetchAll(PDO::FETCH_ASSOC), $okRow));
        usort($rows, function ($a, $b) { return strcmp(sortSlot($a['slot']), sortSlot($b['slot'])) ?: $a['id'] <=> $b['id']; });
    }
    $orders = [];
    foreach ($rows as $r) {
        $items = json_decode((string)$r['items'], true) ?: []; $pb = json_decode((string)($r['perbag'] ?? ''), true) ?: []; $biz = json_decode((string)($r['biz'] ?? ''), true) ?: null;
        $ov = packOrderBags($items, $pb, $s['products'], $s['overbag'] ?? 3); $n = count($ov); $labels = [];
        foreach ($ov as $k => $it) $labels[] = ['n' => $k + 1, 'of' => $n, 'items' => $it, 'qr' => zakUrl($r, $k + 1, $n)];
        $wishes = []; foreach ($items as $i) if (!empty($pb[$i['id'] ?? ''])) $wishes[] = $i['name'] . ': ' . (int)$pb[$i['id']] . ' per zakje';
        $orders[] = ['id' => onr($r), 'name' => ($biz && !empty($biz['company'])) ? $biz['company'] : (string)$r['name'], 'date' => $r['date'], 'slot' => (string)$r['slot'], 'paid' => $r['status'] === 'paid' ? 1 : 0, 'done' => (int)$r['done'],
            'note' => trim((string)($r['note'] ?? '')), 'wishes' => $wishes, 'labels' => $labels];
    }
    out(['now' => time(), 'tzoff' => (int)date('Z'), 'brand' => COMPANY_NAME, 'logo' => bonLogoUrl(), 'lh' => bonLayouts()[0], 'dates' => array_values($dates), 'date' => $want ?? '', 'orders' => $orders] + bonTeksten());
}
if (strpos($path, 'kraam/') === 0 && $m === 'POST') { // bestellingen aan de kraam: open (wordt gemaakt) > ready (klaar) > done (meegegeven). Los van online bestellingen, voorraad en administratie.
    authKraam();
    $today = date('Y-m-d');
    $ps = getSW();
    $row = function ($r) use ($ps) { $its = json_decode((string)$r['items'], true) ?: []; $qt = []; foreach ($its as $l) { $k = (string)($l['id'] ?? ''); if ($k === '') foreach ($ps['products'] as $pp) if ($pp['name'] === ($l['name'] ?? null)) $k = (string)$pp['id']; $qt[$k] = ($qt[$k] ?? 0) + (int)($l['qty'] ?? 0); }
        return ['total' => price($ps, $qt)['total'], 'id' => (int)$r['id'], 'nr' => (int)$r['nr'], 'n' => walkNr($r), 'snel' => ($r['kind'] ?? '') === 'S' ? 1 : 0, 'st' => $r['status'], 'paid' => (int)$r['paid'], 'created' => (int)$r['created'], 'ready_at' => (int)($r['ready_at'] ?? 0), 'done_at' => (int)($r['done_at'] ?? 0),
        'items' => array_map(function ($l) { return ['name' => $l['name'], 'qty' => (int)$l['qty']]; }, json_decode((string)$r['items'], true) ?: [])]; };
    if ($path === 'kraam/data') {
        $s = getSW();
        $lst = array_map($row, q("select * from walkin where day=? and status in ('open','ready') order by (kind='S') desc,created,id", [$today])->fetchAll(PDO::FETCH_ASSOC));
        $gd = []; // staffels per groep, voor het totaalbedrag op het scherm (zelfde regels als price())
        foreach ($s['products'] as $p) { $g = $p['group'] ?: $p['id']; foreach (($p['deals'] ?? []) as $d) if (!isset($gd[$g][(int)$d['qty']])) $gd[$g][(int)$d['qty']] = (int)$d['price']; }
        $ks = kraamStock(); $ko = kraamOut();
        $kx = array_values(array_filter(array_map('intval', (array)(getS()['kraamExtra'] ?? [])), function ($x) { return $x > 1 && $x < 100; })); // eigen extra aantalknoppen (instelling in het beheer), bij alle producten
        $prods = array_map(function ($p) use ($gd, $ks, $ko, $kx) { // snelknoppen: aantallen uit de staffels (bijv. 6 en 12), anders de zakgrootte
            $qs = array_values(array_unique(array_filter(array_map(function ($d) { return (int)($d['qty'] ?? 0); }, (array)($p['deals'] ?? [])), function ($x) { return $x > 1; })));
            if ((!$qs || !empty($p['walk'])) && (int)($p['bagcap'] ?? 0) > 1) $qs[] = (int)$p['bagcap']; // kraamproducten: staffel en zak samen
            $qs = array_values(array_unique($qs));
            sort($qs); $qs = array_slice($qs, 0, 3); foreach ($kx as $x) $qs[] = $x; $qs = array_values(array_unique($qs)); sort($qs); $g = $p['group'] ?: $p['id']; return ['id' => $p['id'], 'left' => isset($ks[$p['id']]) ? max(0, $ks[$p['id']]) : null, 'out' => in_array((string)$p['id'], $ko, true) ? 1 : 0, 'name' => $p['name'], 'quick' => array_slice($qs, 0, 7), 'price' => (int)$p['price'], 'g' => (string)$g, 'deals' => (object)($gd[$g] ?? [])]; }, $s['products']);
        $kp = (int)q("select v from settings where k='klantpoll'")->fetchColumn(); $kgap = time() - $kp; // klantscherm: alleen een melding als het vandaag nog in beeld was en nu al een tijd niets meer laat horen
        $koff = $kp > 0 && date('Y-m-d', $kp) === $today && $kgap > max(60, 2 * (int)klantCfg()['poll'] + 30);
        out(['klant_off' => $koff ? 1 : 0, 'klant_min' => $koff ? max(1, (int)floor($kgap / 60)) : 0, 'wacht' => wachtScherm(), 'now' => time(), 'tzoff' => (int)date('Z'), 'print' => printOn() ? 1 : 0, 'print_ok' => printOn() && time() - (int)q("select v from settings where k='printpoll'")->fetchColumn() < 60 ? 1 : 0, 'print_err' => printOn() ? (string)q("select v from settings where k='printerr'")->fetchColumn() : '', 'printers' => printOn() ? array_map(function ($p) { return ['name' => $p['name'], 'ok' => time() - (int)$p['seen'] < 60 ? 1 : 0, 'err' => (string)$p['err']]; }, q("select * from bon_printers where seen>? order by name", [time() - 3600])->fetchAll(PDO::FETCH_ASSOC)) : [], 'orders' => $lst, 'products' => $prods]);
    }
    if ($path === 'kraam/list') { // bonnen van vandaag terugkijken (ook afgehandelde), eventueel op bonnummer (12 of K12)
        $qq = strtoupper(trim((string)($body['q'] ?? ''))); $nr = (int)preg_replace('/\D/', '', $qq); $kd = $qq !== '' && $qq[0] === 'S' ? 'S' : ($qq !== '' && $qq[0] === 'K' ? 'K' : ''); // S12 zoekt alleen de snelle reeks, K12 alleen de gewone, 12 beide
        $rows = $nr > 0 ? q("select * from walkin where day=? and nr=? and (?='' or (case when kind='S' then 'S' else 'K' end)=?) order by id desc", [$today, $nr, $kd, $kd]) : q("select * from walkin where day=? order by id desc limit 150", [$today]);
        out(['orders' => array_map($row, $rows->fetchAll(PDO::FETCH_ASSOC)), 'now' => time(), 'tzoff' => (int)date('Z')]);
    }
    if ($path === 'kraam/out') { // tijdelijk niet beschikbaar aan/uit, voor alle kraamschermen
        $id = (string)($body['id'] ?? ''); $ok = false; foreach (getSW()['products'] as $p) if ((string)$p['id'] === $id) $ok = true;
        if (!$ok) out(['err' => 'Product niet gevonden.'], 404);
        $l = array_values(array_diff(kraamOut(), [$id])); if (!empty($body['out'])) $l[] = $id;
        q("insert or replace into settings values('kraamout',?)", [json_encode($l)]); out(['ok' => true]);
    }
    if ($path === 'kraam/add') {
        $pm = []; foreach (getSW()['products'] as $p) $pm[(string)$p['id']] = $p['name'];
        $its = [];
        foreach ((array)($body['items'] ?? []) as $x) {
            $id = (string)($x['id'] ?? ''); $qty = (int)($x['qty'] ?? 0);
            if (!isset($pm[$id]) || $qty < 1) continue;
            $its[$id] = ['id' => $id, 'name' => $pm[$id], 'qty' => min(999, ($its[$id]['qty'] ?? 0) + $qty)];
        }
        if (!$its) out(['err' => 'Kies minimaal een product.'], 400);
        $ko = kraamOut(); foreach ($its as $id => $l) if (in_array((string)$id, $ko, true)) out(['err' => $l['name'] . ' is tijdelijk niet beschikbaar.'], 400);
        $ks = kraamStock(); foreach ($its as $id => $l) if (isset($ks[$id]) && $l['qty'] > max(0, $ks[$id])) out(['err' => 'Van ' . $l['name'] . ' zijn nog maar ' . max(0, $ks[$id]) . ' stuks op voorraad.'], 400);
        kraamStockMove($its, -1);
        q("delete from walkin where day < ?", [date('Y-m-d', strtotime('-30 days'))]); // oude regels opruimen
        q("delete from walkin_print where wid not in (select id from walkin)");
        $sm = (getS()['snelAan'] ?? true) !== false ? (int)(getS()['snelMax'] ?? 5) : 0; $pcs = 0; foreach ($its as $l) $pcs += $l['qty']; $kind = ($sm > 0 && $pcs <= $sm) ? 'S' : ''; // kleine bestelling (maximaal snelMax stuks): eigen reeks S1, S2, ... en voorrang in de lijst
        q("insert into walkin(day,nr,items,paid,status,created,kind) select ?,coalesce(max(nr),0)+1,?,?,'open',?,? from walkin where day=? and kind=?", [$today, json_encode(array_values($its)), !empty($body['paid']) ? 1 : 0, time(), $kind, $today, $kind]); // nummer per dag, in een keer toegekend
        $r = q("select * from walkin where id=?", [(int)$db->lastInsertId()])->fetch(PDO::FETCH_ASSOC);
        if (printOn()) q("insert or replace into walkin_print(wid,req,done_req,printer) values(?,1,0,?)", [(int)$r['id'], printerNaam($body['printer'] ?? '')]); // bon in de wachtrij, voor de printer die op dit apparaat gekozen is ('' = automatisch)
        walkStatAdd($r);
        out(['ok' => true, 'order' => $row($r)]);
    }
    $r = isset($body['id']) ? q("select * from walkin where id=? and day=?", [(int)$body['id'], $today])->fetch(PDO::FETCH_ASSOC) : false;
    if (!$r) out(['err' => 'Bestelling niet gevonden (misschien van een andere dag).'], 404);
    $t = time();
    if ($path === 'kraam/ready') { if ($r['status'] === 'open') { q("update walkin set status='ready', ready_at=? where id=?", [$t, $r['id']]); walkStatTime($r, 'ready_at', $t); } }
    elseif ($path === 'kraam/done') { if (in_array($r['status'], ['open', 'ready'], true)) { q("update walkin set status='done', done_at=?, ready_at=coalesce(ready_at,?) where id=?", [$t, $t, $r['id']]); walkStatTime($r, 'done_at', $t); walkStatTime($r, 'ready_at', (int)($r['ready_at'] ?: $t)); } }
    elseif ($path === 'kraam/remove') { if (in_array($r['status'], ['open', 'ready'], true)) { q("update walkin set status='removed', done_at=? where id=?", [$t, $r['id']]); walkStatDel($r); kraamStockMove(json_decode((string)$r['items'], true), 1); } } // verwijderd = niet verkocht
    elseif ($path === 'kraam/restore') { if (in_array($r['status'], ['done', 'removed'], true)) { q("update walkin set status=?, done_at=null where id=?", [$r['ready_at'] ? 'ready' : 'open', $r['id']]); if ($r['status'] === 'removed') { walkStatAdd($r); kraamStockMove(json_decode((string)$r['items'], true), -1); } else walkStatTime($r, 'done_at', null); } }
    elseif ($path === 'kraam/back') { if ($r['status'] === 'ready') { q("update walkin set status='open', ready_at=null where id=?", [$r['id']]); walkStatTime($r, 'ready_at', null); } } // per ongeluk op Klaar getikt
    elseif ($path === 'kraam/print') { if (!printOn()) out(['err' => 'Bonnen staan uit (PRINT_KEY ontbreekt in config.php).'], 400); q("insert or ignore into walkin_print(wid,req,done_req) values(?,0,0)", [(int)$r['id']]); q("update walkin_print set req=req+1, printer=? where wid=?", [printerNaam($body['printer'] ?? ''), (int)$r['id']]); } // bon nog een keer
    elseif ($path === 'kraam/paid') q("update walkin set paid=? where id=?", [!empty($body['paid']) ? 1 : 0, $r['id']]);
    else out(['err' => 'Niet gevonden'], 404);
    out(['ok' => true, 'order' => $row(q("select * from walkin where id=?", [$r['id']])->fetch(PDO::FETCH_ASSOC))]);
}
if (strpos($path, 'prep/') === 0 && $m === 'POST') { // voorbereiden: overzicht per tijdblok en inpakken
    authPickup();
    if ($path === 'prep/data') {
        $s = getS();
        $rows = q("select id,snr,name,date,slot,items,status,done,packed_at,note,perbag,paypick from orders where status in ('paid','unpaid') order by date,slot,id")->fetchAll(PDO::FETCH_ASSOC);
        foreach ($rows as &$r) {
            $r['id'] = (int)$r['id']; $r['nr'] = onr($r); unset($r['snr']); $r['done'] = (int)$r['done']; $r['paypick'] = (int)payAtPick($r); $r['packed_at'] = (int)($r['packed_at'] ?? 0);
            $r['items'] = array_map(function ($l) { return ['id' => $l['id'] ?? null, 'name' => $l['name'], 'qty' => (int)$l['qty']]; }, json_decode($r['items'], true) ?: []);
            $r['note'] = (string)($r['note'] ?? ''); $r['perbag'] = json_decode((string)($r['perbag'] ?? ''), true) ?: new stdClass; $r['sugar'] = sugarFor($r['items'], $s);
        }
        out(['orders' => $rows, 'slots' => array_values($s['slots']), 'products' => array_map(function ($p) { return ['id' => $p['id'], 'name' => $p['name']]; }, $s['products'])]);
    }
    if ($path === 'prep/pack') { // ingepakt markeren: met token (QR) of id (knop); packed=false maakt ongedaan
        $tok = (string)($body['token'] ?? ''); $zk = (string)($body['zak'] ?? ''); // token: de bon van de klant; zak: de code op een overzak-label
        $r = preg_match('/^[0-9a-f]{24}$/', $tok) ? q("select id,snr,name,status,packed_at from orders where token=?", [$tok])->fetch(PDO::FETCH_ASSOC)
            : (preg_match('/^[0-9a-f]{24}$/', $zk) ? q("select id,snr,name,status,packed_at from orders where zakcode=?", [$zk])->fetch(PDO::FETCH_ASSOC)
            : (isset($body['id']) ? q("select id,snr,name,status,packed_at from orders where id=?", [(int)$body['id']])->fetch(PDO::FETCH_ASSOC) : false));
        if (!$r) out(['err' => 'Bestelling niet gevonden.'], 404);
        if (in_array($r['status'], ['cancelled', 'expired'], true)) out(['err' => 'Deze bestelling is geannuleerd of verlopen.'], 400);
        $was = (int)($r['packed_at'] ?? 0);
        $on = !array_key_exists('packed', $body) || !empty($body['packed']);
        if ($on && !$was) { $t = time(); q("update orders set packed_at=? where id=?", [$t, $r['id']]); }
        elseif (!$on) { $t = 0; q("update orders set packed_at=null where id=?", [$r['id']]); }
        else $t = $was;
        out(['ok' => true, 'id' => (int)$r['id'], 'nr' => onr($r), 'name' => $r['name'], 'packed_at' => $t, 'already' => $on && $was > 0, 'was' => $was]);
    }
    out(['err' => 'Niet gevonden'], 404);
}
if (strpos($path, 'pickup/') === 0 && $m === 'POST') {
    authPickup();
    if ($path === 'pickup/search') { // zoeken op naam, telefoonnummer of bestelnummer (alleen betaalde, openstaande en wachtende bestellingen)
        $qs = preg_replace('/^[#aA](?=\d)/', '', trim((string)($body['q'] ?? ''))); $res = []; // A65, #65 en 65 zoeken hetzelfde
        if (mb_strlen($qs) >= 2 || ctype_digit($qs)) { // ook een losse cijfer: bestelnummers beginnen elk seizoen weer bij 1
            $dg = ndigits($qs); $words = array_filter(preg_split('/\s+/', mb_strtolower(ltrim($qs, '#'))));
            $rows = q("select id,snr,created,name,phone,date,slot,status,done,token,biz from orders where status in ('paid','unpaid','pending') order by date,slot,id")->fetchAll(PDO::FETCH_ASSOC);
            foreach ($rows as $o) {
                $hit = (preg_match('/^#?\d+$/', $qs) && (string)onr($o) === ltrim($qs, '#') && (int)$o['created'] >= (int)(getS()['seasonStart'] ?? 0)) || (strlen($dg) >= 3 && strpos(ndigits($o['phone']), $dg) !== false);
                if (!$hit && $words) { $hit = true; $bc = (string)(json_decode((string)($o['biz'] ?? ''), true)['company'] ?? ''); foreach ($words as $w) if (mb_strpos(mb_strtolower($o['name'] . ' ' . $bc), $w) === false) $hit = false; }
                if ($hit) $res[] = ['token' => $o['token'], 'id' => (int)$o['id'], 'nr' => onr($o), 'name' => $o['name'], 'company' => (string)(json_decode((string)($o['biz'] ?? ''), true)['company'] ?? ''), 'date' => $o['date'], 'slot' => $o['slot'], 'status' => $o['status'], 'done' => (int)$o['done']];
                if (count($res) >= 8) break;
            }
        }
        out(['results' => $res]);
    }
    $tok = (string)($body['token'] ?? ''); $zk = (string)($body['zak'] ?? ''); // token: de bon van de klant; zak: de code op een overzak-label
    $r = preg_match('/^[0-9a-f]{24}$/', $tok) ? q("select * from orders where token=?", [$tok])->fetch(PDO::FETCH_ASSOC)
        : (preg_match('/^[0-9a-f]{24}$/', $zk) ? q("select * from orders where zakcode=?", [$zk])->fetch(PDO::FETCH_ASSOC) : false);
    if (!$r) out(['err' => 'Bestelling niet gevonden.'], 404);
    $fresh = function () use ($r) { return q("select * from orders where id=?", [$r['id']])->fetch(PDO::FETCH_ASSOC); };
    if ($path === 'pickup/order') {
        $wb = false; // nog niet ingepakt en de klant meldt zich voor het eerst: volgnummerbon (als dat aanstaat in het beheer)
        if (!$r['done'] && empty($r['arrived'])) { q("update orders set arrived=? where id=?", [time(), (int)$r['id']]); if (!empty(getS()['wachtbon']) && empty($r['packed_at']) && $r['date'] === date('Y-m-d')) $wb = wachtbonQueue($r); }
        out(pickupState($r) + ['wachtbon' => $wb]);
    }
    if ($path === 'pickup/wachtbon') { // handmatig (opnieuw) een bon met het volgnummer printen
        if (!printOn()) out(['err' => 'Bonnen staan uit (PRINT_KEY ontbreekt in config.php).'], 400);
        if (!wachtbonQueue($r)) out(['err' => 'Voor deze bestelling kan geen bon geprint worden.'], 400);
        out(['ok' => true, 'nr' => 'A' . onr($r)]);
    } // de bon is geopend/gescand bij het afhalen: de klant is er (het kijkscherm toont deze bestelling met voorrang)
    if ($path === 'pickup/scan') { // een overzak-label scannen: nummer en totaal staan in de QR-code
        $bag = (int)($body['bag'] ?? 0); $tt = (int)($body['total'] ?? 0);
        if ($bag < 1 || $tt < 1 || $bag > $tt || $tt > 50) out(['err' => 'Dit label heeft geen geldig zaknummer. Exporteer de CSV opnieuw.'], 400);
        $already = (bool)q("select 1 from pickup_scans where order_id=? and bag=?", [$r['id'], $bag])->fetchColumn();
        q("insert or replace into pickup_scans(order_id,bag,total,ts) values(?,?,?,?)", [$r['id'], $bag, $tt, time()]);
        out(pickupState($r) + ['already' => $already, 'bag' => $bag]);
    }
    if ($path === 'pickup/reset') { q("delete from pickup_scans where order_id=?", [$r['id']]); out(pickupState($r)); }
    if ($path === 'pickup/paid') { // contant ontvangen aan de kraam
        if ($r['status'] !== 'unpaid') out(['err' => 'Alleen een bestelling die nog te betalen is kan hier op betaald worden.'], 400);
        q("update orders set status='paid', paid_amt=null, paid_at=coalesce(paid_at,?) where id=?", [time(), $r['id']]); invEnsure((int)$r['id']);
        receipt((int)$r['id'], true, true); // betalingsbevestiging met bon als er een e-mailadres is
        out(pickupState($fresh()));
    }
    if ($path === 'pickup/done') {
        if ($r['status'] !== 'paid') out(['err' => 'Deze bestelling is nog niet betaald.'], 400);
        q("update orders set done=1, done_at=? where id=?", [time(), $r['id']]); // tijdstip van meegeven vastleggen
        q("delete from pickup_scans where order_id=?", [$r['id']]); // teller schoonmaken, zodat oude scans nooit blijven hangen
        out(pickupState($fresh()));
    }
    out(['err' => 'Niet gevonden'], 404);
}
if (strpos($path, 'admin/') === 0) {
    $adminOnly = preg_match('#^admin/(season|settings|link|users|log|walkin|klant-instellingen|omroep)#', $path) && !($path === 'admin/links' && $m === 'GET');
    if ($adminOnly) authAdmin(); elseif ($m === 'GET') auth(); else auth(['admin', 'staff']); // alleen lezen mag alleen GET
    if ($path === 'admin/omroep/intro' && $m === 'PUT') { // geluidsbestand als base64 in JSON: {naam, data}; mp3, wav, ogg of flac tot 2 MB
        $raw = base64_decode((string)($body['data'] ?? ''), true);
        if ($raw === false || $raw === '') out(['err' => 'Geen bestand ontvangen.'], 400);
        if (strlen($raw) > 2 * 1024 * 1024) out(['err' => 'Het geluid is te groot (maximaal 2 MB). Kort het in of maak er een mp3 van.'], 400);
        $h4 = substr($raw, 0, 4); $ext = null;
        if ($h4 === 'RIFF' && substr($raw, 8, 4) === 'WAVE') $ext = 'wav'; elseif ($h4 === 'OggS') $ext = 'ogg'; elseif ($h4 === 'fLaC') $ext = 'flac';
        elseif (substr($raw, 0, 3) === 'ID3' || (ord($raw[0]) === 0xFF && (ord($raw[1]) & 0xE0) === 0xE0)) $ext = 'mp3';
        if (!$ext) out(['err' => 'Dit is geen geluidsbestand dat de omroep kan afspelen. Gebruik mp3, wav, ogg of flac.'], 400);
        $dir = __DIR__ . '/data/omroep'; if (!is_dir($dir)) @mkdir($dir, 0755, true);
        omroepIntroWeg(); $v = substr(sha1($raw), 0, 12);
        if (@file_put_contents($dir . '/intro-' . $v . '.' . $ext, $raw) === false) out(['err' => 'Opslaan lukt niet (geen schrijfrechten op data/).'], 500);
        $naam = mb_substr(preg_replace('/[^\p{L}\p{N} ._()-]/u', '', (string)($body['naam'] ?? 'geluid.' . $ext)), 0, 60);
        q("insert or replace into settings(k,v) values('omroep_intro',?)", [json_encode(['v' => $v, 'ext' => $ext, 'size' => strlen($raw), 'naam' => $naam])]);
        out(['ok' => true]);
    }
    if ($path === 'admin/omroep/intro' && $m === 'DELETE') { omroepIntroWeg(); out(['ok' => true]); }
    if ($path === 'admin/omroep' && $m === 'GET') { $a = omroepActief(); $ig = omroepIntro(); out(['intro' => $ig ? ['naam' => $ig['naam'], 'size' => (int)$ig['size']] : null, 'cfg' => omroepCfg(), 'stemmen' => omroepStemmen(), 'speler' => ['naam' => (string)$a['naam'], 'sec' => $a['seen'] ? time() - (int)$a['seen'] : null], 'print' => printOn() ? 1 : 0]); }
    if ($path === 'admin/omroep' && $m === 'PUT') { $new = omroepNorm((array)$body, omroepCfg()); q("insert or replace into settings(k,v) values('omroep',?)", [json_encode($new)]); out(['ok' => true]); }
    if ($path === 'admin/omroep/test' && $m === 'POST') { q("insert or replace into settings(k,v) values('omroep_test',?)", [json_encode(['id' => bin2hex(random_bytes(6)), 'ts' => time()])]); out(['ok' => true]); }
    if ($path === 'admin/klant-instellingen' && $m === 'GET') {
        $kc = klantCfg(); $sl = [];
        foreach (klantSlides() as $n => $l) {
            if ($n === 'klantscherm-telaat-online') $sl[] = ['n' => $n, 'label' => 'Te laat: online bestelling', 'kind' => 'online', 'on' => $kc['online']['on'], 'k' => $kc['online']['k'], 'x' => $kc['online']['vanaf']];
            elseif ($n === 'klantscherm-telaat-kraam') $sl[] = ['n' => $n, 'label' => 'Te laat: kraambestelling', 'kind' => 'kraam', 'on' => $kc['kraam']['on'], 'k' => $kc['kraam']['k'], 'x' => $kc['kraam']['min'], 'v' => $kc['kraam']['vanaf']];
            else { $c = klantSlideCfg($kc, $n); $sl[] = ['n' => $n, 'label' => $l, 'kind' => 'melding', 'on' => (bool)$c['on'], 'k' => (int)$c['k'], 'd' => (int)($c['d'] ?? 0)]; }
        }
        $kc['onlineAltijd'] = !empty($kc['online']['altijd']);
        unset($kc['slides'], $kc['online'], $kc['kraam']);
        out(['cfg' => $kc, 'slides' => $sl]);
    }
    if ($path === 'admin/klant-instellingen' && $m === 'PUT') {
        $o = klantParse($body);
        q("insert or replace into settings values('klant',?)", [json_encode($o)]);
        out(['ok' => true]);
    }
    if ($path === 'admin/klant-slides' && $m === 'GET') { $r = []; foreach (klantSlides() as $n => $l) $r[] = ['n' => $n, 'label' => $l]; out($r); }
    if ($path === 'admin/klant-slide' && $m === 'GET') { // een slide zoals het klantscherm hem toont (voorbeeld in het beheer)
        $n = (string)($_GET['n'] ?? ''); $l = klantSlides();
        if (!isset($l[$n])) out(['err' => 'Onbekende slide.'], 404);
        out(['label' => $l[$n], 'html' => trim(tpl('klantscherm/' . $n, ['jaar' => (int)date('Y') + ((int)date('n') >= 11 ? 1 : 0), 'wacht' => 15]))]);
    }
    if ($path === 'admin/me') out(['name' => $ME[0], 'role' => $ME[1], 'roleName' => ROLES[$ME[1]]]);
    if ($path === 'admin/log' && $m === 'GET') out(q("select ts,user,role,action,detail from audit order by id desc limit 300")->fetchAll(PDO::FETCH_ASSOC));
    if ($path === 'admin/users' || strpos($path, 'admin/users/') === 0) {
        $uid = (int)substr($path, 12);
        if ($path === 'admin/users' && $m === 'GET') { $l = q("select id,username,role,active,created,last_login from users order by username")->fetchAll(PDO::FETCH_ASSOC); foreach ($l as &$u) { $u['id'] = (int)$u['id']; $u['active'] = (int)$u['active']; $u['created'] = (int)$u['created']; $u['last_login'] = (int)$u['last_login']; } $lk = q("select k,n,until from loginfail where until>? order by k", [time()])->fetchAll(PDO::FETCH_ASSOC); out(['users' => $l, 'roles' => ROLES, 'me' => $ME[0], 'locks' => $lk]); }
        if ($path === 'admin/users/unlock' && $m === 'POST') { $kk = (string)($body['key'] ?? ''); q("delete from loginfail where k=?", [$kk]); audit('Blokkade opgeheven', $kk === '*' ? 'algemeen wachtwoord / onbekende namen' : $kk); out(['ok' => true]); }
        $pwOk = function ($pw) { return mb_strlen((string)$pw) >= 10; };
        if ($path === 'admin/users' && $m === 'POST') {
            $un = trim((string)($body['username'] ?? '')); $rl = (string)($body['role'] ?? '');
            if (!preg_match('/^[A-Za-z0-9._-]{2,30}$/', $un)) out(['err' => 'Gebruikersnaam: 2 tot 30 tekens (letters, cijfers, punt, streepje, underscore), zonder spaties of dubbele punt.'], 400);
            if (!isset(ROLES[$rl])) out(['err' => 'Kies een rol.'], 400);
            if (!$pwOk($body['password'] ?? '')) out(['err' => 'Het wachtwoord moet minstens 10 tekens hebben.'], 400);
            if (q("select 1 from users where username=?", [$un])->fetchColumn()) out(['err' => 'Deze gebruikersnaam bestaat al.'], 400);
            q("insert into users(username,hash,role,active,created) values(?,?,?,1,?)", [$un, password_hash((string)$body['password'], PASSWORD_BCRYPT, ['cost' => 10]), $rl, time()]);
            audit('Gebruiker aangemaakt', $un . ' (' . ROLES[$rl] . ')'); out(['ok' => true]);
        }
        $u = $uid ? q("select * from users where id=?", [$uid])->fetch(PDO::FETCH_ASSOC) : false;
        if (!$u) out(['err' => 'Gebruiker niet gevonden.'], 404);
        $self = $u['username'] === $ME[0] && $ME[2] === $uid;
        if ($m === 'DELETE') {
            if ($self) out(['err' => 'U kunt uzelf niet verwijderen.'], 400);
            q("delete from users where id=?", [$uid]); audit('Gebruiker verwijderd', $u['username']); out(['ok' => true]);
        }
        if ($m === 'PATCH') {
            if (isset($body['role'])) { if (!isset(ROLES[$body['role']])) out(['err' => 'Onbekende rol.'], 400); if ($self && $body['role'] !== 'admin') out(['err' => 'U kunt uw eigen beheerrechten niet intrekken.'], 400); q("update users set role=? where id=?", [$body['role'], $uid]); audit('Rol gewijzigd', $u['username'] . ' → ' . ROLES[$body['role']]); }
            if (isset($body['active'])) { if ($self && !$body['active']) out(['err' => 'U kunt uzelf niet uitschakelen.'], 400); q("update users set active=? where id=?", [(int)!!$body['active'], $uid]); audit($body['active'] ? 'Gebruiker ingeschakeld' : 'Gebruiker uitgeschakeld', $u['username']); }
            if (isset($body['password'])) { if (!$pwOk($body['password'])) out(['err' => 'Het wachtwoord moet minstens 10 tekens hebben.'], 400); q("update users set hash=? where id=?", [password_hash((string)$body['password'], PASSWORD_BCRYPT, ['cost' => 10]), $uid]); q("delete from loginfail where k=?", [mb_strtolower($u['username'])]); audit('Wachtwoord gewijzigd', $u['username']); }
            out(['ok' => true]);
        }
        out(['err' => 'Niet gevonden'], 404);
    }
    if ($path === 'admin/walkin/stock') { // voorraad aan de kraam: per product (online en alleen aan de kraam) een resterend aantal, leeg = niet bijhouden
        if ($m === 'GET') { $ks = kraamStock(); out(['products' => array_map(function ($p) use ($ks) { return ['id' => $p['id'], 'name' => $p['name'], 'left' => $ks[$p['id']] ?? null]; }, getSW()['products'])]); }
        if ($m === 'PUT') {
            $ok = []; foreach (getSW()['products'] as $p) $ok[(string)$p['id']] = true; $n = [];
            foreach ((array)($body['stock'] ?? []) as $id => $v) { if (!isset($ok[(string)$id]) || $v === null || $v === '') continue; if (!is_numeric($v) || $v < 0 || $v > 99999) out(['err' => 'Ongeldige voorraad.'], 400); $n[(string)$id] = (int)$v; }
            kraamStockSave($n); out(['ok' => true]);
        }
    }
    if ($path === 'admin/walkin/aantallen' && $m === 'PUT') { $st = getS(); $st['kraamExtra'] = kraamExtraNorm($body['kraamExtra'] ?? ''); q("insert or replace into settings(k,v) values('s2',?)", [json_encode($st)]); out(['ok' => true, 'kraamExtra' => $st['kraamExtra']]); } // alleen de extra aantalknoppen bewaren
    if ($path === 'admin/walkin/products' && $m === 'GET') out(['products' => walkProducts()]);
    if ($path === 'admin/walkin/products' && $m === 'PUT') { // producten alleen aan de kraam: naam en prijs
        $old = []; foreach (walkProducts() as $w) $old[$w['id']] = true;
        $seq = (int)q("select v from settings where k='walkprods_seq'")->fetchColumn(); foreach (array_keys($old) as $id) $seq = max($seq, (int)substr($id, 3));
        $names = []; foreach (getS()['products'] as $p) $names[mb_strtolower(trim($p['name']))] = true;
        $list = [];
        foreach ((array)($body['products'] ?? []) as $x) {
            $n = trim(preg_replace('/[\x00-\x1f]+/u', ' ', (string)($x['name'] ?? ''))); $n = mb_substr($n, 0, 40);
            if ($n === '') out(['err' => 'Vul bij elk product een naam in.'], 400);
            $pr = $x['price'] ?? null; if (!is_numeric($pr) || $pr < 0 || $pr > 99999) out(['err' => 'Ongeldige prijs bij ' . $n . '.'], 400);
            $k = mb_strtolower($n); if (isset($names[$k])) out(['err' => 'De naam "' . $n . '" bestaat al (online of aan de kraam). Kies een andere naam.'], 400); $names[$k] = true;
            $dl = []; foreach ((array)($x['deals'] ?? []) as $d) { $dq = (int)($d['qty'] ?? 0); $dp = $d['price'] ?? null; if ($dq < 2 || $dq > 999 || !is_numeric($dp) || $dp < 0 || $dp > 999999) out(['err' => 'Ongeldige staffel bij ' . $n . '. Gebruik bijvoorbeeld 6=7,00 12=12,50.'], 400); $dl[$dq] = ['qty' => $dq, 'price' => (int)round($dp)]; }
            krsort($dl); $dl = array_values($dl);
            $bc = (int)($x['bagcap'] ?? 0); if ($bc < 0 || $bc > 999) out(['err' => 'Ongeldig aantal per zak bij ' . $n . '.'], 400);
            $id = (string)($x['id'] ?? ''); if (!isset($old[$id])) $id = 'kr_' . (++$seq);
            $list[] = ['id' => $id, 'name' => $n, 'price' => (int)round($pr), 'deals' => $dl, 'bagcap' => $bc];
        }
        if (count($list) > 40) out(['err' => 'Maximaal 40 producten aan de kraam.'], 400);
        q("insert or replace into settings values('walkprods',?)", [json_encode($list)]); q("insert or replace into settings values('walkprods_seq',?)", [(string)$seq]);
        out(['ok' => true, 'products' => $list]);
    }
    if ($path === 'admin/walkin/stats' && $m === 'GET') { // kraamstatistiek per dag en per product
        $days = []; $sum = ['orders' => 0, 'total' => 0, 'products' => []];
        $fd = preg_match('/^\d{4}-\d{2}-\d{2}$/', (string)($_GET['day'] ?? '')) ? (string)$_GET['day'] : ''; // filter voor de uurtabel
        $hrs = []; for ($i = 0; $i < 24; $i++) $hrs[$i] = ['h' => $i, 'in' => 0, 'pcs' => 0, 'out' => 0, 'wsum' => 0, 'wn' => 0];
        foreach (q("select day,items,total,created,done_at from walkin_stat order by day desc, created desc")->fetchAll(PDO::FETCH_ASSOC) as $x) {
            $d = $x['day'];
            if ($fd === '' || $d === $fd) {
                $hi = (int)date('G', (int)$x['created']); $hrs[$hi]['in']++;
                foreach ((json_decode((string)$x['items'], true) ?: []) as $l) $hrs[$hi]['pcs'] += (int)$l['qty'];
                if ($x['done_at']) { $hrs[(int)date('G', (int)$x['done_at'])]['out']++; $hrs[$hi]['wsum'] += max(0, (int)$x['done_at'] - (int)$x['created']); $hrs[$hi]['wn']++; }
            } if (!isset($days[$d])) $days[$d] = ['day' => $d, 'orders' => 0, 'total' => 0, 'products' => []];
            $days[$d]['orders']++; $days[$d]['total'] += (int)$x['total']; $sum['orders']++; $sum['total'] += (int)$x['total'];
            foreach ((json_decode((string)$x['items'], true) ?: []) as $l) { $days[$d]['products'][$l['name']] = ($days[$d]['products'][$l['name']] ?? 0) + (int)$l['qty']; $sum['products'][$l['name']] = ($sum['products'][$l['name']] ?? 0) + (int)$l['qty']; }
        }
        $fmt = function ($p) { arsort($p); $o = []; foreach ($p as $n => $q) $o[] = ['name' => (string)$n, 'qty' => $q]; return $o; };
        foreach ($days as &$d) $d['products'] = $fmt($d['products']); unset($d);
        $sum['products'] = $fmt($sum['products']);
        $hours = []; foreach ($hrs as $h) if ($h['in'] || $h['out']) $hours[] = ['h' => $h['h'], 'in' => $h['in'], 'pcs' => $h['pcs'], 'out' => $h['out'], 'wait' => $h['wn'] ? round($h['wsum'] / $h['wn'] / 60, 1) : null];
        out(['track' => walkStatOn(), 'days' => array_values($days), 'sum' => $sum, 'hours' => $hours, 'day' => $fd]);
    }
    if ($path === 'admin/walkin/track' && $m === 'POST') { q("insert or replace into settings values('walkstats',?)", [!empty($body['on']) ? '1' : '0']); out(['ok' => true, 'track' => walkStatOn()]); }
    if ($path === 'admin/walkin/stats-reset' && $m === 'POST') { $n = q("delete from walkin_stat")->rowCount(); out(['ok' => true, 'deleted' => $n]); }
    if ($path === 'admin/walkin' && $m === 'GET') { // aantallen kraambestellingen (de K-nummers), voor het scherm met de resetknoppen
        $today = date('Y-m-d');
        out(['today' => (int)q("select count(*) from walkin where day=?", [$today])->fetchColumn(), 'active' => (int)q("select count(*) from walkin where day=? and status in ('open','ready')", [$today])->fetchColumn(),
            'all' => (int)q("select count(*) from walkin")->fetchColumn(), 'next' => 1 + (int)q("select coalesce(max(nr),0) from walkin where day=?", [$today])->fetchColumn()]);
    }
    if ($path === 'admin/walkin/reset' && $m === 'POST') { // kraambestellingen wissen: de nummering begint weer bij K1. Online bestellingen en de administratie blijven ongemoeid.
        $all = ($body['scope'] ?? '') === 'all';
        $db->exec('begin immediate');
        $n = $all ? q("delete from walkin")->rowCount() : q("delete from walkin where day=?", [date('Y-m-d')])->rowCount();
        q("delete from walkin_print where wid not in (select id from walkin)");
        $db->exec('commit');
        out(['ok' => true, 'deleted' => $n]);
    }
    if ($path === 'admin/season/stop' && $m === 'POST') { // seizoen stoppen of weer openen (alleen de melding op het formulier; de rest blijft werken)
        $s = getS(); $s['seasonStopped'] = !empty($body['stopped']); q("insert or replace into settings values('s2',?)", [json_encode($s)]); out(['ok' => true, 'stopped' => $s['seasonStopped']]);
    }
    if ($path === 'admin/season/new' && $m === 'POST') { // nieuw seizoen: openstaande bestellingen annuleren, ongebruikte links verwijderen, voorraadtelling opnieuw; betaalde bestellingen en alle gegevens blijven bewaard
        if (($body['confirm'] ?? '') !== 'NIEUW SEIZOEN') out(['err' => 'Typ NIEUW SEIZOEN om te bevestigen.'], 400);
        $db->exec('begin immediate');
        $vid = q("select id from orders where status in ('unpaid','pending') and invno is not null")->fetchAll(PDO::FETCH_COLUMN);
        $c = q("update orders set status='cancelled', cancel_reason='Nieuw seizoen gestart' where status in ('unpaid','pending')")->rowCount();
        $l = q("delete from links where token not in (select link from orders where link is not null and status in ('paid','unpaid','pending'))")->rowCount();
        $s = getS(); $s['seasonStart'] = time(); q("insert or replace into settings values('s2',?)", [json_encode($s)]);
        $db->exec('commit');
        foreach ($vid as $oid) voidInvoiceOf((int)$oid); // facturen van vervallen bestellingen crediteren
        out(['ok' => true, 'seasonStart' => $s['seasonStart'], 'cancelled' => $c, 'links' => $l]);
    }
    if ($path === 'admin/usage') { // productlimieten en verbruik per tijdblok (alleen voor de beheerder)
        $s = getS(); $pu = [];
        foreach ($s['dates'] as $d) foreach ($s['slots'] as $t) $pu[$d][$t] = usedPieces($d, $t);
        out(['plimit' => groupLimits($s), 'pused' => $pu, 'sold' => stockUsed($s), 'products' => $s['products'], 'priv' => array_intersect_key($s, array_flip(['kijkVooruit', 'wachtAltijd', 'snelMax', 'snelAan', 'kraamExtra', 'wachtbon', 'wachtbonPrinter', 'afhaalnrVooraf', 'sugarPer', 'sugarGroup', 'bonLogo', 'bonTip', 'bonGroet', 'bonFoot']))]); // interne instellingen (niet in de openbare config) en volledige producten (incl. limieten) alleen voor de beheerder
    }
    if ($path === 'admin/invoices' && $m === 'GET') { // alle facturen en creditfacturen, ook van vorige seizoenen en ook de vervallen of vervangen facturen
        $out = [];
        foreach (q("select * from orders where invno is not null and invno<>''")->fetchAll(PDO::FETCH_ASSOC) as $r) {
            if (empty($r['biz'])) continue;
            $z = json_decode((string)$r['biz'], true) ?: [];
            $out[] = ['no' => $r['invno'], 'kind' => 'invoice', 'live' => true, 'ts' => (int)$r['invdate'], 'order' => onr($r), 'token' => $r['token'], 'company' => (string)($z['company'] ?? ''), 'name' => (string)$r['name'], 'amount' => !empty($r['invsup']) ? (int)((json_decode((string)$r['invsup'], true) ?: [])['total'] ?? 0) : (int)view($r)['total'], 'sup' => !empty($r['invsup']), 'status' => $r['status']];
        }
        $cm = []; foreach (q("select order_id,ref from invdocs where kind='credit'")->fetchAll(PDO::FETCH_ASSOC) as $cc) foreach (explode(', ', (string)$cc['ref']) as $n) $cm[(int)$cc['order_id'] . '|' . $n] = true;
        foreach (q("select d.*, o.token, o.snr, o.name as oname, o.status as ostatus from invdocs d join orders o on o.id=d.order_id order by d.id")->fetchAll(PDO::FETCH_ASSOC) as $d) {
            $S = json_decode((string)$d['data'], true) ?: []; $cr = $d['kind'] === 'credit';
            $out[] = ['credited' => !empty($cm[(int)$d['order_id'] . '|' . $d['no']]), 'sup' => !empty($S['sup']), 'no' => $d['no'], 'kind' => $d['kind'], 'live' => false, 'ref' => (string)$d['ref'], 'ts' => (int)$d['ts'], 'order' => (int)($d['snr'] ?: $d['order_id']), 'token' => $d['token'], 'company' => (string)(($S['biz']['company'] ?? '')), 'name' => (string)$d['oname'], 'amount' => ($cr ? -1 : 1) * (int)($S['total'] ?? 0), 'status' => $d['ostatus']];
        }
        usort($out, function ($a, $b) { return [$b['ts'], $b['no']] <=> [$a['ts'], $a['no']]; });
        out($out);
    }
    if ($path === 'admin/orders') {
        foreach (q("select id from orders where biz is not null and biz<>'' and (invno is null or invno='') and status in ('paid','unpaid') order by id")->fetchAll(PDO::FETCH_COLUMN) as $i) invEnsure((int)$i); // bestaande zakelijke bestellingen zonder nummer krijgen er alsnog een
        // Standaard alleen het huidige seizoen (scheelt data); ?hist=1 haalt ook vorige seizoenen op; ?token=... haalt één bestelling op, uit elk seizoen
        $tk = strtolower((string)($_GET['token'] ?? '')); $zk = strtolower((string)($_GET['zak'] ?? '')); // ?zak=...: de code van een overzak-label
        if (preg_match('/^[0-9a-f]{24}$/', $tk)) $rows = q("select * from orders where token=?", [$tk])->fetchAll(PDO::FETCH_ASSOC);
        elseif (preg_match('/^[0-9a-f]{24}$/', $zk)) $rows = q("select * from orders where zakcode=?", [$zk])->fetchAll(PDO::FETCH_ASSOC);
        elseif (!empty($_GET['hist'])) $rows = q("select * from orders order by date,slot,id")->fetchAll(PDO::FETCH_ASSOC);
        else $rows = q("select * from orders where created>=? order by date,slot,id", [(int)(getS()['seasonStart'] ?? 0)])->fetchAll(PDO::FETCH_ASSOC);
        $dm = []; $cm = []; $all = q("select order_id,no,kind,ref,ts,data from invdocs order by id")->fetchAll(PDO::FETCH_ASSOC); foreach ($all as $d) if ($d['kind'] === 'credit') foreach (explode(', ', (string)$d['ref']) as $n) $cm[(int)$d['order_id'] . '|' . $n] = true;
        foreach ($all as $d) $dm[(int)$d['order_id']][] = ['credited' => !empty($cm[(int)$d['order_id'] . '|' . $d['no']]), 'sup' => !empty((json_decode((string)$d['data'], true) ?: [])['sup']), 'no' => $d['no'], 'kind' => $d['kind'], 'ref' => (string)$d['ref'], 'ts' => (int)$d['ts'], 'amount' => ($d['kind'] === 'credit' ? -1 : 1) * (int)((json_decode((string)$d['data'], true) ?: [])['total'] ?? 0)];
        foreach ($rows as &$r) {
            $r['docs'] = $dm[(int)$r['id']] ?? []; $r['nr'] = onr($r); unset($r['snr']);
            $r['items'] = json_decode($r['items'], true);
            $r['note'] = (string)($r['note'] ?? ''); $r['perbag'] = json_decode((string)($r['perbag'] ?? ''), true) ?: new stdClass; $r['biz'] = json_decode((string)($r['biz'] ?? ''), true) ?: null;
            foreach (['id', 'total', 'done', 'done_at', 'packed_at', 'discount', 'adjust', 'paid_at', 'paypick', 'refunded'] as $k) $r[$k] = (int)($r[$k] ?? 0);
            $r['due'] = dueOf($r); $r['credit'] = creditOf($r); $r['mol'] = count(molPays($r)) > 0;
        }
        out($rows);
    }
    if ($path === 'admin/order' && $m === 'POST') {
        $paid = ($body['status'] ?? '') === 'paid';
        $r = create($body, true, 'cash', $paid ? 'paid' : 'unpaid', 'manual');
        if (isset($r['err'])) out($r, 400);
        if (!empty($body['paypick']) && !$paid) q("update orders set paypick=1 where id=? and status='unpaid'", [$r['id']]); // geen betaaldeadline: betalen bij het afhalen
        receipt($r['id']);
        out(['ok' => true, 'id' => $r['id']]);
    }
    if ($path === 'admin/links' && $m === 'GET') { // eenmalige links met status
        $rows = q("select * from links order by created desc limit 100")->fetchAll(PDO::FETCH_ASSOC);
        foreach ($rows as &$r) { $o = linkOrder($r['token']); $r['order'] = $o ? ['id' => (int)$o['id'], 'nr' => onr($o), 'name' => $o['name'], 'status' => $o['status']] : null; $r['created'] = (int)$r['created']; $r['closed'] = linkClosed($r); }
        out($rows);
    }
    if ($path === 'admin/link/preview' && $m === 'POST') { // de mail met een markering op de plek van het bericht, zodat het beheer het kader kan tonen
        $d = trim((string)($body['date'] ?? '')); $t = normSlot(mb_substr((string)($body['slot'] ?? ''), 0, 40));
        if (($d = normDate($d)) === null) $d = date('Y-m-d');
        if ($t === '') $t = '[tijdblok]'; elseif (($t = normTime($t)) === null) $t = '[tijd]';
        if (!empty($body['choose'])) { $d = ''; $t = ''; }
        [$subject, $html] = linkMailParts(['date' => $d, 'slot' => $t, 'message' => '@@BERICHT@@', 'token' => 'xxxxxxxxxxxxxxxxxxxx', 'dtype' => (string)($body['dtype'] ?? ''), 'dval' => (int)($body['dval'] ?? 0), 'cashmode' => (string)($body['cashmode'] ?? ''), 'choose' => !empty($body['choose']), 'tfrom' => linkHm($body['tfrom'] ?? ''), 'tto' => !empty($body['xfix']) ? linkHm($body['tfrom'] ?? '') : linkHm($body['tto'] ?? ''), 'xdates' => json_encode($pxd = linkXdates($body['xdates'] ?? [])), 'fonly' => $pxd ? 1 : 0]);
        $parts = explode('<p>@@BERICHT@@</p>', $html, 2);
        out(['subject' => $subject, 'before' => $parts[0], 'after' => $parts[1] ?? '']);
    }
    if ($path === 'admin/link' && $m === 'POST') { // nieuwe eenmalige link met vaste datum en tijd(blok)
        $f = linkParse($body);
        $tok = bin2hex(random_bytes(10));
        $em = trim((string)($body['email'] ?? ''));
        if ($em !== '' && !filter_var($em, FILTER_VALIDATE_EMAIL)) out(['err' => 'Ongeldig e-mailadres.'], 400);
        if ($em !== '' && empty($body['confirm_dup']) && ($dl = dupOrders($em))) out(['dup' => true, 'lines' => $dl], 409); // al een bon verstuurd naar dit adres: eerst bevestigen
        q("insert into links(token,date,slot,label,message,created,dtype,dval,cashmode,choose,caps,cdates,cslots,closing,tfrom,tto,fonly,xdates) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", [$tok, $f['d'], $f['t'], $f['label'], $f['message'], time(), $f['dt'], $f['dv'], $f['cmode'], $f['choose'] ? 1 : 0, $f['caps'], $f['cd'] ? json_encode($f['cd']) : null, $f['cs'] ? json_encode($f['cs']) : null, $f['closing'], $f['tf'] !== '' ? $f['tf'] : null, $f['tt'] !== '' ? $f['tt'] : null, $f['fonly'], $f['xd'] ? json_encode($f['xd']) : null]);
        $sent = $em !== '' ? mailLink(linkRow($tok), $em) : null;
        out(['ok' => true, 'token' => $tok, 'mailed' => $sent]);
    }
    if (preg_match('#^admin/link/([0-9a-f]{20})/mail$#', $path, $x) && $m === 'POST') { // (opnieuw) mailen
        $lk = linkRow($x[1]); $em = trim((string)($body['email'] ?? ''));
        if (!$lk) out(['err' => 'Link niet gevonden.'], 404);
        if (!filter_var($em, FILTER_VALIDATE_EMAIL)) out(['err' => 'Ongeldig e-mailadres.'], 400);
        if (empty($body['confirm_dup']) && ($dl = dupOrders($em))) out(['dup' => true, 'lines' => $dl], 409);
        if (isset($body['message'])) { q("update links set message=? where token=?", [trim(mb_substr((string)$body['message'], 0, 1000)), $x[1]]); $lk = linkRow($x[1]); }
        out(mailLink($lk, $em) ? ['ok' => true] : ['err' => 'Versturen mislukt.'], 200);
    }
    if (preg_match('#^admin/link/([0-9a-f]{20})$#', $path, $x) && $m === 'PUT') { // een eenmalige link bewerken (zolang er nog geen bestelling mee is gemaakt)
        if (!linkRow($x[1])) out(['err' => 'Link niet gevonden.'], 404);
        if (linkOrder($x[1])) out(['err' => 'Met deze link is al een bestelling gemaakt, dus hij kan niet meer worden aangepast.'], 400);
        $f = linkParse($body);
        q("update links set date=?,slot=?,label=?,message=?,dtype=?,dval=?,cashmode=?,choose=?,caps=?,cdates=?,cslots=?,closing=?,tfrom=?,tto=?,fonly=?,xdates=? where token=?", [$f['d'], $f['t'], $f['label'], $f['message'], $f['dt'], $f['dv'], $f['cmode'], $f['choose'] ? 1 : 0, $f['caps'], $f['cd'] ? json_encode($f['cd']) : null, $f['cs'] ? json_encode($f['cs']) : null, $f['closing'], $f['tf'] !== '' ? $f['tf'] : null, $f['tt'] !== '' ? $f['tt'] : null, $f['fonly'], $f['xd'] ? json_encode($f['xd']) : null, $x[1]]);
        out(['ok' => true]);
    }
    if (preg_match('#^admin/link/([0-9a-f]{20})$#', $path, $x) && $m === 'DELETE') { q("delete from links where token=?", [$x[1]]); out(['ok' => true]); }
    // Een factuur of creditfactuur (als link) aan de klant mailen
    if (preg_match('#^admin/order/(\d+)/maildoc$#', $path, $x) && $m === 'POST') {
        $r = q("select * from orders where id=?", [$x[1]])->fetch(PDO::FETCH_ASSOC);
        if (!$r) out(['err' => 'Bestelling niet gevonden.'], 404);
        $no = (string)($body['no'] ?? ''); $kind = '';
        if ($no !== '' && $no === (string)$r['invno']) $kind = 'invoice';
        else { $d = q("select kind from invdocs where order_id=? and no=?", [$r['id'], $no])->fetchColumn(); if ($d) $kind = $d; }
        if ($kind === '') out(['err' => 'Dit document hoort niet bij deze bestelling.'], 404);
        $em = trim((string)($body['email'] ?? '')) ?: (string)$r['email'];
        if (!filter_var($em, FILTER_VALIDATE_EMAIL)) out(['err' => 'Er is geen geldig e-mailadres bekend voor deze klant.'], 400);
        $lnk = rtrim(BASE_URL, '/') . '/api/invoice/' . $r['token'] . '?no=' . urlencode($no);
        if ($kind === 'credit') { $ref = (string)q("select ref from invdocs where order_id=? and no=?", [$r['id'], $no])->fetchColumn();
            $sub = 'Creditfactuur ' . $no . ' bij bestelling #' . onr($r);
            $txt = '<p>Voor uw bestelling #' . onr($r) . ' is een creditfactuur opgemaakt. Hiermee vervalt factuur ' . h($ref) . '.</p><p><a href="' . h($lnk) . '">Creditfactuur ' . h($no) . '</a></p>'; }
        else { $sub = 'Factuur ' . $no . ' bij bestelling #' . onr($r);
            $txt = '<p>Hierbij de factuur voor uw bestelling #' . onr($r) . '.</p><p><a href="' . h($lnk) . '">Factuur ' . h($no) . '</a></p>'; }
        $ok = sendMail($em, $sub, '<p>Beste ' . h($r['name']) . ',</p>' . $txt . '<p>Heeft u vragen? Neem gerust contact met ons op.</p>' . mailEnd());
        out($ok ? ['ok' => true, 'to' => $em] : ['err' => 'Versturen mislukt.'], $ok ? 200 : 500);
    }
    // Terugbetalen via Mollie: GET geeft wat er nog terug kan, POST betaalt alles terug en annuleert de bestelling
    if (preg_match('#^admin/order/(\d+)/refund$#', $path, $x)) {
        $r = q("select * from orders where id=?", [$x[1]])->fetch(PDO::FETCH_ASSOC);
        if (!$r) out(['err' => 'Bestelling niet gevonden.'], 404);
        if ($m === 'POST' && ($body['how'] ?? '') === 'cash') { // contant teruggegeven aan de kraam: alleen vastleggen en annuleren
            if (($ME[1] ?? '') === 'readonly') out(['err' => 'Geen rechten.'], 403);
            if ($r['status'] !== 'paid') out(['err' => 'Alleen een betaalde bestelling kan zo worden terugbetaald en geannuleerd.'], 400);
            $amt = ($r['paid_amt'] ?? null) !== null ? (int)$r['paid_amt'] : (int)$r['total'];
            q("insert into refunds(order_id,rid,amount,status,ts,user,reason) values(?,?,?,?,?,?,?)", [$r['id'], 'contant', $amt, 'contant teruggegeven', time(), $ME[0] ?? '', trim(mb_substr((string)($body['reason'] ?? ''), 0, 100))]);
            q("update orders set status='cancelled', paid_amt=null, refunded=coalesce(refunded,0)+?, cancel_reason=? where id=?", [$amt, trim(mb_substr((string)($body['reason'] ?? ''), 0, 200)) ?: null, $r['id']]); $cn = voidInvoiceOf((int)$r['id']);
            if (filter_var((string)$r['email'], FILTER_VALIDATE_EMAIL)) sendMail($r['email'], 'Bestelling #' . onr($r) . ' geannuleerd', '<p>Beste ' . h($r['name']) . ',</p><p>Uw bestelling #' . onr($r) . ' is geannuleerd. U heeft <b>' . eur($amt) . '</b> contant terug gekregen.</p><p>Heeft u vragen? Kom gerust langs bij de kraam.</p>' . mailEnd());
            out(['ok' => true, 'status' => 'contant', 'cancelled' => true, 'credit' => $cn]);
        }
        $mi = mollieInfo($r);
        if (isset($mi['err'])) out(['err' => $mi['err']], $mi['code'] ?? 400);
        if ($m === 'GET') out($mi + ['name' => $r['name'], 'list' => q("select amount,status,ts,user,reason from refunds where order_id=? order by id", [$r['id']])->fetchAll(PDO::FETCH_ASSOC)]);
        if ($m === 'POST') {
            if (($ME[1] ?? '') !== 'admin') out(['err' => 'Terugbetalen mag alleen een beheerder.'], 403);
            if ($mi['max'] < 1) out(['err' => 'Er kan niets meer worden terugbetaald voor deze betaling.'], 400);
            $rf = mollieRefundDo($r, $mi['max'], (string)($body['reason'] ?? ''));
            if (isset($rf['err'])) out(['err' => $rf['err']], 400);
            q("update orders set status='cancelled', paid_amt=null, cancel_reason=? where id=?", [trim(mb_substr((string)($body['reason'] ?? ''), 0, 200)) ?: null, $r['id']]); $cn = voidInvoiceOf((int)$r['id']);
            if (filter_var((string)$r['email'], FILTER_VALIDATE_EMAIL)) {
                sendMail($r['email'], 'Terugbetaling bestelling #' . onr($r), '<p>Beste ' . h($r['name']) . ',</p><p>Wij hebben <b>' . eur($mi['max']) . '</b> teruggestort voor uw bestelling #' . onr($r) . '. Het bedrag staat meestal binnen enkele werkdagen weer op de rekening waarmee u heeft betaald; dit hangt af van uw bank.</p><p>Uw bestelling is daarbij geannuleerd.</p><p>Heeft u vragen? Kom gerust langs bij de kraam.</p>' . mailEnd());
            }
            out(['ok' => true, 'status' => $rf['status'] ?? '', 'refunded' => $mi['refunded'] + $mi['max'], 'left' => 0, 'cancelled' => true, 'credit' => $cn]);
        }
    }
    // Verrekenen van een tegoed (klant krijgt nog geld terug na een wijziging): contant of een deel via Mollie
    if (preg_match('#^admin/order/(\d+)/settle$#', $path, $x) && $m === 'POST') {
        $r = q("select * from orders where id=?", [$x[1]])->fetch(PDO::FETCH_ASSOC);
        if (!$r) out(['err' => 'Bestelling niet gevonden.'], 404);
        $cr = creditOf($r); if ($cr < 1) out(['err' => 'Er staat niets meer terug te geven voor deze bestelling.'], 400);
        if (($body['how'] ?? '') === 'mollie') {
            if (($ME[1] ?? '') !== 'admin') out(['err' => 'Terugbetalen via Mollie mag alleen een beheerder.'], 403);
            $mi = mollieInfo($r); if (isset($mi['err'])) out(['err' => $mi['err']], 400);
            if ($mi['max'] < $cr) out(['err' => 'Via Mollie kan nog maximaal ' . eur($mi['max']) . ' worden terugbetaald; geef het bedrag contant terug.'], 400);
            $rf = mollieRefundDo($r, $cr, 'verrekening wijziging'); if (isset($rf['err'])) out(['err' => $rf['err']], 400);
        } elseif (($body['how'] ?? '') !== 'cash') out(['err' => 'Kies contant of Mollie.'], 400);
        q("update orders set paid_amt=null where id=?", [$r['id']]);
        out(['ok' => true]);
    }
    if (preg_match('#^admin/order/(\d+)/resend$#', $path, $x) && $m === 'POST') { // bevestiging opnieuw sturen (evt. naar gecorrigeerd adres)
        $e = trim((string)($body['email'] ?? ''));
        if (!filter_var($e, FILTER_VALIDATE_EMAIL)) out(['err' => 'Ongeldig e-mailadres.'], 400);
        q("update orders set email=? where id=?", [$e, $x[1]]);
        out(receipt((int)$x[1], true) ? ['ok' => true] : ['err' => 'Versturen mislukt (alleen betaalde of contante bestellingen).']);
    }
    if (preg_match('#^admin/order/(\d+)$#', $path, $x)) {
        if ($m === 'PUT') { $r = updateOrder((int)$x[1], $body); out($r, isset($r['err']) ? 400 : (isset($r['need']) ? 409 : 200)); } // 409: eerst kiezen hoe een verschil wordt verrekend
        if ($m === 'PATCH') {
            $old = q("select status from orders where id=?", [$x[1]])->fetchColumn();
            if (!empty($body['done']) && $old !== 'paid') out(['err' => 'Deze bestelling is nog niet betaald. Zet hem eerst op betaald.'], 400); // klaar zetten kan alleen als betaald
            if (isset($body['done'])) { $dn = (int)!!$body['done']; q("update orders set done=?, done_at=? where id=?", [$dn, $dn ? time() : null, $x[1]]); }
            $cn = null;
            if (in_array($body['status'] ?? '', ['paid', 'unpaid', 'cancelled'])) {
                q("update orders set status=?, paid_amt=null, paid_at=case when ?='paid' then coalesce(paid_at,?) else null end, cancel_reason=? where id=?", [$body['status'], $body['status'], time(), $body['status'] === 'cancelled' ? (trim(mb_substr((string)($body['reason'] ?? ''), 0, 200)) ?: null) : null, $x[1]]);
                if ($body['status'] === 'cancelled') $cn = voidInvoiceOf((int)$x[1]); // al uitgegeven factuur: creditfactuur
                else invEnsure((int)$x[1]); // hersteld of betaald gezet: zakelijk zonder nummer krijgt er nu een
                // van 'nog te betalen' naar 'betaald': betalingsbevestiging met bon (alleen als er een e-mailadres is)
                if ($body['status'] === 'paid' && in_array($old, ['unpaid', 'pending'])) receipt((int)$x[1], $old === 'unpaid', $old === 'unpaid');
            }
            out(['ok' => true, 'credit' => $cn]);
        }
    }
    if ($path === 'admin/settings/notify' && $m === 'GET') out(['email' => notifyMail(), 'fromConfig' => defined('NOTIFY_EMAIL') && trim((string)NOTIFY_EMAIL) !== '']);
    if ($path === 'admin/settings/notify' && $m === 'PUT') {
        $e = trim((string)($body['email'] ?? ''));
        if ($e !== '' && !filter_var($e, FILTER_VALIDATE_EMAIL)) out(['err' => 'Dat e-mailadres klopt niet. Controleer het of laat het leeg om geen meldingen te krijgen.'], 400);
        q("insert or replace into settings values('notify',?)", [json_encode(['email' => $e])]);
        out(['ok' => true]);
    }
    if ($path === 'admin/settings/notify/test' && $m === 'POST') { // proefmelding met voorbeeldgegevens, om te controleren dat het adres werkt
        $to = notifyMail(); if ($to === '') out(['err' => 'Er is nog geen meldingsadres ingesteld. Vul het adres in en sla de instellingen op.'], 400);
        $fake = ['id' => 0, 'name' => 'Voorbeeld Klant', 'phone' => '06-12345678', 'email' => 'klant@voorbeeld.nl', 'date' => date('Y-m-d'), 'slot' => '13:15', 'items' => json_encode([['id' => 'x', 'name' => 'Oliebol', 'qty' => 12, 'price' => 100]]),
            'total' => 1200, 'discount' => 0, 'adjust' => 0, 'vat' => null, 'status' => 'unpaid', 'paypick' => 1, 'token' => '', 'note' => 'Dit is een voorbeeld.', 'created' => time()];
        [$subject, $html] = tplMail('mail/melding-link', ownerNoteVars($fake, 'Voorbeeld'));
        if ($html === '') out(['err' => 'Het sjabloon templates/mail/melding-link.html ontbreekt.'], 500);
        out(sendMail($to, 'TEST - ' . $subject, $html) ? ['ok' => true, 'to' => $to] : ['err' => 'Mailen is niet gelukt. Controleer of de server mails kan versturen.']);
    }
    if ($path === 'admin/settings' && $m === 'PUT') {
        $dts = []; foreach ((array)($body['dates'] ?? []) as $x) { $n = normDate($x); if ($n === null) out(['err' => 'Ongeldige afhaaldag: ' . $x . '. Gebruik dag-maand-jaar, bijvoorbeeld 30-12-2026.'], 400); $dts[$n] = $n; }
        $body['dates'] = array_values($dts);
        $sl = []; foreach ((array)($body['slots'] ?? []) as $x) { $x = normSlot($x); if ($x !== '') $sl[$x] = $x; }
        $body['slots'] = array_values($sl);
        if (!$body['dates'] || !$body['slots']) out(['err' => 'Vul minstens één afhaaldag en één tijdblok in.'], 400);
        if (preg_match('/^\s*(\S+)\s+(\d{1,2})\s*[.:;,hu]\s*(\d{2})\s*$/u', (string)($body['deadline'] ?? ''), $m) && ($n = normDate($m[1])) !== null && (int)$m[2] < 24 && (int)$m[3] < 60) $body['deadline'] = sprintf('%s %02d:%02d', $n, $m[2], $m[3]);
        elseif (($n = normDate($body['deadline'] ?? '')) !== null) $body['deadline'] = $n . ' 23:59';
        else out(['err' => 'Ongeldige sluitingstijd. Gebruik bijvoorbeeld 29-12-2026 16:00.'], 400);
        $body['kijkVooruit'] = max(0, min(600, (int)($body['kijkVooruit'] ?? 45))); $body['wijzigKraamUren'] = max(0, min(720, (int)($body['wijzigKraamUren'] ?? 24))); $body['wachtAltijd'] = !empty($body['wachtAltijd']); $body['wachtbon'] = !empty($body['wachtbon']); $body['snelMax'] = max(1, min(50, (int)($body['snelMax'] ?? 5) ?: 5)); $body['snelAan'] = !isset($body['snelAan']) || !empty($body['snelAan']); $body['kraamExtra'] = kraamExtraNorm($body['kraamExtra'] ?? ''); $body['afhaalnrVooraf'] = !isset($body['afhaalnrVooraf']) || !empty($body['afhaalnrVooraf']);
        $body['wachtbonPrinter'] = printerNaam($body['wachtbonPrinter'] ?? '');
        if ($body['wachtbonPrinter'] !== '' && !q("select 1 from bon_printers where name=?", [$body['wachtbonPrinter']])->fetchColumn()) out(['err' => 'Deze bonprinter is nog niet bekend. Laat de printer eerst aanstaan en kies de naam zoals die op /kraam staat, of laat het veld leeg (automatisch).'], 400);
        foreach (['iconUrl' => 500, 'bonLogo' => 500, 'bonTip' => 1500, 'bonGroet' => 300, 'bonFoot' => 300] as $k => $mx) $body[$k] = mb_substr(trim(str_replace("\r", '', (string)($body[$k] ?? ''))), 0, $mx);
        if ($body['bonLogo'] !== '' && !preg_match('#^(https?://\S+|[\w./-][^\s:]*)$#i', $body['bonLogo'])) out(['err' => 'Ongeldig logo-adres. Gebruik bijvoorbeeld https://uwsite.nl/logo.png.'], 400);
        if ($body['iconUrl'] !== '' && !preg_match('#^(https?://\S+|[\w./-][^\s:]*)$#i', $body['iconUrl'])) out(['err' => 'Ongeldig adres van het pictogram. Gebruik bijvoorbeeld https://uwsite.nl/icoon.png.'], 400);
        if (preg_match('/\.svg(\?|$)/i', $body['bonLogo'])) out(['err' => 'Een SVG-logo kan niet geprint worden. Gebruik een PNG, JPG of WebP.'], 400);
        $body['seasonStopped'] = isset($body['seasonStopped']) ? (bool)$body['seasonStopped'] : (bool)(getS()['seasonStopped'] ?? false); // blijft behouden
        $body['seasonStart'] = isset($body['seasonStart']) ? (int)$body['seasonStart'] : (int)(getS()['seasonStart'] ?? 0); // blijft behouden
        q("insert or replace into settings values('s2',?)", [json_encode($body)]);
        out(['ok' => true]);
    }
}
out(['err' => 'Niet gevonden'], 404);
