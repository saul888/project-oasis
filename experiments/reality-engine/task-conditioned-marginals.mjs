import {createJointTracker} from './joint-change-certificates.mjs'
import {marginalErrors} from './error-aware-acquisition.mjs'
import {pathToFileURL} from 'node:url'

// Min errors conditional on task answer s and true bit v, for all i.
export function taskMarginals(snapshot,E,B,w,b,counts,stats={transitions:0}){
 const {n,t,r,s,branches}=snapshot,order=Array.from({length:n},(_,i)=>i).sort((a,b)=>r[b]-r[a]||a-b);
 const out=Array.from({length:n},()=>[[Infinity,Infinity],[Infinity,Infinity]]);
 const put=(m,k,v)=>{if(v<(m.get(k)??Infinity))m.set(k,v)};
 const key=(f,z)=>f+','+z;
 for(const h of branches){
  if(h.e>E||h.d>B)continue;
  const cap=Array(n+1).fill(n);
  for(let j=0;j<s.length;j++){const len=r.filter(x=>x>=s[j]).length;cap[len]=Math.min(cap[len],h.q[j]+B-h.d)}
  if(cap[0]<0)continue;
  const F=Array.from({length:n+1},()=>new Map()),G=Array.from({length:n+1},()=>new Map());
  F[0].set(key(0,0),h.e);
  const edges=(j,k,z)=>{const i=order[j];return (r[i]===t+1?[0]:[0,1]).filter(d=>k+d<=cap[j+1]).map(d=>{const v=h.last[i]^d;return {i,v,k:key(k+d,z+w[i]*v),c:counts[i][1-v]}})};
  for(let j=0;j<n;j++)for(const [k,e] of F[j]){
   const [p,z]=k.split(',').map(Number);
   for(const x of edges(j,p,z)){stats.transitions++;if(e+x.c<=E)put(F[j+1],x.k,e+x.c)}
  }
  for(const k of F[n].keys()){const z=Number(k.split(',')[1]);G[n].set(k,z>=b?[Infinity,0]:[0,Infinity])}
  for(let j=n-1;j>=0;j--)for(const [k,e] of F[j]){
   const [p,z]=k.split(',').map(Number),best=[Infinity,Infinity];
   for(const x of edges(j,p,z)){
    stats.transitions++;const suffix=G[j+1].get(x.k);if(!suffix)continue;
    for(let side=0;side<2;side++){
     const d=x.c+suffix[side];best[side]=Math.min(best[side],d);
     if(e+d<=E)out[x.i][side][x.v]=Math.min(out[x.i][side][x.v],e+d)
    }
   }G[j].set(k,best)
  }
 }
 return out
}

