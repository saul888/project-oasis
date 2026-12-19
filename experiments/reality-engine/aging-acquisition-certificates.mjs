// Experiment 027: aging confidence intervals for task-specific root acquisition certificates.
export function experiment027(){
 const assert=(x,m)=>{if(!x)throw Error(m)},sum=a=>a.reduce((x,y)=>x+y,0),rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const N=12,J=6,T=12,h=3,m=1024,delta=.05,rho=.012;
 const radius=Math.sqrt(Math.log(2*N*J*T/delta)/(2*m));
 const clip=x=>Math.max(0,Math.min(1,x));
 const modes=['full-refresh','selective-refresh','age-only','ignore-age'];
 function build(seed,family){
  const r=rng(seed),w=Array.from({length:N},()=>.8+.4*r()),z=sum(w),prior=w.map(x=>x/z);
  const costs=[.09,.115,.14,.165,.19,.215].map(c=>c+.012*(r()-.5));
  let P=Array.from({length:J},(_,j)=>Array.from({length:N},(_,x)=>{
   const g=Math.floor(x/2),center=.30+.4*((g*(j+2)+j)%7)/6;
   return family==='mixed'&&j===0?(x%2?.88:.12):center+(x%2?.025:-.025);
  }));
  const tables=[],samples=[];
  for(let t=0;t<T;t++){
   if(t)P=P.map(a=>a.map(p=>clip(p+rho*(2*r()-1))));
   tables.push(P.map(a=>a.slice()));
   // Every possible calibration sample is generated independently of the policies.
   // The evaluator reveals a row only when a policy explicitly purchases calibration.
   samples.push(P.map(a=>a.map(p=>{let n=0;for(let k=0;k<m;k++)n+=Number(r()<p);return n/m})));
  }
  const tasks=[Array.from({length:N},(_,x)=>x%2),Array.from({length:N},(_,x)=>Math.floor(x/2)%2)];
  return {prior,costs,tables,samples,tasks}
 }
 function cert(cfg,cache,t,task,ignoreAge=false){
  const L=[task.map(x=>x===0?0:1),task.map(x=>x===1?0:1),task.map(()=>.45)],stop=Math.min(...L.map(a=>sum(a.map((v,x)=>v*cfg.prior[x]))));
  const interval=cache.map(e=>e.p.map(p=>{const d=radius+(ignoreAge?0:rho*(t-e.t));return [clip(p-d),clip(p+d)]}));
  const candidates=[];
  for(let x=0;x<N;x++)for(let y=x+1;y<N;y++)if(task[x]!==task[y]){
   const o=interval.map(a=>Math.max(0,1-Math.max(Math.abs(a[x][0]-a[y][1]),Math.abs(a[x][1]-a[y][0]))));
   let d=.9;for(let k=1;k<h;k++)d=Math.min(.9,...o.map((v,j)=>2*cfg.costs[j]+v*d));
   candidates.push({x,y,o,d});
  }
  const bounds=cfg.costs.map((c,j)=>{
   const residual=cfg.prior.slice();let v=c;
   const edges=candidates.map(e=>({x:e.x,y:e.y,k:e.o[j]*e.d})).sort((a,b)=>b.k-a.k||a.x-b.x||a.y-b.y);
   for(const e of edges){const w=Math.min(residual[e.x],residual[e.y]);residual[e.x]-=w;residual[e.y]-=w;v+=w*e.k}return v;
  });
  return {bounds,stop,pruned:bounds.map((v,j)=>v>stop+1e-10?j:null).filter(j=>j!==null),interval}
 }
 function exact(cfg,P,task){
  const L=[task.map(x=>Number(x!==0)),task.map(x=>Number(x!==1)),task.map(()=>.45)],memo=new Map(),root=[];
  function rec(b,mask,d,key,isRoot){
   if(memo.has(key))return memo.get(key);
   let best={v:Math.min(...L.map(a=>sum(a.map((x,i)=>x*b[i])))),probe:null};
   if(d)for(let j=0;j<J;j++)if(mask&(1<<j)){
    let v=cfg.costs[j];
    for(let y=0;y<2;y++){
     const w=b.map((p,x)=>p*(y?P[j][x]:1-P[j][x])),z=sum(w);
     if(z)v+=z*rec(w.map(x=>x/z),mask^(1<<j),d-1,key+(y+1)*3**j,false).v;
    }
    if(isRoot)root[j]=v;
    if(v<best.v-1e-11)best={v,probe:j};
   }
   memo.set(key,best);return best
  }
  return {...rec(cfg.prior,(1<<J)-1,h,0,true),root};
 }
 const rows=[];
 for(const seed of [27011,37011,47011,57011,67011,77011])for(const family of ['weak','mixed']){
  const cfg=build(seed,family),cache=Object.fromEntries(modes.map(x=>[x,[]])),remember=[new Set(),new Set()];
  let allSamplesCovered=true;
  for(let t=0;t<T;t++)for(let j=0;j<J;j++)for(let x=0;x<N;x++)if(Math.abs(cfg.samples[t][j][x]-cfg.tables[t][j][x])>radius+1e-12)allSamplesCovered=false;
  for(let t=0;t<T;t++){
   const taskId=Math.floor(t/3)%2,task=cfg.tasks[taskId],ref=exact(cfg,cfg.tables[t],task);
   for(const mode of modes){
    let readings=0;
    const refresh=j=>{cache[mode][j]={p:cfg.samples[t][j].slice(),t};readings+=m*N};
    if(t===0||mode==='full-refresh')for(let j=0;j<J;j++)refresh(j);
    let z=cert(cfg,cache[mode],t,task,mode==='ignore-age');
    if(mode==='selective-refresh'&&t){
     // Only refresh expired previously certified first probes, at most two sensors per epoch.
     // Current task and calibration records are the only inputs, not true likelihoods.
     const lost=[...remember[taskId]].filter(j=>!z.pruned.includes(j)&&cache[mode][j].t<t).sort((a,b)=>cache[mode][a].t-cache[mode][b].t||a-b).slice(0,2);
     for(const j of lost)refresh(j);
     z=cert(cfg,cache[mode],t,task);
    }
    if(mode==='selective-refresh')for(const j of z.pruned)remember[taskId].add(j);
    const covered=cfg.tables[t].every((a,j)=>a.every((p,x)=>p>=z.interval[j][x][0]-1e-12&&p<=z.interval[j][x][1]+1e-12));
    const violations=z.bounds.filter((v,j)=>v>ref.root[j]+1e-9).length,falsePrunes=z.pruned.filter(j=>ref.root[j]<z.stop-1e-9).length;
    if(mode!=='ignore-age'&&allSamplesCovered)assert(covered,'valid aged interval lost coverage');
    if(covered){assert(!violations,'covered certificate violation');assert(!falsePrunes,'covered false prune')}
    rows.push({seed,family,t,taskId,mode,readings,covered,allSamplesCovered,pruned:z.pruned.length,violations,falsePrunes,optimalProbe:ref.probe,stop:z.stop});
   }
  }
 }
 const totals={};for(const mode of modes){
  const r=rows.filter(x=>x.mode===mode);
  totals[mode]={epochs:r.length,readings:sum(r.map(x=>x.readings)),certified:sum(r.map(x=>x.pruned)),covered:r.filter(x=>x.covered).length,falsePrunes:sum(r.map(x=>x.falsePrunes)),violations:sum(r.map(x=>x.violations)),fullyCoveredSequences:r.filter(x=>x.t===0&&x.allSamplesCovered).length};
 }
 return {sequences:12,epochs:T,states:N,sensors:J,calibrationSamplesPerRow:m,confidenceRadius:radius,delta,rho,h,totals,rows};
}
