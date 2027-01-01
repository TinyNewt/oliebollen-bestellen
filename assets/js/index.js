
const $=id=>document.getElementById(id), eur=c=>'€ '+(c/100).toFixed(2).replace('.',','),
 esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';'),
 day=d=>new Date(d+'T12:00').toLocaleDateString('nl-NL',{weekday:'long',day:'numeric',month:'long'}),
 api=(u,m,b)=>fetch(u,{method:m||'GET',headers:{'Content-Type':'application/json'},body:b&&JSON.stringify(b)}).then(r=>r.json());
let cfg,qty={},qt,pb={};
const PAGE=/\/opmerking(en)?\/?$/.test(location.pathname); // /opmerking(en): altijd toegestaan, ongeacht de instelling
const fs=s=>{s=String(s).replace(/(\d{1,2})\.(\d{2})/g,'$1:$2');return /^\d{1,2}:\d{2}\s*-\s*\d{1,2}:\d{2}$/.test(s)?s+' uur':s}; // in de database staat 10:30 - 11:00; bij het tonen komt er ' uur' achter
const OVRP=/\/voorrang\/?$/.test(location.pathname);let OVR=false,LINK=null,LINKK='',FREE=false; // OVR: alleen actief als de pagina /voorrang is én het in het beheer aanstaat; /voorrang: tijdblokken en productlimieten worden genegeerd
let EXT=PAGE; // extra velden: via de link onder het formulier, of direct via .../opmerking
const showExt=()=>{EXT=true;document.body.classList.add('ext')};
const skin=()=>{const b=(cfg&&cfg.brand)||{}; // naam, logo en pictogram uit config.php
  if(b.name)document.title='Bestel oliebollen - '+b.name;
  if(b.icon&&!document.querySelector('link[rel~=icon]'))[['icon','32x32'],['icon','192x192'],['apple-touch-icon','']].forEach(([r,z])=>{const l=document.createElement('link');l.rel=r;l.href=b.icon;if(z)l.sizes=z;document.head.appendChild(l)});
  const h=document.querySelector('header');if(b.logo&&h&&!$('lg')){const i=new Image();i.id='lg';i.alt=b.name||'';i.addEventListener('error',()=>i.remove());i.src=b.logo;h.prepend(i)}};
