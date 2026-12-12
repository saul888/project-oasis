// Experiment 007: sensor-only Level 1 recovery. No scene revision, change flag,
// simulator geometry, or ground-truth report is available to the agent.
// This is a controlled pilot, not a general-purpose learning algorithm.
import {createDiscoveryOracle,ExperienceMemory} from './adaptive-task.mjs'
import {detectShapes,selectObjects,discoverPlan,parseInstruction} from './object-discovery.mjs'
import {freshGrip,transferGrip} from './manipulation.mjs'
const distance=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]))

export function createPerceptualTrial(scene,options={}){
 const sim=createDiscoveryOracle(scene,options)
 // Bridge the legacy actuator API inside the simulator boundary. Supplying its
 // current revision disables stale-revision rejection; never expose that value.
 const clean=r=>({ok:r.ok===true})
 const agent=Object.freeze({
  sense(){const {frame,joint,held}=sim.sense();return {frame,joint,held}},
  loadSensor:()=>sim.loadSensor(),
  move:q=>clean(sim.move(q,sim.report().revision)),
  grasp:e=>clean(sim.grasp(e,sim.report().revision)),
  release:()=>clean(sim.release(sim.report().revision))
 })
 return {agent,evaluate:()=>sim.report()}
}

// Conservative deterministic tolerance from the detector's pixel-scale bounds.
// Not a calibrated probability of change. Small movements can be missed.
export function locationChange(reference,observed){
 const displacement=distance(reference.center,observed.center)
 const threshold=reference.uncertainty+observed.uncertainty
 return {changed:displacement>threshold,displacement,threshold}
}

export function runPerceptualTask(agent,instruction,memory=new ExperienceMemory(),{monitor=true,maxReplans=3,onEvent=()=>{}}={}){
 const parsed=parseInstruction(instruction)
 const started=performance.now()
 let actions=0,observations=0,replans=0,plans=0,probes=0,detectedAtAction=null,planningMs=0,perceptionMs=0
 const finish=(success,reason)=>({success,reason,actions,observations,replans,plans,probes,detectedAtAction,planningMs,perceptionMs,elapsedMs:performance.now()-started})
 if(!parsed)return finish(false,'Unsupported instruction')
 const sensor=agent.loadSensor(),prior=memory.get(parsed.shape)
 let fit=prior?transferGrip(sensor,prior):null
 if(!fit?.accepted)fit=freshGrip(sensor)
 probes=sensor.count()
 if(!fit)return finish(false,'No feasible grip')
 memory.learn(parsed.shape,fit.capability)
 const observe=()=>{
  const t=performance.now();observations++
  const s=agent.sense()
  const selected=s.frame?selectObjects(detectShapes(s.frame),instruction):{ok:false,reason:'Camera unavailable'}
  perceptionMs+=performance.now()-t
  return {...s,selected}
 }
 let observed=observe()
 for(let attempt=0;attempt<=maxReplans;attempt++){
  if(!observed.selected.ok)return finish(false,observed.selected.reason)
  const t=performance.now(),plan=discoverPlan(observed.frame,instruction,observed.joint)
  plans++;planningMs+=performance.now()-t
  if(!plan.ok)return finish(false,plan.reason)
  const reference=plan.selected.cargo
  let changed=false
  for(const q of plan.plan.approach.path.slice(1)){
   actions++
   if(!agent.move(q).ok)return finish(false,'Actuator rejected approach')
   if(!monitor)continue
   observed=observe()
   if(!observed.selected.ok)return finish(false,observed.selected.reason)
   const evidence=locationChange(reference,observed.selected.cargo)
   if(evidence.changed){
    changed=true;detectedAtAction??=actions
    onEvent({type:'perceived-change',action:actions,...evidence})
    break
   }
  }
  if(changed){
   if(attempt===maxReplans)return finish(false,'Replan budget exhausted')
   replans++;continue
  }
  actions++
  if(!agent.grasp(fit.effort).ok)return finish(false,'Grasp rejected')
  // Current experiment permits pre-grasp target relocation only.
  // Carry-phase perturbations, occlusion recovery and layout changes are future work.
  for(const q of plan.plan.carry.path.slice(1)){
   actions++
   if(!agent.move(q).ok)return finish(false,'Actuator rejected carry')
  }
  actions++
  const placed=agent.release().ok
  return finish(placed,placed?'Placement actuator accepted':'Release rejected')
 }
 return finish(false,'Replan budget exhausted')
}
