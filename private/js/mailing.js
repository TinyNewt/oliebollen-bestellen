const $=id=>document.getElementById(id), esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';'),
 api=(u,m,b)=>fetch(u,{method:m||'GET',headers:{'Content-Type':'application/json'},body:b&&JSON.stringify(b)}).then(r=>{if(r.status===401){location.reload();return new Promise(()=>{})} return r.json()});
let lopend=false,stand=null;
function toon(st){
  stand=st;const t=st.totals;
  $('tot').innerHTML='<b>'+t.totaal+'</b> ontvangers: <b>'+t.verstuurd+'</b> verstuurd, <b>'+t.open+'</b> nog te gaan'+(t.afgemeld?', '+t.afgemeld+' afgemeld':'')+(t.mislukt?', <span class="vol">'+t.mislukt+' mislukt</span>':'')+'  <small>(laatste uur verstuurd: '+t.lastHour+')</small>';
  $('bar').style.width=(t.totaal?Math.round(100*t.verstuurd/t.totaal):0)+'%';
  $('lijst').innerHTML='<table><tr><th>Naam</th><th>E-mailadres</th><th>Status</th></tr>'+st.list.map(x=>'<tr><td>'+esc(x.naam)+'</td><td>'+esc(x.email)+'</td><td>'+x.status+'</td></tr>').join('')+'</table>';
  $('go').disabled=lopend||!t.open;
}
async function laad(){
  const d=await api('api/admin/mailing');
  $('link').value=d.cfg.reviewlink;$('ond').value=d.cfg.onderwerp;$('ber').value=d.cfg.bericht;$('uur').value=d.cfg.perUur;
  toon(d.stand);
}
async function opslaan(){
  const r=await api('api/admin/mailing','PUT',{reviewlink:$('link').value,onderwerp:$('ond').value,bericht:$('ber').value,perUur:Number($('uur').value)||50});
  if(r.err){await UI.alert(r.err);return false}
  $('opsl').textContent='Opgeslagen.';setTimeout(()=>{$('opsl').textContent=''},2500);return true}
async function voorbeeld(){
  if(!await opslaan())return;
  const f=$('vb');f.hidden=false;f.src='api/admin/mailing/preview?t='+Date.now()}
async function proefmail(){
  if(!await opslaan())return;
  $('pmsg').textContent='Bezig...';
  const r=await api('api/admin/mailing/test','POST',{to:$('proef').value.trim()});
  $('pmsg').textContent=r.err?'':'Proefmail verstuurd. Kijk ook in uw ongewenste mail.';
  if(r.err)await UI.alert(r.err)}
async function verzend(){
  if(!await opslaan())return;
  const t=stand.totals;
  if(!/^https:\/\//.test($('link').value.trim())){await UI.alert('Vul eerst de link naar uw Google-review in.');return}
  if(!await UI.confirm('Nu '+t.open+' mails versturen? Dit kan niet ongedaan worden gemaakt. Heeft u de proefmail gecontroleerd?',{ok:'Verzenden'}))return;
  lopend=true;$('go').disabled=true;$('stop').hidden=false;$('vmsg').textContent='Bezig met verzenden. Houd deze pagina open.';
  let eerste=true;
  while(lopend){
    const r=await api('api/admin/mailing/send','POST',{start:eerste});eerste=false;
    if(r.err){$('vmsg').textContent='';await UI.alert(r.err);break}
    toon(r.stand);
    if(!r.stand.totals.open){$('vmsg').textContent='Klaar: alle mails zijn verstuurd.';break}
    if(r.wait){
      for(let s=r.wait;s>0&&lopend;s--){$('vmsg').textContent='Uurlimiet bereikt. Verzenden gaat door over '+Math.ceil(s/60)+' min. Houd deze pagina open.';await new Promise(ok=>setTimeout(ok,1000))}
    }else if(!r.sent){$('vmsg').textContent='Er kon niets verstuurd worden.';break}
    else await new Promise(ok=>setTimeout(ok,500));
  }
  if(!lopend)$('vmsg').textContent='Gepauzeerd. U kunt later verder met Verzenden.';
  lopend=false;$('stop').hidden=true;if(stand)toon(stand)}
function stoppen(){lopend=false}
UI.reg({opslaan,voorbeeld,proefmail,verzend,stoppen});
laad();
