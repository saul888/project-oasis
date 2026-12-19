import assert from 'node:assert/strict'
import fs from 'node:fs'
import {makeDiscoveryScene} from '../experiments/reality-engine/object-discovery.mjs'
import {conditions,makeSchedule,createDisturbanceTrial} from '../experiments/reality-engine/disturbance-trial.mjs'
import {runSelectiveTrial} from '../experiments/reality-engine/selective-repair.mjs'
const seeds=[210019,310019],indices=Array.from({length:6},(_,i)=>i+1),modes=['full','selective','open-loop','always']
const rows=[]
for(const seed of seeds)for(const index of indices){
 const scene=makeDiscoveryScene(seed,index)
 if(!scene){rows.push({seed,index,generated:false});continue}
 for(const condition of conditions){
  const schedule=makeSchedule(seed,index,condition)
  assert.deepEqual(schedule,makeSchedule(seed,index,condition))
  // Counterbalance execution order for paired wall-clock comparisons.
  const order=(seed+index)%2?modes:[...modes].reverse()
  for(const mode of order){
   const trial=createDisturbanceTrial(scene,{schedule,noise:['noise','mixed'].includes(condition)?.001:0,noiseSeed:seed+index})
   assert.deepEqual(Object.keys(trial.agent).sort(),['grasp','loadSensor','move','release','sense'])
   const result=runSelectiveTrial(trial.agent,scene.request,{mode}),truth=trial.evaluate()
   assert.equal(result.success,truth.placed)
   assert.equal(result.observations,truth.frames)
   assert.equal(result.actions,truth.actions)
   assert.ok(result.actions<=80&&result.observations<=100)
   assert.ok(truth.events.every(e=>schedule.some(s=>s.step===e.step&&s.type===e.type)))
   rows.push({seed,index,condition,mode,generated:true,schedule,...result,truth})
  }
 }
}
const metrics=['actions','observations','probes','repairs','searches','expanded','ikCalls','pathChecks','reusedPaths','reusedIK','missingFrames','planningMs','perceptionMs','elapsedMs']
const summary={}
for(const condition of conditions){
 summary[condition]={}
 for(const mode of modes){
  const r=rows.filter(x=>x.generated&&x.condition===condition&&x.mode===mode)
  const actual=r.filter(x=>x.truth.events.some(e=>e.applied&&['target','goal','obstacle'].includes(e.type)))
  const mean=k=>r.length?r.reduce((s,x)=>s+x[k],0)/r.length:null
  summary[condition][mode]={trials:r.length,completed:r.filter(x=>x.success).length,actualChanges:actual.length,changedCompleted:actual.filter(x=>x.success).length,interlocks:r.reduce((s,x)=>s+x.truth.collisionInterlocks,0),missing:r.reduce((s,x)=>s+x.missingFrames,0),...Object.fromEntries(metrics.map(k=>[k,mean(k)])),failures:r.filter(x=>!x.success).reduce((a,x)=>(a[x.reason]=(a[x.reason]||0)+1,a),{})}
 }
}
const generated=rows.filter(x=>x.generated), totals={}
for(const mode of modes){
 const r=generated.filter(x=>x.mode===mode)
 totals[mode]={trials:r.length,completed:r.filter(x=>x.success).length,searches:r.reduce((n,x)=>n+x.searches,0),expanded:r.reduce((n,x)=>n+x.expanded,0),ikCalls:r.reduce((n,x)=>n+x.ikCalls,0),reusedPaths:r.reduce((n,x)=>n+x.reusedPaths,0),planningMs:r.reduce((n,x)=>n+x.planningMs,0),elapsedMs:r.reduce((n,x)=>n+x.elapsedMs,0)}
}
console.log('SELECTIVE_REPAIR_TOTALS '+JSON.stringify(totals))
console.log('SELECTIVE_REPAIR_CONDITIONS '+JSON.stringify(Object.fromEntries(conditions.map(c=>[c,Object.fromEntries(modes.map(m=>{const x=summary[c][m];return [m,{completed:x.completed,trials:x.trials,actualChanges:x.actualChanges,changedCompleted:x.changedCompleted,searches:x.searches,missing:x.missing,interlocks:x.interlocks}]}))]))))
if(process.env.OASIS_SELECTIVE_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_SELECTIVE_RESULTS_PATH,JSON.stringify({protocol:{seeds,indices,conditions,modes,requestedScenes:seeds.length*indices.length},totals,summary,rows},null,2))
assert.ok(totals.full.trials>=90)
assert.ok(totals.selective.completed>0)
assert.ok(totals.selective.reusedPaths>0,'No actual path reuse tested')
assert.ok(summary.occlusion.selective.missing>0,'Occlusion did not exercise missing evidence')
assert.ok(summary.target.full.actualChanges>0&&summary.goal.full.actualChanges>0&&summary.obstacle.full.actualChanges>0)
console.log('PASS randomized paired repair pilot (not a superiority gate)')
