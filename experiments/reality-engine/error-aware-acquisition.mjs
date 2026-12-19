import {createJointTracker} from './joint-change-certificates.mjs'
import {pathToFileURL} from 'node:url'

// Min total historical + diagnostic errors conditional on each endpoint bit.
// All prefix flip constraints shared with the nested quota tracker.
export function marginalErrors(snapshot,E,B,counts,stats={transitions:0}){
 const {n,t,r,s,branches}=snapshot,order=Array.from({length:n},(_,i)=>i).sort((a,b)=>r[b]-r[a]||a-b);
 const out=Array.from({length:n},()=>[Infinity,Infinity]);
 for(const b of branches){
  if(b.e>E||b.d>B)continue;
  const cap=Array(n+1).fill(n);
  for(let j=0;j<s.length;j++){const len=r.filter(x=>x>=s[j]).length;cap[len]=Math.min(cap[len],b.q[j]+B-b.d)}
  if(cap[0]<0)continue;
  const F=Array.from({length:n+1},()=>Array(n+1).fill(Infinity)),G=Array.from({length:n+1},()=>Array(n+1).fill(Infinity));
  F[0][0]=0;
  const flips=j=>r[order[j]]===t+1?[0]:[0,1];
  for(let j=0;j<n;j++)for(let k=0;k<=j;k++)if(Number.isFinite(F[j][k]))for(const z of flips(j)){
   if(k+z>cap[j+1])continue;const i=order[j],v=b.last[i]^z;stats.transitions++;
   F[j+1][k+z]=Math.min(F[j+1][k+z],F[j][k]+counts[i][1-v])
  }
  for(let k=0;k<=Math.min(n,cap[n]);k++)G[n][k]=0;
  for(let j=n-1;j>=0;j--)for(let k=0;k<=Math.min(j,cap[j]);k++)for(const z of flips(j)){
   if(k+z>cap[j+1])continue;const i=order[j],v=b.last[i]^z;stats.transitions++;
   G[j][k]=Math.min(G[j][k],counts[i][1-v]+G[j+1][k+z])
  }
  for(let j=0;j<n;j++)for(let k=0;k<=j;k++)if(Number.isFinite(F[j][k]))for(const z of flips(j)){
   if(k+z>cap[j+1])continue;const i=order[j],v=b.last[i]^z;stats.transitions++;
   out[i][v]=Math.min(out[i][v],b.e+F[j][k]+counts[i][1-v]+G[j+1][k+z])
  }
 }
 // Only values within the supplied total error cap matter.
 return out.map(p=>p.map(v=>v<=E?v:Infinity))
}

