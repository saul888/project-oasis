// Experiment 009: disturbances are private to the evaluator. No scene revisions or coordinates in the agent port.
import {HOME,joints,clearPose,clearEdge,gripOracle} from './manipulation.mjs'
import {captureDepth,parseInstruction} from './object-discovery.mjs'
export function seededRandom(seed){
 let s=seed>>>0
 return ()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s/4294967296}
}
const dist=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]))
const xz=(a,b)=>Math.hypot(a[0]-b[0],a[2]-b[2])
export const conditions=['static','target','goal','obstacle','repeated','occlusion','noise','mixed','noop']
export function makeSchedule(seed,index,condition){
 if(!conditions.includes(condition))throw Error('Unknown condition')
 const r=seededRandom(seed+Math.imul(index,2246822519))
 const at=1+Math.floor(r()*4), later=at+1+Math.floor(r()*3)
 const event=(type,step)=>({type,step,seed:Math.floor(r()*4294967296)})
 if(condition==='static'||condition==='noise')return []
 if(condition==='repeated')return [event('target',at),event('target',later)]
 if(condition==='mixed')return [event('goal',at),event('obstacle',later)]
 return [event(condition,at)]
}
export function createDisturbanceTrial(scene,{schedule=[],noise=0,noiseSeed=1}={}){
 const world=structuredClone(scene),events=structuredClone(schedule),log=[]
 let q=HOME.slice(),held=false,placed=false,moves=0,actions=0,frames=0,occluded=0,collisions=0
 const random=seededRandom(noiseSeed)
 const request=parseInstruction(scene.request)
 const target=()=>world.cargo.find(o=>o.shape===request?.shape)
 const obstacles=()=>[world.obstacle,...world.cargo.filter(o=>o!==target())].map(o=>({center:o.center,radius:o.radius}))
 function apply(e){
  if(e.type==='noop')return false
  if(e.type==='occlusion'){occluded=1;return true}
  const body=e.type==='target'?target():e.type==='goal'?world.goal:world.obstacle
  const others=[world.goal,world.obstacle,...world.cargo].filter(o=>o!==body)
  const rng=seededRandom(e.seed),poses=[]
  for(let a=0;a<12;a++)for(let b=3;b<7;b++)for(let c=3;c<7;c++)poses.push([a,b,c])
  const offset=Math.floor(rng()*poses.length),min=.25+rng()*.65
  for(let i=0;i<poses.length;i++){
   const next=poses[(i+offset)%poses.length],center=joints(next)[2]
   if(dist(center,body.center)<min||others.some(o=>xz(center,o.center)<=body.radius+o.radius+.16))continue
   if(e.type==='obstacle'){
    const changed=[{center,radius:body.radius},...world.cargo.filter(o=>o!==target()).map(o=>({center:o.center,radius:o.radius}))]
    if(!clearPose(q,changed,0)||!clearPose(target().q,changed,target().radius)||!clearPose(world.goal.q,changed,target().radius))continue
   }else if(!clearPose(next,obstacles(),target().radius))continue
   body.center=center;body.q=next.slice();return true
  }
  return false
 }
 const agent=Object.freeze({
  sense(){
   frames++
   const frame=captureDepth(world)
   if(occluded>0){
    occluded--
    // Temporarily remove the target silhouette from the sensor only.
    const t=target(),n=frame.width,unit=8/n
    for(let y=0;y<n;y++)for(let x=0;x<n;x++){
     if(Math.hypot((x+.5)*unit-4-t.center[0],(y+.5)*unit-4-t.center[2])<=t.radius+.04)frame.depth[y*n+x]=0
    }
   }
   if(noise)for(let i=0;i<frame.depth.length;i++)if(frame.depth[i]>.05)frame.depth[i]+=(random()-.5)*2*noise
   return {frame,joint:q.slice(),held}
  },
  loadSensor(){return gripOracle(world)},
  move(next){
   actions++
   if(!clearEdge(q,next,obstacles(),held?target().radius:0)){collisions++;return {ok:false}}
   q=next.slice();moves++
   if(held){target().center=joints(q)[2];target().q=q.slice()}
   else for(const e of events.filter(e=>e.step===moves))log.push({type:e.type,step:moves,applied:apply(e)})
   return {ok:true}
  },
  grasp(effort){
   actions++
   if(held||dist(joints(q)[2],target().center)>.08||!gripOracle(world).probe(effort))return {ok:false}
   held=true;return {ok:true}
  },
  release(){
   actions++
   if(!held||dist(joints(q)[2],world.goal.center)>.08)return {ok:false}
   held=false;placed=true;return {ok:true}
  }
 })
 return {agent,evaluate:()=>({placed,moves,actions,frames,collisionInterlocks:collisions,events:structuredClone(log),scheduled:events.length})}
}
