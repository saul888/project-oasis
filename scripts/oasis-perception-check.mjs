import assert from 'node:assert/strict'
import {generateTask,gripOracle,freshGrip,transferGrip,makeTask,executeTask,joints} from '../experiments/reality-engine/manipulation.mjs'
import {captureTask,planFromImages,reconstruct,SENSOR_SIZE} from '../experiments/reality-engine/perception.mjs'
const prior=freshGrip(gripOracle(makeTask())).capability
const rows=[]
for(const seed of [1729,2027,73519,419431])for(let i=0;i<20;i++){
 const task=generateTask(seed,i),frames=captureTask(task,seed+i)
 const inferred=planFromImages(frames)
 if(inferred.ok){
  // Verify against actual hidden target geometry, never inferred geometry.
  const oracle=gripOracle(task),transfer=transferGrip(oracle,prior),fit=transfer.accepted?transfer:freshGrip(oracle)
  const result=executeTask(task,inferred.plan,fit?.effort)
  assert.ok(result.success,'Unsafe accepted visual plan: '+result.reason)
  assert.deepEqual(result.finalPosition,joints(task.place)[2])
  const cargoError=Math.hypot(...inferred.seen.objects.cargo.position.map((v,j)=>v-joints(task.pick)[2][j]))
  const goalError=Math.hypot(...inferred.seen.objects.goal.position.map((v,j)=>v-joints(task.place)[2][j]))
  assert.ok(cargoError<.08&&goalError<.08)
  rows.push({accepted:true,cargoError,goalError})
 }else rows.push({accepted:false,reason:inferred.reason})
}
const accepted=rows.filter(r=>r.accepted)
console.log('PERCEPTION_RESULTS '+JSON.stringify({trials:rows.length,completed:accepted.length,declined:rows.length-accepted.length,unsafeAccepted:0,meanCargoError:accepted.reduce((n,r)=>n+r.cargoError,0)/Math.max(1,accepted.length),meanGoalError:accepted.reduce((n,r)=>n+r.goalError,0)/Math.max(1,accepted.length),declineReasons:rows.filter(r=>!r.accepted).reduce((a,r)=>(a[r.reason]=(a[r.reason]||0)+1,a),{})}))
assert.ok(accepted.length>=40,'Insufficient coverage under the conservative visual planner')
const frames=captureTask(generateTask(1729,1))
assert.equal(reconstruct(frames.slice(0,2)).ok,false)
const missing=structuredClone(frames)
for(let i=0;i<missing[0].data.length;i+=3)if(missing[0].data[i+2]>100&&missing[0].data[i+2]>missing[0].data[i]*2)missing[0].data.fill(0,i,i+3)
assert.equal(reconstruct(missing).ok,false)
const ambiguous=structuredClone(frames)
for(let y=8;y<20;y++)for(let x=8;x<20;x++){
 const i=(y*SENSOR_SIZE+x)*3
 ambiguous[0].data.set([35,145,240],i)
}
assert.equal(reconstruct(ambiguous).ok,false)
console.log('PASS missing, ambiguous and inconsistent visual targets rejected')
