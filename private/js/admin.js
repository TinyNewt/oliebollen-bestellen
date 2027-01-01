
const $=id=>document.getElementById(id), eur=c=>'€ '+(c/100).toFixed(2).replace('.',','),
 esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';'),
 day=d=>new Date(d+'T12:00').toLocaleDateString('nl-NL',{weekday:'short',day:'numeric',month:'short'}),
 api=(u,m,b)=>fetch(u,{method:m||'GET',headers:{'Content-Type':'application/json'},body:b&&JSON.stringify(b)}).then(r=>{if(r.status===401){location.reload();return new Promise(()=>{})} return r.json()}); // 401 = sessie verlopen: inlogformulier
let cfg,orders=[],editId=null,HIST=false;try{HIST=localStorage.getItem('adm.hist')==='1'}catch(e){}
const inSeason=o=>!cfg.seasonStart||Number(o.created)>=cfg.seasonStart, vis=o=>HIST||inSeason(o); // standaard alleen het huidige seizoen; oude bestellingen blijven bewaard en doorzoekbaar
async function setHist(){PG=1;HIST=$('hist').checked;try{localStorage.setItem('adm.hist',HIST?'1':'0')}catch(e){}
  orders=await api('api/admin/orders'+(HIST?'?hist=1':'')); // vorige seizoenen worden alleen opgehaald als het vinkje aan staat
  buildFilter();render();lookup()}
const dayY=d=>HIST?day(d)+' '+String(d).slice(0,4):day(d); // met het vinkje aan staat het jaar erbij
let PG=1,HLJUMP=true;const PS=10,pg1=()=>{PG=1},goPg=n=>{PG+=n;render();const e=$('dtord');if(e)e.scrollIntoView({block:'start'})};
const HL=(location.search.match(/[?&]c=([0-9a-f]{24})/)||[])[1]||'';

async function load(){
  cfg=await api('api/config');pageUrls(); orders=await api('api/admin/orders'+(HIST?'?hist=1':''));
  const us=await api('api/admin/usage'); Object.assign(cfg,us.priv||{});cfg.plimit=us.plimit;cfg.sold=us.sold;seasTxt(); cfg.pused=us.pused; cfg.products=us.products; wkLoad();
  if(!$('md').options.length)init();else syncLists();
  $('hist').checked=HIST;seasTxt();buildFilter();render();
  if(HL&&!$('code').value)$('code').value=HL;
  lookup();
}
function syncLists(){ // dagen en tijdblokken in keuzelijsten opnieuw opbouwen (ook na het wijzigen van de instellingen), gekozen waarden blijven staan
  const keep=(id,html)=>{const e=$(id),cur=e.value;e.innerHTML=html;if([...e.options].some(o=>o.value===cur))e.value=cur};
  keep('md','<option value="">— kies een dag —</option>'+cfg.dates.map(d=>`<option value="${d}">${day(d)}</option>`).join(''));
  keep('ms','<option value="">— kies een tijdblok —</option>'+cfg.slots.map(t=>`<option value="${esc(t)}">${esc(fs(t))}</option>`).join(''));
  keep('lks','<option value="">— eigen tijd →</option>'+cfg.slots.map(t=>`<option value="${esc(t)}">${esc(fs(t))}</option>`).join(''));
  const off=new Set([...document.querySelectorAll('.lkcdc:not(:checked),.lkcsc:not(:checked)')].map(x=>x.value));
  lkLists();document.querySelectorAll('.lkcdc,.lkcsc').forEach(x=>{if(off.has(x.value))x.checked=false});
}
function init(){
  syncLists();
  buildProducts();buildCaps();whenSum();
  loadLinks();lkPreview();
  $('cap').value=cfg.cap;$('ob').value=cfg.overbag||3;$('kjv').value=cfg.kijkVooruit==null?45:cfg.kijkVooruit;$('wku').value=cfg.wijzigKraamUren==null?24:cfg.wijzigKraamUren;$('wal').checked=!!cfg.wachtAltijd;$('snm').value=cfg.snelMax==null?5:cfg.snelMax;$('kxq').value=(cfg.kraamExtra||[]).join(', ');$('sna').checked=cfg.snelAan!==false;$('wbon').checked=!!cfg.wachtbon;$('wbp').value=cfg.wachtbonPrinter||'';$('avv').checked=cfg.afhaalnrVooraf!==false;$('sgp').value=cfg.sugarPer==null?6:cfg.sugarPer;$('sgg').value=cfg.sugarGroup==null?'bollen':cfg.sugarGroup;$('bnl').value=cfg.bonLogo||'';$('bni').value=cfg.iconUrl||'';$('bnt').value=cfg.bonTip||'';$('bng').value=cfg.bonGroet||'';$('bnf').value=cfg.bonFoot||'';$('sgh').textContent='Groepen nu: '+([...new Set(cfg.products.map(p=>p.group).filter(Boolean))].join(', ')||'geen')+'.';$('anote').checked=cfg.allowNote!==false;$('apb').checked=cfg.allowPerbag!==false;$('acash').checked=cfg.allowCash!==false;$('anodl').checked=!!cfg.noPayDeadline;$('aovr').checked=cfg.allowOverride!==false;$('afb').checked=!!cfg.forceBase;$('afbu').textContent=cfg.base||'';$('dl').value=nlD(cfg.deadline.slice(0,10))+cfg.deadline.slice(10);$('dates').value=cfg.dates.map(nlD).join('\n');$('slots').value=cfg.slots.map(s=>fs(s).replace(/\s*uur\s*$/i,'')).join('\n');valSlots(false);valDates(false);
  cfg.products.forEach(p=>addP(p));
}
const fin=o=>o.done||o.status==='cancelled'; // afgehandeld: afgehaald of geannuleerd
function buildFilter(){
  const cur=$('fd').value, ds=[...new Set([...cfg.dates,...orders.filter(vis).map(o=>o.date)])].sort();
  // Met 'verberg afgehandeld' aan: alleen dagen waar nog iets te zien is
  const fds=$('hd').checked?ds.filter(x=>orders.some(o=>vis(o)&&o.date===x&&o.status!=='expired'&&!fin(o))):ds;
  $('fd').innerHTML='<option value="">Alle dagen</option>'+fds.map(d=>`<option value="${d}">${dayY(d)}</option>`).join('');
  $('fd').value=cur; if($('fd').value!==cur)$('fd').value='';
  const cd=$('csvday').value;
  $('csvday').innerHTML='<option value="">Alle dagen</option>'+ds.map(d=>`<option value="${d}">${day(d)}</option>`).join('');
  $('csvday').value=cd;
}

/* ---------- bestelformulier (nieuw of bewerken) ---------- */
const dealsOf=p=>{const g=p.group||p.id,q=new Set();cfg.products.filter(x=>(x.group||x.id)===g).forEach(x=>(x.deals||[]).forEach(e=>q.add(e.qty)));return [...q].sort((a,b)=>b-a)};
function buildProducts(){
  $('mi').innerHTML=cfg.products.map(p=>`<div class="prod"><div class="pn">${esc(p.name)}<small>${eur(p.price)} per stuk</small></div>
   <div class="qs"><label class="qi">Stuks<input name="stuks-${p.id}" type="number" min="0" max="999" inputmode="numeric" data-pcs="${p.id}" placeholder="0" data-oninput="pcs()" data-onfocus="this.select()"></label>
   ${dealsOf(p).map(q=>`<label class="qi">Zak ${q}<input name="zak-${p.id}" type="number" min="0" max="99" inputmode="numeric" data-bag="${p.id}" data-q="${q}" placeholder="0" data-oninput="pcs()" data-onfocus="this.select()"></label>`).join('')}
   <label class="qi" id="pbl_${p.id}" hidden>Per zakje<input name="perzak-${p.id}" type="number" min="1" max="999" inputmode="numeric" data-pb="${p.id}" placeholder="-" data-onfocus="this.select()"></label>
   <span class="sum" id="s_${p.id}"></span></div></div>`).join('');
}
const pn=id=>{const p=cfg.products.find(x=>x.id===id);let n=+document.querySelector(`[data-pcs="${id}"]`).value||0,bag=false;
  document.querySelectorAll(`[data-bag="${id}"]`).forEach(i=>{const k=+i.value||0;if(k){bag=true;n+=k*(+i.dataset.q)}});return {n:Math.min(999,n),bag}};
function perbagFrom(){const o={};document.querySelectorAll('[data-pb]').forEach(i=>{const n=parseInt(i.value,10)||0;if(n>0)o[i.dataset.pb]=n});return o}
function itemsFrom(){const it={};cfg.products.forEach(p=>{const r=pn(p.id);if(r.n>0)it[p.id]=r.n});return it}
function pcs(){cfg.products.forEach(p=>{const r=pn(p.id);$('s_'+p.id).textContent=r.bag?'= '+r.n+' stuks':'';const l=$('pbl_'+p.id);l.hidden=!(r.n>0);if(l.hidden)l.firstElementChild.value=''});mtot()}
const fs=s=>{s=String(s).replace(/(\d{1,2})\.(\d{2})/g,'$1:$2');return /^\d{1,2}:\d{2}\s*-\s*\d{1,2}:\d{2}$/.test(s)?s+' uur':s}; // in de database staat 10:30 - 11:00; bij het tonen komt er ' uur' achter
const adjCents=()=>Math.round((parseFloat(($('madj').value||'0').replace(',','.'))||0)*100);
const mstFree=()=>{const st=$('mst');delete st.dataset.prev;st.disabled=false};
async function mtot(){
  const eo=editId?orders.find(x=>x.id===editId):null, q=await api('api/quote','POST',{items:itemsFrom(),token:eo?eo.token:undefined});
  if(document.activeElement===$('madj'))$('madjp').value=''; // bedrag in euro ingevuld: het percentage vervalt
  const pc=Math.max(0,Math.min(100,parseFloat(($('madjp').value||'0').replace(',','.'))||0));
  if(pc)$('madj').value=(Math.round(q.total*pc/100)/100).toFixed(2).replace('.',','); // percentage: wordt omgerekend naar euro's en volgt het totaal
  const want=adjCents(), adj=Math.max(0,Math.min(want,q.total));
  if(want!==adj&&document.activeElement!==$('madj'))$('madj').value=adj?(adj/100).toFixed(2).replace('.',','):''; // korting nooit hoger dan het bedrag en nooit negatief
  const zero=q.total-adj<1&&q.total>0, st=$('mst');
  if(zero){if(!st.dataset.prev)st.dataset.prev=st.value;st.value='paid';st.disabled=true}else if(st.dataset.prev!==undefined){st.value=st.dataset.prev;delete st.dataset.prev;st.disabled=false}
  $('mt').textContent='Totaal '+eur(q.total-adj)+(q.discount?' (staffelkorting '+eur(q.discount)+' verwerkt)':'')+(adj?' (korting '+eur(adj)+')':'')+(zero?' - niets te betalen, wordt als betaald opgeslagen':'');
}
function nlD(i){const m=String(i||'').match(/^(\d{4})-(\d{2})-(\d{2})$/);return m?m[3]+'-'+m[2]+'-'+m[1]:String(i||'')} // JJJJ-MM-DD -> DD-MM-JJJJ
function isoD(v){v=String(v||'').trim();if(!v)return '';let m=v.match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/),y,mo,da;
  if(m){[y,mo,da]=[m[1],m[2],m[3]]}else{m=v.match(/^(\d{1,2})\s*[-\/.\s]\s*(\d{1,2})\s*[-\/.\s]\s*(\d{2}|\d{4})$/)||v.match(/^(\d{2})(\d{2})(\d{4})$/);if(!m)return '';[da,mo,y]=[m[1],m[2],m[3].length===2?'20'+m[3]:m[3]]}
  const t=new Date(+y,+mo-1,+da);if(t.getFullYear()!==+y||t.getMonth()!==+mo-1||t.getDate()!==+da)return '';
  return y+'-'+String(mo).padStart(2,'0')+'-'+String(da).padStart(2,'0')} // 30-12-2026 / 30/12/26 / 30122026 -> JJJJ-MM-DD ('' = ongeldig)
function fixD(id){const e=$(id),v=e.value.trim(),i=isoD(v);if(v&&i)e.value=nlD(i);e.style.outline=v&&!i?'2px solid #c0392b':'';if(id==='mcd')whenSum();else lkFix()}
function fixDL(){const m=String($('dl').value).trim().match(/^(\S+)\s+(\d{1,2})\s*[.:;,hu]\s*(\d{2})$/);const i=m?isoD(m[1]):isoD($('dl').value);return i?i+' '+(m?String(m[2]).padStart(2,'0')+':'+m[3]:'23:59'):''}
// Tijdblokken: één per regel, bijv. 10:30 - 11:00 (zonder 'uur'; dat komt er alleen bij het tonen achter)
function slotPart(v){v=String(v).trim().replace(/\s*(uur|u|h)$/i,'');const m=v.match(/^(\d{1,2})\s*[.:;,hHuU\s]\s*(\d{2})$/)||v.match(/^(\d{1,2})(\d{2})$/);if(!m||+m[1]>23||+m[2]>59)return null;return m[1]+':'+m[2]} // uur zoals getypt (09:30 blijft 09:30), zodat bestaande tijdblokken hetzelfde blijven
function slotCheck(){const errs=[],slots=[],seen=new Set(),iv=[];
  $('slots').value.split('\n').forEach((raw,i)=>{const x=raw.trim();if(!x)return;const p=x.replace(/\s*uur\s*$/i,'').split(/\s*[-\u2013\u2014]\s*/);
    if(p.length>2||!p[0]){errs.push('Regel '+(i+1)+': "'+x+'" gebruik bijv. 10:30 - 11:00');return}
    const a=slotPart(p[0]),b=p.length===2?slotPart(p[1]):null;
    if(a===null||(p.length===2&&b===null)){errs.push('Regel '+(i+1)+': "'+x+'" is geen geldige tijd (gebruik bijv. 10:30 - 11:00)');return}
    const mins=t=>{const q=t.split(':');return +q[0]*60+ +q[1]};
    if(b!==null&&mins(b)<=mins(a)){errs.push('Regel '+(i+1)+': de eindtijd moet na de begintijd liggen ('+x+')');return}
    const key=b!==null?a.replace(/^(\d):/,'0$1:')+'-'+b.replace(/^(\d):/,'0$1:'):a;
    const s=b!==null?a+' - '+b:a;if(seen.has(s)){errs.push('Regel '+(i+1)+': "'+x+'" staat er dubbel in');return}
    seen.add(s);slots.push(s);if(b!==null)iv.push([mins(a),mins(b),s])});
  const warn=[];iv.slice().sort((p,q)=>p[0]-q[0]).forEach((v,k,arr)=>{if(k&&v[0]<arr[k-1][1])warn.push('"'+arr[k-1][2]+'" en "'+v[2]+'" overlappen')});
  return {errs,slots,warn}}
function valSlots(fix){const r=slotCheck(),e=$('slotsval');
  if(fix&&!r.errs.length)$('slots').value=r.slots.map(s=>s.replace(/\s*uur$/,'')).join('\n'); // nette schrijfwijze, zonder uur
  e.innerHTML=r.errs.length?'<span data-style="color:#c0392b">'+r.errs.map(esc).join('<br>')+'</span>':(r.warn.length?'<span data-style="color:#9a6a00">Let op: '+r.warn.map(esc).join('; ')+'</span>':(r.slots.length?'<span data-style="color:#176b2c">✔ '+r.slots.length+' tijdblokken</span>':''))}
function valDates(fix){const bad=[],ok=[];$('dates').value.split('\n').forEach((raw,i)=>{const x=raw.trim();if(!x)return;const iso=isoD(x);if(!iso){bad.push('Regel '+(i+1)+': "'+x+'" is geen geldige datum (dd-mm-jjjj)');return}ok.push(iso)});
  if(fix&&!bad.length)$('dates').value=[...new Set(ok)].map(nlD).join('\n');
  $('datesval').innerHTML=bad.length?'<span data-style="color:#c0392b">'+bad.map(esc).join('<br>')+'</span>':(ok.length?'<span data-style="color:#176b2c">✔ '+ok.length+' dagen</span>':'')}
function normT(v){v=String(v).trim();let m=v.match(/^(\d{1,2})\s*(?:[.:;,\-\/hHuU]|\s)\s*(\d{2})\s*(?:uur|u|h)?$/i)||v.match(/^(\d{1,2})(\d{2})\s*(?:uur|u|h)?$/i);
  if(!m){const h=v.match(/^(\d{1,2})\s*(?:uur|u|h)?$/i);if(h)m=[0,h[1],'00'];else return v}
  return +m[1]>23||+m[2]>59?v:String(m[1]).padStart(2,'0')+':'+m[2]}
