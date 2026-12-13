// Experiment 017: rank-gated one-probe Bayes-risk screening and exact query replay.
export function experiment017(){
 const assert=(v,msg)=>{if(!v)throw Error(msg)},sum=a=>a.reduce((x,y)=>x+y,0);
 const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const pc=x=>{let k=0;while(x){x&=x-1;k++}return k},chi=x=>pc(x)%2?-1:1;
 const add=(basis,m)=>{for(let b=29;b>=0;b--)if(m&(1<<b)){if(basis[b])m^=basis[b];else{basis[b]=m;return true}}return false};
 const inside=(basis,m)=>{for(let b=29;b>=0;b--)if(m&(1<<b)){if(!basis[b])return false;m^=basis[b]}return true};
 const drift=(m,c)=>Math.pow(1-2*c.flip,pc(m))*(1-c.coupled+c.coupled*chi(m&c.coupleMask));
 const risk=(p,a)=>Math.min(a,p,1-p);
 const clamp=x=>Math.min(1,Math.max(0,x));
 function createReplay(c,history){
  const prefix=[Array(30).fill(0)],memo=Array.from({length:history.length+1},()=>new Map());
  let rank=0,nodes=0,zeros=0,hits=0,queries=0;
  for(const e of history){const next=prefix.at(-1).slice();rank+=Number(add(next,e.mask));prefix.push(next)}
  function raw(t,m){
   if(!inside(prefix[t],m)){zeros++;return 0}
   const cache=memo[t];if(cache.has(m)){hits++;return cache.get(m)}
   nodes++;
   let x;
   if(t===0)x=m===0?1:0;
   else{
    const e=history[t-1],r=e.y*(2*c.accuracy-1);
    x=drift(m,c)*raw(t-1,m)+r*drift(m^e.mask,c)*raw(t-1,m^e.mask);
   }
   cache.set(m,x);return x
  }
  const t=history.length,den=raw(t,0);
  assert(den>0&&Number.isFinite(den),'normalizer invalid');
  return {moment(m){queries++;const v=raw(t,m)/den;assert(Number.isFinite(v)&&Math.abs(v)<=1+1e-8,'moment out of range');return Math.max(-1,Math.min(1,v))},inside:m=>inside(prefix[t],m),metrics:()=>({rank,nodes,zeros,hits,queries,storedCoefficients:sum(memo.map(m=>m.size)),basisSlots:prefix.length*30})}
 }
 // Exact independent probability-space reference; deliberately not using moment recursion.
 function full(c,h){
  const N=2**c.n;let p=new Float64Array(N).fill(1/N);
  for(const e of h){
   for(let k=0;k<c.n;k++)for(let x=0;x<N;x++)if(!(x&(1<<k))){
    const z=x|(1<<k),a=p[x],b=p[z];p[x]=(1-c.flip)*a+c.flip*b;p[z]=(1-c.flip)*b+c.flip*a
   }
   const next=new Float64Array(N);let total=0;
   for(let x=0;x<N;x++){next[x]=((1-c.coupled)*p[x]+c.coupled*p[x^c.coupleMask])*(chi(x&e.mask)===e.y?c.accuracy:1-c.accuracy);total+=next[x]}
   for(let x=0;x<N;x++)next[x]/=total;p=next
  }
  const cache=new Map();
  return {moment(m){if(!cache.has(m)){let a=0;for(let x=0;x<N;x++)a+=p[x]*chi(x&m);cache.set(m,a)}return cache.get(m)}}
 }
 // Exact forward Walsh filter. This stores the entire observed span, not all hidden states.
 function forward(c,history,cap=65536){
  let f=new Map([[0,1]]),updates=0,peak=1;
  for(const e of history){
   const support=new Set([...f.keys()]);for(const m of f.keys())support.add(m^e.mask);
   if(support.size>cap)return null;
   const next=new Map(),r=e.y*(2*c.accuracy-1);
   for(const m of support){next.set(m,drift(m,c)*(f.get(m)??0)+r*drift(m^e.mask,c)*(f.get(m^e.mask)??0));updates++}
   const den=next.get(0);for(const [m,v] of next)next.set(m,v/den);f=next;peak=Math.max(peak,f.size)
  }
  return {moment:m=>f.get(m)??0,metrics:{updates,peak}}
 }
 // Conditional expected task loss after one simultaneous noisy probe.
 // A null decision means abstain; cost is explicit, no hidden truth used.
 function choice(c,posterior,task,candidates,screen){
  const q=posterior.moment(task),p=clamp((1-q)/2),before=risk(p,c.abstain);
  let best={mask:null,loss:before},evaluated=0,excluded=0,maxExcludedGain=0;
  for(const mask of candidates){
   // If p not in span and q XOR p not in span, both terms vanish.
   // If q is in span, any probe outside span is independent of q.
   if(screen&&!posterior.inside(task^mask)){excluded++;continue}
   evaluated++;
   const a=posterior.moment(mask),b=posterior.moment(task^mask);
   let loss=c.probeCost;
   for(const y of [-1,1]){
    const r=y*(2*c.accuracy-1),z=1+r*a,prob=z/2;
    const post=(q+r*b)/z;
    loss+=prob*risk(clamp((1-post)/2),c.abstain)
   }
   if(loss<best.loss-1e-11)best={mask,loss};
   if(!screen&&posterior.inside&&!posterior.inside(task^mask))maxExcludedGain=Math.max(maxExcludedGain,before-(loss-c.probeCost));
  }
  return {...best,evaluated,excluded,before,maxExcludedGain};
 }
 function make(n,seed,family){
  const r=rng(seed),c={n,flip:.008,coupled:.025,coupleMask:(1<<n)-1,accuracy:.94,abstain:.30,probeCost:.035};
  const basis=Array.from({length:n},(_,i)=>1<<i);
  // Apply invertible elementary row operations to generate non-coordinate parity bases.
  for(let i=0;i<5*n;i++){const a=Math.floor(r()*n),b=Math.floor(r()*n);if(a!==b)basis[a]^=basis[b]}
  const d=family==='low-rank'?Math.min(n,4):family==='high-rank'?n:Math.min(n,12);
  const count=family==='high-rank'?d:Math.min(2*d,24);
  const masks=Array.from({length:count},(_,i)=>basis[i%d]);
  let state=Math.floor(r()*2**n);
  const history=masks.map(mask=>{
   for(let i=0;i<n;i++)if(r()<c.flip)state^=1<<i;
   if(r()<c.coupled)state^=c.coupleMask;
   return {mask,y:chi(state&mask)*(r()<c.accuracy?1:-1)}
  });
  // Tasks arrive AFTER the history. Their masks were not given to the filter at observation time.
  const spanBasis=Array(30).fill(0);masks.forEach(m=>add(spanBasis,m));
  const inTask=basis[Math.max(0,d-2)]^basis[d-1];
  let task;
  if(family==='low-rank'||family==='high-rank')task=inTask;
  else task=d<n?basis[d]^basis[d-1]:inTask;
  const candidates=new Set();
  // Probe library includes no direct task oracle; at least one related probe exists.
  candidates.add(task^basis[d-1]);candidates.add(task^basis[Math.max(0,d-2)]);
  while(candidates.size<Math.min(128,2**n-2)){
   const m=Math.floor(r()*2**n);if(m&&m!==task)candidates.add(m)
  }
  candidates.delete(0);candidates.delete(task);
  return {c,history,task,candidates:[...candidates],taskInSpan:inside(spanBasis,task),truth:chi(state&task)===-1?1:0};
 }
 const rows=[];let eq=0,zeroChecks=0,closedChecks=0;
 for(const n of [8,12,24])for(const family of ['low-rank','switching','high-rank'])for(const seed of [17017,27017,37017,47017,57017,67017,77017,87017]){
  const {c,history,task,candidates,taskInSpan}=make(n,seed,family),a=createReplay(c,history),b=createReplay(c,history);
  const exhaustive=choice(c,a,task,candidates,false),screened=choice(c,b,task,candidates,true);
  assert(exhaustive.mask===screened.mask&&Math.abs(exhaustive.loss-screened.loss)<1e-9,'screen changed Bayes decision');
  assert(exhaustive.maxExcludedGain<1e-9,'excluded probe has positive gain');eq++;
  const ref=n<=12?full(c,history):null,fw=forward(c,history);
  const queries=[0,task,...candidates,...candidates.map(m=>m^task)];
  let maxError=0;
  for(const m of queries){
   const v=a.moment(m);
   if(!a.inside(m)){assert(v===0,'structural zero error');zeroChecks++}
   if(ref){const error=Math.abs(v-ref.moment(m));assert(error<1e-8,'probability reference mismatch');maxError=Math.max(maxError,error)}
   if(fw){assert(Math.abs(v-fw.moment(m))<1e-8,'forward span reference mismatch');closedChecks++}
  }
  if(ref){const independent=choice(c,ref,task,candidates,false);assert(independent.mask===screened.mask&&Math.abs(independent.loss-screened.loss)<1e-8,'independent choice mismatch')}
  if(!taskInSpan)assert(Math.abs(a.moment(task))<1e-12,'unidentifiable task nonuniform');
  rows.push({n,family,seed,taskInSpan,history:history.length,candidates:candidates.length,exhaustive,screened,screenedMetrics:b.metrics(),exhaustiveMetrics:a.metrics(),forward:fw?.metrics??null,fullStates:2**n,independentReference:!!ref,maxError})
 }
 // Learn unknown sensor masks with paired resettable interventions. Not passive unknown parity learning.
 // For a sensor of accuracy a, paired product has expectation +/- (2a-1)^2.
 // Fixed sample Hoeffding union bound across all bits and sensors, no early-stop.
 const calibration=[];
 for(const n of [8,24])for(const seed of [171,271,371,471]){
  const r=rng(seed),accuracy=.93,M=12,delta=.01,mu=(2*accuracy-1)**2,K=Math.ceil(2*Math.log(n*M/delta)/(mu*mu));
  const secret=Array.from({length:M},()=>1+Math.floor(r()*(2**n-1)));
  let observations=0;
  const paired=(sensor,bit)=>{
   const x=Math.floor(r()*2**n);
   const read=z=>{observations++;return chi(z&secret[sensor])*(r()<accuracy?1:-1)};
   return read(x)*read(x^(1<<bit))
  };
  const estimate=[];
  for(let j=0;j<M;j++){
   let mask=0;
   for(let bit=0;bit<n;bit++){let a=0;for(let k=0;k<K;k++)a+=paired(j,bit);if(a<0)mask|=1<<bit}
   estimate.push(mask)
  }
  const correct=estimate.filter((m,j)=>m===secret[j]).length;
  calibration.push({n,seed,sensors:M,samplesPerBit:K,observations,correct,delta});
 }
 const summary={};for(const row of rows){
  const key=row.n+'/'+row.family,s=summary[key]??={trials:0,candidates:0,evaluated:0,excluded:0,selected:0,unknownTasks:0,lossBefore:0,lossAfter:0,replayNodes:0,forwardAvailable:0,forwardPeak:0,maxError:0,maxExcludedGain:0};
  s.trials++;s.candidates+=row.candidates;s.evaluated+=row.screened.evaluated;s.excluded+=row.screened.excluded;s.selected+=Number(row.screened.mask!==null);s.unknownTasks+=Number(!row.taskInSpan);s.lossBefore+=row.screened.before;s.lossAfter+=row.screened.loss;s.replayNodes+=row.screenedMetrics.nodes;s.forwardAvailable+=Number(!!row.forward);s.forwardPeak=Math.max(s.forwardPeak,row.forward?.peak??0);s.maxError=Math.max(s.maxError,row.maxError);s.maxExcludedGain=Math.max(s.maxExcludedGain,row.exhaustive.maxExcludedGain);
 }
 return {scenarios:rows.length,equivalenceChecks:eq,zeroChecks,closedChecks,summary,calibration,rows};
}
