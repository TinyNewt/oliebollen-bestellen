// Bediening van de omroep: muziek aan/uit, volume muziek, volume stem en muziek tijdens een omroep. Elke wijziging gaat direct naar de server (geen opslaan-knop).
// Bewust in oud, eenvoudig JavaScript (ES5, zonder fetch/Promise) zodat de pagina ook op een oude tablet werkt.
(function () {
  var C = { muziek: false, vMuziek: 0, vStem: 0, dempen: 0, eigen: [] }, esig = '', sl = [['vm', 'vMuziek', 'vmv'], ['vs', 'vStem', 'vsv'], ['dm', 'dempen', 'dmv']], pend = {}, timer = 0, busy = false, touched = 0, toastT = 0, loaded = false;
  function $(id) { return document.getElementById(id); }
  function say(t, good) { var e = $('toast'); clearTimeout(toastT); if (!t) { e.hidden = true; return; } e.className = 'toast' + (good ? ' good' : ''); e.textContent = t; e.hidden = false; if (good) toastT = setTimeout(function () { e.hidden = true; }, 2500); }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function api(body, cb) {
    var x = new XMLHttpRequest(), done = false;
    function end(err, j) { if (done) return; done = true; cb(err, j); }
    x.open(body ? 'POST' : 'GET', 'api/omroep/panel', true);
    if (body) x.setRequestHeader('Content-Type', 'application/json');
    try { x.timeout = 10000; } catch (e) {}
    x.onreadystatechange = function () {
      if (x.readyState !== 4) return;
      var j = {}; try { j = JSON.parse(x.responseText) || {}; } catch (e) {}
      if (x.status === 401) { location.reload(); return; }
      if (x.status >= 200 && x.status < 300) end(null, j); else end(x.status ? (j.err || 'Er ging iets mis (' + x.status + ')') : 'Geen verbinding met de server', null);
    };
    x.ontimeout = function () { end('Geen verbinding met de server', null); };
    try { x.send(body ? JSON.stringify(body) : null); } catch (e) { end('Geen verbinding met de server', null); }
  }
  function draw() {
    var m = $('mz'); m.className = 'mz' + (C.muziek ? ' aan' : ''); m.textContent = C.muziek ? 'Muziek aan' : 'Muziek uit'; m.setAttribute('aria-pressed', C.muziek ? 'true' : 'false');
    for (var i = 0; i < sl.length; i++) { if (document.activeElement !== $(sl[i][0]) && !(pend[sl[i][1]] !== undefined)) $(sl[i][0]).value = C[sl[i][1]]; $(sl[i][2]).textContent = $(sl[i][0]).value + '%'; }
  }
  function eigen() { // eigen omroepen: aan/uit, tussentijd en Nu; de tekst staat in /admin
    var L = C.eigen || [], sig = '', i, e, el, r, box = $('el');
    for (i = 0; i < L.length; i++) sig += L[i].id + '|' + L[i].tekst + ';';
    $('ec').hidden = !L.length;
    if (sig !== esig) {
      esig = sig; var h = '';
      for (i = 0; i < L.length; i++) h += '<div class="er" data-id="' + esc(L[i].id) + '"><p class="et">' + esc(L[i].tekst) + '</p><div class="ec2"><button type="button" class="ea">Uit</button><span class="em">elke</span><input class="emin" type="number" min="1" max="720" step="1"><span class="em2">min</span><button type="button" class="zb nu">Nu</button></div></div>';
      box.innerHTML = h; r = box.getElementsByTagName('div');
      for (i = 0; i < L.length; i++) (function (id) {
        var row = box.children[i], b = row.getElementsByTagName('button'), inp = row.getElementsByTagName('input')[0];
        b[0].onclick = function () { var x = find(id); if (x) { x.aan = !x.aan; zet(id, 'aan', x.aan); eigen(); } };
        inp.oninput = inp.onchange = function () { var v = parseInt(inp.value, 10); if (v >= 1 && v <= 720) { var x = find(id); if (x) { x.min = v; zet(id, 'min', v); } } };
        b[1].onclick = function () { stuur({ nu: id }, 'Wordt omgeroepen'); };
      })(L[i].id);
    }
    for (i = 0; i < L.length; i++) {
      e = L[i]; el = box.children[i]; if (!el) continue;
      var bt = el.getElementsByTagName('button')[0], ip = el.getElementsByTagName('input')[0];
      bt.className = 'ea' + (e.aan ? ' aan' : ''); bt.textContent = e.aan ? 'Aan' : 'Uit';
      if (document.activeElement !== ip && !(pend.eigen && pend.eigen[e.id] && pend.eigen[e.id].min !== undefined)) ip.value = e.min;
    }
  }
  function find(id) { var L = C.eigen || []; for (var i = 0; i < L.length; i++) if (L[i].id === id) return L[i]; return null; }
  function zet(id, k, v) { if (!pend.eigen) pend.eigen = {}; if (!pend.eigen[id]) pend.eigen[id] = {}; pend.eigen[id][k] = v; touched = new Date().getTime(); clearTimeout(timer); timer = setTimeout(flush, 120); }
  function stuur(b, ok) { api(b, function (err) { if (err) say(err); else say(ok, true); }); } // losse opdracht (een zin omroepen): los van de instellingen
  function speler(s, print) {
    var e = $('sp');
    if (!print) e.textContent = 'De omroep staat uit in de instellingen';
    else if (!s || !s.naam || s.sec === null || s.sec > 15) e.textContent = 'Geen speler verbonden';
    else e.textContent = 'Speler: ' + s.naam;
  }
  function antw(err, j) {
    busy = false;
    if (err) { say(err); return; }
    say(''); speler(j.speler, j.print); loaded = true;
    if (nodig()) { flush(); return; } // tijdens het verzenden is er alweer iets gewijzigd: de lokale stand blijft staan
    C = j.cfg; draw(); eigen();
  }
  function nodig() { for (var k in pend) if (pend.hasOwnProperty(k)) return true; return false; }
  function flush() {
    if (busy || !nodig()) return;
    var b = pend, w = {}, k, id; pend = {}; busy = true;
    for (k in b) if (b.hasOwnProperty(k)) w[k] = b[k];
    if (b.eigen) { w.eigen = []; for (id in b.eigen) if (b.eigen.hasOwnProperty(id)) { b.eigen[id].id = id; w.eigen.push(b.eigen[id]); } }
    api(w, function (err, j) { if (err) { for (k in b) if (b.hasOwnProperty(k) && k !== 'eigen' && pend[k] === undefined) pend[k] = b[k]; if (b.eigen) { if (!pend.eigen) pend.eigen = {}; for (id in b.eigen) if (b.eigen.hasOwnProperty(id) && !pend.eigen[id]) pend.eigen[id] = b.eigen[id]; } busy = false; say(err); timer = setTimeout(flush, 3000); return; } antw(null, j); });
  }
  function set(k, v) { pend[k] = v; C[k] = v; touched = new Date().getTime(); clearTimeout(timer); timer = setTimeout(flush, 120); }
  function haal() { if (busy || nodig() || new Date().getTime() - touched < 4000) return; busy = true; api(null, antw); }
  $('mz').onclick = function () { set('muziek', !C.muziek); draw(); };
  for (var i = 0; i < sl.length; i++) (function (s) {
    var el = $(s[0]), f = function () { $(s[2]).textContent = el.value + '%'; set(s[1], parseInt(el.value, 10) || 0); };
    el.oninput = f; el.onchange = f;
  })(sl[i]);
  function zeg() {
    var t = $('zt').value.replace(/^\s+|\s+$/g, ''); if (!t) return;
    $('zb').disabled = true;
    api({ zeg: t }, function (err) { $('zb').disabled = false; if (err) { say(err); return; } $('zt').value = ''; say('Wordt omgeroepen', true); $('zt').focus(); });
  }
  $('zb').onclick = zeg;
  $('zt').onkeydown = function (ev) { ev = ev || window.event; if (ev.keyCode === 13) { if (ev.preventDefault) ev.preventDefault(); zeg(); } };
  haal(); setInterval(haal, 4000);
})();
