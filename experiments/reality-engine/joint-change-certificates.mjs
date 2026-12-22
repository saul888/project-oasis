// Experiment 046: joint error and excess-change streaming cost via nested matroid nullity.
export function experiment046(){
 const check=(x,m)=>{if(!x)throw Error(m)},sum=a=>a.reduce((s,x)=>s+x,0),rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const pc=x=>{let z=0;while(x){x&=x-1;z++}return z},bits=(x,n)=>Array.from({length:n},(_,i)=>(x>>i)&1);
 const tracker=createJointTracker;
 function exactStep(dp,n,E,B,k,obs){
  const N=2**n,next=Array.from({length:E+1},()=>Array(N).fill(Infinity));
  const h=Array.from({length:N},(_,x)=>pc(x)),err=h.map((_,x)=>sum(obs.map(([i,v])=>Number(((x>>i)&1)!==v))));
  for(let e=0;e<=E;e++)for(let x=0;x<N;x++)if(dp[e][x]<=B)for(let y=0;y<N;y++){
   const ne=e+err[y];if(ne>E)continue;
   const c=dp[e][x]+Math.max(0,h[x^y]-k);if(c<=B&&c<next[ne][y])next[ne][y]=c
  }
  return next
 }
 let endpoints=0,rangeChecks=0,conditionalChecks=0,marginChecks=0,truthChecks=0,certificates=0,falseCertificates=0,invalid=0;
 const rows=[],stress=[];
 for(const n of [4,6,8])for(const E of [0,1,2])for(const B of [0,2])for(const seed of [46001,46002,46003,46004]){
  const r=rng(seed+n*13+E*31+B*73),initial=Array.from({length:n},()=>Number(r()<.5)),truth=initial.slice(),a=tracker(initial,E,B),b=tracker(initial,E,B,false),N=2**n;
  let dp=Array.from({length:E+1},()=>Array(N).fill(Infinity));dp[0][sum(initial.map((v,i)=>v<<i))]=0;
  let excess=0,errors=0;
  for(let t=1;t<=7;t++){
   const k=Math.floor(r()*3),l=Math.min(n,Math.floor(r()*(k+1))+Number(B>excess&&t%3===0));
   excess+=Math.max(0,l-k);const ids=Array.from({length:n},(_,i)=>i);
   for(let j=0;j<l;j++){const q=j+Math.floor(r()*(n-j));[ids[j],ids[q]]=[ids[q],ids[j]];truth[ids[j]]^=1}
   const obs=truth.flatMap((v,i)=>r()<.40?[[i,v]]:[]);
   if(errors<E&&obs.length&&r()<.45){obs[Math.floor(r()*obs.length)][1]^=1;errors++}
   dp=exactStep(dp,n,E,B,k,obs);check(a.update(k,obs)&&b.update(k,obs),"true history rejected");
   const ref=Array.from({length:N},(_,x)=>Array.from({length:E+1},(_,e)=>Math.min(...dp.slice(0,e+1).map(z=>z[x]))));
   for(let x=0;x<N;x++){
    const p=a.endpoint(bits(x,n)),q=b.endpoint(bits(x,n));
    check(p.every((v,e)=>v===ref[x][e]&&q[e]===v),"endpoint Pareto mismatch");endpoints+=E+1
   }
   check(a.endpoint(truth)[errors]<=excess,"truth excluded");truthChecks++;
   for(let j=0;j<4;j++){
    const w=Array.from({length:n},()=>Math.floor(r()*9)-4),threshold=Math.floor(r()*13)-6;
    const val=Array.from({length:N},(_,x)=>sum(w.map((v,i)=>v*((x>>i)&1))));
    const assign=truth.map(v=>r()<.35?v:-1);
    function rr(e,C,conditional){
     const z=val.filter((_,x)=>ref[x][e]<=C&&(!conditional||assign.every((v,i)=>v===-1||v===((x>>i)&1))));
     return z.length?[Math.min(...z),Math.max(...z)]:null
    }
    for(let e=0;e<=E;e++)for(let C=0;C<=B;C++){
     const q=a.range(w,e,C),p=a.range(w,e,C,assign);
     check(JSON.stringify(q)===JSON.stringify(rr(e,C,false)),"range mismatch");rangeChecks++;
     check(JSON.stringify(p)===JSON.stringify(rr(e,C,true)),"conditional range mismatch");conditionalChecks++;
    }
    const m=a.margins(w,threshold);
    for(let e=0;e<=E;e++){
     const no=Math.min(...val.flatMap((v,x)=>v<threshold?[ref[x][e]]:[])),yes=Math.min(...val.flatMap((v,x)=>v>=threshold?[ref[x][e]]:[]));
     check(m[e][0]===no&&m[e][1]===yes,"joint margin mismatch");marginChecks+=2
    }
    const q=a.range(w,E,B),v=sum(w.map((x,i)=>x*truth[i]));
    if(q[0]>=threshold||q[1]<threshold){certificates++;falseCertificates+=Number((v>=threshold)!==(q[0]>=threshold));check((v>=threshold)===(q[0]>=threshold),"false certificate")}
   }
  }
  rows.push({n,E,B,seed,errors,excess,compressed:a.stats(),unpruned:b.stats()})
 }
 for(let seed=46201;seed<46231;seed++){
  const r=rng(seed),n=5,E=1,B=1,a=tracker(Array(n).fill(0),E,B);let dp=Array.from({length:E+1},()=>Array(32).fill(Infinity));dp[0][0]=0;
  for(let t=1;t<=5;t++){
   const obs=Array.from({length:n},(_,i)=>[i,Number(r()<.5)]),k=Number(r()<.3);
   dp=exactStep(dp,n,E,B,k,obs);const ok=a.update(k,obs);check(ok===dp.some(x=>x.some(v=>v<=B)),"inconsistent history mismatch");if(!ok){invalid++;break}
  }
 }
 for(const n of [32,128])for(const seed of [46301,46302]){
  const E=1,B=3,r=rng(seed),initial=Array.from({length:n},()=>Number(r()<.5)),truth=initial.slice(),a=tracker(initial,E,B);let errors=0,excess=0,observed=0;
  for(let t=1;t<=64;t++){
   const k=Math.floor(r()*3),count=k+Number(t%16===0&&excess<B);excess+=count-k;
   const ids=Array.from({length:n},(_,i)=>i);for(let j=0;j<count;j++){const i=j+Math.floor(r()*(n-j));[ids[j],ids[i]]=[ids[i],ids[j]];truth[ids[j]]^=1}
   const obs=truth.flatMap((v,i)=>r()<.06?[[i,v]]:[]);observed+=obs.length;
   if(t>=24&&!errors&&obs.length){obs[0][1]^=1;errors++}
   check(a.update(k,obs)&&a.endpoint(truth)[errors]<=excess,"large truth excluded");truthChecks++;
   if(t%8===0){const w=Array.from({length:n},()=>Math.floor(r()*7)-3),v=sum(w.map((x,i)=>x*truth[i])),q=a.range(w,E,B);check(q[0]<=v&&v<=q[1],"large objective excluded")}
  }
  stress.push({n,seed,E,B,errors,excess,observed,...a.stats()})
 }
 const ex=tracker([0,0],1,1);ex.update(1,[[0,1]]);
 const example=ex.margins([0,1],1);check(JSON.stringify(example)==="[[0,1],[0,0]]","example failed");
 return {histories:rows.length,endpoints,rangeChecks,conditionalChecks,marginChecks,truthChecks,certificates,falseCertificates,invalid,compressedFinal:sum(rows.map(r=>r.compressed.branches)),unprunedFinal:sum(rows.map(r=>r.unpruned.branches)),maxCompressed:Math.max(...rows.map(r=>r.compressed.peak)),maxUnpruned:Math.max(...rows.map(r=>r.unpruned.peak)),stress,example,rows};
}

