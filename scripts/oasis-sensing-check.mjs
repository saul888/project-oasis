import assert from 'node:assert/strict'
import fs from 'node:fs'
import {makeDiscoveryScene,detectShapes,selectObjects} from '../experiments/reality-engine/object-discovery.mjs'
import {createDisturbanceTrial,makeSchedule} from '../experiments/reality-engine/disturbance-trial.mjs'
import {runSelectiveTrial} from '../experiments/reality-engine/selective-repair.mjs'
import {aStarSearch} from '../experiments/reality-engine/heuristic-search.mjs'
import {search,validPath,generateTask} from '../experiments/reality-engine/manipulation.mjs'
import {conformalBound,displacement} from '../experiments/reality-engine/uncertainty-calibration.mjs'
assert.equal(conformalBound(Array.from({length:20},(_,i)=>i),.1),18)
for(let i=0;i<20;i++){
 const task=generateTask(920019,i),a=aStarSearch(task.start,task.pick,task.obstacles),b=search(task.start,task.pick,task.obstacles)
 assert.equal(!!a,!!b)
 if(a){assert.equal(a.path.length,b.path.length);assert.ok(validPath(a.path,task.obstacles))}
}
function scores(seeds){
 const scores=[];let missing=0
 for(const seed of seeds)for(let index=1;index<=20;index++){
  const scene=makeDiscoveryScene(seed,index)
  if(!scene){missing++;continue}
  const t=createDisturbanceTrial(scene,{noise:.003,noiseSeed:seed+index})
  const see=()=>selectObjects(detectShapes(t.agent.sense().frame),scene.request)
  const a=see(),b=see()
  if(!a.ok||!b.ok){missing++;continue}
  scores.push(Math.max(displacement(a.cargo.center,b.cargo.center),displacement(a.goal.center,b.goal.center)))
 }
 return {scores,missing}
}
const cal=scores([410019,420019,430019]),test=scores([510019,520019,530019]),bound=conformalBound(cal.scores,.05)
const coverage=test.scores.filter(x=>x<=bound).length
console.log('CALIBRATION_RESULTS '+JSON.stringify({calibration:cal.scores.length,calibrationMissing:cal.missing,test:test.scores.length,testMissing:test.missing,bound,covered:coverage}))
const policies=[['full-bfs','full','every',search],['full-astar','full','every',aStarSearch],['selective-astar','selective','every',aStarSearch],['fixed3-astar','selective','fixed3',aStarSearch],['risk-astar','selective','risk',aStarSearch]]
const rows=[],seeds=[910019,920019],conditions=['static','target','goal','obstacle','occlusion','mixed']
for(const seed of seeds)for(let index=11;index<=14;index++){
 const scene=makeDiscoveryScene(seed,index)
 if(!scene){rows.push({seed,index,generated:false});continue}
 for(const condition of conditions)for(const [label,mode,sensing,pathSearch] of ((index%2)?policies:[...policies].reverse())){
  const t=createDisturbanceTrial(scene,{schedule:makeSchedule(seed,index,condition),noise:.003,noiseSeed:seed+index})
  const r=runSelectiveTrial(t.agent,scene.request,{mode,sensing,pathSearch,positionBound:bound/2}),truth=t.evaluate()
  assert.equal(r.success,truth.placed);assert.equal(r.observations,truth.frames);assert.equal(r.actions,truth.actions)
  rows.push({seed,index,condition,label,generated:true,...r,truth})
 }
}
const summary=Object.fromEntries(policies.map(([label])=>{
 const r=rows.filter(x=>x.label===label)
 return [label,{trials:r.length,completed:r.filter(x=>x.success).length,observations:r.reduce((n,x)=>n+x.observations,0),searches:r.reduce((n,x)=>n+x.searches,0),expanded:r.reduce((n,x)=>n+x.expanded,0),interlocks:r.reduce((n,x)=>n+x.truth.collisionInterlocks,0),elapsedMs:r.reduce((n,x)=>n+x.elapsedMs,0)}]
}))
console.log('SENSING_RESULTS '+JSON.stringify(summary))
if(process.env.OASIS_SENSING_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_SENSING_RESULTS_PATH,JSON.stringify({seeds,conditions,cal,test,bound,coverage,summary,rows},null,2))
assert.ok(summary['risk-astar'].trials>0)
console.log('PASS A* equivalence checks, split calibration and paired sensing protocol (no superiority assertion)')
