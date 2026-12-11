// Experiment 005. Active selection among six calibrated synthetic cameras.
// This chamber contains exactly one visible-class obstacle; unknown scene inventory is unsupported.
import {HOME} from './manipulation.mjs'
import {captureTask,detect,planFromReconstruction,SENSOR_SPAN,SENSOR_SIZE} from './perception.mjs'
const axes={xz:[0,2],xy:[0,1],zy:[2,1]}
const primary=Object.keys(axes),roles=['cargo','goal','obstacle']
const unit=SENSOR_SPAN/SENSOR_SIZE
const base=name=>name.replace(/-reverse$/,'')
const clean=o=>!o.clipped&&o.quality>=.62&&o.aspect>=.75&&o.aspect<=1.33
// Simulator boundary: only requested RGB frames cross it, never true geometry.
export function createCameraOracle(task,seed=17,unavailable=[]){
 const used=new Set()
 return {capture(name){
  if(![...primary,...primary.map(n=>n+'-reverse')].includes(name)||used.has(name)||used.size>=6)throw Error('Invalid camera request')
  used.add(name)
  return unavailable.includes(name)?null:captureTask(task,seed+used.size,[name])[0]
 },count:()=>used.size}
}
function assess(observations){
 const objects={},needs=new Set()
 for(const role of roles){
  const coords=[[],[],[]],radii=[]
  for(const name of primary){
   const views=[name,name+'-reverse'].filter(n=>observations.has(n))
   const valid=[]
   for(const n of views){
    const groups=observations.get(n)?.[role]||[]
    if(groups.length>1)return {ok:false,terminal:true,reason:'Ambiguous '+role+' in '+n}
    if(groups.length===1&&clean(groups[0]))valid.push(groups[0])
   }
   if(!valid.length){
    if(!observations.has(name+'-reverse'))needs.add(name+'-reverse')
    else return {ok:false,terminal:true,reason:'No complete '+role+' silhouette on '+name}
    continue
   }
   for(const o of valid){
    axes[name].forEach((axis,k)=>coords[axis].push(o.uv[k]+(axis===1?3.5:0)))
    radii.push(o.radius)
   }
  }
  if(coords.some(a=>a.length<2))continue
  if(coords.some(a=>Math.max(...a)-Math.min(...a)>unit*2.5)||Math.max(...radii)-Math.min(...radii)>unit*2.5){
   // Reobserve rather than silently discard contradictory complete detections.
   const remaining=primary.map(n=>n+'-reverse').filter(n=>!observations.has(n))
   if(!remaining.length)return {ok:false,terminal:true,reason:'Contradictory '+role+' observations'}
   remaining.forEach(n=>needs.add(n));continue
  }
  objects[role]={position:coords.map(a=>a.reduce((s,v)=>s+v,0)/a.length),radius:Math.max(...radii)+unit,uncertainty:2*unit}
 }
 if(needs.size)return {ok:false,needs:[...needs]}
 if(roles.some(r=>!objects[r]))return {ok:false,terminal:true,reason:'Incomplete scene inventory'}
 return {ok:true,objects}
}
export function activePlan(oracle,{budget=6,start=HOME,onFrame=()=>{}}={}){
 if(!Number.isInteger(budget)||budget<3||budget>6)throw Error('Invalid view budget')
 const observations=new Map(),trace=[]
 function acquire(name,reason){
  const f=oracle.capture(name)
  observations.set(name,f?detect(f):null)
  trace.push({view:name,reason,available:!!f})
  onFrame(f,name)
 }
 for(const name of primary)acquire(name,'initial scan')
 while(true){
  const state=assess(observations)
  if(state.ok)return {...planFromReconstruction(state,start),trace}
  if(state.terminal)return {ok:false,reason:state.reason,trace}
  if(trace.length>=budget)return {ok:false,reason:'View budget exhausted',trace}
  acquire(state.needs[0],'Resolve incomplete or inconsistent silhouette')
 }
}
