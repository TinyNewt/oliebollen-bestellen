
const $=id=>document.getElementById(id);
const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const COL=['#a8161b','#d8a53a','#6b4a2b','#2a8a3a','#3b6fb6','#8a4fa0','#e07b10','#17898c'];
const dayName=d=>new Date(d+'T12:00').toLocaleDateString('nl-NL',{weekday:'long',day:'numeric',month:'long'});
const fs=s=>{s=String(s).replace(/(\d{1,2})\.(\d{2})/g,'$1:$2');return /^\d{1,2}:\d{2}\s*-\s*\d{1,2}:\d{2}$/.test(s)?s+' uur':s}; // in de database staat 10:30 - 11:00; bij het tonen komt er ' uur' achter
const shortSlot=s=>fs(s).replace(/\s*uur\s*$/i,'');
const hm=t=>{const d=new Date(t*1000),p=n=>String(n).padStart(2,'0');return p(d.getHours())+':'+p(d.getMinutes())};
const today=()=>new Date().toLocaleDateString('sv-SE');
async function api(p,b){
  const r=await fetch('api/prep/'+p,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{}),credentials:'same-origin'});
  let j={};try{j=await r.json()}catch(e){}
  if(r.status===401){location.reload();return new Promise(()=>{})} // sessie verlopen: inlogformulier
  if(!r.ok)throw new Error(j.err||'Er ging iets mis ('+r.status+')');
  return j;
}
let D=null,prods=[];
// onthouden: tabblad, dag en filter (blijft staan bij wisselen tussen /prep en /pickup)
const mem=(k,v)=>{try{if(v===undefined)return localStorage.getItem('prep.'+k);localStorage.setItem('prep.'+k,v)}catch(e){return null}};
async function reload(){
  try{
    D=await api('data');
    D.orders=D.orders.filter(o=>o.status==='paid'||(o.status==='unpaid'&&o.paypick)); // betaald, of nog te betalen bij het afhalen (zonder deadline): wel inpakken
    // producten in de volgorde van de instellingen, daarna eventuele oudere producten
    const names=D.products.map(p=>p.name);D.orders.forEach(o=>o.items.forEach(i=>{if(!names.includes(i.name))names.push(i.name)}));prods=names;
    const days=[...new Set(D.orders.map(o=>o.date))].sort(), cur=$('day').value||mem('day')||'';
    $('day').innerHTML=days.map(d=>`<option value="${d}">${esc(dayName(d))}</option>`).join('')+(days.length>1?'<option value="*">Alle dagen</option>':'');
    $('day').value=days.includes(cur)||cur==='*'?cur:(days.includes(today())?today():(days[0]||''));
    $('upd').textContent='Bijgewerkt '+hm(Date.now()/1000);
    render();
    if(!restored){restored=true;const y=+mem('sy'+curTab)||0;if(y)setTimeout(()=>scrollTo(0,y),60)} // scrollstand van de vorige keer terugzetten
  }catch(e){$('ov').innerHTML=`<div class="ban red">${esc(e.message)}</div>`}
}
function stopCam(){if(qs)qs.stop();$('cambox').hidden=true;$('camstart').hidden=false}
let camOff=mem('camoff')==='1'; // onthouden of de camera uit stond
let curTab=1,restored=false,svT=0;
function tab(n){
  mem('tab',n);curTab=n;
  $('ov').hidden=n!==1;$('pk').hidden=n!==2;$('prt').hidden=n!==1;
  $('t1').classList.toggle('on',n===1);$('t2').classList.toggle('on',n===2);
  if(n!==2)stopCam();else if(!camOff&&$('cambox').hidden)startCam()
}
function slotKey(s){const m=String(s).match(/(\d{1,2})[.:](\d{2})/);return m?(+m[1])*60+(+m[2]):99999} // op starttijd, ook voor afwijkende tijden
function selDays(){const v=$('day').value;return v==='*'?[...new Set(D.orders.map(o=>o.date))].sort():(v?[v]:[])}
function render(){if(!D)return;if($('day').value)mem('day',$('day').value);mem('hide',$('hide').checked?'1':'0');$('ov').innerHTML=selDays().map(overview).join('')||'<div class="card">Geen bestellingen.</div>';renderList()}
// ---- Overzicht per tijdblok + grafieken ----
function overview(day){
  const os=D.orders.filter(o=>o.date===day), slots=[...new Set(os.map(o=>o.slot))].sort((a,b)=>slotKey(a)-slotKey(b));
  const rows=slots.map(s=>{const so=os.filter(o=>o.slot===s),q={};so.forEach(o=>o.items.forEach(i=>q[i.name]=(q[i.name]||0)+i.qty));return {s,n:so.length,q,sg:so.reduce((a,o)=>a+(o.sugar||0),0)}});
  const sgT=rows.reduce((a,r)=>a+r.sg,0); // poedersuiker (zakjes), alleen intern; kolom alleen als er suiker nodig is
  const used=prods.filter(p=>rows.some(r=>r.q[p]));
  const tot={};rows.forEach(r=>used.forEach(p=>tot[p]=(tot[p]||0)+(r.q[p]||0)));
  const col=p=>COL[prods.indexOf(p)%COL.length];
  const head='<tr><th>Tijdblok</th><th>Best.</th>'+used.map(p=>`<th>${esc(p).replace(/\//g,'/<wbr>')}</th>`).join('')+(sgT?'<th class="sgc">Suiker</th>':'')+'</tr>';
  const body=rows.map(r=>`<tr><td>${esc(r.s)}</td><td>${r.n}</td>${used.map(p=>`<td>${r.q[p]||'-'}</td>`).join('')}${sgT?`<td class="sgc">${r.sg||'-'}</td>`:''}</tr>`).join('');
  const foot=`<tr class="tot"><td>Totaal</td><td>${os.length}</td>${used.map(p=>`<td>${tot[p]}</td>`).join('')}${sgT?`<td class="sgc">${sgT}</td>`:''}</tr>`;
  const notes=os.filter(o=>o.note||Object.keys(o.perbag||{}).length);
  const wide=used.length+(sgT?1:0)+2>=9; // negen of meer kolommen: deze pagina liggend afdrukken
  return `<div class="page card${wide?' wide':''}"><h2>Voorbereiding ${esc(dayName(day))}</h2>
   <div class="sub">${os.length} bestellingen${sgT?` &middot; poedersuiker: <b>${sgT}</b> ${sgT===1?'zakje':'zakjes'}`:''} &middot; afgedrukt ${new Date().toLocaleString('nl-NL',{dateStyle:'short',timeStyle:'short'})}</div>
   <div class="tw"><table class="${used.length+(sgT?1:0)+2>=9?'dn2':used.length+(sgT?1:0)+2>=7?'dn1':''}"><thead>${head}</thead><tbody>${body}</tbody><tfoot>${foot}</tfoot></table></div>
   <div class="legend">${used.map(p=>`<span><i data-style="background:${col(p)}"></i>${esc(p)}</span>`).join('')}</div>
   ${stacked(rows,used,col)}
   ${totalsBars(used,tot,col)}
   ${notes.length?`<div class="bz" data-style="margin-top:10px"><b>Bijzonderheden</b><ul data-style="margin:4px 0;padding-left:18px">${notes.map(o=>`<li>A${o.nr} ${esc(o.name)} (${esc(shortSlot(o.slot))}): ${esc([o.note,...o.items.filter(i=>o.perbag&&o.perbag[i.id]).map(i=>i.name+' '+o.perbag[i.id]+' per zakje')].filter(Boolean).join(' | '))}</li>`).join('')}</ul></div>`:''}
  </div>`;
}
function nice(m){if(m<=5)return 5;const p=Math.pow(10,Math.floor(Math.log10(m))),f=m/p;return (f<=1?1:f<=2?2:f<=5?5:10)*p}
// gestapelde staafgrafiek: stuks per tijdblok, per product een kleur
function stacked(rows,used,col){
  if(!rows.length)return '';
  const W=720,H=270,L=40,R=10,T=22,B=44,pw=W-L-R,ph=H-T-B;
  const mx=nice(Math.max(...rows.map(r=>used.reduce((a,p)=>a+(r.q[p]||0),0))));
  const bw=Math.min(60,pw/rows.length*.7), step=pw/rows.length;
  let g='';
  for(let i=0;i<=4;i++){const v=mx/4*i,y=T+ph-ph*v/mx;g+=`<line x1="${L}" x2="${W-R}" y1="${y}" y2="${y}" stroke="#ddd"/><text x="${L-5}" y="${y+4}" font-size="11" text-anchor="end" fill="#666">${Math.round(v)}</text>`}
  rows.forEach((r,i)=>{
    const x=L+step*i+(step-bw)/2;let y=T+ph,sum=0;
    used.forEach(p=>{const v=r.q[p]||0;if(!v)return;const h=ph*v/mx;y-=h;sum+=v;g+=`<rect x="${x}" y="${y}" width="${bw}" height="${h}" fill="${col(p)}" rx="2"/>`;if(h>14)g+=`<text x="${x+bw/2}" y="${y+h/2+4}" font-size="11" text-anchor="middle" fill="#fff" font-weight="700">${v}</text>`});
    g+=`<text x="${x+bw/2}" y="${y-5}" font-size="12" text-anchor="middle" font-weight="800" fill="#2a1a10">${sum}</text>`;
    g+=`<text x="${x+bw/2}" y="${H-B+16}" font-size="11" text-anchor="middle" fill="#444">${esc(shortSlot(r.s))}</text>`;
  });
  return `<div class="ch" data-style="margin-top:8px"><b>Stuks per tijdblok</b><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Stuks per tijdblok">${g}</svg></div>`;
}
// horizontale balken: totaal per product
function totalsBars(used,tot,col){
  if(!used.length)return '';
  const W=720,rh=30,H=used.length*rh+8,L=150,mx=Math.max(...used.map(p=>tot[p]));let g='';
  used.forEach((p,i)=>{const y=4+i*rh,w=(W-L-60)*tot[p]/mx;
    g+=`<text x="${L-8}" y="${y+18}" font-size="13" text-anchor="end" fill="#2a1a10">${esc(p)}</text><rect x="${L}" y="${y+3}" width="${w}" height="20" fill="${col(p)}" rx="4"/><text x="${L+w+6}" y="${y+18}" font-size="14" font-weight="800" fill="#2a1a10">${tot[p]}</text>`});
  return `<div class="ch" data-style="margin-top:8px"><b>Totaal per product</b><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Totaal per product">${g}</svg></div>`;
}
// ---- Inpakken ----
function renderList(){
  const days=selDays(),hide=$('hide').checked,os=D.orders.filter(o=>days.includes(o.date)&&(o.status==='paid'||o.paypick)&&!o.done); // inpaklijst: betaalde en 'betalen bij afhalen'-bestellingen die nog niet zijn afgehaald
  const n=os.filter(o=>o.packed_at).length;
  $('prog').innerHTML=`<b>${n} van ${os.length} bestellingen ingepakt</b><div class="pbar"><i data-style="width:${os.length?100*n/os.length:0}%"></i></div>`;
  const vis=os.filter(o=>!(hide&&o.packed_at));let h='',last='';
  const sumOf=list=>{const q={};list.forEach(o=>o.items.forEach(i=>q[i.name]=(q[i.name]||0)+i.qty));const sg=list.reduce((a,o)=>a+(o.sugar||0),0);return prods.filter(p=>q[p]).map(p=>`<b>${q[p]}</b> ${esc(p)}`).concat(sg?[`<b>${sg}</b> poedersuiker`]:[]).join(' &middot; ')};
  vis.sort((a,b)=>a.date.localeCompare(b.date)||slotKey(a.slot)-slotKey(b.slot)||a.id-b.id).forEach(o=>{
    const key=o.date+o.slot;if(key!==last){
      const so=os.filter(x=>x.date===o.date&&x.slot===o.slot),sp=so.filter(x=>x.packed_at).length;
      h+=`<h3 class="slot"><span>${days.length>1?esc(dayName(o.date))+' ':''}${esc(fs(o.slot))}</span><span class="muted">${sp}/${so.length} ingepakt</span></h3><div class="sum">${sumOf(so)}</div>`;last=key}
    const pb=o.items.filter(i=>o.perbag&&o.perbag[i.id]).map(i=>`${esc(i.name)}: ${o.perbag[i.id]} per zakje`).join(', ');
    h+=`<div class="o ${o.packed_at?'p':''}"><div><b>A${o.nr} ${esc(o.name)}</b>${o.status==='unpaid'?' <span class="muted">(nog te betalen bij het afhalen)</span>':''}<br>${o.items.map(i=>i.qty+' × '+esc(i.name)).join(', ')}
     ${o.sugar?`<div class="sgl">Poedersuiker: <b>${o.sugar}</b> ${o.sugar===1?'zakje':'zakjes'}</div>`:''}
     ${pb?`<div class="muted">${pb}</div>`:''}${o.note?`<div class="note">${esc(o.note)}</div>`:''}${o.packed_at?`<div class="muted">Ingepakt om ${hm(o.packed_at)}</div>`:''}</div>
     <button class="${o.packed_at?'sec':''}" data-style="white-space:nowrap" data-onclick="toggle(${o.id})">${o.packed_at?'Ongedaan':'Ingepakt'}</button></div>`;
  });
  h+=os.length?`<div class="card tot2"><b>Totaal ${days.length>1?'alle dagen':'deze dag'}</b> <span class="muted">(${os.length} bestellingen)</span><div class="sum" data-style="margin-top:8px;line-height:1.9">${sumOf(os)}</div></div>`:'';
  $('list').innerHTML=h||'<div class="card muted">Niets te tonen.</div>';
}
function say(t,c){$('msg').innerHTML=t?`<div class="ban ${c}">${t}</div>`:'';if(t)window.scrollTo({top:0,behavior:'smooth'})}
function beep(bad){
  if(navigator.vibrate)navigator.vibrate(bad?[200,100,200]:120);
  try{const a=new (window.AudioContext||window.webkitAudioContext)(),o=a.createOscillator(),g=a.createGain();o.connect(g);g.connect(a.destination);o.frequency.value=bad?220:880;g.gain.value=.15;o.start();o.stop(a.currentTime+(bad?.5:.12))}catch(e){}
}
function apply(r){const o=D.orders.find(x=>x.id===r.id);if(o)o.packed_at=r.packed_at;renderList()}
async function toggle(id){
  const o=D.orders.find(x=>x.id===id);if(!o)return;
  try{const r=await api('pack',{id,packed:!o.packed_at});apply(r);if(r.packed_at)say('Ingepakt: A'+r.nr+' '+esc(r.name),'green');else say('Ongedaan gemaakt: A'+r.nr+' '+esc(r.name),'orange')}
  catch(e){say(esc(e.message),'red')}
}
// Bon: ...?o=<token>   Overzak-label: .../zak?code=<zakcode>&nr=<nummer>&van=<totaal>   (oud label: ...?o=<token>&b=1&z=<nr>&n=<totaal>)
function parseTok(t){try{const u=new URL(t,location.href),q=u.searchParams,zk=q.get('code'),o=q.get('o');
  if(/\/zak\/?$/.test(u.pathname)&&/^[0-9a-f]{24}$/.test(zk||''))return {zak:zk,label:true,z:parseInt(q.get('nr'),10)||0,n:parseInt(q.get('van'),10)||0};
  return /^[0-9a-f]{24}$/.test(o||'')?{tok:o,label:q.get('b')==='1',z:parseInt(q.get('z'),10)||0,n:parseInt(q.get('n'),10)||0}:null}catch(e){return null}}