function fixT(id){const e=$(id);e.value=normT(e.value);if(id==='mct')whenSum();else lkPreview()} // 12.00 / 12;00 / 1200 -> 12:00
function whenSum(){ // laat zien welke afhaaltijd er straks wordt opgeslagen; een afwijkende waarde gaat voor op de lijst
  const cd=isoD($('mcd').value),ct=$('mct').value.trim(),dd=cd||$('md').value,tt=ct||$('ms').value;
  $('md').style.opacity=cd?.45:1;$('ms').style.opacity=ct?.45:1;
  const custom=!!(cd||ct);
  $('msum').style.background=custom?'#fff1d6':'#eef3ea';
  $('msum').innerHTML='<b>Afhalen:</b> '+(dd?day(dd)+(cd?' '+dd.slice(0,4):''):'<i>geen dag</i>')+', '+(tt?esc(fs(tt)):'<i>geen tijd</i>')+(cd&&dd<new Date().toLocaleDateString('sv-SE')?' <b data-style="color:#a8161b">Let op: deze datum ligt in het verleden.</b>':'')+(custom?' <b>(afwijkend, bezetting niet gecontroleerd)</b> <button type="button" data-onclick="clrCustom()">Afwijkend wissen</button>':'');
}
function formErr(ids,msg){ // ontbrekende velden rood markeren en melding tonen
  ids.forEach(i=>$(i).classList.add('bad'));$('mm').textContent='⚠ '+msg;$('mm').className='err';$(ids[0]).scrollIntoView({block:'center'});if($(ids[0]).focus)$(ids[0]).focus();
}
document.addEventListener('input',e=>e.target.classList&&e.target.classList.remove('bad'));
document.addEventListener('change',e=>{e.target.classList&&e.target.classList.remove('bad');if(e.target.closest&&e.target.closest('#mi'))$('mi').classList.remove('bad')});
async function saveOrder(){
  document.querySelectorAll('.bad').forEach(e=>e.classList.remove('bad'));$('mm').className='';
  if($('mcd').value.trim()&&!isoD($('mcd').value)){formErr(['mcd'],'De afwijkende datum is niet geldig. Gebruik dag-maand-jaar, bijv. 30-12-2026.');return}
  const cdv=isoD($('mcd').value),ctv=$('mct').value.trim(),miss=[],why=[]; // bij een nieuwe of gewijzigde bestelling moet bewust een dag, tijd en betaling gekozen worden
  if(!$('mn').value.trim()){miss.push('mn');why.push('naam')}
  if(!Object.keys(itemsFrom()).length){miss.push('mi');why.push('minstens één product')}
  if(!cdv&&!$('md').value){miss.push('md');why.push('afhaaldag')}
  if(!ctv&&!$('ms').value){miss.push('ms');why.push('tijdblok')}
  if($('mst').selectedOptions[0].id==='mpick'){miss.push('mst');why.push('betaling')}
  if(miss.length){formErr(miss,'Nog niet ingevuld: '+why.join(', ')+'.');return}
  const b={biz:$('mbz').checked?{company:$('bzc').value,attn:$('bza').value,street:$('bzs').value,zip:$('bzp').value,city:$('bzt').value,kvk:$('bzk').value,btw:$('bzb').value,ref:$('bzr').value}:null,name:$('mn').value,phone:$('mp').value,email:$('me').value,date:$('md').value,slot:$('ms').value,
    custom_date:isoD($('mcd').value),custom_time:$('mct').value,status:$('mst').value==='pickup'?'unpaid':$('mst').value,paypick:$('mst').value==='pickup'?1:($('mst').value?0:undefined),force:$('mf').checked,adjust:adjCents(),items:itemsFrom(),note:$('mnote').value,perbag:perbagFrom()};
  let j=editId?await api('api/admin/order/'+editId,'PUT',b):await api('api/admin/order','POST',b);
  for(let n=0;editId&&j&&j.need&&n<4;n++){ // eerst keuzes maken: factuur vervangen en/of verschil verrekenen
    if(j.need==='invoice'){
      const c=await dlg(j.sup?{title:'Aanvullende factuur',body:'<p>Voor deze bestelling is al een factuur uitgegeven (<b>'+esc(j.invno)+'</b>).</p><p>Er komen alleen extra producten bij. Die factuur blijft geldig; de extra producten komen op een aanvullende factuur met een nieuw nummer (geen creditfactuur).</p>',buttons:[{t:'Doorgaan en opslaan',v:'go',cls:'pri'}]}:{title:'Factuur wordt vervangen',body:'<p>Voor deze bestelling is al een factuur uitgegeven (<b>'+esc(j.invno)+'</b>).</p><p>De wijziging maakt een creditfactuur voor de oude factuur en een nieuwe factuur met een nieuw nummer.</p>',buttons:[{t:'Doorgaan en opslaan',v:'go',cls:'pri'}]});
      if(!c)return;
      b.reinvoice=true}
    else if(j.need==='settle'){
      const d=j.diff,a=eur(Math.abs(d));
      const bt=d>0?[{t:'Klant betaalt '+a+' nu contant',v:'cash',cls:'pri'},{t:'Het verschil staat open (betalen bij het afhalen of online)',v:'open'}]:[{t:a+' contant teruggegeven',v:'cash',cls:'pri'}].concat(j.mollie?[{t:a+' terugbetalen via Mollie',v:'mollie'}]:[]);
      const c=await dlg({title:'Totaal gewijzigd',body:'<p>De klant heeft <b>'+eur(j.paid)+'</b> betaald. Het nieuwe totaal is <b>'+eur(j.total)+'</b>, dus <b>'+a+(d>0?' meer':' minder')+'</b>.</p><p>'+(d>0?'Hoe wordt het verschil betaald?':'Hoe krijgt de klant het verschil terug?')+'</p>',buttons:bt});
      if(!c){$('mm').textContent='De wijziging is niet opgeslagen.';$('mm').className='err';return}
      b.settle=c.v}
    else break;
    if(b.mailchange===undefined){if(b.email){const c=await dlg({title:'Klant mailen?',body:'<p>Wilt u de klant een e-mail sturen over de wijziging (nieuw totaal, wat er nog te betalen of terug te krijgen is, en een eventuele nieuwe factuur)?</p>',buttons:[{t:'Ja, e-mail sturen',v:'yes',cls:'pri'},{t:'Nee, niet mailen',v:'no'}]});if(!c)return;b.mailchange=c.v==='yes'}else b.mailchange=false}
    j=await api('api/admin/order/'+editId,'PUT',b)}
  $('mm').textContent=j.err?'⚠ '+j.err:'Opgeslagen ✔';$('mm').className=j.err?'err':'';
  if(j.ok){resetForm();$('mm').textContent='Opgeslagen ✔';await load()}
}
function jumpTo(id){ // snelmenu bovenaan: klapt het blok open en scrolt ernaartoe
  const e=$(id);if(!e)return;
  if(e.tagName==='DETAILS'){e.open=true;if(id==='invbox')invLoad()}
  e.scrollIntoView({behavior:'smooth',block:'start'});
  if(id==='fz')$('code').focus({preventScroll:true});
}
function resetForm(){
  editId=null;
  ['mn','mp','me','mcd','mct','madj','madjp','mnote','bzc','bza','bzs','bzp','bzt','bzk','bzb','bzr'].forEach(i=>$(i).value='');mstFree();$('mbz').checked=false;$('mbzf').hidden=true;$('mf').checked=false;$('mst').value='';$('mkeep').disabled=$('mkeep').hidden=true;
  document.querySelectorAll('#mi input').forEach(i=>i.value='');
  $('ms').value='';$('md').value='';whenSum();
  $('ftitle').textContent='Nieuwe bestelling invoeren';$('fsub').hidden=false;$('editbar').hidden=true;$('mcancel').hidden=true;$('msave').textContent='Opslaan';
  $('mm').textContent='';pcs();
}
async function startEdit(id){
  const o=orders.find(x=>x.id===id);
  const gone=o.items.filter(i=>!cfg.products.some(p=>p.id===i.id));
  if(gone.length&&!await UI.confirm('Let op\n\n'+gone.map(i=>i.name).join(', ')+' staat niet meer in de productlijst en verdwijnt bij het opslaan.',{ok:'Doorgaan met wijzigen'}))return;
  resetForm();editId=id;
  $('mn').value=o.name;$('mp').value=o.phone;$('me').value=o.email||'';
  if(o.biz){$('mbz').checked=true;$('mbzf').hidden=false;const z=o.biz;$('bzc').value=z.company||'';$('bza').value=z.attn||'';$('bzs').value=z.street||'';$('bzp').value=z.zip||'';$('bzt').value=z.city||'';$('bzk').value=z.kvk||'';$('bzb').value=z.btw||'';$('bzr').value=z.ref||''}
  if(cfg.dates.includes(o.date)&&cfg.slots.includes(o.slot)){$('md').value=o.date;$('ms').value=o.slot}
  else{$('mcd').value=nlD(o.date);$('mct').value=o.slot}
  whenSum();
  o.items.forEach(i=>{const e=document.querySelector(`[data-pcs="${i.id}"]`);if(e)e.value=i.qty;const b=document.querySelector(`[data-pb="${i.id}"]`);if(b&&o.perbag&&o.perbag[i.id])b.value=o.perbag[i.id]});
  $('mnote').value=o.note||'';
  $('madj').value=o.adjust?(o.adjust/100).toFixed(2).replace('.',','):'';$('madjp').value='';
  const keep=!(o.status==='paid'||o.status==='unpaid'); // 'Ongewijzigd' alleen tonen bij wijzigen van een bestelling met een andere status
  mstFree();$('mkeep').disabled=$('mkeep').hidden=!keep;if(keep)$('mkeep').selected=true;else $('mst').value=o.status==='unpaid'&&o.paypick?'pickup':o.status;
  $('ftitle').textContent='Bestelling #'+id+' wijzigen';$('fsub').hidden=true;$('dtff').open=true;
  $('editbar').hidden=false;
  $('editbar').innerHTML='Je wijzigt <b>#'+id+' '+esc(o.name)+'</b>. De prijs wordt opnieuw berekend met de huidige prijzen en staffels.';
  $('mcancel').hidden=false;$('msave').textContent='Wijzigingen opslaan';
  pcs();$('ff').scrollIntoView({behavior:'smooth'});
}

/* ---------- overzicht ---------- */
// Per tijdblok het verbruik van producten met een limiet (bijv. bollen 84/100)
const glab=g=>{const ps=cfg.products.filter(p=>(p.group||p.id)===g);return ps.length>1?g:(ps[0]?ps[0].name:g)};
const pl=(d,s)=>Object.entries(cfg.plimit||{}).map(([g,m])=>{const u=((((cfg.pused||{})[d]||{})[s])||{})[g]||0;return `<br><small class="${u>=m?'vol':''}">${esc(glab(g))}: ${u}/${m}</small>`}).join('');
function paySplit(d){ // hoeveel er online en contant is betaald (alle bestellingen van de gekozen dag of het seizoen, ook al afgehaald)
  const S={on:[0,0],cash:[0,0],owe:[0,0]};
  orders.filter(o=>vis(o)&&(!d||o.date===d)&&(o.status==='paid'||o.status==='unpaid')&&o.total>0).forEach(o=>{
    if(o.status==='paid'){const k=o.method==='mollie'?'on':'cash';S[k][0]++;S[k][1]+=o.total}
    else if(o.done){S.cash[0]++;S.cash[1]+=o.due!=null?o.due:o.total} // afgehaald zonder als betaald te zijn gezet: telt als contant meegegeven
    else{S.owe[0]++;S.owe[1]+=o.due!=null?o.due:o.total}});
  const f=(l,v,c)=>`<span class="nw"><span ${c?'class="'+c+'" ':''}>${l}:</span> <b>${eur(v[1])}</b> <small>(${v[0]} bestelling${v[0]===1?'':'en'})</small></span>`;
  return `<p title="Een bestelling telt als online als de klant via iDEAL of Wero heeft betaald, anders als contant. Alle bestellingen van ${d?'deze dag':'het hele seizoen'} tellen mee, ook als ze al zijn afgehaald. Geannuleerde bestellingen en bestellingen zonder bedrag tellen niet mee.">Betalingen ${d?'op '+esc(day(d)):'dit seizoen'}: `+f('online betaald',S.on)+'<span class="sep"> &middot; </span>'+f('contant betaald',S.cash)+'<span class="sep"> &middot; </span>'+f('nog te betalen',S.owe,S.owe[0]?'vol':'')+'</p>'}
