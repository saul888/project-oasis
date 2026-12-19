// Experiment 022: finite-hypothesis acquisition bound with arbitrary likelihood equivalence and terminal losses.
export function experiment022(gripOracle,clock=()=>Date.now(),options={}){
 const assert=(v,m)=>{if(!v)throw Error(m)},rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296},sum=a=>a.reduce((x,y)=>x+y,0);
 const pc=x=>{let n=0;while(x){x&=x-1;n++}return n};
 function make(seed,family){
  const r=rng(seed),N=family==='grip'?36:32,J=6;
  const weights=Array.from({length:N},()=>.05+r()**2),total=sum(weights),belief=weights.map(x=>x/total),cost=Array.from({length:J},()=>.025+.085*r());
  let likelihood,loss;
  if(family==='grip'){
   // Existing quasi-static grip oracle; a hidden coefficient and sensor reliability model.
   const efforts=[.18,.32,.46,.60,.74,.88],options=[.25,.40,.55,.70,.85,1];
   const worlds=Array.from({length:N},(_,i)=>({mass:1,gravity:[0,3,0],coefficient:3.5+Math.floor(i/3)*1.1,accuracy:[.82,.94,.99][i%3]}));
   const good=(w,e)=>gripOracle(w).probe(e);
   likelihood=efforts.map(e=>worlds.map(w=>good(w,e)?[1-w.accuracy,w.accuracy]:[w.accuracy,1-w.accuracy]));
   loss=options.map(e=>worlds.map(w=>.22*e+(good(w,e)?0:1)));
   loss.push(worlds.map(()=>.40)); // abstain
  }else{
   const hidden=Array.from({length:N},(_,x)=>[x&1,(x>>1)&1,(x>>2)&1,(x>>3)&1,(x>>4)&1]);
   const label=hidden.map(([a,b,c,d,e])=>family==='synergy'?(a^b^c):family==='mixed'?((a&b)+2*(c^d)):family==='uninformative'?(d^e):(a+b*c+d*e)%3);
   const classes=1+Math.max(...label);
   likelihood=Array.from({length:J},(_,s)=>hidden.map((v,x)=>{
    let z;
    if(family==='synergy')z=s<3?v[s]:v[3]^(s%2?v[4]:0);
    else if(family==='uninformative')z=v[s%3]^(s>2?v[(s+1)%3]:0);
    else if(family==='mixed')z=[v[0],v[1],v[2],v[3],v[0]&v[1],v[2]^v[3]][s];
    else z=(v[s%5]+v[(s+1)%5]*v[(s+3)%5]+s)%3;
    const accuracy=family==='random'?[.75,.9][v[4]]:.94;
    const outcomes=family==='random'?3:2;
    return Array.from({length:outcomes},(_,y)=>y===z?accuracy:(1-accuracy)/(outcomes-1))
   }));
   loss=Array.from({length:classes},(_,a)=>label.map((y,x)=>a===y?0:.6+.25*((x+a)%3)));
   loss.push(label.map((_,x)=>.40+.06*(x%2)));
  }
  return {belief,likelihood,loss,cost,N,J,family}
 }
 function prepare(p,stats){
  const {N,J,likelihood}=p,cache=new Map();
  // Group complete likelihood vectors, not actual outcomes or ground truth labels.
  const keys=likelihood.map(s=>s.map(v=>JSON.stringify(v)));
  function partition(mask){
   if(cache.has(mask))return cache.get(mask);
   const ids=new Int32Array(N),map=new Map();
   for(let x=0;x<N;x++){
    let k='';for(let j=0;j<J;j++)if(mask&(1<<j))k+='|'+keys[j][x];
    if(!map.has(k))map.set(k,map.size);
    ids[x]=map.get(k);stats.partitionStateVisits++;
   }
   const out={ids,count:map.size};cache.set(mask,out);return out
  }
  return partition
 }
 function risk(b,loss){let best=Infinity,action=null;for(let a=0;a<loss.length;a++){let v=0;for(let x=0;x<b.length;x++)v+=b[x]*loss[a][x];if(v<best-1e-12){best=v;action=a}}return {loss:best,action}}
 function observe(b,likelihood,s,y){
  let z=0;const next=new Float64Array(b.length);
  for(let x=0;x<b.length;x++){next[x]=b[x]*likelihood[s][x][y];z+=next[x]}
  if(z>0)for(let x=0;x<b.length;x++)next[x]/=z;
  return [z,next]
 }
 function reference(p,h){
  const {belief,likelihood,loss,cost,J}=p;
  let branches=0;
  function dfs(b,remaining,depth){
   const terminal=risk(b,loss);let out={...terminal,probe:null};
   if(!depth)return out;
   for(let j=0;j<J;j++)if(remaining&(1<<j)){
    branches++;let value=cost[j];
    for(let y=0;y<likelihood[j][0].length;y++){const [prob,post]=observe(b,likelihood,j,y);if(prob)value+=prob*dfs(post,remaining^(1<<j),depth-1).loss}
    if(value<out.loss-1e-11)out={loss:value,action:null,probe:j}
   }
   return out
  }
  return {...dfs(belief,(1<<J)-1,h),branches}
 }
 function solve(p,h,variant){
  const useMemo=variant.startsWith('memo-'),hybrid=variant==='memo-hybrid';
  const mode=hybrid?'partition':useMemo?variant.slice(5):variant;
  const memo=new Map();
  const start=clock(),{belief,likelihood,loss,cost,N,J}=p,stats={nodes:0,branches:0,posteriorUpdates:0,pruned:0,partitionStateVisits:0,cellRiskStateVisits:0,subsetStateVisits:0,noiselessNodes:0,boundChecks:0,maxExcess:0,memoHits:0};
  const partition=prepare(p,stats);
  const costs=Array.from({length:1<<J},(_,mask)=>cost.reduce((v,c,j)=>v+((mask&(1<<j))?c:0),0));
  function risks(b,mask){
   const {ids,count}=partition(mask),mass=new Float64Array(count),v=Array.from({length:loss.length},()=>new Float64Array(count));
   for(let x=0;x<N;x++){const c=ids[x];mass[c]+=b[x];for(let a=0;a<loss.length;a++)v[a][c]+=b[x]*loss[a][x];stats.cellRiskStateVisits++}
   const out=Array.from({length:count},(_,c)=>mass[c]>0?Math.min(...v.map(a=>a[c]))/mass[c]:0);
   return Array.from(ids,i=>out[i])
  }
  function noiselessOracle(b,remaining,depth,forced=null){
   // Reveal exact likelihood-cell IDs for selected sensors rather than sample noise.
   // This dominates the real observation, since noise can be simulated from the ID.
   stats.noiselessNodes++;
   let best=forced===null?risk(b,loss).loss:Infinity;
   if(!depth)return best;
   for(let s=0;s<J;s++)if((remaining&(1<<s))&&(forced===null||forced===s)){
    if(cost[s]>best+1e-10)continue;
    const {ids,count}=partition(1<<s),groups=Array.from({length:count},()=>new Float64Array(N)),mass=new Float64Array(count);
    for(let x=0;x<N;x++){groups[ids[x]][x]=b[x];mass[ids[x]]+=b[x]}
    let v=cost[s];
    for(let c=0;c<count;c++)if(mass[c]){
     const post=groups[c].map(x=>x/mass[c]);v+=mass[c]*noiselessOracle(post,remaining^(1<<s),depth-1)
    }
    best=Math.min(best,v)
   }
   return best
  }
  function dfs(b,remaining,depth,history=0){
   stats.nodes++;
   if(useMemo&&memo.has(history)){stats.memoHits++;return memo.get(history)}
   let best={...risk(b,loss),probe:null};
   const finish=()=>{if(useMemo)memo.set(history,best);return best};
   if(!depth||!remaining)return finish();
   const cache=new Map(),get=mask=>{if(!cache.has(mask))cache.set(mask,risks(b,mask));return cache.get(mask)};
   function lower(s){
    const first=1<<s;
    if(hybrid&&depth===1)return cost[s];
    if(mode==='plain')return cost[s];
    if(mode==='noiseless')return noiselessOracle(b,remaining,depth,s);
    const free=cost[s]+sum(get(remaining).map((x,i)=>x*b[i]));
    if(mode==='free-all'||(hybrid&&free>best.loss+1e-10))return free;
    const min=Array(N).fill(Infinity),rest=remaining^first;
    for(let sub=rest;;sub=(sub-1)&rest){
     if(pc(sub)<depth){
      const mask=sub|first,v=get(mask),c=costs[mask];
      for(let x=0;x<N;x++){min[x]=Math.min(min[x],c+v[x]);stats.subsetStateVisits++}
     }
     if(!sub)break
    }
    return Math.max(free,sum(min.map((x,i)=>x*b[i])))
   }
   for(let s=0;s<J;s++)if(remaining&(1<<s)){
    if(cost[s]>best.loss+1e-10){stats.pruned++;continue}
    const lb=lower(s);
    if(mode!=='audit'&&lb>best.loss+1e-10){stats.pruned++;continue}
    stats.branches++;let v=cost[s];
    for(let y=0;y<likelihood[s][0].length;y++){const [prob,post]=observe(b,likelihood,s,y);stats.posteriorUpdates++;if(prob)v+=prob*dfs(post,remaining^(1<<s),depth-1,history+(y+1)*4**s).loss}
    if(mode==='audit'){stats.boundChecks++;stats.maxExcess=Math.max(stats.maxExcess,lb-v);assert(lb<=v+1e-9,'partition bound inadmissible')}
    if(v<best.loss-1e-11)best={loss:v,action:null,probe:s}
   }
   return finish()
  }
  return {...dfs(belief,(1<<J)-1,h),...stats,uniqueMemoEntries:memo.size,elapsedMs:clock()-start}
 }
 const rows=[],modes=options.optimized?['memo-plain','memo-free-all','memo-partition','memo-hybrid']:['plain','free-all','partition','noiseless'];
 const repeats=options.repeats??1;
 for(const seed of [22022,32022,42022,52022,62022,72022])for(const family of ['synergy','uninformative','mixed','random','grip'])for(const h of [2,3]){
  const p=make(seed,family),ref=reference(p,h),audit=solve(p,h,'audit'),results={};
  assert(Math.abs(audit.loss-ref.loss)<1e-9&&audit.probe===ref.probe&&audit.action===ref.action,'independent exhaustive mismatch');
  const order=(seed+h+family.length)%2?modes:[...modes].reverse();
  const times=Object.fromEntries(modes.map(m=>[m,[]]));
  for(let rep=0;rep<repeats;rep++)for(const mode of (rep%2?[...order].reverse():order)){
   const v=solve(p,h,mode);assert(Math.abs(v.loss-ref.loss)<1e-9&&v.probe===ref.probe&&v.action===ref.action,'policy mismatch '+mode);
   results[mode]??=v;times[mode].push(v.elapsedMs);
  }
  for(const mode of modes){const t=[...times[mode]].sort((a,b)=>a-b);results[mode].elapsedMs=t[Math.floor(t.length/2)];results[mode].timingSamples=times[mode]}
  rows.push({seed,family,h,ref,audit,...results})
 }
 const totals={};
 for(const family of ['all','synergy','uninformative','mixed','random','grip'])for(const mode of modes){
  const r=rows.filter(x=>family==='all'||x.family===family),s=k=>sum(r.map(x=>x[mode][k]));
  totals[family+'/'+mode]={cases:r.length,loss:s('loss'),branches:s('branches'),posteriorUpdates:s('posteriorUpdates'),elapsedMs:s('elapsedMs'),partitionStateVisits:s('partitionStateVisits'),cellRiskStateVisits:s('cellRiskStateVisits'),subsetStateVisits:s('subsetStateVisits'),noiselessNodes:s('noiselessNodes'),memoHits:s('memoHits'),uniqueMemoEntries:s('uniqueMemoEntries')}
 }
 return {cases:rows.length,repeats,optimized:!!options.optimized,boundChecks:sum(rows.map(x=>x.audit.boundChecks)),maxExcess:Math.max(...rows.map(x=>x.audit.maxExcess)),totals,rows}
}
