import {createJointTracker} from './joint-change-certificates.mjs'
import {extremaTaskMarginals,repeatedTaskMarginals} from './extrema-task-marginals.mjs'
import {pathToFileURL} from 'node:url'

export function tightExtrema(snapshot,E,B,w,b,counts,stats={}){
 const {n,t,r,s,branches}=snapshot,order=Array.from({length:n},(_,i)=>i).sort((a,b)=>r[b]-r[a]||a-b);
 const out=Array.from({length:n},()=>[[Infinity,Infinity],[Infinity,Infinity]]);
 const add=(p,k,l,h)=>{p.lo[k]=Math.min(p.lo[k],l);p.hi[k]=Math.max(p.hi[k],h)};
 stats.transitions=0;stats.joins=0;stats.cells=0;
 for(const h of branches){
  if(h.e>E||h.d>B)continue;
  const cap=Array(n+1).fill(n);
  for(let j=0;j<s.length;j++){const len=r.filter(x=>x>=s[j]).length;cap[len]=Math.min(cap[len],h.q[j]+B-h.d)}
  for(let j=n-1;j>=0;j--)cap[j]=Math.min(cap[j],cap[j+1]);
  if(cap[0]<0)continue;
  const residual=E-h.e;
  // Subtract mandatory mismatch at each coordinate; residual DP tracks only excess.
  const floor=counts.map((c,i)=>r[i]===t+1?c[1-h.last[i]]:Math.min(...c));
  const unavoidable=floor.reduce((s,v)=>s+v,0),R=residual-unavoidable;
  if(R<0)continue;
  const stride=R+1,size=(Math.min(n,cap[n])+1)*stride;
  const layer=()=>({lo:new Float64Array(size).fill(Infinity),hi:new Float64Array(size).fill(-Infinity)});
  // Forward extrema by prefix flips and exact additional errors.
  const F=Array.from({length:n+1},layer);
  F[0].lo[0]=F[0].hi[0]=0;
  for(let j=0;j<n;j++){
   const i=order[j],cur=F[j],next=F[j+1];
   for(let k=0;k<=Math.min(j,cap[j]);k++)for(let e=0;e<=R;e++){
    const idx=k*stride+e;if(cur.lo[idx]===Infinity)continue;
    for(const d of (r[i]===t+1?[0]:[0,1])){
     const v=h.last[i]^d,z=e+counts[i][1-v]-floor[i];if(k+d>cap[j+1]||z>R)continue;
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
    const v=h.last[i]^d,c=counts[i][1-v]-floor[i],score=w[i]*v;
    for(let z=0;z+c<=R;z++){
     const idx=(k+d)*stride+z;if(G.lo[idx]===Infinity)continue;
     const l=score+G.lo[idx],u=score+G.hi[idx];
     add(next,k*stride+z+c,l,u);stats.transitions++;
     for(let e=0;e+z+c<=R;e++){
      const p=k*stride+e;if(cur.lo[p]===Infinity)continue;
      const total=h.e+unavoidable+e+c+z;stats.joins++;
      if(cur.lo[p]+l<b)out[i][0][v]=Math.min(out[i][0][v],total);
      if(cur.hi[p]+u>=b)out[i][1][v]=Math.min(out[i][1][v],total)
     }
    }
   }G=next
  }
 }
 return out
}


// Frozen selector based on 057/058: sparse low-error large problems benefit
// from the batched oracle; otherwise use the constrained-query reference.
export function chooseOracle(snapshot,E){
 return snapshot.n>=32&&E<=1&&snapshot.branches.length<=8?'tight':'repeat'
}
export function experiment059(createTracker=createJointTracker,original=extremaTaskMarginals,repeat=repeatedTaskMarginals,clock=()=>Date.now()){
 const check=(x,m)=>{if(!x)throw Error(m)},sum=a=>a.reduce((s,x)=>s+x,0),same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const median=a=>a.slice().sort((a,b)=>a-b)[Math.floor(a.length/2)];
 const rows=[];let checks=0,sideChecks=0;
 function trial(n,E,B,seed,regime){
  const r=rng(seed+n*31+E*97+B*271),initial=Array.from({length:n},()=>Number(r()<.5)),truth=initial.slice(),a=createTracker(initial,E,B);
  let errors=0,excess=0;const history=[];
  for(let t=0;t<(regime==='dense'?3:2);t++){
   const k=regime==='dense'?Math.ceil(n/4):2,l=Math.min(n,k+Number(B>0&&t===1));excess+=l-k;
   const ids=Array.from({length:n},(_,i)=>i);
   for(let j=0;j<l;j++){const q=j+Math.floor(r()*(n-j));[ids[j],ids[q]]=[ids[q],ids[j]];truth[ids[j]]^=1}
   const obs=truth.flatMap((v,i)=>r()<(regime==='dense'?.65:.035)?[[i,v]]:[]).slice(0,regime==='dense'?6:4);
   if(errors<E&&obs.length&&t===0&&seed%2===0){obs[0][1]^=1;errors++}
   history.push({k,obs});check(a.update(k,obs),'history rejected');
  }
  const w=Array.from({length:n},(_,i)=>regime==='wide'?(i%2?1:-1)*(1+Math.floor(r()*1000000)):Math.floor(r()*13)-6);
  if(w.every(x=>x===0))w[0]=1;
  const b=sum(w.map((v,i)=>v*truth[i]))+Number(seed%2===0);
  const counts=Array.from({length:n},()=>[0,0]);
  for(let j=0;j<Math.ceil(n/3);j++){
   const i=Math.floor(r()*n),err=Number(errors<E&&r()<.3);errors+=err;counts[i][truth[i]^err]++
  }
  const snapshot=a.snapshot(),st={},origStats={},refStats={};
  const exact=repeat(a,n,E,B,w,b,counts,refStats),p=tightExtrema(snapshot,E,B,w,b,counts,st),q=original(snapshot,E,B,w,b,counts,origStats);
  check(same(exact,p)&&same(exact,q),'oracle mismatch');checks+=8*n;
  // Independently check report-side feasibility with existing range oracle.
  for(let i=0;i<n;i++)for(const y of [0,1]){
   const c=counts.map(x=>x.slice());c[i][y]++;
   const v=a.noisyRange(w,E,B,c),sides=p[i].map(s=>Math.min(s[y],s[1-y]+1)<=E);
   check(same(sides,v?[v[0]<b,v[1]>=b]:[false,false]),'side mismatch');sideChecks+=2
  }
  const modes=['original','repeat','tight','selected'],times=Object.fromEntries(modes.map(m=>[m,[]]));
  function run(m){
   const start=clock();let z;
   if(m==='selected')m=chooseOracle(snapshot,E);
   if(m==='tight')z=tightExtrema(snapshot,E,B,w,b,counts);
   else if(m==='repeat')z=repeat(a,n,E,B,w,b,counts);
   else z=original(snapshot,E,B,w,b,counts);
   const ms=clock()-start;check(same(z,exact),'timed mismatch');return ms
  }
  for(const m of modes)run(m);
  for(let t=0;t<3;t++)for(let j=0;j<modes.length;j++){const m=modes[(j+t)%modes.length];times[m].push(run(m))}
  rows.push({n,E,B,seed,regime,split:seed===59001?'development':'validation',branches:snapshot.branches.length,errors,excess,selected:chooseOracle(snapshot,E),history,initial,w,b,counts,originalStats:origStats,tightStats:st,refStats,times,median:Object.fromEntries(modes.map(m=>[m,median(times[m])]))})
 }
 // Selection rule frozen from earlier 057/058 before these runs.
 for(const seed of [59001,59901]){
  for(const n of [8,16,24])for(const E of [2,3])trial(n,E,1,seed,'dense');
  for(const n of [16,32,64])for(const regime of ['sparse','wide'])trial(n,1,1,seed,regime);
  trial(128,1,1,seed,'wide');
 }
 function aggregate(rr){
  const ms=Object.fromEntries(['original','repeat','tight','selected'].map(m=>[m,sum(rr.map(r=>r.median[m]))]));
  return {cases:rr.length,ms,virtualBest:sum(rr.map(r=>Math.min(r.median.repeat,r.median.tight))),originalCells:sum(rr.map(r=>r.originalStats.cells)),tightCells:sum(rr.map(r=>r.tightStats.cells)),originalTransitions:sum(rr.map(r=>r.originalStats.transitions)),tightTransitions:sum(rr.map(r=>r.tightStats.transitions)),selectedTight:rr.filter(r=>r.selected==='tight').length}
 }
 return {cases:rows.length,checks,sideChecks,all:aggregate(rows),splits:Object.fromEntries(['development','validation'].map(s=>[s,aggregate(rows.filter(r=>r.split===s))])),rows}
}
if(typeof process!=='undefined'&&process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)console.log(JSON.stringify(experiment059(),null,2));
