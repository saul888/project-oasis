import {parentPort,workerData} from 'node:worker_threads'
import {makeDiscoveryScene,parseInstruction} from './object-discovery.mjs'
import {ExperienceMemory,createDiscoveryOracle,runAdaptiveTask} from './adaptive-task.mjs'
import {HOME,joints} from './manipulation.mjs'
try{
 const {instruction,seed,snapshot,sharedScene}=workerData
 const request=parseInstruction(instruction)
 if(!request)throw Error('Use: Move the sphere, cube or cylinder to the goal.')
 const memory=new ExperienceMemory(snapshot)
 let scene=sharedScene?structuredClone(sharedScene):null
 for(let i=1;i<=24&&!scene;i++)scene=makeDiscoveryScene(seed,i)
 if(!scene)throw Error('No scene available within generation budget')
 const oracle=createDiscoveryOracle(scene,{instruction,move:true}),events=[],frames=[]
 const snap=q=>{
  const display=oracle.display()
  const selected=display.cargo.find(o=>o.shape===request.shape)
  frames.push({arm:joints(q),cargo:selected.center.slice(),revision:display.revision})
 }
 snap(HOME)
 const wrapped={...oracle,move(q,revision){
  const r=oracle.move(q,revision)
  if(r.ok&&frames.length<250)snap(q)
  return r
 }}
 const result=runAdaptiveTask(wrapped,instruction,memory,{onEvent:e=>events.push(e)})
 const selected=scene.cargo.find(o=>o.shape===request.shape)
 const geometry={goal:scene.goal.center,obstacles:[scene.obstacle,...scene.cargo.filter(o=>o!==selected)].map(o=>({center:o.center,radius:o.radius})),radius:selected.radius}
 parentPort.postMessage({result,events,frames,geometry,finalScene:oracle.display(),memory:memory.snapshot()})
}catch(e){parentPort.postMessage({error:String(e.message).slice(0,160)})}
