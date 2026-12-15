import {createJointTracker} from './joint-change-certificates.mjs'
import {pathToFileURL} from 'node:url'

// 052: threshold-sensitive ambiguity heuristic, with the same exact stop oracle.
export function experiment052(createTracker=createJointTracker,clock=()=>Date.now()){
 const check=(p,m)=>{if(!p)throw Error(m)},sum=a=>a.reduce((s,x)=>s+x,0);
 const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const bits=(x,n)=>Array.from({length:n},(_,i)=>(x>>i)&1);
 const pop=x=>{let s=0;while(x){x&=x-1;s++}return s};
 const blank=n=>Array.from({length:n},()=>[0,0]);
 const inc=(c,i,y)=>c.map((v,j)=>j===i?v.map((z,k)=>z+Number(k===y)):v);
 const key=c=>c.flat().join(',');
 const modes=['width','threshold','weight','cheap'];
 const cases=[];let oracleChecks=0,leafChecks=0;
 for(const [n,E] of [[3,0],[3,1],[3,2],[4,1],[5,0]])for(const B of [0,1])for(const seed of [52001,52002,52003,52004]){
  const r=rng(seed+n*31+E*97+B*271),N=2**n;
  const initial=Array.from({length:n},()=>Number(r()<.5)),truth=initial.slice(),a=createTracker(initial,E,B);
  let dp=Array.from({length:E+1},()=>Array(N).fill(Infinity));dp[0][sum(initial.map((v,i)=>v<<i))]=0;
  let used=0,extra=0;const history=[];
  for(let t=0;t<3;t++){
   const k=1,l=k+Number(B&&t===1);extra+=l-k;
   const ids=Array.from({length:n},(_,i)=>i);
   for(let j=0;j<l;j++){const q=j+Math.floor(r()*(n-j));[ids[j],ids[q]]=[ids[q],ids[j]];truth[ids[j]]^=1}
   const obs=truth.flatMap((v,i)=>r()<.35?[[i,v]]:[]);
   if(used<E&&obs.length&&t===0&&seed%2===0){obs[0][1]^=1;used++}
   history.push({k,obs});check(a.update(k,obs),'history rejected');
   const next=Array.from({length:E+1},()=>Array(N).fill(Infinity));
   for(let x=0;x<N;x++)for(let y=0;y<N;y++){
    const m=sum(obs.map(([i,v])=>Number(((y>>i)&1)!==v))),d=Math.max(0,pop(x^y)-k);
    for(let e=0;e+m<=E;e++)if(dp[e][x]+d<=B)next[e+m][y]=Math.min(next[e+m][y],dp[e][x]+d)
   }dp=next
  }
  const w=Array.from({length:n},()=>Math.floor(r()*9)-4);
  if(w.every(x=>x===0))w[0]=1;
  const lo=sum(w.map(x=>Math.min(0,x))),hi=sum(w.map(x=>Math.max(0,x)));
  const b=lo+1+Math.floor(r()*(hi-lo)),cost=Array.from({length:n},()=>1+Math.floor(r()*4));
  const worlds=Array.from({length:N},(_,x)=>({bits:bits(x,n),min:dp.findIndex(z=>z[x]<=B)})).filter(x=>x.min>=0).map(x=>({...x,v:sum(x.bits.map((v,i)=>v*w[i]))}));
  const compatible=c=>worlds.filter(x=>x.min+sum(x.bits.map((v,i)=>c[i][1-v]))<=E);
  function explicit(c){const v=compatible(c).map(x=>x.v);return v.length?[Math.min(...v),Math.max(...v)]:null}
  const done=q=>q[0]>=b||q[1]<b;
  const limit=2*E+1;
  // Exact reference uses independently enumerated reachable endpoints, not tracker.
  const rm=new Map(),om=new Map();
  function refRange(c){const k=key(c);if(!rm.has(k))rm.set(k,explicit(c));return rm.get(k)}
  function optimal(c){
   const k=key(c);if(om.has(k))return om.get(k);
   const q=refRange(c);check(q,'reference infeasible');
   if(done(q)){const z={v:0,i:null};om.set(k,z);return z}
   let best={v:Infinity,i:null};
   for(let i=0;i<n;i++)if(sum(c[i])<limit&&cost[i]<=best.v){
    const kids=[0,1].map(y=>inc(c,i,y)).filter(x=>refRange(x));
    const v=cost[i]+Math.max(...kids.map(x=>optimal(x).v));
    if(v<best.v||(v===best.v&&i<best.i))best={v,i}
   }
   check(Number.isFinite(best.v),'reference exhausted');om.set(k,best);return best
  }
  const refStart=clock(),opt=optimal(blank(n)),refMs=clock()-refStart;
  // Potential counts integer score pairs straddling the decision threshold
  // in the enclosing interval; it is not a count of feasible world pairs.
  const potential=q=>Math.max(0,b-q[0])*Math.max(0,q[1]-b+1);
  function evaluate(mode){
   const memo=new Map();let queries=0,policyMs=0,terminals=0,decisions=0;
   function step(c){
    let calls=0;const start=clock();
    const query=x=>{calls++;return a.noisyRange(w,E,B,x)};
    const q=query(c);check(q,'infeasible policy transcript');
    if(done(q)){policyMs+=clock()-start;queries+=calls;return {q,i:null,kids:[],calls}}
    const cand=[];
    for(let i=0;i<n;i++)if(sum(c[i])<limit){
     // Weight/cheap baselines choose without extra range work.
     if(mode==='weight'||mode==='cheap'){
      cand.push({i,score:mode==='weight'?Math.abs(w[i])/cost[i]:-cost[i],tie:0});continue
     }
     const kids=[0,1].map(y=>inc(c,i,y)).map(x=>({x,q:query(x)})).filter(z=>z.q);
     const values=kids.map(z=>mode==='threshold'?potential(z.q):z.q[1]-z.q[0]);
     const current=mode==='threshold'?potential(q):q[1]-q[0];
     cand.push({i,score:(current-Math.max(...values))/cost[i],tie:0,kids:kids.map(z=>z.x)})
    }
    cand.sort((x,y)=>y.score-x.score||cost[x.i]-cost[y.i]||x.i-y.i);
    check(cand.length,'policy exhausted');
    const z=cand[0];
    const kids=z.kids??[0,1].map(y=>inc(c,z.i,y)).filter(x=>query(x));
    policyMs+=clock()-start;queries+=calls;
    return {q,i:z.i,kids,calls}
   }
   function walk(c){
    const k=key(c);if(memo.has(k))return memo.get(k);
    const z=step(c),q=refRange(c);
    check(JSON.stringify(z.q)===JSON.stringify(q),'compressed range mismatch');oracleChecks++;
    if(z.i===null){
     const answer=Number(z.q[0]>=b);
     for(const x of compatible(c)){check(Number(x.v>=b)===answer,'incorrect certificate');leafChecks++}
     terminals++;const v={worst:0,pathCalls:z.calls,pathReads:0};memo.set(k,v);return v
    }
    decisions++;
    const expected=[0,1].map(y=>inc(c,z.i,y)).filter(x=>refRange(x));
    check(JSON.stringify(z.kids)===JSON.stringify(expected),'missing feasible observation');
    const children=z.kids.map(walk);
    const v={worst:cost[z.i]+Math.max(...children.map(x=>x.worst)),pathCalls:z.calls+Math.max(...children.map(x=>x.pathCalls)),pathReads:1+Math.max(...children.map(x=>x.pathReads))};
    memo.set(k,v);return v
   }
   const root=walk(blank(n));check(root.worst>=opt.v,'policy below exact reference');
   return {...root,queries,policyMs,terminals,decisions}
  }
  const results={};for(const m of modes)results[m]=evaluate(m);
  cases.push({n,E,B,seed,w,b,cost,initial,history,actualErrors:used,actualExcess:extra,worlds:worlds.length,opt:opt.v,optimalNodes:om.size,refMs,...results})
 }
 const totals=Object.fromEntries(modes.map(m=>[m,Object.fromEntries(['worst','pathCalls','pathReads','queries','policyMs','decisions','terminals'].map(k=>[k,sum(cases.map(x=>x[m][k]))]))]));
 return {cases:cases.length,nonterminal:cases.filter(x=>x.opt>0).length,oracleChecks,leafChecks,opt:sum(cases.map(x=>x.opt)),totals,comparison:{wins:cases.filter(x=>x.threshold.worst<x.width.worst).length,ties:cases.filter(x=>x.threshold.worst===x.width.worst).length,losses:cases.filter(x=>x.threshold.worst>x.width.worst).length,thresholdOptimal:cases.filter(x=>x.threshold.worst===x.opt).length,widthOptimal:cases.filter(x=>x.width.worst===x.opt).length},rows:cases}
}
if(typeof process!=='undefined'&&process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)console.log(JSON.stringify(experiment052(),null,2));
