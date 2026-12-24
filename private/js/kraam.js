// Bestellingen aan de kraam: invoeren, klaar zetten en meegeven. Los van de online bestellingen en de administratie.
const $=id=>document.getElementById(id);
const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function api(p,b){
  const r=await fetch('api/kraam/'+p,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{}),credentials:'same-origin'});
  let j={};try{j=await r.json()}catch(e){}
  if(r.status===401){location.reload();return new Promise(()=>{})} // sessie verlopen: inlogformulier
  if(!r.ok)throw new Error(j.err||'Er ging iets mis ('+r.status+')');
  return j;
}
let D=null,cart={},paid=0,got=0,busy=false,pend=0; // pend: aantal acties onderweg (dan het scherm niet door een verversing overschrijven)
const hm=t=>{const d=new Date(t*1000),p=n=>String(n).padStart(2,'0');return p(d.getHours())+':'+p(d.getMinutes())};
const nowSrv=()=>D?D.now+(Date.now()-got)/1000:Date.now()/1000;
const mins=t=>Math.max(0,Math.floor((nowSrv()-t)/60));
const itemsTxt=l=>l.map(i=>'<b>'+i.qty+'</b> × '+esc(i.name)).join(', ');
function say(t,html){$('msg').innerHTML=t||html?(html||`<div class="ban red">${esc(t)}</div>`):''}
function beep(){try{if(navigator.vibrate)navigator.vibrate(80)}catch(e){}}

