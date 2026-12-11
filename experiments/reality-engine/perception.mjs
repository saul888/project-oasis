// Experiment 004: calibrated synthetic RGB cameras, not general object recognition.
// Semantic appearance is deliberately constrained: blue cargo, green goal, amber obstacle.
import {HOME,joints,validJoint,clearPose,planTask} from './manipulation.mjs'
const copy=structuredClone
const colors={cargo:[35,145,240],goal:[55,220,105],obstacle:[230,155,35]}
export const SENSOR_SIZE=256
export const SENSOR_SPAN=8
const center=3.5
const distance=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]))
const unit=SENSOR_SPAN/SENSOR_SIZE
const toPixel=x=>(x+SENSOR_SPAN/2)/unit
const fromPixel=x=>x*unit-SENSOR_SPAN/2
const cameras=[{name:'xz',axes:[0,2],depth:1},{name:'xy',axes:[0,1],depth:2},{name:'zy',axes:[2,1],depth:0}]
const shift=(p,i)=>p[i]-(i===1?center:0)
function cameraPixels(objects,cam,seed){
 const data=new Uint8Array(SENSOR_SIZE*SENSOR_SIZE*3)
 let rng=seed>>>0
 const random=()=>{rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng/4294967296}
 for(let i=0;i<data.length;i+=3){const b=12+Math.floor(random()*16);data.set([b,b,b],i)}
 // Draw far-to-near; occlusions must be detected by the perception pipeline.
 const sorted=objects.slice().sort((a,b)=>(cam.reverse?-1:1)*(a.position[cam.depth]-b.position[cam.depth]))
 for(const o of sorted){
  const [a,b]=cam.axes.map(i=>toPixel(shift(o.position,i))),r=o.radius/unit
  for(let y=Math.max(0,Math.floor(b-r));y<Math.min(SENSOR_SIZE,Math.ceil(b+r));y++)for(let x=Math.max(0,Math.floor(a-r));x<Math.min(SENSOR_SIZE,Math.ceil(a+r));x++){
   const d=Math.hypot(x+.5-a,y+.5-b)
   if(d>r)continue
   const shade=.8+.2*Math.sqrt(Math.max(0,1-(d/r)**2)),color=colors[o.role]
   const offset=(y*SENSOR_SIZE+x)*3
   for(let k=0;k<3;k++)data[offset+k]=Math.round(color[k]*shade+(random()-.5)*8)
  }
 }
 return {name:cam.name,width:SENSOR_SIZE,height:SENSOR_SIZE,data}
}
// Simulator-side sensor adapter. The planner gets pixels and calibrated camera metadata only.
export function captureTask(task,seed=17,views=['xz','xy','zy']){
 const objects=[{role:'cargo',position:joints(task.pick)[2],radius:task.radius},{role:'goal',position:joints(task.place)[2],radius:.19},...task.obstacles.map(o=>({role:'obstacle',position:o.center,radius:o.radius}))]
 return views.map((name,i)=>{
  const base=cameras.find(c=>c.name===name||c.name+'-reverse'===name)
  if(!base)throw Error('Unknown calibrated viewpoint')
  return cameraPixels(objects,{...base,name,reverse:name.endsWith('-reverse')},seed+i)
 })
}
function classify(r,g,b){
 if(b>r*2&&b>g*1.35&&b>100)return 'cargo'
 if(g>r*2&&g>b*1.45&&g>100)return 'goal'
 if(r>g*1.35&&g>b*2&&r>100)return 'obstacle'
 return null
}
export function detect(frame){
 if(frame.width!==SENSOR_SIZE||frame.height!==SENSOR_SIZE||frame.data.length!==SENSOR_SIZE*SENSOR_SIZE*3)throw Error('Unsupported camera frame')
 const result={}
 const labels=new Uint8Array(SENSOR_SIZE*SENSOR_SIZE)
 const roles=['cargo','goal','obstacle']
 for(let i=0;i<labels.length;i++){const k=3*i;labels[i]=roles.indexOf(classify(frame.data[k],frame.data[k+1],frame.data[k+2]))+1}
 const seen=new Uint8Array(labels.length)
 for(let i=0;i<labels.length;i++){
  if(!labels[i]||seen[i])continue
  const label=labels[i],queue=[i];seen[i]=1
  let minX=SENSOR_SIZE,maxX=0,minY=SENSOR_SIZE,maxY=0
  for(let j=0;j<queue.length;j++){
   const n=queue[j],x=n%SENSOR_SIZE,y=Math.floor(n/SENSOR_SIZE)
   minX=Math.min(minX,x);maxX=Math.max(maxX,x);minY=Math.min(minY,y);maxY=Math.max(maxY,y)
   for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){
    const a=x+dx,b=y+dy
    if(a<0||b<0||a>=SENSOR_SIZE||b>=SENSOR_SIZE)continue
    const p=b*SENSOR_SIZE+a
    if(!seen[p]&&labels[p]===label){seen[p]=1;queue.push(p)}
   }
  }
  if(queue.length<15)continue
  const width=maxX-minX+1,height=maxY-minY+1
  const radius=(width+height)*unit/4
  const fill=queue.length/(width*height)
  const candidate={uv:[fromPixel((minX+maxX+1)/2),fromPixel((minY+maxY+1)/2)],radius,quality:fill,clipped:minX===0||minY===0||maxX===SENSOR_SIZE-1||maxY===SENSOR_SIZE-1,aspect:width/height}
  ;(result[roles[label-1]]??=[]).push(candidate)
 }
 return result
}
export function reconstruct(frames){
 if(!Array.isArray(frames)||frames.length!==3||frames.some((f,i)=>f.name!==cameras[i].name))return {ok:false,reason:'Missing calibrated view'}
 const views=frames.map(detect),objects={}
 // One object per role supported here. Ambiguous or occluded views must fail closed.
 for(const role of ['cargo','goal','obstacle']){
  const groups=views.map(v=>v[role]||[])
  if(role==='obstacle'&&groups.every(g=>g.length===0)){objects[role]=null;continue}
  if(groups.some(g=>g.length!==1))return {ok:false,reason:'Ambiguous or occluded '+role}
  const obs=groups.map(g=>g[0])
  if(obs.some(o=>o.clipped||o.quality<.62||o.aspect<.75||o.aspect>1.33))return {ok:false,reason:'Incomplete silhouette '+role}
  const coordinates=[[],[],[]]
  obs.forEach((o,i)=>cameras[i].axes.forEach((axis,k)=>coordinates[axis].push(o.uv[k]+(axis===1?center:0))))
  if(coordinates.some(a=>Math.abs(a[0]-a[1])>unit*2.5)||Math.max(...obs.map(o=>o.radius))-Math.min(...obs.map(o=>o.radius))>unit*2.5)return {ok:false,reason:'Inconsistent views '+role}
  objects[role]={position:coordinates.map(a=>(a[0]+a[1])/2),radius:Math.max(...obs.map(o=>o.radius))+unit,uncertainty:unit*2}
 }
 return {ok:true,objects}
}
export function inverseTarget(position,obstacles,radius=0){
 let best=null,error=Infinity
 for(let a=0;a<12;a++)for(let b=0;b<7;b++)for(let c=0;c<7;c++){
  const q=[a,b,c]
  if(!validJoint(q)||!clearPose(q,obstacles,radius))continue
  const e=distance(joints(q)[2],position)
  if(e<error){error=e;best=q}
 }
 return error<=.08?{q:best,error}:null
}
// No original joint targets, object coordinates or hidden contact law passed to the planner.
export function planFromImages(frames,start=HOME){
 return planFromReconstruction(reconstruct(frames),start)
}
export function planFromReconstruction(seen,start=HOME){
 if(!seen.ok)return seen
 const {cargo,goal,obstacle}=seen.objects
 const obstacles=obstacle?[{center:obstacle.position,radius:obstacle.radius+obstacle.uncertainty}]:[]
 const radius=cargo.radius+cargo.uncertainty
 const pick=inverseTarget(cargo.position,obstacles,radius),place=inverseTarget(goal.position,obstacles,radius)
 if(!pick||!place)return {ok:false,reason:'No reachable visual target',seen}
 const plan=planTask({start,pick:pick.q,place:place.q,obstacles,radius})
 if(!plan)return {ok:false,reason:'No conservative collision-free plan',seen}
 return {ok:true,seen,pick,place,plan}
}
