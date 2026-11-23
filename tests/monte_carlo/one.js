const h=require('./harness.js');const {state}=h;const s=state.s,b=state.b;
s.weanPct=Math.max(s.weanPct,78);s.heiferAge=Math.min(s.heiferAge,26);s.mort=Math.min(s.mort,2.5);s.weanWt=Math.max(s.weanWt,215);
s.fmgTgt=({"0.70":"0.95","0.95":"1.00","1.00":"1.14","1.14":"1.14"})[String(s.fmgNow)];s.seqFrac=100;s.cp=Math.max(s.cp,7.5);
const g=state.g,herd=h.herdPath(b,s,g),ctx={mbs:h.model(b,g),mss:h.model(s,g)};
for(const n of [300,5000,20000]){h.setN(n,20250101);const r=h.monteCarlo(b,s,g,herd,ctx);const c=r.s.cum[15];console.log(n,'app seed, scenario cum 2040:',c[0].toFixed(0),c[1].toFixed(0),c[2].toFixed(0));}