function render(){
  $('occ').innerHTML='<table><tr><th></th>'+cfg.slots.map(s=>`<th>${esc(fs(s))}</th>`).join('')+'</tr>'+cfg.dates.map(d=>
   `<tr><th>${day(d)}</th>`+cfg.slots.map(s=>{const n=cfg.used[d][s], c=cfg.limits[d][s], full=n>=c;
   return `<td class="${full?'vol':''}" data-style="${full?'background:#fde2e2':''}">${n} / ${c}${c===0?' dicht':full?' VOL':''}${pl(d,s)}</td>`}).join('')+'</tr>').join('')+'</table>';
  const d=$('fd').value, hide=$('hd').checked;
  const rows=orders.filter(o=>vis(o)&&(!d||o.date===d)&&o.status!=='expired'&&!(hide&&fin(o))).sort(sorter($('so').value));
  const open=rows.filter(o=>!o.done&&(o.status==='paid'||o.status==='unpaid')), t={};
  open.forEach(o=>o.items.forEach(i=>t[i.name]=(t[i.name]||0)+i.qty));
  const due=open.filter(o=>o.status==='unpaid').reduce((a,o)=>a+(o.due!=null?o.due:o.total),0);
  $('sum').innerHTML=`<p><b>${open.length}</b> bestellingen nog af te halen<span class="sep"> &middot; </span><span class="nw">nog te ontvangen: <b>${eur(due)}</b></span></p><p>`+
   (Object.entries(t).map(([n,q])=>`<b>${q}&times;</b> ${esc(n)}`).join(' &middot; ')||'Niets meer af te halen')+'</p>'+paySplit(d);
  const pay=o=>(o.status==='unpaid'?`<b class="vol">Nog te betalen ${eur(o.due!=null?o.due:o.total)}</b>${o.paypick?'<br><small class="pdt">bij het afhalen</small>':''}`:o.status==='paid'?'Betaald'+pdt(o,true):{paid:'Betaald',pending:'Wacht op betaling',cancelled:'Geannuleerd'}[o.status]||o.status)+rfdTxt(o);
  const rowH=o=>{const off=o.status==='cancelled'||o.status==='pending';
    const h=`<tr class="${o.status==='cancelled'?'canc ':''}${o.source==='manual'?'c ':''}${o.done||off?'dim ':''}${o.done?'done ':''}${o.token===HL?'hl':''}">
   <td class="k"><input name="klaar" type="checkbox" ${o.done?'checked':''} ${off||(!o.done&&o.status!=='paid')?'disabled':''} ${o.status==='unpaid'&&!o.done?'title="Eerst als betaald markeren"':''} data-onchange="dn(${o.id},this.checked)" data-style="width:1.5em;height:22px"></td>
   <td data-label="Dag / tijd">${dayY(o.date)}<br>${esc(fs(o.slot))}</td>
   <td data-label="Naam" class="nm">${esc(o.name)}${o.biz?`<br><small>🏢 ${esc(o.biz.company)}</small>`:''}<br><small>#${o.nr}${o.source==='manual'?' &middot; handmatig':''}${o.source==='voorrang'?' &middot; voorrang':''}${o.source==='link'?' &middot; eenmalige link':''}</small>${o.email?'<br><small>'+esc(o.email)+'</small>':''}${gaveAt(o)?'<br><small>'+gaveAt(o)+'</small>':''}${o.packed_at&&!o.done?'<br><small>Ingepakt '+fmtT(o.packed_at)+'</small>':''}${wishes(o)?'<br><small><b>Opmerking:</b> '+esc(wishes(o))+'</small>':''}</td>
   <td data-label="Telefoon">${o.phone?`<a href="tel:${esc(o.phone)}">${esc(o.phone)}</a>`:'<small data-style="color:#999">-</small>'}</td>
   <td data-label="Bestelling">${o.items.map(i=>i.qty+'&times; '+esc(i.name)).join('<br>')}</td>
   <td data-label="Totaal">${eur(o.total)}${o.discount?`<br><small>staffelkorting ${eur(o.discount)}</small>`:''}${o.adjust?`<br><small>korting ${eur(o.adjust)}</small>`:''}</td>
   <td data-label="Betaling">${o.done&&o.status==='unpaid'?'Afgehaald (contant)':pay(o)}</td>
   <td class="act">${actBtns(o)}</td></tr>`;
    return o.status==='cancelled'?h.replace(/(<td data-label="(?:Dag \/ tijd|Naam|Telefoon|Bestelling|Totaal)"[^>]*>)([\s\S]*?)(<\/td>)/g,'$1<span class="sx">$2</span>$3'):h}; // geannuleerd: de gegevens doorgestreept
  const tbl=rs=>'<table class="ol"><thead><tr><th>Klaar</th><th>Dag / tijd</th><th>Naam</th><th>Tel.</th><th>Bestelling</th><th>Totaal</th><th>Betaling</th><th></th></tr></thead><tbody>'+rs.map(rowH).join('')+'</tbody></table>';
  const pages=Math.max(1,Math.ceil(rows.length/PS));
  if(HLJUMP&&HL){const i=rows.findIndex(o=>o.token===HL);if(i>=0){PG=Math.floor(i/PS)+1;HLJUMP=false}}
  if(PG>pages)PG=pages;if(PG<1)PG=1;
  const pager=pages>1?`<p class="pg"><button data-onclick="goPg(-1)" ${PG<=1?'disabled':''}>&lsaquo; Vorige</button> <span>Pagina <b>${PG}</b> van ${pages} &middot; ${(PG-1)*PS+1}-${Math.min(PG*PS,rows.length)} van ${rows.length}</span> <button data-onclick="goPg(1)" ${PG>=pages?'disabled':''}>Volgende &rsaquo;</button></p>`:'';
  $('list').innerHTML=pager+tbl(rows.slice((PG-1)*PS,PG*PS))+pager;
  // Nog te betalen: alle openstaande contante bestellingen van het huidige seizoen, ongeacht het dagfilter
  const owe=orders.filter(o=>vis(o)&&o.status==='unpaid'&&!o.done).sort(byWhen), oweT=owe.reduce((a,o)=>a+(o.due!=null?o.due:o.total),0);
  $('paysum').innerHTML=owe.length?`<span class="vol">&middot; ${owe.length} bestelling${owe.length===1?'':'en'} &middot; ${eur(oweT)}</span>`:'<span data-style="color:#176b2c">&middot; niets openstaand</span>';
  $('paylist').innerHTML=owe.length?tbl(owe):'<p data-style="margin:0;color:#555">Er staan geen bestellingen open om te betalen.</p>';
}
// Inklapbare blokken: stand wordt onthouden
['dtpay','dtord','dtocc'].forEach(id=>{const e=document.getElementById(id);if(!e)return;try{const v=localStorage.getItem('adm.'+id);if(v==='0')e.open=false;else if(v==='1')e.open=true}catch(x){}e.addEventListener('toggle',()=>{try{localStorage.setItem('adm.'+id,e.open?'1':'0')}catch(x){}})});
let useHL=true,qs=null,lastScan={c:'',t:0},scanBusy=false;
// Sorteren op datum en daarna op tijd (eerste tijd in het tijdblok, ook voor eigen tijden als 9:30 of 17.30)
const tk=t=>{const m=String(t).match(/(\d{1,2})[:.](\d{2})/);return m?+m[1]*60+ +m[2]:9999};
const byWhen=(a,b)=>a.date.localeCompare(b.date)||tk(a.slot)-tk(b.slot)||String(a.slot).localeCompare(String(b.slot))||a.id-b.id;
// Sortering van de bestellingenlijst; standaard op afhaaltijd (zoals voorheen), bij gelijke waarde altijd op afhaaltijd
const pdt=(o,br)=>o.status==='paid'&&o.paid_at?(br?'<br>':' ')+'<small class="pdt">'+new Date(o.paid_at*1000).toLocaleString('nl-NL',{dateStyle:'short',timeStyle:'short'})+'</small>':'';
const owes=o=>o.status==='unpaid'&&!o.done?1:0;
const sorter=k=>k==='new'?(a,b)=>b.id-a.id:k==='old'?(a,b)=>a.id-b.id:k==='name'?(a,b)=>String(a.name).localeCompare(String(b.name),'nl',{sensitivity:'base'})||byWhen(a,b):k==='amt'?(a,b)=>b.total-a.total||byWhen(a,b):k==='owe'?(a,b)=>owes(b)-owes(a)||byWhen(a,b):byWhen;
// Camera-scanner (qr-scanner, MIT; staat lokaal in dezelfde map). De gescande tekst gaat naar het zoekvak.
async function startScan(){
  $('scanerr').textContent='';
  try{
    const QrScanner=(await import(new URL('assets/js/qr-scanner.min.js',document.baseURI).href)).default;
    if(!qs)qs=new QrScanner($('qv'),r=>onScan(String(r.data||r)),{preferredCamera:'environment',highlightScanRegion:true,returnDetailedScanResult:true,maxScansPerSecond:8});
    $('scanbox').hidden=false;$('scanbtn').hidden=true;await qs.start();
    try{if(navigator.wakeLock)await navigator.wakeLock.request('screen')}catch(e){}
  }catch(e){
    $('scanbox').hidden=true;$('scanbtn').hidden=false;
    $('scanerr').textContent='Camera niet beschikbaar: '+((e&&e.message)||e)+'. Open de pagina via https en geef toestemming voor de camera.';
  }
}
function stopScan(){if(qs)qs.stop();$('scanbox').hidden=true;$('scanbtn').hidden=false}
// Zoals in /prep en /pickup: de camera blijft aan en scant door tot u hem stopt (hij start wel pas als u op de knop tikt), met geluid en trilling
function beep(kind){
  if(navigator.vibrate)navigator.vibrate(kind==='bad'?[200,100,200,100,200]:120);
  try{const a=new (window.AudioContext||window.webkitAudioContext)(),o=a.createOscillator(),g=a.createGain();
    o.connect(g);g.connect(a.destination);o.frequency.value=kind==='bad'?220:880;g.gain.value=.15;o.start();o.stop(a.currentTime+(kind==='bad'?.5:.12));}catch(e){}
}
async function onScan(text){
  if(UI.dlgOpen())return; // tijdens een vraag niet doorscannen
  const now=Date.now();
  if(text===lastScan.c&&now-lastScan.t<3000){lastScan.t=now;return}
  lastScan={c:text,t:now};
  if(scanBusy)return;scanBusy=true;
  try{
    $('code').value=text;useHL=false;
    const r=(await lookup())||[];
    if(r.length){beep();$('scanhint').textContent=r.length===1?'Gevonden: #'+r[0].nr+' '+r[0].name:r.length+' bestellingen gevonden'}
    else{beep('bad');$('scanhint').textContent='Geen bestelling gevonden'}
  }catch(e){beep('bad');$('scanhint').textContent='Er ging iets mis'}
  finally{scanBusy=false}
}
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&qs&&!$('scanbox').hidden){qs.start().catch(()=>{});try{navigator.wakeLock&&navigator.wakeLock.request('screen')}catch(e){}}});
const norm=t=>String(t||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
const ndig=t=>{let d=String(t||'').replace(/\D/g,'');if(d.startsWith('0031'))d='0'+d.slice(4);else if(d.startsWith('31')&&d.length>9)d='0'+d.slice(2);return d};
// Knoppen per bestelling: gelijk in de lijst en in de zoekresultaten
const cxTxt=o=>o.status==='cancelled'&&o.cancel_reason?`<br><small class="cxr"><b>Reden:</b> ${esc(o.cancel_reason)}</small>`:'';
const rfdTxt=o=>cxTxt(o)+(o.credit>0?`<br><b class="vol">Nog terug te geven ${eur(o.credit)}</b>`:'')+(o.refunded>0?`<br><small class="pdt">Terugbetaald ${eur(o.refunded)}</small>`:'');
const invBtn=o=>{
  if(!o.biz||o.status==='pending')return '';
  const st='display:inline-block;padding:6px 10px;border:1px solid #888;border-radius:4px;background:#eee;color:#000;text-decoration:none;font-size:14px;margin:2px;cursor:pointer';
  return (o.docs||[]).length?`<button data-onclick="invDocs(${o.id})">Facturen (${o.docs.length+(o.invno?1:0)})</button>`:`<a class="btn" href="api/invoice/${o.token}" target="_blank" data-style="${st}">Factuur${o.invno?' '+esc(o.invno):''}</a>`};
async function mailDoc(id,no){
  const j=await api('api/admin/order/'+id+'/maildoc','POST',{no});
  await UI.alert(j.ok?'De link naar '+no+' is gemaild naar '+j.to+'.':(j.err||'Mailen mislukt.'),{title:j.ok?'Verstuurd':'Mislukt'});return !!j.ok}
// Na het annuleren van een bestelling met factuur: de creditfactuur aan de klant mailen?
async function offerCredit(id,no){
  if(!no)return;
  const o=orders.find(x=>x.id===id);
  if(!o||!o.email){await UI.alert('Er is creditfactuur '+no+' gemaakt. Deze klant heeft geen e-mailadres. U vindt de creditfactuur onder "Facturen" bij de bestelling.',{title:'Creditfactuur gemaakt'});return}
  const c=await UI.dlg({title:'Creditfactuur mailen?',body:'<p>Voor de vervallen factuur is creditfactuur <b>'+esc(no)+'</b> gemaakt.</p><p>Wilt u de klant een e-mail met de link naar deze creditfactuur sturen (<b>'+esc(o.email)+'</b>)?</p>',buttons:[{t:'Ja, creditfactuur mailen',v:'yes',cls:'pri'},{t:'Nee, niet mailen',v:'no'}],noCancel:true});
  if(c&&c.v==='yes')await mailDoc(id,no);
}
async function invDocs(id){
  const o=orders.find(x=>x.id===id);if(!o)return;
  const row=(no,txt,sub,amt)=>`<a class="dlgl" href="api/invoice/${o.token}?no=${encodeURIComponent(no)}" target="_blank"><b>${esc(no)}</b> ${esc(txt)}<small>${esc(sub)}</small><span>${amt<0?'- '+eur(-amt):eur(amt)}</span></a>`;
  const d8=t=>t?fmtT(t).slice(0,10):'';
  let h='<p>Tik op een document om het te openen.</p>';
  const sp=o.invsup?JSON.parse(o.invsup):null;
  if(o.invno)h+=row(o.invno,o.status==='cancelled'?'Factuur (vervallen)':(sp?'Aanvullende factuur (actueel)':'Factuur (actueel)'),(sp&&sp.ref?'op '+sp.ref+' · ':'')+(o.invdate?d8(o.invdate):''),sp?sp.total:o.total);
  [...(o.docs||[])].reverse().forEach(d=>{h+=row(d.no,d.kind==='credit'?'Creditfactuur':(d.credited?'Eerdere factuur (vervangen)':(d.sup?'Aanvullende factuur (geldig)':'Factuur (geldig)')),(d.kind==='credit'&&d.ref?'op '+d.ref+' · ':'')+d8(d.ts),d.amount||0)});
  const bt=[];
  if(o.email){const cr=[...(o.docs||[])].reverse().find(d=>d.kind==='credit');
    if(cr)bt.push({t:'Creditfactuur '+cr.no+' mailen aan de klant',v:'m:'+cr.no});
    if(o.invno)bt.push({t:'Factuur '+o.invno+' mailen aan de klant',v:'m:'+o.invno})}
  bt.push({t:'Sluiten',v:'ok',cls:'pri'});
  const c=await UI.dlg({title:'Facturen bij bestelling #'+id,body:h,buttons:bt,noCancel:true});
  if(c&&c.v.startsWith('m:'))await mailDoc(id,c.v.slice(2));
}
const canRefund=o=>!!o.mol&&(o.status==='paid'||o.status==='cancelled');
const actBtns=o=>`<button data-onclick="startEdit(${o.id})">Wijzig</button>${invBtn(o)}${o.status==='cancelled'?`<button data-onclick="st(${o.id},'unpaid')">Herstel</button>`:
    (o.status!=='paid'?`<button data-onclick="st(${o.id},'paid')">Betaald</button>`:'')+(o.method==='mollie'&&o.status==='paid'?'':`<button data-onclick="st(${o.id},'cancelled')">Annuleer</button>`)+(o.status==='paid'||o.status==='unpaid'?`<button data-onclick="mailIt(${o.id})">Mail</button>`:'')+(o.credit>0?`<button class="wr" data-onclick="settleCr(${o.id})">Verrekenen</button>`:'')+(canRefund(o)?`<button class="adm" data-onclick="refund(${o.id})">Terugbetalen</button>`:'')}`;
function orderCard(o){
  const st=(o.status==='unpaid'?'<span class="vol">Nog te betalen</span>'+(o.paypick?' <small class="pdt">bij het afhalen</small>':''):o.status==='paid'?'Betaald'+pdt(o,false):{paid:'Betaald',pending:'Wacht op betaling',cancelled:'Geannuleerd'}[o.status]||o.status)+rfdTxt(o);
  const cx=o.status==='cancelled';
  return `<div class="${cx?'ocard canc':'ocard'}" data-style="border:2px solid ${cx?'#999':'#a8161b'};border-radius:8px;padding:10px;margin-top:8px${cx?';background:#f1f1f1':''}">${cx?'<div class="cbadge">GEANNULEERD</div>':''}<span class="sx"><b>#${o.nr} ${esc(o.name)}</b>${o.biz?` &middot; 🏢 ${esc(o.biz.company)}`:''}</span> ${o.phone?` &middot; <a href="tel:${esc(o.phone)}">${esc(o.phone)}</a>`:''}<br>
   <span class="sx">${dayY(o.date)} ${esc(fs(o.slot))}<br>${o.items.map(i=>i.qty+'&times; '+esc(i.name)).join('<br>')}</span><br>${wishes(o)?'<b>Opmerking:</b> '+esc(wishes(o))+'<br>':''}<span class="sx"><b>${eur(o.total)}</b></span> &middot; <b>${st}</b>${o.done?' &middot; <b>afgehaald</b>'+(o.done_at?' <small>('+fmtT(o.done_at)+')</small>':''):''}<br>
   ${!o.done&&o.status==='paid'?`<button class="pri" data-onclick="dn(${o.id},true)">Markeer als klaar</button> `:''}${o.done?`<button data-onclick="dn(${o.id},false)">↩ Afhalen ongedaan maken</button> `:''}${actBtns(o)}</div>`;
}
let ALLT=0;
async function zhistLoad(){ // zoeken in vorige seizoenen: die bestellingen worden pas opgehaald als het vinkje bij het zoekveld aan staat
  const have=new Set(orders.map(o=>o.id));
  if(Date.now()-ALLT<20000&&orders.some(o=>!inSeason(o)))return;
  const all=await api('api/admin/orders?hist=1').catch(()=>[]);ALLT=Date.now();
  if(Array.isArray(all))orders.push(...all.filter(o=>!have.has(o.id)))}
async function lookup(){
  const raw=$('code').value.trim()||(useHL?HL:''), el=$('scan');
  if(!raw){el.innerHTML='';return}
  const zh=$('zhist').checked;if(zh)await zhistLoad();
  if($('code').value.trim()!==raw&&(useHL?HL:'')!==raw)return; // er is intussen verder getypt
  const zk=raw.match(/\/zak\/?\?(?:[^#]*&)?code=([0-9a-f]{24})/i); // QR-code van een overzak-label: de zakcode hoort bij één bestelling
  const tok=zk||raw.match(/[0-9a-f]{24}/i); let res;
  if(tok){const t=(zk?zk[1]:tok[0]).toLowerCase(),fld=zk?'zakcode':'token',qp=zk?'zak':'token';res=orders.filter(o=>o[fld]===t);
    if(!res.length&&!HIST){const one=await api('api/admin/orders?'+qp+'='+t).catch(()=>[]); // een bon uit een vorig seizoen scannen kan altijd, ook zonder het vinkje
      if(Array.isArray(one)&&one.length){orders.push(...one);res=one;if($('code').value.trim()!==raw&&(useHL?HL:'')!==raw)return}}}
  else{
    const words=norm(raw).replace(/^[#aA](?=\d)/,'').split(/\s+/).filter(Boolean), dg=ndig(raw), num=/^[#aA]?\d+$/.test(raw)?raw.replace(/^[#aA]/,''):null;
    res=orders.filter(o=>(zh||vis(o))&&o.status!=='expired'&&((num&&String(o.nr)===num)||(dg.length>=3&&ndig(o.phone).includes(dg))||
      words.every(w=>norm(o.name+' '+(o.email||'')+' '+(o.biz?o.biz.company+' '+(o.biz.attn||''):'')).includes(w))));
  }
  res.sort(byWhen);
  el.innerHTML=!res.length?'<p class="vol">Geen bestelling gevonden</p>':res.slice(0,8).map(o=>(inSeason(o)?'':'<p class="vol" data-style="margin:8px 0 0"><b>Vorig seizoen</b> ('+esc(day(o.date)+' '+String(o.date).slice(0,4))+')</p>')+orderCard(o)).join('')+(res.length>8?`<p>… en ${res.length-8} meer, maak de zoekopdracht specifieker.</p>`:'');
  return res;
}
// CSV voor labels/pakbon: één regel per bestelling, de producten in één veld gescheiden door een nieuwe regel
// Inpakken: producten gaan per zakgroep in zakken met een maximum; een aantal zakken gaat in één overzak.
// Zakgroep/max per zak staan per product in de instellingen; zonder instelling geldt een standaard op basis van de naam.
const bagOf=p=>{
  if(p.bag!==undefined)return {bag:p.bag,cap:+p.bagcap||0};
  const n=String(p.name||'').toLowerCase();
  if(/oliebol|krentenbol|rozijnenbol|krenten/.test(n))return {bag:'bollen',cap:12};
  if(/appelbeignet/.test(n))return {bag:'appel',cap:5};
  if(/wafel/.test(n))return {bag:'wafel',cap:5};
  return {bag:'',cap:0};
};
function packOrder(o){
  const groups=new Map();
  o.items.forEach(i=>{
    const p=cfg.products.find(x=>x.id===i.id)||{id:i.id,name:i.name}, b0=bagOf(p), pbn=+((o.perbag||{})[i.id])||0;
    // wens van de klant (aantal per zakje) gaat voor: dit product krijgt eigen zakken van dat formaat (nooit meer dan het maximum per zak)
    const b=pbn>0?{bag:'',cap:b0.cap>0?Math.min(pbn,b0.cap):pbn}:b0, key=b.bag||('p_'+i.id);
    if(pbn>0){let g=groups.get(key);if(!g){g={cap:b.cap,w:b0.cap>0?Math.min(1,b.cap/b0.cap):1,items:[]};groups.set(key,g)}g.items.push({name:i.name,qty:i.qty});return} // w: een kleiner zakje telt als een deel van een normaal zakje in de overzak
    let g=groups.get(key);if(!g){g={cap:Infinity,w:1,items:[]};groups.set(key,g)}
    if(b.bag&&b.cap>0&&g.cap===Infinity)g.cap=b.cap;
    g.items.push({name:i.name,qty:i.qty});
  });
  const bags=[];
  groups.forEach(g=>{
    let cur=[],room=g.cap;
    g.items.forEach(it=>{
      let left=it.qty;
      while(left>0){
        if(room===0){bags.push({it:cur,w:g.w});cur=[];room=g.cap}
        const take=Math.min(left,room);cur.push({name:it.name,qty:take});left-=take;room-=take;
      }
    });
    if(cur.length)bags.push({it:cur,w:g.w});
  });
  const per=Math.max(1,+cfg.overbag||3), overs=[];
  // overzak: maximaal 'per' normale zakken; kleinere zakjes (klantwens) tellen naar verhouding mee
  let m=new Map(),load=0;
  const flush=()=>{if(m.size)overs.push([...m].map(([name,qty])=>({name,qty})));m=new Map();load=0};
  bags.forEach(b=>{
    if(load>0&&load+b.w>per+1e-9)flush();
    b.it.forEach(x=>m.set(x.name,(m.get(x.name)||0)+x.qty));load+=b.w;
  });
  flush();
  return overs;
}
async function exportCsv(){
  const d=$('csvday').value, sep=';';
  const rows=orders.filter(o=>vis(o)&&(!d||o.date===d)&&o.status==='paid'&&!o.done).sort(byWhen); // alleen betaalde bestellingen die nog niet zijn afgehaald
  if(!rows.length){await UI.alert('Geen bestellingen om te exporteren.');return}
  const q=v=>{v=String(v==null?'':v);return /[";,\n\r]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v};
  const head=['Bestelnummer','Naam','Telefoon','Dag','Tijdblok','Pakbon','Betaling','Totaal','QR','Overzak','Opmerking'];
  // één regel per overzak; 'Overzak' = nummer/totaal (leeg als de bestelling in één overzak past)
  const lines=rows.flatMap(o=>{const ov=packOrder(o);return ov.map((it,k)=>[o.nr,o.biz&&o.biz.company?o.biz.company:o.name,o.phone,day(o.date),fs(o.slot).replace(/\s*uur\s*$/i,''),it.map(i=>i.qty+' x '+i.name).join('\n'),
    o.status==='paid'?'Betaald':'Nog te betalen',eur(o.status==='paid'?o.total:(o.due!=null?o.due:o.total)),cfg.base+'/zak?code='+o.zakcode+'&nr='+(k+1)+'&van='+ov.length,ov.length>1?(k+1)+'/'+ov.length:'',wishes(o)])});
  const csv='\ufeff'+[head,...lines].map(r=>r.map(q).join(sep)).join('\r\n')+'\r\n';
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
  a.download='bestellingen-'+(d||'alle')+'.csv';
  document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),2000);
}
async function mailIt(id){
  const o=orders.find(x=>x.id===id), e=await UI.prompt('Bevestiging mailen naar:',{value:o.email||'',type:'email',ok:'Versturen',title:'Bevestiging mailen'});
  if(!e)return;
  const j=await api('api/admin/order/'+id+'/resend','POST',{email:e.trim()});
  await UI.alert(j.ok?'E-mail verstuurd':(j.err||'Mislukt'),{title:j.ok?'Verstuurd':'Mislukt'});if(j.ok){o.email=e.trim();render();lookup()}
}
const fmtT=t=>{const d=new Date(t*1000),p=n=>String(n).padStart(2,'0');return p(d.getDate())+'-'+p(d.getMonth()+1)+'-'+d.getFullYear()+' '+p(d.getHours())+':'+p(d.getMinutes())};
const wishes=o=>[o.note?o.note:'',...o.items.filter(i=>o.perbag&&o.perbag[i.id]).map(i=>i.name+': '+o.perbag[i.id]+' per zakje')].filter(Boolean).join(' | ');
const gaveAt=o=>o.done&&o.done_at?'Meegegeven '+fmtT(o.done_at):'';
const dn=async(id,v)=>{
  const j=await api('api/admin/order/'+id,'PATCH',{done:v?1:0});
  if(j.err){await UI.alert(j.err);render();lookup();return}
  const o=orders.find(x=>x.id===id);if(o){o.done=v?1:0;o.done_at=v?Math.floor(Date.now()/1000):0}render();lookup()};
/* Eigen keuzevenster (in plaats van prompt/confirm met nummers): {title, body (html), input (placeholder of leeg), buttons:[{t,v,cls}]} geeft {v,text} of null bij annuleren */
const dlg=o=>UI.dlg(o);
async function settleCr(id){
  const o=orders.find(x=>x.id===id);if(!o)return;
  const c=await dlg({title:'Tegoed verrekenen',body:'<p>Bestelling #'+id+' ('+esc(o.name)+'): de klant krijgt nog <b>'+eur(o.credit)+'</b> terug.</p>',buttons:[{t:eur(o.credit)+' contant teruggegeven',v:'cash',cls:'pri'},{t:'Terugbetalen via Mollie (alleen beheerder)',v:'mollie'}]});
  if(!c)return;
  const j=await api('api/admin/order/'+id+'/settle','POST',{how:c.v});
  if(j.err){await UI.alert(j.err);return}
  load()
}
async function refund(id){
  const o=orders.find(x=>x.id===id);if(!o)return;
  const k=await dlg({title:'Bestelling #'+id+' terugbetalen',body:'<p><b>'+esc(o.name)+'</b>: de bestelling wordt volledig terugbetaald en geannuleerd.</p><p>Hoe krijgt de klant het geld terug?</p>',buttons:[{t:'Via Mollie terugbetalen',v:'mollie',cls:'pri'},{t:'Contant teruggegeven aan de klant',v:'cash'}]});
  if(!k)return;
  if(k.v==='cash'){
    if(o.status!=='paid'){await UI.alert('Alleen een betaalde bestelling kan zo worden geannuleerd.');return}
    const bedrag=eur(o.paid_amt!=null?o.paid_amt:o.total);
    const c=await dlg({title:'Contant teruggegeven',body:'<p>De bestelling wordt geannuleerd en er wordt vastgelegd dat <b>'+esc(o.name)+'</b> '+bedrag+' contant terug heeft gekregen.</p>'+(o.email?'<p>De klant krijgt hierover een e-mail.</p>':'')+'<p>Dit kan niet ongedaan worden gemaakt.</p>',input:'Reden van annulering (niet verplicht)',buttons:[{t:'Vastleggen en annuleren',v:'go',cls:'pri'}]});
    if(!c)return;
    const j=await api('api/admin/order/'+id+'/refund','POST',{how:'cash',reason:c.text});
    if(j.err){await UI.alert(j.err);return}
    await UI.alert('Vastgelegd: contant teruggegeven. De bestelling is geannuleerd.',{title:'Vastgelegd'});await offerCredit(id,j.credit);load();return
  }
  const i=await api('api/admin/order/'+id+'/refund');
  if(i.err){await UI.alert(i.err);return}
  if(i.max<1){await UI.alert(i.refunded>0?'Deze betaling is al volledig terugbetaald ('+eur(i.refunded)+').':'Voor deze betaling kan niets worden terugbetaald (Mollie-status: '+i.status+').');return}
  const c=await dlg({title:'Terugbetalen via Mollie',body:'<p>Er wordt <b>'+eur(i.max)+'</b> teruggestort aan <b>'+esc(o.name)+'</b> en de bestelling wordt geannuleerd.</p>'+(o.email?'<p>De klant krijgt hierover een e-mail.</p>':'')+'<p>Dit kan niet ongedaan worden gemaakt.</p>',input:'Reden (niet verplicht)',buttons:[{t:eur(i.max)+' terugbetalen',v:'go',cls:'pri'}]});
  if(!c)return;
  const j=await api('api/admin/order/'+id+'/refund','POST',{reason:c.text});
  if(j.err){await UI.alert(j.err);return}
  await UI.alert('Terugbetaling van '+eur(i.max)+' is aangevraagd bij Mollie'+(j.status?' (status: '+j.status+')':'')+'. De bestelling is geannuleerd.',{title:'Terugbetaling aangevraagd'});await offerCredit(id,j.credit);load()
}
const st=async(id,s)=>{
  const o=orders.find(x=>x.id===id), t={cancelled:'annuleren',paid:'als betaald markeren',unpaid:'herstellen'}[s]||s;
  const warn=s==='cancelled'&&o.method==='mollie'&&o.status==='paid'?'<p><b>Let op:</b> de online betaling wordt niet automatisch terugbetaald. Gebruik daarna de knop \'Terugbetalen\' bij de bestelling.</p>':'';
  const c=await dlg({title:'Bestelling #'+id+' '+t+'?',body:'<p>'+esc(o.name)+', '+eur(o.total)+'</p>'+warn,input:s==='cancelled'?'Reden van annulering (niet verplicht)':'',buttons:[{t:{cancelled:'Ja, annuleren',paid:'Ja, als betaald markeren',unpaid:'Ja, herstellen'}[s]||'Ja, doorgaan',v:'go',cls:'pri'}]});
  if(!c)return;
  const j=await api('api/admin/order/'+id,'PATCH',s==='cancelled'?{status:s,reason:c.text}:{status:s});await offerCredit(id,j&&j.credit);load()};

/* ---------- facturenoverzicht ---------- */
let INV=[];
async function invLoad(){
  const l=$('invlist');l.textContent='Laden...';
  try{const r=await api('api/admin/invoices');if(!Array.isArray(r))throw new Error(r&&r.err||'Laden mislukt');INV=r;invRender()}catch(e){l.textContent=e.message}
}
function invRender(){
  const words=norm($('invq').value).split(/\s+/).filter(Boolean),l=$('invlist');
  const rows=INV.filter(d=>{const t=norm(d.no+' '+d.company+' '+d.name+' #'+d.order);return words.every(w=>t.includes(w))});
  if(!rows.length){l.innerHTML='<p class="vol">'+(INV.length?'Geen facturen gevonden.':'Er zijn nog geen facturen.')+'</p>';return}
  const g={};rows.forEach(d=>{const k=(d.company||d.name).trim().toLowerCase();(g[k]=g[k]||{n:d.company||d.name,r:[]}).r.push(d)});
  const cut=rows.length>300;let n=0,h='';
  Object.values(g).sort((a,b)=>a.n.localeCompare(b.n,'nl')).forEach(c=>{
    if(n>=300)return;
    const net=INV.filter(d=>(d.company||d.name).trim().toLowerCase()===(c.r[0].company||c.r[0].name).trim().toLowerCase()).reduce((s,d)=>s+d.amount,0);
    h+=`<h4 data-style="margin:14px 0 4px">${esc(c.n)} <small data-style="font-weight:400">· ${c.r.length} document${c.r.length>1?'en':''} · netto gefactureerd ${eur(net)}</small></h4>`;
    c.r.forEach(d=>{n++;if(n>300)return;
      const soort=d.kind==='credit'?'Creditfactuur':(d.live?(d.status==='cancelled'?'Factuur (vervallen)':(d.sup?'Aanvullende factuur':'Factuur')):(d.credited?'Factuur (vervangen of gecrediteerd)':(d.sup?'Aanvullende factuur':'Factuur')));
      h+=`<div data-style="display:flex;flex-wrap:wrap;gap:4px 12px;align-items:center;padding:6px 0;border-bottom:1px solid #eee"><a class="btn" href="api/invoice/${d.token}?no=${encodeURIComponent(d.no)}" target="_blank" data-style="display:inline-block;padding:6px 10px;border:1px solid #888;border-radius:4px;background:#eee;color:#000;text-decoration:none;font-size:14px"><b>${esc(d.no)}</b></a><span>${esc(soort)}${d.ref?' op '+esc(d.ref):''}</span><span>${d.ts?fmtT(d.ts).slice(0,10):''}</span><span>bestelling #${d.order}</span><b data-style="margin-left:auto">${d.amount<0?'- '+eur(-d.amount):eur(d.amount)}</b></div>`});
  });
  l.innerHTML=h+(cut?'<p class="vol">Er zijn meer dan 300 resultaten: maak de zoekopdracht specifieker.</p>':'');
}
/* ---------- instellingen ---------- */
function buildCaps(){
  $('capt').innerHTML='<table><tr><th></th>'+cfg.dates.map(d=>`<th>${day(d)}</th>`).join('')+'</tr>'+
   cfg.slots.map(t=>`<tr><th>${esc(fs(t))}</th>`+cfg.dates.map(d=>`<td><input name="cap" type="number" min="0" data-style="width:4.3em" data-d="${d}" data-t="${esc(t)}" placeholder="${cfg.cap}" value="${(v=>v==null?'':v)(((cfg.caps||{})[d]||{})[t])}"></td>`).join('')+'</tr>').join('')+'</table>';
}

const dl=d=>(d||[]).map(x=>x.qty+'='+(x.price/100).toFixed(2)).join(' ');
// Een limiet per tijdblok geldt voor de hele groep: wijzigen bij één product past alle producten in dezelfde groep aan
const grpOf=r=>r.cells[2].firstChild.value.trim().toLowerCase(), prodRows=()=>[...$('pt').rows].slice(1);
function syncLim(el,c){c=c||6;const r=el.closest('tr'),g=grpOf(r);if(!g)return;prodRows().forEach(x=>{if(x!==r&&grpOf(x)===g)x.cells[c].firstChild.value=el.value})}
function adoptLim(el){ // groep ingevuld: staffel, maximum per tijdblok en totale voorraad gelden voor de hele groep; neem ze over van de groep (of zet die van dit product bij de groep)
  const r=el.closest('tr'),g=el.value.trim().toLowerCase();if(!g)return;
  [3,6,8].forEach(c=>{const others=prodRows().filter(x=>x!==r&&grpOf(x)===g),m=others.find(x=>x.cells[c].firstChild.value);
    if(m)r.cells[c].firstChild.value=m.cells[c].firstChild.value;else if(r.cells[c].firstChild.value)others.forEach(x=>x.cells[c].firstChild.value=r.cells[c].firstChild.value)})}
function groupDeals(p){ // staffels van een groep gelden voor alle producten in de groep (zoals de prijsberekening): samenvoegen, eerste per aantal wint
  const g=p.group||p.id,seen={},out=[];(cfg.products||[]).filter(x=>(x.group||x.id)===g).forEach(x=>(x.deals||[]).forEach(q=>{if(!seen[q.qty]){seen[q.qty]=1;out.push(q)}}));return out}
const prSum=()=>{const n=prodRows().length;$('prsum').textContent='('+n+(n===1?' product':' producten')+')'};
new MutationObserver(prSum).observe($('pt'),{childList:true,subtree:true}); // aantal in de kop van het uitklapmenu, ook na toevoegen of verwijderen
function addP(p){const id=p?p.id:'n'+Date.now(), r=$('pt').insertRow();r.dataset.id=id;
  r.innerHTML=`<td><input name="p-naam" value="${p?esc(p.name):''}" size="22" placeholder="Naam"></td><td>€ <input name="p-prijs" value="${p?(p.price/100).toFixed(2):''}" size="5"></td>
   <td><input name="p-groep" value="${p?esc(p.group||''):''}" size="9" placeholder="optioneel" data-onchange="adoptLim(this)"></td><td><input name="p-staffel" value="${p?dl(groupDeals(p)):''}" size="22" placeholder="12=12.50 6=7.00" data-oninput="syncLim(this,3)"></td>
   <td><input name="p-zak" value="${p?esc(bagOf(p).bag):''}" size="9" placeholder="geen"></td><td><input name="p-zakmax" type="number" min="0" value="${p?(bagOf(p).cap||''):''}" data-style="width:4.7em" placeholder="onbeperkt"></td><td><input name="p-slotmax" type="number" min="0" value="${p&&p.slotmax?p.slotmax:''}" data-style="width:5.3em" placeholder="onbeperkt" data-oninput="syncLim(this,6)"></td>
   <td><input name="p-voorraad" type="number" min="0" value="${p&&p.stock?p.stock:''}" data-style="width:5.3em" placeholder="onbeperkt"></td><td><input name="p-groepvoorraad" type="number" min="0" value="${p&&p.gstock?p.gstock:''}" data-style="width:5.3em" placeholder="onbeperkt" data-oninput="syncLim(this,8)"></td>
   <td>${p?soldTxt(p):''}</td>
   <td><button data-onclick="rmRow(this)">✕</button></td>`;
  ['Product','Prijs per stuk','Groep (telt samen)','Staffel: aantal=prijs (hele groep)','Zakgroep','Max. per zak','Max. per tijdblok (hele groep)','Voorraad totaal (dit product)','Voorraad totaal (hele groep)','Verkocht',''].forEach((t,i)=>{if(r.cells[i])r.cells[i].dataset.label=t})}
async function wkLoad(){
  if(!ME||ME.role!=='admin')return;
  const j=await api('api/admin/walkin');if(!j||j.err)return;
  $('wkn').textContent=j.today;$('wkact').textContent=j.active;$('wknext').textContent='K'+j.next;$('wk1').disabled=!j.today;$('wk2').disabled=!j.all;
  $('wksum').textContent='('+j.today+' vandaag)';cfg.wkAll=j.all;wkStats();wkpLoad();wksLoad()}
let WKS=null;
const cents=c=>(c/100).toFixed(2).replace('.',',');
function wkpRow(p){return `<div class="wkpr" data-id="${esc(p.id||'')}" data-style="display:flex;gap:6px;align-items:center;margin-bottom:4px"><input class="wkpn" maxlength="40" placeholder="Naam" value="${esc(p.name||'')}" data-style="flex:1;max-width:260px"> € <input class="wkpp" size="6" inputmode="decimal" placeholder="1,50" value="${p.price==null?'':cents(p.price)}" data-style="width:4.7em"> <input class="wkpd" size="18" placeholder="Staffel: 6=7,00 12=12,50" value="${esc(dl(p.deals))}" aria-label="Staffel"> <input class="wkpb" size="3" inputmode="numeric" placeholder="Zak" title="Aantal per zak: geeft een snelknop +n op /kraam" aria-label="Aantal per zak" value="${p.bagcap>1?p.bagcap:''}" data-style="width:48px"> <button type="button" data-onclick="wkpDel(this)" aria-label="Verwijderen" data-style="padding:4px 9px">✕</button></div>`}
async function wkpLoad(){const j=await api('api/admin/walkin/products');if(!j||j.err)return;$('wkpl').innerHTML=j.products.length?j.products.map(wkpRow).join(''):'<small>Nog geen producten aan de kraam.</small>'}
async function wksLoad(){const j=await api('api/admin/walkin/stock');if(!j||j.err)return;$('wksl').innerHTML=j.products.map(p=>`<div class="wksr" data-id="${esc(p.id)}" data-style="display:flex;gap:6px;align-items:center;margin-bottom:4px"><span data-style="flex:1">${esc(p.name)}</span><input class="wksv" type="number" min="0" max="99999" inputmode="numeric" placeholder="geen" value="${p.left==null?'':p.left}" data-style="width:6em"></div>`).join('')}
async function wksSave(){const st={};document.querySelectorAll('#wksl .wksr').forEach(r=>{const v=r.querySelector('.wksv').value.trim();if(v!=='')st[r.dataset.id]=parseInt(v,10)});
  const j=await api('api/admin/walkin/stock','PUT',{stock:st});if(!j||j.err)return UI.alert(j&&j.err||'Opslaan mislukt');$('wksm').textContent='Opgeslagen ✔';wksLoad()}
function wkpAdd(){const l=$('wkpl');if(!l.querySelector('.wkpr'))l.innerHTML='';l.insertAdjacentHTML('beforeend',wkpRow({}));l.querySelector('.wkpr:last-child .wkpn').focus()}
function wkpDel(b){b.closest('.wkpr').remove();$('wkpm').textContent='Nog niet opgeslagen'}
async function kxSave(){const j=await api('api/admin/walkin/aantallen','PUT',{kraamExtra:$('kxq').value});if(j&&j.ok){cfg.kraamExtra=j.kraamExtra;$('kxq').value=j.kraamExtra.join(', ');$('kxm').textContent='Opgeslagen. Ververs /kraam op de tablet.'}else $('kxm').textContent=(j&&j.err)||'Opslaan mislukt.'}
async function wkpSave(){
  const rows=[...document.querySelectorAll('#wkpl .wkpr')],out=[];
  for(const r of rows){const n=r.querySelector('.wkpn').value.trim(),v=r.querySelector('.wkpp').value.trim().replace(',','.');
    if(!n&&!v)continue;const p=Math.round(parseFloat(v)*100);
    if(!n)return UI.alert('Vul bij elk product een naam in.');if(!v||isNaN(p)||p<0)return UI.alert('Ongeldige prijs bij "'+n+'". Gebruik bijvoorbeeld 1,50.');
    const dd=r.querySelector('.wkpd').value.trim(),deals=[];
    if(dd)for(const t of dd.split(/[\s;]+/).filter(Boolean)){const x=t.split('='),q=parseInt(x[0],10),pr=Math.round(parseFloat((x[1]||'').replace(',','.'))*100);
      if(x.length!==2||!(q>1)||isNaN(pr)||pr<0)return UI.alert('Ongeldige staffel bij "'+n+'". Gebruik bijvoorbeeld 6=7,00 12=12,50 (aantal=prijs voor dat aantal).');deals.push({qty:q,price:pr})}
    const bc=r.querySelector('.wkpb').value.trim(),bagcap=bc===''?0:parseInt(bc,10);if(isNaN(bagcap)||bagcap<0||bagcap>999)return UI.alert('Ongeldig aantal per zak bij "'+n+'".');
    out.push({id:r.dataset.id,name:n,price:p,deals,bagcap})}
  const j=await api('api/admin/walkin/products','PUT',{products:out});if(!j||j.err)return UI.alert(j&&j.err||'Opslaan mislukt');
  $('wkpl').innerHTML=j.products.length?j.products.map(wkpRow).join(''):'<small>Nog geen producten aan de kraam.</small>';$('wkpm').textContent='Opgeslagen ✔';wksLoad()}
async function wkStats(){
  const dsel=$('wkday'),dv=dsel.value;const j=await api('api/admin/walkin/stats'+(dv?'?day='+encodeURIComponent(dv):''));if(!j||j.err)return;WKS=j;$('wkt').checked=j.track;
  dsel.innerHTML='<option value="">Alle dagen samen</option>'+j.days.map(d=>`<option value="${esc(d.day)}">${esc(dayY(d.day))}</option>`).join('');dsel.value=j.days.some(d=>d.day===dv)?dv:'';
  const pl=a=>a.map(p=>`${p.qty}× ${esc(p.name)}`).join(', ');
  $('wkst').innerHTML=j.days.length?`<table class="tbl" data-style="border-collapse:collapse;width:100%"><tr><th data-style="text-align:left">Dag</th><th data-style="text-align:right">Bestellingen</th><th data-style="text-align:right">Bedrag</th><th data-style="text-align:left;padding-left:12px">Verkocht</th></tr>`+
    j.days.map(d=>`<tr><td>${esc(dayY(d.day))}</td><td data-style="text-align:right">${d.orders}</td><td data-style="text-align:right">${eur(d.total)}</td><td data-style="padding-left:12px">${pl(d.products)}</td></tr>`).join('')+
    `<tr data-style="font-weight:700;border-top:2px solid #999"><td>Totaal</td><td data-style="text-align:right">${j.sum.orders}</td><td data-style="text-align:right">${eur(j.sum.total)}</td><td data-style="padding-left:12px">${pl(j.sum.products)}</td></tr></table>`:'<small>Nog geen kraamverkoop vastgelegd.</small>';
  $('wkcsv').disabled=!j.days.length;$('wkcsvh').disabled=!j.hours.length;$('wkx').disabled=!j.days.length;
  const mi=Math.max(1,...j.hours.map(h=>Math.max(h.in,h.out))),top=Math.max(0,...j.hours.map(h=>h.in)),hh=h=>String(h).padStart(2,'0')+':00 - '+String((h+1)%24).padStart(2,'0')+':00';
  $('wkhr').innerHTML=j.hours.length?`<table data-style="border-collapse:collapse;width:100%"><tr><th data-style="text-align:left">Uur</th><th data-style="text-align:left;width:34%">Ingevoerd</th><th data-style="text-align:left;width:26%">Meegegeven</th><th data-style="text-align:right">Gem. tijd</th></tr>`+
    j.hours.map(h=>`<tr data-style="border-top:1px solid #e3e3e3${h.in===top&&top?';font-weight:700':''}"><td>${hh(h.h)}</td><td><span data-style="display:inline-block;vertical-align:middle;height:12px;border-radius:3px;background:#1f5f8b;width:${Math.round(h.in/mi*60)}%"></span> ${h.in} <small data-style="color:#666">(${h.pcs} stuks)</small></td><td><span data-style="display:inline-block;vertical-align:middle;height:12px;border-radius:3px;background:#2a8a3a;width:${Math.round(h.out/mi*60)}%"></span> ${h.out}</td><td data-style="text-align:right">${h.wait==null?'-':String(h.wait).replace('.',',')+' min'}</td></tr>`).join('')+`</table>`:'<small>Nog geen tijden vastgelegd.</small>'}
async function wkTrack(){const on=$('wkt').checked;const j=await api('api/admin/walkin/track','POST',{on:on});if(j&&j.err)UI.alert(j.err);await wkStats()}
async function wkStatReset(){
  if(!await UI.confirm('De hele kraamstatistiek wissen?\n\nDit kan niet ongedaan worden gemaakt. Handig om testbestellingen weg te halen voor het seizoen begint.',{ok:'Ja, wissen',title:'Statistiek wissen'}))return;
  const j=await api('api/admin/walkin/stats-reset','POST',{});if(j.err)return UI.alert(j.err);
  $('wksm').textContent='Statistiek gewist ✔';await wkStats()}
function wkCsvH(){
  if(!WKS||!WKS.hours.length)return;
  const q=v=>{v=String(v==null?'':v);return /[";\n\r]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v};
  const lines=WKS.hours.map(h=>[WKS.day||'alle dagen',String(h.h).padStart(2,'0')+':00',h.in,h.pcs,h.out,h.wait==null?'':String(h.wait).replace('.',',')]);
  const csv='\ufeff'+[['Dag','Uur','Bestellingen ingevoerd','Stuks ingevoerd','Bestellingen meegegeven','Gem. minuten tot meegegeven'],...lines].map(r=>r.map(q).join(';')).join('\r\n')+'\r\n';
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));a.download='kraamverkoop-per-uur.csv';
  document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),2000)}
function wkCsv(){
  if(!WKS||!WKS.days.length)return;
  const q=v=>{v=String(v==null?'':v);return /[";\n\r]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v};
  const lines=WKS.days.flatMap(d=>d.products.map(p=>[d.day,d.orders,(d.total/100).toFixed(2).replace('.',','),p.name,p.qty]));
  const csv='\ufeff'+[['Datum','Bestellingen die dag','Bedrag die dag (prijslijst)','Product','Aantal'],...lines].map(r=>r.map(q).join(';')).join('\r\n')+'\r\n';
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));a.download='kraamverkoop.csv';
  document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),2000)}
async function wkReset(scope){
  const all=scope==='all';
  if(!await UI.confirm((all?'ALLE kraambestellingen wissen (ook van eerdere dagen)?':'De kraambestellingen van vandaag wissen?')+'\n\nDe nummering begint daarna weer bij K1. Ze verdwijnen ook van het kijkscherm en het klantscherm. Dit kan niet ongedaan gemaakt worden. Online bestellingen blijven staan.',{ok:'Ja, wissen',title:'Kraambestellingen wissen'}))return;
  const j=await api('api/admin/walkin/reset','POST',{scope:scope});if(j.err)return UI.alert(j.err);
  $('wkm').textContent=j.deleted+' kraambestellingen gewist ✔';await wkLoad()}
function seasTxt(){stopTxt();const t=cfg.seasonStart;const op=orders.filter(o=>inSeason(o)&&(o.status==='unpaid'||o.status==='pending')).length,pd=orders.filter(o=>inSeason(o)&&o.status==='paid'&&!o.done).length;$('seasopen').textContent=op;$('seaspaid').textContent=pd;$('seasd').textContent=t?new Date(t*1000).toLocaleString('nl-NL',{dateStyle:'short',timeStyle:'short'}):'het begin (alle bestellingen)'}
function stopTxt(){const s=!!cfg.seasonStopped;$('stopst').innerHTML=s?'<b data-style="color:#c0392b">— nu gestopt</b>':'<span data-style="color:#176b2c">— formulier is open</span>';$('stopbtn').textContent=s?'Seizoen weer openen':'Seizoen stoppen'}
async function stopSeason(){const s=!cfg.seasonStopped;
  if(!await UI.confirm(s?'Seizoen stoppen?\n\nHet bestelformulier toont dat het seizoen afgelopen is en stuurt klanten na 20 seconden door naar uw website. Bestellen via het formulier is niet meer mogelijk.':'Seizoen weer openen?\n\nHet bestelformulier werkt dan weer.',{ok:s?'Seizoen stoppen':'Seizoen weer openen'}))return;
  const j=await api('api/admin/season/stop','POST',{stopped:s});if(j.err)return UI.alert(j.err);cfg.seasonStopped=j.stopped;stopTxt()}
async function newSeason(){
  if($('seasin').value.trim()!=='NIEUW SEIZOEN')return;
  if(!await UI.confirm('LAATSTE WAARSCHUWING\n\nAlle openstaande bestellingen worden geannuleerd en de voorraadtelling begint opnieuw. Dit kan niet ongedaan gemaakt worden.',{ok:'Nieuw seizoen starten'}))return;
  const j=await api('api/admin/season/new','POST',{confirm:$('seasin').value.trim()});if(j.err){$('seasm').textContent=j.err;return}
  cfg.seasonStart=j.seasonStart;$('seasin').value='';$('seasgo').disabled=true;$('seasm').textContent='Nieuw seizoen gestart ✔ ('+j.cancelled+' openstaande bestellingen geannuleerd, '+j.links+' links verwijderd)';await load()}
function soldTxt(p){const s=cfg.sold||{p:{},g:{}},g=p.group||p.id,a=(s.p||{})[p.id]||0,b=(s.g||{})[g]||0;
  const bad=(p.stock>0&&a>=p.stock)||(p.gstock>0&&b>=p.gstock);return `<small data-style="${bad?'color:#c0392b;font-weight:700':''}">${a} stuks${g!==p.id||p.gstock>0?' (groep '+b+')':''}${bad?' · op':''}</small>`}
async function openSettings(){
  if(!await UI.confirm('Instellingen en prijzen openen?\n\nWijzigingen gelden direct voor nieuwe bestellingen.',{ok:'Openen'}))return;
  if(ME&&ME.role==='admin')loadUsers();
  notifyLoad();
  $('setbox').hidden=false;$('setbtn').hidden=true;$('setmsg').textContent='';$('setbox').scrollIntoView({behavior:'smooth'});
}
async function notifyLoad(){const j=await api('api/admin/settings/notify');$('nmail').value=(j&&j.email)||'';$('nmsg').textContent=''}
const mailOk=e=>/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e);
async function notifyTest(){ // adres bewaren en een proefmelding sturen
  const nm=$('nmail').value.trim();
  if(!nm){await UI.alert('Vul eerst uw e-mailadres in.');return}
  if(!mailOk(nm)){await UI.alert('Dat e-mailadres klopt niet.');return}
  $('nmsg').textContent='Bezig...';
  let j=await api('api/admin/settings/notify','PUT',{email:nm});
  if(j&&j.err){$('nmsg').textContent=j.err;return}
  j=await api('api/admin/settings/notify/test','POST',{});
  $('nmsg').textContent=j&&j.ok?'Testmelding verstuurd naar '+j.to+'. Kijk ook in uw map met ongewenste mail.':((j&&j.err)||'Mislukt.');
}
function closeSettings(){$('setbox').hidden=true;$('setbtn').hidden=false}
async function save(){
  if(!await UI.confirm('Instellingen opslaan?\n\nPrijzen, staffels, tijdblokken, maxima en sluitingstijd gelden direct voor nieuwe bestellingen.',{ok:'Opslaan'}))return;
  const num=v=>Math.round(parseFloat(String(v).replace(',','.'))*100);
  const products=[...$('pt').rows].slice(1).map(r=>({id:r.dataset.id,name:r.cells[0].firstChild.value.trim(),price:num(r.cells[1].lastChild.value),
   group:r.cells[2].firstChild.value.trim().toLowerCase(),bag:r.cells[4].firstChild.value.trim().toLowerCase(),bagcap:parseInt(r.cells[5].firstChild.value,10)||0,slotmax:parseInt(r.cells[6].firstChild.value,10)||0,stock:parseInt(r.cells[7].firstChild.value,10)||0,gstock:parseInt(r.cells[8].firstChild.value,10)||0,
   deals:r.cells[3].firstChild.value.split(/[\s;]+/).map(x=>x.split('=')).filter(x=>x.length===2).map(x=>({qty:+x[0],price:num(x[1])})).filter(d=>d.qty>1&&d.price>=0)})).filter(p=>p.name&&p.price>=0);
  const gl={};products.forEach(p=>{const g=p.group||p.id;if(p.slotmax>0&&!(g in gl))gl[g]=p.slotmax});
  products.forEach(p=>{p.slotmax=gl[p.group||p.id]||0}); // één limiet per groep, voor alle producten in die groep
  const gdl={};products.forEach(p=>{const g=p.group||p.id;if(p.deals.length&&!(g in gdl))gdl[g]=p.deals});products.forEach(p=>{p.deals=gdl[p.group||p.id]||[]}); // één staffel per groep
  const gs={};products.forEach(p=>{const g=p.group||p.id;if(p.gstock>0&&!(g in gs))gs[g]=p.gstock});products.forEach(p=>{p.gstock=gs[p.group||p.id]||0}); // idem voor de totale voorraad van de groep
  const l=t=>t.split('\n').map(x=>x.trim()).filter(Boolean);
  const dts=[];for(const x of l($('dates').value)){const i=isoD(x);if(!i){$('grpdag').open=true;await UI.alert('Ongeldige afhaaldag: "'+x+'". Gebruik dag-maand-jaar, bijv. 30-12-2026.');return}if(!dts.includes(i))dts.push(i)}
  const dlv=fixDL();if(!dlv){$('grpdag').open=true;await UI.alert('Ongeldige sluitingstijd. Gebruik bijv. 29-12-2026 16:00.');return}
  const sv=slotCheck();if(sv.errs.length){$('grpdag').open=true;await UI.alert('Controleer de tijdblokken:\n'+sv.errs.join('\n'));return}
  const sls=sv.slots;
  const nm=$('nmail').value.trim();if(nm&&!mailOk(nm)){$('grpmeld').open=true;await UI.alert('Het e-mailadres voor meldingen klopt niet. Controleer het, of laat het leeg om geen meldingen te krijgen.');return}
  if(!dts.length||!sls.length){$('grpdag').open=true;await UI.alert('Vul minstens één afhaaldag en één tijdblok in.');return}
  const caps={};
  document.querySelectorAll('#capt input').forEach(i=>{if(i.value.trim()!==''&&+i.value!==+$('cap').value)(caps[i.dataset.d]=caps[i.dataset.d]||{})[i.dataset.t]=Math.max(0,parseInt(i.value,10)||0)});
  await api('api/admin/settings','PUT',{cap:+$('cap').value,overbag:Math.max(1,parseInt($('ob').value,10)||3),kijkVooruit:Math.max(0,Math.min(600,parseInt($('kjv').value,10)||0)),wijzigKraamUren:Math.max(0,Math.min(720,parseInt($('wku').value,10)||0)),wachtAltijd:$('wal').checked,snelMax:Math.max(1,Math.min(50,parseInt($('snm').value,10)||5)),snelAan:$('sna').checked,kraamExtra:$('kxq').value,wachtbon:$('wbon').checked,wachtbonPrinter:$('wbp').value.trim(),afhaalnrVooraf:$('avv').checked,sugarPer:Math.max(0,parseInt($('sgp').value,10)||0),sugarGroup:$('sgg').value.trim(),bonLogo:$('bnl').value.trim(),iconUrl:$('bni').value.trim(),bonTip:$('bnt').value,bonGroet:$('bng').value,bonFoot:$('bnf').value,allowNote:$('anote').checked,allowPerbag:$('apb').checked,allowCash:$('acash').checked,noPayDeadline:$('anodl').checked,allowOverride:$('aovr').checked,forceBase:$('afb').checked,caps,deadline:dlv,dates:dts,slots:sls,products});
  const nj=await api('api/admin/settings/notify','PUT',{email:nm});if(nj&&nj.err){await UI.alert(nj.err);return}
  closeSettings();$('setmsg').textContent='Instellingen opgeslagen ✔ (ververs de pagina als u dagen of tijdblokken heeft gewijzigd)';load();
}

/* ---------- automatisch verversen ---------- */
// Elke 30 seconden de bestellingen opnieuw ophalen (alleen als dit tabblad zichtbaar is, er geen venster open staat en er iets veranderd is). Uit te zetten met het vinkje.
let AUTO=true,autoSig='',autoBusy=false,autoNote='';try{AUTO=localStorage.getItem('adm.auto')!=='0'}catch(e){}
function setAuto(){AUTO=$('auto').checked;try{localStorage.setItem('adm.auto',AUTO?'1':'0')}catch(e){}if(!AUTO)$('autot').textContent='';else autoRefresh()}
async function autoRefresh(){
  if(!AUTO||autoBusy||document.hidden||UI.dlgOpen()||!cfg)return;
  autoBusy=true;
  try{
    const o=await api('api/admin/orders'+(HIST?'?hist=1':''));
    if(!Array.isArray(o))return;
    const sig=JSON.stringify(o);
    if(sig!==autoSig){
      const known=new Set(orders.map(x=>x.id)),nw=o.filter(x=>!known.has(x.id));
      autoNote=autoSig&&nw.length?' · '+nw.length+(nw.length>1?' nieuwe bestellingen':' nieuwe bestelling'):'';
      autoSig=sig;orders=o;seasTxt();buildFilter();render();lookup();
    }
    $('autot').textContent='(bijgewerkt '+new Date().toTimeString().slice(0,5)+autoNote+')';
  }catch(e){}finally{autoBusy=false}
}
setInterval(autoRefresh,30000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)autoRefresh()});
$('auto').checked=AUTO;whoami();load();
function pageUrls(){document.querySelectorAll('#pagelist td.pu').forEach(td=>{td.textContent=new URL(td.dataset.p||'',baseUrl()).href})}
pageUrls();

