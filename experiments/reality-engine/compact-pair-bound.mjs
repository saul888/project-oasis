import {createJointTracker} from './joint-change-certificates.mjs'
export function compactPair(snapshot,E,B,w,threshold,cost,counts,stats={visits:0,states:0,pairs:0}){
 const {n,t,r,s,branches}=snapshot,limit=2*E+1;
 const order=Array.from({length:n},(_,i)=>i).sort((a,b)=>r[b]-r[a]||a-b),left=counts.map(c=>limit-c[0]-c[1]);
 const caps=branches.filter(b=>b.e<=E&&b.d<=B).map(b=>{
  const cap=Array(n+1).fill(n);
  for(let j=0;j<s.length;j++){
   const k=r.reduce((z,v)=>z+Number(v>=s[j]),0);cap[k]=Math.min(cap[k],b.q[j]+B-b.d);
  }
  // Tighten earlier prefixes using all later constraints.
  for(let j=n-1;j>=0;j--)cap[j]=Math.min(cap[j],cap[j+1]);
  return {...b,cap}
 });
 const minTail=Array(n+1).fill(0),maxTail=Array(n+1).fill(0);
 for(let j=n-1;j>=0;j--){minTail[j]=minTail[j+1]+Math.min(0,w[order[j]]);maxTail[j]=maxTail[j+1]+Math.max(0,w[order[j]])}
 let best=0;
 // Sum of K cheapest remaining distinguishing slots equals max_lambda
 // [lambda*K - sum of (lambda-cost)_+ over those slots].
 for(const a of caps)for(const b of caps){
  stats.pairs++;
  for(const lambda of [...new Set(cost)]){
   const ra=E-a.e,rb=E-b.e;
   // Keep maximum objective for each (flip counts, mismatch counts, task sums).
   // Task sums must be exact signed integers; values are not endpoint identities.
   let layer=new Map([["0,0,0,0,0,0",{f:0,g:0,z:0,h:0,x:0,y:0,v:lambda*(ra+rb+1)}]]);
   for(let j=0;j<n&&layer.size;j++){
    const i=order[j],next=new Map(),pen=left[i]*Math.max(0,lambda-cost[i]);
    const av=r[i]===t+1?[a.last[i]]:[0,1],bv=r[i]===t+1?[b.last[i]]:[0,1];
    for(const p of layer.values())for(const x of av)for(const y of bv){
     stats.visits++;
     const f=p.f+Number(x!==a.last[i]),g=p.g+Number(y!==b.last[i]),z=p.z+counts[i][1-x],h=p.h+counts[i][1-y],X=p.x+w[i]*x,Y=p.y+w[i]*y;
     if(f>a.cap[j+1]||g>b.cap[j+1]||z>ra||h>rb||X+maxTail[j+1]<threshold||Y+minTail[j+1]>=threshold)continue;
     const v=p.v-lambda*(counts[i][1-x]+counts[i][1-y])-Number(x!==y)*pen;
     const key=[f,g,z,h,X,Y].join(","),old=next.get(key);
     if(!old||v>old.v)next.set(key,{f,g,z,h,x:X,y:Y,v});
    }
    layer=next;stats.states+=layer.size;
   }
   for(const p of layer.values())if(p.x>=threshold&&p.y<threshold)best=Math.max(best,p.v);
  }
 }
 return best
}
export function experiment049(createTracker=createJointTracker,bound=compactPair,clock=()=>Date.now()){
 const check=(v,m)=>{if(!v)throw Error(m)},sum=a=>a.reduce((s,x)=>s+x,0),rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const blank=n=>Array.from({length:n},()=>[0,0]),inc=(c,i,v)=>c.map((a,j)=>j===i?a.map((x,k)=>x+Number(k===v)):a);
 function explicit(a,n,E,B,w,b,cost,c){
  const pos=[],neg=[],left=c.map(x=>2*E+1-sum(x)),ord=Array.from({length:n},(_,i)=>i).sort((i,j)=>cost[i]-cost[j]);
  for(let x=0;x<2**n;x++){
   const bits=Array.from({length:n},(_,i)=>(x>>i)&1),m=a.endpoint(bits).findIndex(v=>v<=B);
   if(m<0)continue;const r=E-m-sum(bits.map((v,i)=>c[i][1-v]));if(r<0)continue;
   (sum(bits.map((v,i)=>w[i]*v))>=b?pos:neg).push({x,r});
  }
  let best=0;
  for(const p of pos)for(const q of neg){
   let k=p.r+q.r+1,v=0;
   for(const i of ord)if((p.x^q.x)&(1<<i)){const take=Math.min(k,left[i]);v+=take*cost[i];k-=take}
   check(k===0,"insufficient separating slots");best=Math.max(best,v);
  }return best
 }
 let exactChecks=0,positive=0,zero=0,visits=0,dpStates=0;
 const rows=[];
 for(const n of [3,4,6,8])for(const E of [0,1,2])for(const B of [0,2])for(const seed of [49001,49002,49003]){
  const r=rng(seed+n*13+E*31+B*17),truth=Array.from({length:n},()=>Number(r()<.5)),a=createTracker(truth,E,B);let err=0,extra=0;
  for(let t=1;t<=5;t++){
   const k=Math.floor(r()*2),cnt=k+Number(B>extra&&t===3);extra+=cnt-k;
   const ix=Array.from({length:n},(_,i)=>i);
   for(let j=0;j<cnt;j++){const p=j+Math.floor(r()*(n-j));[ix[j],ix[p]]=[ix[p],ix[j]];truth[ix[j]]^=1}
   const obs=truth.flatMap((v,i)=>r()<.4?[[i,v]]:[]);
   if(err<E&&obs.length&&r()<.3){obs[0][1]^=1;err++}check(a.update(k,obs),"inconsistent");
  }
  const snap=a.snapshot(),s={visits:0,states:0,pairs:0};let dt=0,et=0;
  for(let j=0;j<5;j++){
   const w=Array.from({length:n},()=>Math.floor(r()*7)-3),b=Math.floor(r()*11)-5,cost=Array.from({length:n},()=>1+Math.floor(r()*4)),c=blank(n);
   for(let i=0;i<n;i++)for(let k=0,l=Math.floor(r()*(2*E+2));k<l;k++)c[i][r()<.8?truth[i]:1-truth[i]]++;
   let start=clock();const v=bound(snap,E,B,w,b,cost,c,s);dt+=clock()-start;
   start=clock();const ref=explicit(a,n,E,B,w,b,cost,c);et+=clock()-start;
   check(v===ref,"compact pair mismatch "+JSON.stringify({n,E,B,seed,j,v,ref}));exactChecks++;positive+=Number(v>0);zero+=Number(v===0);
  }
  visits+=s.visits;dpStates+=s.states;rows.push({n,E,B,seed,...a.stats(),dp:s,compactMs:dt,explicitMs:et})
 }
 // Integrate the compact bound into exact planning for small cases. All modes
 // share the same nonenumerative stop oracle and tie order.
 function solve(a,n,E,B,w,b,cost,mode){
  const snap=a.snapshot(),memo=new Map(),ranges=new Map(),bounds=new Map(),stats={nodes:0,branches:0,pruned:0,visits:0,states:0,pairs:0};
  const key=c=>c.flat().join(",");
  function get(c){const k=key(c);if(!ranges.has(k))ranges.set(k,a.noisyRange(w,E,B,c));return ranges.get(k)}
  function lb(c){const k=key(c);if(!bounds.has(k))bounds.set(k,bound(snap,E,B,w,b,cost,c,stats));return bounds.get(k)}
  function dfs(c){
   const k=key(c);if(memo.has(k))return memo.get(k);stats.nodes++;
   const q=get(c);check(q,"bad transcript");
   if(q[0]>=b||q[1]<b){const z={v:0,i:null};memo.set(k,z);return z}
   const cand=[];
   for(let i=0;i<n;i++)if(sum(c[i])<2*E+1){
    const kids=[0,1].map(y=>inc(c,i,y)).filter(x=>get(x));
    const width=Math.max(...kids.map(x=>get(x)[1]-get(x)[0]));cand.push({i,kids,score:((q[1]-q[0])-width)/cost[i]})
   }
   cand.sort((a,b)=>b.score-a.score||cost[a.i]-cost[b.i]||a.i-b.i);
   let best={v:Infinity,i:null};
   const worse=(v,i)=>v>best.v||(v===best.v&&best.i!==null&&i>best.i);
   for(const z of cand){
    if(worse(cost[z.i],z.i)){stats.pruned++;continue}
    let kids=z.kids;
    if(mode==="compact"){
     const ranked=kids.map(x=>({x,v:lb(x)})).sort((a,b)=>b.v-a.v);
     if(worse(cost[z.i]+ranked[0].v,z.i)){stats.pruned++;continue}
     kids=ranked.map(x=>x.x)
    }
    stats.branches++;let v=0,cut=false;
    for(const x of kids){v=Math.max(v,dfs(x).v);if(worse(v+cost[z.i],z.i)){cut=true;break}}
    if(!cut){v+=cost[z.i];if(v<best.v||(v===best.v&&z.i<best.i))best={v,i:z.i}}
   }
   check(Number.isFinite(best.v),"no plan");memo.set(k,best);return best
  }
  const start=clock(),root=dfs(blank(n));
  return {root,...stats,rangeCalls:ranges.size,boundCalls:bounds.size,ms:clock()-start}
 }
 const plans=[];
 for(const n of [3,4])for(const seed of [49101,49102,49103,49104]){
  const E=1,B=1,r=rng(seed),initial=Array.from({length:n},()=>Number(r()<.5)),a=createTracker(initial,E,B);
  check(a.update(1,initial.flatMap((v,i)=>r()<.35?[[i,v]]:[])),"bad history");
  const w=Array.from({length:n},()=>1+Math.floor(r()*4)),b=Math.ceil(sum(w)/2),cost=Array.from({length:n},()=>1+Math.floor(r()*3));
  const results={};for(const mode of ["plain","compact"]){const runs=[];for(let j=0;j<3;j++)runs.push(solve(a,n,E,B,w,b,cost,mode));results[mode]={...runs[0],ms:runs.map(x=>x.ms).sort((a,b)=>a-b)[1]}}
  check(JSON.stringify(results.plain.root)===JSON.stringify(results.compact.root),"plan changed");
  plans.push({n,seed,w,b,cost,...results});
 }
 // Larger exact oracle cases: single sparse-change epoch, positive unit task
 // coefficients. Deliberately structured to avoid claiming general scalability.
 const large=[];
 for(const n of [32,64,128]){
  const a=createTracker(Array(n).fill(0),1,1);check(a.update(1,[]),"bad large history");
  const w=Array(n).fill(1),b=1,cost=Array(n).fill(1),c=blank(n),s={visits:0,states:0,pairs:0},start=clock();
  const v=bound(a.snapshot(),1,1,w,b,cost,c,s);check(v===3,"large known bound mismatch");
  large.push({n,bound:v,...s,ms:clock()-start})
 }
 const total={};for(const mode of ["plain","compact"])total[mode]=Object.fromEntries(["nodes","branches","pruned","rangeCalls","boundCalls","visits","states","ms"].map(k=>[k,sum(plans.map(p=>p[mode][k]))]));
 return {histories:rows.length,exactChecks,positive,zero,visits,dpStates,compactMs:sum(rows.map(r=>r.compactMs)),explicitMs:sum(rows.map(r=>r.explicitMs)),planCases:plans.length,total,large,rows,plans}
}
