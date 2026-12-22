// Experiment 026: degree-capped overlap packing with reusable scalar coefficients.
export function experiment026(gripOracle,clock=()=>Date.now()){
 const check=(v,m)=>{if(!v)throw Error(m)},sum=a=>a.reduce((x,y)=>x+y,0),rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 function make(seed,family,n){
  const r=rng(seed),J=8,prior=Array.from({length:n},()=>.6+.8*r());const z=sum(prior);for(let x=0;x<n;x++)prior[x]/=z;
  const costs=Array.from({length:J},()=>.025+.065*r()),efforts=Array.from({length:J},(_,i)=>.15+.12*i);
  let P,L;
  if(family==='grip'){
   const worlds=Array.from({length:n},(_,x)=>({mass:1,gravity:[0,3,0],coefficient:3.4+9*Math.floor(x/2)/Math.max(1,n/2-1)}));
   P=efforts.map(e=>worlds.map((w,x)=>gripOracle(w).probe(e)?(.86+.08*(x%2)):(.14-.08*(x%2))));
   L=[.35,.55,.75,.95,1].map(e=>worlds.map(w=>.18*e+Number(!gripOracle(w).probe(e))));L.push(worlds.map(()=>.43));
  }else{
   const labels=Array.from({length:n},(_,x)=>family==='separable'?Math.floor(x/2)%3:x%2);
   P=Array.from({length:J},(_,s)=>Array.from({length:n},(_,x)=>{
    if(family==='weak')return .35+.3*r();
    if(family==='overlap'){const group=Math.floor(x/2),center=.16+.68*((group*(s+3)+s)%7)/6;return center+(x%2?.025:-.025)}
    return r()<.5?.08+.08*r():.84+.08*r()
   }));
   L=Array.from({length:1+Math.max(...labels)},(_,a)=>labels.map((y,x)=>y===a?0:.8+.2*((x+a)%3)));L.push(labels.map(()=>.43));
  }return {n,J,prior,costs,P,L}
 }
 function solve(p,h,mode){
  const start=clock(),{n,J,prior,costs,P,L}=p,stats={nodes:0,branches:0,updates:0,memoHits:0,pruned:0,edgesConsidered:0,edgesRetained:0,pairVisits:0,scalarUpdates:0};
  const floor=Array.from({length:n},(_,x)=>Math.min(...L.map(a=>a[x]))),memo=new Map();
  const pairs=[],tables=new Map();
  if(mode!=='plain'){
   const candidates=[];
   for(let x=0;x<n;x++)for(let y=x+1;y<n;y++){
    stats.edgesConsidered++;const g=Math.min(...L.map(a=>a[x]+a[y]-floor[x]-floor[y]));
    if(g<=1e-14)continue;
    const overlap=P.map(a=>1-Math.abs(a[x]-a[y])),score=g*(.5*Math.min(...overlap)+.5*sum(overlap)/J);
    candidates.push({x,y,g,overlap,score});
   }
   candidates.sort((a,b)=>b.score-a.score||a.x-b.x||a.y-b.y);
   // Degree-capped graph is fixed at model construction, independent of posterior outcomes.
   const degree=Array(n).fill(0),cap=mode==='sparse1'?1:3;
   for(const e of candidates)if(degree[e.x]<cap&&degree[e.y]<cap){
    degree[e.x]++;degree[e.y]++;pairs.push(e);
   }
   stats.edgesRetained=pairs.length;
   // Allow all original sensors to be used repeatedly in the relaxation.
   // Precompute depth-and-first-action coefficients, independent of posterior and remaining mask.
   // Because this enlarges the feasible relaxed policy set it can only weaken the bound.
   for(let d=1;d<=h;d++){
    const values=pairs.map(e=>{
     let v=e.g;
     for(let t=1;t<d;t++){
      let next=e.g;for(let s=0;s<J;s++){next=Math.min(next,2*costs[s]+e.overlap[s]*v);stats.scalarUpdates++}v=next;
     }return {e,v};
    });
    for(let s=0;s<J;s++)tables.set(d*J+s,values.map(({e,v})=>({x:e.x,y:e.y,k:e.overlap[s]*v})).sort((a,b)=>b.k-a.k||a.x-b.x||a.y-b.y));
   }
  }
  function terminal(b){
   let value=Infinity,action=null;
   for(let a=0;a<L.length;a++){let z=0;for(let i=0;i<n;i++)z+=b[i]*L[a][i];if(z<value-1e-12){value=z;action=a}}
   return {value,action,probe:null};
  }
  function dfs(b,mask,d,key){
   stats.nodes++;if(memo.has(key)){stats.memoHits++;return memo.get(key)}
   let best=terminal(b);
   if(d){
    let f=0;for(let x=0;x<n;x++)f+=b[x]*floor[x];
    for(let s=0;s<J;s++)if(mask&(1<<s)){
     let lb=costs[s]+f;
     if(lb>best.value+1e-10){stats.pruned++;continue}
     if(mode!=='plain'&&d>=2){
      const residual=b.slice();
      for(const e of tables.get(d*J+s)){
       const w=Math.min(residual[e.x],residual[e.y]);lb+=w*e.k;residual[e.x]-=w;residual[e.y]-=w;stats.pairVisits++;
      }
      if(lb>best.value+1e-10){stats.pruned++;continue}
     }
     stats.branches++;let v=costs[s];
     for(let y=0;y<2;y++){
      const w=new Float64Array(n);let z=0;
      for(let x=0;x<n;x++){w[x]=b[x]*(y?P[s][x]:1-P[s][x]);z+=w[x]}
      for(let x=0;x<n;x++)w[x]/=z;
      stats.updates++;v+=z*dfs(w,mask^(1<<s),d-1,key+(y+1)*3**s).value;
     }
     if(v<best.value-1e-11)best={value:v,action:null,probe:s};
    }
   }
   memo.set(key,best);return best
  }
  return {...dfs(prior,(1<<J)-1,h,0),...stats,elapsedMs:clock()-start};
 }
 const rows=[],modes=['plain','sparse1','sparse3'];
 // New public development seeds and larger horizons. No hidden test or tuning claim.
 for(const n of [24,48])for(const seed of [26031,36031,46031])for(const family of ['weak','overlap','separable','grip'])for(const h of [3,4]){
  const cfg=make(seed,family,n),r={};
  for(let rep=0;rep<3;rep++)for(const mode of ((seed+h+rep)%2?modes:[...modes].reverse())){
   const v=solve(cfg,h,mode);if(!r[mode])r[mode]={...v,times:[]};
   r[mode].times.push(v.elapsedMs);
   check(Math.abs(v.value-r[mode].value)<1e-9,'repeat value mismatch');
  }
  for(const v of Object.values(r)){v.elapsedMs=[...v.times].sort((a,b)=>a-b)[1];check(Math.abs(v.value-r.plain.value)<1e-9&&v.action===r.plain.action&&v.probe===r.plain.probe,'sparse changed optimum')}
  rows.push({n,seed,family,h,...r})
 }
 const totals={};
 for(const family of ['all','weak','overlap','separable','grip'])for(const mode of modes){
  const a=rows.filter(x=>family==='all'||x.family===family),s=k=>sum(a.map(x=>x[mode][k]));
  totals[family+'/'+mode]={cases:a.length,loss:s('value'),branches:s('branches'),elapsedMs:s('elapsedMs'),updates:s('updates'),pairVisits:s('pairVisits'),scalarUpdates:s('scalarUpdates'),edgesConsidered:s('edgesConsidered'),edgesRetained:s('edgesRetained')}
 }
 return {cases:rows.length,repeats:3,totals,rows};
}
