
const $=id=>document.getElementById(id);
const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const eur=c=>'€ '+(c/100).toFixed(2).replace('.',',');
const fs=s=>{s=String(s).replace(/(\d{1,2})\.(\d{2})/g,'$1:$2');return /^\d{1,2}:\d{2}\s*-\s*\d{1,2}:\d{2}$/.test(s)?s+' uur':s}; // in de database staat 10:30 - 11:00; bij het tonen komt er ' uur' achter
const today=()=>{const d=new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')};
const fmtT=t=>{const d=new Date(t*1000),p=n=>String(n).padStart(2,'0');return p(d.getDate())+'-'+p(d.getMonth()+1)+'-'+d.getFullYear()+' om '+p(d.getHours())+':'+p(d.getMinutes())};
const nlDate=s=>{const [y,m,d]=String(s).split('-');return d+'-'+m+'-'+y};
async function api(p,b){
  const r=await fetch('api/pickup/'+p,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{}),credentials:'same-origin'});
  let j={};try{j=await r.json()}catch(e){}
  if(r.status===401){location.reload();return new Promise(()=>{})} // sessie verlopen: inlogformulier
  if(!r.ok)throw new Error(j.err||'Er ging iets mis ('+r.status+')');
  return j;
}
let viaBag=false,cur=null,    // {order,bags}
    warn=[],     // waarschuwingen over gescande labels
    qs=null,last={c:'',t:0},busy=false;
