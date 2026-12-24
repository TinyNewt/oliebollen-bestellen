// Onzichtbare controle tegen automatisch geplaatste bestellingen (geen derde partij, geen cookies).
// De server geeft een eenmalige code; de browser lost er een kleine rekenopdracht voor op (ongeveer een halve seconde) en stuurt de uitkomst mee met de bestelling.
// De controle start pas zodra de klant het formulier begint in te vullen.
const Check=(()=>{
  const K=new Int32Array([0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2]);
  const b=new Uint8Array(128),w=new Int32Array(64);
  function w0(s){ // eerste 32 bits van de SHA-256 van een korte ASCII-tekst
    const L=s.length,nb=(L+9+63)>>6;b.fill(0,0,nb*64);
    for(let i=0;i<L;i++)b[i]=s.charCodeAt(i);b[L]=0x80;
    const bl=L*8;b[nb*64-4]=bl>>>24;b[nb*64-3]=bl>>>16;b[nb*64-2]=bl>>>8;b[nb*64-1]=bl;
    let h0=0x6a09e667|0,h1=0xbb67ae85|0,h2=0x3c6ef372|0,h3=0xa54ff53a|0,h4=0x510e527f|0,h5=0x9b05688c|0,h6=0x1f83d9ab|0,h7=0x5be0cd19|0;
    for(let o=0;o<nb*64;o+=64){
      for(let i=0;i<16;i++)w[i]=(b[o+4*i]<<24)|(b[o+4*i+1]<<16)|(b[o+4*i+2]<<8)|b[o+4*i+3];
      for(let i=16;i<64;i++){const x=w[i-15],y=w[i-2];
        w[i]=(w[i-16]+(((x>>>7)|(x<<25))^((x>>>18)|(x<<14))^(x>>>3))+w[i-7]+(((y>>>17)|(y<<15))^((y>>>19)|(y<<13))^(y>>>10)))|0}
      let a=h0,bb=h1,c=h2,d=h3,e=h4,f=h5,g=h6,h=h7;
      for(let i=0;i<64;i++){
        const t1=(h+(((e>>>6)|(e<<26))^((e>>>11)|(e<<21))^((e>>>25)|(e<<7)))+((e&f)^(~e&g))+K[i]+w[i])|0;
        const t2=((((a>>>2)|(a<<30))^((a>>>13)|(a<<19))^((a>>>22)|(a<<10)))+((a&bb)^(a&c)^(bb&c)))|0;
        h=g;g=f;f=e;e=(d+t1)|0;d=c;c=bb;bb=a;a=(t1+t2)|0}
      h0=(h0+a)|0;h1=(h1+bb)|0;h2=(h2+c)|0;h3=(h3+d)|0;h4=(h4+e)|0;h5=(h5+f)|0;h6=(h6+g)|0;h7=(h7+h)|0}
    return h0>>>0}
  const sleep=ms=>new Promise(r=>setTimeout(r,ms));
  async function solve(t,bits){let n=0;for(;;){const end=n+4000;for(;n<end;n++)if((w0(t+':'+n)>>>(32-bits))===0)return n;await sleep(0)}}
  let pr=null;
  function start(){ // haalt een code op en lost de opdracht op; doet niets als dat al bezig is of klaar staat
    if(pr)return pr;
    pr=(async()=>{try{
      const r=await fetch('api/check',{cache:'no-store'}),c=await r.json();if(!c||!c.t)return null;
      const born=Date.now(),n=await solve(c.t,Math.min(Math.max(c.bits|0,8),24));
      return {t:c.t,n:String(n),born,wait:(c.wait|0)||5}
    }catch(e){return null}})();
    return pr}
  async function get(){ // levert {t,n} voor in de bestelling; wacht zo nodig tot de code oud genoeg is
    let x=await start();
    if(!x||Date.now()-x.born>1500000){pr=null;x=await start()} // te oud (code is 30 minuten geldig): opnieuw
    pr=null;if(!x)return null;
    const left=x.wait*1000-(Date.now()-x.born);if(left>0)await sleep(left);
    return {t:x.t,n:x.n}}
  return {start,get,_w0:w0}})();
