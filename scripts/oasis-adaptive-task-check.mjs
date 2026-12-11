import assert from 'node:assert/strict'
import {makeDiscoveryScene,captureDepth,detectShapes,parseInstruction,discoverPlan} from '../experiments/reality-engine/object-discovery.mjs'
import {ExperienceMemory,createDiscoveryOracle,runAdaptiveTask} from '../experiments/reality-engine/adaptive-task.mjs'
const rows=[],memory=new ExperienceMemory()
for(const seed of [1729,2027,73519,419431])for(let i=1;i<=20;i++){
 const scene=makeDiscoveryScene(seed,i)
 if(!scene){rows.push({generated:false});continue}
 const frame=captureDepth(scene),seen=detectShapes(frame)
 // Recognition does not use RGB colors.
 const recolored={...frame,rgb:new Uint8Array(frame.rgb.length)}
 assert.deepEqual(detectShapes(recolored),seen)
 const fixed=runAdaptiveTask(createDiscoveryOracle(scene),scene.request,memory)
 const moving=runAdaptiveTask(createDiscoveryOracle(scene,{move:true}),scene.request,memory)
 assert.ok(!fixed.success||fixed.placed)
 assert.ok(!moving.success||moving.placed)
 if(moving.changed)assert.ok(moving.replans>=1)
 rows.push({generated:true,recognized:seen.ok,fixed:fixed.success,moving:moving.success,changed:moving.changed,replans:moving.replans,reason:fixed.reason,movingReason:moving.reason})
}
const count=k=>rows.filter(r=>r[k]).length
const summary={requested:rows.length,generated:count('generated'),recognized:count('recognized'),staticCompleted:count('fixed'),movingCompleted:count('moving'),objectMoved:count('changed'),replanned:rows.filter(r=>r.replans>0).length,staticReasons:rows.filter(r=>r.generated&&!r.fixed).reduce((a,r)=>(a[r.reason]=(a[r.reason]||0)+1,a),{}),movingReasons:rows.filter(r=>r.generated&&!r.moving).reduce((a,r)=>(a[r.movingReason]=(a[r.movingReason]||0)+1,a),{})}
console.log('ADAPTIVE_TASK_RESULTS '+JSON.stringify(summary))
assert.ok(summary.generated>=40)
assert.ok(summary.staticCompleted>=20)
assert.ok(rows.filter(r=>r.changed&&r.moving).length>=10)
assert.ok(summary.replanned>0)
const restored=new ExperienceMemory(JSON.parse(JSON.stringify(memory.snapshot())))
assert.deepEqual(restored.snapshot(),memory.snapshot())
assert.ok(restored.snapshot().history.length>0&&restored.snapshot().history.length<=100)
assert.ok(Object.keys(restored.snapshot().capabilities).length===3)
assert.equal(parseInstruction('delete the world'),null)
let scene
for(let i=1;i<=20&&!scene;i++)scene=makeDiscoveryScene(1729,i)
const unavailable=runAdaptiveTask(createDiscoveryOracle(scene,{unavailable:true}),scene.request,restored)
assert.equal(unavailable.success,false)
assert.equal(unavailable.steps,0)
const noPlan=runAdaptiveTask(createDiscoveryOracle(scene),'unsupported',restored)
assert.equal(noPlan.success,false)
let alternateSuccess=0
for(let i=1;i<=20;i++){
 const s=makeDiscoveryScene(2027,i)
 if(!s)continue
 const other=s.cargo.find(o=>!s.request.includes(o.shape))
 const instruction='Move the '+other.shape+' to the goal'
 const result=runAdaptiveTask(createDiscoveryOracle(s,{instruction}),instruction,restored)
 if(result.success)alternateSuccess++
}
assert.ok(alternateSuccess>0,'No alternative object selected successfully')
console.log('PASS persisted capability records, missing sensor refusal, instruction-directed alternative objects '+alternateSuccess)
