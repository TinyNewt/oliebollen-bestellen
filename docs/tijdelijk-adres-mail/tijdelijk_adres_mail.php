<?php
// TIJDELIJK script: mailt zakelijke klanten en mensen met een nog openstaande eenmalige bestel-link
// over het tijdelijke adres van het bestelsysteem. Na gebruik van de webhost verwijderen.
//
// Zet dit bestand in dezelfde map als config.php en api.php (public_html/bestel).
// Standaard wordt er NIETS verstuurd: u ziet eerst een overzicht (proefdraai).
//
// Via de browser:   https://bestel.arnoldsfunenfoods.nl/tijdelijk_adres_mail.php?sleutel=UW_SLEUTEL
//   mail naar uzelf:  ...&test=uw@adres.nl        (stuurt de eerste mail als proef naar dit adres)
//   echt versturen:   ...&versturen=1
// Via SSH:          php tijdelijk_adres_mail.php            |  php tijdelijk_adres_mail.php --test=uw@adres.nl  |  php tijdelijk_adres_mail.php --versturen

// ================= INSTELLEN =================
const SLEUTEL    = 'ZET-HIER-EEN-LANG-WILLEKEURIG-WACHTWOORD'; // alleen nodig via de browser; minimaal 16 tekens
const NIEUW      = 'https://bestel.arnoldsfunenfoods.nl';      // tijdelijk adres, zonder slash aan het eind
const OUD        = 'https://besteloliebol.nl';                 // adres dat nu geblokkeerd is
const VAN        = 'Arnolds Fun & Foods <info@arnoldsfunenfoods.nl>'; // afzender: een adres op een domein dat WEL werkt (niet @besteloliebol.nl: zonder werkende DNS komt zo'n mail in de spam)
const ANTWOORD   = 'info@arnoldsfunenfoods.nl';                // antwoorden komen hier binnen
const MAX_PER_RUN = 40;                                        // maximaal zoveel mails per keer (houdt de mailserver tevreden); start daarna opnieuw voor de rest
// =============================================

ini_set('display_errors', '0');
date_default_timezone_set('Europe/Amsterdam');
$cli = PHP_SAPI === 'cli';
$G = $cli ? [] : $_GET;
if ($cli) foreach (array_slice($argv, 1) as $a) { if (preg_match('/^--([a-z]+)(?:=(.*))?$/', $a, $m)) $G[$m[1]] = $m[2] ?? '1'; }

require __DIR__ . '/config.php';
$BEDRIJF = defined('COMPANY_NAME') ? COMPANY_NAME : 'Arnolds Fun & Foods';
$LOC = defined('PICKUP_LOCATION') ? PICKUP_LOCATION : 'Praxis Nijmegen, Van Rosenburgweg 108';
$MAPS = defined('MAPS_URL') ? MAPS_URL : 'https://maps.app.goo.gl/9DzkwbegL5rzXUby5';

function h($s) { return htmlspecialchars((string)$s, ENT_QUOTES, 'UTF-8'); }
function nl($d) {
    $t = strtotime($d . ' 12:00'); if ($t === false) return (string)$d;
    $w = ['zondag', 'maandag', 'dinsdag', 'woensdag', 'donderdag', 'vrijdag', 'zaterdag'];
    $m = ['', 'januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus', 'september', 'oktober', 'november', 'december'];
    return $w[date('w', $t)] . ' ' . date('j', $t) . ' ' . $m[(int)date('n', $t)];
}
function fslot($s) { $s = str_replace('.', ':', (string)$s); return preg_match('/^\d{1,2}:\d{2} - \d{1,2}:\d{2}$/', $s) ? $s . ' uur' : $s; }

