// Experiment 002: bounded translational sphere dynamics, not a general rigid-body engine.
export const DT=1/60
export const LIMIT=6
export const RADIUS=.25
export const FORCE_LIMIT=2.5
const axes=[0,1,2],zero=()=>[0,0,0],copy=structuredClone
const vec=(v)=>Array.isArray(v)&&v.length===3&&v.every(Number.isFinite)
const norm=v=>Math.hypot(...v)
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x))
export function makeWorld({gravity=[0,-3,0],mass=1,gains=[8,10,6],drag=.35,position=[-2,0,1],velocity=[0,0,0],goal=[2,1,-1]}={}){
 if(![gravity,gains,position,velocity,goal].every(vec)||norm(gravity)>5||!Number.isFinite(mass)||mass<.5||mass>3||gains.some(x=>x<3||x>14)||!Number.isFinite(drag)||drag<0||drag>1.5||[position,goal].some(p=>p.some(x=>Math.abs(x)>LIMIT-RADIUS))||norm(velocity)>10)throw Error('Invalid chamber')
 return {position:position.slice(),velocity:velocity.slice(),goal:goal.slice(),rules:{gravity:gravity.slice(),mass,gains:gains.slice(),drag},tick:0,contacts:0}
}
export function observe3(w){return {position:w.position.slice(),velocity:w.velocity.slice(),goal:w.goal.slice(),tick:w.tick}}
export function advance(w,force){
 if(!vec(force)||force.some(x=>Math.abs(x)>FORCE_LIMIT+1e-9))throw Error('Invalid bounded force')
 const n=copy(w),r=w.rules
 for(const i of axes){
  n.velocity[i]+=DT*(r.gravity[i]+r.gains[i]*force[i]/r.mass-r.drag*w.velocity[i])
  n.position[i]+=DT*n.velocity[i]
  if(Math.abs(n.position[i])>LIMIT-RADIUS){n.position[i]=clamp(n.position[i],-LIMIT+RADIUS,LIMIT-RADIUS);n.velocity[i]*=-.3;n.contacts++}
 }
 n.tick++
 return n
}
// A probe is a resettable, independent chamber intervention. The observer never sees rules.
export function createProbeOracle(world){
 let count=0
 return {count:()=>count,probe(velocity,force){
  if(!vec(velocity)||norm(velocity)>3)throw Error('Invalid probe velocity')
  const trial={...copy(world),position:zero(),velocity:velocity.slice(),tick:0,contacts:0}
  const after=advance(trial,force);count++
  return {velocity:velocity.slice(),force:force.slice(),acceleration:axes.map(i=>(after.velocity[i]-velocity[i])/DT)}
 }}
}
const difference=(a,b)=>a.map((x,i)=>x-b[i])
export function calibrate(oracle,prior=null,tolerance=1e-7){
 const start=oracle.count(),g=oracle.probe(zero(),zero()).acceleration
 const velocity=[1,-1,.5],d=oracle.probe(velocity,zero()).acceleration
 const drag=velocity.reduce((s,v,i)=>s+v*(g[i]-d[i]),0)/velocity.reduce((s,v)=>s+v*v,0)
 const x=oracle.probe(zero(),[1,0,0]).acceleration[0]-g[0]
 let scale
 if(prior){
  if(!vec(prior.ratios)||prior.ratios.some(x=>x<=0)||Math.abs(prior.ratios[0]-1)>1e-9)throw Error('Invalid capability')
  scale=prior.ratios.map(v=>v*x)
 }else{
  scale=[x,...[1,2].map(i=>{const f=zero();f[i]=1;return oracle.probe(zero(),f).acceleration[i]-g[i]})]
 }
 const model={gravity:g,drag,scale}
 // Held-out mixed-force and moving-state observation, not a fitted sample.
 const v=[-.5,1,.75],u=[.6,-.8,1.1],actual=oracle.probe(v,u).acceleration
 const predicted=axes.map(i=>g[i]+scale[i]*u[i]-drag*v[i])
 const residual=norm(difference(actual,predicted))
 const accepted=scale.every(x=>x>0&&Number.isFinite(x))&&Number.isFinite(drag)&&drag>=-1e-8&&residual<=tolerance
 return {model:accepted?model:null,residual,probes:oracle.count()-start,accepted}
}
export function capability(model){
 if(!model||!vec(model.scale)||model.scale.some(x=>x<=0))throw Error('No validated model')
 return {version:1,ratios:model.scale.map(x=>x/model.scale[0])}
}
export function controller(state,model){
 return axes.map(i=>clamp((3.5*(state.goal[i]-state.position[i])-2.8*state.velocity[i]-model.gravity[i]+model.drag*state.velocity[i])/model.scale[i],-FORCE_LIMIT,FORCE_LIMIT))
}
export function reached(w){return norm(difference(w.goal,w.position))<.10&&norm(w.velocity)<.12}
export function rollout(world,model,{maxSteps=900,actions=null}={}){
 let w=copy(world),stable=0;const history=[],commands=[]
 for(let i=0;i<maxSteps;i++){
  const force=actions?(actions[i]||zero()):controller(observe3(w),model)
  w=advance(w,force);commands.push(force);if(i%6===0)history.push(observe3(w))
  stable=reached(w)?stable+1:0
  if(stable>=12)return {success:true,steps:i+1,contacts:w.contacts,world:w,history,commands}
 }
 return {success:false,steps:maxSteps,contacts:w.contacts,world:w,history,commands}
}
export class ChamberStore{
 #worlds=new Map()
 constructor(world=makeWorld()){this.#worlds.set('origin',{world:copy(world),parent:null,events:[]})}
 read(id){const entry=this.#worlds.get(id);if(!entry)throw Error('Unknown chamber');return copy(entry.world)}
 fork(parent,id,changes={}){
  if(!/^[a-z0-9-]{1,32}$/.test(id)||this.#worlds.has(id)||this.#worlds.size>=12||Object.keys(changes).some(k=>!['gravity','mass','gains','drag','position','velocity','goal'].includes(k)))throw Error('Invalid branch')
  const source=this.read(parent)
  const world=makeWorld({...source.rules,position:source.position,velocity:source.velocity,goal:source.goal,...changes})
  this.#worlds.set(id,{world,parent,events:[]});return this.read(id)
 }
 act(id,force){
  const entry=this.#worlds.get(id);if(!entry||entry.events.length>=1800)throw Error('Chamber action budget')
  entry.world=advance(entry.world,force);entry.events.push(force.slice());return this.read(id)
 }
 export(){return [...this.#worlds].map(([id,b])=>({id,parent:b.parent,world:copy(b.world),events:copy(b.events)}))}
}
