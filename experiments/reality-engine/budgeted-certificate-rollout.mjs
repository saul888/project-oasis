import {createJointTracker} from './joint-change-certificates.mjs'
import {pathToFileURL} from 'node:url'

// 053: budgeted one-step minimax rollout of a certified weight policy.
export function experiment053(createTracker=createJointTracker,clock=()=>Date.now()){
 const check=(p,m)=>{if(!p)throw Error(m)},sum=a=>a.reduce((s,x)=>s+x,0);
 const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const bits=(x,n)=>Array.from({length:n},(_,i)=>(x>>i)&1);
 const pop=x=>{let s=0;while(x){x&=x-1;s++}return s};
 const blank=n=>Array.from({length:n},()=>[0,0]);
 const inc=(c,i,y)=>c.map((v,j)=>j===i?v.map((z,k)=>z+Number(k===y)):v);
 const key=c=>c.flat().join(',');
 const modes=['width','weight','rollout','budget16','budget64'];
 const cases=[];let oracleChecks=0,leafChecks=0;
 for(const [n,E] of [[3,0],[3,1],[3,2],[4,1],[5,0]])for(const B of [0,1])for(const seed of [53001,53002,53003,53004,53901,53902,53903,53904]){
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
  // The base policy always chooses highest absolute task weight per price,
  // with a certified stopping rule. Its minimax continuation is an upper bound.
  const ranked=c=>Array.from({length:n},(_,i)=>i).filter(i=>sum(c[i])<limit)
   .sort((i,j)=>Math.abs(w[j])/cost[j]-Math.abs(w[i])/cost[i]||cost[i]-cost[j]||i-j);
  function evaluate(mode){
   const memo=new Map();let queries=0,policyMs=0,terminals=0,decisions=0,aborts=0,changes=0,rolloutComplete=0;
   function step(c){
    let calls=0;const start=clock(),cache=new Map(),values=new Map(),STOP={};
    const budget=mode==='budget16'?16:mode==='budget64'?64:Infinity;
    const query=(x,capped=false)=>{
     const k=key(x);if(!cache.has(k)){
      if(capped&&calls>=budget)throw STOP;
      calls++;cache.set(k,a.noisyRange(w,E,B,x))
     }return cache.get(k)
    };
    const children=(x,i,capped=false)=>[0,1].map(y=>inc(x,i,y)).filter(z=>query(z,capped));
    const q=query(c);check(q,'infeasible policy transcript');
    const finish=(i,kids)=>{policyMs+=clock()-start;queries+=calls;return {q,i,kids,calls}};
    if(done(q))return finish(null,[]);
    const order=ranked(c),fallback=order[0];check(order.length,'policy exhausted');
    let chosen=fallback;
    if(mode==='width'){
     const cand=order.map(i=>({i,score:(q[1]-q[0]-Math.max(...children(c,i).map(x=>{const p=query(x);return p[1]-p[0]})))/cost[i]}));
     cand.sort((x,y)=>y.score-x.score||cost[x.i]-cost[y.i]||x.i-y.i);chosen=cand[0].i
    }else if(mode!=='weight'){
     // Compute fallback policy worst-case cost for each child. Local caches
     // are discarded after this decision, as in a stateless online planner.
     function baseValue(x){
      const k=key(x);if(values.has(k))return values.get(k);
      const p=query(x,true);check(p,'rollout infeasible');
      let v=0;if(!done(p)){const i=ranked(x)[0];check(i!==undefined,'rollout exhausted');v=cost[i]+Math.max(...children(x,i,true).map(baseValue))}
      values.set(k,v);return v
     }
     // A candidate replaces the fallback only after a complete evaluation
     // proves its worst-case base-policy continuation is strictly cheaper.
     // Interrupted estimates are never used.
     try{
      let incumbent=baseValue(c);
      for(const i of order.slice(1)){
       const v=cost[i]+Math.max(...children(c,i,true).map(baseValue));
       if(v<incumbent){incumbent=v;chosen=i}
      }
      rolloutComplete++;
     }catch(e){if(e!==STOP)throw e;aborts++}
     if(chosen!==fallback)changes++;
    }
    // Charge actual feasibility reads separately from the soft planning cap:
    // auditing the selected children can add at most 2 new oracle calls.
    return finish(chosen,children(c,chosen))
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
   return {...root,queries,policyMs,terminals,decisions,aborts,changes,rolloutComplete}
  }
  const results={};for(const m of modes)results[m]=evaluate(m);
  for(const m of ['rollout','budget16','budget64'])check(results[m].worst<=results.weight.worst,'rollout worsened fallback');
  cases.push({split:seed<53900?'development':'second-seed-set',n,E,B,seed,w,b,cost,initial,history,actualErrors:used,actualExcess:extra,worlds:worlds.length,opt:opt.v,optimalNodes:om.size,refMs,...results})
 }
 const fields=['worst','pathCalls','pathReads','queries','policyMs','decisions','terminals','aborts','changes','rolloutComplete'];
 function aggregate(rows){
  return {cases:rows.length,nonterminal:rows.filter(x=>x.opt>0).length,opt:sum(rows.map(x=>x.opt)),totals:Object.fromEntries(modes.map(m=>[m,Object.fromEntries(fields.map(k=>[k,sum(rows.map(x=>x[m][k]))]))])),comparison:Object.fromEntries(modes.map(m=>[m,{wins:rows.filter(x=>x[m].worst<x.weight.worst).length,ties:rows.filter(x=>x[m].worst===x.weight.worst).length,losses:rows.filter(x=>x[m].worst>x.weight.worst).length,optimal:rows.filter(x=>x[m].worst===x.opt).length}]))}
 }
 return {...aggregate(cases),oracleChecks,leafChecks,splits:Object.fromEntries(['development','second-seed-set'].map(s=>[s,aggregate(cases.filter(x=>x.split===s))])),rows:cases}
}
if(typeof process!=='undefined'&&process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)console.log(JSON.stringify(experiment053(),null,2));
