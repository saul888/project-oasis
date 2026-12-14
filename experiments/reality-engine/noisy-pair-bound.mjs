import {createJointTracker} from './joint-change-certificates.mjs'
export function experiment048(createTracker=createJointTracker,clock=()=>Date.now()){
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

 const blank=n=>Array.from({length:n},()=>[0,0]),inc=(c,i,v)=>c.map((a,j)=>j===i?a.map((b,y)=>b+Number(y===v)):a);
 function solve(states,n,E,w,b,cost,mode,audit=null){
  const start=clock(),limit=2*E+1,memo=new Map(),supports=new Map(),bounds=new Map(),order=Array.from({length:n},(_,i)=>i).sort((a,b)=>cost[a]-cost[b]||a-b);
  let nodes=0,branches=0,pruned=0,pairVisits=0,supportChecks=0,boundCalls=0,earlyChildStops=0;
  const key=c=>c.flat().join(",");
  function get(c){
   const k=key(c);if(supports.has(k))return supports.get(k);
   const pos=[],neg=[];let lo=Infinity,hi=-Infinity;
   for(const x of states){
    let r=E-x.min;for(let i=0;i<n&&r>=0;i++)r-=c[i][1-x.bits[i]];
    supportChecks++;if(r<0)continue;
    const val=sum(w.map((v,i)=>v*x.bits[i]));lo=Math.min(lo,val);hi=Math.max(hi,val);
    (val>=b?pos:neg).push({x:x.x,r});
   }
   const q={pos,neg,lo,hi};supports.set(k,q);return q
  }
  function bound(c){
   const k=key(c);if(bounds.has(k))return bounds.get(k);
   const q=get(c);let v=0;boundCalls++;
   const left=c.map(a=>limit-sum(a));
   for(const x of q.pos)for(const y of q.neg){
    pairVisits++;
    let need=x.r+y.r+1,costSum=0,mask=x.x^y.x;
    for(const i of order)if(mask&(1<<i)){
     const take=Math.min(left[i],need);need-=take;costSum+=take*cost[i];if(!need)break
    }
    if(need)costSum=Infinity;
    v=Math.max(v,costSum);
   }
   bounds.set(k,v);return v
  }
  function dfs(c){
   const k=key(c);if(memo.has(k))return memo.get(k);
   const q=get(c);check(q.pos.length||q.neg.length,"infeasible transcript");
   nodes++;
   if(!q.pos.length||!q.neg.length){const z={v:0,i:null,answer:Number(!!q.pos.length)};memo.set(k,z);return z}
   const candidates=[];
   for(let i=0;i<n;i++)if(sum(c[i])<limit){
    const kids=[0,1].map(y=>inc(c,i,y)).filter(d=>{const p=get(d);return p.pos.length||p.neg.length});
    const width=Math.max(...kids.map(d=>{const p=get(d);return p.hi-p.lo}));
    candidates.push({i,kids,score:((q.hi-q.lo)-width)/cost[i]})
   }
   check(candidates.length,"ambiguous despite cap");
   candidates.sort((a,b)=>b.score-a.score||cost[a.i]-cost[b.i]||a.i-b.i);
   let best={v:Infinity,i:null,answer:null};
   function worse(v,i){return v>best.v||(v===best.v&&best.i!==null&&i>best.i)}
   for(const a of candidates){
    if(worse(cost[a.i],a.i)){pruned++;continue}
    let kids=a.kids;
    if(mode!=="plain"){
     const ranked=kids.map(d=>({d,v:bound(d)})).sort((x,y)=>y.v-x.v);
     const lb=cost[a.i]+ranked[0].v;
     if(audit){
      const exact=audit(c,a.i);
      check(lb<=exact,"inadmissible forced-action bound")
     }
     if(worse(lb,a.i)){pruned++;continue}
     kids=ranked.map(x=>x.d);
    }
    branches++;let v=0,cut=false;
    for(const d of kids){
     v=Math.max(v,dfs(d).v);
     // All policies get the same partial-child cutoff.
     if(worse(cost[a.i]+v,a.i)){earlyChildStops++;cut=true;break}
    }
    if(cut)continue;
    v+=cost[a.i];if(v<best.v||(v===best.v&&(best.i===null||a.i<best.i)))best={v,i:a.i,answer:null};
    // Optional whole-node bound; tie is preserved by checking remaining lower-index probes.
    if(mode==="pair-node"&&best.v===bound(c)&&candidates.every(z=>z.i>=best.i)){break}
   }
   check(Number.isFinite(best.v),"no finite plan");memo.set(k,best);return best
  }
  const root=dfs(blank(n));return {root,dfs,get,bound,stats:()=>({nodes,branches,pruned,pairVisits,supportChecks,boundCalls,earlyChildStops,elapsedMs:clock()-start})}
 }
 const rows=[];let auditChecks=0,adversarialLeaves=0;
 for(const [n,E,B] of [[3,1,1],[4,1,1],[3,2,2]])for(const seed of [48001,48002,48003,48004,48005,48006]){
  const {states,r}=world(n,E,B,seed+n*19+E*11);
  const w=Array.from({length:n},()=>1+Math.floor(r()*6)),b=Math.ceil(sum(w)/2),cost=Array.from({length:n},()=>1+Math.floor(r()*5));
  // Independent reference: no pair bounds, no partial-child cutoff.
  const m=new Map();
  function ref(c){
   const k=c.flat().join(",");if(m.has(k))return m.get(k);
   const feasible=states.filter(x=>x.min+sum(x.bits.map((v,i)=>c[i][1-v]))<=E);
   if(!feasible.length)return null;
   const ans=feasible.map(x=>Number(sum(w.map((v,i)=>v*x.bits[i]))>=b));
   if(ans.every(v=>v===ans[0])){const z={v:0,i:null,answer:ans[0]};m.set(k,z);return z}
   let best={v:Infinity,i:null,answer:null};
   for(let i=0;i<n;i++)if(sum(c[i])<2*E+1){
    const a=[0,1].map(v=>ref(inc(c,i,v))).filter(x=>x!==null);
    const v=cost[i]+Math.max(...a.map(z=>z.v));
    if(v<best.v)best={v,i,answer:null}
   }
   m.set(k,best);return best
  }
  const truth=ref(blank(n));
  const audit=(c,i)=>{auditChecks++;return cost[i]+Math.max(...[0,1].map(v=>ref(inc(c,i,v))).filter(x=>x!==null).map(z=>z.v))};
  const stats={};const modes=["plain","pair","pair-node"];
  for(const mode of modes){
   const s=solve(states,n,E,w,b,cost,mode,mode==="plain"?null:audit);
   check(JSON.stringify(s.root)===JSON.stringify(truth),"optimal decision mismatch");
   let worst=0;
   for(const x of states){
    function walk(c,used,paid){
     const z=s.dfs(c);
     if(z.i===null){check(z.answer===Number(sum(w.map((v,i)=>v*x.bits[i]))>=b),"wrong leaf");adversarialLeaves++;worst=Math.max(worst,paid);return}
     for(const y of [0,1]){const e=Number(y!==x.bits[z.i]);if(x.min+used+e<=E)walk(inc(c,z.i,y),used+e,paid+cost[z.i])}
    }
    walk(blank(n),0,0)
   }
   check(worst===truth.v,"cost mismatch");
   stats[mode]={...s.stats(),times:[]};
  }
  // Timing is separate from exhaustive validation and repeated leaf traversal.
  for(let rep=0;rep<3;rep++)for(const mode of (rep%2?modes.slice().reverse():modes)){
   const s=solve(states,n,E,w,b,cost,mode);check(JSON.stringify(s.root)===JSON.stringify(truth),"timed root mismatch");stats[mode].times.push(s.stats().elapsedMs);
   const st=s.stats();for(const k of ["nodes","branches","pruned","pairVisits","supportChecks","boundCalls","earlyChildStops"])stats[mode][k]=st[k];
  }
  for(const v of Object.values(stats))v.elapsedMs=v.times.slice().sort((a,b)=>a-b)[1];
  rows.push({n,E,B,seed,states:states.length,w,b,cost,optimalCost:truth.v,...stats});
 }
 const totals={};for(const mode of ["plain","pair","pair-node"])totals[mode]=Object.fromEntries(["nodes","branches","pruned","pairVisits","supportChecks","boundCalls","earlyChildStops","elapsedMs"].map(k=>[k,sum(rows.map(r=>r[mode][k]))]));
 return {cases:rows.length,auditChecks,adversarialLeaves,totals,rows}
}