/* ---------- eenmalige bestel-links ---------- */
let lkT=0;
function lkChoose(){return document.querySelector('input[name=lkmode]:checked').value==='choose'}
function lkMode(){const c=lkChoose();$('lkch').hidden=!c;if(c){$('lkd').value='';$('lks').value='';$('lkt').value='';$('lkfa').value='';$('lkfb').value=''}lkPreview()} // 'klant kiest' leegt de vaste velden
function lkFix(){const r=document.querySelector('input[name=lkmode][value=fix]');if(r&&!r.checked){r.checked=true;lkMode()}else lkPreview()} // begint u een dag/tijd in te vullen, dan wordt het een vaste tijd
function lkFixT(){$('lkfa').value='';$('lkfb').value='';lkFix()} // een tijdblok of eigen tijd kiezen: dan geen tijdbereik voor de klant
function lkRng(){$('lks').value='';$('lkt').value='';lkFix()} // een tijdbereik invullen: dan geen vast tijdblok of eigen tijd
function lkLists(){$('lkcd').innerHTML=(cfg.dates||[]).map(x=>`<label data-style="margin-right:10px"><input name="lk-dag" type="checkbox" class="lkcdc" value="${esc(x)}" checked data-onchange="lkPreview()"> ${day(x)}</label>`).join('');
  $('lkcs').innerHTML=(cfg.slots||[]).map(x=>`<label data-style="margin-right:10px;white-space:nowrap"><input name="lk-blok" type="checkbox" class="lkcsc" value="${esc(x)}" checked data-onchange="lkPreview()"> ${esc(fs(x))}</label>`).join('');
}
function lkSel(c){return [...document.querySelectorAll('.'+c+':checked')].map(x=>x.value)}
function lkRange(){const a=$('lkfa').value.trim(),b=$('lkfb').value.trim();return !lkChoose()&&(a||b)?{xdates:[isoD($('lkd').value)].filter(Boolean),tfrom:a,tto:b,fonly:1}:null} // vaste dag waarop de klant zelf een tijd invult tussen twee tijden
function lkExtra(){const b={caps:$('lkcaps').checked?1:0,closing:$('lkclo').checked?1:0},r=lkRange();return r?{...b,choose:1,cdates:[],cslots:[],...r}:lkChoose()?{...b,choose:1,cdates:lkSel('lkcdc'),cslots:lkSel('lkcsc')}:b}
function lkDisc(){const cm=$('lkc').value;const v=parseFloat(String($('lkdv').value).replace(',','.'))||0,t=$('lkdt').value;return v>0?{cashmode:cm,dtype:t,dval:t==='pct'?Math.min(100,Math.round(v)):Math.round(v*100)}:{cashmode:cm}}
function lkPreview(){clearTimeout(lkT);lkT=setTimeout(async()=>{
  const r=lkRange(),j=await api('api/admin/link/preview','POST',r?{choose:1,...r,...lkDisc()}:{date:isoD($('lkd').value),slot:$('lks').value||$('lkt').value.trim(),choose:lkChoose()?1:0,...lkDisc()});
  if(j.err)return;$('lksub').textContent=j.subject;$('lkpre').innerHTML=UI.ns(j.before);$('lkpost').innerHTML=UI.ns(j.after);
  document.querySelectorAll('#lkpre a,#lkpost a').forEach(x=>{x.removeAttribute('href');x.style.pointerEvents='none';x.style.cursor='default'}) // voorbeeld: links zijn niet te klikken
  }, 250)}
