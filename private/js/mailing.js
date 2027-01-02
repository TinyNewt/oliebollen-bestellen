const $=id=>document.getElementById(id), esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';'),
 api=(u,m,b)=>fetch(u,{method:m||'GET',headers:{'Content-Type':'application/json'},body:b&&JSON.stringify(b)}).then(r=>{if(r.status===401){location.reload();return new Promise(()=>{})} return r.json()});
let lopend=false,stand=null,ADRES='',FROM='';
function afzToon(){const n=$('afz').value.trim();$('afzh').textContent='Afzender in de mail: '+(n?n+' <'+ADRES+'>':FROM)+(n?'':' (zoals ingesteld in config.php)')+'. Het e-mailadres zelf wijzigt u in config.php (MAIL_FROM); dit geldt alleen voor deze mailing.'}
const VARS=[['{{naam}}','Hoe wij de klant aanspreken: de voornaam als die duidelijk is (Jan Jansen wordt Jan), "mevrouw Jansen" of "familie Bakker" als zo ingevuld, en anders gewoon "klant" (bij voorletters, een bedrijfsnaam of een e-mailadres). Zo klinkt "Beste {{naam}}," altijd goed.','Jan / klant'],
 ['{{bedrijf}}','Uw bedrijfsnaam (uit config.php).','Arnolds Fun & Foods'],
 ['{{jaar}}','Het jaar voor de nieuwjaarswens: in november en december het komende jaar, anders het huidige.',String(new Date().getMonth()>=10?new Date().getFullYear()+1:new Date().getFullYear())],
 ['{{knop}}','De rode knop "Review achterlaten op Google" met uw reviewlink. Zet hem op een eigen regel waar u hem wilt hebben. Laat u hem weg, dan komt de knop automatisch onder het bericht.','(knop)'],
 ['{{reviewlink}}','De reviewlink als gewone klikbare tekst, handig midden in een zin.','(link)']];
function vars(){$('vars').innerHTML='<table><tr><th>Variabele</th><th>Wat wordt het?</th><th>Voorbeeld</th></tr>'+VARS.map(v=>'<tr><td><code>'+esc(v[0])+'</code></td><td>'+esc(v[1])+'</td><td>'+esc(v[2])+'</td></tr>').join('')+'</table><p class="hint">In het onderwerp werken <code>{{naam}}</code>, <code>{{bedrijf}}</code> en <code>{{jaar}}</code>. De afmeldlink, de groet en de knop zelf staan in het sjabloon <code>templates/mail/mailing-review.html</code>.</p>'}
function toon(st){
  stand=st;const t=st.totals;
  $('tot').innerHTML='<b>'+t.totaal+'</b> ontvangers: <b>'+t.verstuurd+'</b> verstuurd, <b>'+t.open+'</b> nog te gaan'+(t.onzeker?', <span class="vol">'+t.onzeker+' onzeker</span>':'')+(t.afgemeld?', '+t.afgemeld+' afgemeld':'')+(t.mislukt?', <span class="vol">'+t.mislukt+' mislukt</span>':'')+'  <small>(laatste uur verstuurd: '+t.lastHour+')</small>';
  $('bar').style.width=(t.totaal?Math.round(100*t.verstuurd/t.totaal):0)+'%';
  $('lijst').innerHTML='<table><tr><th>Naam</th><th>E-mailadres</th><th>Status</th></tr>'+st.list.map(x=>'<tr><td>'+esc(x.naam)+'</td><td>'+esc(x.email)+'</td><td>'+x.status+'</td></tr>').join('')+'</table>';
  $('go').disabled=lopend||!t.open;
  const uur=Number($('uur').value)||50,min=t.open>uur?Math.ceil((t.open-uur)/uur*60)+1:Math.ceil(t.open/5)*1;
  $('info').innerHTML=t.verstuurd||t.onzeker||t.mislukt
   ?'<b>'+t.open+'</b> mails nog te versturen (al verstuurd: '+t.verstuurd+' van '+t.totaal+').'
   :'Er worden <b>'+t.open+'</b> mails verstuurd'+(t.afgemeld?' ('+t.afgemeld+' afgemeld, die slaan we over)':'')+'.';
  if(t.open)$('info').innerHTML+=' Dat duurt ongeveer '+(t.open>uur?Math.round(min/60*10)/10+' uur (maximaal '+uur+' per uur)':'een paar minuten')+'.';
  $('again').hidden=!(t.onzeker||t.mislukt);
  $('uitleg').innerHTML=t.onzeker?'<b>'+t.onzeker+' adres(sen) onzeker:</b> het verzenden werd onderbroken terwijl deze mail bezig was, dus wij weten niet zeker of hij is aangekomen. Ze worden niet vanzelf opnieuw gemaild. Controleer bij twijfel uw verzonden items en kies dan Opnieuw proberen.':'';
}
async function laad(){
  const d=await api('api/admin/mailing');
  $('logo').checked=!!d.cfg.logo;$('logourl').value=d.cfg.logoUrl||'';$('afz').value=d.cfg.afzender||'';ADRES=d.adres;FROM=d.from;afzToon();$('logost').textContent=d.logo.ok?'(gevonden)':(d.logo.url?'(logo kon niet geladen worden: '+d.logo.url+')':'(geen logo gevonden)');
  $('link').value=d.cfg.reviewlink;$('ond').value=d.cfg.onderwerp;$('ber').value=d.cfg.bericht;$('uur').value=d.cfg.perUur;
  toon(d.stand);
}
const tijd=()=>new Date().toLocaleTimeString('nl-NL',{hour:'2-digit',minute:'2-digit'});
async function opslaan(auto){
  const r=await api('api/admin/mailing','PUT',{reviewlink:$('link').value.trim(),onderwerp:$('ond').value,bericht:$('ber').value,perUur:Number($('uur').value)||50,logo:$('logo').checked,logoUrl:$('logourl').value.trim(),afzender:$('afz').value,auto:auto===true});
  if(r.err){if(auto!==true)await UI.alert(r.err);return false}
  $('opsl').textContent=(auto===true?'Concept bewaard om ':'Opgeslagen om ')+tijd()+'.';return true}
