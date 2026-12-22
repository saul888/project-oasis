import assert from 'node:assert/strict'
import fs from 'node:fs'
import {makeWorld,createProbeOracle,calibrate} from '../experiments/reality-engine/continuous.mjs'
import {createChangingWorldTrial,runChangingWorld,fitDynamics} from '../experiments/reality-engine/changing-world.mjs'
import {seededRandom} from '../experiments/reality-engine/disturbance-trial.mjs'
const source=makeWorld(),sourceProbe=createProbeOracle(source),sourceFit=calibrate(sourceProbe)
assert.ok(sourceFit.accepted)
const seeds=[610019,710019,810019],conditions=['static','gravity','drag','mass','gain','mixed','repeated'],modes=['full','selective','stale'],rows=[]
for(const seed of seeds)for(let index=0;index<8;index++)for(const condition of conditions){
 const r=seededRandom(seed+Math.imul(index,2654435761))
 const world=makeWorld({position:[-2-r(),-.5+r(),1],goal:[2+r(),.5+r(),-1]})
 const tick=25+Math.floor(r()*45)
 const gravity=[r()-.5,2+r(),r()-.5]
 const rules={gravity,drag:.7+r()*.5,mass:1.4+r(),gains:[7+r(),5+r(),10+r()]}
 const changes=condition==='static'?[]:condition==='repeated'?[{tick,rules:{gravity}},{tick:tick+45,rules:{mass:rules.mass,drag:rules.drag}}]:[{tick,rules:condition==='mixed'?rules:{[condition==='gain'?'gains':condition]:rules[condition==='gain'?'gains':condition]}}]
 for(const mode of modes){
  const trial=createChangingWorldTrial(world,changes)
  assert.deepEqual(Object.keys(trial.agent).sort(),['observe','probe','step'])
  const result=runChangingWorld(trial.agent,sourceFit.model,{mode}),truth=trial.evaluate()
  assert.equal(result.success,truth.success);assert.equal(result.probes,truth.probes);assert.equal(result.steps,truth.steps)
  rows.push({seed,index,condition,mode,...result,truth})
 }
}
const summary=Object.fromEntries(modes.map(mode=>{
 const r=rows.filter(x=>x.mode===mode)
 return [mode,{trials:r.length,completed:r.filter(x=>x.success).length,probes:r.reduce((n,x)=>n+x.probes,0),steps:r.reduce((n,x)=>n+x.steps,0),actualChanges:r.reduce((n,x)=>n+x.truth.events.length,0),detections:r.reduce((n,x)=>n+x.detections.length,0),contacts:r.reduce((n,x)=>n+x.truth.contacts,0),retained:r.reduce((n,x)=>n+x.retained,0)}]
}))
console.log('CHANGING_WORLD_RESULTS '+JSON.stringify({sourceProbes:sourceProbe.count(),summary}))
if(process.env.OASIS_WORLD_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_WORLD_RESULTS_PATH,JSON.stringify({seeds,conditions,sourceProbes:sourceProbe.count(),summary,rows},null,2))
assert.ok(summary.selective.actualChanges>0&&summary.selective.detections>0&&summary.selective.completed>0)
assert.ok(summary.selective.retained>0)
console.log('PASS changing-world protocol (no superiority assertion)')
