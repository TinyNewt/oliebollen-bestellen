// Kijkscherm /kijkscherm: alleen lezen, zonder aanraking. Bewust in oud, eenvoudig JavaScript (ES5) voor een oude tablet.
// De tijd komt van de server (de klok van een oude tablet loopt vaak fout); elke 10 seconden wordt vernieuwd.
(function () {
  var $ = function (id) { return document.getElementById(id); };
  var KEY = (location.search.match(/[?&]key=([^&]*)/) || [])[1] || '';
  var DOW = ['zondag', 'maandag', 'dinsdag', 'woensdag', 'donderdag', 'vrijdag', 'zaterdag'];
  var MON = ['januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus', 'september', 'oktober', 'november', 'december'];
  var START = new Date().getTime(), D = null, got = 0, lastOk = 0, errMsg = '', sig = '';
  function offBar(el) { // de melding ligt precies over de bovenbalk heen en schuift dus niets op
    var t = document.querySelector('.top'), h = t ? t.offsetHeight : 0;
    if (h) { el.style.height = h + 'px'; el.style.lineHeight = h + 'px'; el.style.padding = '0 2vw'; el.style.overflow = 'hidden'; el.style.whiteSpace = 'nowrap'; }
  }

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function p2(n) { return (n < 10 ? '0' : '') + n; }
  function dayName(d) { var a = d.split('-'), t = new Date(Date.UTC(+a[0], +a[1] - 1, +a[2], 12)); return DOW[t.getUTCDay()] + ' ' + (+a[2]) + ' ' + MON[+a[1] - 1]; }
  function slotTxt(s) { return String(s).replace(/(\d{1,2})\.(\d{2})/g, '$1:$2'); }
  function slotMin(s) { var m = String(s).match(/(\d{1,2})[.:](\d{2})(?:\D+(\d{1,2})[.:](\d{2}))?/); if (!m) return [99999, 99999]; var a = (+m[1]) * 60 + (+m[2]); return [a, m[3] ? (+m[3]) * 60 + (+m[4]) : a + 15]; }
  function serverNow() { return D ? new Date((D.now + D.tzoff + (new Date().getTime() - got) / 1000) * 1000) : null; } // lees met getUTC...
  function hhmm(t) { return p2(t.getUTCHours()) + ':' + p2(t.getUTCMinutes()); }

  function get() {
    var x = new XMLHttpRequest();
    x.open('GET', 'api/kijkscherm/data' + (KEY ? '?key=' + KEY : ''), true);
    x.timeout = 8000;
    x.onreadystatechange = function () {
      if (x.readyState !== 4) return;
      var j = null; try { j = JSON.parse(x.responseText); } catch (e) {}
      if (x.status === 200 && j && j.orders) { D = j; got = new Date().getTime(); lastOk = got; errMsg = ''; draw(); reloadMaybe(); }
      else { errMsg = (j && j.err) ? j.err : 'Geen verbinding met de server'; if (x.status === 403) { D = null; } draw(); }
    };
    try { x.send(); } catch (e) { errMsg = 'Geen verbinding met de server'; draw(); }
  }
  // een keer per 6 uur de pagina zelf vernieuwen (nieuwe versie, geheugen), maar alleen als de verbinding net werkte
  function reloadMaybe() { if (new Date().getTime() - START > 6 * 3600 * 1000) location.reload(); }

  function view() {
    var now = serverNow(), v = { off: '' }, i, o;
    if (errMsg && !D) { v.fatal = errMsg; return v; }
    if (errMsg || (new Date().getTime() - lastOk) > 40000) v.off = 'Geen verbinding' + (lastOk ? ' - gegevens van ' + hhmm(new Date((D.now + D.tzoff + (lastOk - got) / 1000) * 1000)) : '');
    v.clock = hhmm(now);
    v.wt = (D.wacht && D.wacht.on) ? Math.max(5, +D.wacht.min || 5) : 0; // geschatte wachttijd (alleen als het te druk is, of altijd als dat in het beheer staat)
    // bestellingen aan de kraam (geen online bestelling): te maken en klaar
    var wk = D.walkin || [], kq = {}, w, n;
    v.kr = { o: [], r: [] };
    for (i = 0; i < wk.length; i++) { w = wk[i]; (w.st === 'ready' ? v.kr.r : v.kr.o).push({ nr: w.nr, paid: w.paid, c: w.created, items: w.items }); if (w.st !== 'ready') for (n = 0; n < w.items.length; n++) kq[w.items[n].name] = (kq[w.items[n].name] || 0) + w.items[n].qty; }
    var today = D.today, all = D.orders, day = today; // alleen vandaag: de server stuurt geen bestellingen van andere dagen
    v.day = dayName(day);
    if (!all.length) v.empty = 'Geen online bestellingen voor vandaag';
    var os = [], open = [];
    for (i = 0; i < all.length; i++) { o = all[i]; if (o.date !== day) continue; os.push(o); if (!o.packed) open.push(o); }
    v.total = os.length; v.left = open.length;
    var groups = {}, keys = [];
    for (i = 0; i < open.length; i++) { var k = open[i].slot; if (!groups[k]) { groups[k] = []; keys.push(k); } groups[k].push(open[i]); }
    keys.sort(function (a, b) { return slotMin(a)[0] - slotMin(b)[0]; });
    // Nog te gaan: alleen wat nodig is voor het huidige afhaalblok (het eerste blok met openstaande bestellingen) en wat van eerdere blokken te laat nog open staat; de kraam telt altijd mee
    var q = {}, names = D.products.slice(0), nm0, need = [], nowM = now.getUTCHours() * 60 + now.getUTCMinutes();
    var ahead = D.ahead == null ? 45 : +D.ahead, quiet = keys.length && ahead > 0 && slotMin(keys[0])[0] - nowM > ahead; // rustig: het eerstvolgende blok begint pas over meer dan 'ahead' minuten, dan nog niets tonen
    var last = -1;
    for (i = 0; i < keys.length; i++) if ((i === 0 && !quiet) || slotMin(keys[i])[0] <= nowM) { need = need.concat(groups[keys[i]]); last = i; }
    var urg = []; for (i = 0; i < open.length; i++) if (open[i].arr) { urg.push(open[i]); if (need.indexOf(open[i]) < 0) need.push(open[i]); } // klant is er (bon geopend bij het afhalen): meteen meetellen, ook uit een later blok
    for (i = 0; i < need.length; i++) for (n = 0; n < need[i].items.length; n++) { var it = need[i].items[n]; q[it.name] = (q[it.name] || 0) + it.qty; if (names.indexOf(it.name) < 0) names.push(it.name); }
    for (nm0 in kq) { q[nm0] = (q[nm0] || 0) + kq[nm0]; if (names.indexOf(nm0) < 0) names.push(nm0); } // het totaal telt de kraam mee
    v.prod = []; for (i = 0; i < names.length; i++) if (q[names[i]]) v.prod.push([names[i], q[names[i]], kq[names[i]] || 0]);
    var dq = {}, dn = D.products.slice(0), dk; // totaal voor de rest van de dag: alles wat nog niet is ingepakt, alle blokken, plus de kraam
    for (i = 0; i < open.length; i++) for (n = 0; n < open[i].items.length; n++) { dk = open[i].items[n].name; dq[dk] = (dq[dk] || 0) + open[i].items[n].qty; if (dn.indexOf(dk) < 0) dn.push(dk); }
    for (dk in kq) { dq[dk] = (dq[dk] || 0) + kq[dk]; if (dn.indexOf(dk) < 0) dn.push(dk); }
    v.dtot = []; for (i = 0; i < dn.length; i++) if (dq[dn[i]]) v.dtot.push([dn[i], dq[dn[i]]]);
    v.anyKr = v.kr.o.length > 0;
    if (last >= 0) { // ook "Nog in te pakken" en de voortgangsbalk gaan over het huidige blok (plus wat te laat nog openstaat)
      var inS = {}, t2 = 0; for (i = 0; i <= last; i++) inS[keys[i]] = 1;
      for (i = 0; i < os.length; i++) if (inS[os[i].slot]) t2++;
      for (i = 0; i < urg.length; i++) if (!inS[urg[i].slot]) t2++; // een klant uit een later blok die er al is, telt mee
      v.total = t2; v.left = need.length;
    }
    v.prodSlot = last >= 0 ? slotTxt(keys[last]) : '';
    v.prodLate = last > 0 ? 1 : 0;
    if (keys.length) {
      var sm = slotMin(keys[0]), nm = now.getUTCHours() * 60 + now.getUTCMinutes();
      // alles moet ingepakt zijn voordat het afhaalblok begint: is het blok begonnen en staat er nog iets open, dan is het achterstallig
      v.cur = { slot: slotTxt(keys[0]), orders: groups[keys[0]], label: day !== today ? '' : (nm >= sm[0] ? 'late' : 'straks') };
      v.cd = (day === today && nm < sm[0]) ? sm[0] - nm : 0; // minuten tot het blok begint (staat buiten de vergelijking, zodat het scherm niet elke minuut opnieuw wordt opgebouwd)
      v.next = []; for (i = 1; i < keys.length; i++) v.next.push([slotTxt(keys[i]), groups[keys[i]].length]);
      if (quiet) { v.quiet = { slot: v.cur.slot, n: v.cur.orders.length }; v.cur = null; v.next = []; for (i = 0; i < keys.length; i++) v.next.push([slotTxt(keys[i]), groups[keys[i]].length]); v.left = 0; v.total = 0; }
    }
    if (urg.length) { // voorrang: de klant staat er al, dus deze bestelling bovenaan, rood omrand
      urg.sort(function (x, y) { return x.id - y.id; });
      var rest = [], cur0 = v.cur ? v.cur.orders : [];
      for (i = 0; i < cur0.length; i++) if (!cur0[i].arr) rest.push(cur0[i]);
      if (!v.cur) { v.cur = { slot: '', orders: [], label: 'urg' }; v.quiet = null; v.cd = 0; v.left = urg.length; v.total = urg.length; }
      v.cur.orders = urg.concat(rest);
    }
    return v;
  }

  function setCd(m) { // 'begint over N min': oranje als het bijna zover is
    var e = $('cd'); if (!e) return;
    e.innerHTML = m > 0 ? '&middot; begint over ' + (m >= 60 ? Math.floor(m / 60) + ' uur ' + (m % 60 ? (m % 60) + ' min' : '') : m + ' min') : '';
    e.className = 'k cd' + (m > 0 && m <= 10 ? ' soon' : '');
  }
  function cardHtml(o) {
    var li = '', i, it;
    for (i = 0; i < o.items.length; i++) { it = o.items[i]; li += '<li><b>' + it.qty + '</b> &times; ' + esc(it.name) + (it.bag ? ' <span class="bg">(' + it.bag + ' per zakje)</span>' : '') + '</li>'; }
    return '<div class="c' + (o.arr ? ' hi' : '') + '">' + (o.arr ? '<div class="ar">Klant is er' + (o.slot ? ' &middot; ' + esc(slotTxt(o.slot)) : '') + '</div>' : '') + '<div class="hd"><span class="no">A' + o.id + '</span><span class="nm">' + esc(o.name) + '</span></div><ul>' + li + '</ul>' + (o.note ? '<div class="nt">' + esc(o.note) + '</div>' : '') + '</div>';
  }

  // Breedte van de kolommen (liggend scherm): de kraamkolom groeit mee met het aantal bestellingen aan de kraam, de online kaarten met het aantal online kaarten.
  // Is er online niets te doen, dan krijgt de kraam de meeste ruimte. Bij veel chips komen ze in twee kolommen, zodat de letters groot genoeg blijven.
  function layout(v, k) {
    var nK = k ? k.o.length + k.r.length : 0, nO = v.cur ? v.cur.orders.length : 0, land = (window.innerWidth || 1000) > (window.innerHeight || 600), p, wO, wK;
    if (!land || !nK) return { p: 0, cols: 1, key: land ? 'a' : 'p' }; // staand scherm of niets aan de kraam: de stylesheet bepaalt de breedte
    if (!nO) p = 44;
    else {
      wO = Math.min(nO, 12) * 1.6; wK = Math.min(k.o.length, 12) + Math.min(k.r.length, 12) * 0.6; // een online kaart is groter dan een chip van de kraam
      p = Math.max(24, Math.min(40, Math.round(73 * wK / (wO + wK))));
      if (nK >= 7) p = Math.max(p, 34); // liever twee kolommen chips dan chips die buiten beeld vallen; de kaarten bladeren dan zo nodig
    }
    return { p: p, cols: (nK >= 4 && p >= 33) ? 2 : 1, key: p + '/' + ((nK >= 4 && p >= 33) ? 2 : 1) };
  }
  function applyLay(l) {
    var e = $('kr'), st = e.style;
    st.webkitFlex = st.flex = l.p ? '0 0 ' + l.p + '%' : '';
    e.className = 'kr' + (l.cols > 1 ? ' c2' : '');
  }
  function draw() {
    var v = view(), c0 = v.clock, wt = v.wt, cd = (v.cur || v.quiet) ? v.cd : 0, kr = v.kr; v.clock = ''; delete v.cd; delete v.kr; delete v.wt;
    var lay = layout(v, kr); v.lay = lay.key; var s = JSON.stringify(v);
    if (c0) $('clock').innerHTML = (wt ? '<span class="wt">Wachttijd ca. ' + wt + ' min</span>' : '') + c0;
    $('off').hidden = !v.off; $('off').innerHTML = esc(v.off || ''); if (v.off) offBar($('off'));
    setCd(cd); applyLay(lay);
    var tog = drawKr(kr || { o: [], r: [] }, lay.key); // de kolom aan de kraam verandert de breedte van de kaarten: dan alles opnieuw
    if (s === sig && !tog) return; sig = s; clearTimeout(pgT); pgSize = 0;
    if (v.fatal) { $('day').innerHTML = ''; $('side').innerHTML = ''; $('head').innerHTML = ''; $('more').innerHTML = ''; $('cards').className = 'cards'; $('cards').innerHTML = '<div class="ok"><div class="t w">' + esc(v.fatal) + '</div></div>'; return; }
    $('day').innerHTML = esc(v.day || '');
    var h = '', i;
    if (!v.empty && !v.quiet) h = '<div class="lbl">Nog in te pakken</div><div class="big">' + v.left + '</div><div class="sub">' + (v.total - v.left) + ' van ' + v.total + ' bestellingen ingepakt</div><div class="pbar"><i id="pb"></i></div>';
    if (v.prod.length) { h += '<div class="prod"><div class="lbl">Nog te gaan' + (v.prodSlot ? ' ' + (v.prodLate ? 'tot en met ' : 'voor ') + esc(v.prodSlot) : '') + (v.anyKr ? ' (incl. kraam)' : '') + '</div>'; for (i = 0; i < v.prod.length; i++) h += '<div class="pr"><span class="n">' + esc(v.prod[i][0]) + (v.prod[i][2] ? '<span class="kx">waarvan ' + v.prod[i][2] + ' kraam</span>' : '') + '</span><span class="q">' + v.prod[i][1] + '</span></div>'; h += '</div>'; }
    if (v.next && v.next.length) { h += '<div class="next"><div class="lbl">' + (v.quiet ? 'Komende blokken' : 'Daarna') + '</div>'; for (i = 0; i < v.next.length && i < 5; i++) h += '<div class="nx"><span>' + esc(v.next[i][0]) + '</span><b>' + v.next[i][1] + ' best.</b></div>'; h += '</div>'; }
    if (v.dtot && v.dtot.length) { h += '<div class="dtot"><div class="lbl">Nog nodig vandaag</div><div class="dl">'; for (i = 0; i < v.dtot.length; i++) h += '<div class="dr"><span>' + esc(v.dtot[i][0]) + '</span><b>' + v.dtot[i][1] + '</b></div>'; h += '</div></div>'; }
    $('side').innerHTML = h;
    (function () { var sd = $('side'), nx = sd.getElementsByClassName('nx'), k; // past het niet in de hoogte: eerst minder blokken bij 'Daarna' tonen
      for (k = nx.length - 1; k >= 0 && sd.scrollHeight > sd.clientHeight + 1; k--) nx[k].parentNode.removeChild(nx[k]); })(); if ($('pb')) $('pb').style.width = (v.total ? Math.round(100 * (v.total - v.left) / v.total) : 0) + '%';
    var c = $('cards'), m = $('more'); m.innerHTML = '';
    if (v.empty) { $('head').innerHTML = ''; c.className = 'cards'; c.innerHTML = '<div class="ok"><div class="b">&#10003;</div><div class="t">' + esc(v.empty) + '</div></div>'; return; }
    if (v.quiet) { $('head').innerHTML = ''; c.className = 'cards'; c.innerHTML = '<div class="ok"><div class="t">Het is nu rustig</div><div class="s">Eerstvolgend afhaalblok: ' + esc(v.quiet.slot) + ' (' + v.quiet.n + (v.quiet.n === 1 ? ' bestelling' : ' bestellingen') + ') <span class="k cd" id="cd"></span></div></div>'; setCd(cd); return; }
    if (!v.cur) { $('head').innerHTML = ''; c.className = 'cards'; c.innerHTML = '<div class="ok"><div class="b">&#10003;</div><div class="t">Alles is ingepakt</div><div class="s">' + v.total + ' bestellingen klaar</div></div>'; return; }
    var lab = { late: '<span class="l late">Achterstallig</span>', straks: '<span class="l">Eerstvolgend afhaalblok</span>', urg: '<span class="l late">Klant is er</span>', '': '' }[v.cur.label];
    $('head').innerHTML = lab + (v.cur.slot ? '<span class="t">' + esc(v.cur.slot) + '</span>' : '') + '<span class="k">' + v.cur.orders.length + (v.cur.orders.length === 1 ? ' bestelling' : ' bestellingen') + '</span><span class="k cd" id="cd"></span>';
    setCd(cd);
    var cnt = v.cur.orders.length, html = '';
    for (i = 0; i < cnt; i++) html += cardHtml(v.cur.orders[i]);
    c.className = 'cards ' + (cnt <= 4 ? 'cols2' : (cnt <= 9 ? 'cols3' : 'cols4')); c.innerHTML = html;
    var n1 = fit(c);
    pgIdx = 0;
    if (n1 < cnt) { pgSize = Math.max(1, n1); pgList = v.cur.orders; page(); } // past niet leesbaar op een scherm: pagina's afwisselen
  }

  // letters zo groot mogelijk (maar leesbaar), tot alle kaarten passen; geeft het aantal kaarten dat past
  function tooWide(c) { // past een regel (bijv. 'Krenten/rozijnenbol') niet in de breedte van de kaart?
    var l = c.getElementsByTagName('li'), i;
    for (i = 0; i < l.length; i++) if (l[i].scrollWidth > l[i].clientWidth + 1) return true;
    return false;
  }
  function fit(c) {
    var kids = c.children, H = window.innerHeight || 600, sizes = [3.4, 3.0, 2.7, 2.4, 2.2, 2.0, 1.8, 1.6], i, n = 0;
    for (i = 0; i < kids.length; i++) kids[i].style.visibility = 'visible';
    for (i = 0; i < sizes.length; i++) { c.style.fontSize = Math.round(H * sizes[i]) / 100 + 'px'; if (c.scrollHeight <= c.clientHeight + 1 && !tooWide(c)) break; }
    for (i = 0; i < kids.length; i++) if (kids[i].offsetTop + kids[i].offsetHeight <= c.clientHeight + 1) n++; else break;
    return n;
  }
  var pgT = 0, pgSize = 0, pgIdx = 0, pgList = [];
  function page() {
    var c = $('cards'), pin = [], rest = [], i;
    for (i = 0; i < pgList.length; i++) (pgList[i].arr ? pin : rest).push(pgList[i]); // klanten die er al zijn, staan op elke pagina
    var sz = Math.max(1, pgSize - pin.length), pages = Math.max(1, Math.ceil(rest.length / sz)), html = '', a = pgIdx * sz;
    for (i = 0; i < pin.length; i++) html += cardHtml(pin[i]);
    for (i = a; i < Math.min(rest.length, a + sz); i++) html += cardHtml(rest[i]);
    c.innerHTML = html; $('more').innerHTML = 'Pagina ' + (pgIdx + 1) + ' van ' + pages;
    pgIdx = (pgIdx + 1) % pages; pgT = setTimeout(page, 8000);
  }
  // ---- kolom 'Aan de kraam' ----
  var krSig = '', krShown = false, krEver = false;
  function krItems(a) { var l = '', i; for (i = 0; i < a.length; i++) l += '<li><b>' + a[i].qty + '</b> &times; ' + esc(a[i].name) + '</li>'; return l; }
  function krBadge(p) { return '<span class="bd p' + (p ? 1 : 0) + '">' + (p ? 'Betaald' : 'Nog afrekenen') + '</span>'; }
  function drawKr(k, lk) { // geeft true terug als de kolom net verscheen of verdween; lk: de indeling, bij een andere indeling worden de chips opnieuw passend gemaakt
    var e = $('kr'), has = k.o.length + k.r.length > 0, show = has || krEver, ch = show !== krShown, s = JSON.stringify(k) + lk, i, h;
    if (has) krEver = true; // eenmaal getoond blijft de kolom staan (met 'niets'), zodat de kaarten niet steeds van breedte veranderen
    krShown = show; e.hidden = !show;
    if (!show) { krSig = ''; return ch; }
    if (s !== krSig) {
      krSig = s; h = '<div class="lbl">Aan de kraam</div><div class="ks">geen online bestelling</div><div id="krl">';
      for (i = 0; i < k.o.length; i++) h += '<div class="kc"><div class="kh"><span class="kn">K' + k.o[i].nr + '</span>' + krBadge(k.o[i].paid) + '</div><ul>' + krItems(k.o[i].items) + '</ul><div class="w" data-c="' + k.o[i].c + '"></div></div>';
      if (k.r.length) {
        h += '<div class="lbl kl2">Klaar - meegeven</div>';
        for (i = 0; i < k.r.length; i++) h += '<div class="kc rd"><div class="kh"><span class="kn">K' + k.r[i].nr + '</span>' + krBadge(k.r[i].paid) + '</div><div class="it">' + krItemsTxt(k.r[i].items) + '</div></div>';
      }
      if (!has) h += '<div class="ks">Op dit moment niets</div>';
      e.innerHTML = h + '</div><div class="km" id="krm"></div>'; waits(); fitKr(); // eerst de wachttijden invullen, anders is de hoogte van de chips te laag ingeschat
    }
    waits(); return ch;
  }
  function krItemsTxt(a) { var l = [], i; for (i = 0; i < a.length; i++) l.push(a[i].qty + ' &times; ' + esc(a[i].name)); return l.join(', '); }
  function fitKr() {
    var c = $('krl'), kids = c.children, H = window.innerHeight || 600, sizes = [3.2, 2.9, 2.6, 2.3, 2.0, 1.8], i, hid = 0;
    for (i = 0; i < kids.length; i++) kids[i].style.visibility = 'visible';
    for (i = 0; i < sizes.length; i++) { c.style.fontSize = Math.round(H * sizes[i]) / 100 + 'px'; if (c.scrollHeight <= c.clientHeight + 1 && !tooWide(c)) break; }
    for (i = 0; i < kids.length; i++) if (kids[i].offsetTop + kids[i].offsetHeight > c.clientHeight + 1) { kids[i].style.visibility = 'hidden'; if (kids[i].className.indexOf('kc') >= 0) hid++; }
    for (i = 0; i < kids.length - 1; i++) if (kids[i].className.indexOf('kl2') >= 0 && kids[i + 1].style.visibility === 'hidden') kids[i].style.visibility = 'hidden'; // geen kopje zonder kaarten eronder
    $('krm').innerHTML = hid ? '+ nog ' + hid : '';
  }
  function waits() { // 'wacht N min' per bestelling aan de kraam, oranje vanaf 10 minuten (los van het opnieuw opbouwen)
    var els = document.getElementsByClassName('w'), i, m, t = D ? D.now + (new Date().getTime() - got) / 1000 : 0;
    for (i = 0; i < els.length; i++) { m = Math.max(0, Math.floor((t - (+els[i].getAttribute('data-c'))) / 60)); els[i].innerHTML = m < 1 ? 'zojuist besteld' : 'wacht ' + m + ' min'; els[i].className = 'w' + (m >= 10 ? ' late' : ''); }
  }
  window.onresize = function () { sig = ''; krSig = ''; draw(); };
  get(); setInterval(get, 10000); setInterval(function () { if (D || errMsg) draw(); }, 5000);
})();