let at=null;function auto(){afzToon();clearTimeout(at);$('opsl').textContent='';at=setTimeout(()=>opslaan(true),900)}
async function standaard(){
  if(!await UI.confirm('Onderwerp en bericht terugzetten naar de standaardtekst? Uw eigen tekst gaat dan verloren.',{ok:'Terugzetten'}))return;
  const r=await api('api/admin/mailing','PUT',{reviewlink:$('link').value.trim(),onderwerp:'',bericht:'',perUur:Number($('uur').value)||50,logo:$('logo').checked,logoUrl:$('logourl').value.trim(),afzender:$('afz').value,auto:true});
  if(r.err){await UI.alert(r.err);return}
  $('ond').value=r.cfg.onderwerp;$('ber').value=r.cfg.bericht;$('opsl').textContent='Standaardtekst teruggezet.'}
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
    let r;try{r=await api('api/admin/mailing/send','POST',{start:eerste})}catch(e){ // time-out of verbinding weg: wat al verstuurd is staat op de server, verder gaan kan altijd
      lopend=false;$('vmsg').textContent='';await UI.alert('De verbinding met de server viel weg (of de server was te traag). Er is niets verloren: druk op Verzenden om verder te gaan. Mails die op dat moment bezig waren staan als onzeker in de lijst.');
      try{const d=await api('api/admin/mailing');toon(d.stand)}catch(e2){};return}
    eerste=false;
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
async function opnieuw(){
  if(!await UI.confirm('Onzekere en mislukte adressen opnieuw proberen? Bij een onderbroken mail kan iemand dan twee keer dezelfde mail krijgen.',{ok:'Opnieuw proberen'}))return;
  const r=await api('api/admin/mailing/opnieuw','POST',{});if(r.err){await UI.alert(r.err);return}
  if(!r.n)await UI.alert('Er is niets om opnieuw te proberen (onderbroken mails worden pas na 2 minuten vrijgegeven).');
  toon(r.stand)}
UI.reg({opslaan,auto,standaard,voorbeeld,proefmail,verzend,stoppen,opnieuw});
vars();laad();
