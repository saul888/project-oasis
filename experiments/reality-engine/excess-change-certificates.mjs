// Exact total excess-change cost and task margins via interval-job matroid elongation.
export function experiment044(){
 const assert=(x,m)=>{if(!x)throw Error(m)},sum=a=>a.reduce((s,x)=>s+x,0),rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const pc=x=>{let z=0;while(x){x&=x-1;z++}return z},bits=(x,n)=>Array.from({length:n},(_,i)=>(x>>i)&1);
 function model(initial,obs,cap){
  const n=initial.length,T=cap.length-1,last=initial.slice(),r=Array(n).fill(1),mandatory=[];
  for(let t=1;t<=T;t++)for(const [i,v] of obs[t]){if(v!==last[i])mandatory.push({r:r[i],d:t});last[i]=v;r[i]=t+1}
  let calls=0,jobVisits=0;
  function rank(F){
   // Maximum cardinality interval-job matching with integer slot capacities.
   const jobs=[...mandatory,...F.map(i=>({r:r[i],d:T}))].sort((a,b)=>a.d-b.d||a.r-b.r);
   const slots=cap.slice();let matched=0;calls++;
   for(const j of jobs){jobVisits++;let t=j.r;while(t<=j.d&&!slots[t])t++;if(t<=j.d){slots[t]--;matched++}}
   return matched
  }
  const baseRank=rank([]),baseCost=mandatory.length-baseRank;
  const optional=last.map((_,i)=>i).filter(i=>r[i]<=T);
  function cost(F){return mandatory.length+F.length-rank(F)}
  function endpointCost(x){
   const F=x.flatMap((v,i)=>v!==last[i]?[i]:[]);
   return F.some(i=>r[i]>T)?Infinity:cost(F)
  }
  function max(w,B){
   if(B<baseCost)return null;
   const F=[],x=last.slice();let v=sum(w.map((z,i)=>z*x[i]));
   for(const a of optional.map(i=>({i,g:w[i]*(1-2*last[i])})).filter(a=>a.g>0).sort((a,b)=>b.g-a.g||a.i-b.i)){
    if(cost([...F,a.i])<=B){F.push(a.i);x[a.i]^=1;v+=a.g}
   }
   assert(endpointCost(x)<=B,"infeasible maximizing witness");
   return {v,x}
  }
  function range(w,B){
   const hi=max(w,B);if(!hi)return null;
   const lo=max(w.map(v=>-v),B);
   return {min:-lo.v,max:hi.v,lo:lo.x,hi:hi.x}
  }
  function margin(w,threshold,yes){
   const bound=mandatory.length+optional.length;
   const possible=B=>{const q=range(w,B);return q&&(yes?q.max>=threshold:q.min<threshold)};
   if(!possible(bound))return Infinity;
   let l=baseCost,h=bound;
   while(l<h){const m=Math.floor((l+h)/2);if(possible(m))h=m;else l=m+1}
   return l
  }
  return {last,r,baseCost,endpointCost,range,margin,stats:()=>({calls,jobVisits,mandatory:mandatory.length})}
 }
 function reference(initial,obs,cap){
  const N=2**initial.length;let dp=Array(N).fill(Infinity);dp[sum(initial.map((v,i)=>v<<i))]=0;
  const P=Array.from({length:N},(_,i)=>pc(i));
  for(let t=1;t<cap.length;t++){
   const next=Array(N).fill(Infinity),valid=Array.from({length:N},(_,x)=>x).filter(x=>obs[t].every(([i,v])=>((x>>i)&1)===v));
   for(let x=0;x<N;x++)if(Number.isFinite(dp[x]))for(const y of valid)next[y]=Math.min(next[y],dp[x]+Math.max(0,P[x^y]-cap[t]));
   dp=next
  }return dp
 }
 function build(n,T,seed,family){
  const rand=rng(seed),initial=Array.from({length:n},()=>Number(rand()<.5)),state=initial.slice(),cap=[0],obs=[[]];let excess=0;
  for(let t=1;t<=T;t++){
   const k=family==="zero"?0:Math.floor(rand()*3);cap.push(k);
   const count=Math.min(n,Math.floor(rand()*(k+1))+(family==="surprise"&&t%3===0?2:0));
   const ids=Array.from({length:n},(_,i)=>i);
   for(let j=0;j<count;j++){const q=j+Math.floor(rand()*(n-j));[ids[j],ids[q]]=[ids[q],ids[j]];state[ids[j]]^=1}
   excess+=Math.max(0,count-k);
   obs.push(state.flatMap((v,i)=>rand()<(family==="dense"?.65:.30)?[[i,v]]:[]))
  }return {initial,state,cap,obs,excess,rand}
 }
 const rows=[],large=[];let membership=0,ranges=0,margins=0,truthChecks=0,fragile=0,zeroInconsistent=0,robustCert=0;
 for(const n of [4,6,8])for(const family of ["zero","nominal","surprise","dense"])for(const seed of [44001,44002,44003,44004,44005,44006]){
  const p=build(n,7,seed+n*11,family),a=model(p.initial,p.obs,p.cap),ref=reference(p.initial,p.obs,p.cap);
  assert(a.baseCost===Math.min(...ref),"minimum history surprise mismatch");
  if(a.baseCost>0)zeroInconsistent++;
  for(let x=0;x<ref.length;x++){assert(a.endpointCost(bits(x,n))===ref[x],"endpoint cost mismatch");membership++}
  assert(a.endpointCost(p.state)<=p.excess,"true path excluded");truthChecks++;
  for(let j=0;j<12;j++){
   const w=Array.from({length:n},()=>Math.floor(p.rand()*9)-4),b=Math.floor(p.rand()*13)-6;
   const vals=ref.map((c,x)=>({c,v:sum(w.map((v,i)=>v*((x>>i)&1)))}));
   for(const B of [0,a.baseCost,a.baseCost+1,a.baseCost+3]){
    const v=vals.filter(x=>x.c<=B),q=a.range(w,B);assert(!v.length?!q:q.min===Math.min(...v.map(x=>x.v))&&q.max===Math.max(...v.map(x=>x.v)),"range mismatch");ranges++;
   }
   const yes=Math.min(...vals.filter(x=>x.v>=b).map(x=>x.c)),no=Math.min(...vals.filter(x=>x.v<b).map(x=>x.c));
   assert(a.margin(w,b,true)===yes&&a.margin(w,b,false)===no,"margin mismatch");margins+=2;
   if(a.baseCost===0&&Math.max(yes,no)===1)fragile++;
   if((yes>p.excess)!==(no>p.excess)){robustCert++;assert((sum(w.map((v,i)=>v*p.state[i]))>=b)===(yes<=p.excess),"false certificate")}
  }
  rows.push({n,family,seed,baseCost:a.baseCost,actualExcess:p.excess,...a.stats()})
 }
 for(const n of [32,128,512])for(const seed of [44101,44102]){
  const p=build(n,24,seed,"surprise"),a=model(p.initial,p.obs,p.cap);
  assert(a.endpointCost(p.state)<=p.excess,"large endpoint excluded");truthChecks++;
  for(let j=0;j<8;j++){
   const w=Array.from({length:n},()=>Math.floor(p.rand()*7)-3),v=sum(w.map((x,i)=>x*p.state[i])),q=a.range(w,p.excess);
   assert(q.min<=v&&v<=q.max,"large true task excluded")
  }
  large.push({n,seed,baseCost:a.baseCost,actualExcess:p.excess,...a.stats()})
 }
 const a=model([0,0],[[],[[0,1]]],[0,1]);
 assert(a.margin([0,1],1,true)===1&&a.margin([0,1],1,false)===0,"example mismatch");
 return {cases:rows.length,membership,ranges,margins,truthChecks,zeroInconsistent,fragile,robustCert,large,rows};
}
