// Experiment 008 infrastructure: explicit dependencies and bounded position evidence.
// Not a calibrated uncertainty model, policy, plan repair algorithm or novelty claim.
function clone(value){return JSON.parse(JSON.stringify(value))}
export class BeliefLedger {
 #nodes=new Map();
 #node(id){const n=this.#nodes.get(id);if(!n)throw Error(`Unknown belief: ${id}`);return n}
 define(id,dependencies=[]){
  if(typeof id!=='string'||!id||this.#nodes.has(id)||!Array.isArray(dependencies)||new Set(dependencies).size!==dependencies.length)throw Error('Invalid belief definition');
  for(const d of dependencies)this.#node(d);
  const n={id,dependencies:[...dependencies],dependents:new Set(),status:'unknown',value:null,version:0};
  this.#nodes.set(id,n);for(const d of dependencies)this.#node(d).dependents.add(id);
 }
 get(id){const {dependents,...n}=this.#node(id);return clone(n)}
 #invalidate(id){
  const seen=new Set(),queue=[...this.#node(id).dependents];
  for(let i=0;i<queue.length;i++){const d=queue[i];if(seen.has(d))continue;seen.add(d);const n=this.#node(d);if(n.status==='valid'){n.status='stale';n.version++}queue.push(...n.dependents)}
  return [...seen].sort();
 }
 commit(id,value){
  const n=this.#node(id);
  if(n.dependencies.some(d=>this.#node(d).status!=='valid'))throw Error('Cannot refresh from invalid dependencies');
  n.value=clone(value);n.status='valid';n.version++;return this.#invalidate(id);
 }
 unknown(id){
  const n=this.#node(id);if(n.dependencies.length)throw Error('Only evidence roots can become unknown');
  if(n.status==='unknown')return [];
  n.status='unknown';n.version++;return this.#invalidate(id);
 }
 observePosition(id,observation){
  const n=this.#node(id);if(n.dependencies.length)throw Error('Position must be an evidence root');
  if(observation===null)return {state:'unknown',affected:this.unknown(id)};
  const {center,uncertainty}=observation;
  if(!Array.isArray(center)||center.length!==3||!center.every(Number.isFinite)||!Number.isFinite(uncertainty)||uncertainty<0)throw Error('Invalid position evidence');
  const next={center:[...center],uncertainty};
  if(n.status!=='valid'){
   const state=n.version===0?'initialized':'reacquired';
   return {state,affected:this.commit(id,next)};
  }
  const prior=n.value;
  if(!prior||!Array.isArray(prior.center)||prior.center.length!==3||!prior.center.every(Number.isFinite)||!Number.isFinite(prior.uncertainty)||prior.uncertainty<0)throw Error('Root is not position evidence');
  const displacement=Math.hypot(...center.map((x,i)=>x-prior.center[i]));
  const threshold=prior.uncertainty+uncertainty;
  // Keep the reference fixed on consistent observations to avoid cumulative drift.
  // These are deterministic tolerance bounds, not calibrated probabilities.
  if(displacement<=threshold)return {state:'consistent',displacement,threshold,affected:[]};
  return {state:'changed',displacement,threshold,affected:this.commit(id,next)};
 }
}