// 056: task-conditioned marginal oracle and acquisition audit.
export function experiment056(createTracker=createJointTracker,clock=()=>Date.now(),marginals=marginalErrors,task=taskMarginals){
 const check=(p,m)=>{if(!p)throw Error(m)},sum=a=>a.reduce((s,x)=>s+x,0);
 const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const bits=(x,n)=>Array.from({length:n},(_,i)=>(x>>i)&1);
 const pop=x=>{let s=0;while(x){x&=x-1;s++}return s};
 const blank=n=>Array.from({length:n},()=>[0,0]);
 const inc=(c,i,y)=>c.map((v,j)=>j===i?v.map((z,k)=>z+Number(k===y)):v);
 const key=c=>c.flat().join(',');
 const modes=['skipFixed','directional','taskMargin','taskHybrid'];
 const cases=[];let oracleChecks=0,leafChecks=0,marginalChecks=0,taskChecks=0,updateChecks=0;
 for(const [n,E] of [[3,1],[3,2],[4,1],[5,1],[6,0]])for(const B of [0,1])for(const family of ['signed','quorum','dominant','skew'])for(const seed of [56001,56002,56003,56004]){
  const r=rng(seed+n*31+E*97+B*271+['signed','quorum','dominant','skew'].indexOf(family)*1009),N=2**n;
  const initial=Array.from({length:n},()=>Number(r()<.5)),truth=initial.slice(),a=createTracker(initial,E,B);
  let dp=Array.from({length:E+1},()=>Array(N).fill(Infinity));dp[0][sum(initial.map((v,i)=>v<<i))]=0;
  let used=0,extra=0;const history=[];
  for(let t=0;t<3;t++){
   const k=family==='dominant'?Number(t===1):family==='skew'?Number(t!==1):1,l=k+Number(B&&t===1);extra+=l-k;
   const ids=Array.from({length:n},(_,i)=>i);
   for(let j=0;j<l;j++){const q=j+Math.floor(r()*(n-j));[ids[j],ids[q]]=[ids[q],ids[j]];truth[ids[j]]^=1}
   const obs=truth.flatMap((v,i)=>r()<(family==='quorum'?.65:family==='dominant'?.2:family==='skew'?.8:.35)?[[i,v]]:[]);
   if(used<E&&obs.length&&t===0&&seed%2===0){obs[0][1]^=1;used++}
   history.push({k,obs});check(a.update(k,obs),'history rejected');
   const next=Array.from({length:E+1},()=>Array(N).fill(Infinity));
   for(let x=0;x<N;x++)for(let y=0;y<N;y++){
    const m=sum(obs.map(([i,v])=>Number(((y>>i)&1)!==v))),d=Math.max(0,pop(x^y)-k);
    for(let e=0;e+m<=E;e++)if(dp[e][x]+d<=B)next[e+m][y]=Math.min(next[e+m][y],dp[e][x]+d)
   }dp=next
  }
  const w=Array.from({length:n},(_,i)=>family==='quorum'?1:family==='dominant'?(i===0?2*n:1):family==='skew'?(i===0?8:1+Math.floor(r()*5)):Math.floor(r()*9)-4);
  if(w.every(x=>x===0))w[0]=1;
  const lo=sum(w.map(x=>Math.min(0,x))),hi=sum(w.map(x=>Math.max(0,x)));
  const b=family==='quorum'?Math.ceil(n/2):family==='dominant'?n:lo+1+Math.floor(r()*(hi-lo)),cost=Array.from({length:n},(_,i)=>family==='skew'?(i===0?15:1+Math.floor(r()*3)):1+Math.floor(r()*5));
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
  // Every endpoint incurs at least sum_i min(c_i0,c_i1) errors.
  // Thus slack R=E-sum minorities is an upper bound on remaining
  // errors beyond this unavoidable cost. If |c_i1-c_i0|>R,
  // the minority bit is impossible, independently of historical constraints.
  const snapshot=a.snapshot();
  function evaluate(mode){
   const memo=new Map();let queries=0,policyMs=0,terminals=0,decisions=0,forcedChecks=0,marginalCalls=0,transitions=0;
   function step(c){
    let calls=0;const start=clock(),cache=new Map();
    const query=x=>{const k=key(x);if(!cache.has(k)){calls++;cache.set(k,a.noisyRange(w,E,B,x))}return cache.get(k)};
    const children=(x,i)=>[0,1].map(y=>inc(x,i,y)).filter(z=>query(z));
    const q=query(c);check(q,'infeasible policy transcript');
    const finish=(i,kids)=>{policyMs+=clock()-start;queries+=calls;return {q,i,kids,calls,m:null}};
    if(done(q))return finish(null,[]);
    const R=E-sum(c.map(v=>Math.min(...v)));check(R>=0,'negative feasible slack');
    const candidates=[];
    let m=null,tm=null;
    if(mode.startsWith('task')){const stats={transitions:0};tm=task(snapshot,E,B,w,b,c,stats);marginalCalls++;transitions+=stats.transitions;m=tm.map(p=>[Math.min(p[0][0],p[1][0]),Math.min(p[0][1],p[1][1])])}
    if(['skipFixed','directional'].includes(mode)){
     const stats={transitions:0};m=marginals(snapshot,E,B,c,stats);marginalCalls++;transitions+=stats.transitions
    }
    for(let i=0;i<n;i++)if(sum(c[i])<limit){
     const margin=Math.abs(c[i][0]-c[i][1]);
     const forced=margin>R;
     if(forced){
      const bit=Number(c[i][1]>c[i][0]);
      check(compatible(c).every(x=>x.bits[i]===bit),'forced bit incorrect');forcedChecks++;
     }
     if(m&&m[i].some(v=>!Number.isFinite(v)))continue;
     let score=Math.abs(w[i])/cost[i];
     if(mode==='marginalSlack')score/=E-Math.min(...m[i])+1;
     if(mode==='directional'||mode.startsWith('task'))score/=E-Math.max(...m[i])+1;
     if(tm){
      // Minimum errors for each task side after hypothetical reported y.
      const p=tm[i],after=[0,1].map(y=>p.map(side=>Math.min(side[y],side[1-y]+1)));
      const before=Math.max(...p.map(side=>Math.min(...side)));
      const gain=Math.min(...after.filter(z=>Math.min(...z)<=E).map(z=>Math.min(E+1,Math.max(...z))))-before;
      // Favor direct progress toward eliminating a task side, then fallback.
      if(mode==='taskMargin')score=gain/cost[i];
      else score=(gain/cost[i])*1000000+score;
     }
     if(mode==='margin')score/=Math.max(1,E+1-margin);
     if(mode==='slack'||mode==='slackPivot'){
      // A forced coordinate is not automatically useless: another reading
      // can consume global error slack and certify OTHER coordinates.
      // Retain it as a low priority fallback, never remove it.
      score=forced?-1:score/Math.max(1,R+1-margin);
      if(mode==='slackPivot'&&!forced){
       // Compare the task span to distance from either decision boundary.
       const distance=Math.min(b-q[0],q[1]-b+1);
       score*=Math.min(1,Math.abs(w[i])/Math.max(1,distance))
      }
     }
     if(mode==='width')score=(q[1]-q[0]-Math.max(...children(c,i).map(x=>{const p=query(x);return p[1]-p[0]})))/cost[i];
     candidates.push({i,score})
    }
    candidates.sort((x,y)=>y.score-x.score||cost[x.i]-cost[y.i]||x.i-y.i);
    check(candidates.length,'policy exhausted');const i=candidates[0].i;
    return {...finish(i,children(c,i)),m,tm}
   }
   function walk(c){
    const k=key(c);if(memo.has(k))return memo.get(k);
    const z=step(c),q=refRange(c);
    check(JSON.stringify(z.q)===JSON.stringify(q),'compressed range mismatch');oracleChecks++;
    if(z.m){for(let i=0;i<n;i++)for(const v of [0,1]){let best=Infinity;for(const x of compatible(c))if(x.bits[i]===v)best=Math.min(best,x.min+sum(x.bits.map((bit,j)=>c[j][1-bit])));check(z.m[i][v]===best,'marginal mismatch');marginalChecks++}}
    if(z.tm){
     for(let i=0;i<n;i++)for(let side=0;side<2;side++)for(let v=0;v<2;v++){
      let best=Infinity;for(const x of compatible(c))if(x.bits[i]===v&&Number(x.v>=b)===side)best=Math.min(best,x.min+sum(x.bits.map((bit,j)=>c[j][1-bit])));
      check(z.tm[i][side][v]===best,'task marginal mismatch');taskChecks++
     }
     for(let i=0;i<n;i++)if(sum(c[i])<limit)for(const y of [0,1])for(let side=0;side<2;side++){
      const p=z.tm[i][side],v=Math.min(p[y],p[1-y]+1),cc=inc(c,i,y);let best=Infinity;
      for(const x of compatible(cc))if(Number(x.v>=b)===side)best=Math.min(best,x.min+sum(x.bits.map((bit,j)=>cc[j][1-bit])));
      check((v<=E?v:Infinity)===best,'hypothetical side update mismatch');updateChecks++
     }
    }
    if(z.i===null){
     const answer=Number(z.q[0]>=b);
     for(const x of compatible(c)){check(Number(x.v>=b)===answer,'incorrect certificate');leafChecks++}
     terminals++;const v={worst:0,pathCalls:z.calls,pathReads:0,witness:[]};memo.set(k,v);return v
    }
    decisions++;
    const expected=[0,1].map(y=>inc(c,z.i,y)).filter(x=>refRange(x));
    check(JSON.stringify(z.kids)===JSON.stringify(expected),'missing feasible observation');
    const children=z.kids.map(walk);
    const wi=children.reduce((j,x,k)=>x.worst>children[j].worst?k:j,0);
    const y=Number(z.kids[wi][z.i][1]>c[z.i][1]);
    const v={worst:cost[z.i]+children[wi].worst,pathCalls:z.calls+Math.max(...children.map(x=>x.pathCalls)),pathReads:1+Math.max(...children.map(x=>x.pathReads)),witness:[[z.i,y],...children[wi].witness]};
    memo.set(k,v);return v
   }
   const root=walk(blank(n));check(root.worst>=opt.v,'policy below exact reference');
   return {...root,queries,policyMs,terminals,decisions,forcedChecks,marginalCalls,transitions}
  }
  const results={};for(const m of modes)results[m]=evaluate(m);
  cases.push({family,n,E,B,seed,w,b,cost,initial,history,actualErrors:used,actualExcess:extra,worlds:worlds.length,opt:opt.v,optimalNodes:om.size,refMs,...results})
 }
 const fields=['worst','pathCalls','pathReads','queries','policyMs','decisions','terminals','forcedChecks','marginalCalls','transitions'];
 function aggregate(rows){
  return {cases:rows.length,nonterminal:rows.filter(x=>x.opt>0).length,opt:sum(rows.map(x=>x.opt)),totals:Object.fromEntries(modes.map(m=>[m,Object.fromEntries(fields.map(k=>[k,sum(rows.map(x=>x[m][k]))]))])),comparison:Object.fromEntries(modes.map(m=>[m,{wins:rows.filter(x=>x[m].worst<x.directional.worst).length,ties:rows.filter(x=>x[m].worst===x.directional.worst).length,losses:rows.filter(x=>x[m].worst>x.directional.worst).length,optimal:rows.filter(x=>x[m].worst===x.opt).length}]))}
 }
 return {...aggregate(cases),oracleChecks,leafChecks,marginalChecks,taskChecks,updateChecks,families:Object.fromEntries(['signed','quorum','dominant','skew'].map(s=>[s,aggregate(cases.filter(x=>x.family===s))])),rows:cases}
}
if(typeof process!=='undefined'&&process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)console.log(JSON.stringify(experiment056(),null,2));
