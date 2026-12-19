// Experiment 015: exact finite decision model, not a new learning algorithm.
export function runExperiment(){
 const states=[0,1,2,3],features=[s=>s&1,s=>(s>>1)&1,s=>(s&1)^((s>>1)&1)],sum=x=>x.reduce((a,b)=>a+b,0);
 const prob=(b,k)=>sum(b.map((v,s)=>v*features[k](s)));
 const marginal=b=>{const a=prob(b,0),c=prob(b,1);return [(1-a)*(1-c),a*(1-c),(1-a)*c,a*c]};
 const propagate=(b,t)=>states.map(s=>sum(states.map(x=>b[x]*t[s^x])));
 const observe=(b,k,z,accuracy)=>{const w=b.map((p,s)=>p*(features[k](s)===z?accuracy:1-accuracy)),mass=sum(w);return [mass,mass?w.map(x=>x/mass):b]};
 const zero=()=>({cost:0,fail:0,abstain:0,probe:0,complete:0});
 const add=(a,b,w=1)=>{for(const k of Object.keys(a))a[k]+=w*b[k];return a};
 function solve(cfg,mode){
  const {tasks,t,prior,accuracy,cost,abstain}=cfg;
  let nodes=0;
  const compress=b=>mode==='marginal'?marginal(b):b;
  const advance=(b,i)=>mode==='reset'?propagate(prior,t.map((_,s)=>s===0?1:0)):compress(propagate(b,t));
  function value(b,i,allow,h){
   nodes++;
   if(i>=tasks.length||h<=0)return {v:0,a:'end'};
   const k=tasks[i],future=b=>value(advance(b,i),i+1,true,h-1).v;
   const candidates=[{v:abstain+future(b),a:'abstain'}];
   for(const guess of [0,1]){
    let v=0;for(const z of [0,1]){const [p,post]=observe(b,k,z,1);if(p)v+=p*(Number(z!==guess)+future(compress(post)))}
    candidates.push({v,a:'act'+guess});
   }
   if(allow)for(const j of [0,1,2]){
    let v=cost;for(const z of [0,1]){const [p,post]=observe(b,j,z,accuracy);if(p)v+=p*value(compress(post),i,false,h).v}
    candidates.push({v,a:'probe'+j});
   }
   return candidates.reduce((a,x)=>x.v<a.v-1e-12?x:a);
  }
  const depth=i=>mode==='exact'?tasks.length-i:mode==='lookahead2'?Math.min(2,tasks.length-i):1;
  function evalPolicy(truth,b,i,allow){
   if(i>=tasks.length)return zero();
   const a=value(b,i,allow,depth(i)).a,k=tasks[i],out=zero();
   function next(post,internal){return evalPolicy(propagate(post,t),advance(internal,i),i+1,true)}
   if(a==='abstain'){out.cost+=abstain;out.abstain++;return add(out,next(truth,b))}
   if(a.startsWith('probe')){
    const j=Number(a.at(-1));out.cost+=cost;out.probe++;
    for(const z of [0,1]){const [p,post]=observe(truth,j,z,accuracy),[,internal]=observe(b,j,z,accuracy);if(p)add(out,evalPolicy(post,compress(internal),i,false),p)}
    return out;
   }
   const guess=Number(a.at(-1));
   for(const z of [0,1]){const [p,post]=observe(truth,k,z,1),[,internal]=observe(b,k,z,1);if(!p)continue;const fail=Number(guess!==z);out.cost+=p*fail;out.fail+=p*fail;out.complete+=p*(1-fail);add(out,next(post,compress(internal)),p)}
   return out;
  }
  const initial=compress(prior);
  const prediction=value(initial,0,true,depth(0)).v;
  const result=evalPolicy(prior,initial,0,true);
  if(mode==='exact'&&Math.abs(result.cost-prediction)>1e-9)throw Error('Bellman/evaluator mismatch');
  if(Math.abs(result.complete+result.fail+result.abstain-tasks.length)>1e-9)throw Error('Task accounting mismatch');
  if(Math.abs(result.cost-result.fail-result.abstain*abstain-result.probe*cost)>1e-9)throw Error('Cost mismatch');
  return {...result,decisionNodes:nodes};
 }
 const policies=['exact','lookahead2','myopic','marginal','reset'];
 const scenarios=[];
 // Symmetric priors are stationary under XOR drift only if uniform; reset intentionally forgets all evidence and returns to initial prior.
 for(const [name,prior] of [['uniform',[.25,.25,.25,.25]],['positive-correlation',[.45,.05,.05,.45]],['negative-correlation',[.05,.45,.45,.05]]])
 for(const [drift,t] of [['persistent',[.94,.02,.02,.02]],['coupled',[.70,.05,.05,.20]],['independent',[.64,.16,.16,.04]]])
 for(const tasks of [[0,1,2],[2,0,2],[0,0,1]]){
  const cfg={name,drift,t,prior,tasks,accuracy:.85,cost:.12,abstain:.35};
  const results=Object.fromEntries(policies.map(p=>[p,solve(cfg,p)]));
  for(const p of policies)if(results[p].cost<results.exact.cost-1e-9)throw Error('Policy beats exact reference');
  scenarios.push({cfg,results})
 }
 const totals=Object.fromEntries(policies.map(p=>[p,Object.fromEntries(Object.keys(scenarios[0].results[p]).map(k=>[k,sum(scenarios.map(s=>s.results[p][k]))]))]));
 const counterexample=[{belief:[.5,0,0,.5],marginals:[.5,.5],parityOne:0},{belief:[0,.5,.5,0],marginals:[.5,.5],parityOne:1}];
 for(const x of counterexample)if(prob(x.belief,0)!==.5||prob(x.belief,1)!==.5||prob(x.belief,2)!==x.parityOne)throw Error('Correlation counterexample failed');
 return {scenarios:scenarios.length,taskPositions:scenarios.length*3,totals,counterexample,rows:scenarios};
}
