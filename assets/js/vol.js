// Volledig scherm voor het kijkscherm, het klantscherm en de kraam.
// Een browser staat volledig scherm alleen toe na een aanraking, dus: een keer ergens tikken is genoeg (en na het verlaten van volledig scherm weer een tik).
// Daarnaast: scherm aan laten blijven (waar de browser dat kan) en de pagina als app op het beginscherm kunnen zetten (start dan zonder adresbalk).
// Eenvoudig JavaScript (ES5) voor oudere tablets.
(function () {
  var d = document, e = d.documentElement, pill = null, hideT = 0, lock = null;
  if (/[?&](preview|demo)=/.test(location.search)) return; // voorbeeld in het beheer (een slide of het live voorbeeld): geen volledig scherm
  if (d.getElementById('prods') && (window.innerWidth || e.clientWidth) < 740) return; // /kraam op een telefoon: geen volledig scherm, de pagina scrolt gewoon
  var req = e.requestFullscreen || e.webkitRequestFullscreen || e.mozRequestFullScreen || e.msRequestFullscreen;
  function isFull() { return !!(d.fullscreenElement || d.webkitFullscreenElement || d.mozFullScreenElement || d.msFullscreenElement); }
  var isApp = (function () { // bij het laden al als app geopend (zonder adresbalk)? dan is een tik niet nodig
    try { if (navigator.standalone) return true; if (window.matchMedia && (matchMedia('(display-mode: fullscreen)').matches || matchMedia('(display-mode: standalone)').matches)) return true; } catch (x) {}
    return false;
  })();

  // Pagina-app: een manifest met de huidige link (ook de sleutel), zodat "Toevoegen aan startscherm" een app maakt die zonder adresbalk start.
  (function () {
    var seg = location.pathname.replace(/\/+$/, '').split('/').pop();
    if (!/^(kijkscherm|klantscherm|kraam)$/.test(seg)) return;
    var l = d.createElement('link'); l.rel = 'manifest';
    l.href = 'api/manifest?u=' + encodeURIComponent(location.pathname + location.search);
    d.head.appendChild(l);
  })();

  // Kijkscherm en klantscherm worden niet bediend: vegen, uitrekken en omlaag trekken (pagina verversen) doen niets, zodat het scherm niet verschuift.
  if (/^(kijkscherm|klantscherm)$/.test(location.pathname.replace(/\/+$/, '').split('/').pop())) {
    d.addEventListener('touchmove', function (ev) { ev.preventDefault(); }, { passive: false });
    d.addEventListener('gesturestart', function (ev) { ev.preventDefault(); }, false);
    d.addEventListener('contextmenu', function (ev) { ev.preventDefault(); }, false);
  }

  function keep() { // scherm niet laten uitgaan
    try {
      if (navigator.wakeLock && !lock && !d.hidden) navigator.wakeLock.request('screen').then(function (l) { lock = l; l.addEventListener('release', function () { lock = null; }); }, function () {});
    } catch (x) {}
  }
  function hint(show) {
    if (!req || isApp) return;
    if (!pill) {
      pill = d.createElement('div'); pill.appendChild(d.createTextNode('Tik op het scherm voor volledig scherm'));
      var s = pill.style; s.position = 'fixed'; s.left = '50%'; s.bottom = '14px'; s.webkitTransform = s.transform = 'translateX(-50%)'; s.background = 'rgba(0,0,0,.72)'; s.color = '#fff'; s.font = '600 15px/1.2 system-ui,Arial,sans-serif'; s.padding = '9px 16px'; s.borderRadius = '20px'; s.zIndex = '99999'; s.pointerEvents = 'none'; s.whiteSpace = 'nowrap';
      s.webkitTransition = s.transition = 'opacity .6s'; s.opacity = '0'; d.body.appendChild(pill);
    }
    clearTimeout(hideT);
    pill.style.opacity = show ? '1' : '0';
    if (show) hideT = setTimeout(function () { pill.style.opacity = '0'; }, 10000);
  }
  function go() {
    keep();
    if (!req || isFull() || isApp) return;
    try { var p = req.call(e); if (p && p['catch']) p['catch'](function () {}); } catch (x) {}
  }
  function change() { if (isFull()) hint(false); else hint(true); }

  var ev = ['click', 'touchend', 'keydown'], i;
  for (i = 0; i < ev.length; i++) d.addEventListener(ev[i], go, true);
  ev = ['fullscreenchange', 'webkitfullscreenchange', 'mozfullscreenchange', 'MSFullscreenChange'];
  for (i = 0; i < ev.length; i++) d.addEventListener(ev[i], change, false);
  d.addEventListener('visibilitychange', function () { if (!d.hidden) keep(); }, false);
  if (d.body) hint(true); else d.addEventListener('DOMContentLoaded', function () { hint(true); }, false);
})();
