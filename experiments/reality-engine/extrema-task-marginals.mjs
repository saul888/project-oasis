import {createJointTracker} from './joint-change-certificates.mjs'
import {taskMarginals} from './task-conditioned-marginals.mjs'
import {pathToFileURL} from 'node:url'

// Exact task-side marginals using extrema rather than enumerating task scores.
// Assumes integer safe arithmetic, same static binary model as 056.
export function extremaTaskMarginals(snapshot,E,B,w,b,counts,stats={}){
 const {n,t,r,s,branches}=snapshot,order=Array.from({length:n},(_,i)=>i).sort((a,b)=>r[b]-r[a]||a-b);
 const out=Array.from({length:n},()=>[[Infinity,Infinity],[Infinity,Infinity]]);
 const stride=E+1,size=(n+1)*stride;
 const layer=()=>({lo:new Float64Array(size).fill(Infinity),hi:new Float64Array(size).fill(-Infinity)});
 const add=(p,k,l,h)=>{p.lo[k]=Math.min(p.lo[k],l);p.hi[k]=Math.max(p.hi[k],h)};
 stats.transitions=0;stats.joins=0;stats.cells=0;
 for(const h of branches){
  if(h.e>E||h.d>B)continue;
  const cap=Array(n+1).fill(n);
  for(let j=0;j<s.length;j++){const len=r.filter(x=>x>=s[j]).length;cap[len]=Math.min(cap[len],h.q[j]+B-h.d)}
  if(cap[0]<0)continue;
  // Forward extrema by prefix flips and exact additional errors.
  const F=Array.from({length:n+1},layer);
  F[0].lo[0]=F[0].hi[0]=0;
  for(let j=0;j<n;j++){
   const i=order[j],cur=F[j],next=F[j+1];
   for(let k=0;k<=Math.min(j,cap[j]);k++)for(let e=0;e<=E-h.e;e++){
    const idx=k*stride+e;if(cur.lo[idx]===Infinity)continue;
    for(const d of (r[i]===t+1?[0]:[0,1])){
     const v=h.last[i]^d,z=e+counts[i][1-v];if(k+d>cap[j+1]||z>E-h.e)continue;
     add(next,(k+d)*stride+z,cur.lo[idx]+w[i]*v,cur.hi[idx]+w[i]*v);stats.transitions++
    }
   }
  }
  // Backward extrema by incoming flip count and exact suffix errors.
  // Stream one suffix layer at a time while joining with forward layers.
  let G=layer();
  for(let k=0;k<=Math.min(n,cap[n]);k++)G.lo[k*stride]=G.hi[k*stride]=0;
  stats.cells+=(n+3)*size*2;
  for(let j=n-1;j>=0;j--){
   const i=order[j],next=layer(),cur=F[j];
   for(let k=0;k<=Math.min(j,cap[j]);k++)for(const d of (r[i]===t+1?[0]:[0,1])){
    if(k+d>cap[j+1])continue;
    const v=h.last[i]^d,c=counts[i][1-v],score=w[i]*v;
    for(let z=0;z+c<=E-h.e;z++){
     const idx=(k+d)*stride+z;if(G.lo[idx]===Infinity)continue;
     const l=score+G.lo[idx],u=score+G.hi[idx];
     add(next,k*stride+z+c,l,u);stats.transitions++;
     for(let e=0;e+z+c<=E-h.e;e++){
      const p=k*stride+e;if(cur.lo[p]===Infinity)continue;
      const total=h.e+e+c+z;stats.joins++;
      if(cur.lo[p]+l<b)out[i][0][v]=Math.min(out[i][0][v],total);
      if(cur.hi[p]+u>=b)out[i][1][v]=Math.min(out[i][1][v],total)
     }
    }
   }G=next
  }
 }
 return out
}

// Independent constrained range reference: E+1 identical artificial reports
// enforce a bit without adding any errors when it has the desired value.
export function repeatedTaskMarginals(a,n,E,B,w,b,counts,stats={}){
 const out=Array.from({length:n},()=>[[Infinity,Infinity],[Infinity,Infinity]]);
 stats.calls=0;
 for(let i=0;i<n;i++)for(const v of [0,1]){
  const forced=counts.map(x=>x.slice());forced[i][v]+=E+1;
  for(let e=0;e<=E;e++){
   const q=a.noisyRange(w,e,B,forced);stats.calls++;
   if(q){if(q[0]<b)out[i][0][v]=Math.min(out[i][0][v],e);if(q[1]>=b)out[i][1][v]=Math.min(out[i][1][v],e)}
   if(Number.isFinite(out[i][0][v])&&Number.isFinite(out[i][1][v]))break
  }
 }
 return out
}

