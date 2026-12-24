// Klik- en invoeracties zonder inline-scripts (nodig voor een strenge Content Security Policy).
// Elementen dragen data-onclick / data-onchange / data-oninput / data-onblur / data-onfocus met een veilige opdracht, bijv. data-onclick="st(5,'paid')".
// Er wordt niets geëvalueerd: alleen functies die de pagina met UI.reg({...}) heeft aangemeld worden aangeroepen, met letterlijke argumenten (getal, tekst, true/false, this, this.value, this.checked).
(function () {
  const F = { logout: async () => { try { await fetch('api/logout', { method: 'POST' }) } catch (e) {} location.reload() } }; // sessie-cookie wissen; de pagina toont dan weer het inlogformulier
  window.UI = { reg: o => Object.assign(F, o),
    // HTML van de server (mailvoorbeeld, gesloten-/seizoenpagina) bevat style="..."; dat wordt data-style zodat de CSP niet klaagt
    ns: h => String(h == null ? '' : h).replace(/(\s)style=/gi, '$1data-style=') };
  const splitTop = (s, sep) => { const out = []; let cur = '', q = null; for (let i = 0; i < s.length; i++) { const c = s[i];
    if (q) { cur += c; if (c === '\\') cur += s[++i] || ''; else if (c === q) q = null; } else if (c === "'" || c === '"') { q = c; cur += c; } else if (c === sep) { out.push(cur); cur = ''; } else cur += c; }
    out.push(cur); return out.map(x => x.trim()); };
  const val = (a, el) => {
    if (a === 'this') return el; if (a === 'this.value') return el.value; if (a === 'this.checked') return el.checked;
    if (a === 'true') return true; if (a === 'false') return false; if (a === '') return undefined;
    if (/^-?\d+(\.\d+)?$/.test(a)) return +a;
    const m = a.match(/^(['"])([\s\S]*)\1$/); if (m) return m[2].replace(/\\(.)/g, '$1');
    throw new Error('Onbekend argument: ' + a);
  };
  function run(code, el, ev) {
    for (const st of splitTop(code, ';').filter(Boolean)) {
      if (st === 'return false') { ev.preventDefault(); continue; }
      let m = st.match(/^this\.(select)\(\)$/); if (m) { el[m[1]](); continue; }
      m = st.match(/^([A-Za-z_$][\w$]*)\(([\s\S]*)\)$/); if (!m) throw new Error('Onbekende opdracht: ' + st);
      const f = F[m[1]]; if (typeof f !== 'function') throw new Error('Niet aangemeld: ' + m[1]);
      f.apply(null, m[2].trim() === '' ? [] : splitTop(m[2], ',').map(a => val(a, el)));
    }
  }
  const hook = (evt, attr) => document.addEventListener(evt, ev => {
    const t = ev.target && ev.target.closest ? ev.target.closest('[' + attr + ']') : null;
    if (t) run(t.getAttribute(attr), t, ev);
  });
  hook('click', 'data-onclick'); hook('change', 'data-onchange'); hook('input', 'data-oninput'); hook('focusout', 'data-onblur'); hook('focusin', 'data-onfocus');
  // Inline stijlen (style="...") worden door een strenge CSP geblokkeerd (en geven meldingen in de console). Daarom staat in de opmaak data-style="..."; die wordt hier via CSSOM (el.style) toegepast, en dat is wel toegestaan.
  const done = new WeakSet();
  const fix = el => { if (done.has(el)) return; const s = el.getAttribute && el.getAttribute('data-style'); if (s) { done.add(el); el.style.cssText = s; } };
  const fixTree = n => { if (n.nodeType !== 1) return; fix(n); n.querySelectorAll('[data-style]').forEach(fix); };
  new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(fixTree))).observe(document.documentElement, { childList: true, subtree: true });
  document.addEventListener('DOMContentLoaded', () => { document.querySelectorAll('[data-style]').forEach(fix);
    // Afbeelding verbergen als ze niet laadt (voorheen onerror="this.remove()")
    document.querySelectorAll('img[data-hideonerror]').forEach(i => { i.addEventListener('error', () => i.remove()); if (i.complete && i.naturalWidth === 0) i.remove(); }); });
})();

// Eigen meldings- en keuzevenster (vervangt alert/confirm/prompt; werkt goed op mobiel). Het DOM wordt pas bij het eerste gebruik gemaakt; de opmaak staat in assets/css/dlg.css.
// UI.dlg({title, body (html), input (placeholder, leeg = geen invoerveld), value, type, buttons:[{t,v,cls}], noCancel}) geeft {v,text} of null bij annuleren/Escape.
// UI.alert(tekst) / UI.confirm(tekst,{ok,title}) geeft true/false / UI.prompt(tekst,{value,type,ok,title}) geeft tekst of null. Vensters komen altijd een voor een.
(function () {
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const txt = s => String(s == null ? '' : s).split(/\n{2,}/).map(p => '<p>' + esc(p).replace(/\n/g, '<br>') + '</p>').join('');
  let box, t, b, inp, btns, res = null, last = null, queue = Promise.resolve();
  function build() {
    if (box) return;
    box = document.createElement('div'); box.className = 'dlgback'; box.hidden = true;
    box.innerHTML = '<div class="dlgbox" role="dialog" aria-modal="true" aria-labelledby="dlgt"><h3 id="dlgt"></h3><div class="dlgb"></div><input class="dlgi" type="text" maxlength="200" autocomplete="off" hidden><div class="dlgbtns"></div></div>';
    document.body.appendChild(box);
    t = box.querySelector('h3'); b = box.querySelector('.dlgb'); inp = box.querySelector('.dlgi'); btns = box.querySelector('.dlgbtns');
    inp.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); const f = btns.querySelector('button'); if (f) f.click(); } });
    document.addEventListener('keydown', e => {
      if (!res) return;
      if (e.key === 'Escape') { e.preventDefault(); close(null); return; }
      if (e.key === 'Tab') { // focus blijft in het venster
        const f = [...box.querySelectorAll('input:not([hidden]),button')]; if (!f.length) return;
        const i = f.indexOf(document.activeElement);
        if (e.shiftKey && i <= 0) { e.preventDefault(); f[f.length - 1].focus(); } else if (!e.shiftKey && (i === f.length - 1 || i < 0)) { e.preventDefault(); f[0].focus(); }
      }
    });
  }
  function close(v) { const r = res; if (!r) return; res = null; box.hidden = true; document.body.classList.remove('dlg-open'); const text = inp.type === 'password' ? inp.value : inp.value.trim(); inp.value = ''; inp.type = 'text';
    if (last && last.focus) try { last.focus(); } catch (e) {} r(v == null ? null : { v, text }); }
  function show(o) {
    build(); last = document.activeElement;
    t.textContent = o.title || 'Let op'; b.innerHTML = o.body || '';
    inp.hidden = !o.input && o.value == null; inp.type = o.type || 'text'; inp.value = o.value == null ? '' : o.value; inp.placeholder = o.input && o.input !== true ? o.input : ''; inp.readOnly = !!o.readonly;
    btns.innerHTML = '';
    (o.buttons || []).concat(o.noCancel ? [] : [{ t: 'Annuleren', v: null, cls: 'dlgx' }]).forEach(x => {
      const e = document.createElement('button'); e.type = 'button'; e.className = x.cls || ''; e.textContent = x.t; e.addEventListener('click', () => close(x.v == null ? null : x.v)); btns.appendChild(e); });
    box.hidden = false; document.body.classList.add('dlg-open');
    const f = !inp.hidden ? inp : btns.querySelector('button'); if (f) { f.focus(); if (!inp.hidden) inp.select(); }
    return new Promise(r => { res = r; });
  }
  const dlg = o => { const p = queue.then(() => show(o)); queue = p.catch(() => {}); return p; };
  const split = (m, d) => { m = String(m == null ? '' : m); const i = m.indexOf('\n\n'); return i > 0 && i < 70 ? { title: m.slice(0, i), body: txt(m.slice(i + 2)) } : { title: d, body: txt(m) }; };
  Object.assign(window.UI, { dlg, dlgOpen: () => !!res,
    alert: async (m, o) => { o = o || {}; const x = split(m, o.title || 'Let op'); await dlg({ title: x.title, body: x.body, buttons: [{ t: 'OK', v: 'ok', cls: 'pri' }], noCancel: true }); },
    confirm: async (m, o) => { o = o || {}; const x = split(m, o.title || 'Bevestigen'); const c = await dlg({ title: x.title, body: x.body, buttons: [{ t: o.ok || 'Ja, doorgaan', v: 'ok', cls: 'pri' }] }); return !!c; },
    prompt: async (m, o) => { o = o || {}; const x = split(m, o.title || 'Invullen'); const c = await dlg({ title: x.title, body: x.body, input: o.placeholder || true, value: o.value || '', type: o.type, readonly: o.readonly, buttons: [{ t: o.ok || 'OK', v: 'ok', cls: 'pri' }] }); return c ? c.text : null; } });
})();