function drawProds(){
  $('prods').innerHTML=D.products.map(p=>{
    const q=cart[p.id]||0;
    return `<div class="pr2"><div class="pn">${esc(p.name)}</div>
      <div class="st"><button type="button" class="sec" data-onclick="chg('${p.id}',-1)" aria-label="minder">−</button><span class="v ${q?'':'z'}" id="q_${p.id}">${q}</span><button type="button" data-onclick="chg('${p.id}',1)" aria-label="meer">+</button></div>
      <div class="qk">${(p.quick||[]).map(n=>`<button type="button" class="sec" data-onclick="chg('${p.id}',${n})">+${n}</button>`).join('')}</div></div>`}).join('');
  upd();
}
function upd(){
  D.products.forEach(p=>{const e=$('q_'+p.id);if(e){e.textContent=cart[p.id]||0;e.className='v '+(cart[p.id]?'':'z')}});
  $('save').disabled=!Object.keys(cart).some(k=>cart[k]>0);
  $('p0').classList.toggle('on',!paid);$('p1').classList.toggle('on',!!paid);
}
function chg(id,n){cart[id]=Math.max(0,Math.min(999,(cart[id]||0)+n));if(!cart[id])delete cart[id];upd()}
function setPaid(v){paid=v?1:0;upd()}
function clearCart(){cart={};upd()}
async function save(){
  if(busy)return;const items=Object.keys(cart).map(id=>({id,qty:cart[id]}));if(!items.length)return;
  busy=true;$('save').disabled=true;
  try{
    const r=await api('add',{items,paid});beep();
    cart={};paid=0;upd();
    say('',`<div class="ok2"><div class="t">Opgeslagen. Geef de klant het nummer:</div><div class="n">K${r.order.nr}</div><div class="t">${itemsTxt(r.order.items)} · ${r.order.paid?'betaald':'nog afrekenen'}</div>${D.print?'<div class="t">De bon wordt geprint.</div>':''}</div>`);
    D.orders.push(r.order);drawList(); // meteen in de lijst, de verversing erna controleert alleen
    busy=false;load();
  }catch(e){say(e.message);$('save').disabled=false}
  finally{busy=false}
}
function card(o){
  const rd=o.st==='ready';
  return `<div class="ko ${rd?'rd':''}"><div class="h"><span class="kn">K${o.nr}</span>
    <button type="button" class="bd p${o.paid}" data-onclick="togglePaid(${o.id},${o.paid?0:1})">${o.paid?'Betaald':'Nog afrekenen'}</button></div>
    <div class="it">${itemsTxt(o.items)}</div>
    <div class="mt ${!rd&&mins(o.created)>=10?'late':''}">${rd?'Klaar sinds '+hm(o.ready_at)+' ('+mins(o.ready_at)+' min)':'Besteld om '+hm(o.created)+' · wacht '+mins(o.created)+' min'}</div>
    <div class="bt">${D.print?`<button type="button" class="sec" data-onclick="bon(${o.id},${o.nr})">Bon</button>`:''}${rd?`<button type="button" class="go" data-onclick="act('done',${o.id})">Meegegeven</button><button type="button" class="sec" data-onclick="act('back',${o.id})">Terug</button>`
      :`<button type="button" class="go" data-onclick="act('ready',${o.id})">Klaar</button><button type="button" class="sec" data-onclick="rm(${o.id},${o.nr})">Verwijderen</button>`}</div></div>`;
}
function drawPrint(){
  const e=$('pw');if(!e)return;
  e.innerHTML=D.print&&!D.print_ok?'<div class="ban red">De bonnenprinter is niet verbonden. Controleer of de Raspberry Pi aan staat en internet heeft. Bestellingen invoeren kan gewoon, de bonnen komen later.</div>':D.print&&D.print_err?`<div class="ban red">Bonnenprinter meldt: ${esc(D.print_err)}</div>`:'';
}
function drawList(){
  const l=D.orders,open=l.filter(o=>o.st==='open'),rd=l.filter(o=>o.st==='ready');
  $('cnt').textContent=l.length?`(${open.length} te maken, ${rd.length} klaar)`:'';
  $('list').innerHTML=l.length?[...open,...rd].map(card).join(''):'<div class="empty2">Niets openstaand.</div>';
  $('recent').innerHTML=D.recent.length?D.recent.map(o=>`<div class="rc"><span><span class="rn">K${o.nr}</span>${itemsTxt(o.items)} <span class="muted">${o.st==='removed'?'(verwijderd)':'(meegegeven '+hm(o.done_at)+')'}</span></span><button type="button" class="sec" data-onclick="act('restore',${o.id})">Terugzetten</button></div>`).join(''):'<div class="empty2">Nog niets afgerond vandaag.</div>';
}
async function load(){
  if(pend)return;
  try{const d=await api('data');if(pend)return;D=d;got=Date.now();if(!$('prods').firstChild||D.products.length!==$('prods').children.length)drawProds();drawList();drawPrint();$('upd').textContent='Bijgewerkt '+hm(D.now)}
  catch(e){say(e.message)}
}
// Knoppen reageren meteen: het scherm wordt direct aangepast en de server volgt. Gaat het mis, dan wordt het oude scherm teruggezet.
function optimistic(a,id){
  const i=D.orders.findIndex(o=>o.id===id);if(i<0)return false;const o=D.orders[i],t=Math.floor(nowSrv());
  if(a==='ready'&&o.st==='open'){o.st='ready';o.ready_at=t}
  else if(a==='back'&&o.st==='ready'){o.st='open';o.ready_at=0}
  else if(a==='done'||a==='remove'){D.orders.splice(i,1);o.st=a==='done'?'done':'removed';o.done_at=t;D.recent.unshift(o);D.recent=D.recent.slice(0,5)}
  else return false;
  return true;
}
async function act(a,id){
  if(busy&&a==='restore')return;
  const snap=JSON.stringify({o:D.orders,r:D.recent});
  const fast=D&&optimistic(a,id);if(fast){drawList();beep();say('')}
  pend++;if(!fast)busy=true;
  try{await api(a,{id});if(!fast){beep();say('');}}
  catch(e){if(fast){const s=JSON.parse(snap);D.orders=s.o;D.recent=s.r;drawList()}say(e.message)}
  finally{pend--;busy=false;if(!pend)load()}
}
async function bon(id,nr){if(busy)return;busy=true;try{await api('print',{id});say('',`<div class="ok2"><div class="t">Bon van K${nr} wordt opnieuw geprint.</div></div>`)}catch(e){say(e.message)}finally{busy=false}}
async function togglePaid(id,v){
  const o=D.orders.find(x=>x.id===id);if(!o)return;const was=o.paid;o.paid=v;drawList();pend++;
  try{await api('paid',{id,paid:v})}catch(e){o.paid=was;drawList();say(e.message)}finally{pend--;if(!pend)load()}
}
async function rm(id,nr){if(await UI.confirm('K'+nr+' verwijderen?\n\nDe bestelling verdwijnt van het kijkscherm. Gebruik dit als de klant is weggelopen of de bestelling niet doorgaat.',{ok:'Ja, verwijderen'}))act('remove',id)}
UI.reg({chg,setPaid,clearCart,save,act,rm,togglePaid,bon});
load();setInterval(()=>{if(!busy&&!document.hidden)load()},5000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)load()});