const foot=()=>{const f=(cfg&&cfg.footer)||{},x=$('ftx');if(!x)return;const p=[];if(f.name)p.push(esc(f.name));if(f.phone)p.push(f.tel?`<a href="tel:${esc(f.tel)}">${esc(f.phone)}</a>`:esc(f.phone));if(f.url)p.push(`<a href="${esc(f.url)}">${esc(f.site)}</a>`);x.innerHTML=p.length?p.join(' &middot; ')+' &middot; ':''}; // voettekst uit config.php
async function init(){
  const sp=new URLSearchParams(location.search),o=sp.get('o');
  if(o!==null&&sp.get('b')==='1'){location.replace('zak?nr='+(parseInt(sp.get('z'),10)||0)+'&van='+(parseInt(sp.get('n'),10)||0));return} // oud overzak-label: toont niets van de bestelling, alleen de gewone zakpagina
  if(o!==null)return result(o);
  cfg=await api('api/config');foot();skin();{const ml=$('maplnk');if(ml){if(cfg.maps)ml.href=cfg.maps;if(cfg.pickup){ml.textContent=cfg.pickup;$('pk').hidden=false}}}
  try{ // doorsturen naar het hoofdadres (instelling in het beheer; ?nobase=1 slaat over)
    if(cfg.forceBase&&cfg.base&&!/[?&]nobase=/.test(location.search)){const b=new URL(cfg.base);
      if(b.origin!==location.origin){const m=location.pathname.match(/\/(opmerking|voorrang)\/?$/);location.replace(cfg.base.replace(/\/$/,'')+(m?'/'+m[1]:'/')+location.search+location.hash);return}}
  }catch(e){}
  OVR=OVRP&&cfg.allowOverride!==false;
  const K=new URLSearchParams(location.search).get('k'); // eenmalige link met vaste datum/tijd
  if(K!==null){
    LINK=await api('api/link/'+encodeURIComponent(K)).catch(()=>({err:'Deze link werkt nu niet. Probeer het later opnieuw.'}));
    if(LINK.err)return $('app').innerHTML='<p class="err"><b>'+esc(LINK.err)+'</b> Neem contact met ons op voor een nieuwe link of kom langs bij de kraam.</p>';
    LINKK=K;OVR=!LINK.caps; // limieten alleen als dat bij de link is aangevinkt; beide betaalopties
  }
  if(cfg.seasonStopped&&!LINK&&!OVR){ // seizoen gestopt: alleen een melding en na 20 seconden door naar de website (eenmalige links en /voorrang blijven werken)
    const URLW=cfg.stopUrl;let n=cfg.stopSecs;
    $('app').innerHTML='<div class="card" data-style="text-align:center">'+UI.ns(cfg.stopHtml)+'</div>';
    if(URLW)window.RD=setInterval(()=>{n--;if($('cd'))$('cd').textContent=n;if(n<=0){clearInterval(window.RD);location.href=URLW}},1000);
    return}
  if(LINK&&LINK.closed)return $('app').innerHTML='<div class="card" data-style="text-align:center"><p class="err"><b>Deze link is niet meer geldig.</b></p><p>'+(LINK.date?'Bestellen voor afhalen op '+esc(day(LINK.date))+' '+esc(String(LINK.date).slice(0,4))+' is niet meer mogelijk.':'Bestellen via deze link is niet meer mogelijk.')+' Neem gerust contact met ons op, of kom langs bij de kraam.</p></div>';
  if(!LINK&&cfg.closed)return $('app').innerHTML=UI.ns(cfg.closedHtml)||'<p class="err"><b>Online bestellen is gesloten.</b></p>';
  if(!LINK&&!OVR&&/^\d{4}-\d\d-\d\d \d\d:\d\d/.test(cfg.deadline||'')){const bd=$('bdl');if(bd){bd.innerHTML='Bestellen kan tot <b>'+esc(day(cfg.deadline.slice(0,10)))+'</b>, '+esc(cfg.deadline.slice(11,16))+' uur';bd.hidden=false}} // alleen op de gewone site, niet bij een eenmalige link of voorrang
  const deals=p=>{const g=p.group||p.id,d={};cfg.products.filter(x=>(x.group||x.id)===g).forEach(x=>(x.deals||[]).forEach(e=>d[e.qty]=d[e.qty]||e.price));
    return Object.entries(d).sort((a,b)=>b[0]-a[0]).map(([q,c])=>q+' voor '+eur(c)).join(' · ')};
  const notes=Object.values(cfg.products.reduce((m,p)=>{if(p.group)(m[p.group]=m[p.group]||[]).push(p);return m},{}))
    .filter(a=>a.length>1&&a.some(p=>(p.deals||[]).length)).map(a=>a.map(p=>esc(p.name)).join(' en ')+' tellen samen mee voor de staffelkorting.').join('<br>');
  const CM=LINK?LINK.cashmode:(cfg.noPayDeadline?'pickup':'deadline'), CASH=LINK?CM!=='off':(OVR||cfg.allowCash!==false); // instelbaar in het beheer
  if(!CASH&&!cfg.mollie)return $('app').innerHTML='<p class="err"><b>Online bestellen is nu niet mogelijk.</b> Kom gerust langs bij de kraam.</p>';
  const payBy=LINK?LINK.payBy:String(cfg.deadline).slice(0,10), payByTxt=payBy>=new Date().toLocaleDateString('sv-SE')?'uiterlijk <b>'+day(payBy)+'</b>':'<b>vóór het afhalen</b>';
  const cashNote=CM==='pickup'?`<div class="dl" id="cashnote" hidden>U betaalt contant of met pin bij het afhalen.</div>`:`<div class="dl" id="cashnote" hidden><b>Let op:</b> bij contant of met pin betalen moet u ${payByTxt} bij de kraam betaald hebben. De bestelling moet vóór die deadline betaald zijn.</div>`;
  if(LINK&&LINK.xdates&&LINK.xdates.length&&CM!=='pickup')PAYNOTE=d=>{const n=$('cashnote');if(!n)return;const pb=(LINK.payByX&&LINK.payByX[d])||payBy;n.innerHTML='<b>Let op:</b> bij contant of met pin betalen moet u '+(pb>=new Date().toLocaleDateString('sv-SE')?'uiterlijk <b>'+day(pb)+'</b>':'<b>vóór het afhalen</b>')+' bij de kraam betaald hebben. De bestelling moet vóór die deadline betaald zijn.'};
  const NOTE=PAGE||cfg.allowNote!==false, PB=PAGE||cfg.allowPerbag!==false; // instelbaar in het beheer
  $('app').innerHTML=`<form id="f">
  <p data-style="margin:10px 0 0;text-align:center"><small>Liever op papier? Dat kan nog steeds, zoals van ouds: haal bij de kraam een bestelformulier, vul het in en betaal daar.</small></p>
  <div class="card">${PB?`<p class="xt" data-style="margin:0 0 6px"><small><b>Verpakkingswens:</b> vul eerst het aantal in; onder dat product verschijnt dan het veld &lsquo;Aantal per zakje&rsquo;.</small></p>`:''}${cfg.products.map(p=>`<div class="p"><div>${esc(p.name)}<small>${eur(p.price)} per stuk${deals(p)?' · '+deals(p):''}</small>${PB?`<label class="pb xt" id="pbl_${p.id}" hidden>Aantal per zakje <input type="number" name="zakje-${p.id}" inputmode="numeric" min="1" max="999" placeholder="-" aria-label="Aantal ${esc(p.name)} per zakje" data-oninput="setpb('${p.id}',this.value)"></label>`:''}</div>
   <div class="st"><button type="button" data-onclick="step('${p.id}',-1)">−</button><input class="qn" id="q_${p.id}" type="number" inputmode="numeric" min="0" max="999" value="0" aria-label="Aantal ${esc(p.name)}" data-onfocus="this.select()" data-oninput="setq('${p.id}',this.value)" data-onblur="fixq('${p.id}',this)"><button type="button" data-onclick="step('${p.id}',1)">+</button></div></div>`).join('')}
   ${notes?`<p data-style="margin:8px 0 0"><small>${notes}</small></p>`:''}<div class="tot" id="tot"></div><div class="nudge" id="nudge" hidden></div></div>
  ${LINK&&LINK.message?`<div class="card" data-style="white-space:pre-line">${esc(LINK.message)}</div>`:''}
  ${LINK&&LINK.choose?`<div class="card" id="when"><b>Wanneer komt u ophalen?</b><div class="two" data-style="margin-top:6px"><select id="d" required></select><select id="t" required></select></div>${LINK.free?(LINK.free.fixed?`<div id="ftw" hidden data-style="margin-top:8px"><input id="ft" type="hidden" value="${esc(LINK.free.from)}"><b>Afhaaltijd: ${esc(LINK.free.from)} uur</b></div>`:`<div id="ftw" hidden data-style="margin-top:8px"><label>Welke tijd komt u ophalen?<br><input id="ft" type="time" step="300" min="${esc(LINK.free.from)}" max="${esc(LINK.free.to)}" data-style="width:150px"></label><br><small>Kies een tijd tussen ${esc(LINK.free.from)} en ${esc(LINK.free.to)} uur.</small></div>`):''}${LINK.label?'<small>Link voor: '+esc(LINK.label)+'</small>':''}${LINK.disc?'<br><b>Korting via deze link: '+esc(LINK.disc)+'</b>':''}</div>`
  :LINK?`<div class="card" id="when"><b>Afhalen</b><br>${day(LINK.date)}, <b>${esc(fs(LINK.slot))}</b>${LINK.label?'<br><small>Link voor: '+esc(LINK.label)+'</small>':''}${LINK.disc?'<br><b>Korting via deze link: '+esc(LINK.disc)+'</b>':''}<input type="hidden" id="d" value="${esc(LINK.date)}"><input type="hidden" id="t" value="${esc(LINK.slot)}"></div>`
  :`<div class="card" id="when"><b>Wanneer komt u ophalen?</b><div class="two" data-style="margin-top:6px"><select id="d" required></select><select id="t" required></select></div></div>`}
  <div class="card"><input id="nm" placeholder="Naam" required autocomplete="name"><input id="ph" type="tel" placeholder="Telefoonnummer" required autocomplete="tel">
   <input id="em" type="email" placeholder="E-mailadres (hierheen sturen wij uw bon)" required autocomplete="email"><div class="nt" id="emn" hidden>Met dit e-mailadres is al eerder besteld. U kunt gewoon opnieuw bestellen. Een bestaande bestelling wijzigen of annuleren kan tot de bestel-deadline via de link in uw bevestigingsmail. <a href="#" data-onclick="mailLinks();return false">Mail mij die link opnieuw</a>.</div>
   <label data-style="display:block;margin-top:10px;font-weight:600"><input type="checkbox" id="bz" data-onchange="toggleBz(this)" data-style="width:auto;margin-right:6px">Zakelijke bestelling (factuur op naam van uw bedrijf)</label>
   <div id="bzf" hidden><small data-style="color:#6b5a45">U ontvangt dan, naast de bon, een factuur met uw bedrijfsgegevens.</small>
    <input id="bzc" placeholder="Bedrijfsnaam" autocomplete="organization"><input id="bza" placeholder="T.a.v. (optioneel)">
    <input id="bzs" placeholder="Straat en huisnummer" autocomplete="street-address"><div data-style="display:flex;gap:8px"><input id="bzp" placeholder="Postcode" data-style="flex:1" autocomplete="postal-code"><input id="bzt" placeholder="Plaats" data-style="flex:2" autocomplete="address-level2"></div>
    <input id="bzk" placeholder="KvK-nummer (optioneel)"><input id="bzb" placeholder="BTW-nummer (optioneel)"><input id="bzr" placeholder="Uw referentie of inkoopordernummer (optioneel)"></div></div>
  ${NOTE||PB?`<div class="card xt">${NOTE?`<b>Opmerking</b> <small>(optioneel)</small><textarea id="note" maxlength="500" placeholder="Bijvoorbeeld: graag apart verpakt"></textarea>`:'<b>Verpakkingswens</b><br>'}
   <small>Uw wens moet haalbaar zijn; wij kunnen niets garanderen. Andere afhaaltijden of -data zijn niet mogelijk: kies hierboven een beschikbaar tijdblok.${PB?' Bij &lsquo;Aantal per zakje&rsquo; bij de producten kunt u aangeven hoeveel stuks in een zakje moeten.':''}</small></div>
  <p class="xl np"><a href="#" data-onclick="showExt();return false">${NOTE&&PB?'Opmerking of verpakkingswens doorgeven':NOTE?'Opmerking doorgeven':'Verpakkingswens doorgeven'}</a></p>`:''}
  <div id="paywrap">${CASH&&cfg.mollie?`<div class="card"><b>Hoe wilt u betalen?</b>
   <label class="pm"><input type="radio" name="pay" value="online" checked><span class="pt"><b>Online betalen</b><small>Met iDEAL, Wero of een andere methode, direct nadat u op de knop heeft gedrukt.</small></span></label>
   <label class="pm"><input type="radio" name="pay" value="cash"><span class="pt"><b>${CM==='pickup'?'Contant of met pin betalen bij het afhalen':'Contant of met pin betalen bij de kraam'}</b><small>U kunt later ook nog online betalen, met iDEAL of Wero, maar wel voordat u uw bestelling meeneemt. De link daarvoor staat in uw bevestigingsmail.</small></span></label>
   ${cashNote}</div>`
   : CASH?`<input type="radio" name="pay" value="cash" checked hidden><p data-style="margin:10px 0 0"><small>U betaalt contant of met pin ${CM==='pickup'?'bij het afhalen':'bij de kraam'}.</small></p>${cashNote}`
   : `<input type="radio" name="pay" value="online" checked hidden><p><small>U rekent direct online af (iDEAL / Wero e.a.) nadat u op de knop heeft gedrukt.</small></p>`}</div>
  <p id="free" class="ok" hidden><b>Er is niets te betalen.</b> Uw bestelling is volledig gekort.</p>
  <p class="err" id="msg"></p><div class="hpw" aria-hidden="true"><label>Dit veld niet invullen<input type="text" id="hp" name="website" tabindex="-1" autocomplete="off"></label></div><button class="go" id="go">Bestellen en betalen</button><p class="xt" data-style="margin:10px 0 0;text-align:center"><small>Wij gebruiken uw gegevens alleen voor deze bestelling. Zie onze <a href="api/privacy" target="_blank" rel="noopener" class="map">privacyverklaring</a>.</small></p></form>`;
  const payUi=()=>{const c=document.querySelector('input[name=pay]:checked').value==='cash';const cn=$('cashnote');if(cn)cn.hidden=!c;$('go').textContent=c||FREE?'Bestellen':'Bestellen en betalen'};
  document.querySelectorAll('input[name=pay]').forEach(r=>r.onchange=payUi);payUi();
  if(LINK){$('nm').value=LINK.label||'';$('em').value=LINK.email||''} // naam en e-mail alvast invullen (aan te passen)
  $('d').onchange=()=>{$('msg').textContent='';slots();if(PAYNOTE)PAYNOTE($('d').value)}; $('t').onchange=()=>{$('t').classList.remove('need');$('msg').textContent='';showFree()};if($('ft'))$('ft').oninput=()=>{$('ft').classList.remove('need');$('msg').textContent=''}; $('f').onsubmit=send;['input','change','click'].forEach(ev=>$('f').addEventListener(ev,()=>{Check.start()},{once:true,passive:true})); if(EXT&&(NOTE||PB))showExt(); days(); slots(); quote(); avail();
  {let last='';$('em').addEventListener('blur',async()=>{const v=$('em').value.trim().toLowerCase();if(v===last||!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v))return;last=v;const j=await api('api/emailcheck','POST',{email:v}).catch(()=>({}));if($('em').value.trim().toLowerCase()===v)$('emn').hidden=!j.exists})}
  setInterval(async()=>{if($('d')&&!document.hidden){cfg=await api('api/config');refreshAvail()}},60000); // houdt volle blokken actueel
}
async function lost(){
  const j=await api('api/lookup','POST',{email:$('le').value});
  $('lm').className=j.err?'err':'ok';
  $('lm').textContent=j.err||'Als dit e-mailadres bekend is, ontvangt u binnen enkele minuten een e-mail met uw bestelling(en). Kijk ook in uw spammap.';
}
function days(){
  if(LINK&&!LINK.choose)return;
  const s=$('d'),cur=s.value,XD=LINK&&LINK.xdates||[],AD=(LINK&&LINK.choose?cfg.dates.filter(x=>LINK.dates.includes(x)):cfg.dates).concat(XD).sort(),AS=LINK&&LINK.choose&&LINK.slots.length?cfg.slots.filter(x=>LINK.slots.includes(x)):cfg.slots,fl=d=>!OVR&&!XD.includes(d)&&AS.every(t=>cfg.used[d][t]>=cfg.limits[d][t]||(blocked[d]||{})[t]);
  s.innerHTML='<option value="" disabled selected>Kies een dag…</option>'+AD.map(d=>
    `<option value="${d}" ${fl(d)?'disabled':''}>${day(d)}${fl(d)?' (volgeboekt)':''}</option>`).join('');
  s.value=cur&&AD.includes(cur)&&!fl(cur)?cur:(LINK&&LINK.choose&&AD.length===1&&!fl(AD[0])?AD[0]:'');if(!s.value)s.selectedIndex=0; // toon altijd de tekst 'Kies een dag…'; is er via de link maar één dag mogelijk, dan staat die al ingevuld
  if(s.value&&PAYNOTE)PAYNOTE(s.value);
}
function slots(){
  if(LINK&&!LINK.choose)return;
  const d=$('d').value,s=$('t'),cur=s.value;
  if($('msg').textContent===GONE)$('msg').textContent=''; // een oude melding over een vervallen tijdblok niet laten staan
  $('d').classList.remove('need');s.classList.remove('need');
  if(!d){s.innerHTML='<option value="" disabled selected>Kies eerst een dag</option>';s.selectedIndex=0;s.disabled=true;s.hidden=false;showFree();return}
  s.disabled=false;
  if(LINK&&LINK.xdates&&LINK.xdates.includes(d)){s.innerHTML='<option value="'+FREEV+'">Eigen tijd</option>';s.value=FREEV;s.hidden=true;showFree();return} // extra dag buiten de ingestelde dagen: geen tijdblokken, de klant vult zelf een tijd in
  s.hidden=false;
  const ok=t=>OVR||(cfg.used[d][t]<cfg.limits[d][t]&&!(blocked[d]||{})[t]);
  const AS=LINK&&LINK.choose&&LINK.slots.length?cfg.slots.filter(x=>LINK.slots.includes(x)):cfg.slots;
  s.innerHTML='<option value="" disabled selected>Kies een tijdblok…</option>'+AS.map(t=>{
    const c=cfg.limits[d][t],full=!ok(t);
    return `<option value="${esc(t)}" ${full?'disabled':''}>${esc(fs(t))}${full?(c===0?' (niet beschikbaar)':' (volgeboekt)'):''}</option>`}).join('');
  s.value=cur&&ok(cur)?cur:'';if(!s.value)s.selectedIndex=0;
  showFree();
  // alleen melden als het eerder gekozen tijdblok door de bestelling echt is vervallen (dus nu niets meer gekozen is)
  if(cur&&!s.value&&(blocked[d]||{})[cur]){$('msg').textContent=GONE;clearTimeout(goneT);goneT=setTimeout(()=>{if($('msg').textContent===GONE)$('msg').textContent=''},8000)}
}
// Tijdblokken die door een productlimiet geblokkeerd zijn (afhankelijk van de bestelling); de klant ziet nooit de aantallen
let blocked={},avT,goneT;
const FREEV='__free'; // extra dag (eenmalige link): de klant vult zelf een tijd in
let PAYNOTE=null; // werkt de betaaldeadline in de contantmelding bij als de klant een extra dag kiest
function showFree(){const w=$('ftw');if(w)w.hidden=$('t').value!==FREEV}
const GONE='Dit tijdblok is niet meer beschikbaar voor uw bestelling. Kies een ander tijdblok.';
function applySoldout(){ // uitverkochte producten (totale voorraad op): niet meer te bestellen; geen aantallen zichtbaar voor klanten
  const so=new Set(cfg.soldout||[]);
  cfg.products.forEach(p=>{const e=$('q_'+p.id);if(!e)return;const r=e.closest('.p'),sold=so.has(p.id);e.disabled=sold;r.querySelectorAll('button').forEach(b=>b.disabled=sold);r.style.opacity=sold?.55:1;
    let t=r.querySelector('.so');if(sold&&!t){t=document.createElement('b');t.className='so';t.textContent=' Uitverkocht';t.style.color='#a8161b';r.firstElementChild.appendChild(t)}if(!sold&&t)t.remove();
    if(sold&&qty[p.id]){qty[p.id]=0;e.value=0;const l=$('pbl_'+p.id);if(l)l.hidden=true;quote()}})}
