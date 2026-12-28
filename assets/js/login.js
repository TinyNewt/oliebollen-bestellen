(function () {
  const $ = id => document.getElementById(id);
  // Al ingelogd met een account zonder toegang tot deze pagina? Dan alleen de melding, de pagina's waar dit account wel naartoe mag en Uitloggen (geen inlogformulier).
  const toonForm = () => { $('f').hidden = false; $('nt').hidden = false; $('u').focus() };
  const toonLinks = j => { const L = $('pl'); (j.pages || []).forEach(x => { const li = document.createElement('li'), a = document.createElement('a'); a.href = x.url; a.textContent = x.name; li.appendChild(a); li.appendChild(document.createTextNode(' ' + x.desc)); L.appendChild(li) }); if ((j.pages || []).length) $('pg').hidden = false };
  fetch('api/me').then(r => r.json()).then(j => {
    if (!(j && j.name)) { toonForm(); return }
    const wie = 'U bent ingelogd als ' + j.name + ' (' + (j.roleName || j.role) + '). ';
    $('out').hidden = false; $('who').hidden = false
    // Het sessiecookie is SameSite=Strict: bij een klik vanuit een andere app of site (de link in een mail) wordt het niet meegestuurd, ook al bent u ingelogd.
    // Mag dit account deze pagina wel openen? Dan één keer opnieuw laden vanaf deze pagina zelf: dan gaat het cookie wel mee.
    const hier = '/' + location.pathname.replace(/\/+$/, '').split('/').pop();
    if ((j.pages || []).some(x => x.name === hier)) {
      let eerder = Date.now(); try { eerder = +sessionStorage.getItem('ob_opnieuw') || 0 } catch (x) {} // zonder sessionStorage niet opnieuw proberen (geen lus)
      if (Date.now() - eerder > 20000) { try { sessionStorage.setItem('ob_opnieuw', String(Date.now())); $('who').textContent = wie + 'Even geduld, de pagina wordt geladen...'; location.replace(location.href); return } catch (x) {} }
      $('ttl').textContent = 'Pagina niet geladen';
      $('who').textContent = wie + 'U mag deze pagina openen, maar hij laadt niet vanzelf. Open hem via de link hieronder.';
      toonLinks(j); return
    }
    $('ttl').textContent = 'Geen toegang';
    $('who').textContent = wie + 'Dit account heeft geen toegang tot deze pagina. Wilt u met een ander account inloggen, log dan eerst uit.';
    toonLinks(j)
  }).catch(toonForm);
  $('f').addEventListener('submit', async e => {
    e.preventDefault(); $('err').textContent = ''; $('go').disabled = true;
    try {
      const r = await fetch('api/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ username: $('u').value.trim(), password: $('p').value }) });
      let j = {}; try { j = await r.json() } catch (x) {}
      if (j.ok) { location.reload(); return }
      $('err').textContent = j.err || 'Inloggen mislukt (' + r.status + ').'; $('p').value = ''; $('p').focus();
    } catch (x) { $('err').textContent = 'Geen verbinding met de server.' }
    $('go').disabled = false;
  });
  $('out').addEventListener('click', async () => { try { await fetch('api/logout', { method: 'POST' }) } catch (x) {} location.reload() });
})();
