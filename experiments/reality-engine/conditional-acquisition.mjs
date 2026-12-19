// Exact minimax same-epoch sensing under total excess-change allowance.
export function experiment045(){
 const assert=(v,m)=>{if(!v)throw Error(m)},sum=a=>a.reduce((s,x)=>s+x,0),rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const pc=x=>{let n=0;while(x){x&=x-1;n++}return n},bits=(x,n)=>Array.from({length:n},(_,i)=>(x>>i)&1);
 function build(n,seed,family){
  const r=rng(seed),T=6,initial=Array.from({length:n},()=>Number(r()<.5)),truth=initial.slice(),cap=[0],obs=[[]];let excess=0;
  for(let t=1;t<=T;t++){
   const k=Math.floor(r()*3);cap.push(k);
   const count=Math.min(n,Math.floor(r()*(k+1))+(family==="shift"&&t%3===0?2:0));
   const ix=Array.from({length:n},(_,i)=>i);
   for(let j=0;j<count;j++){const q=j+Math.floor(r()*(n-j));[ix[j],ix[q]]=[ix[q],ix[j]];truth[ix[j]]^=1}
   excess+=Math.max(0,count-k);
   obs.push(truth.flatMap((v,i)=>r()<(family==="dense"?.65:.22)?[[i,v]]:[]))
  }
  // Known upper allowance by design, not estimated by looking at realized changes.
  const B=family==="shift"?4:family==="slack"?2:0;
  assert(excess<=B,"generator exceeded supplied allowance");
  return {n,T,initial,truth,cap,obs,B,r}
 }
 function compile(p){
  const {n,T,initial,cap,obs,B}=p,last=initial.slice(),release=Array(n).fill(1),jobs=[];
  for(let t=1;t<=T;t++)for(const [i,v] of obs[t]){if(v!==last[i])jobs.push({r:release[i],d:t});last[i]=v;release[i]=t+1}
  const known=release.map(r=>r>T),stats={rankCalls:0,jobVisits:0,rangeCalls:0};
  function feasible(F){
   if(F.some(i=>known[i]))return false;
   const a=[...jobs,...F.map(i=>({r:release[i],d:T}))].sort((a,b)=>a.d-b.d||a.r-b.r),c=cap.slice();let missed=0;stats.rankCalls++;
   for(const j of a){stats.jobVisits++;let t=j.r;while(t<=j.d&&!c[t])t++;if(t>j.d){if(++missed>B)return false}else c[t]--}
   return true
  }
  const initialAssignment=last.map((v,i)=>known[i]?v:-1);
  function range(w,assignment){
   stats.rangeCalls++;
   const F=assignment.flatMap((v,i)=>v!==-1&&v!==last[i]?[i]:[]);
   if(!feasible(F))return null;
   function max(z){
    const selected=F.slice(),x=last.slice();for(const i of F)x[i]^=1;
    let val=sum(z.map((v,i)=>v*x[i]));
    const a=z.map((v,i)=>({i,g:v*(1-2*last[i])})).filter(a=>a.g>0&&assignment[a.i]===-1&&!known[a.i]).sort((a,b)=>b.g-a.g||a.i-b.i);
    for(const {i,g} of a)if(feasible([...selected,i])){selected.push(i);val+=g}
    return val
   }
   return [-max(w.map(x=>-x)),max(w)]
  }
  return {range,initialAssignment,stats}
 }
 function reference(p){
  const {n,T,initial,cap,obs,B}=p,N=2**n,P=Array.from({length:N},(_,x)=>pc(x));let dp=Array(N).fill(Infinity);dp[sum(initial.map((v,i)=>v<<i))]=0;
  for(let t=1;t<=T;t++){
   const next=Array(N).fill(Infinity);
   for(let x=0;x<N;x++)if(dp[x]<=B)for(let y=0;y<N;y++)if(obs[t].every(([i,v])=>((y>>i)&1)===v)){
    const c=dp[x]+Math.max(0,P[x^y]-cap[t]);if(c<=B)next[y]=Math.min(next[y],c)
   }
   dp=next
  }
  return dp.flatMap((v,x)=>v<=B?[x]:[])
 }
 function plan(n,w,b,cost,initial,range,mode){
  const memo=new Map(),ranges=new Map();let nodes=0,branches=0;
  const key=a=>a.map(x=>x+1).join("");
  function get(a){const k=key(a);if(!ranges.has(k))ranges.set(k,range(w,a));return ranges.get(k)}
  function dfs(a){
   const k=key(a);if(memo.has(k))return memo.get(k);
   nodes++;const q=get(a);assert(q,"infeasible root or child");
   if(q[0]>=b||q[1]<b){const z={value:0,answer:q[0]>=b?1:0,probe:null};memo.set(k,z);return z}
   const candidates=[];
   for(let i=0;i<n;i++)if(a[i]===-1){
    const ch=[0,1].map(v=>{const x=a.slice();x[i]=v;return {a:x,q:get(x)}});
    if(ch.some(x=>!x.q))continue;
    const width=Math.max(...ch.map(x=>x.q[1]-x.q[0]));
    candidates.push({i,ch,score:mode==="cheapest"?-cost[i]:mode==="weight"?Math.abs(w[i])/cost[i]:((q[1]-q[0])-width)/cost[i]});
   }
   assert(candidates.length,"ambiguous state without distinguishing query");
   candidates.sort((a,b)=>b.score-a.score||cost[a.i]-cost[b.i]||a.i-b.i);
   let best={value:Infinity,probe:null,answer:null};
   for(const c of (mode==="optimal"?candidates:candidates.slice(0,1))){
    if(cost[c.i]>best.value)continue;
    branches++;const v=cost[c.i]+Math.max(...c.ch.map(x=>dfs(x.a).value));
    if(v<best.value||(v===best.value&&c.i<best.probe))best={value:v,probe:c.i,answer:null}
   }
   memo.set(k,best);return best
  }
  const root=dfs(initial);
  function execute(x){
   let a=initial.slice(),paid=0,reads=0;
   while(true){
    const z=dfs(a);if(z.probe===null)return {paid,reads,answer:z.answer};
    paid+=cost[z.probe];reads++;a[z.probe]=x[z.probe]
   }
  }
  return {root,execute,stats:()=>({nodes,branches,rangeCalls:ranges.size})}
 }
 const rows=[];let referenceQueries=0,endpointTests=0,certifiedNoQuery=0,optimalBetter=0;
 for(const n of [4,6,8])for(const family of ["nominal","dense","shift","slack"])for(const seed of [45001,45002,45003,45004]){
  const p=build(n,seed+n*13,family),m=compile(p),support=reference(p);
  assert(support.length&&support.includes(sum(p.truth.map((v,i)=>v<<i))),"truth not supported");
  for(let j=0;j<3;j++){
   const w=Array.from({length:n},()=>Math.floor(p.r()*11)-5),b=Math.floor(p.r()*17)-8,cost=Array.from({length:n},()=>1+Math.floor(p.r()*5));
   const rangeRef=(w,a)=>{
    const vals=support.filter(x=>a.every((v,i)=>v===-1||v===((x>>i)&1))).map(x=>sum(w.map((v,i)=>v*((x>>i)&1))));
    return vals.length?[Math.min(...vals),Math.max(...vals)]:null
   };
   const checked=(w,a)=>{const q=m.range(w,a),v=rangeRef(w,a);assert(JSON.stringify(q)===JSON.stringify(v),"conditional range mismatch");referenceQueries++;return q};
   const ref=plan(n,w,b,cost,m.initialAssignment,rangeRef,"optimal");
   const stats={};
   for(const mode of ["optimal","width","weight","cheapest"]){
    const s=plan(n,w,b,cost,m.initialAssignment,checked,mode);
    if(mode==="optimal")assert(s.root.value===ref.root.value&&s.root.probe===ref.root.probe,"optimal cost/action mismatch");
    let worst=0,total=0,reads=0;
    for(const x of support){
     const v=bits(x,n),a=s.execute(v);
     assert(a.answer===Number(sum(w.map((z,i)=>z*v[i]))>=b),"incorrect decision");worst=Math.max(worst,a.paid);total+=a.paid;reads+=a.reads;endpointTests++;
    }
    assert(worst===s.root.value,"worst-case accounting mismatch");
    stats[mode]={worst,meanCost:total/support.length,meanReads:reads/support.length,...s.stats()};
   }
   assert(["width","weight","cheapest"].every(x=>stats.optimal.worst<=stats[x].worst),"heuristic beat optimum");
   certifiedNoQuery+=Number(stats.optimal.worst===0);
   optimalBetter+=Number(stats.optimal.worst<Math.min(stats.width.worst,stats.weight.worst,stats.cheapest.worst));
   rows.push({n,family,seed,task:j,support:support.length,B:p.B,...stats})
  }
 }
 const total={};for(const mode of ["optimal","width","weight","cheapest"]){
  total[mode]={worstCostSum:sum(rows.map(r=>r[mode].worst)),meanCostSum:sum(rows.map(r=>r[mode].meanCost)),meanReadsSum:sum(rows.map(r=>r[mode].meanReads)),nodes:sum(rows.map(r=>r[mode].nodes)),branches:sum(rows.map(r=>r[mode].branches)),rangeCalls:sum(rows.map(r=>r[mode].rangeCalls))};
 }
 // At larger dimensions execute only a greedy policy along the generated path.
 const large=[];
 for(const n of [24,48])for(const seed of [45101,45102]){
  const p=build(n,seed,"shift"),m=compile(p),w=Array.from({length:n},()=>Math.floor(p.r()*11)-5),b=sum(w.map((v,i)=>v*p.initial[i])),cost=Array.from({length:n},()=>1+Math.floor(p.r()*5));let a=m.initialAssignment.slice(),reads=0,paid=0;
  for(;;){
   const q=m.range(w,a);assert(q,"truth path infeasible");
   if(q[0]>=b||q[1]<b){assert((q[0]>=b)===(sum(w.map((v,i)=>v*p.truth[i]))>=b),"large incorrect decision");break}
   const candidates=[];
   for(let i=0;i<n;i++)if(a[i]===-1){
    const qs=[0,1].map(v=>{const z=a.slice();z[i]=v;return m.range(w,z)});
    if(qs.some(v=>!v))continue;
    candidates.push({i,score:((q[1]-q[0])-Math.max(...qs.map(v=>v[1]-v[0])))/cost[i]})
   }
   assert(candidates.length,"no query");candidates.sort((a,b)=>b.score-a.score||cost[a.i]-cost[b.i]||a.i-b.i);
   const i=candidates[0].i;a[i]=p.truth[i];paid+=cost[i];reads++;
  }
  large.push({n,seed,reads,paid,...m.stats})
 }
 return {tasks:rows.length,referenceQueries,endpointTests,certifiedNoQuery,optimalBetter,total,large,rows};
}