async function refreshAvail(){applySoldout();const j=await api('api/availability','POST',{items:qty});blocked=j.blocked||{};days();slots()}
function avail(){clearTimeout(avT);avT=setTimeout(refreshAvail,150)}
function setq(id,v){qty[id]=Math.max(0,Math.min(999,parseInt(v,10)||0));const l=$('pbl_'+id);if(l){l.hidden=!qty[id];if(!qty[id]){l.firstElementChild.value='';pb[id]=0}}quote();avail()}
function step(id,n){const i=$('q_'+id);i.value=Math.max(0,Math.min(999,(parseInt(i.value,10)||0)+n));setq(id,i.value)}
// Goedkoopste prijs voor een groep stukken (zelfde rekenwijze als de server: staffels mogen herhaald en gecombineerd worden); geeft ook terug hoe vaak elke staffel gebruikt is
function bestCost(pc,d){
  pc=pc.slice().sort((a,b)=>b-a);const n=pc.length,D=[0],P=[null],ks=Object.keys(d).map(Number).filter(k=>k>0);
  for(let k=1;k<=n;k++)ks.forEach(q=>{if(k>=q&&D[k-q]!==undefined){const c=D[k-q]+d[q];if(D[k]===undefined||c<D[k]){D[k]=c;P[k]=q}}});
  let bk=0,bc=null;D.forEach((c,k)=>{if(c===undefined)return;c+=pc.slice(k).reduce((s,x)=>s+x,0);if(bc===null||c<bc){bc=c;bk=k}});
  const used={};while(bk>0){const q=P[bk];used[q]=(used[q]||0)+1;bk-=q}
  return{cost:bc,used};
}
// Vriendelijke, kleine aanwijzing: alleen als 1 tot 3 extra stuks echt voordeel geven (de extra stuks kosten dan minder dan de losse prijs), en alleen voor wat al besteld is
function nudge(){
  const lines=[],seen={};
  cfg.products.forEach(p=>{const g=p.group||p.id;if(seen[g])return;seen[g]=1;
    const ps=cfg.products.filter(x=>(x.group||x.id)===g),n=ps.reduce((s,x)=>s+(qty[x.id]||0),0);if(n<1)return;
    const so=new Set(cfg.soldout||[]),av=ps.filter(x=>!so.has(x.id));if(!av.length)return;
    const d={};ps.forEach(x=>(x.deals||[]).forEach(e=>d[e.qty]=d[e.qty]||e.price));
    const pc=[];ps.forEach(x=>{for(let i=0;i<(qty[x.id]||0);i++)pc.push(x.price)});
    const pmin=Math.min(...av.map(x=>x.price)),now=bestCost(pc,d);
    for(let gap=1;gap<=3;gap++){
      const more=bestCost(pc.concat(Array(gap).fill(pmin)),d);
      if(more.cost>=now.cost+gap*pmin)continue;
      const ks=Object.keys(more.used).map(Number).filter(k=>(more.used[k]||0)>(now.used[k]||0)).sort((a,b)=>b-a);if(!ks.length)continue;
      const k=ks[0];
      lines.push('Ter info: met nog <b>'+gap+'</b> '+(gap===1?'stuk':'stuks')+' ('+av.map(x=>esc(x.name)).join(' of ')+') geldt '+(now.used[k]?'weer ':'')+'de staffelprijs: '+k+' voor '+eur(d[k])+'.');break}
  });
  const e=$('nudge');if(!e)return;e.innerHTML=lines.slice(0,2).join('<br>');e.hidden=!lines.length;
}
function quote(){nudge();clearTimeout(qt);qt=setTimeout(async()=>{const q=await api('api/quote','POST',{items:qty,link:LINKK});
  $('tot').innerHTML=(q.discount?`<small>Staffelkorting: −${eur(q.discount)}</small><br>`:'')+(q.adjust?`<small>Korting via uw link: −${eur(q.adjust)}</small><br>`:'')+'Totaal: <b>'+eur(q.total)+'</b>';
  FREE=!!LINK&&q.total===0&&Object.values(qty).some(v=>v>0); // 100% korting: geen betaalkeuze nodig
  $('paywrap').hidden=FREE;$('free').hidden=!FREE;const pr=document.querySelector('input[name=pay]:checked');if($('go'))$('go').textContent=FREE||(pr&&pr.value==='cash')?'Bestellen':'Bestellen en betalen'},120)}
