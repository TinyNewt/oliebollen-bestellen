// Bediening van de omroep: muziek aan/uit, volume muziek, volume stem en muziek tijdens een omroep. Elke wijziging gaat direct naar de server (geen opslaan-knop).
// Bewust in oud, eenvoudig JavaScript (ES5, zonder fetch/Promise) zodat de pagina ook op een oude tablet werkt.
(function () {
  var C = { muziek: false, vMuziek: 0, vStem: 0, dempen: 0 }, sl = [['vm', 'vMuziek', 'vmv'], ['vs', 'vStem', 'vsv'], ['dm', 'dempen', 'dmv']], pend = {}, timer = 0, busy = false, touched = 0, toastT = 0, loaded = false;
  function $(id) { return document.getElementById(id); }
  function say(t) { var e = $('toast'); clearTimeout(toastT); if (!t) { e.hidden = true; return; } e.textContent = t; e.hidden = false; }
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
  function speler(s, print) {
    var e = $('sp');
    if (!print) e.textContent = 'De omroep staat uit in de instellingen';
    else if (!s || !s.naam || s.sec === null || s.sec > 15) e.textContent = 'Geen speler verbonden';
    else e.textContent = 'Speler: ' + s.naam;
  }
  function antw(err, j) {
    busy = false;
    if (err) { say(err); return; }
    say(''); C = j.cfg; speler(j.speler, j.print); loaded = true;
    if (nodig()) { flush(); return; } // tijdens het verzenden is er alweer iets gewijzigd
    draw();
  }
  function nodig() { for (var k in pend) if (pend.hasOwnProperty(k)) return true; return false; }
  function flush() {
    if (busy || !nodig()) return;
    var b = pend; pend = {}; busy = true; api(b, function (err, j) { if (err) { for (var k in b) if (b.hasOwnProperty(k) && pend[k] === undefined) pend[k] = b[k]; busy = false; say(err); timer = setTimeout(flush, 3000); return; } antw(null, j); });
  }
  function set(k, v) { pend[k] = v; C[k] = v; touched = new Date().getTime(); clearTimeout(timer); timer = setTimeout(flush, 120); }
  function haal() { if (busy || nodig() || new Date().getTime() - touched < 4000) return; busy = true; api(null, antw); }
  $('mz').onclick = function () { set('muziek', !C.muziek); draw(); };
  for (var i = 0; i < sl.length; i++) (function (s) {
    var el = $(s[0]), f = function () { $(s[2]).textContent = el.value + '%'; set(s[1], parseInt(el.value, 10) || 0); };
    el.oninput = f; el.onchange = f;
  })(sl[i]);
  haal(); setInterval(haal, 4000);
})();
