// Exact streaming compressed support for bounded binary changes.
export function experiment041(){
 const assert=(v,m)=>{if(!v)throw Error(m)},sum=a=>a.reduce((x,y)=>x+y,0);
 const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 function tracker(initial){
  const n=initial.length,last=initial.slice(),release=Array(n).fill(1);let t=0,valid=true,rows=[{s:1,q:0}],peak=1;
  function update(k,obs){
   assert(Number.isInteger(k)&&k>=0,"invalid capacity");if(!valid)return false;
   const seen=new Set();
   for(const [i,v] of obs){assert(Number.isInteger(i)&&i>=0&&i<n&&(v===0||v===1)&&!seen.has(i),"invalid observation");seen.add(i)}
   t++;
   const changed=obs.filter(([i,v])=>last[i]!==v).map(([i])=>release[i]);
   for(const row of rows){row.q+=k;for(const r of changed)if(r>=row.s)row.q--;if(row.q<0){valid=false;return false}}
   for(const [i,v] of obs){last[i]=v;release[i]=t+1}
   rows.push({s:t+1,q:0});
   // Nested suffix sets with equal cardinality are identical. Retain tightest.
   // Their members remain equal after any future release update: every refreshed
   // coordinate joins both older suffix sets. Future decrements are identical.
   const bySize=new Map();
   for(const row of rows){
    const size=release.reduce((c,r)=>c+Number(r>=row.s),0);
    const old=bySize.get(size);if(!old||row.q<old.q)bySize.set(size,row);
   }
   rows=[...bySize.values()].sort((a,b)=>a.s-b.s);peak=Math.max(peak,rows.length);
   assert(rows.length<=n+1,"unbounded summary");
   return true;
  }
  function accepts(x){
   return valid&&rows.every(row=>x.reduce((c,v,i)=>c+Number(v!==last[i]&&release[i]>=row.s),0)<=row.q);
  }
  function max(w){
   const z=last.slice(),slack=rows.map(a=>a.q);
   let value=sum(w.map((a,i)=>a*last[i]));
   for(const x of w.map((a,i)=>({i,g:a*(1-2*last[i])})).filter(x=>x.g>0).sort((a,b)=>b.g-a.g||a.i-b.i)){
    const eligible=rows.map((a,j)=>release[x.i]>=a.s?j:-1).filter(j=>j>=0);
    if(eligible.every(j=>slack[j]>0)){for(const j of eligible)slack[j]--;z[x.i]^=1;value+=x.g}
   }
   assert(accepts(z),"bad greedy witness");return value;
  }
  return {update,accepts,range(w){assert(valid,"invalid history");return [-max(w.map(x=>-x)),max(w)]},stats(){return {valid,t,rows:rows.length,peak,fields:2*n+2*rows.length+2}}};
 }
 const bits=(x,n)=>Array.from({length:n},(_,i)=>(x>>i)&1),pc=x=>{let s=0;while(x){s++;x&=x-1}return s};
 let checks=0,rangeChecks=0,inconsistent=0,validEpochs=0,invalidEpochs=0;
 const small=[];
 for(const n of [4,6,8])for(const seed of Array.from({length:16},(_,i)=>41001+i))for(const family of ["valid","tamper"]){
  const r=rng(seed),initial=Array.from({length:n},()=>Number(r()<.5)),truth=initial.slice(),a=tracker(initial);
  const N=2**n,masks=[0,1,2].map(k=>Array.from({length:N},(_,x)=>x).filter(x=>pc(x)<=k));
  let support=new Set([sum(initial.map((v,i)=>v<<i))]),epochs=0;
  for(let t=1;t<=12;t++){
   const k=Math.floor(r()*3),indices=Array.from({length:n},(_,i)=>i);
   for(let j=0,l=Math.floor(r()*(k+1));j<l;j++){const q=j+Math.floor(r()*(n-j));[indices[j],indices[q]]=[indices[q],indices[j]];truth[indices[j]]^=1}
   let obs=truth.flatMap((v,i)=>r()<.4?[[i,v]]:[]);
   if(family==="tamper"&&t===1){obs=[[0,1-initial[0]]];}
   const cap=family==="tamper"&&t===1?0:k;
   const observed=sum(obs.map(([i])=>1<<i)),val=sum(obs.map(([i,v])=>v<<i));
   const next=new Set();
   for(const x of support)for(const f of masks[cap]){const y=x^f;if((y&observed)===val)next.add(y)}
   support=next;const ok=a.update(cap,obs);assert(ok===(support.size>0),"history feasibility mismatch");
   if(!ok){inconsistent++;invalidEpochs++;assert(!a.update(2,[]),"inconsistency revived");break}
   validEpochs++;epochs++;
   for(let x=0;x<N;x++){assert(a.accepts(bits(x,n))===support.has(x),"compressed membership mismatch");checks++}
   for(let q=0;q<5;q++){
    const w=Array.from({length:n},()=>Math.floor(r()*9)-4),values=[...support].map(x=>sum(w.map((v,i)=>v*((x>>i)&1))));
    const z=a.range(w);assert(z[0]===Math.min(...values)&&z[1]===Math.max(...values),"compressed range mismatch");rangeChecks++;
   }
  }
  small.push({n,seed,family,epochs,...a.stats()});
 }
 const large=[];
 for(const n of [64,256,1024]){
  const r=rng(41999+n),initial=Array.from({length:n},()=>Number(r()<.5)),truth=initial.slice(),a=tracker(initial);let observed=0,queries=0;
  for(let t=1;t<=512;t++){
   const k=Math.floor(r()*3);
   for(let j=0;j<k;j++){const i=Math.floor(r()*n);truth[i]^=1}
   const obs=truth.flatMap((v,i)=>r()<.05?[[i,v]]:[]);observed+=obs.length;
   assert(a.update(k,obs)&&a.accepts(truth),"true endpoint excluded");
   if(t%16===0){const w=Array.from({length:n},()=>Math.floor(r()*9)-4),z=a.range(w),v=sum(w.map((x,i)=>x*truth[i]));assert(z[0]<=v&&z[1]>=v,"large truth range excluded");queries++}
  }
  large.push({n,epochs:512,observed,queries,...a.stats()});
 }
 // Explicit test of identical nested rows merging under future observations.
 const example=tracker([0,0]);assert(example.update(1,[[0,1]])&&example.range([0,1]).join(",")==="0,0","example failed");
 assert(example.update(1,[[1,1]])&&example.range([1,0]).join(",")==="1,1","transfer failed");
 return {smallHistories:small.length,checks,rangeChecks,inconsistent,validEpochs,invalidEpochs,small,large};
}
