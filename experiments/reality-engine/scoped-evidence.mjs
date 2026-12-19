// Experiment 016: task-scoped Walsh moments and conservative interval propagation.
export function experiment016(){
 const assert=(x,m)=>{if(!x)throw Error(m)},sum=a=>a.reduce((x,y)=>x+y,0);
 const pop=x=>{let n=0;while(x){x&=x-1;n++}return n},sign=x=>pop(x)%2?-1:1;
 const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const span=(masks,limit=Infinity)=>{
  const s=new Set([0]);for(const m of masks)if(!s.has(m)){
   if(s.size*2>limit)return null;
   for(const x of [...s])s.add(x^m)
  }return [...s]
 };
 const unknown=[-1,1],clip=x=>Math.max(-1,Math.min(1,x)),eps=1e-12;
 const attenuation=(m,c)=>Math.pow(1-2*c.flip,pop(m))*(1-c.coupled+c.coupled*sign(m&c.coupleMask));
 const scale=(a,k)=>k>=0?[a[0]*k,a[1]*k]:[a[1]*k,a[0]*k];
 function posterior(a,b,d,r){
  const x=scale(b,r),v=scale(d,r),lo=Math.max(1-Math.abs(r),1+v[0]),hi=Math.min(1+Math.abs(r),1+v[1]);
  const n=[a[0]+x[0],a[1]+x[1]],q=[n[0]/lo,n[0]/hi,n[1]/lo,n[1]/hi];
  return [clip(Math.min(...q)-eps),clip(Math.max(...q)+eps)]
 }
 const bound=(a)=>[(1-a[1])/2,(1-a[0])/2]; // P(parity=1)
 function make(n,seed,family){
  const r=rng(seed),c={n,flip:.025,coupled:.08,coupleMask:(1<<n)-1,accuracy:.88,abstain:.28},basis=[];
  for(let j=0;j<Math.min(4,Math.floor(n/3));j++)basis.push(7<<(3*j));
  const draw=()=>{let m=0;for(let j=0;j<n;j++)if(r()<.25)m|=1<<j;return m||1<<Math.floor(r()*n)};
  const low=()=>{let m=0;while(!m){for(const b of basis)if(r()<.5)m^=b}return m};
  const items=Array.from({length:24},(_,i)=>{
   const pick=family==='low-rank'?low:family==='switching'?(i<12?low:draw):draw;
   return {probe:pick(),task:pick()}
  });
  let hidden=Math.floor(r()*2**n);
  const events=items.map(({probe,task})=>{
   for(let j=0;j<n;j++)if(r()<c.flip)hidden^=1<<j;
   if(r()<c.coupled)hidden^=c.coupleMask;
   const y=(sign(hidden&probe)===1?1:-1)*(r()<c.accuracy?1:-1);
   return {probe,task,y,truth:sign(hidden&task)===-1?1:0}
  });
  return {c,events};
 }
 function choose(events,i,budget,prior){
  // Public schedule; observation outcomes and evaluator truth are not inspected.
  const target=events[i],out=new Set([0,target.probe,target.task,target.task^target.probe]);
  for(let j=i+1;j<Math.min(events.length,i+4);j++){
   const local=[events[j].probe,events[j].task,events[j].probe^events[j].task];
   for(const m of local)if(out.size<budget)out.add(m);
  }
  for(let j=i;j<Math.min(events.length,i+4)&&out.size<budget;j++){
   const list=[...out];for(const m of list)if(out.size<budget)out.add(m^events[j].probe);
  }
  // Keep previous scoped relationships if capacity remains, preferring narrower bounds.
  for(const [m] of [...prior].sort((a,b)=>(a[1][1]-a[1][0])-(b[1][1]-b[1][0])||a[0]-b[0]))if(out.size<budget)out.add(m);
  return [...out];
 }
 function filter(c,schedule,kind,budget=32){
  let moments=new Map([[0,[1,1]]]),i=0,peak=0,updates=0;
  const all=schedule.flatMap(x=>[x.probe,x.task]),closed=kind==='closed'?span(all,4096):null;
  if(kind==='closed'&&!closed)return null;
  const fixed=kind==='pairwise'||kind==='single'?[0,...Array.from({length:c.n},(_,j)=>1<<j)]:null;
  if(kind==='pairwise')for(let a=0;a<c.n;a++)for(let b=a+1;b<c.n;b++)fixed.push((1<<a)|(1<<b));
  return {step(event){
   const masks=closed??fixed??choose(schedule,i,budget,moments),next=new Map([[0,[1,1]]]);
   const old=m=>m===0?[1,1]:scale(moments.get(m)??(i===0?[0,0]:unknown),attenuation(m,c));
   const r=event.y*(2*c.accuracy-1),d=old(event.probe);
   for(const m of masks)if(m){next.set(m,posterior(old(m),old(m^event.probe),d,r));updates++}
   moments=next;i++;peak=Math.max(peak,moments.size);
   return bound(moments.get(event.task)??unknown)
  },metrics:()=>({peakScalars:2*peak,updates})}
 }
 function full(c){
  const N=2**c.n;let b=new Float64Array(N).fill(1/N),updates=0;
  return {step(e){
   for(let k=0;k<c.n;k++)for(let x=0;x<N;x++)if(!(x&(1<<k))){
    const y=x|(1<<k),a=b[x],d=b[y];b[x]=(1-c.flip)*a+c.flip*d;b[y]=(1-c.flip)*d+c.flip*a;updates+=2
   }
   const next=new Float64Array(N);let mass=0,one=0;
   for(let x=0;x<N;x++){
    const p=(1-c.coupled)*b[x]+c.coupled*b[x^c.coupleMask];
    const w=p*(sign(x&e.probe)===e.y?c.accuracy:1-c.accuracy);next[x]=w;mass+=w;if(sign(x&e.task)===-1)one+=w;updates++;
   }
   for(let x=0;x<N;x++)next[x]/=mass;b=next;
   return one/mass
  },metrics:()=>({peakScalars:2*N,updates})}
 }
 function particles(c,seed,K=256){
  const r=rng(seed);let p=Array.from({length:K},()=>Math.floor(r()*2**c.n)),updates=0;
  return {step(e){
   for(let i=0;i<K;i++){
    for(let j=0;j<c.n;j++)if(r()<c.flip)p[i]^=1<<j;
    if(r()<c.coupled)p[i]^=c.coupleMask;updates++;
   }
   let total=0,one=0;const cumulative=p.map(x=>{const w=sign(x&e.probe)===e.y?c.accuracy:1-c.accuracy;total+=w;if(sign(x&e.task)===-1)one+=w;return total});
   const start=r()*total/K,newP=[];let j=0;for(let i=0;i<K;i++){const x=start+i*total/K;while(cumulative[j]<x&&j<K-1)j++;newP.push(p[j]);updates++}p=newP;
   const q=one/total;return [q,q]
  },metrics:()=>({peakScalars:3*K,updates})}
 }
 const rows=[];
 const specs=[...[8,12].flatMap(n=>['low-rank','switching','high-rank'].map(family=>({n,family}))),{n:24,family:'low-rank'},{n:24,family:'switching'},{n:24,family:'high-rank'}];
 for(const {n,family} of specs)for(const seed of [15013,25013,35013,45013,55013,65013,75013,85013]){
  const {c,events}=make(n,seed,family),schedule=events.map(({probe,task})=>({probe,task}));
  const exact=n<=12?full(c):null,closed=filter(c,schedule,'closed');
  const policies=[['single',filter(c,schedule,'single')],['pairwise',filter(c,schedule,'pairwise')],['scope16',filter(c,schedule,'scope',16)],['scope64',filter(c,schedule,'scope',64)],['particles256',particles(c,seed+99)]];
  if(closed)policies.push(['closed-span',closed]);
  const metrics=Object.fromEntries(policies.map(([name])=>[name,{observations:0,abstentions:0,wrong:0,cost:0,covered:0,width:0,referenceCount:0,expectedRegret:0,certifiedDecisions:0,violations:0}]));
  let maxClosedError=0;
  for(const e of events){
   const ref=exact?exact.step(e):null;
   const outputs=Object.fromEntries(policies.map(([name,p])=>[name,p.step({probe:e.probe,task:e.task,y:e.y})]));
   const closedP=outputs['closed-span'];
   if(ref!==null&&closedP){maxClosedError=Math.max(maxClosedError,Math.abs((closedP[0]+closedP[1])/2-ref));assert(ref>=closedP[0]-1e-8&&ref<=closedP[1]+1e-8,'closed interval miss')}
   const reference=ref??(closedP?(closedP[0]+closedP[1])/2:null);
   for(const [name,[lo,hi]] of Object.entries(outputs)){
    assert(lo>=-eps&&hi<=1+eps&&lo<=hi,'invalid probability interval');
    const m=metrics[name],worst0=hi,worst1=1-lo,pick=worst0<=worst1?0:1,worst=Math.min(worst0,worst1);
    const abstain=worst>c.abstain;
    m.observations++;m.width+=hi-lo;m.abstentions+=Number(abstain);
    if(!abstain){m.wrong+=Number(pick!==e.truth);m.certifiedDecisions+=Number(name!=='particles256')}
    m.cost+=abstain?c.abstain:Number(pick!==e.truth);
    if(reference!==null){
     m.referenceCount++;const covered=reference>=lo-1e-8&&reference<=hi+1e-8;m.covered+=Number(covered);
     if(name!=='particles256')assert(covered,'interval missed reference');
     const loss=abstain?c.abstain:pick===0?reference:1-reference;
     m.expectedRegret+=loss-Math.min(c.abstain,reference,1-reference);
     if(!abstain&&name!=='particles256'&&loss>c.abstain+1e-8)m.violations++;
    }
   }
  }
  assert(maxClosedError<1e-7,'closed not exact');
  for(const [name,p] of policies){
   const m=metrics[name];assert(m.violations===0,'certificate violation');
   rows.push({n,family,seed,policy:name,...m,...p.metrics(),referenceType:exact?'full-probability':closed?'closed-span':'none'})
  }
  if(exact)rows.push({n,family,seed,policy:'full-reference',...exact.metrics(),referenceType:'full-probability'})
 }
 const summary={};for(const row of rows){
  const k=[row.n,row.family,row.policy].join('/');
  const s=summary[k]??={runs:0,observations:0,abstentions:0,wrong:0,cost:0,covered:0,width:0,referenceCount:0,expectedRegret:0,certifiedDecisions:0,violations:0,peakScalars:0,updates:0};s.runs++;
  for(const k of Object.keys(s))if(k!=='runs')s[k]=k==='peakScalars'?Math.max(s[k],row[k]??0):s[k]+(row[k]??0)
 }
 // Direct 2-bit example: same individual moments, opposite parity.
 assert(sign(0&3)===sign(3&3)&&sign(1&3)!==sign(0&3),'parity identity');
 return {specs,seeds:8,steps:24,summary,rows};
}
