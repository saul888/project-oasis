// Experiment 003. Kinematic revolute arm + quasi-static grasp model, not a rigid-body contact solver.
const copy=structuredClone
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v))
const add=(a,b)=>a.map((v,i)=>v+b[i])
const sub=(a,b)=>a.map((v,i)=>v-b[i])
const scale=(a,s)=>a.map(v=>v*s)
const norm=a=>Math.hypot(...a)
const dot=(a,b)=>a.reduce((n,v,i)=>n+v*b[i],0)
const radians=d=>d*Math.PI/180
const yawCount=12,shoulderCount=7,elbowCount=7
export const HOME=[0,3,3]
const L1=1.55,L2=1.35,LINK_RADIUS=.09
const key=q=>q.join(',')
const same=(a,b)=>key(a)===key(b)
export function validJoint(q){return Array.isArray(q)&&q.length===3&&q.every(Number.isInteger)&&q[0]>=0&&q[0]<yawCount&&q[1]>=0&&q[1]<shoulderCount&&q[2]>=0&&q[2]<elbowCount}
export function joints(q){
 const yaw=radians(q[0]*30),s=radians(-60+q[1]*20),e=radians(-120+q[2]*20)
 const dir=a=>[Math.cos(yaw)*Math.cos(a),Math.sin(a),Math.sin(yaw)*Math.cos(a)]
 const base=[0,1.4,0],elbow=add(base,scale(dir(s),L1)),tip=add(elbow,scale(dir(s+e),L2))
 return [base,elbow,tip]
}
const segmentDistance=(p,a,b)=>{const d=sub(b,a);return norm(sub(p,add(a,scale(d,clamp(dot(sub(p,a),d)/dot(d,d),0,1)))))}
export function clearPose(q,obstacles,payloadRadius=0){
 const [a,b,c]=joints(q)
 if(b[1]<.1||c[1]<Math.max(.1,payloadRadius))return false
 for(const o of obstacles){
  if(segmentDistance(o.center,a,b)<o.radius+LINK_RADIUS||segmentDistance(o.center,b,c)<o.radius+LINK_RADIUS)return false
  if(payloadRadius&&norm(sub(c,o.center))<o.radius+payloadRadius)return false
 }
 return true
}
export function clearEdge(a,b,obstacles,radius=0){
 if(!validJoint(a)||!validJoint(b))return false
 const d=sub(b,a)
 if(d[0]>yawCount/2)d[0]-=yawCount
 if(d[0]<-yawCount/2)d[0]+=yawCount
 if(d.reduce((n,v)=>n+Math.abs(v),0)!==1)return false
 // Sample the swept links at small angular intervals, not merely at endpoints.
 for(let i=0;i<=10;i++)if(!clearPose(add(a,scale(d,i/10)),obstacles,radius))return false
 return true
}
function neighbors(q){
 const out=[]
 for(let axis=0;axis<3;axis++)for(const delta of [-1,1]){
  const next=q.slice();next[axis]+=delta
  if(axis===0)next[0]=(next[0]+yawCount)%yawCount
  if(validJoint(next))out.push(next)
 }
 return out
}
export function search(start,goal,obstacles,radius=0){
 if(!validJoint(start)||!validJoint(goal)||!clearPose(start,obstacles,radius)||!clearPose(goal,obstacles,radius))return null
 const queue=[start.slice()],prev=new Map([[key(start),null]]),poses=new Map([[key(start),start.slice()]])
 for(let i=0;i<queue.length;i++){
  const q=queue[i],k=key(q)
  if(same(q,goal)){
   const path=[];for(let n=k;n!==null;n=prev.get(n))path.push(poses.get(n))
   return {path:path.reverse(),expanded:i+1}
  }
  for(const next of neighbors(q)){
   const n=key(next)
   if(prev.has(n)||!clearEdge(q,next,obstacles,radius))continue
   prev.set(n,k);poses.set(n,next);queue.push(next)
  }
 }
 return null
}
export function directPath(start,goal){
 let q=start.slice();const out=[q.slice()]
 for(let axis=0;axis<3;axis++){
  while(q[axis]!==goal[axis]){
   let d=goal[axis]-q[axis]
   if(axis===0&&Math.abs(d)>6)d-=Math.sign(d)*12
   q=q.slice();q[axis]+=Math.sign(d)
   if(axis===0)q[0]=(q[0]+12)%12
   out.push(q)
  }
 }
 return out
}
export function validPath(path,obstacles,radius=0){
 return !!path?.length&&path.every(validJoint)&&clearPose(path[0],obstacles,radius)&&path.slice(1).every((q,i)=>clearEdge(path[i],q,obstacles,radius))
}
// Calibrated weight demand is measured by a load sensor in this sandbox.
// Contact capacity is hidden. Probe returns only whether the cargo slips.
export function gripOracle({mass,gravity,coefficient}){
 if(!Number.isFinite(mass)||mass<=0||!Array.isArray(gravity)||gravity.length!==3||!gravity.every(Number.isFinite)||!Number.isFinite(coefficient)||coefficient<=0)throw Error('Bad object properties')
 const demand=mass*(norm(gravity)+.8)
 let count=0
 return {demand,count:()=>count,probe(effort){
  if(!Number.isFinite(effort)||effort<0||effort>1)throw Error('Bad grip effort')
  count++;return coefficient*effort>=demand
 }}
}
export function freshGrip(oracle){
 if(!oracle.probe(1))return null
 let lo=0,hi=1
 for(let i=0;i<10;i++){const mid=(lo+hi)/2;if(oracle.probe(mid))hi=mid;else lo=mid}
 return {effort:hi,capability:{version:1,effortPerLoad:hi/oracle.demand},accepted:true}
}
export function transferGrip(oracle,prior){
 if(!prior||prior.version!==1||!Number.isFinite(prior.effortPerLoad)||prior.effortPerLoad<=0)throw Error('Bad capability')
 const predicted=prior.effortPerLoad*oracle.demand
 if(predicted<=0||predicted>1)return {accepted:false,reason:'out-of-range'}
 // Require evidence both sides of a deliberately conservative compatibility interval.
 const lo=clamp(predicted*.92,0,1),hi=clamp(predicted*1.08+.002,0,1)
 const below=oracle.probe(lo),above=oracle.probe(hi)
 if(below||!above)return {accepted:false,reason:'observed slip boundary contradicts prior'}
 return {accepted:true,effort:hi,capability:copy(prior)}
}
export function makeTask({start=HOME,pick=[2,4,4],place=[5,4,4],obstacles=[],mass=1,gravity=[0,-2,0],coefficient=12,radius=.22}={}){
 if(![start,pick,place].every(validJoint)||same(pick,place)||!Array.isArray(obstacles)||obstacles.length>8||obstacles.some(o=>!Array.isArray(o.center)||o.center.length!==3||!o.center.every(Number.isFinite)||!Number.isFinite(o.radius)||o.radius<=0||o.radius>.7)||!Number.isFinite(radius)||radius<.1||radius>.4)throw Error('Invalid manipulation task')
 gripOracle({mass,gravity,coefficient})
 return copy({start,pick,place,obstacles,mass,gravity,coefficient,radius})
}
export function planTask(task){
 const approach=search(task.start,task.pick,task.obstacles,0)
 const carry=search(task.pick,task.place,task.obstacles,task.radius)
 return approach&&carry?{approach,carry}:null
}
export function executeTask(task,plan,effort){
 if(!plan||!Number.isFinite(effort)||effort<0||effort>1)return {success:false,reason:'no safe plan or grip'}
 if(!same(plan.approach.path[0],task.start)||!same(plan.approach.path.at(-1),task.pick)||!same(plan.carry.path[0],task.pick)||!same(plan.carry.path.at(-1),task.place)||!validPath(plan.approach.path,task.obstacles)||!validPath(plan.carry.path,task.obstacles,task.radius))return {success:false,reason:'collision or invalid path'}
 const oracle=gripOracle(task)
 if(!oracle.probe(effort))return {success:false,reason:'payload slips'}
 return {success:true,reason:'placed',steps:plan.approach.path.length+plan.carry.path.length-2,finalPosition:joints(task.place)[2]}
}
export function directTask(task){return {approach:{path:directPath(task.start,task.pick)},carry:{path:directPath(task.pick,task.place)}}}
export function generateTask(seed,index){
 let rng=(seed+Math.imul(index+1,2654435761))>>>0
 const r=()=>{rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng/4294967296}
 const pick=[1+Math.floor(r()*5),4+Math.floor(r()*2),4+Math.floor(r()*3)]
 const place=[7+Math.floor(r()*5),4+Math.floor(r()*2),4+Math.floor(r()*3)]
 const radius=.16+r()*.16
 const task=makeTask({pick,place,radius,mass:.6+r()*1.4,gravity:[1.8*(r()-.5),1.6+1.2*r(),1.8*(r()-.5)],coefficient:index%5===0?7:12})
 // Place an obstacle near a direct intermediate joint pose, rejecting obstructed endpoints.
 const path=directPath(pick,place)
 for(const q of path.slice(1,-1)){
  const center=joints(q)[2],candidate={center,radius:.30}
  if(clearPose(HOME,[candidate],0)&&[pick,place].every(p=>clearPose(p,[candidate],radius))){task.obstacles.push(candidate);break}
 }
 return task
}
