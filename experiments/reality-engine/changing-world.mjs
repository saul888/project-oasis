// Experiment 011: within-task unannounced dynamics changes in the existing continuous chamber.
import {makeWorld,advance,observe3,createProbeOracle,controller,reached,DT,LIMIT,RADIUS} from './continuous.mjs'
const axes=[0,1,2],zero=()=>[0,0,0],v=[.6,-.9,1.1],u=[.8,-1.1,.7],v2=[-.7,.4,.8],u2=[-.5,.9,1.2]
const norm=a=>Math.hypot(...a)
const residual=(m,velocity,force,actual)=>norm(axes.map(i=>actual[i]-(m.gravity[i]+m.scale[i]*force[i]-m.drag*velocity[i])))
export function fitDynamics(probe,prior=null,mode='full',tol=1e-7){
 let probes=0
 const read=(velocity,force)=>{probes++;return probe(velocity,force).acceleration}
 const gravity=read(zero(),zero())
 if(prior&&mode==='selective'){
  const mixed=read(v,u),candidate={gravity,drag:prior.drag,scale:prior.scale.slice()}
  if(residual(candidate,v,u,mixed)<=tol){
   // Independent validation avoids drag/gain cancellation at one operating point.
   const validation=read(v2,u2)
   if(residual(candidate,v2,u2,validation)<=tol)return {model:candidate,probes,retained:4}
  }
  // The diagnostic is reused rather than discarded; fit drag and derive gains.
  const dragObs=read(v,zero()),drag=axes.reduce((s,i)=>s+v[i]*(gravity[i]-dragObs[i]),0)/axes.reduce((s,i)=>s+v[i]**2,0)
  const model={gravity,drag,scale:axes.map(i=>(mixed[i]-gravity[i]+drag*v[i])/u[i])}
  const valid=read(v2,u2)
  return {model:validModel(model)&&residual(model,v2,u2,valid)<=tol?model:null,probes,retained:0}
 }
 const dragObs=read(v,zero()),drag=axes.reduce((s,i)=>s+v[i]*(gravity[i]-dragObs[i]),0)/axes.reduce((s,i)=>s+v[i]**2,0)
 const mixed=read(v,u),model={gravity,drag,scale:axes.map(i=>(mixed[i]-gravity[i]+drag*v[i])/u[i])}
 const valid=read(v2,u2)
 return {model:validModel(model)&&residual(model,v2,u2,valid)<=tol?model:null,probes,retained:0}
}
function validModel(m){return Number.isFinite(m.drag)&&m.drag>=-1e-8&&m.scale.every(x=>Number.isFinite(x)&&x>0)}
export function createChangingWorldTrial(world,changes=[]){
 let w=structuredClone(world),probes=0,stable=0
 const events=[]
 const agent=Object.freeze({
  observe:()=>observe3(w),
  probe(velocity,force){probes++;return createProbeOracle(w).probe(velocity,force)},
  step(force){
   for(const e of changes.filter(e=>e.tick===w.tick)){
    const next=makeWorld({...w.rules,...e.rules,position:w.position,velocity:w.velocity,goal:w.goal})
    w={...next,tick:w.tick,contacts:w.contacts};events.push({tick:w.tick,changed:Object.keys(e.rules)})
   }
   w=advance(w,force);stable=reached(w)?stable+1:0
   return observe3(w)
  }
 })
 return {agent,evaluate:()=>({success:stable>=12,steps:w.tick,contacts:w.contacts,probes,events:structuredClone(events),error:norm(w.position.map((x,i)=>x-w.goal[i]))})}
}
export function runChangingWorld(agent,prior,{mode='selective',maxSteps=900,tolerance=1e-6}={}){
 if(!['selective','full','stale'].includes(mode))throw Error('Bad mode')
 let model=structuredClone(prior),probes=0,retained=0,recalibrations=0,stable=0,detections=[]
 const start=performance.now()
 const fit=()=>{
  const r=fitDynamics(agent.probe,model,mode)
  probes+=r.probes;retained+=r.retained;recalibrations++
  if(!r.model)return false
  model=r.model;return true
 }
 const result=(success,reason,steps)=>({success,reason,steps,probes,retained,recalibrations,detections,elapsedMs:performance.now()-start})
 if(mode!=='stale'&&!fit())return result(false,'Initial calibration rejected',0)
 let before=agent.observe()
 for(let i=0;i<maxSteps;i++){
  const force=controller(before,model),after=agent.step(force)
  // Boundary contacts violate the free-space model; do not mislabel them as changed laws.
  const boundary=after.position.some(x=>Math.abs(x)>=LIMIT-RADIUS-1e-8)
  const a=axes.map(k=>(after.velocity[k]-before.velocity[k])/DT)
  const error=residual(model,before.velocity,force,a)
  if(!boundary&&error>tolerance&&mode!=='stale'){
   detections.push({tick:after.tick,residual:error})
   if(!fit())return result(false,'Recalibration rejected',after.tick)
  }
  stable=norm(after.position.map((x,k)=>x-after.goal[k]))<.10&&norm(after.velocity)<.12?stable+1:0
  if(stable>=12)return result(true,'Reached',after.tick)
  before=after
 }
 return result(false,'Step budget exhausted',maxSteps)
}
