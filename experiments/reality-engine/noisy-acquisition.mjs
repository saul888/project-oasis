// Exact noisy same-epoch acquisition over joint-change support.
import {createJointTracker} from './joint-change-certificates.mjs'
export function experiment047(createTracker=createJointTracker){
 const check=(x,m)=>{if(!x)throw Error(m)},sum=a=>a.reduce((s,x)=>s+x,0),rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const pc=x=>{let z=0;while(x){x&=x-1;z++}return z};
 function world(n,E,B,seed){
  const r=rng(seed),initial=Array.from({length:n},()=>Number(r()<.5)),truth=initial.slice(),a=createTracker(initial,E,B),N=2**n,h=Array.from({length:N},(_,x)=>pc(x));
  let dp=Array.from({length:E+1},()=>Array(N).fill(Infinity));dp[0][sum(initial.map((v,i)=>v<<i))]=0;
  let excess=0,errors=0;
  for(let t=1;t<=5;t++){
   const k=Math.floor(r()*3),l=Math.min(n,Math.floor(r()*(k+1))+Number(B>excess&&t===3));excess+=Math.max(0,l-k);
   const ids=Array.from({length:n},(_,i)=>i);for(let j=0;j<l;j++){const q=j+Math.floor(r()*(n-j));[ids[j],ids[q]]=[ids[q],ids[j]];truth[ids[j]]^=1}
   const obs=truth.flatMap((v,i)=>r()<.35?[[i,v]]:[]);
   if(errors<E&&obs.length&&r()<.35){obs[0][1]^=1;errors++}
   const next=Array.from({length:E+1},()=>Array(N).fill(Infinity));
   for(let y=0;y<N;y++){
    const m=sum(obs.map(([i,v])=>Number(((y>>i)&1)!==v)));
    for(let e=0;e<=E-m;e++)for(let x=0;x<N;x++)if(dp[e][x]<=B){
     const c=dp[e][x]+Math.max(0,h[x^y]-k);if(c<=B)next[e+m][y]=Math.min(next[e+m][y],c)
    }
   }
   dp=next;check(a.update(k,obs),"history inconsistent");
  }
  const states=Array.from({length:N},(_,x)=>({x,bits:Array.from({length:n},(_,i)=>(x>>i)&1),min:dp.findIndex(z=>z[x]<=B),costs:dp.map(z=>z[x])})).filter(x=>x.min>=0);
  return {a,states,r,truth,errors,excess}
 }
 function explicit(states,w,e,C,counts){
  const v=states.filter(s=>{
   const z=sum(s.bits.map((v,i)=>counts[i][1-v]));
   return s.costs.some((c,j)=>j+z<=e&&c<=C)
  }).map(s=>sum(s.bits.map((v,i)=>v*w[i])));
  return v.length?[Math.min(...v),Math.max(...v)]:null
 }
 const blank=n=>Array.from({length:n},()=>[0,0]),inc=(c,i,v)=>c.map((a,j)=>j===i?a.map((b,y)=>b+Number(y===v)):a);
 let checks=0,cert=0,infeasible=0,truthChecks=0;
 const rows=[];
 for(const n of [3,4,6,8])for(const E of [0,1,2])for(const B of [0,2])for(const seed of [47001,47002,47003]){
  const {a,states,r,truth,errors}=world(n,E,B,seed+n*31+E*17+B*11);
  for(let j=0;j<12;j++){
   const w=Array.from({length:n},()=>Math.floor(r()*11)-5),b=Math.floor(r()*17)-8,c=blank(n);
   for(let z=0,l=Math.floor(r()*(n*3+1));z<l;z++)c[Math.floor(r()*n)][Number(r()<.5)]++;
   for(let e=0;e<=E;e++)for(let C=0;C<=B;C++){
    const q=a.noisyRange(w,e,C,c),p=explicit(states,w,e,C,c);
    check(JSON.stringify(q)===JSON.stringify(p),"noisy DP mismatch");checks++;
    if(!q)infeasible++;else if(q[0]>=b||q[1]<b)cert++;
   }
   const valid=blank(n);let used=errors;
   for(let k=0;k<2*n;k++){const i=Math.floor(r()*n),err=Number(used<E&&r()<.3);used+=err;valid[i][truth[i]^err]++}
   const q=a.noisyRange(w,E,B,valid),v=sum(w.map((x,i)=>x*truth[i]));
   check(q&&q[0]<=v&&v<=q[1],"admissible future readings excluded truth");truthChecks++;
  }
  rows.push({n,E,B,seed,states:states.length,...a.stats()})
 }
 // Exact finite minimax plan over possible noisy readings. All policies receive
 // the same exact stop oracle and may query each coordinate up to 2E+1 times.
 function plan(n,E,w,b,cost,oracle,mode){
  const memo=new Map(),ranges=new Map(),limit=2*E+1;let nodes=0,branches=0;
  const key=c=>c.flat().join(",");
  function get(c){const k=key(c);if(!ranges.has(k))ranges.set(k,oracle(c));return ranges.get(k)}
  function dfs(c){
   const k=key(c);if(memo.has(k))return memo.get(k);nodes++;
   const q=get(c);check(q,"impossible transcript visited");
   if(q[0]>=b||q[1]<b){const a={value:0,answer:Number(q[0]>=b),i:null};memo.set(k,a);return a}
   const candidates=[];
   for(let i=0;i<n;i++)if(sum(c[i])<limit){
    const kids=[0,1].map(y=>inc(c,i,y)).filter(z=>get(z));
    if(!kids.length)continue;
    const width=Math.max(...kids.map(z=>{const p=get(z);return p[1]-p[0]}));
    const score=mode==="width"?((q[1]-q[0])-width)/cost[i]:mode==="weight"?Math.abs(w[i])/cost[i]:-cost[i];
    candidates.push({i,kids,score})
   }
   check(candidates.length,"ambiguous after all repetitions");
   candidates.sort((x,y)=>y.score-x.score||cost[x.i]-cost[y.i]||x.i-y.i);
   let best={value:Infinity,i:null,answer:null};
   for(const z of mode==="optimal"?candidates:candidates.slice(0,1)){
    if(cost[z.i]>best.value)continue;
    branches++;const v=cost[z.i]+Math.max(...z.kids.map(d=>dfs(d).value));
    if(v<best.value||(v===best.value&&z.i<best.i))best={value:v,i:z.i,answer:null};
   }
   memo.set(k,best);return best
  }
  const root=dfs(blank(n));return {root,dfs,stats:()=>({nodes,branches,rangeCalls:ranges.size})}
 }
 const plans=[];let planChecks=0,adversarialLeaves=0,allOptimal=0,improvement=0;
 for(const n of [3,4])for(const seed of [47101,47102,47103,47104,47105,47106]){
  const E=1,B=1,{a,states,r}=world(n,E,B,seed+n*7);
  const w=Array.from({length:n},()=>1+Math.floor(r()*5)),b=Math.ceil(sum(w)/2),cost=Array.from({length:n},()=>1+Math.floor(r()*4));
  const oracle=c=>{const q=a.noisyRange(w,E,B,c),p=explicit(states,w,E,B,c);check(JSON.stringify(q)===JSON.stringify(p),"plan oracle mismatch");planChecks++;return q};
  const ref=plan(n,E,w,b,cost,c=>explicit(states,w,E,B,c),"optimal"),stats={};
  for(const mode of ["optimal","width","weight","cheapest"]){
   const s=plan(n,E,w,b,cost,oracle,mode);
   if(mode==="optimal")check(s.root.value===ref.root.value&&s.root.i===ref.root.i,"minimax mismatch");
   // Enumerate every possible true endpoint and every compatible sequence of lies.
   let worst=0,leaves=0;
   for(const x of states){
    function walk(c,used,paid){
     const z=s.dfs(c);
     if(z.i===null){check(z.answer===Number(sum(w.map((v,i)=>v*x.bits[i]))>=b),"incorrect adversarial leaf");leaves++;worst=Math.max(worst,paid);return}
     for(const y of [0,1]){
      const err=Number(y!==x.bits[z.i]);if(x.min+used+err<=E)walk(inc(c,z.i,y),used+err,paid+cost[z.i])
     }
    }
    walk(blank(n),0,0)
   }
   check(worst===s.root.value,"worst path mismatch");adversarialLeaves+=leaves;
   stats[mode]={worst,leaves,...s.stats()};
  }
  const repeat=(2*E+1)*sum(cost);
  check(stats.optimal.worst<=Math.min(repeat,...["width","weight","cheapest"].map(m=>stats[m].worst)),"optimal exceeds baseline");
  allOptimal+=Number(stats.optimal.worst===0);
  improvement+=Number(stats.optimal.worst<Math.min(...["width","weight","cheapest"].map(m=>stats[m].worst)));
  plans.push({n,seed,states:states.length,w,b,cost,repeat,...stats})
 }
 const totals={};for(const m of ["optimal","width","weight","cheapest"])totals[m]={worst:sum(plans.map(p=>p[m].worst)),nodes:sum(plans.map(p=>p[m].nodes)),rangeCalls:sum(plans.map(p=>p[m].rangeCalls))};
 totals.repeatAll=sum(plans.map(p=>p.repeat));
 // Larger oracle stress only, no explicit-state check.
 const stress=[];
 for(const n of [32,128]){const E=1,B=2,r=rng(47900+n),truth=Array(n).fill(0),a=createTracker(truth,E,B);let spent=0,errors=0;
  for(let t=1;t<=32;t++){
   const k=1,count=k+Number(t===8||t===16),ix=Array.from({length:n},(_,i)=>i);
   for(let j=0;j<count;j++){const z=j+Math.floor(r()*(n-j));[ix[j],ix[z]]=[ix[z],ix[j]];truth[ix[j]]^=1}
   spent+=count-k;const obs=truth.flatMap((v,i)=>r()<.07?[[i,v]]:[]);
   if(t>=16&&!errors&&obs.length){obs[0][1]^=1;errors++}
   check(a.update(k,obs),"stress inconsistent");
  }
  for(let j=0;j<10;j++){
   const w=Array.from({length:n},()=>Math.floor(r()*9)-4),c=blank(n);for(let q=0;q<2*n;q++){const i=Math.floor(r()*n);c[i][truth[i]]++}
   const p=a.noisyRange(w,E,B,c),v=sum(w.map((x,i)=>x*truth[i]));check(p&&p[0]<=v&&v<=p[1],"stress truth excluded");truthChecks++;
  }stress.push({n,E,B,spent,errors,...a.stats()})
 }
 return {histories:rows.length,checks,cert,infeasible,truthChecks,planTasks:plans.length,planChecks,adversarialLeaves,allOptimal,improvement,totals,stress,rows,plans}
}
