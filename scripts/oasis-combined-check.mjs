import assert from 'node:assert/strict'
import fs from 'node:fs'
import {makeDiscoveryScene} from '../experiments/reality-engine/object-discovery.mjs'
import {createDisturbanceTrial,makeSchedule,seededRandom} from '../experiments/reality-engine/disturbance-trial.mjs'
import {runSelectiveTrial} from '../experiments/reality-engine/selective-repair.mjs'
import {aStarSearch} from '../experiments/reality-engine/heuristic-search.mjs'
const seeds=[230021,330021,430021],conditions=['static','approach-gravity','carry-goal','carry-obstacle','carry-contact','combined'],modes=[['full','full','fresh'],['selective','selective','transfer'],['spatial-only','selective','fresh']]
const rows=[]
for(const seed of seeds)for(let index=1;index<=4;index++){
 const scene=makeDiscoveryScene(seed,index)
 if(!scene){rows.push({seed,index,generated:false});continue}
 const rng=seededRandom(seed+index)
 for(const condition of conditions){
  const gravity={gravity:[0,2.4,0],mass:1.1,coefficient:scene.coefficient}
  const contact={gravity:[0,-2.8,0],mass:1.3,coefficient:scene.coefficient===12?7:12}
  const schedule=condition==='combined'?[...makeSchedule(seed,index,'target'),{type:'dynamics',step:2,rules:gravity}]:condition==='approach-gravity'?[{type:'dynamics',step:2,rules:gravity}]:[]
  const carrySchedule=[]
  if(condition==='carry-goal'||condition==='combined')carrySchedule.push({type:'goal',step:1,seed:Math.floor(rng()*4294967296)})
  if(condition==='carry-obstacle')carrySchedule.push({type:'obstacle',step:1,seed:Math.floor(rng()*4294967296)})
  if(condition==='carry-contact'||condition==='combined')carrySchedule.push({type:'dynamics',step:1,rules:contact})
  for(const [label,mode,gripStrategy] of modes){
   const trial=createDisturbanceTrial(scene,{schedule,carrySchedule,monitorGrip:true})
   const r=runSelectiveTrial(trial.agent,scene.request,{mode,gripStrategy,monitorCarry:true,pathSearch:aStarSearch}),truth=trial.evaluate()
   assert.equal(r.success,truth.placed);assert.equal(r.actions,truth.actions);assert.equal(r.observations,truth.frames)
   rows.push({seed,index,condition,label,generated:true,...r,truth})
  }
 }
}
const summary=Object.fromEntries(modes.map(([label])=>{
 const r=rows.filter(x=>x.label===label),sum=k=>r.reduce((n,x)=>n+(x[k]??0),0)
 return [label,{trials:r.length,completed:r.filter(x=>x.success).length,probes:sum('probes'),gripUpdates:sum('gripUpdates'),carryRepairs:sum('carryRepairs'),searches:sum('searches'),actions:sum('actions'),observations:sum('observations'),actualCarryEvents:r.reduce((n,x)=>n+x.truth.events.filter(e=>e.phase==='carry'&&e.applied).length,0),gripInterlocks:r.reduce((n,x)=>n+x.truth.gripInterlocks,0),failures:r.filter(x=>!x.success).reduce((n,x)=>(n[x.reason]=(n[x.reason]??0)+1,n),{})}]
}))
console.log('COMBINED_RESULTS '+JSON.stringify(summary))
if(process.env.OASIS_COMBINED_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_COMBINED_RESULTS_PATH,JSON.stringify({seeds,conditions,summary,rows},null,2))
assert.ok(summary.selective.trials>0&&summary.selective.completed>0&&summary.selective.actualCarryEvents>0&&summary.selective.gripUpdates>0)
console.log('PASS combined spatial/contact adaptation protocol (no superiority assertion)')