// ---- De mail zelf. $r = ['email', 'naam', 'orders' => [...], 'links' => [...]] ----
function bouwMail($r) {
    global $BEDRIJF, $LOC, $MAPS;
    $heeftL = !empty($r['links']); $heeftO = !empty($r['orders']) && !$heeftL; // wie een open eenmalige link heeft, krijgt alleen die link in de mail (voorkomt verwarring)
    $onderwerp = $heeftO && $heeftL ? 'Tijdelijk nieuw adres voor uw bestelling, bon en factuur - ' . $BEDRIJF
        : ($heeftO ? 'Tijdelijk nieuw adres voor uw bon en factuur - ' . $BEDRIJF : 'Uw bestellink heeft tijdelijk een nieuw adres - ' . $BEDRIJF);
    $knop = function ($url, $tekst, $kleur = '#a8161b') { return '<a href="' . h($url) . '" style="display:inline-block;background:' . $kleur . ';color:#fff;text-decoration:none;padding:10px 16px;border-radius:8px;font-weight:bold;margin:0 6px 6px 0">' . h($tekst) . '</a>'; };
    $b = '<div style="font:15px Arial,sans-serif;max-width:540px">';
    $b .= '<h2 style="color:#a8161b">Tijdelijk nieuw adres</h2>';
    $b .= '<p>Beste ' . h($r['naam'] !== '' ? $r['naam'] : 'klant') . ',</p>';
    $b .= '<p>Ons bestelsysteem (' . h(preg_replace('#^https?://#', '', OUD)) . ') is tijdelijk niet bereikbaar door een administratief probleem met de registratie van het domein. Dat wordt opgelost. ' . ($heeftO ? 'Uw bestelling en uw gegevens zijn niet aangetast.' : 'Uw persoonlijke link blijft gewoon geldig.') . '</p>';
    $b .= '<p>Tot het domein weer werkt, bereikt u alles via <a href="' . h(NIEUW) . '">' . h(preg_replace('#^https?://#', '', NIEUW)) . '</a>.</p>';

    if ($heeftO) {
        $b .= '<h3 style="color:#a8161b;margin-bottom:6px">Uw zakelijke bestelling' . (count($r['orders']) > 1 ? 'en' : '') . '</h3>';
        foreach ($r['orders'] as $o) {
            $st = $o['status'] === 'paid' ? 'betaald' : 'nog te betalen (zie de factuur)';
            $b .= '<div style="border:1px solid #e0d2b4;border-radius:10px;padding:10px 12px;margin:8px 0"><b>Bestelling #' . (int)$o['id'] . '</b> &middot; ' . h($st) . '<br>'
                . ($o['done'] ? 'al afgehaald' : 'afhalen ' . h(nl($o['date'])) . ', ' . h(fslot($o['slot'])))
                . '<br><div style="margin-top:8px">'
                . (!$o['done'] ? $knop(NIEUW . '/?o=' . $o['token'], 'Bon met QR-code') : '')
                . $knop(NIEUW . '/api/invoice/' . $o['token'], 'Factuur (PDF)', '#444') . '</div></div>';
        }
        $nogOpen = false; foreach ($r['orders'] as $o) if (!$o['done']) $nogOpen = true;
        $b .= $nogOpen ? '<p>Op de <b>bon</b> staat de QR-code die u bij het afhalen laat scannen. De <b>factuur</b> opent als PDF en kunt u opslaan of afdrukken voor uw administratie.</p>'
            : '<p>De <b>factuur</b> opent als PDF en kunt u opslaan of afdrukken voor uw administratie.</p>';
        if ($nogOpen) $b .= '<p>Afhalen gaat zoals afgesproken bij <a href="' . h($MAPS) . '">' . h($LOC) . '</a>. Staat er in een eerdere e-mail van ons een link of QR-code met het oude adres? Die werkt weer zodra het domein terug is; de links hierboven werken nu al.</p>';
        else $b .= '<p>Staat er in een eerdere e-mail van ons een link met het oude adres? Die werkt weer zodra het domein terug is; de link hierboven werkt nu al.</p>';
    }
    if ($heeftL) {
        $b .= '<h3 style="color:#a8161b;margin-bottom:6px">Uw persoonlijke bestellink</h3>';
        $b .= '<p>U heeft van ons een persoonlijke link gekregen om uw bestelling te plaatsen, en daar heeft u nog geen bestelling mee gemaakt. De link uit onze eerdere e-mail staat op het oude adres. Gebruik daarom ' . (count($r['links']) > 1 ? 'deze nieuwe links' : 'deze nieuwe link') . '. Alle afspraken (afhaaldag, tijd en eventuele korting) blijven gelden.</p>';
        foreach ($r['links'] as $l) {
            if ($l['choose']) $wat = 'u kiest zelf uw afhaaldag en tijdblok';
            elseif ($l['date'] !== '') $wat = 'afhalen op ' . nl($l['date']) . ($l['slot'] !== '' ? ', ' . fslot($l['slot']) : '');
            else $wat = '';
            $b .= '<p style="margin:10px 0 2px">' . $knop(NIEUW . '/?k=' . $l['token'], 'Bestelling plaatsen') . ($wat !== '' ? '<br><small>' . h($wat) . '</small>' : '') . '</p>';
        }
        $b .= '<p><small>De link werkt één keer: gebruik de nieuwe link of de oude link zodra het domein weer werkt, niet allebei. Na uw bestelling ontvangt u de bon zoals gebruikelijk per e-mail.</small></p>';
    }
    $b .= '<p>Vragen? Antwoord gerust op deze e-mail.</p>';
    $b .= '<p>Met vriendelijke groet,<br>Team ' . h($BEDRIJF) . '</p></div>';
    return [$onderwerp, $b];
}