export function createJointTracker(initial,E,B,prune=true){
 const check=(x,m)=>{if(!x)throw Error(m)},sum=a=>a.reduce((s,x)=>s+x,0);
  const n=initial.length;let t=0,r=Array(n).fill(1),s=[1],branches=[{last:initial.slice(),q:[0],d:0,e:0}];
  const stats={peak:1,generated:0,discarded:0,dominated:0,peakFields:2*n+6};
  function update(k,obs){
   t++;let nr=r.slice();for(const [i] of obs)nr[i]=t+1;
   const ns=[...s,t+1],groups=new Map();
   for(let j=0;j<ns.length;j++){
    const count=sum(nr.map(x=>Number(x>=ns[j])));if(!groups.has(count))groups.set(count,[]);groups.get(count).push(j);
   }
   const merged=[...groups.values()],nextS=merged.map(g=>ns[g[0]]),byLast=new Map(),out=[];
   function insert(b){
    if(!prune){out.push(b);return}
    const key=b.last.join(""),a=byLast.get(key)??[];
    const dom=(x,y)=>x.e<=y.e&&x.d<=y.d&&x.q.every((v,i)=>v>=y.q[i]);
    if(a.some(x=>dom(x,b))){stats.dominated++;return}
    const keep=a.filter(x=>!dom(b,x));stats.dominated+=a.length-keep.length;keep.push(b);byLast.set(key,keep)
   }
   for(const b of branches){
    function rec(i,e,last,q){
     if(i===obs.length){
      const h=Math.max(0,...q.map(x=>-x)),d=b.d+h;
      if(d>B){stats.discarded++;return}
      const nq=[...q.map(x=>x+h),0];
      stats.generated++;insert({last,q:merged.map(g=>Math.min(...g.map(j=>nq[j]))),e,d});return
     }
     const [id,y]=obs[i];
     for(const err of [0,1]){
      if(e+err>E)continue;
      const v=y^err,l=last.slice(),z=q.slice();
      if(v!==last[id])for(let j=0;j<s.length;j++)if(r[id]>=s[j])z[j]--;
      l[id]=v;rec(i+1,e+err,l,z)
     }
    }
    rec(0,b.e,b.last,b.q.map(x=>x+k))
   }
   branches=prune?[...byLast.values()].flat():out;s=nextS;r=nr;
   stats.peak=Math.max(stats.peak,branches.length);stats.peakFields=Math.max(stats.peakFields,n+s.length+2+branches.length*(n+s.length+2));
   check(s.length<=n+1,"nested summary overflow");return branches.length>0
  }
  function cost(b,x){
   if(x.some((v,i)=>r[i]===t+1&&v!==b.last[i]))return Infinity;
   return b.d+Math.max(0,...s.map((v,j)=>sum(x.map((z,i)=>Number(z!==b.last[i]&&r[i]>=v)))-b.q[j]))
  }
  function endpoint(x){
   const out=Array(E+1).fill(Infinity);
   for(const b of branches){const c=cost(b,x);if(c<=B)for(let e=b.e;e<=E;e++)out[e]=Math.min(out[e],c)}
   return out
  }
  function rangeBranch(b,w,C,assign=null){
   if(C<b.d)return null;
   const q=b.q.map(v=>v+C-b.d),x=b.last.slice(),slack=q.slice();
   // Readings in the present epoch are exact trusted conditioning queries,
   // not an extra noisy observation and not a transition.
   if(assign)for(let i=0;i<n;i++)if(assign[i]!==-1&&assign[i]!==x[i]){
    if(r[i]===t+1)return null;
    for(let j=0;j<s.length;j++)if(r[i]>=s[j])slack[j]--;
    x[i]^=1
   }
   if(slack.some(v=>v<0))return null;
   function max(z){
    const h=slack.slice();let v=sum(z.map((a,i)=>a*x[i]));
    for(const a of z.map((v,i)=>({i,g:v*(1-2*x[i])})).filter(a=>a.g>0&&r[a.i]<=t&&(!assign||assign[a.i]===-1)).sort((a,b)=>b.g-a.g||a.i-b.i)){
     const ids=s.map((v,j)=>r[a.i]>=v?j:-1).filter(j=>j>=0);
     if(ids.every(j=>h[j]>0)){for(const j of ids)h[j]--;v+=a.g}
    }
    return v
   }
   return [-max(w.map(v=>-v)),max(w)]
  }
  function range(w,e,C,assign=null){
   let lo=Infinity,hi=-Infinity;
   for(const b of branches)if(b.e<=e){
    const q=rangeBranch(b,w,C,assign);if(q){lo=Math.min(lo,q[0]);hi=Math.max(hi,q[1])}
   }
   return lo===Infinity?null:[lo,hi]
  }
  function margins(w,threshold){
   const out=[];
   for(let e=0;e<=E;e++){
    function search(yes){
     const ok=C=>{const q=range(w,e,C);return q&&(yes?q[1]>=threshold:q[0]<threshold)};
     if(!ok(B))return Infinity;let l=0,h=B;
     while(l<h){const m=(l+h)>>1;if(ok(m))h=m;else l=m+1}return l
    }
    out.push([search(false),search(true)])
   }
   return out
  }
  // Exact range after additional possibly corrupted same-epoch observations.
  function noisyRange(w,e,C,counts){
   let lo=Infinity,hi=-Infinity;
   const order=Array.from({length:n},(_,i)=>i).sort((a,b)=>r[b]-r[a]||a-b);
   for(const b of branches){
    if(b.e>e||b.d>C)continue;
    const budget=e-b.e,cap=Array(n+1).fill(n);
    for(let j=0;j<s.length;j++){
     const len=sum(r.map(x=>Number(x>=s[j])));
     cap[len]=Math.min(cap[len],b.q[j]+C-b.d);
    }
    // DP over flips and additional discrepancies, keeping both extrema.
    const stride=budget+1,size=(n+1)*stride;
    let low=Array(size).fill(Infinity),high=Array(size).fill(-Infinity);
    low[0]=high[0]=0;
    for(let a=0;a<n;a++){
     const i=order[a],nl=Array(size).fill(Infinity),nh=Array(size).fill(-Infinity);
     for(let f=0;f<=a;f++)for(let z=0;z<=budget;z++){
      const j=f*stride+z;if(low[j]===Infinity)continue;
      for(const flip of (r[i]===t+1?[0]:[0,1])){
       const v=b.last[i]^flip,nf=f+flip,ne=z+counts[i][1-v];
       if(ne>budget||nf>cap[a+1])continue;
       const k=nf*stride+ne;
       nl[k]=Math.min(nl[k],low[j]+w[i]*v);nh[k]=Math.max(nh[k],high[j]+w[i]*v);
      }
     }
     low=nl;high=nh;
    }
    for(let j=0;j<size;j++){lo=Math.min(lo,low[j]);hi=Math.max(hi,high[j])}
   }
   return lo===Infinity?null:[lo,hi]
  }
  function snapshot(){return {n,t,r:r.slice(),s:s.slice(),branches:branches.map(b=>({...b,last:b.last.slice(),q:b.q.slice()}))}}
  return {update,endpoint,range,margins,noisyRange,snapshot,stats:()=>({...stats,branches:branches.length,rows:s.length,t})}
 }
