import assert from 'node:assert/strict'
import fs from 'node:fs'
import {createIncrementalPlanner} from '../experiments/reality-engine/incremental-search.mjs'
import {aStarSearch} from '../experiments/reality-engine/heuristic-search.mjs'
import {generateTask,validPath} from '../experiments/reality-engine/manipulation.mjs'
import {makeDiscoveryScene} from '../experiments/reality-engine/object-discovery.mjs'
import {createDisturbanceTrial,makeSchedule} from '../experiments/reality-engine/disturbance-trial.mjs'
import {runSelectiveTrial} from '../experiments/reality-engine/selective-repair.mjs'
let equalityChecks=0,changedEdges=0
for(let i=0;i<20;i++){
 const t=generateTask(820021,i),next=generateTask(920021,i),d=createIncrementalPlanner()
 for(const [start,map] of [[t.start,t.obstacles],[t.start,next.obstacles],[t.start,[]],[t.start,t.obstacles],[next.pick,t.obstacles]]){
  const a=aStarSearch(start,t.place,map,t.radius),b=d(start,t.place,map,t.radius)
  assert.equal(!!a,!!b)
  if(a){assert.equal(a.path.length,b.path.length);assert.ok(validPath(b.path,map,t.radius))}
  equalityChecks++
 }
 changedEdges+=d.stats.changedEdges
}
assert.ok(changedEdges>0)
console.log('INCREMENTAL_EQUIVALENCE '+JSON.stringify({equalityChecks,changedEdges}))
const policies=[['full-astar','full',false],['selective-astar','selective',false],['full-incremental','full',true],['selective-incremental','selective',true]]
const rows=[],seeds=[120019,130019],conditions=['static','target','goal','obstacle','mixed']
for(const seed of seeds)for(let index=2;index<=4;index++){
 const scene=makeDiscoveryScene(seed,index)
 if(!scene){rows.push({seed,index,generated:false});continue}
 for(const condition of conditions)for(const [label,mode,incremental] of (index%2?policies:[...policies].reverse())){
  const trial=createDisturbanceTrial(scene,{schedule:makeSchedule(seed,index,condition),noise:.001,noiseSeed:seed+index})
  const stats={calls:0,expanded:0,edgeChecks:0},pathSearch=incremental?createIncrementalPlanner():(a,b,c,d)=>aStarSearch(a,b,c,d,stats)
  const r=runSelectiveTrial(trial.agent,scene.request,{mode,pathSearch}),truth=trial.evaluate()
  assert.equal(r.success,truth.placed);assert.equal(r.actions,truth.actions);assert.equal(r.observations,truth.frames)
  rows.push({seed,index,condition,label,generated:true,...r,truth,searchStats:incremental?pathSearch.stats:stats})
 }
}
const summary=Object.fromEntries(policies.map(([label])=>{
 const r=rows.filter(x=>x.label===label),sum=k=>r.reduce((n,x)=>n+(x.searchStats[k]??0),0)
 return [label,{trials:r.length,completed:r.filter(x=>x.success).length,searches:sum('calls'),expanded:sum('expanded'),edgeChecks:sum('edgeChecks'),refreshChecks:sum('refreshChecks'),changedEdges:sum('changedEdges'),elapsedMs:r.reduce((n,x)=>n+x.elapsedMs,0),planningMs:r.reduce((n,x)=>n+x.planningMs,0)}]
}))
console.log('INCREMENTAL_RESULTS '+JSON.stringify(summary))
if(process.env.OASIS_INCREMENTAL_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_INCREMENTAL_RESULTS_PATH,JSON.stringify({seeds,conditions,equalityChecks,summary,rows},null,2))
assert.ok(summary['full-incremental'].trials>0&&summary['full-incremental'].completed>0)
console.log('PASS incremental path equivalence and matched benchmark (no superiority assertion)')
