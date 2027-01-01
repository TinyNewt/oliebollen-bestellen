// Bestellingen aan de kraam: invoeren, klaar zetten en meegeven. Los van de online bestellingen en de administratie.
// Bewust in oud, eenvoudig JavaScript (ES5, zonder fetch/Promise) zodat de pagina ook op een oude tablet werkt.
(function () {
  var prodSig = '', D = null, cart = {}, paid = 0, got = 0, busy = false, pend = 0, errShown = false, page = 0, pages = 1, modalYes = null, toastT = 0, okT = 0, touchAt = 0, tx = 0, ty = 0, tEl = null;
  // pend: aantal acties onderweg (dan wordt het scherm niet door een verversing overschreven)
  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function p2(n) { return (n < 10 ? '0' : '') + n; }
  function hm(t) { var d = new Date((t + (D ? D.tzoff || 0 : 0)) * 1000); return p2(d.getUTCHours()) + ':' + p2(d.getUTCMinutes()); } // servertijd: de klok van een oude tablet loopt vaak fout
  function nowSrv() { return D ? D.now + (new Date().getTime() - got) / 1000 : new Date().getTime() / 1000; }
  function mins(t) { return Math.max(0, Math.floor((nowSrv() - t) / 60)); }
  function itemsTxt(l) { return l.map(function (i) { return '<b>' + i.qty + '</b> \u00d7 ' + esc(i.name); }).join(', '); }
  function hasCls(e, c) { return (' ' + e.className + ' ').indexOf(' ' + c + ' ') >= 0; }
  function setCls(e, c, on) { var r = (' ' + e.className + ' ').replace(' ' + c + ' ', ' ').replace(/^\s+|\s+$/g, ''); e.className = on ? (r ? r + ' ' : '') + c : r; }
  function beep() { try { if (navigator.vibrate) navigator.vibrate(80); } catch (e) {} }
  // Meldingen komen over het scherm heen (balk bovenin of venster), zodat de indeling niet verspringt.
  function say(t, good) { // '' haalt de balk weg; een fout blijft staan tot het weer goed gaat, een goed bericht verdwijnt na 3 seconden
    var e = $('toast'); clearTimeout(toastT); errShown = !!t && !good;
    if (!t) { e.hidden = true; return; }
    e.className = 'toast' + (good ? ' good' : ''); e.innerHTML = esc(t); e.hidden = false;
    if (good) toastT = setTimeout(function () { e.hidden = true; }, 3000);
  }
  function modal(html, cls, keepMs) {
    closeModal(); var b = document.createElement('div'); b.className = 'dlgback'; b.id = 'modal';
    b.innerHTML = '<div class="dlgbox ' + (cls || '') + '" role="dialog">' + html + '</div>'; document.body.appendChild(b);
    clearTimeout(okT); if (keepMs) okT = setTimeout(closeModal, keepMs);
  }
  function closeModal() { var b = $('modal'); clearTimeout(okT); modalYes = null; if (b) b.parentNode.removeChild(b); }
  function myes() { var f = modalYes; closeModal(); if (f) f(); }
  function ask(title, text, okText, yes) {
    modalYes = yes; modal('<h3>' + esc(title) + '</h3><p>' + esc(text) + '</p><button type="button" class="mb pri" data-onclick="myes()">' + esc(okText) + '</button><button type="button" class="mb dlgx" data-onclick="closeModal()">Annuleren</button>');
    modalYes = yes;
  }

  // Verzoek naar de server: cb(fout, antwoord)
  function api(p, b, cb) {
    var x = new XMLHttpRequest(), done = false;
    function end(err, j) { if (done) return; done = true; cb(err, j); }
    x.open('POST', 'api/kraam/' + p, true);
    x.setRequestHeader('Content-Type', 'application/json');
    try { x.timeout = 15000; } catch (e) {}
    x.onreadystatechange = function () {
      if (x.readyState !== 4) return;
      var j = {}; try { j = JSON.parse(x.responseText) || {}; } catch (e) {}
      if (x.status === 401) { location.reload(); return; } // sessie verlopen: inlogformulier
      if (x.status >= 200 && x.status < 300) end(null, j);
      else end(x.status ? (j.err || 'Er ging iets mis (' + x.status + ')') : 'Geen verbinding met de server', null);
    };
    x.ontimeout = function () { end('Geen verbinding met de server', null); };
    try { x.send(JSON.stringify(b || {})); } catch (e) { end('Geen verbinding met de server', null); }
  }

  function drawProds() {
    $('prods').innerHTML = D.products.map(function (p) {
      var q = cart[p.id] || 0, lf = p.left, soldout = lf !== null && lf !== undefined && lf <= 0, out = soldout || !!p.out, dis = out ? ' disabled' : '';
      return '<div class="pr2' + (out ? ' out' : '') + '"><div class="pn">' + esc(p.name).replace(/\//g, '/<wbr>') + '</div>' + (p.out ? '<div class="lf pz">Tijdelijk niet beschikbaar</div>' : (lf === null || lf === undefined ? '' : '<div class="lf' + (lf <= 5 ? ' lo' : '') + '">' + (soldout ? 'Uitverkocht' : 'nog ' + lf) + '</div>')) +
        '<div class="st"><button type="button" class="sec" data-onclick="chg(\'' + p.id + '\',-1)" aria-label="minder">\u2212</button><button type="button" class="v ' + (q ? '' : 'z') + '" id="q_' + p.id + '" data-onclick="num(\'' + p.id + '\')" aria-label="aantal invullen"' + dis + '>' + q + '</button><button type="button" data-onclick="chg(\'' + p.id + '\',1)" aria-label="meer"' + dis + '>+</button></div>' +
        '<div class="qk">' + (p.quick || []).map(function (n) { return '<button type="button" class="sec" data-onclick="chg(\'' + p.id + '\',' + n + ')"' + dis + '>+' + n + '</button>'; }).join('') + '</div></div>';
    }).join('');
    upd(); fitProds();
  }
  // Veel producten zonder scrollen: eerst ruim (naam boven de knoppen), past dat niet dan twee kolommen, past dat nog niet dan iets compacter.
  // Alle kaartjes even hoog (alleen in de kaartjesweergave): de hoogste bepaalt
  function eqProds(p) {
    var t = p.children, i, m = 0;
    for (i = 0; i < t.length; i++) t[i].style.height = '';
    if (!p.className) return;
    for (i = 0; i < t.length; i++) if (t[i].offsetHeight > m) m = t[i].offsetHeight;
    for (i = 0; i < t.length; i++) t[i].style.height = m + 'px';
  }
  function fitProds() {
    var p = $('prods'), g = document.querySelector('.kgrid'), steps = ['', 'd1', 'd2', 'd3'], i;
    if (!p) return; p.className = ''; eqProds(p); if (g) g.className = 'kgrid';
    if (!fixedMode()) { p.className = 'd1'; eqProds(p); return; } // telefoon: twee kolommen, de pagina scrolt gewoon
    i = 0;
    while (p.scrollHeight > p.clientHeight + 1 && i + 1 < steps.length) {
      i++; p.className = steps[i]; if (g) g.className = 'kgrid' + (steps[i] === 'd3' ? ' w' : ''); // laatste stap: drie kolommen, het formulier wordt breder
      eqProds(p);
    }
  }
  // Totaalbedrag: goedkoopste combinatie van staffels en losse stuks per groep (zelfde regels als de online bestelling)
  function bestCost(pc, d) {
    var n, D = [0], ks = [], k, i, best = null, c, q;
    pc = pc.slice().sort(function (a, b) { return b - a; }); n = pc.length;
    for (q in d) if (d.hasOwnProperty(q) && parseInt(q, 10) > 0) ks.push(parseInt(q, 10));
    for (k = 1; k <= n; k++) for (i = 0; i < ks.length; i++) {
      q = ks[i];
      if (k >= q && D[k - q] !== undefined) { c = D[k - q] + d[q]; if (D[k] === undefined || c < D[k]) D[k] = c; }
    }
    for (k = 0; k <= n; k++) {
      if (D[k] === undefined) continue;
      c = D[k]; for (i = k; i < n; i++) c += pc[i];
      if (best === null || c < best) best = c;
    }
    return best || 0;
  }
  function total() {
    var gr = {}, keys = [], i, j, p, n, t = 0, k;
    for (i = 0; i < D.products.length; i++) {
      p = D.products[i]; n = cart[p.id] || 0; if (n < 1) continue;
      if (!gr[p.g]) { gr[p.g] = { pc: [], d: p.deals || {} }; keys.push(p.g); }
      for (j = 0; j < n; j++) gr[p.g].pc.push(p.price || 0);
    }
    for (k = 0; k < keys.length; k++) t += bestCost(gr[keys[k]].pc, gr[keys[k]].d);
    return t;
  }
  function eur(c) { return '\u20ac ' + (c / 100).toFixed(2).replace('.', ','); }
  function upd() {
    var any = false, tv = $('ttv');
    D.products.forEach(function (p) { var e = $('q_' + p.id); if (e) { e.firstChild ? e.firstChild.nodeValue = cart[p.id] || 0 : e.appendChild(document.createTextNode(cart[p.id] || 0)); e.className = 'v ' + (cart[p.id] ? '' : 'z'); } });
    for (var k in cart) if (cart.hasOwnProperty(k) && cart[k] > 0) any = true;
    $('save').disabled = !any;
    if (tv) tv.firstChild ? tv.firstChild.nodeValue = eur(total()) : tv.appendChild(document.createTextNode(eur(total())));
    setCls($('tt'), 'z', !any);
    setCls($('p0'), 'on', !paid); setCls($('p1'), 'on', !!paid);
  }
  // Aantal invullen met een nummertoetsenbord (zoals een pinautomaat: 1 linksboven, onderaan wissen, 0 en OK)
  var kpId = '', kpVal = '';
  function kpDraw() { var e = $('kpd'); if (!e) return; e.innerHTML = kpVal === '' ? '0' : kpVal; e.className = 'kpd' + (kpVal === '' ? ' z' : ''); }
  function maxVoor(id) { // hoeveel er van dit product nog besteld kan worden: 0 als het even niet beschikbaar of uitverkocht is, 999 als er geen voorraad wordt bijgehouden
    var i, p; for (i = 0; i < D.products.length; i++) { p = D.products[i]; if (p.id === id) { if (p.out) return 0; if (p.left !== null && p.left !== undefined) return Math.max(0, p.left); } } return 999;
  }
  function num(id) {
    var name = id, i, keys = [1, 2, 3, 4, 5, 6, 7, 8, 9], h = '';
    if (maxVoor(id) <= 0) return; // even niet beschikbaar of uitverkocht: ook geen aantal intikken
    for (i = 0; i < D.products.length; i++) if (D.products[i].id === id) name = D.products[i].name;
    kpId = id; kpVal = '';
    for (i = 0; i < keys.length; i++) h += '<button type="button" class="kp" data-onclick="kd(' + keys[i] + ')">' + keys[i] + '</button>';
    h += '<button type="button" class="kp bk" data-onclick="kback()" aria-label="wissen">\u232b</button><button type="button" class="kp" data-onclick="kd(0)">0</button><button type="button" class="kp ok" data-onclick="kok()">OK</button>';
    modal('<h3>' + esc(name) + '</h3><div class="kpn">' + (cart[id] ? 'nu ' + cart[id] : 'nog niets') + '</div><div class="kpd z" id="kpd">0</div><div class="kpg">' + h + '</div><button type="button" class="mb dlgx" data-onclick="closeModal()">Annuleren</button>', 'kpbox');
  }
  function kd(d) { if (kpVal.length >= 3) return; kpVal = kpVal === '0' ? String(d) : kpVal + d; kpDraw(); }
  function kback() { kpVal = kpVal.slice(0, -1); kpDraw(); }
  function kok() {
    if (kpVal !== '') { var n = Math.min(parseInt(kpVal, 10) || 0, maxVoor(kpId)); if (n) cart[kpId] = n; else delete cart[kpId]; upd(); }
    closeModal();
  }
  function chg(id, n) { var mx = 999; if (D) D.products.forEach(function (p) { if (p.id === id) { if (p.out) mx = 0; else if (p.left !== null && p.left !== undefined) mx = Math.max(0, p.left); } }); cart[id] = Math.max(0, Math.min(mx, (cart[id] || 0) + n)); if (D && mx < 999 && (cart[id] || 0) >= mx && n > 0) say('Meer is er niet op voorraad.', true); if (!cart[id]) delete cart[id]; upd(); }
  function setPaid(v) { paid = v ? 1 : 0; upd(); }
  function pauze(id, v) { // product tijdelijk wel/niet beschikbaar voor alle kraamschermen; wat al in het bestelmandje zit gaat eruit
    D.products.forEach(function (p) { if (p.id === id) p.out = v; }); if (v) delete cart[id]; drawProds(); drawPauze();
    api('out', { id: id, out: v }, function (err) { if (err) say(err); load(); });
  }
  // Venster "Beschikbaarheid": producten even wel/niet bestelbaar zetten (niet meer per product in de lijst, dat was verwarrend)
  function drawPauze() {
    var b = $('pzBox'); if (!b || !D) return;
    b.innerHTML = D.products.map(function (p) {
      var lf = p.left, sold = lf !== null && lf !== undefined && lf <= 0;
      return '<div class="pzr' + (p.out ? ' uit' : '') + '"><div class="pzn">' + esc(p.name) + (sold ? ' <span class="muted">(uitverkocht)</span>' : '') + '</div><button type="button" class="pzt' + (p.out ? ' uit' : '') + '" data-onclick="pauze(\'' + p.id + '\',' + (p.out ? 0 : 1) + ')">' + (p.out ? 'Niet beschikbaar' : 'Beschikbaar') + '</button></div>';
    }).join('');
  }
  function showPauze() {
    if (!D) return;
    modal('<h3>Beschikbaarheid</h3><p class="muted">Zet een product even uit als het tijdelijk niet te bestellen is. Dit geldt voor alle kraamschermen. Tik nog een keer om het weer te zetten.</p><div id="pzBox"></div><button type="button" class="mb dlgx" data-onclick="closeModal()">Sluiten</button>', 'pzm');
    drawPauze();
  }
  function clearCart() { cart = {}; upd(); }
  function save() {
    if (busy || !D) return;
    var items = []; for (var id in cart) if (cart.hasOwnProperty(id)) items.push({ id: id, qty: cart[id] });
    if (!items.length) return;
    busy = true; $('save').disabled = true;
    api('add', { items: items, paid: paid, printer: myPrinter() }, function (err, r) {
      busy = false;
      if (err) { say(err); upd(); return; }
      beep(); cart = {}; paid = 0; upd();
      modal('<div class="t">Opgeslagen. Geef de klant het nummer:</div><div class="n">' + r.order.n + '</div><div class="t">' + itemsTxt(r.order.items) + ' \u00b7 ' + (r.order.paid ? 'betaald' : 'nog afrekenen') + '</div>' + (D.print ? '<div class="t">De bon wordt geprint.</div>' : '') + '<button type="button" class="mb" data-onclick="closeModal()">OK</button>', 'okbox', 9000);
      D.orders.push(r.order); drawList(); // meteen in de lijst, de verversing erna controleert alleen
      load();
    });
  }
  function card(o) {
    var rd = o.st === 'ready';
    return '<div class="ko ' + (rd ? 'rd' : '') + (o.snel ? ' sn' : '') + '"><div class="h"><span class="kn">' + o.n + '</span>' +
      '<button type="button" class="bd p' + o.paid + '" data-onclick="askPaid(' + o.id + ')">' + (o.paid ? 'Betaald' : 'Nog afrekenen') + '</button><span class="pr p' + o.paid + '">' + eur(o.total || 0) + '</span></div>' +
      '<div class="inf"><div class="it">' + itemsTxt(o.items) + '</div>' +
      '<div class="mt ' + (!rd && mins(o.created) >= 10 ? 'late' : '') + '">' + (rd ? 'Klaar sinds ' + hm(o.ready_at) + ' (' + mins(o.ready_at) + ' min)' : 'Besteld ' + hm(o.created) + ' \u00b7 wacht ' + mins(o.created) + ' min') + '</div></div>' +
      '<div class="bt">' +
      (rd ? '<button type="button" class="go" data-onclick="give(' + o.id + ')">Meegegeven</button><button type="button" class="sec" data-onclick="act(\'back\',' + o.id + ')">Terug</button>'
        : '<button type="button" class="go" data-onclick="act(\'ready\',' + o.id + ')">Klaar</button><button type="button" class="sec del" data-onclick="rm(' + o.id + ',\'' + o.n + '\')" aria-label="Verwijderen"><span class="tx">Verwijderen</span><span class="x">\u2715</span></button>') + '</div></div>';
  }
  // Bonprinter van dit apparaat: bij een enkele printer (of geen naam) verandert er niets. Zijn er twee of meer bekend, dan staat er een klein knopje met de gekozen printer en kiest u er een. De keuze blijft op dit apparaat bewaard.
  function myPrinter() { try { return (window.localStorage.getItem('kraam_printer') || '').slice(0, 30); } catch (e) { return ''; } }
  function setPrinter(n) { try { if (n) window.localStorage.setItem('kraam_printer', n); else window.localStorage.removeItem('kraam_printer'); } catch (e) {} closeModal(); if (D) drawPrint(); }
  function printers() { return (D && D.printers) || []; }
  function printState() { // {ok, err, name}: hoe staat het met de printer van dit apparaat
    var n = myPrinter(), l = printers(), i;
    if (n) { for (i = 0; i < l.length; i++) if (l[i].name === n) return { ok: !!l[i].ok, err: l[i].err || '', name: n }; return { ok: false, err: '', name: n }; }
    return { ok: !!D.print_ok, err: D.print_err || '', name: '' };
  }
  function drawKlant() { // melding als het klantscherm (de nummers voor de klanten) geen verbinding meer heeft
    var e = $('ksw'); if (!e) return;
    e.hidden = !D.klant_off; e.innerHTML = D.klant_off ? 'Klantscherm geen verbinding' + (D.klant_min > 1 ? ' (' + D.klant_min + ' min)' : '') : '';
  }
  function drawPrint() { // status van de bonnenprinter: een knopje in de balk bovenin, tikken geeft uitleg
    var e = $('pw'); if (!e) return;
    var st = D.print ? printState() : { ok: true, err: '', name: '' }, multi = D.print && printers().length > 1, t = '', who = st.name ? ' "' + st.name + '"' : '';
    if (D.print && !st.ok) t = 'Bonnenprinter' + who + ' niet verbonden'; else if (D.print && st.err) t = 'Bonnenprinter' + who + ' meldt een fout';
    else if (multi) t = 'Printer: ' + (st.name || 'automatisch');
    e.className = 'pwb' + (t && D.print && (!st.ok || st.err) ? '' : ' calm');
    e.hidden = !t; e.innerHTML = esc(t);
  }
  function printInfo() {
    var st = printState(), l = printers(), n = myPrinter(), h, i;
    if (l.length > 1) {
      h = '<h3>Bonnenprinter van dit apparaat</h3><p class="muted">Bonnen van bestellingen die u hier invoert komen op deze printer.</p>' +
        '<button type="button" class="mb' + (n ? '' : ' pri') + '" data-onclick="setPrinter(\'\')">Automatisch (de eerste die vrij is)</button>';
      for (i = 0; i < l.length; i++) h += '<button type="button" class="mb' + (n === l[i].name ? ' pri' : '') + '" data-onclick="setPrinter(' + i + ')">' + esc(l[i].name) + (l[i].ok ? '' : ' (niet verbonden)') + '</button>';
      if (!st.ok || st.err) h += '<p>' + (!st.ok ? 'Deze printer is niet verbonden. Controleer of hij aan staat en internet heeft. Bestellingen invoeren kan gewoon, de bonnen komen later.' : 'De printer meldt: ' + esc(st.err)) + '</p>';
      modal(h + '<button type="button" class="mb dlgx" data-onclick="closeModal()">Sluiten</button>');
      return;
    }
    modal('<h3>Bonnenprinter</h3><p>' + (!st.ok ? 'De bonnenprinter is niet verbonden. Controleer of de Raspberry Pi aan staat en internet heeft. Bestellingen invoeren kan gewoon, de bonnen komen later.' : 'De printer meldt: ' + esc(st.err)) + '</p><button type="button" class="mb" data-onclick="closeModal()">OK</button>');
  }
  function pickPrinter(i) { var l = printers(); setPrinter(i === '' || !l[i] ? '' : l[i].name); }
  // Bonnen van vandaag terugkijken (ook afgehandelde), zoeken op bonnummer, bon nog eens printen of terugzetten
  var BL = [], bq = '', bseq = 0, bT = null;
  function bonSt(o) {
    if (o.st === 'done') return 'meegegeven ' + hm(o.done_at);
    if (o.st === 'removed') return 'verwijderd ' + hm(o.done_at);
    if (o.st === 'ready') return 'klaar sinds ' + hm(o.ready_at);
    return 'besteld ' + hm(o.created) + ', nog niet klaar';
  }
  function bonRows() {
    return BL.length ? BL.map(function (o) {
      return '<div class="rc"><span><span class="rn">' + o.n + '</span>' + itemsTxt(o.items) + ' <span class="muted">(' + bonSt(o) + ')</span></span><button type="button" class="sec" data-onclick="bonView(' + o.id + ')">Bon</button></div>';
    }).join('') : '<div class="empty2">' + (bq ? 'Geen bon met dit nummer vandaag.' : 'Nog geen bonnen vandaag.') + '</div>';
  }
  function bonLoad(q) {
    var n = ++bseq; bq = q;
    api('list', { q: q }, function (err, r) {
      if (n !== bseq) return; // een nieuwere zoekopdracht is onderweg
      var b = $('bnBox'); if (!b) return;
      if (err) { b.innerHTML = '<div class="empty2">' + esc(err) + '</div>'; return; }
      BL = r.orders || []; b.innerHTML = bonRows();
    });
  }
  function showRecent() {
    BL = []; bq = '';
    modal('<h3>Bonnen van vandaag</h3><input type="text" id="bq" class="bqi" inputmode="numeric" autocomplete="off" placeholder="Zoek op bonnummer, bijvoorbeeld K12 of S3"><div id="bnBox" class="bnb"><div class="empty2">Laden...</div></div><button type="button" class="mb dlgx" data-onclick="closeModal()">Sluiten</button>', 'bnm');
    bonLoad('');
  }
  function bonBack() { var q = bq; showRecent(); var i = $('bq'); if (i && q) { i.value = q; bonLoad(q); } }
  function bonView(id) {
    var o = null, i; for (i = 0; i < BL.length; i++) if (BL[i].id === id) o = BL[i];
    if (!o) return;
    modal('<h3>Bon ' + o.n + '</h3><div class="bnv"><div class="muted">Besteld om ' + hm(o.created) + ' \u00b7 ' + bonSt(o) + '</div><ul>' + o.items.map(function (l) { return '<li><b>' + l.qty + '</b> \u00d7 ' + esc(l.name) + '</li>'; }).join('') + '</ul><div>Totaal <b>' + eur(o.total || 0) + '</b> \u00b7 ' + (o.paid ? 'betaald' : 'nog af te rekenen') + '</div></div>' +
      (D && D.print && o.st !== 'removed' ? '<button type="button" class="mb pri" data-onclick="bonPrint(' + o.id + ')">Bon opnieuw printen</button>' : '') +
      (o.st === 'done' || o.st === 'removed' ? '<button type="button" class="mb" data-onclick="bonRestore(' + o.id + ')">Terugzetten bij Lopend</button>' : '') +
      '<button type="button" class="mb dlgx" data-onclick="bonBack()">Terug naar de lijst</button>', 'bnm');
  }
  function bonPrint(id) { api('print', { id: id, printer: myPrinter() }, function (err) { if (err) say(err); else { beep(); say('De bon wordt geprint.', true); } }); }
  function bonRestore(id) { closeModal(); act('restore', id); }
  function fixedMode() { return (window.innerWidth || document.documentElement.clientWidth) >= 740; } // gelijk aan de tabletindeling in kraam.css
  function drawList() {
    var l = D.orders, open = l.filter(function (o) { return o.st === 'open'; }), rd = l.filter(function (o) { return o.st === 'ready'; });
    var all = rd.concat(open), // wat klaar is staat vooraan: die klanten wachten bij het loket
       box = $('list'), cards = all.map(card), i, k, rows, top, bottom, H, kids, first = 0, pg = [];
    $('cnt').innerHTML = l.length ? '<span class="cl">(' + open.length + ' te maken, ' + rd.length + ' klaar)</span><span class="cs">(' + l.length + ')</span>' : '';
    if (!all.length) { box.innerHTML = '<div class="empty2">Niets openstaand.</div>'; pages = 1; page = 0; drawPager(); }
    else if (!fixedMode()) { box.className = ''; box.innerHTML = cards.join(''); pages = 1; page = 0; drawPager(); }
    else {
      // Op de tablet scrolt de lijst niet: alles wat niet past komt op een volgende pagina. Eerst alles neerzetten om te meten, dan alleen de huidige pagina tonen.
      k = box.clientWidth; box.className = k < 520 ? 'narrow' : k < 560 ? 'tiny' : ''; // smal: Verwijderen wordt een kruisje; heel smal (staande tablet): knoppen onder de inhoud
      box.innerHTML = cards.join(''); kids = box.children; H = box.clientHeight; top = kids[0].offsetTop;
      for (i = 0; i < kids.length; i++) {
        bottom = kids[i].offsetTop + kids[i].offsetHeight;
        if (bottom - top > H && kids[i].offsetTop > top) { // past niet meer: nieuwe pagina vanaf het begin van deze rij
          k = i; while (k > first && kids[k - 1].offsetTop === kids[i].offsetTop) k--;
          if (k > first) { pg.push([first, k]); first = k; top = kids[k].offsetTop; }
        }
      }
      pg.push([first, kids.length]); pages = pg.length; if (page >= pages) page = pages - 1;
      box.innerHTML = cards.slice(pg[page][0], pg[page][1]).join(''); drawPager();
    }
  }
  function drawPager() {
    $('pg').innerHTML = pages > 1 ? '<button type="button" class="sec" data-onclick="pgGo(-1)" aria-label="vorige">&lsaquo;</button><span>' + (page + 1) + ' / ' + pages + '</span><button type="button" class="sec" data-onclick="pgGo(1)" aria-label="volgende">&rsaquo;</button>' : '';
  }
  function pgGo(n) { page = (page + n + pages) % pages; drawList(); }
  function load() {
    if (pend) return;
    api('data', {}, function (err, d) {
      if (pend) return;
      if (err) { say(err); return; }
      if (errShown) say('');
      D = d; got = new Date().getTime();
      var psig = D.products.map(function (p) { return p.id + ':' + p.left + ':' + p.out; }).join(','); // voorraad veranderd: knoppen opnieuw tekenen
      if (!$('prods').firstChild || D.products.length !== $('prods').children.length || psig !== prodSig) { prodSig = psig; drawProds(); drawPauze(); }
      drawList(); drawPrint(); drawKlant(); $('upd').innerHTML = 'Bijgewerkt ' + hm(D.now);
      var w = $('wt'); if (D.wacht && D.wacht.on) { w.firstChild ? w.firstChild.nodeValue = 'Wachttijd ca. ' + D.wacht.min + ' min' : w.appendChild(document.createTextNode('Wachttijd ca. ' + D.wacht.min + ' min')); w.hidden = false; } else w.hidden = true;
    });
  }
  // Knoppen reageren meteen: het scherm wordt direct aangepast en de server volgt. Gaat het mis, dan wordt het oude scherm teruggezet.
  function optimistic(a, id) {
    var i = -1, o, t = Math.floor(nowSrv());
    for (var k = 0; k < D.orders.length; k++) if (D.orders[k].id === id) i = k;
    if (i < 0) return false;
    o = D.orders[i];
    if (a === 'ready' && o.st === 'open') { o.st = 'ready'; o.ready_at = t; }
    else if (a === 'back' && o.st === 'ready') { o.st = 'open'; o.ready_at = 0; }
    else if (a === 'done' || a === 'remove') { D.orders.splice(i, 1); o.st = a === 'done' ? 'done' : 'removed'; o.done_at = t; }
    else return false;
    return true;
  }
  function act(a, id) {
    if (!D || (busy && a === 'restore')) return;
    var snap = JSON.stringify({ o: D.orders }), fast = optimistic(a, id);
    if (fast) { drawList(); beep(); say(''); } else busy = true;
    pend++;
    api(a, { id: id }, function (err) {
      pend--; busy = false;
      if (err) { if (fast) { var s = JSON.parse(snap); D.orders = s.o; drawList(); } say(err); }
      else if (!fast) { beep(); say(''); }
      if (!pend) load();
    });
  }
  // Meegegeven: onbetaald = bedrag groot in beeld voor de Zettle, betaald = melding dat het mee mag
  function give(id) {
    var o = null, k;
    for (k = 0; k < D.orders.length; k++) if (D.orders[k].id === id) o = D.orders[k];
    if (!o) return;
    if (o.paid) {
      act('done', id);
      modal('<div class="t">' + o.n + ' is al betaald</div><div class="n">\u2713</div><div class="t">Mag meegegeven worden.</div><div class="t">' + itemsTxt(o.items) + '</div><button type="button" class="mb" data-onclick="closeModal()">OK</button>', 'okbox', 5000);
      return;
    }
    modal('<h3>' + o.n + ' nog afrekenen</h3><div class="amt">' + eur(o.total || 0) + '</div><p>Tik dit bedrag in op de Zettle. ' + itemsTxt(o.items) + '</p><button type="button" class="mb pri" data-onclick="myes()">Betaald, meegeven</button><button type="button" class="mb dlgx" data-onclick="closeModal()">Annuleren</button>', 'amtbox');
    modalYes = function () { togglePaid(id, 1); act('done', id); };
  }
  // Betaald en nog afrekenen wisselen alleen na bevestiging (een misser met de vinger kost anders geld)
  function askPaid(id) {
    var o = null, k;
    for (k = 0; k < D.orders.length; k++) if (D.orders[k].id === id) o = D.orders[k];
    if (!o) return;
    if (o.paid) ask(o.n + ' weer op nog afrekenen zetten?', 'Deze bestelling staat nu als betaald.', 'Ja, nog afrekenen', function () { togglePaid(id, 0); });
    else ask(o.n + ' op betaald zetten?', 'Bedrag: ' + eur(o.total || 0) + '. Zet dit alleen op betaald als het bedrag is afgerekend.', 'Ja, betaald', function () { togglePaid(id, 1); });
  }
  function togglePaid(id, v) {
    var o = null; for (var k = 0; k < D.orders.length; k++) if (D.orders[k].id === id) o = D.orders[k];
    if (!o) return; var was = o.paid; o.paid = v; drawList(); pend++;
    api('paid', { id: id, paid: v }, function (err) { pend--; if (err) { o.paid = was; drawList(); say(err); } if (!pend) load(); });
  }
  function rm(id, nr) { ask(nr + ' verwijderen?', 'De bestelling verdwijnt van het kijkscherm. Gebruik dit als de klant is weggelopen of de bestelling niet doorgaat.', 'Ja, verwijderen', function () { act('remove', id); }); }
  function logout() { var x = new XMLHttpRequest(); x.open('POST', 'api/logout', true); x.onreadystatechange = function () { if (x.readyState === 4) location.reload(); }; try { x.send(); } catch (e) { location.reload(); } }

  var F = { pauze: pauze, showPauze: showPauze, askPaid: askPaid, give: give, num: num, kd: kd, kback: kback, kok: kok, closeModal: closeModal, myes: myes, printInfo: printInfo, setPrinter: pickPrinter, showRecent: showRecent, bonView: bonView, bonBack: bonBack, bonPrint: bonPrint, bonRestore: bonRestore, pgGo: pgGo, chg: chg, setPaid: setPaid, clearCart: clearCart, save: save, act: act, rm: rm, togglePaid: togglePaid, logout: logout };
  // Klikken zonder inline-script (strenge CSP): data-onclick="naam(1,'tekst')" roept een van de functies hierboven aan. Er wordt niets geevalueerd.
  function run(code) {
    var m = /^([A-Za-z]+)\((.*)\)$/.exec(code); if (!m || !F[m[1]]) return;
    var args = [], re = /'([^']*)'|(-?\d+)/g, a;
    while ((a = re.exec(m[2]))) args.push(a[1] != null ? a[1] : +a[2]);
    F[m[1]].apply(null, args);
  }
  function target(e) { while (e && e !== document) { if (e.getAttribute && e.getAttribute('data-onclick') && !e.disabled) return e; e = e.parentNode; } return null; }
  // Op een aanraakscherm direct bij loslaten uitvoeren (anders wacht een oude browser tot 300 ms op een dubbeltik); de klik die daarna komt wordt genegeerd.
  document.addEventListener('touchstart', function (ev) { var t = ev.touches && ev.touches[0]; if (!t || ev.touches.length > 1) { tEl = null; return; } tx = t.clientX; ty = t.clientY; tEl = target(ev.target); }, false);
  document.addEventListener('touchend', function (ev) {
    var t = ev.changedTouches && ev.changedTouches[0]; if (!t || !tEl) return;
    var el = tEl; tEl = null;
    if (Math.abs(t.clientX - tx) > 10 || Math.abs(t.clientY - ty) > 10) return; // dat was scrollen
    if (target(ev.target) !== el) return;
    ev.preventDefault(); touchAt = new Date().getTime(); run(el.getAttribute('data-onclick'));
  }, false);
  document.addEventListener('click', function (ev) {
    if (new Date().getTime() - touchAt < 800) { ev.preventDefault(); return; }
    var el = target(ev.target); if (el) { ev.preventDefault(); run(el.getAttribute('data-onclick')); }
  }, false);

  document.addEventListener('input', function (ev) { var t = ev.target; if (t && t.id === 'bq') { clearTimeout(bT); bT = setTimeout(function () { bonLoad(t.value); }, 250); } }, false);
  window.addEventListener('resize', function () { if (D) { fitProds(); drawList(); } }, false);
  window.addEventListener('orientationchange', function () { setTimeout(function () { if (D) { fitProds(); drawList(); } }, 300); }, false);
  load();
  setInterval(function () { if (!busy && !document.hidden) load(); }, 5000);
  document.addEventListener('visibilitychange', function () { if (!document.hidden) load(); }, false);
})();