function baseUrl(){return cfg&&cfg.base?cfg.base.replace(/\/$/,'')+'/':location.href.replace(/admin\/?(\?.*)?$/,'')} // het ingestelde BASE_URL uit config.php
const lkUrl=t=>baseUrl()+'?k='+t;
function lkDesc(l){ // korte beschrijving van de afhaaltijd van een link
  if(!l.choose)return day(l.date)+' '+String(l.date).slice(0,4)+', '+esc(fs(l.slot));
  let x=null,y=null;try{x=JSON.parse(l.cdates||'null')}catch(e){}try{y=JSON.parse(l.xdates||'null')}catch(e){}
  if(y&&y.length)return 'Vaste dag '+y.map(d=>day(d)+' '+d.slice(0,4)).join(', ')+(l.tfrom&&l.tfrom===l.tto?', vaste tijd '+esc(l.tfrom):', klant vult tijd in ('+esc(l.tfrom)+' - '+esc(l.tto)+')');
  return 'Klant kiest'+(x&&x.length&&!Number(l.fonly)?': '+x.map(d=>day(d)).join(', '):'')}
function lkCard(l){ // een link als compact kaartje (past ook op een telefoon)
  const b=(c,t)=>`<span data-style="display:inline-block;padding:1px 8px;border-radius:10px;font-size:12px;font-weight:bold;color:#fff;background:${c}">${t}</span>`;
  const badge=l.order?b('#555','Gebruikt'):l.closed?b('#a8161b','Verlopen'):b('#176b2c','Open');
  const meta=[l.caps?'limieten gelden':'',l.closing?'sluitingstijd geldt':'',{default:'contant: algemene instelling',pickup:'contant: pas bij afhalen',off:'alleen online betalen'}[l.cashmode]||'',l.dval>0?'korting '+(l.dtype==='pct'?l.dval+'%':eur(l.dval)):'',l.sent?'gemaild naar '+esc(l.email)+' ('+fmtT(l.sent)+')':''].filter(Boolean);
  const info=l.order?`Bestelling #${l.order.nr} ${esc(l.order.name)} (${{paid:'betaald',unpaid:'nog te betalen',pending:'wacht op betaling'}[l.order.status]||esc(l.order.status)})`:(l.closed?'De sluitingstijd is voorbij, klanten kunnen niet meer bestellen. Controleer de datum en het jaar.':'');
  const btn=(f,t)=>`<button data-onclick="${f}('${l.token}')" data-style="padding:6px 10px">${t}</button>`;
  return `<div data-style="border-top:1px solid #ddd;padding:8px 0"><div data-style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">${badge}<b data-style="overflow-wrap:anywhere">${l.label?esc(l.label):lkDesc(l)}</b></div>`
    +(l.label?`<div><small>${lkDesc(l)}</small></div>`:'')
    +(meta.length?`<div data-style="color:#555"><small>${meta.join(' · ')}</small></div>`:'')
    +(info?`<div data-style="color:${l.order?'#555':'#a8161b'}"><small>${info}</small></div>`:'')
    +`<div data-style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px">${l.order?'':btn('copyLink','Kopieer link')+btn('mailLinkTo','Mail')+btn('editLink','Bewerk')}${btn('delLink',l.order?'Verwijder':'Intrekken')}</div></div>`}
