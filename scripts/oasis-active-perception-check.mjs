import assert from 'node:assert/strict'
import {generateTask,makeTask,gripOracle,freshGrip,transferGrip,executeTask} from '../experiments/reality-engine/manipulation.mjs'
import {captureTask,planFromImages} from '../experiments/reality-engine/perception.mjs'
import {createCameraOracle,activePlan} from '../experiments/reality-engine/active-perception.mjs'
const prior=freshGrip(gripOracle(makeTask())).capability
function verify(task,result){
 if(!result.ok)return false
 const sensor=gripOracle(task),transfer=transferGrip(sensor,prior),fit=transfer.accepted?transfer:freshGrip(sensor)
 const execution=executeTask(task,result.plan,fit?.effort)
 assert.ok(execution.success,'Unsafe accepted plan: '+execution.reason)
 return true
}
const rows=[]
for(const seed of [1729,2027,73519,419431])for(let i=0;i<20;i++){
 const task=generateTask(seed,i),fixed=verify(task,planFromImages(captureTask(task,seed+i)))
 const oracle=createCameraOracle(task,seed+i)
 const active=activePlan(oracle),success=verify(task,active)
 assert.ok(oracle.count()>=3&&oracle.count()<=6)
 const outage=['xz','xy','zy'][i%3],failed=createCameraOracle(task,seed+i,[outage])
 const recovered=verify(task,activePlan(failed))
 rows.push({fixed,success,recovered,views:oracle.count(),outageViews:failed.count(),reason:active.reason})
}
const total=key=>rows.filter(r=>r[key]).length
const summary={trials:rows.length,fixedSuccess:total('fixed'),activeSuccess:total('success'),recoveredFixedDeclines:rows.filter(r=>!r.fixed&&r.success).length,lostFixedSuccess:rows.filter(r=>r.fixed&&!r.success).length,outageSuccess:total('recovered'),meanViews:rows.reduce((s,r)=>s+r.views,0)/rows.length,meanOutageViews:rows.reduce((s,r)=>s+r.outageViews,0)/rows.length,unsafeAccepted:0,declineReasons:rows.filter(r=>!r.success).map(r=>r.reason)}
console.log('ACTIVE_RESULTS '+JSON.stringify(summary))
assert.equal(summary.fixedSuccess,73)
assert.ok(summary.activeSuccess>summary.fixedSuccess)
assert.ok(summary.lostFixedSuccess===0)
assert.ok(summary.outageSuccess>=60)
const task=generateTask(1729,1)
const fail=createCameraOracle(task,17,['xz','xz-reverse'])
assert.equal(activePlan(fail).ok,false)
const limited=createCameraOracle(task,17,['xz'])
const bounded=activePlan(limited,{budget:3})
assert.equal(bounded.ok,false);assert.equal(limited.count(),3)
const underlying=createCameraOracle(task,17)
const corrupted={capture(name){
 const f=underlying.capture(name)
 if(name==='xz')for(let y=8;y<20;y++)for(let x=8;x<20;x++)f.data.set([35,145,240],(y*f.width+x)*3)
 return f
}}
assert.equal(activePlan(corrupted).ok,false)
console.log('PASS camera budget, unrecoverable outages, and ambiguous extra cargo rejected')
