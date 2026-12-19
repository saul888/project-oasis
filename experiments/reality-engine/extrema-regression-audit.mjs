import {createJointTracker} from './joint-change-certificates.mjs'
import {taskMarginals} from './task-conditioned-marginals.mjs'
import {extremaTaskMarginals,repeatedTaskMarginals} from './extrema-task-marginals.mjs'
import {pathToFileURL} from 'node:url'

// True lexicographic policy ranking, without the 056 scalar multiplier.
export function selectTaskRead(m,w,cost,E,counts){
 const cand=[];
 for(let i=0;i<w.length;i++){
  const p=m[i],bits=[0,1].map(v=>Math.min(p[0][v],p[1][v]));
  if(bits.some(v=>v>E)||counts[i][0]+counts[i][1]>=2*E+1)continue;
  const before=Math.max(...p.map(s=>Math.min(...s)));
  const after=[0,1].map(y=>p.map(s=>Math.min(s[y],s[1-y]+1))).filter(s=>Math.min(...s)<=E);
  const gain=Math.min(...after.map(s=>Math.min(E+1,Math.max(...s))))-before;
  cand.push({i,gain:gain/cost[i],tie:Math.abs(w[i])/(cost[i]*(E-Math.max(...bits)+1))})
 }
 cand.sort((a,b)=>b.gain-a.gain||b.tie-a.tie||cost[a.i]-cost[b.i]||a.i-b.i);
 return cand[0]?.i??null
}
export function experiment058(createTracker=createJointTracker,old=taskMarginals,fast=extremaTaskMarginals,ref=repeatedTaskMarginals,clock=()=>Date.now()){
 const check=(x,m)=>{if(!x)throw Error(m)},sum=a=>a.reduce((s,x)=>s+x,0),same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const median=a=>a.slice().sort((a,b)=>a-b)[Math.floor(a.length/2)];
 const rows=[];let refChecks=0,oldChecks=0,actionChecks=0,legacyChecks=0,legacyDifferences=0,terminalChecks=0;
 function trial(n,E,B,seed,regime){
  const r=rng(seed+n*31+E*97+B*271),initial=Array.from({length:n},()=>Number(r()<.5)),truth=initial.slice(),a=createTracker(initial,E,B);
  let errors=0;const history=[];
  const epochs=regime==='dense'?4:3;
  for(let t=0;t<epochs;t++){
   const k=regime==='dense'?Math.ceil(n/3):Math.min(n,2);
   const l=Math.min(n,k+Number(B>0&&t===1)),ids=Array.from({length:n},(_,i)=>i);
   for(let j=0;j<l;j++){const q=j+Math.floor(r()*(n-j));[ids[j],ids[q]]=[ids[q],ids[j]];truth[ids[j]]^=1}
   // Dense observations bounded to 6 per epoch to limit tracker branching.
   const obs=truth.flatMap((v,i)=>r()<(regime==='dense'?.7:.12)?[[i,v]]:[]).slice(0,6);
   if(errors<E&&obs.length&&t%2===0){obs[0][1]^=1;errors++}
   history.push({k,obs});check(a.update(k,obs),'history rejected');
  }
  const w=Array.from({length:n},(_,i)=>regime==='wide'?(i%2?1:-1)*(1+Math.floor(r()*100000)):Math.floor(r()*13)-6);
  if(w.every(x=>x===0))w[0]=1;
  const b=sum(w.map((x,i)=>x*truth[i]))+Number(seed%2===0),cost=Array.from({length:n},()=>1+Math.floor(r()*5));
  const counts=Array.from({length:n},()=>[0,0]);
  const snapshot=a.snapshot(),oldEnabled=n<=8;
  const timings={fast:[],ref:[],old:[]};let p,q;
  const methods=oldEnabled?['fast','ref','old']:['fast','ref'];
  function run(mode){
   const start=clock();let z;
   if(mode==='fast')z=fast(snapshot,E,B,w,b,counts);
   else if(mode==='ref')z=ref(a,n,E,B,w,b,counts);
   else z=old(snapshot,E,B,w,b,counts);
   return {z,ms:clock()-start}
  }
  // Warmup, then five repetitions with rotating method order.
  for(const m of methods)run(m);
  for(let repeat=0;repeat<5;repeat++)for(let j=0;j<methods.length;j++){
   const m=methods[(j+repeat)%methods.length],{z,ms}=run(m);
   timings[m].push(ms);
   if(m==='fast'){if(p)check(same(p,z),'unstable fast oracle');p=z}
   if(m==='ref'){if(q)check(same(q,z),'unstable reference');q=z}
   if(m==='old')check(same(z,p??fast(snapshot,E,B,w,b,counts)),'old mismatch')
  }
  check(same(p,q),'root mismatch');refChecks+=4*n;if(oldEnabled)oldChecks+=4*n;
  // Run actual admissible diagnostic trajectory. Both exact oracles must
  // select same action under lexicographic ranking; compare old scalar tie.
  let reads=0,paid=0;
  while(true){
   const range=a.noisyRange(w,E,B,counts);check(range,'truth excluded');
   if(range[0]>=b||range[1]<b){
    check(Number(range[0]>=b)===Number(sum(w.map((x,i)=>x*truth[i]))>=b),'wrong terminal');terminalChecks++;break
   }
   const m=fast(snapshot,E,B,w,b,counts),reference=ref(a,n,E,B,w,b,counts);
   check(same(m,reference),'trajectory marginal mismatch');refChecks+=4*n;
   if(oldEnabled){check(same(m,old(snapshot,E,B,w,b,counts)),'trajectory old mismatch');oldChecks+=4*n}
   const i=selectTaskRead(m,w,cost,E,counts);
   check(i!==null&&i===selectTaskRead(reference,w,cost,E,counts),'action mismatch');actionChecks++;
   const legacy=[];
   for(let j=0;j<n;j++){
    const p=m[j],bits=[0,1].map(v=>Math.min(p[0][v],p[1][v]));
    if(bits.some(v=>v>E)||sum(counts[j])>=2*E+1)continue;
    const before=Math.max(...p.map(s=>Math.min(...s)));
    const after=[0,1].map(y=>p.map(s=>Math.min(s[y],s[1-y]+1))).filter(s=>Math.min(...s)<=E);
    const gain=Math.min(...after.map(s=>Math.min(E+1,Math.max(...s))))-before;
    legacy.push({i:j,score:gain/cost[j]*1000000+Math.abs(w[j])/(cost[j]*(E-Math.max(...bits)+1))})
   }
   legacy.sort((a,b)=>b.score-a.score||cost[a.i]-cost[b.i]||a.i-b.i);
   legacyChecks++;legacyDifferences+=Number(legacy[0].i!==i);
   const err=Number(errors<E&&r()<.35);errors+=err;counts[i][truth[i]^err]++;reads++;paid+=cost[i];
   check(reads<=n*(2*E+1),'read cap')
  }
  rows.push({n,E,B,seed,regime,branches:snapshot.branches.length,history,initial,w,b,cost,reads,paid,errors,timings,median:Object.fromEntries(methods.map(m=>[m,median(timings[m])]))})
 }
 for(const n of [4,6,8])for(const E of [2,3])for(const regime of ['dense','wide'])for(const seed of [58001,58002])trial(n,E,1,seed,regime);
 for(const n of [12,16,24])for(const E of [2,3])for(const regime of ['dense','wide'])trial(n,E,1,58901,regime);
 return {cases:rows.length,refChecks,oldChecks,actionChecks,legacyChecks,legacyDifferences,terminalChecks,rows}
}
if(typeof process!=='undefined'&&process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)console.log(JSON.stringify(experiment058(),null,2));
