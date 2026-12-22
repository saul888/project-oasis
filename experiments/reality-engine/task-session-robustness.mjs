import {createJointTracker} from './joint-change-certificates.mjs'
import {tightExtrema} from './adaptive-oracle-selection.mjs'
import {selectTaskRead} from './extrema-regression-audit.mjs'
import {pathToFileURL} from 'node:url'

// Isolated controller candidate: no actuation, no truth access. Reject
// inconsistent observations and latch fault until a new session is created.
export function createTaskSession(cfg,createTracker=createJointTracker,oracle=tightExtrema,select=selectTaskRead){
 const {initial,E,B,w,threshold,cost,history}=cfg,n=initial.length;
 const check=(p,m)=>{if(!p)throw Error(m)},sum=a=>a.reduce((s,x)=>s+x,0);
 check(n>0&&initial.every(x=>x===0||x===1),'bad initial state');
 check(Number.isSafeInteger(E)&&E>=0&&E<=(Number.MAX_SAFE_INTEGER-1)/2&&Number.isSafeInteger(B)&&B>=0,'bad budgets');
 check(w.length===n&&w.every(Number.isSafeInteger)&&Number.isSafeInteger(sum(w.map(Math.abs)))&&Number.isSafeInteger(threshold),'unsafe task arithmetic');
 check(cost.length===n&&cost.every(x=>Number.isSafeInteger(x)&&x>0),'bad prices');
 const a=createTracker(initial.slice(),E,B),counts=initial.map(()=>[0,0]);
 let fault=null,expected=null,finished=false;
 for(const {k,obs} of history){
  check(Number.isSafeInteger(k)&&k>=0&&k<=n&&Array.isArray(obs)&&new Set(obs.map(x=>x[0])).size===obs.length&&obs.every(([i,y])=>Number.isInteger(i)&&i>=0&&i<n&&(y===0||y===1)),'bad history');
  if(!a.update(k,obs)){fault='inconsistent history';break}
 }
 const snapshot=a.snapshot();
 function decide(){
  if(fault)return {status:'fault',reason:fault};
  const q=a.noisyRange(w,E,B,counts);
  if(!q){fault='inconsistent transcript';return {status:'fault',reason:fault}}
  if(q[0]>=threshold||q[1]<threshold){finished=true;expected=null;return {status:'certified',answer:Number(q[0]>=threshold),range:q}}
  const m=oracle(snapshot,E,B,w,threshold,counts),i=select(m,w,cost,E,counts);
  if(i===null||!Number.isInteger(i)||i<0||i>=n||sum(counts[i])>=2*E+1){fault='no admissible query';return {status:'fault',reason:fault}}
  expected=i;return {status:'observe',i,range:q}
 }
 return {start:decide,read(i,y){
  if(fault)return {status:'fault',reason:fault};
  if(finished)return {status:'fault',reason:'session already certified'};
  if(expected===null||i!==expected||!(y===0||y===1)){fault='invalid or unsolicited report';return {status:'fault',reason:fault}}
  counts[i][y]++;return decide()
 },counts:()=>counts.map(x=>x.slice())}
}

