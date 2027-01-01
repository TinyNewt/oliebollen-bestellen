// Scherm voor klanten aan de kraam: alleen nummers (wordt gebakken / klaar). Bewust eenvoudig JavaScript (ES5) voor een oude tablet.
// De tijd komt van de server; elke 5 seconden wordt vernieuwd.
(function () {
  var $ = function (id) { return document.getElementById(id); };
  var KEY = (location.search.match(/[?&]key=([^&]*)/) || [])[1] || '';
  var PREVIEW = (location.search.match(/[?&]preview=([\w-]+)/) || [])[1] || ''; // voorbeeld vanuit het beheer: een slide tonen, niets verversen
  var DEMO = (location.search.match(/[?&]demo=(\w+)/) || [])[1] || '', KC = (location.search.match(/[?&]kc=([^&]*)/) || [])[1] || ''; // live voorbeeld vanuit het beheer: nepnummers en de instellingen uit het formulier
  var TV = ''; // versie van de meldingen die dit scherm al heeft
  var SKIP = 0, START = new Date().getTime(), D = null, got = 0, lastOk = 0, errMsg = '', sig = '', prev = null, newUntil = {}, trHtml = null, vbKey = '', vbList = [], vbShown = false, vbIdx = 0, vbT = 0, vbT2 = 0, vbCur = 0, vbEl = ['vb', 'vb2'], firstDraw = true, lastLists = null, holdUntil = 0;
  var TICK = ['Heerlijk warm uit de pan', 'Vers gebakken met poedersuiker', 'Staat uw nummer in het groen? Kom ze halen!', 'Oliebollen, appelbeignets en nog veel meer', 'Een goed uiteinde en een gelukkig nieuwjaar', 'Even geduld, goed ding wil tijd hebben'], ti = 0;
  var tickKey = '', RT = 'Klaar! Kom ze halen', RS = 'staat uw nummer erbij? Kom naar het afhaalloket';
  function offBar(el) { // de melding ligt precies over de bovenbalk heen en schuift dus niets op
    var t = document.querySelector('.top'), h = t ? t.offsetHeight : 0;
    if (h) { el.style.height = h + 'px'; el.style.lineHeight = h + 'px'; el.style.padding = '0 2vw'; el.style.overflow = 'hidden'; el.style.whiteSpace = 'nowrap'; }
  }

  function inst() { var i = (D && D.inst) || {}; return { poll: i.poll || 5, elke: i.elke || 0, duur: i.duur || 10, pauze: i.pauze == null ? 15 : i.pauze, wissel: i.wissel || 7, nieuw: i.nieuw == null ? 30 : i.nieuw, leeg: i.leeg == null ? 1 : i.leeg, leegduur: i.leegduur || 20, beurt: i.beurt || [], dx: i.dx || [] }; } // timing komt uit config.php
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function p2(n) { return (n < 10 ? '0' : '') + n; }
  function serverNow() { return D ? new Date((D.now + D.tzoff + (new Date().getTime() - got) / 1000) * 1000) : null; }

  function get() {
    var x = new XMLHttpRequest();
    var q = []; if (KEY) q.push('key=' + KEY); if (TV) q.push('tv=' + TV); if (DEMO) { q.push('demo=' + DEMO); if (KC) q.push('kc=' + KC); } // tv: versie van de meldingen die dit scherm al heeft (de server stuurt ze dan niet nog eens mee)
    x.open('GET', 'api/klant/data' + (q.length ? '?' + q.join('&') : ''), true);
    x.timeout = 8000;
    x.onreadystatechange = function () {
      if (x.readyState !== 4) return;
      setTimeout(get, inst().poll * 1000);
      var j = null; try { j = JSON.parse(x.responseText); } catch (e) {}
      if (x.status === 200 && j && j.open) { D = j; texts(j.tekst); if (j.tekst && j.tekst.meldingen) TV = j.tv || ''; got = new Date().getTime(); lastOk = got; errMsg = ''; draw(); if (got - START > 6 * 3600 * 1000) location.reload(); }
      else { errMsg = (j && j.err) ? j.err : 'Geen verbinding'; if (x.status === 403) D = null; draw(); }
    };
    try { x.send(); } catch (e) { errMsg = 'Geen verbinding'; draw(); setTimeout(get, 5000); }
  }

  // voorbeeld vanuit het beheer (klantscherm?preview=naam): een slide, zoals het scherm hem laat zien; de inlogsessie van het beheer geeft toegang
  function slide() {
    var x = new XMLHttpRequest(), e = $('vb');
    x.open('GET', 'api/admin/klant-slide?n=' + PREVIEW, true);
    x.onreadystatechange = function () {
      if (x.readyState !== 4) return;
      var j = null; try { j = JSON.parse(x.responseText); } catch (er) {}
      e.innerHTML = j && j.html ? j.html : '<div class="vb"><div class="vbt"><div class="vb1">' + esc(j && j.err ? j.err : 'Voorbeeld niet beschikbaar') + '</div></div></div>';
      e.className = 'vbw on'; e.hidden = false;
    };
    try { x.send(); } catch (er) {}
  }

  function chips(list, ready) {
    var h = '', i, c;
    for (i = 0; i < list.length; i++) { c = 'ch' + (list[i].t === 'k' ? ' k' : '') + (ready && newUntil[list[i].n] > new Date().getTime() ? ' new' : ''); h += '<span class="' + c + '" data-n="' + esc(list[i].n) + '">' + esc(list[i].n) + '</span>'; }
    return h;
  }
  // cijfers zo groot mogelijk, tot alles past; past het niet, dan staat boven het vlak hoeveel er nog meer zijn
  function fit(el, more) {
    var kids = el.children, H = window.innerHeight || 600, sizes = [17, 15, 13, 11.5, 10.5, 9, 8, 7, 6, 5.2, 4.4, 3.8, 3.2], i, hid = 0;
    if (!kids.length || kids[0].className.indexOf('ch') < 0) { more.innerHTML = ''; return; }
    for (i = 0; i < sizes.length; i++) { el.style.fontSize = Math.round(H * sizes[i]) / 100 + 'px'; if (el.scrollHeight <= el.clientHeight + 1) break; }
    for (i = 0; i < kids.length; i++) if (kids[i].offsetTop + kids[i].offsetHeight > el.clientHeight + 1) { kids[i].style.visibility = 'hidden'; hid++; }
    more.innerHTML = hid ? '+ nog ' + hid : '';
  }
  // teksten uit templates/klantscherm/klantscherm-*.html (de server stuurt ze mee, dus aanpassen werkt binnen een paar seconden)
  function texts(t) {
    if (!t) return;
    if (t.onderaan && t.onderaan.length) { var tk = JSON.stringify(t.onderaan); if (tk !== tickKey) { tickKey = tk; TICK = t.onderaan; ti = 0; $('tick').innerHTML = esc(TICK[0]); } } // andere teksten (bijv. bij te lange wachttijd): meteen tonen
    if (t.rechts !== undefined && t.rechts !== trHtml) { trHtml = t.rechts; $('tr').innerHTML = trHtml || ''; sig = ''; } // rechts en meldingen ontbreken als de server ziet dat dit scherm ze al heeft
    if (!t.meldingen) return;
    var key = JSON.stringify(t.meldingen);
    if (key !== vbKey) { vbKey = key; vbList = t.meldingen; if (!vbList.length && vbShown && !exs().length) vbHide(true); }
  }
  // meldingen over het hele scherm: elk bestand templates/klantscherm/klantscherm-melding-*.html komt om de beurt; zonder bestanden nooit
  // er zijn twee lagen (vb en vb2), zodat de ene melding in de andere kan overvloeien zonder dat het gewone scherm doorschemert
  // 'te laat'-meldingen (D.extra, alleen aanwezig zolang de situatie speelt) staan achter de gewone meldingen in dezelfde rij en komen op elke k-de beurt terug
  function exs() { return (D && D.extra) || []; }
  function vbN() { return vbList.length + exs().length; }
  function vbHtml(idx) { return idx < vbList.length ? vbList[idx] : ((exs()[idx - vbList.length]) || {}).h || ''; }
  function vbBeurt(list) { var ex = exs(), i, r = list.slice(0); for (i = 0; i < ex.length; i++) if (ex[i].k >= 2) r.push([vbList.length + i, ex[i].k]); return r; }
  function vbShow(idx) {
    var e = $(vbEl[vbCur]), o = $(vbEl[1 - vbCur]);
    vbShown = true; vbIdx = idx; clearTimeout(vbT); clearTimeout(vbT2);
    o.hidden = true; o.className = 'vbw';
    e.innerHTML = vbHtml(idx); e.className = 'vbw'; e.hidden = false;
    vbT = setTimeout(function () { e.className = 'vbw on'; }, 40);
  }
  function vbHide(fast) {
    var cls = fast ? 'vbw fast' : 'vbw';
    vbShown = false; clearTimeout(vbT); clearTimeout(vbT2);
    $('vb').className = cls; $('vb2').className = cls;
    vbT = setTimeout(function () { $('vb').hidden = true; $('vb2').hidden = true; }, fast ? 320 : 900);
  }
  // van de ene melding naar de volgende: de nieuwe laag vloeit over de oude heen (alleen als de wachtrij leeg is)
  function vbSwap(idx) {
    var n = $(vbEl[1 - vbCur]), o = $(vbEl[vbCur]);
    vbIdx = idx; clearTimeout(vbT); clearTimeout(vbT2);
    o.className = 'vbw on out';                                  // eerst verdwijnt de inhoud van de oude melding, de achtergrond blijft staan
    n.innerHTML = vbHtml(idx); n.className = 'vbw top'; n.hidden = false;
    vbT = setTimeout(function () { n.className = 'vbw top on'; }, 350);   // dan vloeit de nieuwe erover
    vbT2 = setTimeout(function () { o.hidden = true; o.className = 'vbw'; n.className = 'vbw on'; vbCur = 1 - vbCur; }, 1400);
  }
  // welke melding hoort bij beurt n. Meldingen uit 'beurt' ([plaats, k]) komen op elke k-de beurt terug, de rest vult de beurten daartussen om de beurt.
  // Willen er twee tegelijk, dan schuift de ene een beurt op. Na twee vaste meldingen achter elkaar komt altijd eerst een van de rest.
  var pk = null;
  function vbPick(n, list) {
    var len = vbN(), key = len + JSON.stringify(list), i, j, f, rest, own;
    if (!list.length) return n % len;
    if (!pk || pk.key !== key || pk.n > n) {
      pk = { key: key, n: -1, idx: 0, row: 0, ri: 0, f: [], rest: [] }; own = {};
      for (i = 0; i < list.length; i++) if (list[i][0] < len && list[i][1] >= 2) { own[list[i][0]] = 1; pk.f.push({ i: list[i][0], k: list[i][1], due: 0 }); }
      for (j = 0; j < len; j++) if (!own[j]) pk.rest.push(j);
    }
    rest = pk.rest;
    while (pk.n < n) {
      pk.n++; f = null;
      if (!rest.length || pk.row < 2) for (i = 0; i < pk.f.length; i++) if (pk.f[i].due <= pk.n && (!f || pk.f[i].due < f.due)) f = pk.f[i];
      if (!f && !rest.length) { f = pk.f[0]; for (i = 1; i < pk.f.length; i++) if (pk.f[i].due < f.due) f = pk.f[i]; }
      if (f) { f.due = Math.max(f.due + f.k, pk.n + 1); pk.idx = f.i; pk.row++; }
      else { pk.idx = rest[pk.ri++ % rest.length]; pk.row = 0; }
    }
    return pk.idx;
  }
  // een slide met een eigen (langere) duur maakt zijn ronde langer: ronde n duurt per + extra van de slide die dan aan de beurt is. starts[] onthoudt waar elke ronde begint (in seconden sinds het openen van het scherm).
  var SC = { key: '', starts: [0] };
  function vbRound(secs, base, bt, dx) {
    var key = base + '|' + vbN() + JSON.stringify(bt) + JSON.stringify(dx), st, n, i;
    if (SC.key !== key) SC = { key: key, starts: [0] };
    st = SC.starts;
    while (st[st.length - 1] <= secs) { n = st.length - 1; st.push(st[n] + base + (dx[vbPick(n, bt)] || 0)); }
    for (i = st.length - 2; i > 0 && st[i] > secs; i--);
    return { n: i, start: st[i], len: st[i + 1] - st[i] };
  }
  function vbCheck() {
    var I = inst(), now = new Date().getTime(), on = false, idx = 0, per = I.elke, du, secs, bt, rd;
    if (per > 0 && vbN() > 0) {
      secs = Math.floor((now + SKIP - START) / 1000); bt = vbBeurt(I.beurt);
      if (I.leeg && D && !D.open.length && !D.ready.length) {
        // niets in de wachtrij: alleen de meldingen, steeds de volgende
        du = Math.max(3, I.leegduur); on = true; rd = vbRound(secs, du, bt, I.dx); idx = vbPick(rd.n, bt);
      } else {
        du = Math.max(1, Math.min(I.duur, per - 1));
        rd = vbRound(secs, per, bt, I.dx); on = secs - rd.start >= per - du; idx = vbPick(rd.n, bt);
      }
      if (on && idx < vbList.length && now < holdUntil) on = false; // net een wijziging in de nummers: geen gewone melding (een 'te laat'-melding gaat wel door)
    }
    if (on && !vbShown) vbShow(idx); else if (on && idx !== vbIdx) vbSwap(idx); else if (!on && vbShown) vbHide(false);
  }
  // Alleen in het live voorbeeld (beheer): knop 'Volgende'. Zet de klok van het scherm door naar het begin van de volgende stap: van de nummers naar de melding, van de melding naar de volgende beurt.
  function vbSkip() {
    var I = inst(), per = I.elke, s, du, r, nxt, bt = vbBeurt(I.beurt);
    if (!(per > 0 && vbN() > 0)) return;
    s = (new Date().getTime() + SKIP - START) / 1000;
    if (I.leeg && D && !D.open.length && !D.ready.length) { du = Math.max(3, I.leegduur); r = vbRound(s, du, bt, I.dx); nxt = r.start + r.len; }
    else { du = Math.max(1, Math.min(I.duur, per - 1)); r = vbRound(s, per, bt, I.dx); nxt = (s - r.start < per - du) ? r.start + per - du : r.start + r.len; }
    SKIP += Math.ceil((nxt - s) * 1000) + 30;
    vbCheck();
  }
  if (DEMO) window.vbSkip = vbSkip;
  function state(name) { var n = $('tr').querySelector('[data-staat="' + name + '"]'); return n; }
  // Animatie: een nummer dat klaar is vliegt van 'Wordt gebakken' naar 'Klaar'; een nummer dat is afgehaald ploft als vuurwerk uiteen.
  var SPARK = ['#ffd24d', '#ff6b9a', '#5fd3ff', '#a6ff8a', '#ff9f43', '#c58bff'], popN = 0, NS = 'http://www.w3.org/1999/xlink';
  function snap() {
    var out = {}, sides = [['busy', 'b'], ['rdy', 'r']], i, j, kids, r, el, cont, cr, n;
    for (i = 0; i < 2; i++) {
      cont = $(sides[i][0]); cr = cont.getBoundingClientRect(); kids = cont.children;
      for (j = 0; j < kids.length; j++) {
        el = kids[j]; n = el.getAttribute('data-n'); if (!n) continue;
        r = el.getBoundingClientRect();
        if (el.style.visibility === 'hidden' || r.bottom > cr.bottom + 1 || r.right > cr.right + 1) continue; // niet zichtbaar (past niet): geen animatie
        out[n] = { x: r.left, y: r.top, w: r.width, h: r.height, fs: parseFloat(window.getComputedStyle(el).fontSize), side: sides[i][1], k: el.className.indexOf(' k') >= 0 };
      }
    }
    return out;
  }
  function chipEl(cont, n) { var kids = cont.children, i; for (i = 0; i < kids.length; i++) if (kids[i].getAttribute('data-n') === n) return kids[i]; return null; }
  function fly(a, b, n) {
    var real = chipEl($('rdy'), n); if (!real) return;
    var f = document.createElement('span'), st = f.style;
    f.className = 'ch fly' + (a.k ? ' k' : ''); f.innerHTML = esc(n);
    st.left = b.x + 'px'; st.top = b.y + 'px'; st.fontSize = b.fs + 'px';
    st.webkitTransform = st.transform = 'translate(' + (a.x - b.x) + 'px,' + (a.y - b.y) + 'px) scale(' + (a.w / b.w) + ')';
    document.body.appendChild(f); real.style.visibility = 'hidden';
    f.offsetWidth; // beginstand vastleggen voordat de overgang start
    st.webkitTransition = st.transition = 'transform 1.4s cubic-bezier(.45,0,.2,1), background-color 1.4s, color 1.4s';
    st.webkitTransform = st.transform = 'translate(0,0) scale(1)'; f.className += ' g';
    setTimeout(function () { real.style.visibility = ''; if (f.parentNode) f.parentNode.removeChild(f); }, 1500);
  }
  function pop(a, n) {
    var cx = a.x + a.w / 2, cy = a.y + a.h / 2, sz = Math.max(a.w, a.h) * 2.8, g, v, u, i, e, ang, d, list = [], col = SPARK[popN++ % SPARK.length];
    g = document.createElement('span'); g.className = 'ch ghost'; g.innerHTML = esc(n); g.style.fontSize = a.fs + 'px';
    g.style.left = a.x + 'px'; g.style.top = a.y + 'px'; g.style.width = a.w + 'px'; g.style.height = a.h + 'px';
    document.body.appendChild(g); list.push(g);
    v = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); u = document.createElementNS('http://www.w3.org/2000/svg', 'use');
    u.setAttributeNS(NS, 'href', '#burst'); v.appendChild(u); v.setAttribute('class', 'pop');
    v.style.left = (cx - sz / 2) + 'px'; v.style.top = (cy - sz / 2) + 'px'; v.style.width = v.style.height = sz + 'px'; v.style.color = col;
    document.body.appendChild(v); list.push(v);
    for (i = 0; i < 14; i++) {
      e = document.createElement('i'); e.className = 'sp'; e.style.left = cx + 'px'; e.style.top = cy + 'px'; e.style.background = SPARK[(i + popN) % SPARK.length];
      document.body.appendChild(e); list.push(e);
    }
    g.offsetWidth;
    g.style.webkitTransition = g.style.transition = 'transform .5s ease-out, opacity .5s'; g.style.webkitTransform = g.style.transform = 'scale(1.6)'; g.style.opacity = 0;
    for (i = 2; i < list.length; i++) {
      e = list[i]; ang = (i - 2) / 12 * Math.PI * 2 + Math.random() * .3; d = sz * (.5 + Math.random() * .35);
      e.style.webkitTransition = e.style.transition = 'transform .9s ease-out, opacity .5s linear .5s';
      e.style.webkitTransform = e.style.transform = 'translate(' + Math.round(Math.cos(ang) * d) + 'px,' + Math.round(Math.sin(ang) * d) + 'px) scale(.6)'; e.style.opacity = 0;
    }
    setTimeout(function () { for (var k = 0; k < list.length; k++) if (list[k].parentNode) list[k].parentNode.removeChild(list[k]); }, 1300);
  }
  function animate(before, delay) {
    var after = snap(), n, a, b, cnt = 0, inR = {}, inO = {}, i, todo = [], el;
    for (i = 0; i < D.ready.length; i++) inR[D.ready[i].n] = 1;
    for (i = 0; i < D.open.length; i++) inO[D.open[i].n] = 1;
    function later(f) { todo.push(f); cnt++; }
    function mk(f, x, y, z) { return function () { f(x, y, z); }; }
    function appear(e) { e.style.visibility = ''; e.className += ' nw'; setTimeout(function () { e.className = e.className.replace(' nw', ''); }, 900); }
    for (n in before) {
      if (cnt >= 8) break; a = before[n]; b = after[n];
      if (a.side === 'b' && inR[n] && b && b.side === 'r') { el = chipEl($('rdy'), n); if (el) el.style.visibility = 'hidden'; later(mk(fly, a, b, n)); } // vliegt van links naar rechts
      else if (a.side === 'r' && !inR[n] && !inO[n]) later(mk(pop, a, n)); // weg uit 'Klaar': afgehaald of meegegeven
    }
    for (n in after) { // een nieuw nummer: ploft erin
      if (cnt >= 8) break;
      if (!before[n]) { el = chipEl($(after[n].side === 'b' ? 'busy' : 'rdy'), n); if (el) { el.style.visibility = 'hidden'; later(mk(appear, el)); } }
    }
    function run() { var k; for (k = 0; k < todo.length; k++) { try { todo[k](); } catch (e) {} } }
    if (delay) setTimeout(run, delay); else run();
  }
  // de twee vlakken zijn even breed; staan er veel meer nummers in het ene vlak dan in het andere, dan krijgt dat vlak wat meer ruimte (in stappen, zodat het niet steeds verspringt)
  function setFlex(el, v) { var f = v + ' 1 0%'; el.style.webkitBoxFlex = v; el.style.webkitFlex = f; el.style.flex = f; }
  function balance() {
    var dif = D.open.length - D.ready.length, ad = dif < 0 ? -dif : dif, sh = ad >= 10 ? 65 : ad >= 6 ? 60 : ad >= 3 ? 55 : 50, bl = dif > 0 ? sh : 100 - sh;
    setFlex($('busy').parentNode, bl); setFlex($('rdy').parentNode, 100 - bl);
  }
  function empty(a, b) { return '<div class="emp"><div class="e1">' + a + '</div><div class="e2">' + b + '</div></div>'; }

  function draw() {
    var now = serverNow(), i, off = '';
    if (errMsg || (new Date().getTime() - lastOk) > 30000) off = D ? 'Geen verbinding, de gegevens kunnen verouderd zijn' : errMsg;
    $('off').hidden = !off; $('off').innerHTML = esc(off); if (off) offBar($('off'));
    if (!D) { $('busy').innerHTML = ''; $('rdy').innerHTML = ''; sig = ''; return; }
    $('clock').innerHTML = p2(now.getUTCHours()) + ':' + p2(now.getUTCMinutes());
    var a = D.today.split('-'), y = +a[0] + (+a[1] >= 11 ? 1 : 0); $('ttl').innerHTML = 'Gelukkig ' + y + '!';
    // nieuw klaar: even laten oplichten
    var cur = {}, t = new Date().getTime();
    for (i = 0; i < D.ready.length; i++) { cur[D.ready[i].n] = 1; if (prev && !prev[D.ready[i].n]) newUntil[D.ready[i].n] = t + inst().nieuw * 1000; }
    prev = cur;
    var nw = []; for (i = 0; i < D.ready.length; i++) if (newUntil[D.ready[i].n] > t) nw.push(D.ready[i].n);
    var rst = D.ready.length ? '' : (D.open.length ? 'wachten' : 'leeg');
    // een wijziging in de nummers: een melding over het scherm gaat meteen weg, zodat de animatie te zien is
    var lists = JSON.stringify([D.open, D.ready]), changed = lastLists !== null && lastLists !== lists, ovWas = vbShown;
    lastLists = lists;
    if (changed) { holdUntil = t + inst().pauze * 1000; if (vbShown && vbIdx < vbList.length) vbHide(true); }
    var wt = (D.wacht && D.wacht.on) ? +D.wacht.min || 0 : 0; // geschatte wachttijd, zolang er een wachtrij is
    var s = JSON.stringify([D.open, D.ready, nw, rst, wt]);
    if (s === sig) return; sig = s;
    $('wtl').hidden = !wt; if (wt) $('wtl').innerHTML = 'Wachttijd ca. <b>' + wt + '</b> minuten';
    $('bs').hidden = !D.open.length; $('busy').className = 'chips' + (D.open.length ? '' : ' c'); $('rdy').className = 'chips' + (rst ? ' c' : '');
    var before = firstDraw ? null : snap(); firstDraw = false;
    balance();
    $('busy').innerHTML = D.open.length ? chips(D.open, false) : empty('Alles is klaar!', 'Bestel gerust aan de kraam');
    // rechts: nummers die klaar zijn, anders een vrolijke tekst (geen "niets klaar") met een grote oliebol
    var nd = rst ? state(rst) : null;
    $('rt').innerHTML = esc(rst ? (nd && nd.getAttribute('data-kop')) || 'Vers uit de pan' : RT);
    $('rs').hidden = !!rst;
    $('rdy').innerHTML = !rst ? chips(D.ready, true) : '<div class="rw"><svg class="ob big"><use xlink:href="#ob"/></svg>' + (nd ? nd.innerHTML : '<div class="e1">' + (rst === 'leeg' ? 'Geen wachtrij!' : 'Hier verschijnt uw nummer') + '</div><div class="e2">' + (rst === 'leeg' ? 'Bestel nu, uw oliebollen zijn zo klaar' : 'zodra uw bestelling uit de pan komt') + '</div>') + '</div>';
    fit($('busy'), $('bm')); fit($('rdy'), $('rm'));
    if (before && changed) { try { animate(before, ovWas ? 450 : 0); } catch (e) {} } // een fout in de animatie mag het scherm nooit stoppen
  }

  // confetti: een paar blokjes die langzaam naar beneden vallen
  (function () {
    var c = $('conf'), col = ['#ff6b9a', '#ffd24d', '#5fd3ff', '#a6ff8a', '#ff9f43', '#c58bff'], i, e;
    for (i = 0; i < 18; i++) { e = document.createElement('i'); e.style.left = (3 + i * 5.4) + '%'; e.style.background = col[i % col.length]; e.style.animationDelay = e.style.webkitAnimationDelay = (-(i * 1.7) % 9) + 's'; e.style.animationDuration = e.style.webkitAnimationDuration = (7 + (i % 5)) + 's'; c.appendChild(e); }
  })();
  $('tick').innerHTML = esc(TICK[0]);
  (function tickLoop() { setTimeout(function () { ti = (ti + 1) % TICK.length; $('tick').innerHTML = esc(TICK[ti]); tickLoop(); }, inst().wissel * 1000); })();
  if (PREVIEW) { slide(); return; }
  setInterval(vbCheck, 1000);
  window.onresize = function () { sig = ''; draw(); };
  get(); setInterval(function () { if (D) draw(); }, 5000);
})();
