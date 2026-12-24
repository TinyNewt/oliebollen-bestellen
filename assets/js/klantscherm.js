// Scherm voor klanten aan de kraam: alleen nummers (wordt gebakken / klaar). Bewust eenvoudig JavaScript (ES5) voor een oude tablet.
// De tijd komt van de server; elke 5 seconden wordt vernieuwd.
(function () {
  var $ = function (id) { return document.getElementById(id); };
  var KEY = (location.search.match(/[?&]key=([^&]*)/) || [])[1] || '';
  var START = new Date().getTime(), D = null, got = 0, lastOk = 0, errMsg = '', sig = '', prev = null, newUntil = {};
  var TICK = ['Heerlijk warm uit de pan', 'Vers gebakken met poedersuiker', 'Staat uw nummer in het groen? Kom ze halen!', 'Oliebollen, appelbeignets en nog veel meer', 'Een goed uiteinde en een gelukkig nieuwjaar', 'Even geduld, goed ding wil tijd hebben'], ti = 0;
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function p2(n) { return (n < 10 ? '0' : '') + n; }
  function serverNow() { return D ? new Date((D.now + D.tzoff + (new Date().getTime() - got) / 1000) * 1000) : null; }

  function get() {
    var x = new XMLHttpRequest();
    x.open('GET', 'api/klant/data' + (KEY ? '?key=' + KEY : ''), true);
    x.timeout = 8000;
    x.onreadystatechange = function () {
      if (x.readyState !== 4) return;
      var j = null; try { j = JSON.parse(x.responseText); } catch (e) {}
      if (x.status === 200 && j && j.open) { D = j; got = new Date().getTime(); lastOk = got; errMsg = ''; draw(); if (got - START > 6 * 3600 * 1000) location.reload(); }
      else { errMsg = (j && j.err) ? j.err : 'Geen verbinding'; if (x.status === 403) D = null; draw(); }
    };
    try { x.send(); } catch (e) { errMsg = 'Geen verbinding'; draw(); }
  }

  function chips(list, ready) {
    var h = '', i, c;
    for (i = 0; i < list.length; i++) { c = 'ch' + (list[i].t === 'k' ? ' k' : '') + (ready && newUntil[list[i].n] > new Date().getTime() ? ' new' : ''); h += '<span class="' + c + '">' + esc(list[i].n) + '</span>'; }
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
  function empty(a, b) { return '<div class="emp"><div class="e1">' + a + '</div><div class="e2">' + b + '</div></div>'; }

  function draw() {
    var now = serverNow(), i, off = '';
    if (errMsg || (new Date().getTime() - lastOk) > 30000) off = D ? 'Geen verbinding, de gegevens kunnen verouderd zijn' : errMsg;
    $('off').hidden = !off; $('off').innerHTML = esc(off);
    if (!D) { $('busy').innerHTML = ''; $('rdy').innerHTML = ''; sig = ''; return; }
    $('clock').innerHTML = p2(now.getUTCHours()) + ':' + p2(now.getUTCMinutes());
    var a = D.today.split('-'), y = +a[0] + (+a[1] >= 11 ? 1 : 0); $('ttl').innerHTML = 'Gelukkig ' + y + '!';
    // nieuw klaar: even laten oplichten
    var cur = {}, t = new Date().getTime();
    for (i = 0; i < D.ready.length; i++) { cur[D.ready[i].n] = 1; if (prev && !prev[D.ready[i].n]) newUntil[D.ready[i].n] = t + 30000; }
    prev = cur;
    var nw = []; for (i = 0; i < D.ready.length; i++) if (newUntil[D.ready[i].n] > t) nw.push(D.ready[i].n);
    var s = JSON.stringify([D.open, D.ready, nw]);
    if (s === sig) return; sig = s;
    $('busy').innerHTML = D.open.length ? chips(D.open, false) : empty('Alles is klaar!', 'Bestel gerust aan de kraam');
    $('rdy').innerHTML = D.ready.length ? chips(D.ready, true) : empty('Nog niets klaar', 'Straks staat hier uw nummer');
    fit($('busy'), $('bm')); fit($('rdy'), $('rm'));
  }

  // confetti: een paar blokjes die langzaam naar beneden vallen
  (function () {
    var c = $('conf'), col = ['#ff6b9a', '#ffd24d', '#5fd3ff', '#a6ff8a', '#ff9f43', '#c58bff'], i, e;
    for (i = 0; i < 18; i++) { e = document.createElement('i'); e.style.left = (3 + i * 5.4) + '%'; e.style.background = col[i % col.length]; e.style.animationDelay = e.style.webkitAnimationDelay = (-(i * 1.7) % 9) + 's'; e.style.animationDuration = e.style.webkitAnimationDuration = (7 + (i % 5)) + 's'; c.appendChild(e); }
  })();
  $('tick').innerHTML = esc(TICK[0]);
  setInterval(function () { ti = (ti + 1) % TICK.length; $('tick').innerHTML = esc(TICK[ti]); }, 7000);
  window.onresize = function () { sig = ''; draw(); };
  get(); setInterval(get, 5000); setInterval(function () { if (D) draw(); }, 5000);
})();
