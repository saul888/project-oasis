import {createJointTracker} from './joint-change-certificates.mjs'
import {compactPair} from './compact-pair-bound.mjs'

// 051: exact pruning with a conservative upper gate. No new dependencies.
export function experiment051(createTracker=createJointTracker,bound=compactPair,clock=()=>Date.now()){
 const sum=a=>a.reduce((s,v)=>s+v,0),check=(x,m)=>{if(!x)throw Error(m)};
 const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const blank=n=>Array.from({length:n},()=>[0,0]);
 const inc=(c,i,v)=>c.map((a,j)=>j===i?a.map((x,k)=>x+Number(k===v)):a);
 function solve(a,n,E,B,w,b,cost,mode){
  const snapshot=a.snapshot(),memo=new Map(),ranges=new Map(),bounds=new Map();
  const stats={nodes:0,branches:0,pruned:0,visits:0,states:0,pairs:0,gateSkips:0,boundCuts:0};
  const key=c=>c.flat().join(',');
  const get=c=>{const k=key(c);if(!ranges.has(k))ranges.set(k,a.noisyRange(w,E,B,c));return ranges.get(k)};
  const terminal=q=>q[0]>=b||q[1]<b;
  const lb=c=>{const k=key(c);if(!bounds.has(k))bounds.set(k,terminal(get(c))?0:bound(snapshot,E,B,w,b,cost,c,stats));return bounds.get(k)};
  // Each feasible opposite pair needs <=2E+1 distinguishing slots.
  // Each costs <=max(cost). If even this upper bound cannot prune,
  // skip computing the exact pair lower bound; explore normally.
  const upper=(2*E+1)*Math.max(...cost);
  function dfs(c){
   const k=key(c);if(memo.has(k))return memo.get(k);
   stats.nodes++;const q=get(c);check(q,'infeasible transcript');
   if(terminal(q)){const z={v:0,i:null};memo.set(k,z);return z}
   const cand=[];
   for(let i=0;i<n;i++)if(sum(c[i])<2*E+1){
    const kids=[0,1].map(v=>inc(c,i,v)).filter(x=>get(x));
    const width=Math.max(...kids.map(x=>get(x)[1]-get(x)[0]));
    cand.push({i,kids,score:(q[1]-q[0]-width)/cost[i]})
   }
   cand.sort((a,b)=>b.score-a.score||cost[a.i]-cost[b.i]||a.i-b.i);
   let best={v:Infinity,i:null};
   const worse=(v,i)=>v>best.v||(v===best.v&&best.i!==null&&i>best.i);
   for(const z of cand){
    const price=cost[z.i];if(worse(price,z.i)){stats.pruned++;continue}
    let kids=z.kids;
    if(mode==='eager'||(mode==='gated'&&worse(price+upper,z.i))){
     const ranked=kids.map(x=>({x,v:lb(x)})).sort((a,b)=>b.v-a.v);
     if(worse(price+ranked[0].v,z.i)){stats.pruned++;stats.boundCuts++;continue}
     kids=ranked.map(x=>x.x)
    }else if(mode==='gated'){stats.gateSkips++}
    stats.branches++;let v=0,cut=false;
    for(const x of kids){v=Math.max(v,dfs(x).v);if(worse(v+price,z.i)){cut=true;break}}
    if(!cut){v+=price;if(v<best.v||(v===best.v&&z.i<best.i))best={v,i:z.i}}
   }
   check(Number.isFinite(best.v),'no plan');memo.set(k,best);return best
  }
  const start=clock(),root=dfs(blank(n));
  return {root,...stats,rangeCalls:ranges.size,boundCalls:bounds.size,ms:clock()-start}
 }
 const modes=['plain','eager','gated'],rows=[];
 for(const n of [3,4])for(const regime of ['sparse','dense'])for(const seed of [51001,51002,51003,51004]){
  const E=1,B=1,r=rng(seed+n*71+(regime==='dense'?97:0));
  const initial=Array.from({length:n},()=>Number(r()<.5)),truth=initial.slice(),a=createTracker(initial,E,B);
  for(let t=0;t<2;t++){
   const k=regime==='dense'?2:1;truth[Math.floor(r()*n)]^=1;
   const obs=truth.flatMap((v,i)=>r()<(regime==='dense'?.7:.3)?[[i,v]]:[]);
   if(t===0&&seed%2===0&&obs.length)obs[0][1]^=1;
   check(a.update(k,obs),'invalid history')
  }
  const w=Array.from({length:n},()=>1+Math.floor(r()*4)*(r()<.25?-1:1));
  if(w.every(x=>x===0))w[0]=1;
  const b=Math.floor((sum(w.map(x=>Math.max(0,x)))+sum(w.map(x=>Math.min(0,x))))/2)+1;
  const cost=Array.from({length:n},()=>1+Math.floor(r()*4));
  const runs=Object.fromEntries(modes.map(m=>[m,[]]));
  for(let repeat=0;repeat<3;repeat++)for(let j=0;j<3;j++){
   const m=modes[(j+repeat)%3];runs[m].push(solve(a,n,E,B,w,b,cost,m))
  }
  const result={};
  for(const m of modes)result[m]={...runs[m][0],ms:runs[m].map(x=>x.ms).sort((a,b)=>a-b)[1]};
  check(modes.every(m=>JSON.stringify(result[m].root)===JSON.stringify(result.plain.root)),'root mismatch');
  rows.push({n,regime,seed,w,b,cost,...result})
 }
 const fields=['nodes','branches','pruned','boundCalls','boundCuts','visits','gateSkips','ms'];
 const total=Object.fromEntries(modes.map(m=>[m,Object.fromEntries(fields.map(f=>[f,sum(rows.map(x=>x[m][f]))]))]));
 return {cases:rows.length,matched:rows.length,total,rows}
}

// Direct Node invocation: node experiments/reality-engine/lazy-pair-planning.mjs
if(typeof process!=='undefined'&&process.argv[1]&&import.meta.url===new URL('file:'+process.argv[1]).href) console.log(JSON.stringify(experiment051(),null,2));
