// Experiment 024: learned binary sensor likelihoods and finite-horizon model-error audit.
export function experiment024(gripOracle){
 const assert=(x,m)=>{if(!x)throw Error(m)},sum=a=>a.reduce((x,y)=>x+y,0);
 const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const seeds=[24024,34024,44024,54024,64024,74024,84024,94024],K=5,N=12,delta=.05,maxH=3;
 function build(seed,family){
  const r=rng(seed),prior=Array.from({length:N},()=>.1+r()),normal=sum(prior);
  for(let i=0;i<N;i++)prior[i]/=normal;
  const costs=Array.from({length:K},()=>.025+.075*r()),worlds=Array.from({length:N},(_,i)=>({mass:1,gravity:[0,3,0],coefficient:3.5+1.05*Math.floor(i/2),accuracy:i%2?.95:.82}));
  const efforts=[.28,.43,.58,.73,.88];
  let trueP,loss;
  if(family==='grip'){
   trueP=efforts.map(e=>worlds.map(w=>gripOracle(w).probe(e)?w.accuracy:1-w.accuracy));
   loss=[.35,.55,.75,.95,1].map(e=>worlds.map(w=>.2*e+Number(!gripOracle(w).probe(e))));
   loss.push(worlds.map(()=>.45));
  }else{
   const label=Array.from({length:N},(_,i)=>(i^(i>>2))%3);
   trueP=Array.from({length:K},(_,s)=>Array.from({length:N},(_,x)=>((x*(s+1)+((x>>2)&1)*(s+3))%5<2?.15:.85)+.04*(r()-.5)));
   loss=Array.from({length:3},(_,a)=>label.map((v,x)=>a===v?0:.65+.2*((a+x)%3)));loss.push(label.map(()=>.43));
  }
  return {prior,costs,trueP,loss,seed,family}
 }
 function posterior(b,P,s,y){
  const w=b.map((p,x)=>p*(y?P[s][x]:1-P[s][x])),z=sum(w);return {z,b:z?w.map(x=>x/z):b}
 }
 function terminal(b,L){
  let best={value:Infinity,decision:0};
  for(let a=0;a<L.length;a++){const v=sum(b.map((x,i)=>x*L[a][i]));if(v<best.value-1e-11)best={value:v,decision:a}}
  return best
 }
 function planner(cfg,P,h){
  const {prior,loss,costs}=cfg,memo=new Map();
  function rec(b,mask,depth,key){
   if(memo.has(key))return memo.get(key);
   const t=terminal(b,loss);let best={value:t.value,decision:t.decision,sensor:null,children:null};
   if(depth)for(let s=0;s<K;s++)if(mask&(1<<s)){
    if(costs[s]>best.value+1e-10)continue;
    let value=costs[s],children=[];
    for(let y=0;y<2;y++){const p=posterior(b,P,s,y),child=rec(p.b,mask^(1<<s),depth-1,key+(y+1)*3**s);children.push(child);value+=p.z*child.value}
    if(value<best.value-1e-11)best={value,decision:null,sensor:s,children};
   }
   memo.set(key,best);return best;
  }
  return rec(prior,(1<<K)-1,h,0)
 }
 function policyValue(cfg,policy,P){
  function rec(b,p){
   if(p.sensor===null)return sum(b.map((x,i)=>x*cfg.loss[p.decision][i]));
   let v=cfg.costs[p.sensor];
   for(let y=0;y<2;y++){const x=posterior(b,P,p.sensor,y);if(x.z)v+=x.z*rec(x.b,p.children[y])}
   return v;
  }
  return rec(cfg.prior,policy)
 }
 function epsFrom(K,N,samples,delta){return Math.sqrt(Math.log(2*K*N/delta)/(2*samples))}
 function learn(P,samples,seed){
  const r=rng(seed);
  // One nested sequence per sensor-state pair; smoothing prevents zero-likelihood branches.
  return P.map(a=>a.map(p=>{let ones=0;for(let j=0;j<samples;j++)ones+=Number(r()<p);return (ones+.5)/(samples+1)}))
 }
 const rows=[];
 for(const seed of seeds)for(const family of ['grip','nonlinear']){
  const cfg=build(seed,family),maxLoss=Math.max(...cfg.loss.flat()),maxCosts=[...cfg.costs].sort((a,b)=>b-a).slice(0,maxH),B=maxLoss+sum(maxCosts);
  const exact=planner(cfg,cfg.trueP,maxH);
  assert(Math.abs(exact.value-policyValue(cfg,exact,cfg.trueP))<1e-9,'reference policy mismatch');
  for(const samples of [16,64,256,1024]){
   const estimate=learn(cfg.trueP,samples,seed+samples*19+family.length);
   const error=Math.max(...estimate.flatMap((a,j)=>a.map((p,i)=>Math.abs(p-cfg.trueP[j][i]))));
   // Hoeffding on empirical mean, plus conservative maximum smoothing displacement.
   const epsilon=Math.min(1,epsFrom(K,N,samples,delta)+.5/(samples+1));
   const nominal=planner(cfg,estimate,maxH),nominalReal=policyValue(cfg,nominal,cfg.trueP);
   const nominalCheck=policyValue(cfg,nominal,estimate);assert(Math.abs(nominalCheck-nominal.value)<1e-9,'learned policy value mismatch');
   const errorBound=B*(1-(1-error)**maxH),confidenceBound=B*(1-(1-epsilon)**maxH);
   const regret=nominalReal-exact.value;
   assert(regret>=-1e-9&&regret<=2*errorBound+1e-9,'model error regret bound invalid');
   assert(Math.abs(nominalReal-nominal.value)<=errorBound+1e-9,'policy deviation bound invalid');
   if(error<=epsilon)assert(regret<=2*confidenceBound+1e-9,'confidence conditional guarantee failed');
   // Compare with a deliberately changed sensor table after calibration (shift unmodeled).
   // Use a separate exact optimal policy for evaluation; do not retune on shifted truth.
   const shifted=cfg.trueP.map((a,j)=>a.map((p,x)=>j===0||j===1?1-p:p));
   const shiftedOpt=planner(cfg,shifted,maxH),shiftedValue=policyValue(cfg,nominal,shifted);
   const shiftError=Math.max(...estimate.flatMap((a,j)=>a.map((p,i)=>Math.abs(p-shifted[j][i]))));
   const actualShiftBound=B*(1-(1-shiftError)**maxH);
   assert(shiftedValue-shiftedOpt.value<=2*actualShiftBound+1e-9,'shift bound invalid');
   rows.push({seed,family,samples,calibrationReadings:K*N*samples,error,epsilon,confidenceCovered:error<=epsilon,nominalCost:nominal.value,actualCost:nominalReal,optimalCost:exact.value,regret,confidenceRegretBound:2*confidenceBound,realizedModelRegretBound:2*errorBound,shiftError,shiftConfidenceCovered:shiftError<=epsilon,shiftRegret:shiftedValue-shiftedOpt.value,shiftActualRegretBound:2*actualShiftBound,shiftExceedsOldPolicyDeviationBound:Math.abs(shiftedValue-nominal.value)>confidenceBound+1e-9});
  }
 }
 const summary={};
 for(const family of ['all','grip','nonlinear'])for(const samples of [16,64,256,1024]){
  const a=rows.filter(x=>x.samples===samples&&(family==='all'||x.family===family)),avg=k=>sum(a.map(x=>x[k]))/a.length;
  summary[family+'/'+samples]={cases:a.length,calibrationReadings:sum(a.map(x=>x.calibrationReadings)),covered:a.filter(x=>x.confidenceCovered).length,shiftCovered:a.filter(x=>x.shiftConfidenceCovered).length,meanRegret:avg('regret'),meanConfidenceRegretBound:avg('confidenceRegretBound'),meanError:avg('error'),meanEpsilon:avg('epsilon'),meanShiftRegret:avg('shiftRegret'),shiftViolatesOldDeviationBound:a.filter(x=>x.shiftExceedsOldPolicyDeviationBound).length};
 }
 return {cases:rows.length,delta,horizon:maxH,summary,rows}
}
