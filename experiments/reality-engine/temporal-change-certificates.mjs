// Experiment 040: exact temporal support via interval flip jobs and nested suffix quotas.
export function experiment040(clock=()=>Date.now()){
 const assert=(v,m)=>{if(!v)throw Error(m)},sum=a=>a.reduce((x,y)=>x+y,0);
 const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const pc=x=>{let n=0;while(x){x&=x-1;n++}return n};
 // Each changed pair of consecutive observations requires a unit flip
 // somewhere between its two timestamps. Equal observations require none.
 function compile(initial,observations,cap){
  const n=initial.length,T=cap.length-1,last=initial.slice(),time=Array(n).fill(0),jobs=[];
  for(let t=1;t<=T;t++)for(const [i,v] of observations[t]){
   if(v!==last[i])jobs.push({r:time[i]+1,d:t,i});
   last[i]=v;time[i]=t;
  }
  const remaining=cap.slice();
  // Independent interval scheduling feasibility check: earliest deadline first,
  // allocate earliest available slot at/after release.
  function feasible(extra=[]){
   const c=cap.slice();
   for(const j of [...jobs,...extra].sort((a,b)=>a.d-b.d||a.r-b.r)){
    let t=j.r;while(t<=j.d&&!c[t])t++;
    if(t>j.d)return false;c[t]--;
   }return true;
  }
  if(!feasible())return {valid:false,n,T};
  const released=Array(T+2).fill(0),quota=Array(T+2).fill(0),raw=Array(T+2).fill(0);
  for(const j of jobs)released[j.r]++;
  let count=0,slots=0;
  for(let t=T;t>=1;t--){count+=released[t];slots+=cap[t];quota[t]=slots-count;raw[t]=slots;assert(quota[t]>=0,"negative suffix quota")}
  const release=time.map(t=>t+1);
  function accepts(bits,which=quota){
   const used=Array(T+2).fill(0);
   for(let i=0;i<n;i++)if(bits[i]!==last[i]){if(release[i]>T)return false;used[release[i]]++}
   let total=0;
   for(let t=T;t>=1;t--){total+=used[t];if(total>which[t])return false}
   return true
  }
  // Greedy maximum weight independent set of optional flips under nested
  // suffix constraints. Returns an attaining endpoint as a witness.
  function maximize(w,which=quota){
   let value=sum(w.map((v,i)=>v*last[i])),checks=0;
   const endpoint=last.slice(),slack=which.slice();
   const choices=w.map((v,i)=>({i,r:release[i],gain:v*(1-2*last[i])})).filter(x=>x.gain>0&&x.r<=T).sort((a,b)=>b.gain-a.gain||a.i-b.i);
   for(const x of choices){
    let ok=true;
    for(let t=1;t<=x.r;t++){checks++;if(slack[t]<=0){ok=false;break}}
    if(ok){for(let t=1;t<=x.r;t++)slack[t]--;endpoint[x.i]^=1;value+=x.gain}
   }
   assert(accepts(endpoint,which),"invalid greedy endpoint");
   return {value,endpoint,checks}
  }
  function range(w,which=quota){
   const hi=maximize(w,which),lo=maximize(w.map(x=>-x),which);
   return {min:-lo.value,max:hi.value,checks:hi.checks+lo.checks,lo:lo.endpoint,hi:hi.endpoint}
  }
  return {valid:true,n,T,jobs,quota,raw,last,release,feasible,accepts,range};
 }
 function enumerate(initial,observations,cap){
  const n=initial.length,N=2**n;
  let support=new Set([sum(initial.map((v,i)=>v<<i))]),visits=0,peak=1;
  const byCap=Array.from({length:Math.max(...cap)+1},(_,k)=>Array.from({length:N},(_,i)=>i).filter(i=>pc(i)<=k));
  for(let t=1;t<cap.length;t++){
   let observed=0,value=0;
   for(const [i,v] of observations[t]){observed|=1<<i;value|=v<<i}
   const next=new Set();
   for(const x of support)for(const f of byCap[cap[t]]){visits++;const y=x^f;if((y&observed)===value)next.add(y)}
   support=next;peak=Math.max(peak,support.size)
  }
  return {support,visits,peak}
 }
 function build(n,T,seed,family){
  const r=rng(seed),initial=Array.from({length:n},()=>Number(r()<.5)),state=initial.slice(),cap=[0],obs=[[]];
  for(let t=1;t<=T;t++){
   const c=family==="zero"?0:family==="sparse"?1:Math.floor(r()*3);
   cap.push(c);
   const flips=Array.from({length:n},(_,i)=>i);
   for(let j=0,k=Math.floor(r()*(c+1));j<k;j++){
    const q=j+Math.floor(r()*(n-j));[flips[j],flips[q]]=[flips[q],flips[j]];state[flips[j]]^=1
   }
   const p=family==="dense"?.7:family==="sparse"?.15:.35;
   obs.push(state.flatMap((v,i)=>r()<p?[[i,v]]:[]))
  }
  return {initial,obs,cap,state,r}
 }
 const bits=(x,n)=>Array.from({length:n},(_,i)=>(x>>i)&1);
 const rows=[];let membershipChecks=0,rangeChecks=0,witnessChecks=0,strictRange=0,certExtra=0,certExtraBox=0,impossible=0;
 for(const n of [6,8,10])for(const family of ["zero","sparse","mixed","dense"])for(const seed of [4001,4002,4003,4004,4005,4006,4007,4008]){
  const {initial,obs,cap,state,r}=build(n,8,seed,family);
  const model=compile(initial,obs,cap),ref=enumerate(initial,obs,cap);
  assert(model.valid&&model.accepts(state),"actual endpoint excluded");
  let extra=0,extraBox=0,narrow=0,checks=0;
  for(let x=0;x<2**n;x++){
   const v=bits(x,n),pred=model.accepts(v);
   assert(pred===ref.support.has(x),"exact membership mismatch");
   const optional=v.flatMap((b,i)=>b===model.last[i]?[]:[{r:model.release[i],d:model.T,i}]);
   assert(pred===model.feasible(optional),"schedule witness mismatch");
   membershipChecks++;
  }
  for(let j=0;j<20;j++){
   // Task coefficients are revealed after the entire observation history.
   const w=Array.from({length:n},()=>Math.floor(r()*11)-5),threshold=Math.floor(r()*21)-10;
   let min=Infinity,max=-Infinity;
   for(const x of ref.support){const z=sum(w.map((v,i)=>v*((x>>i)&1)));min=Math.min(min,z);max=Math.max(max,z)}
   const a=model.range(w),relax=model.range(w,model.raw);
   let boxMin=0,boxMax=0;
   for(let i=0;i<n;i++){
    const v=w[i]*model.last[i],uncertain=model.release[i]<=model.T&&model.raw[model.release[i]]>0;
    boxMin+=uncertain?Math.min(0,w[i]):v;boxMax+=uncertain?Math.max(0,w[i]):v
   }
   assert(a.min===min&&a.max===max,"linear task range mismatch");rangeChecks++;
   assert(relax.min<=min&&relax.max>=max&&boxMin<=min&&boxMax>=max,"unsound baseline");
   assert(model.feasible(a.lo.flatMap((v,i)=>v===model.last[i]?[]:[{r:model.release[i],d:model.T,i}])),"min witness infeasible");
   assert(model.feasible(a.hi.flatMap((v,i)=>v===model.last[i]?[]:[{r:model.release[i],d:model.T,i}])),"max witness infeasible");witnessChecks+=2;
   narrow+=Number(a.min>relax.min||a.max<relax.max);
   const cert=(l,h)=>l>=threshold?1:h<threshold?-1:0;
   const ca=cert(a.min,a.max),cr=cert(relax.min,relax.max),cb=cert(boxMin,boxMax);
   assert(!cr||cr===ca,"relaxed wrong certificate");assert(!cb||cb===ca,"box wrong certificate");
   extra+=Number(!!ca&&!cr);extraBox+=Number(!!ca&&!cb);checks+=a.checks;
  }
  strictRange+=narrow;certExtra+=extra;certExtraBox+=extraBox;
  rows.push({n,family,seed,possibleStates:ref.support.size,peakStates:ref.peak,transitionVisits:ref.visits,mandatoryJobs:model.jobs.length,taskQueries:20,strictRanges:narrow,extraCertificates:extra,extraOverBox:extraBox,greedyChecks:checks});
  // Infeasible observation history: zero budget at first step but changed bit.
  const invalid=obs.map(a=>a.map(x=>x.slice()));invalid[1]=[[0,1-initial[0]]];
  const badCap=cap.slice();badCap[1]=0;
  assert(!compile(initial,invalid,badCap).valid&&enumerate(initial,invalid,badCap).support.size===0,"inconsistent history accepted");impossible++;
 }
 const large=[];
 for(const n of [64,256,1024])for(const seed of [40401,40402,40403]){
  const {initial,obs,cap,state,r}=build(n,32,seed,"mixed");
  const start=clock(),a=compile(initial,obs,cap);assert(a.valid&&a.accepts(state),"large true endpoint excluded");
  let checks=0,narrow=0,strictCert=0;
  for(let j=0;j<50;j++){
   const w=Array.from({length:n},()=>Math.floor(r()*11)-5),v=a.range(w),b=a.range(w,a.raw);
   assert(v.min<=v.max&&v.min>=b.min&&v.max<=b.max,"large range inconsistency");
   for(const endpoint of [v.lo,v.hi]){
    const jobs=endpoint.flatMap((b,i)=>b===a.last[i]?[]:[{r:a.release[i],d:a.T,i}]);
    assert(a.feasible(jobs),"large witness infeasible");witnessChecks++
   }
   assert(sum(w.map((x,i)=>x*v.lo[i]))===v.min&&sum(w.map((x,i)=>x*v.hi[i]))===v.max,"witness objective mismatch");
   narrow+=Number(v.min>b.min||v.max<b.max);checks+=v.checks;
   const threshold=sum(w.map((x,i)=>x*a.last[i]));
   strictCert+=Number((v.min>=threshold||v.max<threshold)&&!(b.min>=threshold||b.max<threshold));
  }
  large.push({n,T:a.T,seed,mandatoryJobs:a.jobs.length,observedValues:sum(obs.map(x=>x.length)),taskQueries:50,strictRanges:narrow,extraCertificates:strictCert,greedyChecks:checks,elapsedMs:clock()-start});
 }
 const example=compile([0,0],[[],[[0,1]]],[0,1]);
 assert(example.valid&&example.range([0,1]).min===0&&example.range([0,1]).max===0&&example.range([0,1],example.raw).max===1,"two-bit counterexample failed");
 return {smallCases:rows.length,inconsistentHistories:impossible,membershipChecks,rangeChecks,witnessChecks,strictRange,certExtra,certExtraBox,largeCases:large.length,largeQueries:sum(large.map(x=>x.taskQueries)),largeStrictRanges:sum(large.map(x=>x.strictRanges)),rows,large,example:{initial:[0,0],capacity:1,observation:[0,1],exactSecond:[0,0],budgetOnlySecond:[0,1]}};
}