function verstuur($aan, $onderwerp, $html) {
    $kop = "From: " . VAN . "\r\nReply-To: " . ANTWOORD . "\r\nMIME-Version: 1.0\r\nContent-Type: text/html; charset=UTF-8\r\n";
    return (bool)@mail($aan, '=?UTF-8?B?' . base64_encode($onderwerp) . '?=', $html, $kop);
}

// ---- Ontvangers uit de database halen ----
function ontvangers() {
    $db = new PDO('sqlite:' . __DIR__ . '/data/orders.sqlite');
    $db->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
    $s = json_decode((string)$db->query("select v from settings where k='s2'")->fetchColumn(), true) ?: [];
    $sinds = (int)($s['seasonStart'] ?? 0); $vandaag = date('Y-m-d'); $R = []; $zonder = [];
    $rij = function ($em) use (&$R) { $k = mb_strtolower(trim($em)); if (!isset($R[$k])) $R[$k] = ['email' => trim($em), 'naam' => '', 'orders' => [], 'links' => []]; return $k; };
    // 1. zakelijke bestellingen die zijn bevestigd (betaald of nog te betalen)
    foreach ($db->query("select id,name,email,token,date,slot,status,done,biz from orders where biz is not null and biz!='' and status in ('paid','unpaid') and created>=" . $sinds . " order by id") as $o) {
        if (!filter_var(trim((string)$o['email']), FILTER_VALIDATE_EMAIL)) { $zonder[] = 'zakelijke bestelling #' . $o['id'] . ' (' . $o['name'] . '): geen geldig e-mailadres'; continue; }
        $k = $rij($o['email']); $bz = json_decode((string)$o['biz'], true) ?: [];
        if ($R[$k]['naam'] === '') $R[$k]['naam'] = trim((string)($bz['attn'] ?? '')) !== '' ? trim($bz['attn']) : (string)$o['name'];
        $R[$k]['orders'][] = ['id' => (int)$o['id'], 'token' => $o['token'], 'date' => (string)$o['date'], 'slot' => (string)$o['slot'], 'status' => $o['status'], 'done' => (int)$o['done'], 'bedrijf' => (string)($bz['company'] ?? '')];
    }
    // 2. eenmalige links die nog niet zijn gebruikt
    foreach ($db->query("select * from links where created>=" . $sinds . " order by created") as $l) {
        $gebruikt = (int)$db->query("select count(*) from orders where link=" . $db->quote($l['token']) . " and (status in ('paid','unpaid') or (status='pending' and created>" . (time() - 1200) . "))")->fetchColumn();
        if ($gebruikt) continue;
        $dagen = []; foreach (['cdates', 'xdates'] as $kolom) foreach ((array)(json_decode((string)($l[$kolom] ?? ''), true) ?: []) as $d) $dagen[] = $d;
        $voorbij = !empty($l['choose']) ? ($dagen && max($dagen) < $vandaag) : ((string)$l['date'] !== '' && (string)$l['date'] < $vandaag);
        if ($voorbij) continue;
        $item = ['token' => $l['token'], 'choose' => !empty($l['choose']), 'date' => (string)$l['date'], 'slot' => (string)$l['slot'], 'label' => (string)($l['label'] ?? ''), 'closing' => !empty($l['closing'])];
        if (!filter_var(trim((string)($l['email'] ?? '')), FILTER_VALIDATE_EMAIL)) { $zonder[] = 'link "' . $item['label'] . '" (' . ($item['choose'] ? 'kiest zelf' : nl($item['date']) . ' ' . fslot($item['slot'])) . '): geen e-mailadres bekend. Stuur deze zelf: ' . NIEUW . '/?k=' . $l['token']; continue; }
        $k = $rij($l['email']); $R[$k]['links'][] = $item;
    }
    return [array_values($R), $zonder];
}

