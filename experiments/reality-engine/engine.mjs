// Original OASIS research prototype. Discrete physics, not a general-purpose 3D simulator.
export const ACTIONS=['left','right','up','down','wait']
export const GRAVITIES=['none','left','right','up','down']
const V={left:[-1,0],right:[1,0],up:[0,-1],down:[0,1],wait:[0,0],none:[0,0]}
const eq=(a,b)=>a[0]===b[0]&&a[1]===b[1]
const plus=(a,b)=>[a[0]+b[0],a[1]+b[1]]
const key=p=>p.join(',')
const copy=x=>structuredClone(x)
export function validate(w){
 if(!Number.isInteger(w.width)||!Number.isInteger(w.height)||w.width<3||w.height<3||w.width>10||w.height>10)throw Error('Unsupported grid')
 const inside=p=>Array.isArray(p)&&p.length===2&&p.every(Number.isInteger)&&p[0]>=0&&p[0]<w.width&&p[1]>=0&&p[1]<w.height
 if(!Array.isArray(w.walls)||w.walls.length>100||!w.walls.every(inside)||new Set(w.walls.map(key)).size!==w.walls.length)throw Error('Invalid walls')
 for(const p of [w.agent,w.crate,w.goal])if(!inside(p)||w.walls.some(q=>eq(p,q)))throw Error('Invalid position')
 if(eq(w.agent,w.crate)||!GRAVITIES.includes(w.rules?.gravity)||!['push','blocked'].includes(w.rules?.contact))throw Error('Invalid physics or overlapping bodies')
 return w
}
export function initialWorld(){
 return validate({width:8,height:6,walls:[[3,1],[3,2],[5,4]],agent:[1,3],crate:[2,3],goal:[7,5],rules:{gravity:'down',contact:'push'},tick:0})
}
const solid=(w,p)=>p[0]<0||p[1]<0||p[0]>=w.width||p[1]>=w.height||w.walls.some(q=>eq(p,q))
export function step(w,action){
 if(!ACTIONS.includes(action))throw Error('Unknown action')
 const n=copy(w),d=V[action],target=plus(n.agent,d)
 // The agent is an anchored crawler; cargo alone responds to the gravity field.
 if(action!=='wait'&&!solid(n,target)){
  if(eq(target,n.crate)){
   const beyond=plus(n.crate,d)
   if(n.rules.contact==='push'&&!solid(n,beyond)){n.crate=beyond;n.agent=target}
  }else n.agent=target
 }
 const fall=plus(n.crate,V[n.rules.gravity])
 if(!solid(n,fall)&&!eq(fall,n.agent))n.crate=fall
 n.tick=(w.tick||0)+1
 return n
}
export const solved=w=>eq(w.crate,w.goal)
export const signature=w=>JSON.stringify([w.agent,w.crate])
export class RealityStore{
 #branches=new Map()
 constructor(world=initialWorld()){this.#branches.set('origin',{world:copy(validate(world)),parent:null,history:[]})}
 list(){return [...this.#branches].map(([id,b])=>({id,parent:b.parent,tick:b.world.tick,solved:solved(b.world)}))}
 read(id){const b=this.#branches.get(id);if(!b)throw Error('Unknown reality');return copy(b.world)}
 fork(parent,id,changes={}){
  if(typeof id!=='string'||!/^[a-z0-9-]{1,32}$/.test(id)||this.#branches.has(id)||this.#branches.size>=12)throw Error('Invalid branch')
  if(Object.keys(changes).some(k=>!['gravity','contact','walls','agent','crate','goal'].includes(k)))throw Error('Unknown reality change')
  const w=this.read(parent)
  for(const k of ['walls','agent','crate','goal'])if(k in changes)w[k]=copy(changes[k])
  for(const k of ['gravity','contact'])if(k in changes)w.rules[k]=changes[k]
  this.#branches.set(id,{world:validate(w),parent,history:[]})
  return this.read(id)
 }
 act(id,action){
  const b=this.#branches.get(id);if(!b)throw Error('Unknown reality')
  if(b.history.length>=1000)throw Error('Reality action budget exceeded')
  const before=copy(b.world),after=step(before,action)
  b.history.push({before,action,after:copy(after)});b.world=after
  return copy(after)
 }
 history(id){const b=this.#branches.get(id);if(!b)throw Error('Unknown reality');return copy(b.history)}
}
// The learner receives visible positions, obstacles, and actions, never the true rules.
export function observe(w){const {rules,...visible}=w;return copy(visible)}
export function predict(visible,rules,action){return observe(step({...copy(visible),rules},action))}
export class CapabilityLearner{
 // Contact behavior is transferable only under the explicit shared-contact assumption.
 contacts=['push','blocked']
 fitContact(samples){
  const next=this.contacts.filter(contact=>samples.every(s=>GRAVITIES.some(gravity=>signature(predict(s.before,{contact,gravity},s.action))===signature(s.after))))
  if(!next.length)throw Error('Observations contradict shared contact model')
  this.contacts=next
  return next.slice()
 }
 infer(samples){
  const models=[]
  for(const contact of this.contacts)for(const gravity of GRAVITIES){
   const rules={contact,gravity}
   if(samples.every(s=>signature(predict(s.before,rules,s.action))===signature(s.after)))models.push(rules)
  }
  return models
 }
}
// Generate observations by intervening on independent experimental snapshots.
// The hidden engine executes each probe; the learner only sees the resulting positions.
export function collectProbes(w,limit=120){
 const out=[]
 for(const action of ACTIONS)for(let y=0;y<w.height;y++)for(let x=0;x<w.width;x++){
  const agent=[x,y]
  if(solid(w,agent)||eq(agent,w.crate))continue
  const trial={...copy(w),agent}
  out.push({before:observe(trial),action,after:observe(step(trial,action))})
  if(out.length>=limit)return out
 }
 return out
}
export function identify(learner,w,budget=250){
 // Probe snapshots use the actual rule engine, not a lookup of the hidden rule fields.
 // Validate the entire bounded observation set, including contact interventions.
 const samples=collectProbes(w,budget)
 // Never stop on an early unique hypothesis: later observations can falsify it.
 // Also prioritize contact interventions at the crate before the broad position sweep.
 const contact=samples.filter(s=>s.action!=='wait'&&eq(plus(s.before.agent,V[s.action]),s.before.crate))
 const ordered=[...contact,...samples.filter(s=>!contact.includes(s))]
 const models=learner.infer(ordered)
 return {model:models.length===1?models[0]:null,samples:ordered,hypotheses:models}
}
export function plan(visible,model,maxStates=10000){
 if(!model)return null
 const start=validate({...copy(visible),rules:copy(model)})
 const queue=[{w:start,actions:[]}],seen=new Set([signature(start)])
 for(let i=0;i<queue.length;i++){
  const {w,actions}=queue[i]
  if(solved(w))return {actions,expanded:i+1}
  for(const a of ACTIONS){
   const n=step(w,a),k=signature(n)
   if(seen.has(k))continue
   seen.add(k);queue.push({w:n,actions:[...actions,a]})
   if(seen.size>maxStates)return null
  }
 }
 return null
}
export function execute(w,actions){
 let current=copy(w)
 for(const action of actions){if(solved(current))break;current=step(current,action)}
 return {world:current,success:solved(current)}
}
// Restricted command grammar. No eval, script injection or LLM required.
export function parseLaw(text){
 const s=String(text).trim().toLowerCase().replace(/[.!]$/,'')
 const m=s.match(/^(?:set gravity(?: to)?|make gravity pull(?: everything)?(?: toward| towards)?(?: the)?) (up|down|left|right|none|ceiling|floor)$/)
 if(!m)throw Error('Try: Set gravity up / Make gravity pull toward the ceiling')
 return {gravity:({ceiling:'up',floor:'down'})[m[1]]||m[1]}
}
