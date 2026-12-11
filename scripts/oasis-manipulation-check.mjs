import assert from 'node:assert/strict'
import {makeTask,gripOracle,freshGrip,transferGrip,planTask,executeTask,directTask,generateTask,validPath,joints,clearEdge,HOME} from '../experiments/reality-engine/manipulation.mjs'
const source=makeTask(),sourceOracle=gripOracle(source),learned=freshGrip(sourceOracle)
assert.ok(learned)
assert.equal(sourceOracle.count(),11)
const rows=[]
for(const seed of [1729,2027,73519,419431])for(let i=0;i<20;i++){
 const task=generateTask(seed,i)
 const oracle=gripOracle(task),transfer=transferGrip(oracle,learned.capability)
 const grip=transfer.accepted?transfer:freshGrip(oracle)
 const freshOracle=gripOracle(task),fresh=freshGrip(freshOracle)
 assert.equal(transfer.accepted,task.coefficient===source.coefficient)
 assert.ok(grip&&fresh)
 const plan=planTask(task)
 const adaptive=executeTask(task,plan,grip.effort)
 const baseline=executeTask(task,directTask(task),fresh.effort)
 const scratch=executeTask(task,plan,fresh.effort)
 assert.equal(adaptive.success,scratch.success)
 if(plan){
  assert.ok(validPath(plan.approach.path,task.obstacles))
  assert.ok(validPath(plan.carry.path,task.obstacles,task.radius))
  assert.deepEqual(adaptive.finalPosition,joints(task.place)[2])
 }
 rows.push({feasible:!!plan,adaptive:adaptive.success,fresh:scratch.success,direct:baseline.success,obstacles:task.obstacles.length,accepted:transfer.accepted,probes:oracle.count(),freshProbes:freshOracle.count(),steps:adaptive.steps||0})
}
const feasible=rows.filter(x=>x.feasible)
assert.ok(feasible.length>=60)
assert.ok(feasible.every(x=>x.adaptive&&x.fresh))
assert.ok(rows.filter(x=>x.direct).length<feasible.length)
assert.ok(rows.filter(x=>x.obstacles).length>=40)
const total=rows.reduce((a,b)=>a+b.probes,0)+sourceOracle.count()
const scratch=rows.reduce((a,b)=>a+b.freshProbes,0)
assert.ok(total<scratch)
console.log('PASS collision-checked articulated paths and independent grasp validation')
console.log('MANIPULATION_RESULTS '+JSON.stringify({trials:rows.length,seeds:4,feasible:feasible.length,adaptiveSuccess:rows.filter(x=>x.adaptive).length,freshSuccess:rows.filter(x=>x.fresh).length,directSuccess:rows.filter(x=>x.direct).length,withObstacles:rows.filter(x=>x.obstacles).length,compatible:rows.filter(x=>x.accepted).length,rejected:rows.filter(x=>!x.accepted).length,transferProbesIncludingSource:total,freshProbes:scratch}))
