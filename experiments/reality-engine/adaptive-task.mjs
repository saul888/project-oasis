// Experiment 006 integration. No external API, arbitrary commands or hidden target coordinates.
import {HOME,joints,clearPose,clearEdge,gripOracle,freshGrip,transferGrip,makeTask} from './manipulation.mjs'
import {makeDiscoveryScene,captureDepth,discoverPlan,parseInstruction} from './object-discovery.mjs'
const copy=structuredClone
const distance=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]))
const same=(a,b)=>a.every((v,i)=>v===b[i])
const shapes=['sphere','cube','cylinder']
const validCap=c=>c?.version===1&&Number.isFinite(c.effortPerLoad)&&c.effortPerLoad>0&&c.effortPerLoad<10
export class ExperienceMemory{
 constructor(snapshot=null){
  this.data={version:1,capabilities:{},history:[]}
  if(snapshot?.version!==1)return
  for(const shape of shapes)if(validCap(snapshot.capabilities?.[shape]))this.data.capabilities[shape]=copy(snapshot.capabilities[shape])
  if(Array.isArray(snapshot.history))this.data.history=snapshot.history.slice(-100).filter(e=>shapes.includes(e?.shape)&&typeof e.success==='boolean'&&Number.isInteger(e.probes)&&e.probes>=0&&e.probes<=20&&Number.isInteger(e.replans)&&e.replans>=0&&e.replans<=3).map(e=>({shape:e.shape,success:e.success,probes:e.probes,replans:e.replans,reason:String(e.reason||'').slice(0,120)}))
 }
 get(shape){return copy(this.data.capabilities[shape]||null)}
 learn(shape,cap){if(!shapes.includes(shape)||!validCap(cap))throw Error('Invalid learned capability');this.data.capabilities[shape]=copy(cap)}
 record(entry){const next=new ExperienceMemory({...this.data,history:[...this.data.history,entry]});this.data.history=next.data.history}
 snapshot(){return copy(this.data)}
}
function truth(scene,shape){
 const selected=scene.cargo.find(c=>c.shape===shape)
 if(!selected)return null
 return {selected,obstacles:[scene.obstacle,...scene.cargo.filter(c=>c!==selected)].map(o=>({center:o.center,radius:o.radius}))}
}
// World-side sensor. Only pixels, revision, joint encoders and a load-probe interface are exposed.
export function createDiscoveryOracle(scene,{move=false,unavailable=false,instruction=scene.request}={}){
 let world=copy(scene),q=HOME.slice(),held=false,steps=0,changed=false,placed=false,frames=0
 const request=parseInstruction(instruction)
 const target=()=>truth(world,request?.shape)
 function moveTarget(){
  const current=target()?.selected
  if(!current)return false
  // Change the target location after execution starts. The simulator does not ask the planner.
  for(let a=0;a<12;a++)for(let b=4;b<7;b++)for(let c=4;c<7;c++){
   const next=[a,b,c],center=joints(next)[2]
   if(distance(current.center,center)<.65||!clearPose(next,target().obstacles,current.radius))continue
   const others=[world.goal,world.obstacle,...world.cargo.filter(o=>o!==current)]
   if(others.some(o=>Math.hypot(center[0]-o.center[0],center[2]-o.center[2])<=current.radius+o.radius+.16))continue
   current.q=next;current.center=center;world.revision++;return true
  }
  return false
 }
 return {
  sense(){frames++;return {frame:unavailable?null:captureDepth(world),revision:world.revision,joint:q.slice(),held}},
  loadSensor(){return gripOracle(world)},
  move(next,expectedRevision){
   // Validate the actual geometry, even if the inferred plan was wrong.
   if(expectedRevision!==world.revision)return {ok:false,reason:'scene changed',stale:true}
   const t=target()
   if(!t||!clearEdge(q,next,t.obstacles,held?t.selected.radius:0))return {ok:false,reason:'collision interlock'}
   q=next.slice();steps++
   if(held){t.selected.center=joints(q)[2];t.selected.q=q.slice()}
   if(move&&!changed&&!held){changed=true;moveTarget()}
   return {ok:true,revision:world.revision}
  },
  grasp(effort,expectedRevision){
   if(expectedRevision!==world.revision)return {ok:false,stale:true,reason:'scene changed'}
   const t=target()
   if(!t||distance(joints(q)[2],t.selected.center)>.08||!gripOracle(world).probe(effort))return {ok:false,reason:'grasp validation failed'}
   held=true;return {ok:true}
  },
  release(expectedRevision){
   if(expectedRevision!==world.revision)return {ok:false,stale:true,reason:'scene changed'}
   if(!held||distance(joints(q)[2],world.goal.center)>.08)return {ok:false,reason:'placement validation failed'}
   held=false;placed=true;return {ok:true}
  },
  report(){return {steps,frames,revision:world.revision,changed:world.revision!==scene.revision,placed}},
  // Display only, never passed into the planner.
  display(){return copy(world)}
 }
}
export function runAdaptiveTask(oracle,instruction,memory,{maxReplans=3,onEvent=()=>{}}={}){
 const parsed=parseInstruction(instruction)
 if(!parsed)return {success:false,reason:'Unsupported instruction',probes:0,replans:0}
 const shape=parsed.shape
 let replans=0,probes=0
 const finish=(success,reason)=>{
  const result={shape,success,reason,probes,replans,...oracle.report()}
  memory.record(result);return result
 }
 let sensor=oracle.loadSensor(),prior=memory.get(shape),fit=prior?transferGrip(sensor,prior):null
 if(!fit?.accepted)fit=freshGrip(sensor)
 probes=sensor.count()
 if(!fit)return finish(false,'No feasible grip')
 memory.learn(shape,fit.capability)
 for(let attempt=0;attempt<=maxReplans;attempt++){
  const observed=oracle.sense()
  if(!observed.frame)return finish(false,'Camera unavailable')
  const plan=discoverPlan(observed.frame,instruction,observed.joint)
  if(!plan.ok)return finish(false,plan.reason)
  onEvent({type:'plan',attempt,revision:observed.revision,shape})
  let stale=false
  for(const q of plan.plan.approach.path.slice(1)){
   const r=oracle.move(q,observed.revision)
   if(!r.ok&&!r.stale)return finish(false,r.reason)
   if(r.stale||r.revision!==observed.revision){stale=true;break}
  }
  if(stale){if(attempt===maxReplans)return finish(false,'Replan budget exhausted');replans++;onEvent({type:'replan',reason:'Object moved'});continue}
  const grabbed=oracle.grasp(fit.effort,observed.revision)
  if(grabbed.stale){if(attempt===maxReplans)return finish(false,'Replan budget exhausted');replans++;continue}
  if(!grabbed.ok)return finish(false,grabbed.reason)
  // Movement is supported before grasp; stop if a carrying scene becomes stale.
  for(const q of plan.plan.carry.path.slice(1)){
   const r=oracle.move(q,observed.revision)
   if(!r.ok||r.revision!==observed.revision)return finish(false,r.reason||'Carrying scene changed')
  }
  const release=oracle.release(observed.revision)
  return finish(release.ok,release.ok?'Validated placement':release.reason)
 }
 return finish(false,'Replan budget exhausted')
}
