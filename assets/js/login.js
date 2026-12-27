(function () {
  const $ = id => document.getElementById(id);
  // Al ingelogd met een account zonder toegang tot deze pagina? Dan wordt dat getoond, met de mogelijkheid om uit te loggen.
  fetch('api/me').then(r => r.json()).then(j => {
    if (j && j.name) { $('who').textContent = 'U bent ingelogd als ' + j.name + ' (' + (j.roleName || j.role) + '). Dit account heeft geen toegang tot deze pagina; log in met een ander account.'; $('who').hidden = false; $('out').hidden = false
      const L = $('pl'); (j.pages || []).forEach(x => { const li = document.createElement('li'), a = document.createElement('a'); a.href = x.url; a.textContent = x.name; li.appendChild(a); li.appendChild(document.createTextNode(' ' + x.desc)); L.appendChild(li) })
      if ((j.pages || []).length) $('pg').hidden = false }
  }).catch(() => {});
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
