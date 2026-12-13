// Experiment 019: model-uncertain reachability screening, finite hyperstate reference.
export function experiment019(){
 const assert=(v,m)=>{if(!v)throw Error(m)},N=64,n=6,accuracy=.97,probeCost=.015,abstain=.48;
 const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const parity=x=>{let a=0;while(x){a^=1;x&=x-1}return a};
 const bits=Array.from({length:N},(_,m)=>Uint8Array.from({length:N},(_,x)=>parity(x&m)));
 function reduce(b,m){for(let i=n-1;i>=0;i--)if(m&(1<<i))m^=b[i];return m}
 function add(b,m){const next=b.slice();for(let i=n-1;i>=0;i--)if(m&(1<<i)){if(next[i])m^=next[i];else{next[i]=m;break}}return next}
 function reachable(b,q,lib,h,stats){
  q=reduce(b,q);if(!q)return true;if(!h)return false;
  const v=[...new Set(lib.map(x=>reduce(b,x)))].filter(Boolean),all=new Set([0]);let front=[0];
  for(let k=0;k<h;k++){const next=[];for(const x of front)for(const m of v){stats.reachabilityOps++;const z=x^m;if(z===q)return true;if(!all.has(z)){all.add(z);next.push(z)}}front=next;if(!front.length)break}
  return false
 }
 function update(b,maps,p,y){
  const w=new Float64Array(2*N);let z=0;
  for(let model=0;model<2;model++)for(let x=0;x<N;x++){const i=model*N+x;w[i]=b[i]*(bits[maps[model][p]][x]===y?accuracy:1-accuracy);z+=w[i]}
  for(let i=0;i<w.length;i++)w[i]/=z;return [z,w]
 }
 function mass(b){let m=0;for(let x=0;x<N;x++)m+=b[x];return m}
 function solve(initial,maps,bases,task,lib,h,mode){
  const stats={nodes:0,evaluated:0,pruned:0,unreachableNodes:0,reachabilityOps:0,posteriorUpdates:0};
  function possible(b,s,lib,h){
   if(mode==='full')return true;
   const weight=mass(b),models=mode==='map'?[weight>=.5?0:1]:[0,1];
   // For the union gate keep even arbitrarily small positive model mass. Never threshold.
   return models.some(m=>reachable(s[m],task,lib.map(p=>maps[m][p]),h,stats))
  }
  function dfs(b,s,lib,h){
   stats.nodes++;let p=0;for(let x=0;x<N;x++)p+=(b[x]+b[N+x])*bits[task][x];
   let best={loss:Math.min(p,1-p,abstain),action:null};
   if(!h||!lib.length)return best;
   if(!possible(b,s,lib,h)){stats.unreachableNodes++;return best}
   for(const p of lib){
    const rest=lib.filter(x=>x!==p),next=s.map((b,m)=>add(b,maps[m][p]));
    // Only union gate is justified before outcomes, since MAP identity could change.
    if(mode==='union'&&!possible(b,next,rest,h-1)){stats.pruned++;continue}
    stats.evaluated++;let loss=probeCost;
    for(let y=0;y<2;y++){const [z,post]=update(b,maps,p,y);stats.posteriorUpdates++;loss+=z*dfs(post,next,rest,h-1).loss}
    if(loss<best.loss-1e-11)best={loss,action:p}
   }
   return best
  }
  return {...dfs(initial,bases,lib,h),...stats}
 }
 const rows=[];
 for(const seed of [19019,29019,39019,49019,59019,69019,79019,89019]){
  const r=rng(seed),v=Array.from({length:n},(_,i)=>1<<i);
  for(let k=0;k<5*n;k++){const a=Math.floor(r()*n),b=Math.floor(r()*n);if(a!==b)v[a]^=v[b]}
  for(const family of ['minority-reachable','both-unreachable','both-reachable','model-diagnostic','random']){
   const task=v[3]^v[4],base=[v[0],v[1],v[2],v[0]^v[1],v[1]^v[2],v[5],v[2]^v[5]];
   let maps=[base.slice(),base.slice()];
   if(family==='minority-reachable'||family==='both-reachable'){maps[1][0]=v[3];maps[1][1]=v[4];if(family==='both-reachable'){maps[0][0]=v[3];maps[0][1]=v[4]}}
   if(family==='model-diagnostic'){maps[1][0]=task;maps[1][1]=v[0];maps[0][1]=v[0]}
   if(family==='random')maps=maps.map(a=>a.map(()=>1+Math.floor(r()*63)));
   const weights=[.56,.44]; // posterior after a noisy model-only calibration with equal model prior.
   let b=new Float64Array(2*N);for(let m=0;m<2;m++)for(let x=0;x<N;x++)b[m*N+x]=weights[m]/N;
   let bases=[Array(n).fill(0),Array(n).fill(0)];
   const history=family==='model-diagnostic'?[0,1]:[6];
   const truthModel=r()<weights[0]?0:1,truth=Math.floor(r()*N);
   for(const s of history){const y=bits[maps[truthModel][s]][truth]^(r()<accuracy?0:1);b=update(b,maps,s,y)[1];bases=bases.map((a,m)=>add(a,maps[m][s]))}
   const lib=Array.from({length:7},(_,i)=>i).filter(i=>!history.includes(i));
   for(const h of [1,2,3]){
    const full=solve(b,maps,bases,task,lib,h,'full'),union=solve(b,maps,bases,task,lib,h,'union'),map=solve(b,maps,bases,task,lib,h,'map');
    assert(Math.abs(full.loss-union.loss)<1e-9&&full.action===union.action,'union changed optimum');
    assert(map.loss>=full.loss-1e-9,'heuristic better than optimum');
    if(family==='minority-reachable'&&h>=2){assert(full.action!==null&&map.action===null,'missing minority failure');assert(map.loss>full.loss+.05,'minority regret too small')}
    if(family==='both-unreachable')assert(full.action===null,'impossible task solved');
    rows.push({seed,family,h,task,maps,initialModelWeight:mass(b),full,union,map})
   }
  }
 }
 const summary={};
 for(const row of rows){
  const k=row.family+'/'+row.h,s=summary[k]??={cases:0,fullLoss:0,unionLoss:0,mapLoss:0,fullNodes:0,unionNodes:0,mapNodes:0,fullEvaluated:0,unionEvaluated:0,mapEvaluated:0,unionReachabilityOps:0,mapRegret:0,unionSelected:0,mapSelected:0};
  s.cases++;for(const key of ['full','union','map']){s[key+'Loss']+=row[key].loss;s[key+'Nodes']+=row[key].nodes;s[key+'Evaluated']+=row[key].evaluated} 
  s.unionReachabilityOps+=row.union.reachabilityOps;s.mapRegret+=row.map.loss-row.full.loss;s.unionSelected+=Number(row.union.action!==null);s.mapSelected+=Number(row.map.action!==null);
 }
 return {n,accuracy,probeCost,abstain,cases:rows.length,summary,rows};
}