const LKS={o:8,g:8}; // aantal getoonde links (lopend / gebruikt); 'Toon meer' voegt er steeds 10 toe
function lkMore(k){LKS[k]+=10;loadLinks()}
const lkMoreBtn=(k,n)=>n>0?`<button data-onclick="lkMore('${k}')" data-style="margin-top:8px">Toon meer (${n})</button>`:'';
async function loadLinks(){
  const r=await api('api/admin/links');
  if(!Array.isArray(r)){$('lklist').textContent='';$('lksum').textContent='';return}
  r.forEach(l=>LK[l.token]=l);
  const gebruikt=r.filter(l=>l.order),open=r.filter(l=>!l.order&&!l.closed),verlopen=r.filter(l=>!l.order&&l.closed);
  const act=open.concat(verlopen);const wasOpen=!!(document.getElementById('lkused')&&document.getElementById('lkused').open);
  $('lksum').textContent=r.length?'('+[open.length?open.length+' open':'',verlopen.length?verlopen.length+' verlopen':'',gebruikt.length?gebruikt.length+' gebruikt':''].filter(Boolean).join(', ')+')':'(nog geen)';
  $('lklist').innerHTML=r.length?act.slice(0,LKS.o).map(lkCard).join('')+lkMoreBtn('o',act.length-LKS.o)+(gebruikt.length?`<details id="lkused" data-style="margin-top:8px;border:1px solid #ddd;border-radius:8px;padding:6px 10px"${wasOpen?' open':''}><summary data-style="cursor:pointer;color:#555">Gebruikte links (${gebruikt.length})</summary>${gebruikt.slice(0,LKS.g).map(lkCard).join('')}${lkMoreBtn('g',gebruikt.length-LKS.g)}</details>`:''):'<small>Nog geen links gemaakt.</small>';
}
let LKEDIT=''; // token van de link die nu bewerkt wordt (leeg: een nieuwe link maken)
function lkEditOff(){LKEDIT='';$('lked').hidden=true;$('lkem').hidden=false;$('lkgo').textContent='Link maken';$('lksm').textContent='Eenmalige bestel-link maken (en eventueel mailen)'}
function lkStop(){lkReset();$('lkmsg').textContent=''}
async function editLink(t){ // een nog niet gebruikte link bewerken in het gewone formulier
  const l=LK[t];if(!l)return;
  const pj=v=>{try{return JSON.parse(v||'null')}catch(e){return null}};
  const xd=pj(l.xdates)||[],cd=pj(l.cdates),cs=pj(l.cslots);
  if(xd.length>1){await UI.alert('Deze link heeft meer dan één afwijkende dag en kan hier niet bewerkt worden. Maak een nieuwe link en trek deze in.',{title:'Bewerken niet mogelijk'});return}
  lkReset();
  const fix=!l.choose||xd.length>0;
  document.querySelector('input[name=lkmode][value='+(fix?'fix':'choose')+']').checked=true;$('lkch').hidden=fix;
  if(fix){
    if(!l.choose){$('lkd').value=nlD(l.date);$('lks').value=l.slot;if($('lks').value!==l.slot){$('lks').value='';$('lkt').value=l.slot}}
    else{$('lkd').value=nlD(xd[0]);if(l.tfrom&&l.tfrom===l.tto)$('lkt').value=l.tfrom;else{$('lkfa').value=l.tfrom||'';$('lkfb').value=l.tto||''}}
  }else{
    document.querySelectorAll('.lkcdc').forEach(e=>e.checked=!cd||cd.includes(e.value));
    document.querySelectorAll('.lkcsc').forEach(e=>e.checked=!cs||cs.includes(e.value));
  }
  $('lkl').value=l.label||'';$('lkm').value=l.message||'';
  $('lkc').value=['default','deadline','pickup','off'].includes(l.cashmode)?l.cashmode:'deadline';
  $('lkdt').value=l.dtype==='eur'?'eur':'pct';$('lkdv').value=l.dval>0?String(l.dtype==='eur'?l.dval/100:l.dval):'';
  $('lkcaps').checked=!!Number(l.caps);$('lkclo').checked=!!Number(l.closing);
  LKEDIT=t;$('lked').hidden=false;$('lkedn').textContent=l.label?'('+l.label+')':'';$('lkem').hidden=true;
  $('lkgo').textContent='Wijzigingen opslaan';$('lksm').textContent='Eenmalige bestel-link bewerken';
  $('lkmsg').textContent='';$('lkout').innerHTML='';$('lkf').open=true;lkPreview();
  $('lkf').scrollIntoView({behavior:'smooth',block:'start'});
}
function lkReset(){ // na het maken van een link: het formulier weer leeg, zodat er geen gegevens van de vorige klant blijven staan
  lkEditOff();
  document.querySelector('input[name=lkmode][value=choose]').checked=true;$('lkch').hidden=false;
  ['lkd','lkt','lkfa','lkfb','lkl','lke','lkm','lkdv'].forEach(i=>{const e=$(i);e.value='';e.style.outline=''});
  $('lks').value='';$('lkc').value='default';$('lkdt').value='pct';$('lkcaps').checked=true;$('lkclo').checked=true;
  lkLists();lkPreview();
}
async function makeLink(){
  if(!lkChoose()&&!isoD($('lkd').value)){$('lkmsg').textContent='Vul een geldige dag in (dag-maand-jaar, bijv. 30-12-2026).';return}
  const slot=$('lks').value||$('lkt').value.trim(), em=$('lke').value.trim();
  let mail=false;
  if(em&&!LKEDIT){ // adres ingevuld: eerst vragen of de mail nu verstuurd moet worden
    const c=await UI.dlg({title:'E-mail versturen?',body:'<p>Moet de link nu per e-mail naar <b>'+esc(em)+'</b> worden gestuurd?</p><p>Kies "Nee" als u de link zelf wilt versturen. De link wordt dan alleen aangemaakt.</p>',buttons:[{t:'Ja, mailen',v:'mail',cls:'pri'},{t:'Nee, alleen de link maken',v:'nomail'}]});
    if(!c)return; mail=c.v==='mail';
  }
  const lbody={date:isoD($('lkd').value),slot,label:$('lkl').value,message:$('lkm').value,email:mail?em:'',...lkDisc(),...lkExtra()};
  if(LKEDIT){ // bestaande link opslaan
    const old=LK[LKEDIT]||{};
    const r=await api('api/admin/link/'+LKEDIT,'PUT',lbody);
    if(r.err){$('lkmsg').textContent=r.err;return}
    lkReset();await loadLinks();
    $('lkmsg').textContent='Link bijgewerkt.'+(old.sent?' Let op: deze link is al gemaild naar '+old.email+'. De klant krijgt de wijziging niet vanzelf, gebruik "Mail" bij de link om hem opnieuw te sturen.':'');
    $('lkov').scrollIntoView({behavior:'smooth',block:'start'});
    return}
  let j=await api('api/admin/link','POST',lbody);
  if(j.dup){if(!await dupAsk(j.lines))return;j=await api('api/admin/link','POST',{...lbody,confirm_dup:true})}
  if(j.err){$('lkmsg').textContent=j.err;return}
  $('lkmsg').textContent=mail?(j.mailed?'Link gemaakt en gemaild naar '+em+'.':'Link gemaakt, maar mailen is mislukt. Kopieer de link en stuur hem zelf.'):'Link gemaakt, er is niets gemaild. Kopieer de link en stuur hem zelf.';const u=lkUrl(j.token);
  $('lkout').innerHTML=`<div data-style="background:#eef7ee;border:1px solid #9fd1a6;border-radius:8px;padding:8px;margin-top:6px">Link klaar: <input readonly id="lkurl" value="${esc(u)}" data-style="width:100%" data-onfocus="this.select()"><button class="pri" data-onclick="copyLink('${j.token}')" data-style="margin-top:6px">Kopieer link</button></div>`;
  lkReset();loadLinks();
}
const LK={};
/* ---------- link maken in stappen (wizard) ---------- */
const WZ_N=9;
let WZ=null; // {step,d,res,busy,asking}
const wzToday=()=>new Date().toLocaleDateString('sv-SE');
const wzStdDays=()=>(cfg.dates||[]).filter(x=>x>=wzToday()); // gewone afhaaldagen die nog niet voorbij zijn
const wzCanChoose=()=>wzStdDays().length>0; // kan de klant nog zelf een dag uit de gewone afhaaldagen kiezen?
const wzExtra=d=>d.kind!=='choose'&&!!d.day&&!(cfg.dates||[]).includes(d.day); // dag buiten de gewone afhaaldagen
const wzNew=()=>({kind:wzCanChoose()?'choose':'fix',days:null,slots:null,day:'',slot:'',own:'',from:'',to:'',name:'',dtype:'',dval:'',cash:'pickup',limits:true,limitsFor:null,closing:true,msg:'',send:'copy',email:''});
const wzT=v=>{const t=normT(String(v||''));return /^([01]\d|2[0-3]):[0-5]\d$/.test(t)?t:''};
const wzDay=d=>day(d)+' '+String(d).slice(0,4);
const wzVal=d=>{const v=parseFloat(String(d.dval).replace(',','.'))||0;return d.dtype==='pct'?Math.min(100,Math.round(v)):Math.round(v*100)};
const wzIn=(id,label,attrs,w)=>`<label data-style="display:block;margin:8px 0">${label}<br><input id="${id}" ${attrs||''} data-style="width:${w||'100%'};box-sizing:border-box;padding:10px;font-size:16px;border:1px solid #888;border-radius:8px"></label>`;
const wzRadio=(name,val,checked,label,sub,on,dis)=>`<label data-style="display:block;border:1px solid #ccc;border-radius:10px;padding:10px 12px;margin:8px 0;cursor:${dis?'default':'pointer'}${dis?';opacity:.55;background:#f4f4f4':''}"><input type="radio" name="${name}" value="${esc(val)}" ${checked?'checked':''} ${dis?'disabled':''} ${on?`data-onchange="${on}"`:''}> <b>${label}</b>${sub?`<br><small data-style="color:#555">${sub}</small>`:''}</label>`;
const wzCheck=(cls,val,checked,label)=>`<label data-style="display:block;margin:8px 0"><input type="checkbox" class="${cls}" value="${esc(val)}" ${checked?'checked':''}> ${label}</label>`;
const wzPick=n=>{const c=document.querySelector('input[name='+n+']:checked');return c?c.value:''};
const wzPrevDay=d=>{const t=new Date(d+'T12:00');t.setDate(t.getDate()-1);return t.toLocaleDateString('sv-SE')};
function wzPayBy(d){ // uiterlijke betaaldatum zoals de klant die te zien krijgt: de sluitingsdatum uit de instellingen, of bij een afwijkende dag de dag ervoor
  const std=String(cfg.deadline||'').slice(0,10);
  if(d.kind==='choose')return std;
  if(d.kind==='fix'&&(cfg.dates||[]).includes(d.day)&&d.slot&&(cfg.slots||[]).includes(d.slot))return std;
  return d.day?wzPrevDay(d.day):'';
}
const wzPayTxt=d=>{const i=wzPayBy(d);return i&&i>=new Date().toLocaleDateString('sv-SE')?'uiterlijk <b>'+esc(wzDay(i))+'</b>':'<b>vóór het afhalen</b>'};
function wzCashNow(d){ // wat 'volgens de algemene instelling' nu betekent
  if(cfg.allowCash===false)return 'alleen online betalen';
  return cfg.noPayDeadline?'online, of contant pas bij het afhalen (de betaaldeadline is opgeschort)':'online, of contant bij de kraam, '+wzPayTxt(d);
}
const wzBlock=d=>d.kind==='choose'||(d.kind==='fix'&&(cfg.dates||[]).includes(d.day)&&!!d.slot&&(cfg.slots||[]).includes(d.slot)); // gaat het om echte tijdblokken op een gewone afhaaldag?
function wzClosing(d){ // het moment waarop de link sluit: [datum JJJJ-MM-DD, tijd UU:MM]
  const std=String(cfg.deadline||'');
  return wzBlock(d)?[std.slice(0,10),std.slice(11,16)]:[d.day?wzPrevDay(d.day):'','23:59'];
}
const wzClosingTxt=d=>{const m=wzClosing(d);return m[0]?'<b>'+esc(wzDay(m[0]))+' om '+esc(m[1])+'</b>':'de sluitingstijd uit de instellingen'};
const wzCash={default:'Volgens de algemene instelling',deadline:'Online, of contant bij de kraam vóór de betaaldeadline',pickup:'Online, of contant pas bij het afhalen',off:'Alleen online betalen'};
function wzSummary(d){
  const L=[];
  if(d.kind==='choose')L.push(['Afhalen','De klant kiest zelf'],['Dagen',(d.days||[]).map(day).join(', ')],['Tijdblokken',(d.slots||[]).length===(cfg.slots||[]).length?'alle '+(d.slots||[]).length:(d.slots||[]).map(fs).join(', ')]);
  else if(d.kind==='fix')L.push(['Afhalen',wzDay(d.day)+', '+(d.slot?fs(d.slot):d.own+' uur')]);
  else L.push(['Afhalen',wzDay(d.day)+', de klant vult zelf een tijd in tussen '+d.from+' en '+d.to+' uur']);
  if(d.name)L.push(['Naam',d.name]);
  L.push(['Korting',d.dtype?(d.dtype==='pct'?wzVal(d)+'%':eur(wzVal(d))):'geen'],['Betalen',wzCash[d.cash]],['Limieten',d.limits?'gelden':'gelden niet'],['Sluitingstijd',d.closing?(wzClosing(d)[0]?'tot '+wzDay(wzClosing(d)[0])+' om '+wzClosing(d)[1]:'geldt'):'geldt niet']);
  if(d.msg.trim())L.push(['Bericht','ingevuld']);
  return '<table data-style="border-collapse:collapse;margin:6px 0 10px">'+L.map(([a,b])=>`<tr><td data-style="color:#666;padding:2px 12px 2px 0;vertical-align:top;white-space:nowrap">${esc(a)}</td><td data-style="padding:2px 0">${esc(b)}</td></tr>`).join('')+'</table>';
}
const WZS=[
 {t:'Wat voor link wilt u maken?',
  h:d=>wzRadio('wzk','choose',d.kind==='choose'&&wzCanChoose(),'De klant kiest zelf een dag en tijdblok',wzCanChoose()?'Uit de gewone afhaaldagen en tijdblokken':'<b>Niet mogelijk:</b> alle gewone afhaaldagen uit de instellingen zijn voorbij. Kies hieronder een vaste dag.','',!wzCanChoose())
      +wzRadio('wzk','fix',d.kind==='fix','Een vaste dag en tijd','U bepaalt de dag en de tijd, de klant kan niets kiezen')
      +wzRadio('wzk','range',d.kind==='range','Een vaste dag, de klant kiest zelf de tijd','U bepaalt de dag en tussen welke twee tijden de klant een tijd invult. Handig voor een dag buiten de gewone afhaaldagen.'),
  r:d=>{d.kind=wzPick('wzk')||d.kind;if(d.kind==='choose'&&!wzCanChoose())d.kind='fix';return ''}},
 {t:d=>d.kind==='choose'?'Op welke dagen mag de klant kiezen?':'Voor welke dag is de link?',
  h:d=>d.kind==='choose'
      ?(wzCanChoose()?wzStdDays().map(x=>wzCheck('wzd',x,!d.days||d.days.includes(x),esc(wzDay(x)))).join('')+'<small>Dit zijn de afhaaldagen uit de instellingen die nog niet voorbij zijn.</small>':'<p>Er zijn nog geen afhaaldagen ingesteld.</p>')
      :wzIn('wzday','Dag (dag-maand-jaar)','placeholder="dd-mm-jjjj" inputmode="numeric" data-cal value="'+esc(nlD(d.day))+'"','170px')+(d.kind==='range'?'<small>Een dag buiten de gewone afhaaldagen.</small>':''),
  r:d=>{
    if(d.kind==='choose'){d.days=[...document.querySelectorAll('.wzd:checked')].map(x=>x.value);return d.days.length?'':'Kies minstens één dag.'}
    const i=isoD($('wzday').value);
    if(!i)return 'Vul een geldige dag in, bijvoorbeeld 06-01-2027.';
    if(i<new Date().toLocaleDateString('sv-SE'))return 'Deze dag ligt in het verleden.';
    if(d.kind==='range'&&(cfg.dates||[]).includes(i))return 'Dit is al een gewone afhaaldag. Ga terug en kies "De klant kiest zelf een dag en tijdblok".';
    d.day=i;return ''}},
 {t:d=>d.kind==='choose'?'Welke tijdblokken mag de klant kiezen?':d.kind==='fix'?'Op welke tijd mag de klant afhalen?':'Tussen welke tijden mag de klant kiezen?',
  h:d=>{
    if(d.kind==='choose')return (cfg.slots||[]).map(x=>wzCheck('wzs',x,!d.slots||d.slots.includes(x),esc(fs(x)))).join('');
    if(d.kind==='fix')return wzIn('wzown','Tijd','placeholder="bijv. 13:15" inputmode="numeric" maxlength="5" data-time value="'+esc(d.own)+'"','130px')+'<small>De klant kan op deze dag alleen op deze tijd afhalen.</small>';
    const t=(cfg.slots||[]).map(x=>String(x).match(/(\d{1,2}):(\d{2})\D+(\d{1,2}):(\d{2})/)).filter(Boolean).map(m=>[m[1].padStart(2,'0')+':'+m[2],m[3].padStart(2,'0')+':'+m[4]]);
    const f=d.from||(t.length?t.map(x=>x[0]).sort()[0]:''),e=d.to||(t.length?t.map(x=>x[1]).sort().pop():'');
    return '<p>De klant vult zelf een tijd in tussen deze twee tijden, op 5 minuten nauwkeurig. Bijvoorbeeld de openingstijden.</p><div data-style="display:flex;gap:10px">'+wzIn('wzfrom','Vanaf','placeholder="11:30" inputmode="numeric" maxlength="5" data-time value="'+esc(f)+'"','110px')+wzIn('wzto','Tot','placeholder="17:30" inputmode="numeric" maxlength="5" data-time value="'+esc(e)+'"','110px')+'</div>'},
  r:d=>{
    if(d.kind==='choose'){d.slots=[...document.querySelectorAll('.wzs:checked')].map(x=>x.value);return d.slots.length?'':'Kies minstens één tijdblok.'}
    if(d.kind==='fix'){const t=wzT($('wzown').value);if(!t)return 'Vul een geldige tijd in, bijvoorbeeld 13:15.';d.own=t;d.slot='';return ''}
    const a=wzT($('wzfrom').value),b=wzT($('wzto').value);
    if(!a||!b)return 'Vul beide tijden in, bijvoorbeeld 11:30 en 17:30.';
    if(a>=b)return 'De begintijd moet vóór de eindtijd liggen.';
    d.from=a;d.to=b;return ''}},
 {t:'Voor wie is de link?',
  h:d=>wzIn('wzname','Naam van de klant (niet verplicht)','maxlength="60" placeholder="naam" value="'+esc(d.name)+'"')+'<small>De naam staat dan al ingevuld op het bestelformulier.</small>',
  r:d=>{d.name=$('wzname').value.trim();return ''}},
 {t:'Krijgt de klant korting?',
  h:d=>wzRadio('wzdt','',!d.dtype,'Geen korting','',"wzDt()")+wzRadio('wzdt','pct',d.dtype==='pct','Een percentage korting','',"wzDt()")+wzRadio('wzdt','eur',d.dtype==='eur','Een vast bedrag korting','',"wzDt()")
      +`<div id="wzdvw" ${d.dtype?'':'hidden'}>${wzIn('wzdv','<span id="wzdvl">'+(d.dtype==='eur'?'Bedrag in euro':'Percentage')+'</span>','inputmode="decimal" placeholder="bijv. 10" value="'+esc(d.dval)+'"','130px')}</div>`,
  r:d=>{d.dtype=wzPick('wzdt');if(!d.dtype){d.dval='';return ''}d.dval=$('wzdv').value.trim();const v=parseFloat(d.dval.replace(',','.'));if(!(v>0))return 'Vul de korting in, bijvoorbeeld 10.';if(d.dtype==='pct'&&v>100)return 'Een percentage kan niet hoger zijn dan 100.';return ''}},
 {t:'Hoe mag de klant betalen?',
  h:d=>'<p data-style="margin:0 0 4px">De klant kan altijd online betalen (iDEAL of Wero). Hier bepaalt u of de klant ook contant mag betalen, en wat dat voor u betekent.</p>'
      +wzRadio('wzc','deadline',d.cash==='deadline','Online, of contant bij de kraam vóór de deadline',
        'Online: de bestelling is meteen betaald. Contant: de bestelling staat als "nog te betalen" en de klant moet '+wzPayTxt(d)+' bij de kraam betalen. Dat staat ook op de bon en in de mail. Zolang er niet is betaald, wordt de bestelling niet ingepakt. Er wordt niets automatisch geannuleerd: in het beheer ziet u wie nog moet betalen.')
      +wzRadio('wzc','pickup',d.cash==='pickup','Online, of contant pas bij het afhalen',
        'Online: de bestelling is meteen betaald. Contant: de klant hoeft niets vooraf te betalen en er is geen deadline. De bestelling wordt gewoon ingepakt en klaargezet, en pas meegegeven als de klant bij het afhalen heeft betaald. Komt de klant niet, dan houdt u een ingepakte, onbetaalde bestelling over.')
      +wzRadio('wzc','off',d.cash==='off','Alleen online betalen',
        'De klant moet meteen online betalen, contant kan niet. Elke bestelling is dan al betaald voordat u hem inpakt, dus u loopt geen risico. Voor de klant is het wel iets meer moeite.'+(cfg.mollie===false?' <b>Let op: online betalen staat nu niet aan op de site.</b>':''))
      +wzRadio('wzc','default',d.cash==='default','Volgens de algemene instelling',
        'Dit volgt wat u bij de instellingen hebt gekozen. Op dit moment betekent dat: '+wzCashNow(d)+'. Verandert u die instelling later, dan verandert het ook voor deze link.'),
  r:d=>{d.cash=wzPick('wzc')||d.cash;return ''}},
 {t:'Welke regels gelden voor de link?',
  h:d=>{
    if(d.limitsFor!==wzExtra(d))d.limits=!wzExtra(d); // dag buiten de gewone afhaaldagen: standaard uit (extra producten mogelijk), tenzij u het zelf al hebt gekozen
    const lim=d.kind==='choose'
      ?'Aan: een tijdblok dat vol zit kan de klant niet meer kiezen (het staat dan als "volgeboekt"). Producten waarvan het maximum per tijdblok is bereikt zijn niet meer te bestellen, en de klant kan niet meer bestellen dan er voorraad is.<br>Uit: de klant kan elk tijdblok kiezen en altijd bestellen. U kunt dan meer bestellingen krijgen dan u aankunt.'
      :wzBlock(d)
        ?'Aan: is dit tijdblok vol, of zijn de productlimieten van dit blok bereikt, dan kan de klant niet bestellen en krijgt een melding. De klant kan ook niet meer bestellen dan er voorraad is.<br>Uit: de klant kan altijd bestellen.'
        :(wzExtra(d)?'<b>Staat standaard uit</b>, omdat u voor een dag buiten de gewone afhaaldagen ook extra producten kunt maken. Zet het aan als u de voorraad toch wilt bewaken.<br>':'')+'Op deze dag gelden geen tijdblokken (u kiest een eigen tijd, of een dag buiten de gewone afhaaldagen), dus er kan ook geen blok vol zijn.<br>Aan: alleen de voorraad wordt bewaakt, de klant kan niet meer bestellen dan er is.<br>Uit: ook dat wordt niet gecontroleerd, de klant kan altijd bestellen.';
    const clo=(wzBlock(d)
      ?'Aan: de klant kan bestellen tot de sluitingstijd uit de instellingen, dat is '+wzClosingTxt(d)+'. Daarna werkt de link niet meer en staat hij in het beheer als "Verlopen".'
      :'Voor een dag buiten de gewone afhaaldagen (of bij een eigen tijd) geldt niet de sluitingstijd uit de instellingen, maar het einde van de dag ervoor.<br>Aan: de link werkt tot '+wzClosingTxt(d)+'. Daarna staat hij in het beheer als "Verlopen".')
      +'<br>Uit: de link blijft altijd bruikbaar, ook als het bestellen al gesloten is of de afhaaldag voorbij is. Dan kan een klant nog bestellen terwijl u al niet meer kunt leveren.';
    return wzCheck('wzl','limits',d.limits,'<b>Limieten laten gelden</b><br><small data-style="color:#555">'+lim+'</small>')
      +wzCheck('wzl','closing',d.closing,'<b>Sluitingstijd laten gelden</b><br><small data-style="color:#555">'+clo+'</small>')},
  r:d=>{d.limits=!!document.querySelector('.wzl[value=limits]:checked');d.limitsFor=wzExtra(d);d.closing=!!document.querySelector('.wzl[value=closing]:checked');
    if(d.closing){const m=wzClosing(d);if(m[0]&&m[0]+' '+m[1]<new Date().toLocaleString('sv-SE').slice(0,16))return 'Dat sluitingsmoment ('+wzDay(m[0])+' om '+m[1]+') is al voorbij: de link zou meteen gesloten zijn. Zet "Sluitingstijd laten gelden" uit, of ga terug en kies een andere dag.'}
    return ''}},
 {t:'Een persoonlijk bericht erbij?',
  h:d=>`<label data-style="display:block;margin:8px 0">Bericht (niet verplicht)<br><textarea id="wzmsg" rows="4" maxlength="1000" placeholder="Bijvoorbeeld: Hallo Piet, hierbij de link om uw bestelling te plaatsen." data-style="width:100%;box-sizing:border-box;padding:10px;font-size:16px;border:1px solid #d8a53a;background:#fff3c4;border-radius:8px">${esc(d.msg)}</textarea></label><small>Dit staat bovenaan het bestelformulier, en in de mail als u de link mailt.</small>`,
  r:d=>{d.msg=$('wzmsg').value;return ''}},
 {t:'Hoe krijgt de klant de link?',
  h:d=>wzSummary(d)+wzRadio('wzs','copy',d.send==='copy','Alleen de link maken','Daarna kopieert u hem en stuurt u hem zelf, bijvoorbeeld via WhatsApp','wzSend()')
      +wzRadio('wzs','mail',d.send==='mail','De link per e-mail versturen','','wzSend()')
      +`<div id="wzemw" ${d.send==='mail'?'':'hidden'}>${wzIn('wzem','E-mailadres van de klant','type="email" placeholder="klant@voorbeeld.nl" value="'+esc(d.email)+'"')}</div>`,
  r:d=>{d.send=wzPick('wzs')||'copy';d.email=$('wzem').value.trim();if(d.send==='mail'&&!/^\S+@\S+\.\S+$/.test(d.email))return 'Vul een geldig e-mailadres in.';return ''}}
];
const wzDt=()=>{const t=wzPick('wzdt');$('wzdvw').hidden=!t;$('wzdvl').textContent=t==='eur'?'Bedrag in euro':'Percentage'};
const wzSend=()=>{$('wzemw').hidden=wzPick('wzs')!=='mail'};
function lkWiz(){if(!document.body.classList.contains('r-admin'))return; // eenmalige links maken is alleen voor de beheerder
  WZ={step:0,d:wzNew(),res:null,busy:false,asking:false};$('lkw').hidden=false;document.body.classList.add('dlg-open');wzRender()}
