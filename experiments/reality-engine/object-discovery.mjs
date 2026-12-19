// Experiment 006: controlled synthetic orthographic depth sensing.
// No semantic color or object IDs are supplied to perception. Known shape families only.
import {HOME,joints,validJoint,clearPose,search,generateTask} from './manipulation.mjs'
import {inverseTarget} from './perception.mjs'
const N=256,SPAN=8,U=SPAN/N
export const IMAGE_SIZE=N
const shapes=['sphere','cube','cylinder']
const dist=(a,b)=>Math.hypot(...a.map((v,i)=>v-b[i]))
const xz=(a,b)=>Math.hypot(a[0]-b[0],a[2]-b[2])
const p2w=i=>(i+.5)*U-SPAN/2
const copy=structuredClone
function rng(seed){let s=seed>>>0;return ()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s/4294967296}}
function body(shape,q,r,color){return {shape,q:q.slice(),center:joints(q)[2],radius:r,color}}
const worldPose=q=>joints(q)[2]
function separated(a,b){return xz(a.center,b.center)>a.radius+b.radius+.12}
const poseList=()=>{const out=[];for(let a=0;a<12;a++)for(let b=3;b<7;b++)for(let c=3;c<7;c++){const q=[a,b,c];if(clearPose(q,[],.3))out.push(q)}return out}
const poses=poseList()
// Shape radius is the enclosing sphere radius; cube/cylinder extents are smaller.
function extent(o){return o.shape==='cube'?o.radius/Math.sqrt(3):o.shape==='cylinder'?o.radius/Math.sqrt(2):o.radius}
function heightAt(o,x,z){
 const dx=x-o.center[0],dz=z-o.center[2],a=extent(o),d=Math.hypot(dx,dz)
 if(o.shape==='cube')return Math.abs(dx)<=a&&Math.abs(dz)<=a?o.center[1]+a:0
 if(o.shape==='cylinder')return d<=a?o.center[1]+a:0
 if(o.shape==='ring')return d<=a&&d>=a*.55?o.center[1]+.04:0
 return d<=a?o.center[1]+Math.sqrt(Math.max(0,a*a-d*d)):0
}
export function makeDiscoveryScene(seed,index=1){
 const random=rng(seed+Math.imul(index,2654435761))
 const base=generateTask(seed,index),color=()=>Array.from({length:3},()=>35+Math.floor(random()*200))
 const primary=body(shapes[index%3],base.pick,shapes[index%3]==='sphere'?.20:Math.max(.23,base.radius),color())
 const goal={shape:'ring',q:base.place.slice(),center:worldPose(base.place),radius:.20,color:color()}
 const obstacle={shape:'sphere',center:base.obstacles[0]?.center||[0,1.8,-.5],radius:.30,color:color()}
 // All shapes are candidates. The natural-language instruction selects one.
 const cargo=[primary]
 for(const shape of shapes.filter(s=>s!==primary.shape)){
  const offset=Math.floor(random()*poses.length)
  let found=null
  for(let i=0;i<poses.length;i++){
   const q=poses[(offset+i)%poses.length],o=body(shape,q,shape==='sphere'?.20:.26,color())
   if([goal,obstacle,...cargo].every(other=>separated(o,other))&&clearPose(q,[{center:obstacle.center,radius:obstacle.radius}],o.radius)&&clearPose(HOME,[{center:o.center,radius:o.radius}],0)&&[base.pick,base.place].every(p=>clearPose(p,[{center:o.center,radius:o.radius}],primary.radius))){found=o;break}
  }
  if(!found)return null
  cargo.push(found)
 }
 if(![...cargo,goal].every(o=>separated(o,obstacle))||!cargo.every(o=>separated(o,goal)))return null
 return {cargo,goal,obstacle,gravity:base.gravity,mass:base.mass,coefficient:base.coefficient,start:HOME.slice(),revision:0,request:'Place the '+primary.shape+' at the goal'}
}
export function captureDepth(scene){
 const depth=new Float32Array(N*N),rgb=new Uint8Array(N*N*3)
 const objects=[...scene.cargo,scene.goal,scene.obstacle]
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){
  const i=y*N+x
  let h=0,col=[18,22,27]
  for(const o of objects){const v=heightAt(o,p2w(x),p2w(y));if(v>h){h=v;col=o.color}}
  depth[i]=h;rgb.set(col,i*3)
 }
 return {width:N,height:N,depth,rgb}
}
export function detectShapes(frame,{expectedCount=5}={}){
 if(frame.width!==N||frame.height!==N||frame.depth.length!==N*N)return {ok:false,reason:'Bad sensor'}
 const seen=new Uint8Array(N*N),objects=[]
 for(let i=0;i<seen.length;i++){
  if(seen[i]||frame.depth[i]<=.05)continue
  const queue=[i];seen[i]=1
  let minX=N,maxX=0,minY=N,maxY=0,maxH=0,minH=Infinity
  for(let k=0;k<queue.length;k++){
   const j=queue[k],x=j%N,y=Math.floor(j/N),h=frame.depth[j]
   minX=Math.min(minX,x);maxX=Math.max(maxX,x);minY=Math.min(minY,y);maxY=Math.max(maxY,y);maxH=Math.max(maxH,h);minH=Math.min(minH,h)
   for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){
    const a=x+dx,b=y+dy;if(a<0||a>=N||b<0||b>=N)continue
    const p=b*N+a;if(!seen[p]&&frame.depth[p]>.05){seen[p]=1;queue.push(p)}
   }
  }
  const w=maxX-minX+1,h=maxY-minY+1
  if(queue.length<12||minX===0||minY===0||maxX===N-1||maxY===N-1||w/h<.75||w/h>1.33)return {ok:false,reason:'Incomplete silhouette'}
  const fill=queue.length/(w*h),cx=(minX+maxX+1)/2*U-SPAN/2,cz=(minY+maxY+1)/2*U-SPAN/2
  const a=(w+h)*U/4,delta=maxH-minH
  const middle=frame.depth[Math.floor((minY+maxY)/2)*N+Math.floor((minX+maxX)/2)]
  let shape,radius,y
  if(middle<=.05&&fill<.75){shape='ring';radius=a;y=maxH-.04}
  else if(fill>.90&&delta<.04){shape='cube';radius=a*Math.sqrt(3);y=maxH-a}
  else if(fill>.60&&fill<.90&&delta<.04){shape='cylinder';radius=a*Math.sqrt(2);y=maxH-a}
  else if(fill>.60&&fill<.90&&delta>=.04){shape='sphere';radius=a;y=maxH-a}
  else return {ok:false,reason:'Unknown or merged shape'}
  objects.push({shape,center:[cx,y,cz],radius:radius+U*2,uncertainty:U*2})
 }
 if(objects.length!==expectedCount)return {ok:false,reason:'Incomplete or ambiguous inventory'}
 return {ok:true,objects}
}
export function parseInstruction(text){
 const m=String(text).trim().toLowerCase().match(/^(?:place|move|put) (?:the )?(sphere|cube|cylinder) (?:at|to|on) (?:the )?goal[.!]?$/)
 return m?{shape:m[1],goal:'ring'}:null
}
// The fixed spherical obstacle may look like another cargo sphere. It is separated
// using an observable size band: obstacle radius .30, sphere cargo restricted below .25.
// For ambiguity, ask for clarification rather than assume an identity.
export function selectObjects(observation,instruction){
 if(!observation.ok)return observation
 const request=parseInstruction(instruction);if(!request)return {ok:false,reason:'Unsupported instruction'}
 const goals=observation.objects.filter(o=>o.shape==='ring')
 const candidates=observation.objects.filter(o=>o.shape===request.shape)
 if(request.shape==='sphere'){
  // All sphere-sized objects are candidates unless the observed size distinguishes them.
  const small=candidates.filter(o=>o.radius<.32)
  if(small.length!==1)return {ok:false,reason:'Ambiguous sphere; cannot uniquely identify cargo'}
  candidates.splice(0,candidates.length,...small)
 }
 if(goals.length!==1||candidates.length!==1)return {ok:false,reason:'Ambiguous target'}
 const cargo=candidates[0],goal=goals[0]
 return {ok:true,cargo,goal,obstacles:observation.objects.filter(o=>o!==cargo&&o!==goal).map(o=>({center:o.center,radius:o.radius+o.uncertainty}))}
}
export function discoverPlan(frame,instruction,start=HOME){
 const seen=detectShapes(frame),selected=selectObjects(seen,instruction)
 if(!selected.ok)return selected
 const {cargo,goal,obstacles}=selected
 const radius=cargo.radius+cargo.uncertainty
 const pick=inverseTarget(cargo.center,obstacles,radius),place=inverseTarget(goal.center,obstacles,radius)
 if(!pick||!place)return {ok:false,reason:'Unreachable visual target',seen}
 const approach=search(start,pick.q,obstacles,0),carry=search(pick.q,place.q,obstacles,radius)
 if(!approach||!carry)return {ok:false,reason:'No conservative path',seen}
 return {ok:true,seen,selected,pick,place,plan:{approach,carry}}
}
