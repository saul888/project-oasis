// Exact bounded observation-error streaming support: union of compressed branches.
export function experiment042(auditSignatures=false){
 const assert=(x,m)=>{if(!x)throw Error(m)},sum=a=>a.reduce((s,x)=>s+x,0),rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const pc=x=>{let c=0;while(x){x&=x-1;c++}return c};
 const audit={branchChecks:0,epochs:0,maxTotalVariation:0,maxOffset:0,maxLastDifferences:0,byError:{}};
 function tracker(initial,E,prune=true){
  const n=initial.length;let t=0,r=Array(n).fill(1),s=[1],branches=[{last:initial.slice(),q:[0],e:0}];
  const stats={peak:1,generated:0,rejected:0,dominated:0,comparisons:0,peakFields:2*n+4};
  // Raw uncorrected quotas are retained ONLY for the optional test oracle.
  const nominal=auditSignatures?{last:initial.slice(),raw:[0]}:null;
  function update(k,obs){
   t++;
   if(nominal){
    nominal.raw=nominal.raw.map(x=>x+k);
    for(const [i,v] of obs){if(v!==nominal.last[i])for(let j=0;j<r[i];j++)nominal.raw[j]--;nominal.last[i]=v}
    nominal.raw.push(0);
   }const nr=r.slice();for(const [i] of obs)nr[i]=t+1;
   const ns=[...s,t+1],groups=new Map();
   for(let j=0;j<ns.length;j++){
    const count=nr.reduce((v,x)=>v+Number(x>=ns[j]),0);
    if(!groups.has(count))groups.set(count,[]);
    groups.get(count).push(j)
   }
   const merged=[...groups.values()],nextS=merged.map(a=>ns[a[0]]),out=[],byLast=new Map();
   function insert(b){
    if(!prune){out.push(b);return}
    const key=b.last.join(""),a=byLast.get(key)??[];
    function dominates(x,y){
     stats.comparisons++;
     return x.e<=y.e&&x.q.every((v,j)=>v>=y.q[j])
    }
    if(a.some(x=>dominates(x,b))){stats.dominated++;return}
    const kept=a.filter(x=>!dominates(b,x));stats.dominated+=a.length-kept.length;kept.push(b);byLast.set(key,kept)
   }
   for(const b of branches){
    function visit(i,e,last,q){
     if(q.some(x=>x<0)){stats.rejected++;return}
     if(i===obs.length){
      stats.generated++;
      const nq=[...q,0];insert({last,q:merged.map(a=>Math.min(...a.map(j=>nq[j]))),e});return
     }
     const [idx,y]=obs[i];
     for(const err of [0,1]){
      if(e+err>E)continue;
      const v=y^err,nl=last.slice(),nq=q.slice();
      if(v!==last[idx])for(let j=0;j<s.length;j++)if(r[idx]>=s[j])nq[j]--;
      nl[idx]=v;visit(i+1,e+err,nl,nq)
     }
    }
    visit(0,b.e,b.last,b.q.map(x=>x+k))
   }
   branches=prune?[...byLast.values()].flat():out;r=nr;s=nextS;
   stats.peak=Math.max(stats.peak,branches.length);
   stats.peakFields=Math.max(stats.peakFields,n+s.length+2+branches.length*(n+s.length+1));
   assert(s.length<=n+1,"too many nested sets");
   if(nominal){
    const mins=new Map();
    for(let j=0;j<nominal.raw.length;j++){
     const count=r.reduce((v,x)=>v+Number(x>=j+1),0);
     mins.set(count,Math.min(mins.get(count)??Infinity,nominal.raw[j]));
    }
    const q0=s.map(v=>mins.get(r.reduce((c,x)=>c+Number(x>=v),0)));
    audit.epochs++;
    for(const b of branches){
     const delta=b.q.map((v,j)=>v-q0[j]);
     const tv=sum(delta.slice(1).map((v,j)=>Math.abs(v-delta[j])));
     const amplitude=Math.max(...delta.map(Math.abs));
     const hd=sum(b.last.map((v,j)=>Number(v!==nominal.last[j])));
     assert(tv<=2*b.e&&amplitude<=2*b.e&&hd<=b.e,'signature complexity bound violated');
     audit.branchChecks++;audit.maxTotalVariation=Math.max(audit.maxTotalVariation,tv);audit.maxOffset=Math.max(audit.maxOffset,amplitude);audit.maxLastDifferences=Math.max(audit.maxLastDifferences,hd);
     const a=audit.byError[b.e]??={checks:0,maxVariation:0,maxOffset:0,maxLastDifferences:0};
     a.checks++;a.maxVariation=Math.max(a.maxVariation,tv);a.maxOffset=Math.max(a.maxOffset,amplitude);a.maxLastDifferences=Math.max(a.maxLastDifferences,hd);
    }
   }
   return branches.length>0
  }
  function minErrors(x){
   let e=Infinity;
   for(const b of branches)if(b.e<e&&s.every((v,j)=>x.reduce((c,z,i)=>c+Number(z!==b.last[i]&&r[i]>=v),0)<=b.q[j]))e=b.e;
   return e
  }
  function max(b,w){
   const slack=b.q.slice();let v=sum(w.map((x,i)=>x*b.last[i]));
   const order=w.map((x,i)=>({i,g:x*(1-2*b.last[i])})).filter(x=>x.g>0).sort((a,b)=>b.g-a.g||a.i-b.i);
   for(const {i,g} of order){
    const a=s.map((x,j)=>r[i]>=x?j:-1).filter(j=>j>=0);
    if(a.every(j=>slack[j]>0)){for(const j of a)slack[j]--;v+=g}
   }
   return v
  }
  function query(w,threshold){
   let min=Infinity,maximum=-Infinity,yes=Infinity,no=Infinity;
   for(const b of branches){
    const lo=-max(b,w.map(x=>-x)),hi=max(b,w);
    min=Math.min(min,lo);maximum=Math.max(maximum,hi);
    if(hi>=threshold)yes=Math.min(yes,b.e);
    if(lo<threshold)no=Math.min(no,b.e)
   }
   return {min,max:maximum,yes,no}
  }
  return {update,minErrors,query,stats:()=>({...stats,branches:branches.length,rows:s.length,t})}
 }
 function exactStep(dp,n,k,obs,E){
  const N=2**n,flips=Array.from({length:N},(_,i)=>i).filter(i=>pc(i)<=k),next=Array(N).fill(Infinity);
  for(let x=0;x<N;x++)if(dp[x]<=E)for(const f of flips){
   const z=x^f,c=dp[x]+sum(obs.map(([i,v])=>Number(((z>>i)&1)!==v)));
   if(c<=E&&c<next[z])next[z]=c
  }return next
 }
 const bits=(x,n)=>Array.from({length:n},(_,i)=>(x>>i)&1),rows=[],large=[];
 let membership=0,queries=0,cleanWrong=0,cleanInvalid=0,cert=0,truthChecks=0;
 for(const n of [4,6,8])for(const E of [0,1,2])for(const seed of [42001,42002,42003,42004,42005,42006]){
  const r=rng(seed+n*31+E*19),initial=Array.from({length:n},()=>Number(r()<.5)),truth=initial.slice();
  const a=tracker(initial,E),b=tracker(initial,E,false),clean=tracker(initial,0);
  let dp=Array(2**n).fill(Infinity);dp[sum(initial.map((x,i)=>x<<i))]=0;
  let errors=0,basePossible=true;
  for(let t=1;t<=8;t++){
   const k=Math.floor(r()*3);for(let j=0;j<k;j++)truth[Math.floor(r()*n)]^=1;
   const obs=truth.flatMap((v,i)=>r()<.55?[[i,v]]:[]);
   if(errors<E&&obs.length&&r()<.6){obs[Math.floor(r()*obs.length)][1]^=1;errors++}
   dp=exactStep(dp,n,k,obs,E);assert(a.update(k,obs)&&b.update(k,obs),"admissible history lost");
   basePossible=clean.update(k,obs)&&basePossible;
   if(!basePossible)cleanInvalid++;
   for(let x=0;x<2**n;x++){
    const v=bits(x,n);assert(a.minErrors(v)===dp[x]&&b.minErrors(v)===dp[x],"minimum error membership mismatch");membership++
   }
   assert(a.minErrors(truth)<=errors,"truth excluded");truthChecks++;
   for(let j=0;j<8;j++){
    const w=Array.from({length:n},()=>Math.floor(r()*9)-4),threshold=Math.floor(r()*13)-6;
    let lo=Infinity,hi=-Infinity,yes=Infinity,no=Infinity;
    for(let x=0;x<2**n;x++)if(dp[x]<=E){
     const v=sum(w.map((z,i)=>z*((x>>i)&1)));lo=Math.min(lo,v);hi=Math.max(hi,v);
     if(v>=threshold)yes=Math.min(yes,dp[x]);else no=Math.min(no,dp[x])
    }
    const q=a.query(w,threshold);assert(q.min===lo&&q.max===hi&&q.yes===yes&&q.no===no,"exact query mismatch");queries++;
    const v=sum(w.map((x,i)=>x*truth[i]));
    if(!Number.isFinite(q.yes)||!Number.isFinite(q.no)){cert++;assert((v>=threshold)===Number.isFinite(q.yes),"false robust certificate")}
    if(basePossible){const c=clean.query(w,threshold);if(!Number.isFinite(c.yes)||!Number.isFinite(c.no))cleanWrong+=Number((v>=threshold)!==Number.isFinite(c.yes))}
   }
  }
  rows.push({n,E,seed,errors,compressed:a.stats(),unpruned:b.stats()})
 }
 // Random inconsistent histories, independent exact DP (no privileged admissibility).
 let inconsistent=0;
 for(const seed of Array.from({length:40},(_,i)=>42300+i)){
  const r=rng(seed),n=5,E=1,initial=Array(n).fill(0),a=tracker(initial,E);
  let dp=Array(32).fill(Infinity);dp[0]=0;
  for(let t=1;t<=5;t++){
   const obs=Array.from({length:n},(_,i)=>[i,Number(r()<.5)]),k=Number(r()<.4);
   dp=exactStep(dp,n,k,obs,E);const ok=a.update(k,obs);
   assert(ok===dp.some(x=>x<=E),"inconsistent history mismatch");
   if(!ok){inconsistent++;break}
   for(let x=0;x<32;x++){assert(a.minErrors(bits(x,n))===dp[x],"random membership mismatch");membership++}
  }
 }
 for(const n of [32,128])for(const seed of [42401,42402]){
  const r=rng(seed),initial=Array.from({length:n},()=>Number(r()<.5)),truth=initial.slice(),a=tracker(initial,1);
  let observed=0,errors=0;
  for(let t=1;t<=24;t++){
   const k=Math.floor(r()*3);for(let j=0;j<k;j++)truth[Math.floor(r()*n)]^=1;
   const obs=truth.flatMap((v,i)=>r()<.08?[[i,v]]:[]);observed+=obs.length;
   if(t>=8&&!errors&&obs.length){obs[0][1]^=1;errors++}
   assert(a.update(k,obs)&&a.minErrors(truth)<=errors,"large truth lost");truthChecks++;
   const w=Array.from({length:n},()=>Math.floor(r()*7)-3),q=a.query(w,0),v=sum(w.map((x,i)=>x*truth[i]));assert(q.min<=v&&v<=q.max,"large truth range lost")
  }
  large.push({n,seed,observed,errors,...a.stats()})
 }
 // Two possible worlds, sensor can lie once. Exact no-error certificate is wrong
 // for the unchanged world; error-aware query shows both possible outcomes.
 const ex=tracker([0,0],1);ex.update(1,[[0,1]]);
 const q=ex.query([0,1],1);
 assert(q.yes===1&&q.no===0,"counterexample did not expose one-error fragility");
 const stress=[];
 if(auditSignatures){
  for(const [n,E,T] of [[8,2,64],[16,2,128],[32,2,64],[64,1,128],[16,2,256]])for(const seed of [43001,43002]){
   const r=rng(seed+n*31+T),initial=Array.from({length:n},()=>Number(r()<.5)),truth=initial.slice(),a=tracker(initial,E);
   let observed=0,errors=0;
   for(let t=1;t<=T;t++){
    const k=Math.floor(r()*3);for(let j=0;j<k;j++)truth[Math.floor(r()*n)]^=1;
    const obs=truth.flatMap((v,i)=>r()<.08?[[i,v]]:[]);observed+=obs.length;
    if(errors<E&&obs.length&&t>=Math.floor((errors+1)*T/(E+1))){obs[0][1]^=1;errors++}
    assert(a.update(k,obs)&&a.minErrors(truth)<=errors,'stress truth excluded');truthChecks++;
    if(t%8===0){const w=Array.from({length:n},()=>Math.floor(r()*7)-3),q=a.query(w,0),v=sum(w.map((x,i)=>x*truth[i]));assert(q.min<=v&&v<=q.max,'stress objective excluded')}
   }
   stress.push({n,E,T,seed,observed,errors,...a.stats()})
  }
 }
 return {cases:rows.length,membership,queries,truthChecks,cert,cleanWrong,cleanInvalid,inconsistent,...(auditSignatures?{signatureAudit:audit,stress}:{}),
  totals:{compressedGenerated:sum(rows.map(x=>x.compressed.generated)),unprunedGenerated:sum(rows.map(x=>x.unpruned.generated)),dominated:sum(rows.map(x=>x.compressed.dominated)),compressedFinal:sum(rows.map(x=>x.compressed.branches)),unprunedFinal:sum(rows.map(x=>x.unpruned.branches)),maxCompressedPeak:Math.max(...rows.map(x=>x.compressed.peak)),maxUnprunedPeak:Math.max(...rows.map(x=>x.unpruned.peak))},large,rows,example:q}
}