export function experiment057(createTracker=createJointTracker,old=taskMarginals,clock=()=>Date.now()){
 const check=(x,m)=>{if(!x)throw Error(m)},sum=a=>a.reduce((s,x)=>s+x,0);
 const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 const rows=[];let repeatedChecks=0,oldChecks=0,enumeratedChecks=0,sideChecks=0;
 function trial(n,E,B,seed,family,stress){
  const r=rng(seed+n*31+E*97+B*271),initial=Array.from({length:n},()=>Number(r()<.5)),truth=initial.slice(),a=createTracker(initial,E,B);
  let errors=0,excess=0;const history=[];
  for(let t=0;t<(stress?2:4);t++){
   const k=stress?Math.min(n,3):Number(t%2===0),l=k+Number(B>0&&t===1);excess+=l-k;
   const ids=Array.from({length:n},(_,i)=>i);
   for(let j=0;j<l;j++){const q=j+Math.floor(r()*(n-j));[ids[j],ids[q]]=[ids[q],ids[j]];truth[ids[j]]^=1}
   const obs=truth.flatMap((v,i)=>r()<(stress?.025:.30)?[[i,v]]:[]);
   if(errors<E&&obs.length&&seed%2===0&&t===0){obs[0][1]^=1;errors++}
   history.push({k,obs});check(a.update(k,obs),'infeasible history')
  }
  const w=Array.from({length:n},(_,i)=>family==='wide'?(i%2===0?1:-1)*(1+Math.floor(r()*1000000)):family==='power'?(i%2===0?1:-1)*2**i:family==='unit'?1:Math.floor(r()*11)-5);
  if(w.every(x=>x===0))w[0]=1;
  const b=sum(w.map((x,i)=>x*truth[i]))+(seed%2);
  const counts=Array.from({length:n},()=>[0,0]);
  for(let k=0;k<Math.ceil(n/3);k++){
   const i=Math.floor(r()*n),err=Number(errors<E&&r()<.25);errors+=err;counts[i][truth[i]^err]++
  }
  const snapshot=a.snapshot(),fastStats={},refStats={},oldStats={transitions:0};
  let now=clock();const fast=extremaTaskMarginals(snapshot,E,B,w,b,counts,fastStats);const fastMs=clock()-now;
  now=clock();const ref=repeatedTaskMarginals(a,n,E,B,w,b,counts,refStats);const refMs=clock()-now;
  check(same(fast,ref),'repeated reference mismatch');repeatedChecks+=4*n;
  let oldMs=null;
  // Avoid explicitly score-indexed baseline on wide large stress cases.
  if(!stress||family==='unit'&&n<=32){
   now=clock();const p=old(snapshot,E,B,w,b,counts,oldStats);oldMs=clock()-now;check(same(p,fast),'056 mismatch');oldChecks+=4*n
  }
  // Independent endpoint DP for small cases, not compressed tracker membership.
  if(!stress){
   const N=2**n,pc=x=>{let z=0;while(x){x&=x-1;z++}return z};
   let dp=Array.from({length:E+1},()=>Array(N).fill(Infinity));dp[0][sum(initial.map((v,i)=>v*2**i))]=0;
   for(const {k,obs} of history){
    const next=Array.from({length:E+1},()=>Array(N).fill(Infinity));
    for(let x=0;x<N;x++)for(let y=0;y<N;y++){
     const m=sum(obs.map(([i,v])=>Number(((y>>i)&1)!==v))),d=Math.max(0,pc(x^y)-k);
     for(let e=0;e+m<=E;e++)if(dp[e][x]+d<=B)next[e+m][y]=Math.min(next[e+m][y],dp[e][x]+d)
    }dp=next
   }
   const out=Array.from({length:n},()=>[[Infinity,Infinity],[Infinity,Infinity]]);
   for(let x=0;x<N;x++){
    const bits=Array.from({length:n},(_,i)=>(x>>i)&1),m=dp.findIndex(z=>z[x]<=B);
    if(m<0)continue;const e=m+sum(bits.map((v,i)=>counts[i][1-v]));if(e>E)continue;
    const side=Number(sum(bits.map((v,i)=>v*w[i]))>=b);
    for(let i=0;i<n;i++)out[i][side][bits[i]]=Math.min(out[i][side][bits[i]],e)
   }
   check(same(fast,out),'independent endpoint mismatch');enumeratedChecks+=4*n
  }
  // Verify hypothetical report updates against a fresh range call.
  for(let i=0;i<n;i++)for(const y of [0,1]){
   const c=counts.map(x=>x.slice());c[i][y]++;
   const q=a.noisyRange(w,E,B,c);
   const sides=fast[i].map(p=>Math.min(p[y],p[1-y]+1)<=E);
   check(same(sides,q?[q[0]<b,q[1]>=b]:[false,false]),'side update mismatch');sideChecks+=2
  }
  rows.push({n,E,B,seed,family,stress,errors,excess,branches:snapshot.branches.length,scoreSpan:sum(w.map(Math.abs)),fastMs,refMs,oldMs,fastStats,refStats,oldStats:oldMs===null?null:oldStats})
 }
 for(const n of [4,6,8])for(const E of [0,1,2])for(const B of [0,1])for(const family of ['unit','signed','wide','power'])trial(n,E,B,57001+E+ B*3,family,false);
 for(const n of [16,32,64,128])for(const family of ['unit','wide'])trial(n,1,1,57901,family,true);
 return {cases:rows.length,repeatedChecks,oldChecks,enumeratedChecks,sideChecks,rows}
}
if(typeof process!=='undefined'&&process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)console.log(JSON.stringify(experiment057(),null,2));
