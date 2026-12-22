import assert from 'node:assert/strict'
import fs from 'node:fs'
import {makeDiscoveryScene} from '../experiments/reality-engine/object-discovery.mjs'
import {ExperienceMemory} from '../experiments/reality-engine/adaptive-task.mjs'
import {createPerceptualTrial,runPerceptualTask,locationChange} from '../experiments/reality-engine/perceptual-adaptation.mjs'
const rows=[]
const seeds=[81013,92657,118021,152111]
assert.equal(locationChange({center:[0,0,0],uncertainty:.0625},{center:[.1,0,0],uncertainty:.0625}).changed,false)
assert.equal(locationChange({center:[0,0,0],uncertainty:.0625},{center:[.2,0,0],uncertainty:.0625}).changed,true)
for(const seed of seeds)for(let index=1;index<=10;index++){
 const scene=makeDiscoveryScene(seed,index)
 if(!scene){rows.push({seed,index,generated:false});continue}
 for(const move of [false,true])for(const monitor of [false,true]){
  const trial=createPerceptualTrial(scene,{move})
  assert.deepEqual(Object.keys(trial.agent).sort(),['grasp','loadSensor','move','release','sense'])
  const events=[]
  // Separate fresh memory for each arm of every paired trial.
  const result=runPerceptualTask(trial.agent,scene.request,new ExperienceMemory(),{monitor,onEvent:e=>events.push(e)})
  const truth=trial.evaluate()
  assert.equal(result.success,truth.placed)
  assert.equal(result.observations,truth.frames)
  assert.ok(!events.some(e=>'revision' in e||'groundTruth' in e))
  rows.push({seed,index,generated:true,move,monitor,...result,truth,events})
 }
}
const summarize=(move,monitor)=>{
 const r=rows.filter(x=>x.generated&&x.move===move&&x.monitor===monitor)
 const changed=r.filter(x=>x.truth.changed),detected=r.filter(x=>x.detectedAtAction!==null)
 const mean=k=>r.length?r.reduce((n,x)=>n+x[k],0)/r.length:null
 return {trials:r.length,completed:r.filter(x=>x.success).length,actualChanges:changed.length,detected:detected.length,truePositive:detected.filter(x=>x.truth.changed).length,falsePositive:detected.filter(x=>!x.truth.changed).length,changedCompleted:changed.filter(x=>x.success).length,meanActions:mean('actions'),meanObservations:mean('observations'),meanReplans:mean('replans'),meanPlanningMs:mean('planningMs'),meanPerceptionMs:mean('perceptionMs'),meanElapsedMs:mean('elapsedMs'),failures:r.filter(x=>!x.success).reduce((a,x)=>(a[x.reason]=(a[x.reason]||0)+1,a),{})}
}
const summary={requestedScenes:40,generatedScenes:new Set(rows.filter(x=>x.generated).map(x=>x.seed+':'+x.index)).size,staticNoMonitor:summarize(false,false),staticMonitor:summarize(false,true),movingNoMonitor:summarize(true,false),movingMonitor:summarize(true,true)}
const example=makeDiscoveryScene(seeds[0],1)||makeDiscoveryScene(seeds[0],2)
assert.ok(example)
const probe=createPerceptualTrial(example)
assert.deepEqual(Object.keys(probe.agent.sense()).sort(),['frame','held','joint'])
const outage=createPerceptualTrial(example,{unavailable:true})
assert.equal(runPerceptualTask(outage.agent,example.request).success,false)
assert.equal(outage.evaluate().steps,0)
console.log('PERCEPTUAL_ADAPTATION_RESULTS '+JSON.stringify(summary))
if(process.env.OASIS_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_RESULTS_PATH,JSON.stringify({seeds,summary,rows},null,2))
assert.ok(summary.generatedScenes>=30)
assert.equal(summary.staticMonitor.falsePositive,0)
assert.ok(summary.movingMonitor.truePositive>0)
assert.ok(summary.movingMonitor.changedCompleted>0)
console.log('PASS sensor-only interface, independently verified placement, bounded detection and missing-camera refusal')
