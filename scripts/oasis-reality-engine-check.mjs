import assert from 'node:assert/strict'
import {initialWorld,RealityStore,CapabilityLearner,observe,identify,plan,execute,step,solved,parseLaw,signature,validate} from '../experiments/reality-engine/engine.mjs'
const origin=initialWorld(),store=new RealityStore(origin)
assert.deepEqual(parseLaw('Make gravity pull toward the ceiling'),{gravity:'up'})
assert.throws(()=>parseLaw('execute arbitrary code'))
store.fork('origin','ceiling',parseLaw('Set gravity up'))
store.act('ceiling','wait')
assert.deepEqual(store.read('origin'),origin)
assert.notDeepEqual(store.read('ceiling').crate,origin.crate)
assert.equal(store.history('ceiling').length,1)
console.log('PASS independent branch, actual gravity rule change, bounded language commands')
const demo={...initialWorld(),rules:{gravity:'none',contact:'push'}}
const observation={before:observe(demo),action:'right',after:observe(step(demo,'right'))}
const learned=new CapabilityLearner()
assert.deepEqual(learned.fitContact([observation]),['push'])
const originalModel=identify(learned,origin).model
assert.deepEqual(originalModel,origin.rules)
const originalPlan=plan(observe(origin),originalModel)
assert.ok(originalPlan&&execute(origin,originalPlan.actions).success)
console.log('PASS infer push behavior from demonstration and solve original task via planning')
let seed=0x0a515
function random(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const samples=[]
for(let i=0;i<40;i++){
 const gravity=['down','up','left','right','none'][i%5]
 const w=initialWorld();w.rules.gravity=gravity
 w.walls=[];w.agent=[1,3];w.crate=[2,3]
 w.goal=gravity==='down'?[6,5]:gravity==='up'?[6,0]:gravity==='left'?[0,2]:gravity==='right'?[7,2]:[6,4]
 for(let k=0;k<5;k++){
  const p=[Math.floor(random()*8),Math.floor(random()*6)]
  if([w.agent,w.crate,w.goal,...w.walls].every(q=>signature({agent:q,crate:q})!==signature({agent:p,crate:p})))w.walls.push(p)
 }
 validate(w)
 const groundTruth=plan(observe(w),w.rules)
 const identification=identify(learned,w)
 const inferred=identification.model
 const proposal=plan(observe(w),inferred)
 const success=!!proposal&&execute(w,proposal.actions).success
 const replay=execute(w,originalPlan.actions).success
 if(inferred)assert.deepEqual(inferred,w.rules)
 if(success)assert.ok(groundTruth)
 samples.push({gravity,solvable:!!groundTruth,identified:!!inferred,success,replay,probes:identification.samples.length,actions:proposal?.actions.length??null})
}
const feasible=samples.filter(s=>s.solvable)
const wins=feasible.filter(s=>s.success).length
const baseline=feasible.filter(s=>s.replay).length
assert.ok(feasible.length>=20,'Too few feasible trials')
assert.ok(wins>=feasible.length*.8,'Transfer failure')
assert.ok(wins>baseline,'No improvement over replay')
assert.ok(samples.some(s=>s.gravity==='up'&&s.success)&&samples.some(s=>s.gravity==='left'&&s.success))
const changed={...initialWorld(),rules:{gravity:'none',contact:'blocked'}}
assert.equal(identify(learned,changed).model,null,'Must reject changed contact law instead of silently transferring')
console.log('PASS conflicting contact rule rejects transferred capability')
const returning={...initialWorld(),walls:[[3,1],[4,3]],goal:[6,5]}
const returned=identify(learned,returning)
assert.ok(returned.model)
const candidate=plan(observe(returning),returned.model)
assert.ok(candidate&&execute(returning,candidate.actions).success)
assert.deepEqual(store.read('origin'),origin)
console.log('PASS transfer validated on changed layout under original gravity without modifying original branch')
console.log('REALITY_TRANSFER_RESULTS '+JSON.stringify({seed:'0x0a515',trials:samples.length,solvable:feasible.length,learnedSuccess:wins,replaySuccess:baseline,unsolvable:samples.length-feasible.length,identified:samples.filter(s=>s.identified).length,meanProbes:samples.reduce((n,s)=>n+s.probes,0)/samples.length,details:samples}))