async function send(e){
  e.preventDefault();
  const fr=$('t').value===FREEV;
  if(!$('d').value||!$('t').value||(fr&&!$('ft').value)){ // actief kiezen is verplicht
    $('when').scrollIntoView({behavior:'smooth',block:'center'});
    $('d').classList.toggle('need',!$('d').value);$('t').classList.toggle('need',!$('t').value);if(fr)$('ft').classList.toggle('need',!$('ft').value);
    $('msg').textContent=fr?'Kies eerst een afhaaldag en vul de gewenste tijd in.':'Kies eerst een afhaaldag en een tijdblok.';return}
  if(fr&&!LINK.free.fixed&&($('ft').value<LINK.free.from||$('ft').value>LINK.free.to||+$('ft').value.slice(3,5)%5)){$('ft').classList.add('need');$('msg').textContent='Kies een tijd tussen '+LINK.free.from+' en '+LINK.free.to+' uur (op 5 minuten nauwkeurig).';return}
  $('go').disabled=true;
  const post=async proof=>api('api/order','POST',{website:$('hp').value,proof,name:$('nm').value,phone:$('ph').value,email:$('em').value,date:$('d').value,slot:fr?'':$('t').value,...(fr?{free:$('ft').value}:{}),
    pay:document.querySelector('input[name=pay]:checked').value,...($('bz').checked?{biz:{company:$('bzc').value,attn:$('bza').value,street:$('bzs').value,zip:$('bzp').value,city:$('bzt').value,kvk:$('bzk').value,btw:$('bzb').value,ref:$('bzr').value}}:{}),...(LINK?{link:LINKK}:OVR?{override:1}:{}),items:qty,...(EXT?{ext:PAGE?'page':1,note:$('note')?$('note').value:'',perbag:PB?pb:{}}:{})});
  let j=await post(await Check.get()); // onzichtbare controle bij elke bestelling
  if(j.retry){Check.start();j=await post(await Check.get())} // controle verlopen (bijv. formulier lang open of telefoon in slaapstand): een keer automatisch opnieuw
  if(j.err){$('msg').textContent=j.err;$('go').disabled=false;Check.start();cfg=await api('api/config');refreshAvail();return}
  location.href=j.checkoutUrl||('./?o='+j.token);
}
async function payNow(t){const j=await api('api/pay/'+encodeURIComponent(t),'POST');if(j.checkoutUrl)location.href=j.checkoutUrl;else UI.alert(j.err||'Online betalen lukt nu niet.')}
async function result(o){
  $('app').innerHTML='<p>Even controleren…</p>';
  if(!cfg)cfg=await api('api/config').catch(()=>({}));foot();skin(); // bon openen via ?o=...: de instellingen (kaartlink, afhaaladres) zijn dan nog niet geladen
  for(let i=0;i<5;i++){
    const j=await api('api/order/'+encodeURIComponent(o));
    if(j.state==='checking'){await new Promise(r=>setTimeout(r,2000));continue}
    return show(j);
  }
  show({state:'failed'});
}
let CUR=null,EQ={},EO=null;
function show(j){
  const A=$('app');CUR=j;
  if(j.state==='paid'||j.state==='unpaid'){
    const o=j.order, c=j.company||{}, paid=j.state==='paid';
    const dl=j.deadline||'', pp=!!j.payAtPickup, when=!pp&&dl&&new Date().toLocaleDateString('sv-SE')<=dl.slice(0,10)?' uiterlijk <b>'+day(dl.slice(0,10))+'</b>':'';
    const rows=o.lines.map(l=>`<tr><td width="38">${l.qty}×</td><td>${esc(l.name)}</td><td class="r">${eur(l.qty*l.price)}</td></tr>`).join('');
    const dn=!!j.done, dnAt=j.doneAt?new Date(j.doneAt*1000).toLocaleString('nl-NL',{dateStyle:'short',timeStyle:'short'}):'';
    A.innerHTML=`<h2 class="ok">✔ ${dn?'Afgehaald - bedankt voor uw bestelling!':paid&&o.total>0?'Betaald - bedankt voor uw bestelling!':'Bestelling ontvangen!'}</h2>${dn?`<div class="card"><b>Deze bestelling is afgehaald${dnAt?' op '+dnAt:''}.</b></div>`:''}
    <div class="card" id="bon"><b>${esc(c.name||'')}</b><br><small>${c.kvk?'KvK '+esc(c.kvk):''}${c.kvk&&c.btw?' · ':''}${c.btw?'BTW-nr '+esc(c.btw):''}</small>
     <hr class="bl"><b>Bon #${o.nr}</b> · ${new Date(o.created*1000).toLocaleString('nl-NL',{dateStyle:'short',timeStyle:'short'})}<br>Besteld door: <b>${esc(o.name)}</b><br>
     Afhalen: <b>${day(o.date)}, ${esc(fs(o.slot))}</b><br>Afhaaladres: <b><a href="${esc((cfg||{}).maps||'https://maps.app.goo.gl/9DzkwbegL5rzXUby5')}" target="_blank" rel="noopener" class="map">${esc((cfg||{}).pickup||'Praxis Nijmegen, Van Rosenburgweg 108')}</a></b>
     ${o.note?`<br>Opmerking: <i>${esc(o.note)}</i>`:''}${o.lines.filter(l=>o.perbag&&o.perbag[l.id]).map(l=>`<br>${esc(l.name)}: ${o.perbag[l.id]} per zakje`).join('')}
     <table class="rc">${rows}
      ${o.discount?`<tr><td></td><td>Staffelkorting</td><td class="r">−${eur(o.discount)}</td></tr>`:''}
      ${o.adjust?`<tr><td></td><td>Korting</td><td class="r">−${eur(o.adjust)}</td></tr>`:''}
      <tr class="tt"><td></td><td><b>Totaal incl. BTW</b></td><td class="r"><b>${eur(o.total)}</b></td></tr>
      <tr><td></td><td><small>waarvan BTW ${o.vatRate}% over ${eur(o.excl)}</small></td><td class="r"><small>${eur(o.vat)}</small></td></tr></table>
     ${paid?(o.total===0?'Er is niets te betalen.':'Betaald ✔'+(j.paidAt?' <small class="pd">op '+new Date(j.paidAt*1000).toLocaleString('nl-NL',{dateStyle:'short',timeStyle:'short'})+'</small>':'')+(o.credit>0?'<br>U krijgt nog <b>'+eur(o.credit)+'</b> van ons terug bij het afhalen.':'')):`<b>Nog te betalen: ${eur(o.due!=null?o.due:o.total)}</b>${o.due!=null&&o.due<o.total?' <small>(het resterende bedrag)</small>':''}<br>Betaal${when} contant of met pin ${pp?'bij het afhalen':'bij de kraam'}${j.canPay?' of direct online':''}.${pp?'':`<div class="dl"><b>Let op:</b> de bestelling moet${when} betaald zijn.</div>`}${j.canPay?`<p class="np"><button class="go" data-onclick="payNow('${o.token}')">Nu online betalen</button></p>`:''}`}</div>
    ${dn?'':`${o.afhaalinfo||o.afhaalnr?`<div class="nt" data-style="margin:10px 0">${o.afhaalinfo?'<b>Online besteld? Geen rij nodig.</b> Loop direct naar het afhaalloket en laat uw QR-code zien. U hoeft niet aan te sluiten in de rij voor bestellingen ter plekke.':''}${o.afhaalinfo&&o.afhaalnr?'<br>':''}${o.afhaalnr?`<b>Uw afhaalnummer: A${o.id}</b>`:''}</div>`:''}<div class="card" data-style="text-align:center"><div id="qr"></div><small>Laat deze QR-code zien bij het afhaalloket.</small></div>`}
    <p class="np"><button class="btn" data-onclick="print()">Bon afdrukken</button>${o.biz&&!(j.docs||[]).length?` <a class="btn" href="api/invoice/${o.token}" target="_blank">Factuur bekijken / PDF</a>`:''}</p>
    ${(j.docs||[]).length?`<div class="card np"><b>${j.docs.length>1?'Facturen':'Factuur'}</b>${j.docs.map(d=>`<div data-style="margin-top:6px"><a class="btn" href="api/invoice/${o.token}?no=${encodeURIComponent(d.no)}" target="_blank">${d.kind==='credit'?'Creditfactuur':'Factuur'} ${esc(d.no)}</a>${d.credited?' <small>(gecrediteerd, vervangen)</small>':''}</div>`).join('')}</div>`:''}
    ${!dn&&(j.canEdit||j.canCancel)?`<div class="card np" id="edc"><b>Bestelling wijzigen of annuleren</b><br><small>Dat kan tot ${esc(day(String(j.editUntil).slice(0,10)))}, ${esc(String(j.editUntil).slice(11,16))} uur.${o.biz?' Bij een zakelijke bestelling wijzigt ook de factuur: u krijgt dan per e-mail een aanvullende of nieuwe factuur.':''}</small><br>${j.canEdit?`<button class="btn" data-onclick="editOpen()">Bestelling wijzigen</button>`:''}${j.canCancel?` <button class="btn" data-style="background:#fff;color:#a8161b" data-onclick="cancelOrder()">Bestelling annuleren</button>`:''}<div id="edf"></div></div>`:''}
    ${o.email&&!dn?`<p class="np">Uw bevestiging en bon is per e-mail gestuurd naar <b>${esc(o.email)}</b> (kijk ook in uw spammap). Laat bij het afhalen de QR-code zien.</p>`:''}`;
    if(!dn){const qr=qrcode(0,'M');qr.addData((cfg.base?cfg.base.replace(/\/$/,'')+'/':new URL('./',location.href).href)+'?o='+o.token); // het ingestelde BASE_URL, niet het adres in de adresbalk
    qr.make();$('qr').innerHTML=qr.createSvgTag({cellSize:4,margin:16,scalable:true});}
  }else if(j.state==='failed'){
    A.innerHTML=`<h2 class="err">✖ Uw bestelling is niet gelukt</h2>
    <p><b>De betaling is niet voltooid, daarom is uw bestelling niet geplaatst.</b> Er is geen geld van uw rekening afgeschreven.</p>
    <p>${j.retryUrl?'Wilt u alsnog bestellen? Probeer de betaling dan opnieuw. Uw plek wordt nog even voor u vastgehouden.':'Wilt u alsnog bestellen? Plaats dan een nieuwe bestelling.'}</p>
    ${j.retryUrl?`<a class="btn" href="${esc(j.retryUrl)}">Opnieuw betalen</a>`:''}<a class="btn" href="./">${j.retryUrl?'Opnieuw bestellen':'Nieuwe bestelling plaatsen'}</a>`;
  }else if(j.state==='cancelled'){
    A.innerHTML='<h2 class="err">Deze bestelling is geannuleerd.</h2><a class="btn" href="./">Nieuwe bestelling</a>';
  }else A.innerHTML='<h2 class="err">Bestelling niet gevonden</h2><a class="btn" href="./">Naar het bestelformulier</a>';
}
async function mailLinks(){const j=await api('api/lookup','POST',{email:$('em').value});$('emn').innerHTML=j.err?esc(j.err):'Als dit e-mailadres bekend is, ontvangt u binnen enkele minuten een e-mail met uw bestelling(en). Kijk ook in uw spammap.'}
// Klant wijzigt of annuleert zelf (tot de bestel-deadline); de server controleert alles opnieuw
function editOpen(){
  const o=CUR.order,F=$('edf');EQ={};o.lines.forEach(l=>EQ[l.id]=(EQ[l.id]||0)+l.qty);EO={d:o.date,t:o.slot};
  const so=new Set(cfg.soldout||[]);
  F.innerHTML=`<hr class="bl"><form id="ef"><div class="card">${cfg.products.map(p=>`<div class="p"><div>${esc(p.name)}<small>${eur(p.price)} per stuk</small></div><div class="st"><button type="button" data-onclick="estep('${p.id}',-1)">−</button><input class="qn" id="eq_${p.id}" type="number" inputmode="numeric" min="0" max="999" value="${EQ[p.id]||0}" aria-label="Aantal ${esc(p.name)}" data-onfocus="this.select()" data-oninput="eset('${p.id}',this.value)"><button type="button" data-onclick="estep('${p.id}',1)">+</button></div></div>`).join('')}
   <div class="tot" id="etot"></div></div>
   <div class="card"><b>Afhalen</b><div class="two" data-style="margin-top:6px"><select id="ed_d"></select><select id="ed_t"></select></div></div>
   <p class="err" id="emsg"></p><button class="go" id="ego" type="button" data-onclick="esave()">Wijziging opslaan</button> <button class="btn" type="button" data-onclick="editClose()">Sluiten</button></form>`;
  const sd=$('ed_d');sd.innerHTML=cfg.dates.filter(d=>d>=etoday()||d===o.date).concat(cfg.dates.includes(o.date)?[]:[o.date]).sort().map(d=>`<option value="${d}" ${d===o.date?'selected':''}>${esc(day(d))}</option>`).join('');
  sd.onchange=()=>{EO.d=sd.value;eslots()};$('ed_t').onchange=()=>{EO.t=$('ed_t').value};eslots();$('ef').onsubmit=esave;equote();}