function wzClose(){WZ=null;$('lkw').hidden=true;document.body.classList.remove('dlg-open')}
function wzRender(){
  const d=WZ.d,s=WZ.step,S=WZS[s];$('lkwe').textContent='';$('lkwe').style.color='#a8161b';
  if(WZ.res){
    const r=WZ.res,u=lkUrl(r.token);
    $('lkwp').innerHTML='';$('lkwt').textContent='Klaar, de link is gemaakt';
    $('lkwb').innerHTML=`<p>${r.mail?(r.mailed?'De link is gemaild naar <b>'+esc(r.email)+'</b>.':'Mailen is niet gelukt. Kopieer de link en stuur hem zelf.'):'De link is niet gemaild. Kopieer hem en stuur hem zelf.'}</p><input id="wzurl" readonly value="${esc(u)}" data-onfocus="this.select()" data-style="width:100%;box-sizing:border-box;padding:10px;font-size:15px;border:1px solid #888;border-radius:8px">`;
    $('lkwn').innerHTML='<button type="button" class="pri" data-onclick="wzCopy()">Kopieer link</button><button type="button" data-onclick="lkWiz()">Nog een link maken</button><button type="button" class="dlgx" data-onclick="wzClose()">Sluiten</button>';
    return}
  $('lkwp').innerHTML=`<small data-style="color:#666">Stap ${s+1} van ${WZ_N}</small><div data-style="height:6px;background:#eee;border-radius:3px;margin:4px 0 10px"><div data-style="height:6px;background:#a8161b;border-radius:3px;width:${Math.round((s+1)/WZ_N*100)}%"></div></div>`;
  $('lkwt').textContent=typeof S.t==='function'?S.t(d):S.t;
  $('lkwb').innerHTML=S.h(d);
  CAL.scan($('lkwb'));
  $('lkwn').innerHTML='<div data-style="display:flex;gap:8px">'+(s>0?'<button type="button" data-onclick="wzPrev()" data-style="text-align:center">Vorige</button>':'')+`<button type="button" class="pri" data-onclick="wzNext()" data-style="text-align:center">${s===WZ_N-1?'Link maken':'Volgende'}</button></div><button type="button" class="dlgx" data-onclick="wzCancel()">Annuleren</button>`;
  const f=$('lkwb').querySelector('input[type=text],input:not([type]),input[type=email],textarea');if(f&&f.type!=='radio'&&f.type!=='checkbox')f.focus();
}
function wzPrev(){if(!WZ||WZ.busy||WZ.step<1)return;WZS[WZ.step].r(WZ.d);WZ.step--;wzRender()} // terug: wat al is ingevuld blijft staan
async function wzNext(){
  if(!WZ||WZ.busy||WZ.res)return;
  const e=WZS[WZ.step].r(WZ.d);if(e){$('lkwe').textContent=e;return}
  if(WZ.step<WZ_N-1){WZ.step++;wzRender();return}
  await wzCreate();
}
async function wzAsk(f){WZ.asking=true;try{return await f()}finally{if(WZ){WZ.asking=false;document.body.classList.add('dlg-open')}}}
async function wzCancel(){
  if(!WZ||WZ.busy)return;
  if(WZ.res||WZ.step===0){wzClose();return}
  const ok=await wzAsk(()=>UI.confirm('De wizard stoppen?\n\nWat u hebt ingevuld gaat verloren en er wordt geen link gemaakt.',{ok:'Ja, stoppen',title:'Stoppen?'}));
  if(ok&&WZ)wzClose();
}
async function wzCreate(){
  const d=WZ.d,mail=d.send==='mail';
  const b={label:d.name,message:d.msg,email:mail?d.email:'',caps:d.limits?1:0,closing:d.closing?1:0,cashmode:d.cash};
  if(d.dtype){b.dtype=d.dtype;b.dval=wzVal(d)}
  if(d.kind==='choose')Object.assign(b,{choose:1,cdates:d.days,cslots:d.slots});
  else if(d.kind==='fix')Object.assign(b,{date:d.day,slot:d.slot||d.own});
  else Object.assign(b,{choose:1,cdates:[],cslots:[],xdates:[d.day],tfrom:d.from,tto:d.to,fonly:1});
  WZ.busy=true;$('lkwe').textContent='Even geduld, de link wordt gemaakt…';
  let j=await api('api/admin/link','POST',b);
  if(j.dup){WZ.busy=false;$('lkwe').textContent='';if(!await wzAsk(()=>dupAsk(j.lines)))return;WZ.busy=true;j=await api('api/admin/link','POST',{...b,confirm_dup:true})}
  WZ.busy=false;
  if(j.err){$('lkwe').textContent=j.err+' Ga met "Vorige" terug om dit aan te passen.';return}
  WZ.res={token:j.token,mail,mailed:!!j.mailed,email:d.email};wzRender();loadLinks();
}
async function wzCopy(){
  const u=$('wzurl').value;
  try{await navigator.clipboard.writeText(u);$('lkwe').style.color='#176b2c';$('lkwe').textContent='Link gekopieerd.'}
  catch(e){$('wzurl').select();$('lkwe').style.color='#a8161b';$('lkwe').textContent='Kopiëren lukt niet vanzelf. De link is geselecteerd: kopieer hem met Ctrl+C.'}
}
document.addEventListener('keydown',e=>{
  if(!WZ||$('lkw').hidden||WZ.asking||UI.dlgOpen())return;
  if(e.key==='Escape'){e.preventDefault();wzCancel()}
  else if(e.key==='Enter'&&e.target.tagName==='INPUT'&&e.target.type!=='radio'&&e.target.type!=='checkbox'&&e.target.id!=='wzurl'){e.preventDefault();wzNext()}
});

// voorbeeld van de klantscherm-slides (uitklapmenu boven de links)
let KSL=null;
const KCN=['poll','duur','pauze','wissel','nieuw','klaarmax','leegduur'];
function ksRonde(){const o=parseInt($('kc-overzicht').value,10)||0,d=parseInt($('kc-duur').value,10)||0;$('kc-ronde').textContent=$('kc-slides').checked?(o>0&&d>0?'Een hele ronde duurt '+(o+d)+' seconden: '+o+' alleen de nummers, daarna '+d+' een slide.':''):'Er komen geen slides, alleen de nummers.'}
async function ksSettings(){ // timing en slides uit het beheer laden
  const r=await api('api/admin/klant-instellingen');
  if(!r||r.err){$('kcm').textContent=(r&&r.err)||'Instellingen ophalen mislukt.';return}
  KCN.forEach(k=>{$('kc-'+k).value=r.cfg[k]});$('kc-leeg').checked=!!r.cfg.leeg;$('kc-altijd').checked=!!r.cfg.onlineAltijd;$('kc-slides').checked=r.cfg.beurt>0;$('kc-overzicht').value=r.cfg.overzicht>0?r.cfg.overzicht:Math.max(3,(r.cfg.beurt||60)-r.cfg.duur);ksRonde();
  $('ksrows').innerHTML=r.slides.map(x=>{
    const te=x.kind!=='melding';
    const extra=x.kind==='online'?'Pas zichtbaar vanaf <input class="ksx" type="number" min="1" max="50" value="'+x.x+'"> te late online bestellingen.'
      :x.kind==='kraam'?'Pas zichtbaar als minstens <input class="ksv" type="number" min="1" max="50" value="'+x.v+'"> kraambestellingen langer dan <input class="ksx" type="number" min="1" max="240" value="'+x.x+'"> minuten openstaan.':'';
    return `<div class="ksr" data-n="${esc(x.n)}" data-kind="${x.kind}"><div class="ksh"><label><input type="checkbox" class="kson"${x.on?' checked':''}> <b>${esc(x.label)}</b></label> <button data-onclick="ksPick('${esc(x.n)}')">Bekijken</button></div>`
      +(te?'':`<div><small>Blijft <input class="ksd" type="number" min="3" max="300" value="${x.d||''}" placeholder="-"> seconden in beeld (leeg = de gewone slideduur).</small></div>`)
      +`<div><small>${te?'Komt op elke':'Komt extra vaak terug: elke'} <input class="ksk" type="number" min="${te?2:0}" max="100" value="${x.k||''}"${te?'':' placeholder="-"'}>e beurt${te?' (alleen als het speelt)':''}.</small></div>`
      +(extra?`<div><small>${extra}</small></div>`:'')+'</div>'}).join('');
  $('kcm').textContent='';
}
function ksBody(){ // de instellingen zoals ze nu in het formulier staan: {b} of {err}
  const b={leeg:$('kc-leeg').checked,slides:{}};KCN.forEach(k=>b[k]=$('kc-'+k).value);
  const ov=parseInt($('kc-overzicht').value,10)||0,du=parseInt($('kc-duur').value,10)||0;
  if(ov<3)return {err:'Vul bij "Nummers zichtbaar" minstens 3 seconden in.'};
  b.overzicht=ov;b.beurt=$('kc-slides').checked?ov+du:0; // een ronde = overzicht + slide; geen slides = beurt 0
  document.querySelectorAll('#ksrows .ksr').forEach(r=>{const on=r.querySelector('.kson').checked,k=r.querySelector('.ksk').value,x=r.querySelector('.ksx'),kind=r.dataset.kind;
    if(kind==='melding')b.slides[r.dataset.n]={on,k,d:r.querySelector('.ksd').value};else b[kind]=kind==='online'?{on,k,vanaf:x.value,altijd:$('kc-altijd').checked}:{on,k,min:x.value,vanaf:r.querySelector('.ksv').value}});
  return {b}}
async function ksSave(){
  const r=ksBody();if(r.err){$('kcm').textContent=r.err;return}const b=r.b;
  const j=await api('api/admin/klant-instellingen','PUT',b);
  if(j&&j.err){$('kcm').textContent=j.err;return}
  $('kcm').textContent='';KSL=null;await ksSettings();await ksLoad();
  $('kcm').textContent='Opgeslagen. Het klantscherm pakt het bij de volgende verversing op.';
}
function ksPick(n){const s=$('kss');if([...s.options].some(o=>o.value===n)){s.value=n;ksShow();$('ksw').scrollIntoView({behavior:'smooth',block:'center'})}}
async function ksLoad(){
  if(KSL)return;
  const r=await api('api/admin/klant-slides');
  if(!Array.isArray(r)){$('ksm').textContent=(r&&r.err)||'Slides ophalen mislukt.';return}
  KSL=r;$('kss').innerHTML=r.map(x=>'<option value="'+esc(x.n)+'">'+esc(x.label)+'</option>').join('');
  ksShow();
}
let KSURL='',KSVIS=false; // KSURL: wat het voorbeeld moet tonen; KSVIS: staat het voorbeeld in beeld? Het laadt pas als dat zo is
function ksApply(){const f=$('ksf');
  if(!KSVIS){if(f.dataset.u){f.dataset.u='';f.src='about:blank'}return} // uit beeld: het voorbeeld stopt, zodat er niets onnodig ververst of geladen wordt
  if(!KSURL||f.dataset.u===KSURL)return;f.dataset.u=KSURL;f.src=KSURL}
function ksSize(){
  const st=$('ksv').value==='s', w=$('ksw');
  w.style.maxWidth=st?'420px':'760px';w.style.paddingTop=st?'133.33%':'42.75%'; // 16:9 liggend, 3:4 staand (tablet)
}
const ksBase=()=>location.href.replace(/admin\/?(\?.*)?$/,'');
function ksShow(){ // een slide
  const n=$('kss').value;if(!n)return;
  ksSize();$('ksi').textContent='';
  $('ksnx').hidden=true;KSURL=new URL('klantscherm?preview='+encodeURIComponent(n),ksBase()).href;ksApply();
}
function ksLive(){ // het scherm zoals het live loopt: dezelfde timing en volgorde van slides, met de instellingen uit het formulier en nepnummers
  const r=ksBody();if(r.err){$('kcm').textContent=r.err;return}$('kcm').textContent='';
  const q=$('ksq').value;
  ksSize();$('ksi').textContent='Loopt nu zoals op het echte scherm ('+$('ksq').selectedOptions[0].textContent.toLowerCase()+'). Het begint bij de eerste beurt.';
  KSURL=new URL('klantscherm?demo='+q+'&kc='+encodeURIComponent(JSON.stringify(r.b))+'&t='+Date.now(),ksBase()).href;
  $('ksnx').hidden=false;ksApply();$('ksw').scrollIntoView({behavior:'smooth',block:'nearest'});
}
function ksSkip(){ // live voorbeeld: naar de volgende stap (nummers of melding)
  let w=null;try{w=$('ksf').contentWindow}catch(e){}
  if(w&&w.vbSkip)w.vbSkip();else $('ksi').textContent='Het voorbeeld loopt nog niet. Klik eerst op Start live voorbeeld.';
}
if('IntersectionObserver' in window)new IntersectionObserver(es=>{KSVIS=es[es.length-1].isIntersecting;ksApply()},{threshold:.1}).observe($('ksw'));else KSVIS=true;
function ksNext(d){const s=$('kss');if(!s.options.length)return;s.selectedIndex=(s.selectedIndex+d+s.options.length)%s.options.length;ksShow()}
$('ksl').addEventListener('toggle',()=>{if($('ksl').open){ksSettings();ksLoad()}else{$('ksf').dataset.u='';$('ksf').src='about:blank';$('ksnx').hidden=true}}); // dichtklappen: het voorbeeld stopt (ook het verversen)
const dupAsk=async lines=>await UI.confirm('Naar dit e-mailadres is al een bestelling met bon gestuurd:\n\n'+lines.join('\n')+'\n\nOm die bestelling te betalen is geen nieuwe bestel-link nodig: de bon bevat al de betaalmogelijkheid. Heeft de klant de mail niet gekregen, kies dan bij die bestelling "Mail" om de bon opnieuw te sturen. Een nieuwe bestel-link is voor een tweede bestelling.',{ok:'Toch link mailen',title:'Er is al een bestelling'});
async function mailLinkTo(t){
  const em=await UI.prompt('E-mailadres van de klant:',{value:(LK[t]&&LK[t].email)||'',type:'email',ok:'Link mailen',title:'Link mailen'});if(!em)return;
  let j=await api('api/admin/link/'+t+'/mail','POST',{email:em.trim()});
  if(j.dup){if(!await dupAsk(j.lines))return;j=await api('api/admin/link/'+t+'/mail','POST',{email:em.trim(),confirm_dup:true})}
  $('lkmsg').textContent=j.ok?'Link gemaild naar '+em.trim()+'.':(j.err||'Mailen mislukt.');loadLinks();
}
async function copyLink(t){
  const u=lkUrl(t);
  try{await navigator.clipboard.writeText(u);$('lkmsg').textContent='Link gekopieerd.'}catch(e){await UI.prompt('Automatisch kopiëren lukt niet. Kopieer de link hieronder zelf:',{value:u,readonly:true,ok:'Sluiten',title:'Link kopiëren'})}
}
async function delLink(t){
  const l=LK[t]||{},wie=(l.label?l.label+', ':'')+lkDesc(l).replace(/<[^>]*>/g,'');
  const ok=l.order
    ?await UI.confirm('Link uit het overzicht verwijderen?\n\n'+wie+'\n\nDe bestelling #'+l.order.nr+' blijft gewoon bestaan, alleen de link verdwijnt uit deze lijst.',{ok:'Ja, verwijderen',title:'Link verwijderen?'})
    :await UI.confirm('Link intrekken?\n\n'+wie+'\n\nDe klant kan er dan niet meer mee bestellen, ook niet als hij de link al heeft'+(l.sent?' (hij is al gemaild naar '+l.email+')':'')+'. Dit kunt u niet ongedaan maken: u moet dan een nieuwe link maken.',{ok:'Ja, intrekken',title:'Link intrekken?'});
  if(!ok)return;
  await api('api/admin/link/'+t,'DELETE');loadLinks();
}


// Hulpfuncties voor knoppen (voorheen inline)
const clrCustom=()=>{$('mcd').value='';$('mct').value='';whenSum()}, clrT=()=>{$('mct').value='';whenSum()}, clrD=()=>{$('mcd').value='';whenSum()};
const toggleMbz=el=>{$('mbzf').hidden=!el.checked}, seasChk=()=>{$('seasgo').disabled=$('seasin').value.trim()!=='NIEUW SEIZOEN'};
const rmRow=el=>el.closest('tr').remove(), clrCode=()=>{$('code').value='';useHL=false;lastScan={c:'',t:0};lookup()};
/* ---------- kalender en tijdkiezer bij datum- en tijdvelden: elk veld met data-cal of data-time krijgt een knop ----------
   data-cal="" (of "date"): een dag, "datetime": dag + tijd (de tijd blijft staan), "multi": meerdere dagen, een per regel; data-time: een tijd (uur en minuut) */