let qs=null,last={c:'',t:0},busy=false;
async function onCode(text){
  const now=Date.now();if(text===last.c&&now-last.t<3000){last.t=now;return}last={c:text,t:now};
  if(busy)return;busy=true;
  try{
    const c=parseTok(text);if(!c){beep(1);say('Onbekende QR-code','red');return}
    if(!c.label){beep(1);say('Dit is de bon van de klant. Scan de QR-code op een zak of verpakking van de bestelling.','red');return} // alleen zaklabels tellen bij het inpakken
    const r=await api('pack',c.zak?{zak:c.zak}:{token:c.tok});apply(r);
    if(r.already){beep(1);say('A'+r.nr+' '+esc(r.name)+' was al ingepakt (om '+hm(r.packed_at)+')','orange')}
    else{beep();say('Ingepakt: A'+r.nr+' '+esc(r.name)+(c.z&&c.n?' (zak '+c.z+' van '+c.n+')':''),'green')}
  }catch(e){beep(1);say(esc(e.message),'red')}
  finally{busy=false}
}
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
const setH=()=>document.documentElement.style.setProperty('--hh',document.querySelector('header').offsetHeight+'px');setH();addEventListener('resize',setH);
addEventListener('scroll',()=>{if(!restored)return;clearTimeout(svT);svT=setTimeout(()=>mem('sy'+curTab,Math.round(scrollY)),200)});
addEventListener('pagehide',()=>{if(restored)mem('sy'+curTab,Math.round(scrollY))});
$('hide').checked=mem('hide')==='1';
tab(+mem('tab')===2?2:1);reload();


// Hulpfuncties voor knoppen (voorheen inline)
const camUserOff=()=>{camOff=true;mem('camoff','1');stopCam()}, camUserOn=()=>{camOff=false;mem('camoff','0');startCam()};
UI.reg({camUserOff,camUserOn,reload,render,tab,toggle,print:()=>window.print()});
