import {BeliefLedger} from '../experiments/reality-engine/belief-ledger.mjs';
function runChecks(BeliefLedger){
 let count=0;
 const check=(condition,message)=>{if(!condition)throw Error(message);count++};
 const eq=(a,b,message)=>check(JSON.stringify(a)===JSON.stringify(b),message);
 const throws=(f,message)=>{let rejected=false;try{f()}catch{rejected=true}check(rejected,message)};
 const b=new BeliefLedger(),pos=x=>({center:[x,0,0],uncertainty:.0625});
 for(const id of ['target','goal','grip'])b.define(id);
 b.define('approach',['target']);b.define('carry',['target','goal']);b.define('release',['carry','goal','grip']);
 b.observePosition('target',pos(0));b.observePosition('goal',pos(2));b.commit('grip',{effort:2});
 b.commit('approach',[1]);b.commit('carry',[2]);b.commit('release',true);
 eq(b.observePosition('target',pos(.1)).state,'consistent','small movement');
 eq(b.get('target').value.center,[0,0,0],'anchor must not drift');
 eq(b.observePosition('target',pos(.2)).affected,['approach','carry','release'],'transitive diamond invalidation');
 for(const id of ['approach','carry','release'])eq(b.get(id).status,'stale',id+' stale');
 for(const id of ['goal','grip'])eq(b.get(id).status,'valid',id+' retained');
 throws(()=>b.commit('release',true),'reject stale prerequisites');
 b.commit('approach',[3]);b.commit('carry',[4]);b.commit('release',true);
 eq(b.observePosition('goal',null).state,'unknown','missing is not movement');
 eq(b.get('goal').status,'unknown','unknown evidence');
 eq(b.get('approach').status,'valid','unrelated approach retained');
 eq(b.get('carry').status,'stale','dependent carry invalidated');
 eq(b.observePosition('goal',pos(2)).state,'reacquired','reacquisition');
 eq(b.get('carry').status,'stale','reacquisition does not automatically validate plan');
 b.commit('carry',[5]);b.commit('release',true);
 const snapshot=b.get('target');snapshot.value.center[0]=99;
 eq(b.get('target').value.center,[.2,0,0],'snapshot isolated');
 throws(()=>b.define('cycle',['cycle']),'cannot create cycle or missing dependency');
 throws(()=>b.define('target'),'duplicate rejected');
 throws(()=>b.observePosition('target',{center:[NaN,0,0],uncertainty:.1}),'invalid observation');
 throws(()=>b.observePosition('target',{center:[0,0,0],uncertainty:-1}),'negative tolerance');
 throws(()=>b.unknown('carry'),'derived evidence cannot be marked as a root');
 // Cross-check affected nodes against independently propagated reachability in seeded DAGs.
 let seed=81013;const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 for(let trial=0;trial<40;trial++){
  const g=new BeliefLedger(),deps=[];
  for(let i=0;i<20;i++){
   deps[i]=[];for(let j=0;j<i;j++)if(rand()<.13)deps[i].push(String(j));
   g.define(String(i),deps[i]);g.commit(String(i),i);
  }
  const roots=deps.map((d,i)=>d.length?null:i).filter(i=>i!==null);
  const root=roots[Math.floor(rand()*roots.length)],expected=new Set([String(root)]);
  for(let i=root+1;i<20;i++)if(deps[i].some(d=>expected.has(d)))expected.add(String(i));
  const affected=g.commit(String(root),100);expected.delete(String(root));
  eq(affected,[...expected].sort(),'DAG reachability');
  for(let i=0;i<20;i++)eq(g.get(String(i)).status,expected.has(String(i))?'stale':'valid','DAG status');
 }
 return count;
}
console.log('PASS belief ledger assertions: '+runChecks(BeliefLedger));