function etoday(){const n=new Date();return n.getFullYear()+'-'+String(n.getMonth()+1).padStart(2,'0')+'-'+String(n.getDate()).padStart(2,'0')}
function estart(t){const m=/(\d{1,2})[.:](\d{2})/.exec(t);return m?+m[1]*60+ +m[2]:0}
function eslots(){const d=$('ed_d').value,o=CUR.order,s=$('ed_t'),n=new Date(),nu=n.getHours()*60+n.getMinutes();
  const vast=cfg.dates.includes(d); // op een dag buiten de vaste dagen (bestelling met de hand of via een link gemaakt) kan alleen het eigen tijdstip blijven
  let sl=vast?cfg.slots.slice():[];if(d===o.date&&!sl.includes(o.slot))sl.push(o.slot);
  if(d===etoday())sl=sl.filter(t=>(d===o.date&&t===o.slot)||estart(t)>nu); // vandaag: geen tijdblokken die al begonnen zijn
  s.innerHTML=sl.map(t=>{const own=d===o.date&&t===o.slot,full=!own&&cfg.used[d]&&cfg.limits[d]&&cfg.used[d][t]>=cfg.limits[d][t];
    return `<option value="${esc(t)}" ${full?'disabled':''} ${t===EO.t&&!full?'selected':''}>${esc(fs(t))}${full?' (volgeboekt)':''}</option>`}).join('');
  if(!s.value){s.selectedIndex=-1}EO.t=s.value}
