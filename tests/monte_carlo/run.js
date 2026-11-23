const h=require('./harness.js'); const {state}=h;
// scenario: Herd efficiency + Planned grazing presets applied to the default farm
const s=state.s,b=state.b;
s.weanPct=Math.max(s.weanPct,78); s.heiferAge=Math.min(s.heiferAge,26); s.mort=Math.min(s.mort,2.5); s.weanWt=Math.max(s.weanWt,215);
s.fmgTgt=({"0.70":"0.95","0.95":"1.00","1.00":"1.14","1.14":"1.14"})[String(s.fmgNow)]; s.seqFrac=100; s.cp=Math.max(s.cp,7.5);
const g=state.g, mb=h.model(b,g), ms=h.model(s,g);
const herd=h.herdPath(b,s,g), ctx={mbs:mb,mss:ms};
const sd=a=>{const m=a.reduce((x,y)=>x+y,0)/a.length;return Math.sqrt(a.reduce((x,y)=>x+(y-m)**2,0)/(a.length-1));};
const mean=a=>a.reduce((x,y)=>x+y,0)/a.length;
const seeds=[20250101,1,2,3,4,5,6,7,8,9];
const out={};
for(const n of [300,1000,5000]){
  const rows=[];
  for(const sd0 of seeds){ h.setN(n,sd0); const t0=Date.now(); const r=h.monteCarlo(b,s,g,herd,ctx);
    const y=15; // 2040
    rows.push({seed:sd0,
      sLo:r.s.cum[y][0], sMed:r.s.cum[y][1], sHi:r.s.cum[y][2],
      bLo:r.b.cum[y][0], bHi:r.b.cum[y][2],
      s30Lo:r.s.net[5][0], s30Hi:r.s.net[5][2], ms:Date.now()-t0}); }
  out[n]=rows;
}
console.log('central 2040 cum net (scenario,baseline) from model: see below');
for(const n of Object.keys(out)){
  const r=out[n], f=k=>r.map(x=>x[k]);
  const width=mean(f('sHi'))-mean(f('sLo'));
  const line=(k)=>`${mean(f(k)).toFixed(0).padStart(7)} (sd ${sd(f(k)).toFixed(0).padStart(4)}, range ${Math.min(...f(k)).toFixed(0)} to ${Math.max(...f(k)).toFixed(0)})`;
  console.log(`\nN=${n} runs, ${seeds.length} seeds, ${Math.round(mean(f('ms')))} ms per run set`);
  console.log(' scenario cum 2040  5th :',line('sLo'));
  console.log(' scenario cum 2040 median:',line('sMed'));
  console.log(' scenario cum 2040 95th :',line('sHi'));
  console.log(' baseline cum 2040  5th :',line('bLo'));
  console.log(' baseline cum 2040 95th :',line('bHi'));
  console.log(' scenario net 2030  5th :',line('s30Lo'));
  console.log(' scenario net 2030 95th :',line('s30Hi'));
  console.log(` edge sd as % of band width: 5th ${(sd(f('sLo'))/width*100).toFixed(1)}%, 95th ${(sd(f('sHi'))/width*100).toFixed(1)}%  (band width ${width.toFixed(0)})`);
}
