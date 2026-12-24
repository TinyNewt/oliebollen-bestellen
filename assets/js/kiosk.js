// Kijkscherm /kiosk: alleen lezen, zonder aanraking. Bewust in oud, eenvoudig JavaScript (ES5) voor een oude tablet.
// De tijd komt van de server (de klok van een oude tablet loopt vaak fout); elke 10 seconden wordt vernieuwd.
(function () {
  var $ = function (id) { return document.getElementById(id); };
  var KEY = (location.search.match(/[?&]key=([^&]*)/) || [])[1] || '';
  var DOW = ['zondag', 'maandag', 'dinsdag', 'woensdag', 'donderdag', 'vrijdag', 'zaterdag'];
  var MON = ['januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus', 'september', 'oktober', 'november', 'december'];
  var START = new Date().getTime(), D = null, got = 0, lastOk = 0, errMsg = '', sig = '';
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function p2(n) { return (n < 10 ? '0' : '') + n; }
  function dayName(d) { var a = d.split('-'), t = new Date(Date.UTC(+a[0], +a[1] - 1, +a[2], 12)); return DOW[t.getUTCDay()] + ' ' + (+a[2]) + ' ' + MON[+a[1] - 1]; }
  function slotTxt(s) { return String(s).replace(/(\d{1,2})\.(\d{2})/g, '$1:$2'); }
  function slotMin(s) { var m = String(s).match(/(\d{1,2})[.:](\d{2})(?:\D+(\d{1,2})[.:](\d{2}))?/); if (!m) return [99999, 99999]; var a = (+m[1]) * 60 + (+m[2]); return [a, m[3] ? (+m[3]) * 60 + (+m[4]) : a + 15]; }
  function serverNow() { return D ? new Date((D.now + D.tzoff + (new Date().getTime() - got) / 1000) * 1000) : null; } // lees met getUTC...
  function hhmm(t) { return p2(t.getUTCHours()) + ':' + p2(t.getUTCMinutes()); }

  function get() {
    var x = new XMLHttpRequest();
    x.open('GET', 'api/kiosk/data' + (KEY ? '?key=' + KEY : ''), true);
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
    var today = D.today, all = D.orders, days = [];
    for (i = 0; i < all.length; i++) if (days.indexOf(all[i].date) < 0) days.push(all[i].date);
    days.sort();
    if (!days.length) { v.empty = 'Geen bestellingen meer'; return v; }
    var day = days.indexOf(today) >= 0 ? today : days[0]; v.day = day === today ? dayName(day) : 'Eerstvolgende afhaaldag: ' + dayName(day);
    var os = [], open = [];
    for (i = 0; i < all.length; i++) { o = all[i]; if (o.date !== day) continue; os.push(o); if (!o.packed) open.push(o); }
    v.total = os.length; v.left = open.length;
    var q = {}, names = D.products.slice(0), n;
    for (i = 0; i < open.length; i++) for (n = 0; n < open[i].items.length; n++) { var it = open[i].items[n]; q[it.name] = (q[it.name] || 0) + it.qty; if (names.indexOf(it.name) < 0) names.push(it.name); }
    v.prod = []; for (i = 0; i < names.length; i++) if (q[names[i]]) v.prod.push([names[i], q[names[i]]]);
    var groups = {}, keys = [];
    for (i = 0; i < open.length; i++) { var k = open[i].slot; if (!groups[k]) { groups[k] = []; keys.push(k); } groups[k].push(open[i]); }
    keys.sort(function (a, b) { return slotMin(a)[0] - slotMin(b)[0]; });
    if (keys.length) {
      var sm = slotMin(keys[0]), nm = now.getUTCHours() * 60 + now.getUTCMinutes();
      // alles moet ingepakt zijn voordat het afhaalblok begint: is het blok begonnen en staat er nog iets open, dan is het achterstallig
      v.cur = { slot: slotTxt(keys[0]), orders: groups[keys[0]], label: day !== today ? '' : (nm >= sm[0] ? 'late' : 'straks') };
      v.cd = (day === today && nm < sm[0]) ? sm[0] - nm : 0; // minuten tot het blok begint (staat buiten de vergelijking, zodat het scherm niet elke minuut opnieuw wordt opgebouwd)
      v.next = []; for (i = 1; i < keys.length; i++) v.next.push([slotTxt(keys[i]), groups[keys[i]].length]);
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
    return '<div class="c"><div class="hd"><span class="no">#' + o.id + '</span><span class="nm">' + esc(o.name) + '</span></div><ul>' + li + '</ul>' + (o.note ? '<div class="nt">' + esc(o.note) + '</div>' : '') + '</div>';
  }

  function draw() {
    var v = view(), c0 = v.clock, cd = v.cur ? v.cd : 0; v.clock = ''; delete v.cd; var s = JSON.stringify(v);
    if (c0) $('clock').innerHTML = c0;
    $('off').hidden = !v.off; $('off').innerHTML = esc(v.off || '');
    setCd(cd);
    if (s === sig) return; sig = s; clearTimeout(pgT); pgSize = 0;
    if (v.fatal) { $('day').innerHTML = ''; $('side').innerHTML = ''; $('head').innerHTML = ''; $('more').innerHTML = ''; $('cards').className = 'cards'; $('cards').innerHTML = '<div class="ok"><div class="t w">' + esc(v.fatal) + '</div></div>'; return; }
    $('day').innerHTML = esc(v.day || '');
    if (v.empty) { $('side').innerHTML = ''; $('head').innerHTML = ''; $('more').innerHTML = ''; $('cards').className = 'cards'; $('cards').innerHTML = '<div class="ok"><div class="b">&#10003;</div><div class="t">' + esc(v.empty) + '</div></div>'; return; }
    var h = '<div class="lbl">Nog in te pakken</div><div class="big">' + v.left + '</div><div class="sub">' + (v.total - v.left) + ' van ' + v.total + ' bestellingen ingepakt</div><div class="pbar"><i id="pb"></i></div>', i;
    if (v.prod.length) { h += '<div class="prod"><div class="lbl">Nog te gaan</div>'; for (i = 0; i < v.prod.length; i++) h += '<div class="pr"><span class="n">' + esc(v.prod[i][0]) + '</span><span class="q">' + v.prod[i][1] + '</span></div>'; h += '</div>'; }
    if (v.next && v.next.length) { h += '<div class="next"><div class="lbl">Daarna</div>'; for (i = 0; i < v.next.length && i < 5; i++) h += '<div class="nx"><span>' + esc(v.next[i][0]) + '</span><b>' + v.next[i][1] + ' best.</b></div>'; h += '</div>'; }
    $('side').innerHTML = h; $('pb').style.width = (v.total ? Math.round(100 * (v.total - v.left) / v.total) : 0) + '%';
    var c = $('cards'), m = $('more'); m.innerHTML = '';
    if (!v.cur) { $('head').innerHTML = ''; c.className = 'cards'; c.innerHTML = '<div class="ok"><div class="b">&#10003;</div><div class="t">Alles is ingepakt</div><div class="s">' + v.total + ' bestellingen klaar</div></div>'; return; }
    var lab = { late: '<span class="l late">Achterstallig</span>', straks: '<span class="l">Eerstvolgend afhaalblok</span>', '': '' }[v.cur.label];
    $('head').innerHTML = lab + '<span class="t">' + esc(v.cur.slot) + '</span><span class="k">' + v.cur.orders.length + (v.cur.orders.length === 1 ? ' bestelling' : ' bestellingen') + '</span><span class="k cd" id="cd"></span>';
    setCd(cd);
    var cnt = v.cur.orders.length, html = '';
    for (i = 0; i < cnt; i++) html += cardHtml(v.cur.orders[i]);
    c.className = 'cards ' + (cnt <= 4 ? 'cols2' : (cnt <= 9 ? 'cols3' : 'cols4')); c.innerHTML = html;
    var n1 = fit(c);
    pgIdx = 0;
    if (n1 < cnt) { pgSize = Math.max(1, n1); pgList = v.cur.orders; page(); } // past niet leesbaar op een scherm: pagina's afwisselen
  }

  // letters zo groot mogelijk (maar leesbaar), tot alle kaarten passen; geeft het aantal kaarten dat past
  function fit(c) {
    var kids = c.children, H = window.innerHeight || 600, sizes = [3.4, 3.0, 2.7, 2.4, 2.2, 2.0], i, n = 0;
    for (i = 0; i < kids.length; i++) kids[i].style.visibility = 'visible';
    for (i = 0; i < sizes.length; i++) { c.style.fontSize = Math.round(H * sizes[i]) / 100 + 'px'; if (c.scrollHeight <= c.clientHeight + 1) break; }
    for (i = 0; i < kids.length; i++) if (kids[i].offsetTop + kids[i].offsetHeight <= c.clientHeight + 1) n++; else break;
    return n;
  }
  var pgT = 0, pgSize = 0, pgIdx = 0, pgList = [];
  function page() {
    var c = $('cards'), pages = Math.ceil(pgList.length / pgSize), html = '', i, a = pgIdx * pgSize;
    for (i = a; i < Math.min(pgList.length, a + pgSize); i++) html += cardHtml(pgList[i]);
    c.innerHTML = html; $('more').innerHTML = 'Pagina ' + (pgIdx + 1) + ' van ' + pages;
    pgIdx = (pgIdx + 1) % pages; pgT = setTimeout(page, 8000);
  }
  window.onresize = function () { sig = ''; draw(); };
  get(); setInterval(get, 10000); setInterval(function () { if (D || errMsg) draw(); }, 5000);
})();