function estep(id,n){eset(id,(EQ[id]||0)+n);$('eq_'+id).value=EQ[id]}
function eset(id,v){EQ[id]=Math.max(0,Math.min(999,parseInt(v,10)||0));equote()}
let eqt;
function equote(){clearTimeout(eqt);eqt=setTimeout(async()=>{const q=await api('api/quote','POST',{items:EQ,token:CUR.order.token}),cur=CUR.order.total;if(!$('etot'))return;
  let t=(q.discount?`<small>Staffelkorting: −${eur(q.discount)}</small><br>`:'')+'Nieuw totaal: <b>'+eur(q.total)+'</b>';
  if(q.total!==cur){const paid=CUR.state==='paid'||(CUR.order.due!=null&&CUR.order.due<cur),d=q.total-cur;
    t+=`<br><small>Nu: ${eur(cur)}. `+(d>0?(paid?'Het verschil van '+eur(d)+' betaalt u daarna online'+((cfg.wijzigKraamUren||0)>0&&(new Date(String(CUR.editUntil).replace(' ','T'))-new Date())/36e5<=cfg.wijzigKraamUren?' of bij het afhalen.':' of bij de kraam (vóór de deadline).'):'U betaalt het nieuwe totaal zoals u eerder koos.'):(paid?'Het verschil van '+eur(-d)+' storten wij automatisch terug.':'U betaalt minder.'))+'</small>'}
  $('etot').innerHTML=t},120)}
