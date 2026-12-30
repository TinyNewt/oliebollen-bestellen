// Inlogpagina: bewust in eenvoudig JavaScript (ES5, XMLHttpRequest in plaats van fetch) zodat ook een oude tablet (bijv. een iPad met iOS 9) kan inloggen.
(function () {
  function $(id) { return document.getElementById(id); }
  // JSON-aanroep met XMLHttpRequest. cb(status, json); status 0 = geen verbinding.
  function api(url, method, body, cb) {
    var x = new XMLHttpRequest(), done = false;
    function klaar(st, j) { if (!done) { done = true; cb(st, j); } }
    x.open(method, url, true);
    if (body) x.setRequestHeader('Content-Type', 'application/json');
    x.onreadystatechange = function () {
      if (x.readyState !== 4) return;
      var j = {}; try { j = JSON.parse(x.responseText); } catch (e) {}
      klaar(x.status, j);
    };
    x.onerror = function () { klaar(0, {}); };
    try { x.send(body ? JSON.stringify(body) : null); } catch (e) { klaar(0, {}); }
  }
  // Al ingelogd met een account zonder toegang tot deze pagina? Dan alleen de melding, de pagina's waar dit account wel naartoe mag en Uitloggen (geen inlogformulier).
  function toonForm() { $('f').hidden = false; $('nt').hidden = false; try { $('u').focus(); } catch (e) {} }
  function toonLinks(j) {
    var L = $('pl'), p = j.pages || [], i, li, a;
    for (i = 0; i < p.length; i++) {
      li = document.createElement('li'); a = document.createElement('a');
      a.href = p[i].url; a.textContent = p[i].name; li.appendChild(a); li.appendChild(document.createTextNode(' ' + p[i].desc)); L.appendChild(li);
    }
    if (p.length) $('pg').hidden = false;
  }
  api('api/me', 'GET', null, function (st, j) {
    if (!(j && j.name)) { toonForm(); return; }
    var wie = 'U bent ingelogd als ' + j.name + ' (' + (j.roleName || j.role) + '). ', i, hier, eerder, pg = j.pages || [], mag = false;
    $('out').hidden = false; $('who').hidden = false;
    // Het sessiecookie is SameSite=Strict: bij een klik vanuit een andere app of site (de link in een mail) wordt het niet meegestuurd, ook al bent u ingelogd.
    // Mag dit account deze pagina wel openen? Dan een keer opnieuw laden vanaf deze pagina zelf: dan gaat het cookie wel mee.
    hier = '/' + location.pathname.replace(/\/+$/, '').split('/').pop();
    for (i = 0; i < pg.length; i++) if (pg[i].name === hier) mag = true;
    if (mag) {
      eerder = new Date().getTime(); try { eerder = +sessionStorage.getItem('ob_opnieuw') || 0; } catch (x) {} // zonder sessionStorage niet opnieuw proberen (geen lus)
      if (new Date().getTime() - eerder > 20000) { try { sessionStorage.setItem('ob_opnieuw', String(new Date().getTime())); $('who').textContent = wie + 'Even geduld, de pagina wordt geladen...'; location.replace(location.href); return; } catch (x) {} }
      $('ttl').textContent = 'Pagina niet geladen';
      $('who').textContent = wie + 'U mag deze pagina openen, maar hij laadt niet vanzelf. Open hem via de link hieronder.';
      toonLinks(j); return;
    }
    $('ttl').textContent = 'Geen toegang';
    $('who').textContent = wie + 'Dit account heeft geen toegang tot deze pagina. Wilt u met een ander account inloggen, log dan eerst uit.';
    toonLinks(j);
  });
  $('f').addEventListener('submit', function (e) {
    e.preventDefault(); $('err').textContent = ''; $('go').disabled = true;
    api('api/login', 'POST', { username: $('u').value.replace(/^\s+|\s+$/g, ''), password: $('p').value }, function (st, j) {
      if (j.ok) { location.reload(); return; }
      $('err').textContent = st === 0 ? 'Geen verbinding met de server.' : (j.err || 'Inloggen mislukt (' + st + ').');
      if (st !== 0) { $('p').value = ''; $('p').focus(); }
      $('go').disabled = false;
    });
  }, false);
  $('out').addEventListener('click', function () { api('api/logout', 'POST', null, function () { location.reload(); }); }, false);
})();