// 054: all-bit error marginals and error-aware ranking.
export function experiment054(createTracker=createJointTracker,clock=()=>Date.now()){
 const check=(p,m)=>{if(!p)throw Error(m)},sum=a=>a.reduce((s,x)=>s+x,0);
 const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const bits=(x,n)=>Array.from({length:n},(_,i)=>(x>>i)&1);
 const pop=x=>{let s=0;while(x){x&=x-1;s++}return s};
 const blank=n=>Array.from({length:n},()=>[0,0]);
 const inc=(c,i,y)=>c.map((v,j)=>j===i?v.map((z,k)=>z+Number(k===y)):v);
 const key=c=>c.flat().join(',');
 const modes=['width','weight','skipFixed','slack'];
 const cases=[];let oracleChecks=0,leafChecks=0,marginalChecks=0;
 for(const family of ['sparse-drift','cluster-shift','dominant-task'])for(const [n,E] of [[3,1],[3,2],[4,0],[4,1],[5,0]])for(const B of [0,1])for(const seed of [54001,54002,54003,54004]){
  const r=rng(seed+n*31+E*97+B*271+['sparse-drift','cluster-shift','dominant-task'].indexOf(family)*997),N=2**n;
  const initial=Array.from({length:n},()=>Number(r()<.5)),truth=initial.slice(),a=createTracker(initial,E,B);
  let dp=Array.from({length:E+1},()=>Array(N).fill(Infinity));dp[0][sum(initial.map((v,i)=>v<<i))]=0;
  let used=0,extra=0;const history=[];
  for(let t=0;t<4;t++){
   const k=family==='sparse-drift'?Number(t%2===0):family==='cluster-shift'?2:1,l=Math.min(n,k+Number(B&&t===1));extra+=l-k;
   const ids=Array.from({length:n},(_,i)=>i);
   for(let j=0;j<l;j++){const q=j+Math.floor(r()*(n-j));[ids[j],ids[q]]=[ids[q],ids[j]];truth[ids[j]]^=1}
   const obs=truth.flatMap((v,i)=>r()<(family==='sparse-drift'?.15:family==='cluster-shift'?(i<n/2?.8:.15):.45)?[[i,v]]:[]);
   if(used<E&&obs.length&&t===0&&seed%2===0){obs[0][1]^=1;used++}
   history.push({k,obs});check(a.update(k,obs),'history rejected');
   const next=Array.from({length:E+1},()=>Array(N).fill(Infinity));
   for(let x=0;x<N;x++)for(let y=0;y<N;y++){
    const m=sum(obs.map(([i,v])=>Number(((y>>i)&1)!==v))),d=Math.max(0,pop(x^y)-k);
    for(let e=0;e+m<=E;e++)if(dp[e][x]+d<=B)next[e+m][y]=Math.min(next[e+m][y],dp[e][x]+d)
   }dp=next
  }
  const w=Array.from({length:n},(_,i)=>family==='dominant-task'?(i===0?12:Math.floor(r()*5)-2):family==='cluster-shift'?1+Math.floor(r()*4):Math.floor(r()*9)-4);
  if(w.every(x=>x===0))w[0]=1;
  const lo=sum(w.map(x=>Math.min(0,x))),hi=sum(w.map(x=>Math.max(0,x)));
  const b=family==='dominant-task'?6:family==='cluster-shift'?Math.ceil(hi*.7):lo+1+Math.floor(r()*(hi-lo)),cost=Array.from({length:n},()=>1+Math.floor(r()*4));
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
  const snapshot=a.snapshot();
  function evaluate(mode){
   const memo=new Map();let queries=0,policyMs=0,terminals=0,decisions=0,marginalCalls=0,transitions=0;
   function step(c){
    let calls=0;const start=clock(),cache=new Map();
    const query=x=>{const k=key(x);if(!cache.has(k)){calls++;cache.set(k,a.noisyRange(w,E,B,x))}return cache.get(k)};
    const children=(x,i)=>[0,1].map(y=>inc(x,i,y)).filter(z=>query(z));
    const q=query(c);check(q,'infeasible policy transcript');
    const finish=(i,kids,m=null)=>{policyMs+=clock()-start;queries+=calls;return {q,i,kids,calls,m}};
    if(done(q))return finish(null,[]);
    let m=null;
    if(mode==='skipFixed'||mode==='slack'){
     const stats={transitions:0};m=marginalErrors(snapshot,E,B,c,stats);marginalCalls++;transitions+=stats.transitions
    }
    const cand=[];
    for(let i=0;i<n;i++)if(sum(c[i])<limit){
     if(m&&m[i].some(v=>!Number.isFinite(v)))continue;
     let score=Math.abs(w[i])/cost[i];
     if(mode==='width')score=(q[1]-q[0]-Math.max(...children(c,i).map(x=>{const p=query(x);return p[1]-p[0]})))/cost[i];
     // If repeated readings agree, E-minErrors(opposite)+1 additional
     // readings suffice to rule out that opposite bit. Score uses the
     // larger of the two directional distances; not a bound on noisy paths.
     if(mode==='slack')score/=E-Math.min(...m[i])+1;
     cand.push({i,score})
    }
    cand.sort((x,y)=>y.score-x.score||cost[x.i]-cost[y.i]||x.i-y.i);
    check(cand.length,'policy exhausted');const i=cand[0].i;
    return finish(i,children(c,i),m)
   }
   function walk(c){
    const k=key(c);if(memo.has(k))return memo.get(k);
    const z=step(c),q=refRange(c);
    check(JSON.stringify(z.q)===JSON.stringify(q),'compressed range mismatch');oracleChecks++;
    if(z.m){for(let i=0;i<n;i++)for(const v of [0,1]){let best=Infinity;for(const x of worlds)if(x.bits[i]===v){const d=x.min+sum(x.bits.map((b,j)=>c[j][1-b]));if(d<=E)best=Math.min(best,d)}check(z.m[i][v]===best,'marginal error mismatch');marginalChecks++}}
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
   return {...root,queries,policyMs,terminals,decisions,marginalCalls,transitions}
  }
  const results={};for(const m of modes)results[m]=evaluate(m);
  cases.push({family,n,E,B,seed,w,b,cost,initial,history,actualErrors:used,actualExcess:extra,worlds:worlds.length,opt:opt.v,optimalNodes:om.size,refMs,...results})
 }
 const fields=['worst','pathCalls','pathReads','queries','policyMs','decisions','terminals','marginalCalls','transitions'];
 function aggregate(rows){
  return {cases:rows.length,nonterminal:rows.filter(x=>x.opt>0).length,opt:sum(rows.map(x=>x.opt)),totals:Object.fromEntries(modes.map(m=>[m,Object.fromEntries(fields.map(k=>[k,sum(rows.map(x=>x[m][k]))]))])),comparison:Object.fromEntries(modes.map(m=>[m,{wins:rows.filter(x=>x[m].worst<x.weight.worst).length,ties:rows.filter(x=>x[m].worst===x.weight.worst).length,losses:rows.filter(x=>x[m].worst>x.weight.worst).length,optimal:rows.filter(x=>x[m].worst===x.opt).length}]))}
 }
 return {...aggregate(cases),oracleChecks,leafChecks,marginalChecks,splits:Object.fromEntries(['sparse-drift','cluster-shift','dominant-task'].map(s=>[s,aggregate(cases.filter(x=>x.family===s))])),rows:cases}
}
if(typeof process!=='undefined'&&process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)console.log(JSON.stringify(experiment054(),null,2));
