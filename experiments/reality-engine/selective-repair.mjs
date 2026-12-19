// Experiment 009: paired full-replan and dependency-based selective repair.
import {BeliefLedger} from './belief-ledger.mjs'
import {detectShapes,selectObjects,parseInstruction} from './object-discovery.mjs'
import {inverseTarget} from './perception.mjs'
import {joints,search,validPath,clearEdge,freshGrip,transferGrip} from './manipulation.mjs'
import {ExperienceMemory} from './adaptive-task.mjs'
const same=(a,b)=>a?.join(',')===b?.join(',')
const dist=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]))
const validTarget=(q,o)=>!!q&&dist(joints(q)[2],o.center)<=.08
const suffix=(path,start,end)=>{if(!path||!same(path.at(-1),end))return null;const i=path.findIndex(q=>same(q,start));return i<0?null:path.slice(i)}
const mapConsistent=(a,b)=>a.length===b.length&&a.every(o=>b.some(p=>dist(o.center,p.center)<=.04&&Math.abs(o.radius-p.radius)<=.001))&&b.every(o=>a.some(p=>dist(o.center,p.center)<=.04&&Math.abs(o.radius-p.radius)<=.001))
export function createTaskLedger(){
 const b=new BeliefLedger()
 for(const id of ['target','goal','geometry','radius','grip'])b.define(id)
 b.define('pick',['target','geometry','radius'])
 b.define('place',['goal','geometry','radius'])
 b.define('approach',['pick','geometry'])
 b.define('carry',['pick','place','geometry','radius'])
 return b
}
export function runSelectiveTrial(agent,instruction,{mode='selective',memory=new ExperienceMemory(),maxActions=80,maxObservations=100,maxRepairs=12,pathSearch=search,sensing='every',positionBound=0,monitorCarry=false,gripStrategy=mode==='selective'?'transfer':'fresh'}={}){
 if(!['selective','full','always','open-loop'].includes(mode))throw Error('Invalid policy')
 if(!['every','fixed3','risk'].includes(sensing)||!Number.isFinite(positionBound)||positionBound<0||typeof pathSearch!=='function')throw Error('Invalid experimental options')
 const start=performance.now(),b=createTaskLedger(),metrics={actions:0,observations:0,probes:0,repairs:0,searches:0,expanded:0,ikCalls:0,pathChecks:0,reusedPaths:0,reusedIK:0,changes:0,missingFrames:0,planningMs:0,perceptionMs:0}
 const trace=[]
 if(monitorCarry){metrics.gripUpdates=0;metrics.carryRepairs=0;metrics.carryObservations=0}
 const finish=(success,reason)=>({success,reason,...metrics,elapsedMs:performance.now()-start,trace})
 const request=parseInstruction(instruction)
 if(!request)return finish(false,'Unsupported instruction')
 const sensor=agent.loadSensor(),prior=memory.get(request.shape)
 let fit=prior?transferGrip(sensor,prior):null
 if(!fit?.accepted)fit=freshGrip(sensor)
 let gripDemand=sensor.demand
 metrics.probes=sensor.count()
 if(!fit)return finish(false,'No feasible grip')
 memory.learn(request.shape,fit.capability);b.commit('grip',fit.capability)
 function refreshGrip(held){
  const next=agent.loadSensor(),accepted=next.probe(fit.effort),changed=Math.abs(next.demand-gripDemand)>1e-8
  if(accepted&&!changed){metrics.probes+=next.count();return true}
  let replacement=gripStrategy==='transfer'?transferGrip(next,fit.capability):null
  if(!replacement?.accepted)replacement=freshGrip(next)
  metrics.probes+=next.count()
  if(!replacement)return false
  fit=replacement;gripDemand=next.demand;memory.learn(request.shape,fit.capability);b.commit('grip',fit.capability);metrics.gripUpdates++
  if(held){if(metrics.actions>=maxActions)return false;metrics.actions++;return agent.adjustGrip(fit.effort).ok}
  return true
 }
 const roots=['target','goal','geometry','radius']
 function observe(){
  // Missing/ambiguous inventory invalidates spatial evidence, not grip. Bounded active retries.
  for(let i=0;i<3&&metrics.observations<maxObservations;i++){
   const t=performance.now(),s=agent.sense();metrics.observations++
   const selected=s.frame?selectObjects(detectShapes(s.frame),instruction):{ok:false}
   metrics.perceptionMs+=performance.now()-t
   if(!selected.ok){metrics.missingFrames++;for(const id of roots)b.unknown(id);continue}
   let changed=false,dirty=false
   for(const [id,o] of [['target',selected.cargo],['goal',selected.goal]]){
    const e=b.observePosition(id,{...o,uncertainty:Math.max(o.uncertainty,positionBound)})
    if(e.state==='changed'){changed=true;trace.push({kind:'change',id,action:metrics.actions,affected:e.affected})}
    if(e.state!=='consistent')dirty=true
   }
   for(const [id,value,eq] of [['geometry',selected.obstacles,mapConsistent],['radius',selected.cargo.radius+selected.cargo.uncertainty,(a,c)=>Math.abs(a-c)<.001]]){
    const old=b.get(id)
    if(old.status!=='valid'||!eq(old.value,value)){
     if(old.status==='valid'){changed=true;trace.push({kind:'change',id,action:metrics.actions})}
     b.commit(id,value);dirty=true
    }
   }
   if(changed)metrics.changes++
   return {joint:s.joint,selected,dirty}
  }
  return null
 }
 const check=(path,obs,r)=>{metrics.pathChecks++;return validPath(path,obs,r)}
 const value=id=>b.get(id).value
 function plan(s,force){
  const t=performance.now()
  try{
   const {cargo,goal,obstacles}=s.selected,r=cargo.radius+cargo.uncertainty
   const pickOld=value('pick'),placeOld=value('place'),approachOld=value('approach'),carryOld=value('carry')
   const ik=(old,o)=>{
    // Revalidate reused pose against fresh observed geometry, even if dependency state was valid.
    if(!force&&validTarget(old,o)&&check([old],obstacles,r)){metrics.reusedIK++;return old}
    metrics.ikCalls++;return inverseTarget(o.center,obstacles,r)?.q??null
   }
   const pick=ik(pickOld,cargo),place=ik(placeOld,goal)
   if(!pick||!place)return null
   b.commit('pick',pick);b.commit('place',place)
   const path=(old,from,to,radius)=>{
    const candidate=force?null:suffix(old,from,to)
    if(candidate&&check(candidate,obstacles,radius)){metrics.reusedPaths++;return candidate}
    metrics.searches++;const found=pathSearch(from,to,obstacles,radius)
    if(!found)return null
    metrics.expanded+=found.expanded;return found.path
   }
   const approach=path(approachOld,s.joint,pick,0),carry=path(carryOld,pick,place,r)
   if(!approach||!carry)return null
   b.commit('approach',approach);b.commit('carry',carry)
   return {pick,place,approach,carry}
  }finally{metrics.planningMs+=performance.now()-t}
 }
 let s=observe()
 if(!s)return finish(false,'Observation unavailable')
 let p=plan(s,true)
 if(!p)return finish(false,'Initial plan unavailable')
 let cursor=0,sinceObservation=0
 while(metrics.actions<maxActions){
  if(cursor===p.approach.length-1)break
  metrics.actions++
  const moved=agent.move(p.approach[++cursor]).ok
  if(!moved){
   if(sensing==='every'||mode==='open-loop')return finish(false,'Approach interlock')
   // Boolean actuator rejection is permitted feedback; do not continue on a stale plan.
   if(++metrics.repairs>maxRepairs)return finish(false,'Repair budget exhausted')
   s=observe();if(!s)return finish(false,'Observation unavailable')
   p=plan(s,mode!=='selective');cursor=0;sinceObservation=0
   if(!p)return finish(false,'Repair plan unavailable')
   continue
  }
  if(mode==='open-loop')continue
  sinceObservation++
  const atGrasp=cursor===p.approach.length-1
  const nearObstacle=sensing==='risk'&&!atGrasp&&!clearEdge(p.approach[cursor],p.approach[cursor+1],s.selected.obstacles.map(o=>({...o,radius:o.radius+.18})),0)
  if(sensing!=='every'&&!atGrasp&&!nearObstacle&&sinceObservation<3)continue
  sinceObservation=0;s=observe()
  if(!s)return finish(false,'Observation unavailable')
  const {cargo,goal,obstacles}=s.selected,r=cargo.radius+cargo.uncertainty
  // Both compared policies share fresh safety checks, same sensor cadence and repair trigger.
  const need=s.dirty||!validTarget(p.pick,cargo)||!validTarget(p.place,goal)||!check(p.approach.slice(cursor),obstacles,0)||!check(p.carry,obstacles,r)
  if(need||mode==='always'){
   if(++metrics.repairs>maxRepairs)return finish(false,'Repair budget exhausted')
   p=plan(s,mode!=='selective');cursor=0;sinceObservation=0
   if(!p)return finish(false,'Repair plan unavailable')
  }
 }
 if(cursor!==p.approach.length-1||metrics.actions>=maxActions)return finish(false,'Action budget exhausted')
 if(monitorCarry&&!refreshGrip(false))return finish(false,'Grip refresh failed')
 metrics.actions++
 if(!agent.grasp(fit.effort).ok)return finish(false,'Grasp rejected')
 if(monitorCarry){
  const radius=s.selected.cargo.radius+s.selected.cargo.uncertainty
  let path=p.carry,place=p.place,lastGoal=s.selected.goal,lastMap=s.selected.obstacles,cursor=0
  while(metrics.actions<maxActions){
   let current=null
   for(let attempt=0;attempt<3&&metrics.observations<maxObservations;attempt++){
    const t=performance.now(),obs=agent.sense();metrics.observations++;metrics.carryObservations++
    const seen=obs.frame?detectShapes(obs.frame,{expectedCount:4}):{ok:false}
    metrics.perceptionMs+=performance.now()-t
    const goals=seen.ok?seen.objects.filter(o=>o.shape==='ring'):[]
    if(goals.length!==1){metrics.missingFrames++;b.unknown('goal');b.unknown('geometry');continue}
    const goal=goals[0],obstacles=seen.objects.filter(o=>o!==goal).map(o=>({center:o.center,radius:o.radius+o.uncertainty}))
    current={joint:obs.joint,goal,obstacles};break
   }
   if(!current)return finish(false,'Carry observation unavailable')
   const {joint,goal,obstacles}=current
   const ev=b.observePosition('goal',{...goal,uncertainty:Math.max(goal.uncertainty,positionBound)})
   const mapChanged=b.get('geometry').status!=='valid'||!mapConsistent(lastMap,obstacles)
   if(mapChanged)b.commit('geometry',obstacles)
   const changed=ev.state!=='consistent'||mapChanged||dist(lastGoal.center,goal.center)>.125
   const valid=validTarget(place,goal)&&check(path.slice(cursor),obstacles,radius)
   if(changed||!valid){
    if(++metrics.repairs>maxRepairs)return finish(false,'Carry repair budget exhausted')
    metrics.carryRepairs++;const t=performance.now()
    try{
     const force=mode!=='selective'
     if(force||!validTarget(place,goal)||!check([place],obstacles,radius)){
      metrics.ikCalls++;place=inverseTarget(goal.center,obstacles,radius)?.q
     }else metrics.reusedIK++
     if(!place)return finish(false,'Carry target unreachable')
     const keep=!force&&same(path.at(-1),place)&&check(path.slice(cursor),obstacles,radius)
     if(keep){path=path.slice(cursor);metrics.reusedPaths++}
     else{metrics.searches++;const result=pathSearch(joint,place,obstacles,radius);if(!result)return finish(false,'Carry path unavailable');metrics.expanded+=result.expanded;path=result.path}
     cursor=0;lastGoal=goal;lastMap=obstacles
    }finally{metrics.planningMs+=performance.now()-t}
   }
   if(!refreshGrip(true))return finish(false,'Carry grip refresh failed')
   if(metrics.actions>=maxActions)return finish(false,'Action budget exhausted')
   if(cursor===path.length-1){metrics.actions++;const ok=agent.release().ok;return finish(ok,ok?'Placed':'Release rejected')}
   metrics.actions++;if(!agent.move(path[++cursor]).ok)return finish(false,'Carry interlock')
  }
  return finish(false,'Action budget exhausted')
 }
 // Legacy pre-grasp-only policy remains unchanged.
 for(const q of p.carry.slice(1)){
  if(metrics.actions>=maxActions)return finish(false,'Action budget exhausted')
  metrics.actions++
  if(!agent.move(q).ok)return finish(false,'Carry interlock')
 }
 if(metrics.actions>=maxActions)return finish(false,'Action budget exhausted')
 metrics.actions++
 const ok=agent.release().ok
 return finish(ok,ok?'Placed':'Release rejected')
}
