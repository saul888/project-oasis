// Deterministic decision-region acquisition: exact cost and clairvoyant certificate bound.
export function experiment039(){
 const assert=(v,m)=>{if(!v)throw Error(m)},rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const sum=a=>a.reduce((x,y)=>x+y,0);
 function make(seed,family){
  const r=rng(seed),n=12,J=7,A=4,all=(1<<n)-1;
  const allowed=Array.from({length:n},(_,i)=>family==="triangle"?[3,6,5][i%3]:family==="unique"?1<<(i%4):family==="shared"?1|1<<(i%4):1+Math.floor(r()*15));
  const probes=Array.from({length:J},(_,j)=>Array.from({length:n},(_,i)=>j<4?(family==="impossible"?Math.floor(i/2):i)>>j&1:Number(r()<.5)));
  if(family==="impossible"){for(let j=0;j<J;j++)for(let i=0;i<n;i+=2)probes[j][i+1]=probes[j][i];allowed[0]=1;allowed[1]=2}
  const weights=Array.from({length:n},()=>.5+r()),costs=Array.from({length:J},()=>1+Math.floor(r()*5));
  const weight=Array.from({length:1<<n},(_,s)=>sum(weights.filter((_,i)=>s&(1<<i))));
  const common=Array.from({length:1<<n},(_,s)=>allowed.reduce((a,b,i)=>s&(1<<i)?a&b:a,15));
  const masks=probes.map(a=>sum(a.map((v,i)=>v<<i)));
  return {n,J,A,all,allowed,probes,weights,costs,weight,common,masks};
 }
 function solve(p,mode){
  const {n,J,all,allowed,costs,weight,common,masks}=p;
  const stats={nodes:0,branches:0,pruned:0,subsetChecks:0,memoHits:0};
  const memo=new Map(),certCache=new Map();
  // Given the true hypothesis x, optimistically choose a distinguishing subset
  // as if x were known for free, but require every survivor to share an action.
  function certificate(s,rem,x,forced,strict){
   const key=[s,rem,x,forced,strict].join(":");if(certCache.has(key))return certCache.get(key);
   let best=Infinity;
   for(let sub=rem;;sub=(sub-1)&rem){
    if(forced===null||(sub&(1<<forced))){
     let survivors=s,c=0;
     for(let j=0;j<J;j++)if(sub&(1<<j)){survivors&=masks[j]&(1<<x)?masks[j]:all^masks[j];c+=costs[j]}
     stats.subsetChecks++;
     // Pairwise consistency relaxation is intentionally insufficient for >2 actions.
     let ok=!!common[survivors];
     if(!strict){ok=true;for(let i=0;i<n;i++)if(survivors&(1<<i))for(let k=i+1;k<n;k++)if((survivors&(1<<k))&&!(allowed[i]&allowed[k]))ok=false}
     if(ok)best=Math.min(best,c);
    }
    if(!sub)break;
   }
   certCache.set(key,best);return best
  }
  function bound(s,rem,j,strict){
   let v=0;for(let x=0;x<n;x++)if(s&(1<<x)){const c=certificate(s,rem,x,j,strict);if(!Number.isFinite(c))return Infinity;v+=weight[1<<x]/weight[s]*c}
   return v
  }
  function dfs(s,rem){
   stats.nodes++;if(common[s])return {value:0,probe:null};
   const k=s+":"+rem;if(memo.has(k)){stats.memoHits++;return memo.get(k)}
   let best={value:Infinity,probe:null};
   for(let j=0;j<J;j++)if(rem&(1<<j)){
    const a=s&masks[j],b=s&~masks[j];if(!a||!b)continue;
    const lb=mode==="plain"?costs[j]:bound(s,rem,j,mode==="certificate");
    if(lb>best.value+1e-10||!Number.isFinite(lb)){stats.pruned++;continue}
    stats.branches++;const A=dfs(a,rem^(1<<j)),B=dfs(b,rem^(1<<j));
    const v=costs[j]+(weight[a]*A.value+weight[b]*B.value)/weight[s];
    if(v<best.value-1e-10)best={value:v,probe:j};
   }
   memo.set(k,best);return best
  }
  const root=dfs(all,(1<<J)-1);
  return {...root,...stats};
 }
 const rows=[];
 for(const family of ["triangle","unique","shared","random","impossible"])for(const seed of [3901,3902,3903,3904,3905,3906,3907,3908,3909,3910,3911,3912]){
  const p=make(seed,family),ref=solve(p,"plain"),pair=solve(p,"pair"),cert=solve(p,"certificate");
  for(const v of [pair,cert])assert(v.value===ref.value||Math.abs(v.value-ref.value)<1e-9,"value changed");
  assert(pair.probe===ref.probe&&cert.probe===ref.probe,"first action changed");
  if(family==="impossible")assert(!Number.isFinite(ref.value),"impossible task marked possible");
  if(family==="shared")assert(ref.value===0,"unnecessary knowledge acquisition");
  if(family==="triangle")assert(ref.value>0&&Number.isFinite(ref.value),"triangle must acquire evidence");
  rows.push({family,seed,ref,pair,cert})
 }
 const totals={};
 for(const f of ["all","triangle","unique","shared","random","impossible"]){
  const rs=rows.filter(r=>f==="all"||r.family===f);
  totals[f]={cases:rs.length,impossible:rs.filter(r=>!Number.isFinite(r.ref.value)).length,zeroCost:rs.filter(r=>r.ref.value===0).length};
  for(const m of ["ref","pair","cert"])totals[f][m]={branches:sum(rs.map(r=>r[m].branches)),nodes:sum(rs.map(r=>r[m].nodes)),subsetChecks:sum(rs.map(r=>r[m].subsetChecks)),pruned:sum(rs.map(r=>r[m].pruned))};
 }
 return {cases:rows.length,totals,rows};
}