const CAL=(()=>{
  const WD=['ma','di','wo','do','vr','za','zo'],pad=n=>String(n).padStart(2,'0'),ymd=d=>d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());
  const at=k=>{const m=k.split('-');return new Date(+m[0],+m[1]-1,+m[2])};
  const fLong=new Intl.DateTimeFormat('nl-NL',{weekday:'long',day:'numeric',month:'long',year:'numeric'}),fWd=new Intl.DateTimeFormat('nl-NL',{weekday:'long'}),fMon=new Intl.DateTimeFormat('nl-NL',{month:'long',year:'numeric'});
  const std=()=>new Set((typeof cfg!=='undefined'&&cfg&&cfg.dates)||[]);
  let pop=null,cur=null,view=null,th=null,tm=null;
  const isT=e=>e.hasAttribute('data-time');
  const mode=e=>e.getAttribute('data-cal')||'date';
  const TIME=/^(\S+)\s+(\d{1,2}\s*[.:;,hu]\s*\d{2})$/;
  const list=e=>e.value.split('\n').map(x=>isoD(x.trim())).filter(Boolean);
  function val(e){ // gekozen dag(en) als JJJJ-MM-DD
    if(isT(e))return [];
    if(mode(e)==='multi')return list(e);
    const v=e.value.trim(),m=mode(e)==='datetime'?v.match(TIME):null,i=isoD(m?m[1]:v);return i?[i]:[]}
  function upd(e){ // naam van de dag naast het veld
    const c=e._cal;if(!c||!c.l)return;const k=val(e)[0];
    c.l.textContent=k?fWd.format(at(k))+(std().has(k)?' (afhaaldag)':''):''}
  function deco(e){
    if(e._cal||!e.parentNode)return;
    const had=document.activeElement===e,w=document.createElement('span'),b=document.createElement('button');
    w.className='calw';b.type='button';b.className='calbtn';b.title='Kies in de kalender';b.setAttribute('aria-label','Kies in de kalender');
    if(isT(e)){b.title='Kies een tijd';b.setAttribute('aria-label','Kies een tijd')}
    b.innerHTML=isT(e)?'<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/><path d="M12 7v5l3 2" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
      :'<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2" fill="none" stroke="currentColor" stroke-width="2"/><path d="M3 10h18M8 3v4M16 3v4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
    e.parentNode.insertBefore(w,e);w.appendChild(e);w.appendChild(b);
    let l=null;if(!isT(e)&&mode(e)!=='multi'){l=document.createElement('small');l.className='calwd';w.appendChild(l)}
    e._cal={b,l};b.addEventListener('click',ev=>{ev.preventDefault();pop&&cur===e?close():open(e)});
    if(had)e.focus();upd(e)}
  function scan(r){if(!r||r.nodeType!==1)return;if(r.matches('[data-cal],[data-time]'))deco(r);r.querySelectorAll('[data-cal],[data-time]').forEach(deco)}
  function tval(e){const t=normT(e.value),m=/^(\d{2}):(\d{2})$/.exec(t);return m&&+m[1]<24&&+m[2]<60?[+m[1],+m[2]]:[null,null]}
  function openHours(){ // uren waarop de tijdblokken uit de instellingen lopen
    const o=new Set();((typeof cfg!=='undefined'&&cfg&&cfg.slots)||[]).forEach(x=>{const m=String(x).match(/(\d{1,2}):(\d{2})\D+(\d{1,2}):(\d{2})/);if(!m)return;const a=+m[1]*60+ +m[2],z=+m[3]*60+ +m[4];for(let i=Math.floor(a/60);i<=Math.floor((z-1)/60);i++)o.add(i)});return o}
  function renderTime(){
    const op=openHours();
    let h='<div class="tl">Uur</div><div class="tg">';
    for(let i=0;i<24;i++)h+='<button type="button" class="tb'+(i===th?' cals':'')+(op.has(i)?' calstd':'')+'" data-h="'+i+'">'+pad(i)+'</button>';
    h+='</div><div class="tl">Minuten</div><div class="tg">';
    for(let i=0;i<60;i+=5)h+='<button type="button" class="tb'+(i===tm?' cals':'')+'" data-mi="'+i+'"'+(th===null?' disabled':'')+'>'+pad(i)+'</button>';
    h+='</div><div class="calf"><button type="button" data-a="close">Sluiten</button></div><div class="calk">'+(th===null?'Kies eerst het uur, daarna de minuten.':'Kies de minuten om af te ronden.')+(op.size?'<br><i></i> tijdens de tijdblokken':'')+'</div>';
    pop.innerHTML=h}
  function render(){
    if(isT(cur))return renderTime();
    const e=cur,Y=view[0],M=view[1],sel=val(e),multi=mode(e)==='multi',today=ymd(new Date()),sd=std(),first=new Date(Y,M,1),start=new Date(Y,M,1-((first.getDay()+6)%7));
    let h='<div class="calh"><button type="button" class="calnav" data-m="-1" aria-label="Vorige maand">&#8249;</button><b>'+esc(fMon.format(first))+'</b><button type="button" class="calnav" data-m="1" aria-label="Volgende maand">&#8250;</button></div><div class="calg">'+WD.map(x=>'<span class="calwk">'+x+'</span>').join('');
    for(let i=0;i<42;i++){
      const d=new Date(start.getFullYear(),start.getMonth(),start.getDate()+i),k=ymd(d),c=['cald'];
      if(d.getMonth()!==M)c.push('calo');if(k<today)c.push('calp');if(k===today)c.push('calt');if(sd.has(k))c.push('calstd');if(sel.includes(k))c.push('cals');
      h+='<button type="button" class="'+c.join(' ')+'" data-k="'+k+'" aria-label="'+esc(fLong.format(d))+'"'+(multi?' aria-pressed="'+sel.includes(k)+'"':'')+'>'+d.getDate()+'</button>'}
    h+='</div><div class="calf"><button type="button" data-a="today">Vandaag</button><button type="button" data-a="close"'+(multi?' class="pri"':'')+'>'+(multi?'Klaar':'Sluiten')+'</button></div><div class="calk"><i></i> gewone afhaaldag'+(multi?' &middot; klik op een dag om hem aan of uit te zetten':'')+'</div>';
    pop.innerHTML=h}
  function place(){
    if(!pop||!cur||!cur.isConnected)return;const r=cur._cal.b.getBoundingClientRect(),w=pop.offsetWidth,h=pop.offsetHeight;
    let top=r.bottom+6;if(top+h>innerHeight-8)top=Math.max(8,r.top-h-6);
    pop.style.left=Math.max(8,Math.min(r.left,innerWidth-w-8))+'px';pop.style.top=top+'px'}
  function open(e){
    close();cur=e;const k=val(e)[0],d=k?at(k):new Date();view=[d.getFullYear(),d.getMonth()];if(isT(e)){const t=tval(e);th=t[0];tm=t[1]}
    pop=document.createElement('div');pop.className='calpop'+(isT(e)?' caltm':'');pop.setAttribute('role','dialog');pop.setAttribute('aria-label','Kalender');
    pop.addEventListener('click',onPop);document.body.appendChild(pop);render();place()}
  function close(){if(pop){pop.remove();pop=null}cur=null}
  function pick(k){
    const e=cur;
    if(mode(e)==='multi'){const L=list(e),i=L.indexOf(k);if(i<0)L.push(k);else L.splice(i,1);L.sort();e.value=L.map(nlD).join('\n')}
    else if(mode(e)==='datetime'){const m=e.value.trim().match(TIME);e.value=nlD(k)+' '+(m?m[2]:'23:59')}
    else e.value=nlD(k);
    e.style.outline='';e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));upd(e);
    if(mode(e)==='multi')render();else close()}
  function pickT(h,m){
    const e=cur;e.value=pad(h)+':'+pad(m);e.style.outline='';e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))}
  function onPop(ev){
    const t=ev.target.closest('button');if(!t||!cur||t.disabled)return;ev.preventDefault();
    if(t.dataset.h!==undefined){th=+t.dataset.h;if(tm===null)tm=0;pickT(th,tm);render();place()}
    else if(t.dataset.mi!==undefined){tm=+t.dataset.mi;pickT(th,tm);close()}
    else if(t.dataset.k)pick(t.dataset.k);
    else if(t.dataset.m){const d=new Date(view[0],view[1]+ +t.dataset.m,1);view=[d.getFullYear(),d.getMonth()];render();place()}
    else if(t.dataset.a==='today'){const d=new Date();view=[d.getFullYear(),d.getMonth()];render();place()}
    else if(t.dataset.a==='close')close()}
  document.addEventListener('click',ev=>{if(pop&&!ev.composedPath().includes(pop)&&!(cur&&cur._cal&&ev.composedPath().includes(cur._cal.b)))close()});
  document.addEventListener('keydown',ev=>{if(ev.key==='Escape'&&pop){close();ev.stopPropagation()}},true);
  ['input','focusout'].forEach(n=>document.addEventListener(n,ev=>{const e=ev.target;if(e&&e._cal)upd(e)}));
  addEventListener('resize',place);addEventListener('scroll',place,true);
  setInterval(()=>{if(!document.hidden)document.querySelectorAll('[data-cal]').forEach(upd)},800); // waarden die het beheer zelf invult (bijv. bij bewerken of laden van de instellingen)
  new MutationObserver(ms=>{ms.forEach(m=>m.addedNodes.forEach(scan));if(pop&&cur&&!cur.isConnected)close()}).observe(document.body,{childList:true,subtree:true});
  scan(document.body);
  return {scan,upd};
})();
// omroep: muziek en nummers omroepen (aparte app, docs/omroep.md)
let OMT=null;
let OME=[];
function omEigenTeken(){$('om-eigen').innerHTML=OME.map((e,i)=>`<div class="omrow" data-style="display:flex;gap:6px;align-items:center;margin:0 0 6px"><input type="checkbox" class="oe-aan" aria-label="aan"${e.aan?' checked':''}><input type="text" class="oe-tekst" maxlength="200" placeholder="Tekst van de omroep" value="${esc(e.tekst)}" data-style="flex:1;min-width:0"><input type="number" class="oe-min" min="1" max="720" value="${+e.min||15}" aria-label="tussentijd in minuten" data-style="width:64px"> <small>min</small><button type="button" data-onclick="omEigenDel(${i})" aria-label="verwijderen" data-style="padding:4px 9px">&times;</button></div>`).join('')||'<small>Nog geen eigen omroepen.</small>'}
function omEigenLees(){const r=[...$('om-eigen').querySelectorAll('.omrow')];if(r.length===OME.length)OME=OME.map((e,i)=>({id:e.id,aan:r[i].querySelector('.oe-aan').checked,tekst:r[i].querySelector('.oe-tekst').value,min:+r[i].querySelector('.oe-min').value||15}));return OME}
function omEigenAdd(){omEigenLees();if(OME.length>=10){$('omm').textContent='Maximaal 10 eigen omroepen.';return}OME.push({id:'',aan:false,tekst:'',min:15});omEigenTeken()}
function omEigenDel(i){omEigenLees();OME.splice(i,1);omEigenTeken()}
function omVal(){[['vm','vMuziek'],['vs','vStem'],['dm','dempen']].forEach(([i,k])=>{$('om-'+i+'v').textContent=$('om-'+i).value+'%'})}
async function omLoad(fill){
  const r=await api('api/admin/omroep');if(!r||r.err){$('omm').textContent=(r&&r.err)||'Ophalen mislukt.';return}
  const s=r.speler,on=s&&s.sec!=null&&s.sec<=15;
  $('omst').textContent=!r.print?'De omroep staat uit: zet PRINT_KEY (minimaal 16 tekens) in config.php.':on?('Speler actief: '+s.naam+' (laatst gezien '+s.sec+' s geleden)'):(s&&s.naam?'Geen speler verbonden (laatste was '+s.naam+').':'Nog geen speler verbonden. Start de app op de pc of Pi.');
  $('om-introst').textContent=r.intro?'Huidig geluid: '+r.intro.naam+' ('+Math.max(1,Math.round(r.intro.size/1024))+' kB)':'Er is nog geen inleidend geluid.';
  if(!fill)return;const c=r.cfg;
  $('om-stem').innerHTML=Object.keys(r.stemmen).map(k=>`<option value="${esc(k)}">${esc(r.stemmen[k])}</option>`).join('');
  $('om-introaan').checked=c.introAan!==false;$('om-muziek').checked=!!c.muziek;$('om-omroep').checked=!!c.omroep;$('om-vm').value=c.vMuziek;$('om-vs').value=c.vStem;$('om-dm').value=c.dempen;
  $('om-herhaal').value=c.herhaal;$('om-interval').value=c.interval;$('om-stem').value=c.stem;$('om-tekst').value=c.tekst;$('om-testtekst').value=c.testtekst;$('om-bron').value=c.bron;$('om-stream').value=c.stream;OME=(c.eigen||[]).map(e=>({...e}));omEigenTeken();omVal();
}
async function omSave(){
  const j=await api('api/admin/omroep','PUT',{introAan:$('om-introaan').checked,muziek:$('om-muziek').checked,omroep:$('om-omroep').checked,vMuziek:+$('om-vm').value,vStem:+$('om-vs').value,dempen:+$('om-dm').value,herhaal:+$('om-herhaal').value||1,interval:+$('om-interval').value||60,stem:$('om-stem').value,tekst:$('om-tekst').value,testtekst:$('om-testtekst').value,bron:$('om-bron').value,stream:$('om-stream').value.trim(),eigen:omEigenLees()});
  $('omm').textContent=j&&j.ok?'Opgeslagen. De app volgt binnen enkele seconden.':((j&&j.err)||'Opslaan mislukt.');
  return !!(j&&j.ok);
}
async function omIntroUp(){
  const f=$('om-introbestand').files[0];if(!f){$('omm').textContent='Kies eerst een geluidsbestand.';return}
  if(f.size>2*1024*1024){$('omm').textContent='Het bestand is groter dan 2 MB.';return}
  const b=new Uint8Array(await f.arrayBuffer());let s='';for(let i=0;i<b.length;i+=8192)s+=String.fromCharCode.apply(null,b.subarray(i,i+8192));
  const j=await api('api/admin/omroep/intro','PUT',{naam:f.name,data:btoa(s)});
  $('omm').textContent=j&&j.ok?'Geluid geupload. De apps halen het binnen enkele seconden op.':((j&&j.err)||'Uploaden mislukt.');if(j&&j.ok){$('om-introbestand').value='';omLoad(false)}
}
async function omIntroDel(){
  if(!await UI.confirm('Het inleidende geluid verwijderen?',{ok:'Verwijderen'}))return;
  const j=await api('api/admin/omroep/intro','DELETE');$('omm').textContent=j&&j.ok?'Geluid verwijderd.':((j&&j.err)||'Verwijderen mislukt.');omLoad(false)
}
// eerst opslaan: de speler haalt tekst, stem en volume van de server, dus een wijziging in het formulier telt pas mee als die is opgeslagen
async function omTest(){if(!await omSave())return;const j=await api('api/admin/omroep/test','POST',{});$('omm').textContent=j&&j.ok?'Opgeslagen en testomroep gestuurd. U hoort de testtekst binnen enkele seconden.':((j&&j.err)||'Mislukt.')}
$('oms').addEventListener('toggle',()=>{clearInterval(OMT);if($('oms').open){omLoad(true);OMT=setInterval(()=>omLoad(false),5000)}});
['om-vm','om-vs','om-dm'].forEach(i=>$(i).addEventListener('input',omVal));
UI.reg({kxSave,omEigenAdd,omEigenDel,omSave,omTest,omIntroUp,omIntroDel,wksSave,jumpTo,ksLive,ksSkip,ksSize,editLink,lkStop,ksRonde,ksSave,ksPick,notifyTest,lkMore,lkWiz,wzNext,wzPrev,wzCancel,wzClose,wzCopy,wzDt,wzSend,lkFixT,lkRng,ksShow,ksNext,wkpAdd,wkpDel,wkpSave,wkReset,wkTrack,wkStatReset,wkCsv,wkCsvH,wkStats,setAuto,invDocs,invLoad,invRender,settleCr,refund,unlock,addUser,uRole,uPw,uAct,uDel,goPg,pg1,addP,adoptLim,buildFilter,closeSettings,clrCode,clrCustom,clrD,clrT,copyLink,delLink,dn,exportCsv,fixD,fixT,lkFix,lkMode,lkPreview,lookup,mailIt,mailLinkTo,makeLink,mtot,newSeason,openSettings,pcs,render,resetForm,rmRow,save,saveOrder,seasChk,setHist,st,startEdit,startScan,stopScan,stopSeason,syncLim,toggleMbz,valDates,valSlots,whenSum,print:()=>window.print()});

// ---- Gebruikers, rollen en logboek (alleen beheerder) ----
let ME=null;
async function whoami(){
  try{const r=await fetch('api/admin/me');if(!r.ok)return;ME=await r.json()}catch(e){return}
  document.body.classList.add('r-'+ME.role);$('uwho').innerHTML='Ingelogd als <b>'+esc(ME.name)+'</b> ('+esc(ME.roleName)+')';$('ubar').hidden=false;
  if(ME.role==='admin'){loadUsers();wkLoad()}else myLinks()
}
// Medewerkers en alleen-lezen accounts zien de pagina's waar hun rol bij mag (beheerders hebben onderaan de volledige lijst met sleutels)
async function myLinks(){
  try{const j=await(await fetch('api/me')).json();const L=$('mylinksl'),pg=(j.pages||[]).filter(x=>x.name!=='/admin');if(!pg.length)return;
    L.textContent='';pg.forEach(x=>{const p=document.createElement('p'),a=document.createElement('a'),b=document.createElement('b');a.href=x.url;a.target='_blank';a.rel='noopener';b.textContent=x.name;a.appendChild(b);p.appendChild(a);p.appendChild(document.createTextNode(' '+x.desc));L.appendChild(p)});
    $('mylinks').hidden=false;$('mylinks').open=true}catch(e){}
}
async function loadUsers(){
  const j=await api('api/admin/users');if(!j.users)return;
  const nm=k=>k==='*'?'het algemene wachtwoord / onbekende namen':'<b>'+esc(k)+'</b>';
  $('ulocks').innerHTML=(j.locks||[]).map(l=>`<p data-style="background:#fdecea;border:1px solid #c0392b;border-radius:8px;padding:8px 10px;margin:8px 0">🔒 Inloggen geblokkeerd voor ${nm(l.k)} tot ${fmtT(l.until).split(' ').pop()} (te veel foute pogingen). <button type="button" data-onclick="unlock('${esc(l.k)}')">Blokkade opheffen</button></p>`).join('');
  $('urole').innerHTML='<option value="">— kies een rol —</option>'+Object.entries(j.roles).map(([k,v])=>`<option value="${k}">${esc(v)}</option>`).join('');
  $('ulist').innerHTML=j.users.length?`<table><thead><tr><th>Gebruiker</th><th>Rol</th><th>Laatst ingelogd</th><th></th></tr></thead><tbody>`+j.users.map(u=>{const me=u.username===ME.name&&ME.name!=='beheer (config)';
    return `<tr${u.active?'':' data-style="opacity:.5"'}><td><b>${esc(u.username)}</b>${u.active?'':' <small>(uitgeschakeld)</small>'}${me?' <small>(u)</small>':''}</td>
    <td><select data-onchange="uRole(${u.id},this.value)" aria-label="Rol van ${esc(u.username)}"${me?' disabled':''}>${Object.entries(j.roles).map(([k,v])=>`<option value="${k}"${k===u.role?' selected':''}>${esc(v)}</option>`).join('')}</select></td>
    <td>${u.last_login?fmtT(u.last_login):'nog niet'}</td>
    <td><button data-onclick="uPw(${u.id})">Wachtwoord…</button> ${me?'':`<button data-onclick="uAct(${u.id},${u.active?0:1})">${u.active?'Uitschakelen':'Inschakelen'}</button> <button data-onclick="uDel(${u.id})">Verwijder</button>`}</td></tr>`}).join('')+'</tbody></table>':'<p><i>Nog geen eigen gebruikers. Er wordt nu ingelogd met het wachtwoord uit config.php.</i></p>';
  const lg=await api('api/admin/log');
  $('ulog').innerHTML=Array.isArray(lg)&&lg.length?'<table><thead><tr><th>Tijd</th><th>Gebruiker</th><th>Actie</th></tr></thead><tbody>'+lg.map(r=>`<tr><td data-style="white-space:nowrap">${fmtT(r.ts)}</td><td>${esc(r.user)}</td><td>${esc(r.action)}${r.detail?' <small>'+esc(r.detail)+'</small>':''}</td></tr>`).join('')+'</tbody></table>':'<p><i>Nog niets vastgelegd.</i></p>';
}
const umsg=(t,bad)=>{$('umsg').textContent=t;$('umsg').className=bad?'err':''};
async function unlock(k){const j=await api('api/admin/users/unlock','POST',{key:k});umsg(j.err?'⚠ '+j.err:'Blokkade opgeheven ✔',!!j.err);loadUsers()}
async function addUser(){
  const j=await api('api/admin/users','POST',{username:$('unm').value.trim(),password:$('upw').value,role:$('urole').value});
  if(j.err){umsg('⚠ '+j.err,true);return}
  $('unm').value='';$('upw').value='';$('urole').value='';umsg('Gebruiker toegevoegd ✔');loadUsers();
}
async function uRole(id,role){const j=await api('api/admin/users/'+id,'PATCH',{role});umsg(j.err?'⚠ '+j.err:'Rol gewijzigd ✔',!!j.err);loadUsers()}
async function uPw(id){const pw=await UI.prompt('Nieuw wachtwoord (minstens 10 tekens):',{type:'password',ok:'Wachtwoord opslaan',title:'Nieuw wachtwoord'});if(!pw)return;const j=await api('api/admin/users/'+id,'PATCH',{password:pw});umsg(j.err?'⚠ '+j.err:'Wachtwoord gewijzigd ✔',!!j.err)}
async function uAct(id,a){const j=await api('api/admin/users/'+id,'PATCH',{active:a});umsg(j.err?'⚠ '+j.err:'Opgeslagen ✔',!!j.err);loadUsers()}
async function uDel(id){if(!await UI.confirm('Deze gebruiker verwijderen?',{ok:'Verwijderen'}))return;const j=await api('api/admin/users/'+id,'DELETE');umsg(j.err?'⚠ '+j.err:'Verwijderd ✔',!!j.err);loadUsers()}
