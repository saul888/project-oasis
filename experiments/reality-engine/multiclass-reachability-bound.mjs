// Experiment 021: variable-cost, multi-output finite-field reachability bound.
export function experiment021(clock=()=>Date.now()){
 const assert=(v,m)=>{if(!v)throw Error(m)},rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 function problem(field,seed,family,costScale,h){
  const n=field===2?6:4,N=field**n,M=3,r=rng(seed),K=field**2,mod=x=>((x%field)+field)%field;
  const unit=Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>Number(i===j)));
  const vec=Array.from({length:N},(_,i)=>Array.from({length:n},(_,j)=>Math.floor(i/field**j)%field));
  const dot=(a,b)=>mod(a.reduce((s,x,j)=>s+x*b[j],0)),encode=v=>v.reduce((s,x,j)=>s+x*field**j,0);
  const plus=(a,b)=>a.map((x,i)=>mod(x+b[i]));
  // Invertible elementary row operations.
  for(let k=0;k<5*n;k++){const a=Math.floor(r()*n),b=Math.floor(r()*n);if(a!==b)unit[a]=plus(unit[a],unit[b])}
  const target=[unit[2],unit[3]],base=[unit[0],unit[1],plus(unit[0],unit[1]),unit[0],unit[1],plus(unit[0],unit[1]),unit[0]];
  const maps=Array.from({length:M},()=>base.map(v=>v.slice()));
  if(family==='rare'||family==='mixed'||family==='all'){
   for(const m of family==='rare'?[2]:family==='mixed'?[1,2]:[0,1,2]){
    maps[m][0]=unit[2];maps[m][1]=unit[3];maps[m][2]=plus(unit[2],unit[3]);
   }
  }
  if(family==='informed')for(const a of maps){a[6]=unit[2];a[0]=unit[3]}
  if(family==='random')for(const a of maps)for(let j=0;j<a.length;j++)a[j]=vec[1+Math.floor(r()*(N-1))];
  const labels=vec.map(x=>dot(target[0],x)+field*dot(target[1],x));
  const sensors=maps.map(a=>a.map(v=>vec.map(x=>dot(v,x))));
  const costs=Array.from({length:6},()=>costScale*(.65+.7*r())),a=.48,accuracy=.93;
  const prior=[.66,.30,.04],truth=Math.floor(r()*N),u=r(),trueModel=u<prior[0]?0:u<prior[0]+prior[1]?1:2;
  const observe=(b,s,y)=>{let z=0;const next=new Float64Array(M*N);
   for(let m=0;m<M;m++)for(let x=0;x<N;x++){const i=m*N+x;next[i]=b[i]*(sensors[m][s][x]===y?accuracy:(1-accuracy)/(field-1));z+=next[i]}
   for(let i=0;i<next.length;i++)next[i]/=z;return [z,next]
  };
  let initial=new Float64Array(M*N);for(let m=0;m<M;m++)for(let x=0;x<N;x++)initial[m*N+x]=prior[m]/N;
  const history=6,y=r()<accuracy?sensors[trueModel][history][truth]:(sensors[trueModel][history][truth]+1+Math.floor(r()*(field-1)))%field;
  initial=observe(initial,history,y)[1];
  // Rank computed by Gaussian elimination, not from the full probability-space reference.
  function rank(rows){
   const b=rows.map(v=>v.slice());let k=0;
   for(let j=0;j<n&&k<b.length;j++){
    let i=k;while(i<b.length&&!b[i][j])i++;if(i===b.length)continue;
    [b[i],b[k]]=[b[k],b[i]];
    const inv=b[k][j]===1?1:2;b[k]=b[k].map(x=>mod(x*inv));
    for(i=k+1;i<b.length;i++)if(b[i][j]){const c=b[i][j];b[i]=b[i].map((x,l)=>mod(x-c*b[k][l]))}
    k++;
   }return k
  }
  const bitcount=x=>{let k=0;while(x){x&=x-1;k++}return k};
  const fullMask=63,rankCache=Array.from({length:M},()=>new Map());
  function residual(m,used,stats){
   const cache=rankCache[m];if(cache.has(used))return cache.get(used);
   const rows=[maps[m][history]];
   for(let j=0;j<6;j++)if(used&(1<<j))rows.push(maps[m][j]);
   const d=rank([...rows,...target])-rank(rows),risk=Math.min(a,1-field**(-d));
   stats.rankComputations+=2;cache.set(used,risk);return risk
  }
  function solve(mode){
   const start=clock(),stats={nodes:0,branches:0,posteriorUpdates:0,pruned:0,rankComputations:0,subsetChecks:0,boundChecks:0,maxExcess:0};
   for(const c of rankCache)c.clear();
   const structural=new Map();
   function structure(used,remaining,depth,stats){
    const key=used+':'+remaining+':'+depth;if(structural.has(key))return structural.get(key);
    const values=[];
    for(let m=0;m<M;m++){
     if(mode==='free-all'){values.push(residual(m,used|remaining,stats));continue}
     let best=Infinity;
     for(let sub=remaining;;sub=(sub-1)&remaining){
      if(bitcount(sub)<=depth){
       let c=0;for(let j=0;j<6;j++)if(sub&(1<<j))c+=costs[j];
       best=Math.min(best,c+residual(m,used|sub,stats));stats.subsetChecks++;
      }
      if(!sub)break;
     }
     values.push(best)
    }
    structural.set(key,values);return values
   }
   function dfs(b,used,remaining,depth){
    stats.nodes++;const w=Array(M).fill(0),labelsMass=Array(K).fill(0);
    for(let m=0;m<M;m++)for(let x=0;x<N;x++){const p=b[m*N+x];w[m]+=p;labelsMass[labels[x]]+=p}
    let best={loss:Math.min(a,1-Math.max(...labelsMass)),action:null};
    if(!depth||!remaining)return best;
    for(let s=0;s<6;s++)if(remaining&(1<<s)){
     const nextUsed=used|(1<<s),rest=remaining^(1<<s),cost=costs[s];
     if(cost>best.loss+1e-10){stats.pruned++;continue}
     let lb=cost;
     if(mode!=='plain'){const v=structure(nextUsed,rest,depth-1,stats);lb+=v.reduce((p,x,m)=>p+w[m]*x,0)}
     if(mode!=='audit'&&lb>best.loss+1e-10){stats.pruned++;continue}
     stats.branches++;let loss=cost;
     for(let y=0;y<field;y++){const [p,next]=observe(b,s,y);stats.posteriorUpdates++;loss+=p*dfs(next,nextUsed,rest,depth-1).loss}
     if(mode==='audit'){stats.boundChecks++;stats.maxExcess=Math.max(stats.maxExcess,lb-loss);assert(lb<=loss+1e-9,'invalid multi-output bound')}
     if(loss<best.loss-1e-11)best={loss,action:s}
    }
    return best
   }
   const result=dfs(initial,0,fullMask,h);return {...result,...stats,elapsedMs:clock()-start};
  }
  return {solve,N,M,K,costs};
 }
 const rows=[],seeds=[21021,31021,41021,51021],modes=['plain','free-all','weighted'];
 for(const field of [2,3])for(const seed of seeds)for(const family of ['rare','mixed','all','informed','random'])for(const cost of [.02,.095])for(const h of [2,3]){
  const p=problem(field,seed,family,cost,h),audit=p.solve('audit'),results={};
  // Counterbalance order; one timed run per method, aggregate many small cases.
  const order=(seed+field+h+Number(cost>.05))%2?modes:[...modes].reverse();
  for(const m of order){const r=p.solve(m);assert(Math.abs(r.loss-audit.loss)<1e-9&&r.action===audit.action,'decision mismatch');results[m]=r}
  rows.push({field,seed,family,cost,h,states:p.N,classes:p.K,modelCount:p.M,audit,...results})
 }
 const totals={};for(const field of [2,3])for(const m of modes){
  const r=rows.filter(x=>x.field===field),sum=k=>r.reduce((s,x)=>s+x[m][k],0);
  totals[field+'/'+m]={cases:r.length,loss:sum('loss'),branches:sum('branches'),posteriorUpdates:sum('posteriorUpdates'),rankComputations:sum('rankComputations'),subsetChecks:sum('subsetChecks'),elapsedMs:sum('elapsedMs')};
 }
 return {cases:rows.length,boundChecks:rows.reduce((s,x)=>s+x.audit.boundChecks,0),maxExcess:Math.max(...rows.map(x=>x.audit.maxExcess)),totals,rows};
}
