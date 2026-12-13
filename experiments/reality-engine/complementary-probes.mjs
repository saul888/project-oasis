// Experiment 018: exact finite horizon comparison with quotient-space reachability pruning.
export function experiment018(){
 const assert=(v,m)=>{if(!v)throw Error(m)},N=256,n=8,accuracy=.97,probeCost=.03,abstain=.30;
 const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const parity=x=>{let a=0;while(x){a^=1;x&=x-1}return a};
 const bits=Array.from({length:N},(_,m)=>Uint8Array.from({length:N},(_,x)=>parity(x&m)));
 function reduce(b,m){for(let i=n-1;i>=0;i--)if(m&(1<<i))m^=b[i];return m}
 function add(b,m){const next=b.slice();for(let i=n-1;i>=0;i--)if(m&(1<<i)){if(next[i])m^=next[i];else{next[i]=m;break}}return next}
 function reachable(b,task,library,h,stats){
  const q=reduce(b,task);if(!q)return true;
  if(!h)return false;
  const v=[...new Set(library.map(p=>reduce(b,p)))].filter(Boolean);
  // Exact breadth-first quotient syndrome reachability with <=h distinct generators.
  // Repeated generators cannot improve shortest XOR representation.
  let all=new Set([0]),front=[0];
  for(let k=0;k<h;k++){
   const next=[];
   for(const x of front)for(const p of v){stats.reachabilityOps++;const z=x^p;if(z===q)return true;if(!all.has(z)){all.add(z);next.push(z)}}
   front=next;if(!front.length)break
  }
  return false
 }
 function update(b,p,y){
  const w=new Float64Array(N);let z=0;for(let x=0;x<N;x++){w[x]=b[x]*(bits[p][x]===y?accuracy:1-accuracy);z+=w[x]}
  for(let x=0;x<N;x++)w[x]/=z;return [z,w]
 }
 function solve(b,basis,task,library,h,gate){
  const stats={nodes:0,evaluated:0,pruned:0,unreachableNodes:0,reachabilityOps:0,posteriorUpdates:0};
  function dfs(b,s,lib,h){
   stats.nodes++;
   let p=0;for(let x=0;x<N;x++)p+=b[x]*bits[task][x];
   let best={loss:Math.min(p,1-p,abstain),action:null};
   if(h===0||!lib.length)return best;
   if(gate&&!reachable(s,task,lib,h,stats)){stats.unreachableNodes++;return best}
   for(const m of lib){
    const rest=lib.filter(x=>x!==m),next=add(s,m);
    if(gate&&!reachable(next,task,rest,h-1,stats)){stats.pruned++;continue}
    stats.evaluated++;
    let loss=probeCost;
    for(let y=0;y<2;y++){
     const [z,post]=update(b,m,y);stats.posteriorUpdates++;
     loss+=z*dfs(post,next,rest,h-1).loss
    }
    if(loss<best.loss-1e-11)best={loss,action:m};
   }
   return best;
  }
  return {...dfs(b,basis,library,h),...stats}
 }
 const rows=[];
 for(const seed of [18018,28018,38018,48018,58018,68018,78018,88018]){
  const r=rng(seed),basis=Array.from({length:n},(_,i)=>1<<i);
  // Invertible re-labeling prevents dependence on coordinate identities.
  for(let i=0;i<5*n;i++){const a=Math.floor(r()*n),b=Math.floor(r()*n);if(a!==b)basis[a]^=basis[b]}
  const a=add(add(Array(n).fill(0),basis[0]),basis[1]);
  const hidden=Math.floor(r()*N);
  let initial=new Float64Array(N).fill(1/N);
  for(const p of [basis[0],basis[1]]){
   const y=bits[p][hidden]^(r()<accuracy?0:1);initial=update(initial,p,y)[1]
  }
  for(const family of ['pair-synergy','triple-synergy','unreachable','in-span','random']){
   const task=family==='pair-synergy'?basis[2]^basis[3]:family==='triple-synergy'?basis[2]^basis[3]^basis[4]:family==='unreachable'?basis[5]^basis[2]:family==='in-span'?basis[0]^basis[1]:1+Math.floor(r()*255);
   let set=new Set([basis[2],basis[3],basis[4],basis[6],basis[7],basis[0],basis[1]]);
   if(family==='random')while(set.size<12)set.add(1+Math.floor(r()*255));
   else for(const m of [basis[6]^basis[7],basis[0]^basis[6],basis[1]^basis[7],basis[0]^basis[1]^basis[6]])set.add(m);
   set.delete(task);
   const lib=[...set].sort((x,y)=>x-y);
   for(const h of [1,2,3]){
    const exact=solve(initial,a,task,lib,h,false),gated=solve(initial,a,task,lib,h,true);
    assert(Math.abs(exact.loss-gated.loss)<1e-9&&exact.action===gated.action,'gate changed optimum');
    if(family==='pair-synergy'&&h===1)assert(exact.action===null,'single probe unexpectedly informative');
    if(family==='pair-synergy'&&h===2)assert(exact.loss<abstain-.01,'pair did not recover');
    if(family==='triple-synergy'&&h<=2)assert(exact.action===null,'short horizon unexpectedly informative');
    if(family==='triple-synergy'&&h===3)assert(exact.loss<abstain-.01,'triple did not recover');
    if(family==='unreachable')assert(exact.action===null,'unreachable task recovered');
    rows.push({seed,family,h,task,library:lib.length,exact,gated});
   }
  }
 }
 const summary={};
 for(const row of rows){
  const k=row.family+'/'+row.h,s=summary[k]??={cases:0,exactLoss:0,gatedLoss:0,exactNodes:0,gatedNodes:0,exactEvaluated:0,gatedEvaluated:0,pruned:0,reachabilityOps:0,selected:0};
  s.cases++;s.exactLoss+=row.exact.loss;s.gatedLoss+=row.gated.loss;s.exactNodes+=row.exact.nodes;s.gatedNodes+=row.gated.nodes;s.exactEvaluated+=row.exact.evaluated;s.gatedEvaluated+=row.gated.evaluated;s.pruned+=row.gated.pruned;s.reachabilityOps+=row.gated.reachabilityOps;s.selected+=Number(row.gated.action!==null)
 }
 return {n,accuracy,probeCost,abstain,cases:rows.length,summary,rows};
}