function main($G, $cli) {
    global $BEDRIJF;
    $nl = $cli ? "\n" : "<br>\n";
    $p = function ($t) use ($cli, $nl) { echo $cli ? $t . "\n" : htmlspecialchars($t) . $nl; };
    if (!$cli) {
        header('Content-Type: text/html; charset=UTF-8'); header('X-Robots-Tag: noindex');
        $sl = (string)($G['sleutel'] ?? '');
        if (strlen(SLEUTEL) < 16 || strpos(SLEUTEL, 'ZET-HIER') === 0 || !hash_equals(SLEUTEL, $sl)) { http_response_code(403); echo 'Geen toegang. Stel SLEUTEL in het script in en open de pagina met ?sleutel=...'; return; }
        echo '<!doctype html><meta charset="utf-8"><title>Tijdelijk adres mailen</title><body style="font:14px/1.5 Arial,sans-serif;max-width:900px;margin:20px auto;padding:0 12px">';
    }
    [$lijst, $zonder] = ontvangers();
    $versturen = !empty($G['versturen']); $test = trim((string)($G['test'] ?? ''));
    $logf = __DIR__ . '/data/tijdelijk-adres-verstuurd.txt';
    $gedaan = is_file($logf) ? array_filter(array_map('trim', file($logf))) : [];
    $p('Ontvangers: ' . count($lijst) . ' (zakelijk: ' . count(array_filter($lijst, function ($r) { return $r['orders']; })) . ', met open link: ' . count(array_filter($lijst, function ($r) { return $r['links']; })) . ')');
    foreach ($lijst as $r) {
        $soort = ($r['orders'] ? count($r['orders']) . ' zakelijke bestelling(en) #' . implode(', #', array_column($r['orders'], 'id')) : '') . ($r['orders'] && $r['links'] ? ' + ' : '') . ($r['links'] ? count($r['links']) . ' open link(s)' : '');
        $p(' - ' . $r['email'] . ' (' . $r['naam'] . '): ' . $soort . ($r['orders'] && $r['links'] ? '  [mail bevat alleen de link, niet de zakelijke bestelling]' : '') . (in_array(mb_strtolower($r['email']), $gedaan, true) ? '  [al eerder verstuurd]' : ''));
        foreach ($r['links'] as $l) if ($l['closing']) $p('     let op: bij deze link geldt een sluitingstijd; controleer of hij nog bruikbaar is (' . ($l['choose'] ? 'kiest zelf' : nl($l['date']) . ' ' . fslot($l['slot'])) . ')');
    }
    if ($zonder) { $p(''); $p('Niet te mailen (handmatig oppakken):'); foreach ($zonder as $z) $p(' - ' . $z); }
    $p('');
    if ($test !== '') {
        if (!filter_var($test, FILTER_VALIDATE_EMAIL)) { $p('Ongeldig testadres.'); return; }
        if (!$lijst) { $p('Geen ontvangers, dus geen proefmail.'); return; }
        // proefmail: de mail van de eerste ontvanger, maar naar uw eigen adres
        [$o, $m] = bouwMail($lijst[0]);
        $p(verstuur($test, '[PROEF] ' . $o, $m) ? 'Proefmail verstuurd naar ' . $test . ' (inhoud van ' . $lijst[0]['email'] . ').' : 'Proefmail versturen mislukt.');
        return;
    }
    if (!$versturen) { $p('PROEFDRAAI: er is niets verstuurd. Voeg ' . ($cli ? '--versturen' : '&versturen=1') . ' toe om echt te versturen, of ' . ($cli ? '--test=adres' : '&test=adres') . ' voor een proefmail naar uzelf.'); return; }
    $n = 0; $mis = 0;
    foreach ($lijst as $r) {
        $k = mb_strtolower($r['email']);
        if (in_array($k, $gedaan, true)) continue;
        if ($n >= MAX_PER_RUN) { $p('Maximum van ' . MAX_PER_RUN . ' mails voor deze keer bereikt. Start het script opnieuw voor de rest.'); break; }
        [$o, $m] = bouwMail($r);
        if (verstuur($r['email'], $o, $m)) { file_put_contents($logf, $k . "\n", FILE_APPEND | LOCK_EX); $p('Verstuurd: ' . $r['email']); $n++; sleep(2); }
        else { $p('MISLUKT: ' . $r['email']); $mis++; }
    }
    $p("Klaar: $n verstuurd, $mis mislukt.");
}

if (!defined('ALS_BIBLIOTHEEK')) main($G, $cli);
