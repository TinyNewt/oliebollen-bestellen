<?php
// Maakt de factuur als echte PDF (met FPDF, map fpdf/). Wordt geladen door api.php.
function pdfT($s) { // UTF-8 → Windows-1252 voor de standaardlettertypes (€ en dergelijke blijven behouden)
    $s = str_replace(["\u{2212}", "\u{2013}", "\u{00B7}"], ['-', '-', '-'], (string)$s);
    $r = function_exists('iconv') ? @iconv('UTF-8', 'windows-1252//TRANSLIT//IGNORE', $s) : false;
    return $r !== false ? $r : utf8_decode($s);
}
// Logo ophalen: eigen bestand logo.png/.jpg/.gif/.webp in de map, of INVOICE_LOGO (internetadres; wordt een dag onthouden in data/)
function pdfLogo() {
    $dir = dirname(__DIR__);
    if (INVOICE_LOGO !== '' && preg_match('#^https?://#i', INVOICE_LOGO)) {
        $key = $dir . '/data/logo-cache-' . substr(md5(INVOICE_LOGO), 0, 10);
        $have = glob($key . '.*') ?: [];
        if (!$have || filemtime($have[0]) < time() - 86400) {
            $img = @file_get_contents(INVOICE_LOGO, false, stream_context_create(['http' => ['timeout' => 4, 'user_agent' => 'Mozilla/5.0'], 'ssl' => ['verify_peer' => true]]));
            $info = $img ? @getimagesizefromstring($img) : false;
            $ext = $info ? [1 => 'gif', 2 => 'jpg', 3 => 'png', 18 => 'webp'][$info[2]] ?? '' : '';
            if ($ext) { foreach ($have as $o) @unlink($o); @file_put_contents($key . '.' . $ext, $img); $have = [$key . '.' . $ext]; }
        }
        return $have[0] ?? null;
    }
    foreach (['png', 'jpg', 'jpeg', 'gif', 'webp'] as $e) if (is_file($dir . '/logo.' . $e)) return $dir . '/logo.' . $e;
    return null;
}
// $d: no, date, orderId, pickup, ref, buyer[], seller[], lines[[qty,name,price,total]], disc[[label,amount]], excl, vatRate, vat, total, status, statusRed, qr (png-bytes of null), logo (pad of null), payUrl
function invoicePdf($d) {
    require_once __DIR__ . '/fpdf/fpdf.php';
    $p = new FPDF('P', 'mm', 'A4'); $p->SetMargins(18, 16, 18); $p->SetAutoPageBreak(true, 16); $p->AddPage();
    $ti = $d['title'] ?? 'Factuur'; $p->SetTitle(pdfT($ti . ' ' . $d['no']));
    $W = 174; // 210 - 2*18
    // Koptekst: titel links, logo rechts
    $p->SetFont('Helvetica', 'B', 24); $p->SetTextColor(168, 22, 27); $p->Cell(100, 12, pdfT($ti), 0, 1);
    if (!empty($d['logo'])) {
        $sz = @getimagesize($d['logo']);
        if ($sz && $sz[0] > 0 && $sz[1] > 0) { $h = 22; $w = $h * $sz[0] / $sz[1]; if ($w > 62) { $w = 62; $h = $w * $sz[1] / $sz[0]; }
            try { $p->Image($d['logo'], 18 + $W - $w, 16, $w, $h); } catch (Throwable $e) {} }
    }
    $p->SetTextColor(34, 34, 34); $p->SetFont('Helvetica', '', 10.5);
    $meta = [[($ti === 'Factuur' ? 'Factuurnummer: ' : 'Nummer: '), $d['no']], [($ti === 'Factuur' ? 'Factuurdatum: ' : 'Datum: '), $d['date']], ['Bestelling: ', '#' . $d['orderId'] . ' - afhalen ' . $d['pickup']]];
    if ($d['ref'] !== '') $meta[] = ['Uw referentie: ', $d['ref']];
    foreach ($meta as $m) { $p->SetFont('Helvetica', '', 10.5); $p->Cell($p->GetStringWidth(pdfT($m[0])) + 0.5, 5.5, pdfT($m[0])); $p->SetFont('Helvetica', 'B', 10.5); $p->Cell(0, 5.5, pdfT($m[1]), 0, 1); }
    // Adressen
    $y0 = max($p->GetY() + 8, 52); $p->SetY($y0);
    $col = function ($x, $label, $lines) use ($p, $y0) {
        $p->SetXY($x, $y0); $p->SetFont('Helvetica', '', 8.5); $p->SetTextColor(119, 119, 119); $p->Cell(80, 4.5, pdfT($label), 0, 1);
        $p->SetTextColor(34, 34, 34); $first = true;
        foreach ($lines as $l) { $p->SetX($x); $p->SetFont('Helvetica', $first ? 'B' : '', 10.5); $p->Cell(80, 5.3, pdfT($l), 0, 1); $first = false; }
        return $p->GetY();
    };
    $y1 = $col(18, 'Factuur aan', $d['buyer']); $y2 = $col(112, 'Van', $d['seller']);
    $p->SetY(max($y1, $y2) + 9);
    // Regels
    $cw = [18, 88, 34, 34]; // aantal, omschrijving, prijs, bedrag = 174
    $p->SetFont('Helvetica', 'B', 9.5);
    foreach (['Aantal', 'Omschrijving', 'Prijs per stuk', 'Bedrag'] as $i => $t) $p->Cell($cw[$i], 7, pdfT($t), 0, 0, ($i === 1) ? 'L' : 'R');
    $p->Ln(7); $p->SetDrawColor(51, 51, 51); $p->SetLineWidth(0.5); $p->Line(18, $p->GetY(), 18 + $W, $p->GetY()); $p->SetLineWidth(0.2); $p->SetDrawColor(210, 210, 210);
    $p->SetFont('Helvetica', '', 10.5);
    $row = function ($a, $b, $c, $e) use ($p, $cw) {
        $p->Cell($cw[0] - 3, 7.5, pdfT($a), 0, 0, 'R'); $p->Cell(3, 7.5, ''); $p->Cell($cw[1], 7.5, pdfT($b)); $p->Cell($cw[2], 7.5, pdfT($c), 0, 0, 'R'); $p->Cell($cw[3], 7.5, pdfT($e), 0, 1, 'R');
        $p->Line(18, $p->GetY(), 18 + 174, $p->GetY());
    };
    foreach ($d['lines'] as $l) $row($l[0], $l[1], $l[2], $l[3]);
    foreach ($d['disc'] as $k) $row('', $k[0], '', ($d['discSign'] ?? '-') . $k[1]);
    $p->Ln(2); $p->SetFont('Helvetica', '', 9);
    $sum = function ($lab, $val, $bold = false) use ($p, $cw) {
        $p->SetFont('Helvetica', $bold ? 'B' : '', $bold ? 11 : 9);
        $p->Cell($cw[0] + $cw[1] + $cw[2], $bold ? 8 : 5.5, pdfT($lab), 0, 0, 'R'); $p->Cell($cw[3], $bold ? 8 : 5.5, pdfT($val), 0, 1, 'R');
    };
    $sum('Totaal excl. BTW', $d['excl']); $sum('BTW ' . $d['vatRate'] . '%', $d['vat']);
    $p->SetDrawColor(51, 51, 51); $p->SetLineWidth(0.5); $p->Line(18, $p->GetY() + 1, 18 + $W, $p->GetY() + 1); $p->SetLineWidth(0.2); $p->Ln(1.5);
    $sum('Totaal incl. BTW', $d['total'], true);
    $p->SetFont('Helvetica', '', 8); $p->SetTextColor(119, 119, 119); $p->Cell(0, 5, pdfT('Prijzen en bedragen in de tabel zijn inclusief BTW.'), 0, 1);
    // Status
    $p->Ln(5); if ($d['statusRed']) $p->SetTextColor(168, 22, 27); else $p->SetTextColor(34, 34, 34);
    $p->SetFont('Helvetica', '', 10.5); $p->MultiCell(0, 5.5, pdfT($d['status']), 0, 'L');
    if (!empty($d['payUrl'])) { $p->SetTextColor(0, 0, 160); $p->SetFont('Helvetica', 'U', 9.5); $p->Cell(0, 6, pdfT('Online betalen: ' . $d['payUrl']), 0, 1, 'L', false, $d['payUrl']); }
    // QR-code voor het afhalen
    if (!empty($d['qr'])) {
        if ($p->GetY() > 215) $p->AddPage();
        $y = $p->GetY() + 6; $p->SetDrawColor(204, 204, 204); $p->Line(18, $y, 18 + $W, $y); $y += 5;
        $tmp = tempnam(sys_get_temp_dir(), 'qr') ; $png = $tmp . '.png'; @rename($tmp, $png); file_put_contents($png, $d['qr']);
        try { $p->Image($png, 18, $y, 38, 38); } catch (Throwable $e) {} @unlink($png);
        $p->SetTextColor(34, 34, 34); $p->SetXY(62, $y + 8); $p->SetFont('Helvetica', 'B', 10.5); $p->MultiCell(0, 5.5, pdfT('Afhalen: ' . $d['pickup']), 0, 'L');
        $p->SetX(62); $p->SetFont('Helvetica', '', 10.5); $p->MultiCell(0, 5.5, pdfT("Afhaaladres: " . PICKUP_LOCATION . "\nLaat bij het afhalen deze QR-code zien."), 0, 'L');
    }
    return $p->Output('S');
}