function editClose(){$('edf').innerHTML=''}
async function esave(e){
  if(e)e.preventDefault();if($('ego').disabled)return;const o=CUR.order,items={};Object.keys(EQ).forEach(k=>{if(EQ[k]>0)items[k]=EQ[k]});
  if(!Object.keys(items).length){$('emsg').textContent='Kies minstens één product. Wilt u niet meer bestellen? Annuleer dan de bestelling.';return}
  if(!$('ed_t').value){$('emsg').textContent='Kies een tijdblok.';return}
  $('ego').disabled=true;const j=await api('api/order/'+encodeURIComponent(o.token),'PUT',{date:$('ed_d').value,slot:$('ed_t').value,items});
  if(j.err){$('emsg').textContent=j.err;$('ego').disabled=false;cfg=await api('api/config');return}
  await UI.alert('Uw bestelling is gewijzigd. U ontvangt een bevestiging per e-mail.',{title:'Gewijzigd'});result(o.token)}
async function cancelOrder(){
  const o=CUR.order,paidOnline=CUR.state==='paid'||(o.due!=null&&o.due<o.total);
  if(!await UI.confirm('Weet u zeker dat u bestelling #'+o.nr+' wilt annuleren?'+(paidOnline?' Het betaalde bedrag storten wij automatisch terug.':'')+(o.biz?' De factuur wordt gecrediteerd.':''),{ok:'Ja, annuleren',title:'Bestelling annuleren'}))return;
  let reden='';
  for(;;){const r=await UI.prompt('Waarom wilt u de bestelling annuleren? Zo kunnen wij ons aanbod verbeteren.',{title:'Reden van annuleren',ok:'Bestelling annuleren',value:reden});if(r===null)return;reden=String(r).trim();if(reden.length>=2)break;await UI.alert('Vul kort in waarom u annuleert.')}
  const j=await api('api/order/'+encodeURIComponent(o.token)+'/cancel','POST',{reason:reden});
  if(j.err)return UI.alert(j.err);
  await UI.alert('Uw bestelling is geannuleerd.'+(j.refunded>0?' Wij storten '+eur(j.refunded)+' terug; dat staat meestal binnen enkele werkdagen op uw rekening.':''),{title:'Geannuleerd'});result(o.token)}
init();


// Hulpfuncties voor knoppen (voorheen inline)
const toggleLost=()=>{clearInterval(window.RD);$('lost').hidden=!$('lost').hidden}, toggleBz=el=>{$('bzf').hidden=!el.checked};
const setpb=(id,v)=>{pb[id]=parseInt(v,10)||0}, fixq=(id,el)=>{el.value=qty[id]||0};
UI.reg({cancelOrder,editClose,editOpen,esave,estep,eset,fixq,lost,mailLinks,payNow,setpb,setq,showExt,step,toggleBz,toggleLost,print:()=>window.print()});