function beep(kind){
  if(navigator.vibrate)navigator.vibrate(kind==='bad'?[200,100,200,100,200]:120);
  try{const a=new (window.AudioContext||window.webkitAudioContext)(),o=a.createOscillator(),g=a.createGain();
    o.connect(g);g.connect(a.destination);o.frequency.value=kind==='bad'?220:880;g.gain.value=.15;o.start();o.stop(a.currentTime+(kind==='bad'?.5:.12));}catch(e){}
}
function say(t,cls){$('msg').innerHTML=t?`<div class="ban ${cls||'green'}">${t}</div>`:'';if(t)window.scrollTo({top:0,behavior:'smooth'})}
// Wat zit er in de QR-code? Bon: ...?o=<token>   Overzak-label: .../zak?code=<zakcode>&nr=<nummer>&van=<totaal>
// (labels van vóór de zakcode: ...?o=<token>&b=1&z=<nr>&n=<totaal>; die blijven te scannen)
function parse(t){
  let u;try{u=new URL(t,location.href)}catch(e){return null}
  const zk=u.searchParams.get('code');
  if(/\/zak\/?$/.test(u.pathname)&&/^[0-9a-f]{24}$/.test(zk||''))return {zak:zk,label:true,z:parseInt(u.searchParams.get('nr'),10)||0,n:parseInt(u.searchParams.get('van'),10)||0};
  const o=u.searchParams.get('o');if(!/^[0-9a-f]{24}$/.test(o||''))return null;
  return {token:o,label:u.searchParams.get('b')==='1',z:parseInt(u.searchParams.get('z'),10)||0,n:parseInt(u.searchParams.get('n'),10)||0};
}
async function onCode(text){
  if(UI.dlgOpen())return; // tijdens een vraag niet doorscannen
  const now=Date.now();
  if(text===last.c&&now-last.t<3000){last.t=now;return}
  last={c:text,t:now};
  if(busy)return;busy=true;
  try{
    const c=parse(text);
    if(!c){beep('bad');say('Onbekende QR-code','red');return}
    if(!c.label){ // bon van de klant
      warn=[];await load({token:c.token});
      if(cur.order.status==='paid'&&!cur.order.done){beep();say('Bon gescand: scan nu de overzakken','green')}
      else beep('bad');
      return;
    }
    // overzak-label
    if(!cur&&viaBag){ // klant heeft geen bon: de bestelling wordt opgezocht via het label van een zak
      viaBag=false;warn=[];await load(c.zak?{zak:c.zak}:{token:c.token});
      if(!c.z||!c.n){beep();say('Bestelling van '+esc(cur.order.name)+' geladen. Dit label heeft geen zaknummer: scan de zakken opnieuw of zoek op naam.','orange');return}
    }
    if(!cur){beep('bad');say('Scan eerst de bon van de klant, of kies hieronder "Klant heeft geen QR-code".','orange');return}
    if(c.zak?c.zak!==cur.order.zak:c.token!==cur.order.token){
      beep('bad');let who='een andere bestelling';
      try{who='bestelling van '+esc((await api('order',c.zak?{zak:c.zak}:{token:c.token})).order.name)}catch(e){}
      say('Verkeerde zak! Dit label hoort bij '+who+'.','red');return;
    }
    if(!c.z||!c.n){beep('bad');say('Oud label zonder zaknummer. Exporteer de labels opnieuw uit de beheerpagina.','orange');return}
    const r=await api('scan',{token:cur.order.token,bag:c.z,total:c.n});
    cur=r;
    if(r.already){beep('bad');say('Zak '+c.z+' van '+c.n+' was al gescand','orange')}
    else{beep();say('Zak '+c.z+' van '+c.n+' gescand','green')}
    // Alle zakken gescand en de bestelling is betaald: automatisch als meegegeven markeren
    const o=r.order,bg=r.bags;
    if(!r.already&&o.status==='paid'&&!o.done&&!bg.mismatch&&bg.total&&bg.scanned.length===bg.total){
      await api('done',{token:o.token});
      const name=o.name;cur=null;beep();
      say('Klaar: bestelling van '+esc(name)+' is meegegeven (alle '+bg.total+' zakken gescand).','green');
    }
  }catch(e){beep('bad');say(esc(e.message),'red')}
  finally{busy=false;render()}
}
async function load(id){ // id: een token (tekst) of {token} of {zak}
  viaBag=false;cur=await api('order',typeof id==='string'?{token:id}:id);render();
  if(cur.wachtbon){beep();say('Bestelling nog niet klaar: de bon met volgnummer A'+cur.order.id+' wordt geprint. Geef die aan de klant.','orange')}
}
function banner(o){
  let b='';
  if(o.status==='unpaid')b+=`<div class="ban red">NIET BETAALD - niet meegeven<small>Nog te betalen: ${eur(o.due!=null?o.due:o.total)}${o.paypick?' (betaalt bij het afhalen)':''}. Laat de klant eerst afrekenen.</small></div>`;
  else if(o.status==='pending')b+=`<div class="ban red">NIET BETAALD<small>De online betaling is nog niet afgerond. Niet meegeven.</small></div>`;
  else if(o.status==='cancelled'||o.status==='expired')b+=`<div class="ban red">${o.status==='cancelled'?'GEANNULEERD':'VERLOPEN'}<small>Deze bestelling is niet geldig. Niet meegeven.</small></div>`;
  if(o.status==='paid'&&o.credit>0)b+=`<div class="ban orange">Klant krijgt nog ${eur(o.credit)} terug<small>De bestelling is gewijzigd en het totaal is lager geworden. Geef het verschil mee of verreken het in het beheer.</small></div>`;
  if(o.done)b+=`<div class="ban orange">Al afgehaald<small>${o.done_at?'Meegegeven op '+fmtT(o.done_at)+'.':'Deze bestelling is al als afgehaald gemarkeerd.'}</small></div>`;
  if(o.date&&o.date!==today()&&o.status==='paid')b+=`<div class="ban orange">Let op: afhaaldatum is ${nlDate(o.date)}<small>Dat is niet vandaag.</small></div>`;
  return b;
}
function render(){
  const el=$('order');
  $('viabag').hidden=!!cur;$('viabag').textContent=viaBag?'Annuleren: weer de bon van de klant scannen':'Klant heeft geen QR-code? Scan een zak van de bestelling';
  if(!cur){el.innerHTML='';$('info').innerHTML='';$('hint').textContent=viaBag?'Scan een zak van de bestelling':'Scan de bon van de klant';return}
  const o=cur.order,bg=cur.bags,tot=bg.total;
  const ok=o.status==='paid'&&!o.done;
  let chips='';
  if(tot){chips='<div class="chips">'+Array.from({length:tot},(_,i)=>`<div class="chip ${bg.scanned.includes(i+1)?'on':''}">${i+1}/${tot}</div>`).join('')+'</div>'}
  const n=bg.scanned.length;
  const prog=tot?`<b>Overzakken: ${n} van ${tot} gescand</b>`:'<b>Overzakken: nog geen gescand</b>';
  { // vaste strook bovenaan (blijft in beeld bij scrollen): bestelnummer, naam, blok, status en zakken
    const cls=ok&&o.packed_at&&o.date===today()?'green':(o.status==='paid'&&!o.done?'orange':(o.done?'orange':'red'));
    const st=o.done?'AL AFGEHAALD':o.status==='paid'?(o.credit>0?'BETAALD - klant krijgt '+eur(o.credit)+' terug':'BETAALD'):o.status==='unpaid'?'NIET BETAALD '+eur(o.due!=null?o.due:o.total):o.status==='pending'?'WACHT OP BETALING':o.status==='cancelled'?'GEANNULEERD':'VERLOPEN';
    const warn2=[];if(ok&&!o.packed_at)warn2.push('niet ingepakt');if(o.date&&o.date!==today())warn2.push('afhaaldatum '+nlDate(o.date));
    $('info').innerHTML=`<div class="inf ${cls}"><div class="no">A${o.id}</div><div class="w"><b>${esc(o.name)}</b><span>${esc(fs(o.slot))}</span><span class="st">${st}${warn2.length?' · '+esc(warn2.join(' · ')):''}</span></div>${tot?`<div class="z">${n}/${tot}<small>zakken</small></div>`:''}</div>`;
  }
  $('hint').textContent=ok?'Scan de overzakken':'Scan de bon van de volgende klant';
  el.innerHTML=banner(o)+
   (!o.done&&!o.packed_at&&(o.status==='paid'||o.status==='unpaid')?'<div class="ban orange">Let op: deze bestelling is nog niet ingepakt<small>Controleer of de bestelling klaarstaat voordat u hem meegeeft.</small></div>':'')+
   (bg.mismatch?'<div class="ban orange">Labels horen niet bij dezelfde zakkenset<small>Het totaal aantal zakken verschilt tussen de gescande labels. Begin opnieuw.</small></div>':'')+
   `<div class="card"><div data-style="font-size:22px;font-weight:800">A${o.id} ${esc(o.name)}</div>${o.company?`<div data-style="font-size:17px;font-weight:700">🏢 ${esc(o.company)}</div>`:''}
    <div class="muted">${nlDate(o.date)} · ${esc(fs(o.slot))}</div>
    <ul>${o.lines.map(l=>`<li>${l.qty} × ${esc(l.name)}${o.perbag&&o.perbag[l.id]?` <span class="muted">(${o.perbag[l.id]} per zakje)</span>`:''}</li>`).join('')}</ul>
    ${o.note?`<div data-style="background:#fff3c4;border-radius:8px;padding:8px;margin-bottom:6px"><b>Opmerking:</b> ${esc(o.note)}</div>`:''}
    <div>Totaal ${eur(o.total)}</div></div>`+
   (ok?`<div class="card">${prog}${chips}${n&&tot&&n<tot?`<div class="muted">Er ontbreken nog ${tot-n} zak(ken).</div>`:''}</div>`:'')+
   (o.status==='unpaid'?`<button class="gold big" data-onclick="paid()">Betaald (contant ontvangen)</button>`:'')+
   (!o.done&&!o.packed_at&&(o.status==='paid'||o.status==='unpaid')?`<button class="sec big" data-style="margin-bottom:8px;padding:10px" data-onclick="wachtbon()">Bon met volgnummer A${o.id} printen</button>`:'')+
   (ok?`<button class="big" data-style="background:#2a8a3a" data-onclick="done()">Bestelling meegegeven</button>`:'')+
   (n?`<button class="sec big" data-style="margin-top:8px;padding:10px" data-onclick="resetBags()">Gescande zakken wissen</button>`:'');
}
async function wachtbon(){
  if(!cur)return;
  try{const r=await api('wachtbon',{token:cur.order.token});beep();say('De bon met volgnummer '+esc(r.nr)+' wordt geprint.','green')}catch(e){beep('bad');say(esc(e.message),'red')}
}
async function paid(){
  const o0=cur;
  if(!o0||!await UI.confirm('Contant betaald?\n\nHeeft de klant '+eur(o0.order.due!=null?o0.order.due:o0.order.total)+' contant betaald? De bestelling wordt dan op betaald gezet.',{ok:'Ja, contant ontvangen'})||cur!==o0)return;
  try{cur=await api('paid',{token:cur.order.token});beep();say('Betaald gezet. Scan nu de overzakken.','green')}catch(e){beep('bad');say(esc(e.message),'red')}
  render();
}
async function done(){
  if(!cur)return;const o0=cur,bg=cur.bags,n=bg.scanned.length;
  if(!bg.total||n<bg.total){
    const t=!bg.total?'Er zijn geen overzakken gescand.':`Er zijn ${n} van ${bg.total} overzakken gescand.`;
    if(!await UI.confirm('Niet alle zakken gescand\n\n'+t+' Toch als meegegeven markeren?',{ok:'Toch meegeven'})||cur!==o0)return;
  }
  try{const name=cur.order.name;await api('done',{token:cur.order.token});cur=null;beep();say('Klaar: bestelling van '+esc(name)+' is meegegeven.','green')}
  catch(e){beep('bad');say(esc(e.message),'red')}
  render();
}
async function resetBags(){
  const o0=cur;
  if(!o0||!await UI.confirm('Gescande zakken wissen?\n\nDe teller van deze bestelling begint dan weer bij nul.',{ok:'Wissen'})||cur!==o0)return;
  try{cur=await api('reset',{token:cur.order.token});say('Teller teruggezet','orange')}catch(e){say(esc(e.message),'red')}
  render();
}
$('reset').onclick=()=>{cur=null;viaBag=false;say('');render()};
$('viabag').onclick=()=>{viaBag=!viaBag;say(viaBag?'Scan een zak (label) van de bestelling: de bestelling wordt dan geopend.':'','green');if(viaBag&&$('cambox').hidden)startCam();render()};
// Zoeken
async function search(){
  const q=$('q').value.trim();if(q.length<2)return;
  try{
    const r=(await api('search',{q})).results;
    if(q!==$('q').value.trim())return;
    const st={paid:'betaald',unpaid:'NOG TE BETALEN',pending:'wacht op betaling'};
    $('results').innerHTML=r.length?r.map(x=>`<button class="res" data-onclick="pick('${x.token}')"><b>A${x.id} ${esc(x.name)}</b>${x.company?' · 🏢 '+esc(x.company):''} · ${nlDate(x.date)} ${esc(fs(x.slot))}<br><span class="muted">${st[x.status]||esc(x.status)}${x.done?' · al afgehaald':''}</span></button>`).join(''):'<div class="muted" data-style="margin-top:8px">Niets gevonden.</div>';
  }catch(e){$('results').innerHTML=`<div class="ban red">${esc(e.message)}</div>`}
}
async function pick(t){
  try{warn=[];await load(t);$('results').innerHTML='';$('q').value='';window.scrollTo({top:0,behavior:'smooth'})}catch(e){say(esc(e.message),'red')}
}
let st=0;$('q').addEventListener('input',()=>{clearTimeout(st);if($('q').value.trim().length<2){$('results').innerHTML='';return}st=setTimeout(search,250)});
$('q').addEventListener('keydown',e=>{if(e.key==='Enter'){clearTimeout(st);search()}});
// Camera (qr-scanner, MIT; staat lokaal in dezelfde map), blijft doorlopend scannen
async function startCam(){
  $('camerr').hidden=true;
  try{
    const QrScanner=(await import(new URL('assets/js/qr-scanner.min.js',document.baseURI).href)).default;
    if(!qs)qs=new QrScanner($('v'),r=>onCode(String(r.data||r)),{preferredCamera:'environment',highlightScanRegion:true,returnDetailedScanResult:true,maxScansPerSecond:8});
    $('cambox').hidden=false;$('camstart').hidden=true;await qs.start();
    try{if(navigator.wakeLock)await navigator.wakeLock.request('screen')}catch(e){}
  }catch(e){
    $('cambox').hidden=true;$('camstart').hidden=false;
    $('camerr').hidden=false;$('camerr').textContent='Camera niet beschikbaar: '+((e&&e.message)||e)+'. Open de pagina via https en geef toestemming voor de camera.';
  }
}
function stopCam(){if(qs)qs.stop();$('cambox').hidden=true;$('camstart').hidden=false}
// onthouden of de camera uit stond (per apparaat)
function camOff(v){try{if(v===undefined)return localStorage.getItem('pickup.camoff')==='1';localStorage.setItem('pickup.camoff',v?'1':'0')}catch(e){return false}}
$('camstart').onclick=()=>{camOff(false);startCam()};
if(!camOff())startCam(); // camera meteen aan, tenzij u hem zelf had uitgezet (de browser vraagt de eerste keer om toestemming)
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&qs&&!$('cambox').hidden){qs.start().catch(()=>{});try{navigator.wakeLock&&navigator.wakeLock.request('screen')}catch(e){}}});

UI.reg({camOff,done,paid,wachtbon,pick,resetBags,stopCam,print:()=>window.print()});
