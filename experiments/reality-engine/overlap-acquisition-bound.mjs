// Experiment 025: fractional overlap packing bound for costly adaptive observations.
export function experiment025(gripOracle,clock=()=>Date.now()){
 const check=(v,m)=>{if(!v)throw Error(m)},sum=a=>a.reduce((x,y)=>x+y,0),rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const pc=x=>{let a=0;while(x){x&=x-1;a++}return a};
 function make(seed,family,n){
  const r=rng(seed),J=6,raw=Array.from({length:n},()=>.4+r()),z=sum(raw),prior=raw.map(x=>x/z);
  const costs=Array.from({length:J},()=>.025+.075*r()),efforts=[.2,.35,.5,.65,.8,.95];
  let P,L;
  if(family==='grip'){
   const worlds=Array.from({length:n},(_,x)=>({mass:1,gravity:[0,3,0],coefficient:3.3+9*Math.floor(x/2)/Math.max(1,n/2-1)}));
   P=efforts.map(e=>worlds.map((w,x)=>gripOracle(w).probe(e)?(.85+.1*(x%2)):(.15-.1*(x%2))));
   L=[.35,.55,.75,.95,1].map(e=>worlds.map(w=>.18*e+Number(!gripOracle(w).probe(e))));L.push(worlds.map(()=>.43));
  }else{
   const labels=Array.from({length:n},(_,x)=>family==='overlap'?x%2:Math.floor(x/2)%3);
   P=Array.from({length:J},(_,s)=>Array.from({length:n},(_,x)=>{
    if(family==='overlap'){const group=Math.floor(x/2),center=.16+.68*((group*(s+3)+s)%7)/6;return center+(x%2?.035:-.035)}
    if(family==='weak')return .33+.34*r();
    return r()<.5?.08+.08*r():.84+.08*r()
   }));
   const A=1+Math.max(...labels);L=Array.from({length:A},(_,a)=>labels.map((y,x)=>y===a?0:.8+.2*((x+a)%3)));L.push(labels.map(()=>.43));
  }
  return {prior,costs,P,L,J,n,family,seed}
 }
 function terminal(b,L){let value=Infinity,action=null;for(let a=0;a<L.length;a++){let v=0;for(let i=0;i<b.length;i++)v+=b[i]*L[a][i];if(v<value-1e-12){value=v;action=a}}return {value,action}}
 function obs(b,P,s,y){let z=0;const w=b.map((p,x)=>{const t=p*(y?P[s][x]:1-P[s][x]);z+=t;return t});return {z,b:z?w.map(p=>p/z):b}}
 function makeBound(cfg,P,epsilon,stats){
  const {n,J,L,costs}=cfg,base=Array.from({length:n},(_,x)=>Math.min(...L.map(a=>a[x]))),pairs=[],cache=new Map();
  for(let x=0;x<n;x++)for(let y=x+1;y<n;y++){
   const g=Math.min(...L.map(a=>a[x]+a[y]-base[x]-base[y]));
   if(g<=1e-14)continue;
   const overlap=P.map(a=>Math.max(0,1-Math.abs(a[x]-a[y])-2*epsilon));
   pairs.push({x,y,g,overlap});
  }
  function coefficients(mask,depth,forced){
   const key=mask+':'+depth+':'+forced;if(cache.has(key))return cache.get(key);
   const rem=mask^(1<<forced),out=[];
   for(const p of pairs){
    // Relax the common-history continuation to repeated use of remaining sensors.
    // At most depth-1 future steps. Positive costs keep the stop option.
    let d=p.g;
    for(let h=1;h<depth;h++){
     let next=p.g;for(let s=0;s<J;s++)if(rem&(1<<s)){next=Math.min(next,2*costs[s]+p.overlap[s]*d);stats.scalarUpdates++}
     d=next;
    }
    const coefficient=p.overlap[forced]*d;
    if(coefficient>1e-14)out.push({x:p.x,y:p.y,k:coefficient});
   }
   out.sort((a,b)=>b.k-a.k||a.x-b.x||a.y-b.y);cache.set(key,out);return out
  }
  function lower(b,mask,depth,s){
   let value=costs[s];for(let i=0;i<n;i++)value+=b[i]*base[i];
   const residual=b.slice();
   // Fractional packing: split each hypothesis mass among multiple pairs if useful.
   // Greedy produces feasible packing; not claimed optimal.
   for(const e of coefficients(mask,depth,s)){const w=Math.min(residual[e.x],residual[e.y]);if(w>0){value+=w*e.k;residual[e.x]-=w;residual[e.y]-=w}stats.pairVisits++}
   return value
  }
  return {lower,pairs:pairs.length}
 }
 function solve(cfg,P,h,mode,epsilon=0){
  const start=clock(),{J,costs,L,prior}=cfg,stats={branches:0,nodes:0,updates:0,pruned:0,scalarUpdates:0,pairVisits:0,memoHits:0,audits:0,maxExcess:0},memo=new Map();
  const bound=mode==='plain'?null:makeBound(cfg,P,epsilon,stats);
  const rootMask=(1<<J)-1,rootValues=Array(J).fill(null),rootBounds=Array(J).fill(null);
  function dfs(b,mask,d,key,root=false){
   stats.nodes++;if(memo.has(key)){stats.memoHits++;return memo.get(key)}
   let best={...terminal(b,L),probe:null};
   if(d)for(let s=0;s<J;s++)if(mask&(1<<s)){
    const lb=bound?bound.lower(b,mask,d,s):costs[s];
    if(root)rootBounds[s]=lb;
    if(mode!=='audit'&&lb>best.value+1e-10){stats.pruned++;continue}
    stats.branches++;let v=costs[s];
    for(let y=0;y<2;y++){const q=obs(b,P,s,y);stats.updates++;if(q.z)v+=q.z*dfs(q.b,mask^(1<<s),d-1,key+(y+1)*3**s).value}
    if(root)rootValues[s]=v;
    if(mode==='audit'){stats.audits++;stats.maxExcess=Math.max(stats.maxExcess,lb-v);check(lb<=v+1e-9,'pair bound inadmissible')}
    if(v<best.value-1e-11)best={value:v,action:null,probe:s}
   }
   memo.set(key,best);return best
  }
  return {...dfs(prior,rootMask,h,0,true),...stats,rootValues,rootBounds,elapsedMs:clock()-start}
 }
 const rows=[];
 for(const n of [12,24,48])for(const seed of [25101,35101,45101,55101])for(const family of ['overlap','weak','separable','grip'])for(const h of [2,3]){
  const cfg=make(seed,family,n),audit=solve(cfg,cfg.P,h,'audit'),results={};
  for(let rep=0;rep<3;rep++)for(const mode of ((rep+seed+h)%2?['plain','pair']:['pair','plain'])){
   const v=solve(cfg,cfg.P,h,mode);
   check(v.probe===audit.probe&&v.action===audit.action&&Math.abs(v.value-audit.value)<1e-9,'exact result mismatch');
   if(!results[mode])results[mode]={...v,times:[]};
   results[mode].times.push(v.elapsedMs)
  }
  for(const v of Object.values(results))v.elapsedMs=[...v.times].sort((a,b)=>a-b)[1];
  // Root-only certificate under model uncertainty. Current prior, costs and losses are fixed.
  const epsilon=.04,r=rng(seed+5*n+h),shifted=cfg.P.map(a=>a.map(p=>Math.max(0,Math.min(1,p+(2*r()-1)*epsilon))));
  const real=solve(cfg,shifted,h,'audit'),s={scalarUpdates:0,pairVisits:0},rob=makeBound(cfg,cfg.P,epsilon,s),rootMask=(1<<cfg.J)-1;
  const robustBounds=cfg.costs.map((_,j)=>rob.lower(cfg.prior,rootMask,h,j));
  const stop=terminal(cfg.prior,cfg.L).value,pruned=robustBounds.map((v,j)=>v>stop+1e-10?j:null).filter(j=>j!==null);
  const B=Math.max(...cfg.L.flat())+sum([...cfg.costs].sort((a,b)=>b-a).slice(0,h)),eta=1-(1-epsilon)**h;
  const globalBounds=audit.rootBounds.map(v=>v-B*eta),globalPruned=globalBounds.filter(v=>v>stop+1e-10).length;
  for(let j=0;j<cfg.J;j++)check(robustBounds[j]<=real.rootValues[j]+1e-9,'robust root bound failed');
  check(real.probe===null||!pruned.includes(real.probe),'robust prune removed true optimum');
  rows.push({n,seed,family,h,audit,...results,robust:{epsilon,stop,pruned:pruned.length,globalPruned,rootBounds:robustBounds,realForcedValues:real.rootValues,realProbe:real.probe,rootChecks:cfg.J}})
 }
 const totals={};
 for(const family of ['all','overlap','weak','separable','grip'])for(const mode of ['plain','pair']){
  const a=rows.filter(x=>family==='all'||x.family===family),s=k=>sum(a.map(x=>x[mode][k]));
  totals[family+'/'+mode]={cases:a.length,branches:s('branches'),updates:s('updates'),elapsedMs:s('elapsedMs'),pairVisits:s('pairVisits'),scalarUpdates:s('scalarUpdates'),loss:s('value'),pruned:s('pruned')}
 }
 return {cases:rows.length,audits:sum(rows.map(r=>r.audit.audits)),maxExcess:Math.max(...rows.map(r=>r.audit.maxExcess)),robustRootChecks:sum(rows.map(r=>r.robust.rootChecks)),robustPruned:sum(rows.map(r=>r.robust.pruned)),globalPruned:sum(rows.map(r=>r.robust.globalPruned)),totals,rows}
}