export function experiment060(createTracker=createJointTracker,oracle=tightExtrema,select=selectTaskRead){
 const check=(p,m)=>{if(!p)throw Error(m)},sum=a=>a.reduce((s,x)=>s+x,0),same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const pop=x=>{let p=0;while(x){x&=x-1;p++}return p};
 let marginalChecks=0,rangeChecks=0,sideChecks=0,emptyTranscripts=0,consistentTranscripts=0,emptyHistories=0,historyChecks=0,endpointChecks=0,trajectoryChecks=0,actionChecks=0,protocolChecks=0;
 const rows=[];
 for(const n of [3,4,6,8])for(const E of [0,1,2,4])for(const B of [0,2])for(const seed of [60001,60002,60003]){
  const r=rng(seed+31*n+97*E+271*B),N=2**n,initial=Array.from({length:n},()=>Number(r()<.5)),truth=initial.slice(),a=createTracker(initial,E,B);
  const history=[];let used=0,excess=0;
  let dp=Array.from({length:E+1},()=>Array(N).fill(Infinity));dp[0][sum(initial.map((v,i)=>v<<i))]=0;
  for(let t=0;t<3;t++){
   let k=seed===60003?0:Math.min(n,Math.ceil(n/3)),l=k+Number(B>excess&&t>0);
   excess+=l-k;
   const ids=Array.from({length:n},(_,i)=>i);
   for(let j=0;j<l;j++){const q=j+Math.floor(r()*(n-j));[ids[j],ids[q]]=[ids[q],ids[j]];truth[ids[j]]^=1}
   const obs=truth.flatMap((v,i)=>r()<.7?[[i,v]]:[]);
   if(seed===60003&&t===0){obs.splice(0,obs.length,...initial.map((v,i)=>[i,1-v]))}
   else if(used<E&&obs.length&&t!==1){obs[0][1]^=1;used++}
   history.push({k,obs});
   const next=Array.from({length:E+1},()=>Array(N).fill(Infinity));
   for(let x=0;x<N;x++)for(let y=0;y<N;y++){
    const m=sum(obs.map(([i,v])=>Number(((y>>i)&1)!==v))),d=Math.max(0,pop(x^y)-k);
    for(let e=0;e+m<=E;e++)if(dp[e][x]+d<=B)next[e+m][y]=Math.min(next[e+m][y],dp[e][x]+d)
   }dp=next;
   const exists=dp.some(row=>row.some(v=>v<=B));const accepted=a.update(k,obs);
   check(exists===accepted,'historical acceptance mismatch');historyChecks++;
   for(let x=0;x<N;x++){
    const bits=Array.from({length:n},(_,i)=>(x>>i)&1),p=a.endpoint(bits);
    for(let e=0;e<=E;e++){const v=Math.min(...dp.slice(0,e+1).map(row=>row[x]));check(p[e]===v,'historical endpoint mismatch');endpointChecks++}
   }
   if(!accepted){emptyHistories++;break}
  }
  const w=Array.from({length:n},(_,i)=>seed===60002?(i%2?1:-1)*2**(40+i):Math.floor(r()*13)-6);
  const b=sum(w.map((v,i)=>v*truth[i]))+Number(seed%2===0),cost=Array.from({length:n},()=>1+Math.floor(r()*5));
  const worlds=Array.from({length:N},(_,x)=>({bits:Array.from({length:n},(_,i)=>(x>>i)&1),min:dp.findIndex(z=>z[x]<=B)})).filter(x=>x.min>=0).map(x=>({...x,v:sum(x.bits.map((v,i)=>v*w[i]))}));
  const compatible=c=>worlds.map(x=>({...x,e:x.min+sum(x.bits.map((v,i)=>c[i][1-v]))})).filter(x=>x.e<=E);
  const explicit=c=>{
   const xs=compatible(c),m=Array.from({length:n},()=>[[Infinity,Infinity],[Infinity,Infinity]]);
   for(const x of xs)for(let i=0;i<n;i++){const s=Number(x.v>=b),v=x.bits[i];m[i][s][v]=Math.min(m[i][s][v],x.e)}
   return {m,q:xs.length?[Math.min(...xs.map(x=>x.v)),Math.max(...xs.map(x=>x.v))]:null}
  };
  const cfg={initial,E,B,w,threshold:b,cost,history};
  if(!worlds.length){
   const s=createTaskSession(cfg,createTracker,oracle,select);check(s.start().status==='fault'&&s.read(0,0).status==='fault','history fail-open');protocolChecks+=2;
   rows.push({n,E,B,seed,worlds:0});continue
  }
  const snapshot=a.snapshot(),blank=()=>Array.from({length:n},()=>[0,0]);
  let feasible=0,infeasible=0;
  for(let j=0;j<24;j++){
   const c=blank();
   if(j===1){c[0]=[E+1,E+1]}
   else if(j>1)for(let k=0;k<Math.floor(r()*(2*n+2*E+1));k++)c[Math.floor(r()*n)][Number(r()<.5)]++;
   const p=oracle(snapshot,E,B,w,b,c),ref=explicit(c),q=a.noisyRange(w,E,B,c);
   check(same(p,ref.m),'task marginal mismatch');marginalChecks+=4*n;
   check(same(q,ref.q),'range mismatch');rangeChecks++;
   if(q){consistentTranscripts++;feasible++}else{emptyTranscripts++;infeasible++}
   for(let i=0;i<n;i++)for(const y of [0,1]){
    const cc=c.map(v=>v.slice());cc[i][y]++;
    const v=explicit(cc).q,sides=p[i].map(m=>Math.min(m[y],m[1-y]+1)<=E);
    check(same(sides,v?[v[0]<b,v[1]>=b]:[false,false]),'side update mismatch');sideChecks+=2
   }
  }
  // One admissible adversarial trajectory per reachable root. Select the
  // report leaving the largest compatible support, with deterministic tie.
  const s=createTaskSession(cfg,createTracker,oracle,select);let result=s.start(),reads=0;
  while(result.status==='observe'){
   const c=s.counts(),ref=explicit(c);check(result.i===select(ref.m,w,cost,E,c),'selection mismatch');actionChecks++;
   const kids=[0,1].map(y=>{const cc=c.map(v=>v.slice());cc[result.i][y]++;return {y,size:compatible(cc).length}}).sort((a,b)=>b.size-a.size||a.y-b.y);
   check(kids[0].size>0,'no feasible report');result=s.read(result.i,kids[0].y);reads++;check(reads<=n*(2*E+1),'read limit');
  }
  check(result.status==='certified','valid path fault');check(compatible(s.counts()).every(x=>Number(x.v>=b)===result.answer),'unsafe certificate');trajectoryChecks++;
  check(s.read(0,0).status==='fault','post-terminal read accepted');protocolChecks++;
  const bad=createTaskSession(cfg,createTracker,oracle,select),first=bad.start();
  if(first.status==='observe'){
   check(bad.read(first.i,2).status==='fault'&&bad.read(first.i,0).status==='fault','fault did not latch');protocolChecks+=2
  }
  rows.push({n,E,B,seed,worlds:worlds.length,branches:snapshot.branches.length,feasible,infeasible,reads})
 }
 // Explicit fail-closed inconsistent report on a still-ambiguous task:
 // two bits, no errors, initial fixed bit 0 and one free bit? construct
 // no-change task already terminal, test malformed configuration instead.
 for(const cfg of [
  {initial:[0],E:0,B:0,w:[Number.MAX_SAFE_INTEGER+1],threshold:0,cost:[1],history:[]},
  {initial:[0],E:0,B:0,w:[1],threshold:0,cost:[0],history:[]},
  {initial:[0],E:0,B:0,w:[1],threshold:0,cost:[1],history:[{k:0,obs:[[0,0],[0,1]]}]}
 ]){let rejected=false;try{createTaskSession(cfg,createTracker,oracle,select)}catch{rejected=true}check(rejected,'bad config accepted');protocolChecks++}
 return {cases:rows.length,historyChecks,endpointChecks,marginalChecks,rangeChecks,sideChecks,emptyTranscripts,consistentTranscripts,emptyHistories,trajectoryChecks,actionChecks,protocolChecks,rows}
}
if(typeof process!=='undefined'&&process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)console.log(JSON.stringify(experiment060(),null,2));
