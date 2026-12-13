// Experiment 020: posterior-weighted minimum-cost reachability bound for exact active acquisition.
export function experiment020(){
 const assert=(v,m)=>{if(!v)throw Error(m)},n=6,N=64,M=4,abstain=.42;
 const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const parity=x=>{let a=0;while(x){a^=1;x&=x-1}return a};
 const bits=Array.from({length:N},(_,m)=>Uint8Array.from({length:N},(_,x)=>parity(x&m)));
 function reduce(b,m){for(let i=n-1;i>=0;i--)if(m&(1<<i))m^=b[i];return m}
 function add(b,m){const next=b.slice();for(let i=n-1;i>=0;i--)if(m&(1<<i)){if(next[i])m^=next[i];else{next[i]=m;break}}return next}
 function distance(b,q,lib,h,stats){
  q=reduce(b,q);if(!q)return 0;if(!h)return Infinity;
  const v=[...new Set(lib.map(x=>reduce(b,x)))].filter(Boolean),all=new Set([0]);let front=[0];
  for(let k=1;k<=h;k++){const next=[];for(const x of front)for(const m of v){stats.reachabilityOps++;const z=x^m;if(z===q)return k;if(!all.has(z)){all.add(z);next.push(z)}}front=next;if(!front.length)break}
  return Infinity
 }
 function weights(b){return Array.from({length:M},(_,m)=>{let p=0;for(let x=0;x<N;x++)p+=b[m*N+x];return p})}
 function update(b,maps,p,y,accuracy){
  const w=new Float64Array(M*N);let z=0;
  for(let m=0;m<M;m++)for(let x=0;x<N;x++){const i=m*N+x;w[i]=b[i]*(bits[maps[m][p]][x]===y?accuracy:1-accuracy);z+=w[i]}
  for(let i=0;i<w.length;i++)w[i]/=z;return [z,w]
 }
 function solve(cfg,mode){
  const {initial,maps,bases,task,lib,h,cost,accuracy}=cfg;
  const stats={nodes:0,evaluated:0,posteriorUpdates:0,reachabilityOps:0,pruned:0,costPruned:0,boundChecks:0,maxBoundExcess:0};
  // Cache structural distances across observation outcomes. Model posterior weights
  // are deliberately not cached: they change with actual observations.
  const cache=new Map();
  function distances(s,lib,h){
   const k=JSON.stringify([s,lib,h]);if(cache.has(k))return cache.get(k);
   const d=s.map((b,m)=>distance(b,task,lib.map(p=>maps[m][p]),h,stats));cache.set(k,d);return d
  }
  function dfs(b,s,lib,h){
   stats.nodes++;let p=0;for(let m=0;m<M;m++)for(let x=0;x<N;x++)p+=b[m*N+x]*bits[task][x];
   let best={loss:Math.min(p,1-p,abstain),action:null};
   if(!h||!lib.length)return best;
   const w=weights(b);
   for(const probe of lib){
    const rest=lib.filter(x=>x!==probe),next=s.map((b,m)=>add(b,maps[m][probe]));
    if(mode!=='full'&&cost>best.loss+1e-10){stats.costPruned++;continue}
    let lb=0;
    if(mode==='union'||mode==='weighted'||mode==='audit'){
     const d=distances(next,rest,h-1);
     if(mode==='union'&&d.every(x=>!Number.isFinite(x))){stats.pruned++;continue}
     // Relaxation: reveal the model for free; information cannot arrive before
     // the minimum number of probes needed to reach the target's parity.
     lb=cost+w.reduce((a,x,m)=>a+x*Math.min(abstain,d[m]*cost),0);
     if(mode==='weighted'&&lb>best.loss+1e-10){stats.pruned++;continue}
    }
    stats.evaluated++;let loss=cost;
    for(let y=0;y<2;y++){const [z,post]=update(b,maps,probe,y,accuracy);stats.posteriorUpdates++;loss+=z*dfs(post,next,rest,h-1).loss}
    if(mode==='audit'){
     stats.boundChecks++;stats.maxBoundExcess=Math.max(stats.maxBoundExcess,lb-loss);
     assert(lb<=loss+1e-9,'inadmissible structural bound');
    }
    if(loss<best.loss-1e-11)best={loss,action:probe}
   }
   return best
  }
  return {...dfs(initial,bases,lib,h),...stats,structuralCacheEntries:cache.size}
 }
 const rows=[];
 for(const seed of [20020,30020,40020,50020,60020,70020,80020,90020]){
  const r=rng(seed),v=Array.from({length:n},(_,i)=>1<<i);
  for(let k=0;k<5*n;k++){const a=Math.floor(r()*n),b=Math.floor(r()*n);if(a!==b)v[a]^=v[b]}
  const task=v[3]^v[4],base=[v[0],v[1],v[2],v[0]^v[1],v[1]^v[2],v[5],v[2]^v[5]];
  for(const family of ['rare-reachable','mixed-reachable','all-reachable','already-informed','random']){
   const maps=Array.from({length:M},()=>base.slice());
   if(family==='rare-reachable') {maps[3][0]=v[3];maps[3][1]=v[4]}
   if(family==='mixed-reachable'){for(const m of [1,3]){maps[m][0]=v[3];maps[m][1]=v[4]}}
   if(family==='all-reachable'){for(const a of maps){a[0]=v[3];a[1]=v[4]}}
   if(family==='already-informed'){for(const a of maps){a[6]=task}}
   if(family==='random'){for(const a of maps)for(let j=0;j<a.length;j++)a[j]=1+Math.floor(r()*63)}
   // Posterior model weights after a model-only noisy calibration; finite support.
   const prior=[.52,.28,.16,.04],accuracy=.90+.08*r();
   let initial=new Float64Array(M*N);for(let m=0;m<M;m++)for(let x=0;x<N;x++)initial[m*N+x]=prior[m]/N;
   const trueModel=(()=>{let z=r();for(let m=0;m<M;m++){z-=prior[m];if(z<=0)return m}return M-1})();
   const truth=Math.floor(r()*N),y=bits[maps[trueModel][6]][truth]^(r()<accuracy?0:1);
   initial=update(initial,maps,6,y,accuracy)[1];const bases=maps.map(a=>add(Array(n).fill(0),a[6])),lib=[0,1,2,3,4,5];
   for(const cost of [.012,.045,.12])for(const h of [2,3]){
    const cfg={initial,maps,bases,task,lib,h,cost,accuracy};
    const full=solve(cfg,'audit'),plain=solve(cfg,'cost-only'),union=solve(cfg,'union'),weighted=solve(cfg,'weighted');
    for(const v of [plain,union,weighted])assert(Math.abs(v.loss-full.loss)<1e-9&&v.action===full.action,'pruning changed exact decision');
    rows.push({seed,family,h,cost,accuracy,modelWeights:weights(initial),full,plain,union,weighted})
   }
  }
 }
 const summary={};let boundChecks=0,maxBoundExcess=0;
 for(const row of rows){
  const k=row.family+'/'+row.cost+'/'+row.h,s=summary[k]??={cases:0,loss:0,fullNodes:0,plainNodes:0,unionNodes:0,weightedNodes:0,plainEvaluated:0,unionEvaluated:0,weightedEvaluated:0,unionOps:0,weightedOps:0,weightedPruned:0,selected:0};
  s.cases++;s.loss+=row.full.loss;for(const key of ['full','plain','union','weighted'])s[key+'Nodes']+=row[key].nodes;
  for(const key of ['plain','union','weighted'])s[key+'Evaluated']+=row[key].evaluated;
  s.unionOps+=row.union.reachabilityOps;s.weightedOps+=row.weighted.reachabilityOps;s.weightedPruned+=row.weighted.pruned;s.selected+=Number(row.weighted.action!==null);
  boundChecks+=row.full.boundChecks;maxBoundExcess=Math.max(maxBoundExcess,row.full.maxBoundExcess)
 }
 const totals={};for(const k of ['full','plain','union','weighted'])totals[k]={nodes:rows.reduce((s,r)=>s+r[k].nodes,0),evaluated:rows.reduce((s,r)=>s+r[k].evaluated,0),posteriorUpdates:rows.reduce((s,r)=>s+r[k].posteriorUpdates,0),reachabilityOps:rows.reduce((s,r)=>s+r[k].reachabilityOps,0),loss:rows.reduce((s,r)=>s+r[k].loss,0)};
 assert(totals.weighted.evaluated<totals.union.evaluated,'weighted bound no pruning benefit');
 return {n,M,abstain,cases:rows.length,boundChecks,maxBoundExcess,totals,summary,rows};
}
