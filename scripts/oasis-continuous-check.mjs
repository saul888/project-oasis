import assert from 'node:assert/strict'
import {makeWorld,ChamberStore,createProbeOracle,calibrate,capability,rollout,advance,DT} from '../experiments/reality-engine/continuous.mjs'
const source=makeWorld(),sourceFit=calibrate(createProbeOracle(source))
assert.ok(sourceFit.accepted)
const prior=capability(sourceFit.model),sourceRun=rollout(source,sourceFit.model)
assert.ok(sourceRun.success)
const store=new ChamberStore(source)
store.fork('origin','ceiling',{gravity:[0,3,0],mass:2})
for(let i=0;i<60;i++)store.act('ceiling',[0,0,0])
assert.deepEqual(store.read('origin'),source)
assert.ok(store.read('ceiling').position[1]>1)
assert.throws(()=>advance(source,[100,0,0]))
console.log('PASS continuous 3D branch independence, altered gravity and bounded controls')
const results=[]
for(const seed of [1729,2027,73519,419431]){
 let rng=seed
 const random=()=>{rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng/4294967296}
 for(let i=0;i<30;i++){
  const gravity=Array.from({length:3},()=>2.5*(2*random()-1))
  const mass=.65+1.6*random(),drag=.05+.85*random()
  const position=Array.from({length:3},()=>3*(2*random()-1)),goal=Array.from({length:3},()=>3*(2*random()-1))
  const changed=i%5===0
  const gains=changed?[8,7,11]:[8,10,6]
  const world=makeWorld({gravity,mass,drag,position,goal,gains})
  const oracle=createProbeOracle(world),transfer=calibrate(oracle,prior)
  assert.equal(transfer.accepted,!changed,'Unexpected compatibility decision')
  const fallback=transfer.accepted?transfer:calibrate(oracle)
  const fresh=calibrate(createProbeOracle(world))
  assert.ok(fallback.accepted&&fresh.accepted)
  const a=rollout(world,fallback.model),b=rollout(world,fresh.model)
  const replay=rollout(world,null,{actions:sourceRun.commands})
  const stale=rollout(world,sourceFit.model)
  assert.ok(a.success&&b.success,'Closed-loop task failed')
  results.push({seed,changed,accepted:transfer.accepted,adaptive:a.success,fresh:b.success,replay:replay.success,stale:stale.success,adaptiveProbes:oracle.count(),freshProbes:fresh.probes,steps:a.steps,contacts:a.contacts,residual:transfer.residual})
 }
}
const compatible=results.filter(r=>!r.changed),changed=results.filter(r=>r.changed)
assert.equal(compatible.length,96)
assert.equal(changed.length,24)
assert.ok(compatible.every(r=>r.adaptiveProbes===4&&r.freshProbes===6))
assert.ok(changed.every(r=>!r.accepted&&r.adaptiveProbes===10))
assert.ok(results.every(r=>r.adaptive&&r.fresh))
assert.ok(results.filter(r=>r.replay).length<results.length)
const summary={trials:results.length,seeds:4,compatible:compatible.length,changed:changed.length,accepted:results.filter(r=>r.accepted).length,rejected:results.filter(r=>!r.accepted).length,adaptiveSuccess:results.filter(r=>r.adaptive).length,freshSuccess:results.filter(r=>r.fresh).length,replaySuccess:results.filter(r=>r.replay).length,staleSuccess:results.filter(r=>r.stale).length,compatibleMeanProbes:4,freshMeanProbes:6,allAdaptiveMeanProbes:results.reduce((n,r)=>n+r.adaptiveProbes,0)/results.length,contacts:results.reduce((n,r)=>n+r.contacts,0)}
console.log('PASS unseen gravity, mass, drag and goal; reject altered actuator ratios and recalibrate')
console.log('CONTINUOUS_RESULTS '+JSON.stringify(summary))
