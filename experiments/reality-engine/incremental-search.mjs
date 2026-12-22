// D* Lite-style backward incremental search on the existing finite undirected joint graph.
// Koenig and Likhachev (AAAI 2002). Explicitly count edge checks and map refresh work.
import {validJoint,clearPose,clearEdge} from './manipulation.mjs'
import {jointHeuristic} from './heuristic-search.mjs'
const N=588,id=q=>q[0]*49+q[1]*7+q[2],pose=i=>[Math.floor(i/49),Math.floor(i%49/7),i%7]
const less=(a,b)=>a[0]<b[0]||(a[0]===b[0]&&a[1]<b[1])
const neighbors=Array.from({length:N},(_,i)=>{
 const q=pose(i),out=[]
 for(let axis=0;axis<3;axis++)for(const delta of [-1,1]){
  const n=q.slice();n[axis]+=delta;if(axis===0)n[0]=(n[0]+12)%12
  if(validJoint(n))out.push(id(n))
 }
 return out
})
class Graph {
 constructor(goal,radius,obstacles,stats){
  this.goal=goal;this.radius=radius;this.obstacles=obstacles;this.signature=JSON.stringify(obstacles);this.stats=stats
  this.g=Array(N).fill(Infinity);this.rhs=Array(N).fill(Infinity);this.rhs[goal]=0
  this.queue=new Map();this.edges=new Map();this.start=goal;this.last=goal;this.km=0
  this.queue.set(goal,this.key(goal))
 }
 key(i){const m=Math.min(this.g[i],this.rhs[i]);return [m+jointHeuristic(pose(this.start),pose(i))+this.km,m]}
 edge(a,b){
  const k=Math.min(a,b)*N+Math.max(a,b)
  if(!this.edges.has(k)){
   this.stats.edgeChecks++
   this.edges.set(k,clearEdge(pose(a),pose(b),this.obstacles,this.radius)?1:Infinity)
  }
  return this.edges.get(k)
 }
 update(i){
  if(i!==this.goal)this.rhs[i]=Math.min(...neighbors[i].map(j=>this.edge(i,j)+this.g[j]))
  this.queue.delete(i)
  if(this.g[i]!==this.rhs[i])this.queue.set(i,this.key(i))
 }
 refresh(obstacles){
  const signature=JSON.stringify(obstacles)
  if(signature===this.signature)return
  this.obstacles=obstacles;this.signature=signature
  const changed=new Set()
  // Edges that have never contributed to any rhs computation are evaluated on demand.
  for(const [k,old] of this.edges){
   const a=Math.floor(k/N),b=k%N
   this.stats.edgeChecks++;this.stats.refreshChecks++
   const cost=clearEdge(pose(a),pose(b),obstacles,this.radius)?1:Infinity
   if(old!==cost){this.edges.set(k,cost);changed.add(a);changed.add(b);this.stats.changedEdges++}
  }
  for(const i of changed)this.update(i)
 }
 top(){
  let best=null,key=[Infinity,Infinity]
  for(const [i,k] of this.queue)if(less(k,key)){best=i;key=k}
  return [best,key]
 }
 find(start,obstacles){
  this.km+=jointHeuristic(pose(this.last),pose(start));this.start=start;this.last=start
  this.refresh(obstacles)
  let expanded=0
  while(true){
   const [u,old]=this.top()
   if(!less(old,this.key(start))&&this.rhs[start]===this.g[start])break
   if(u===null)throw Error('Inconsistent incremental queue')
   if(++expanded>100000)throw Error('Incremental search budget exceeded')
   this.stats.expanded++
   if(less(old,this.key(u)))this.queue.set(u,this.key(u))
   else if(this.g[u]>this.rhs[u]){
    this.g[u]=this.rhs[u];this.queue.delete(u)
    for(const p of neighbors[u])this.update(p)
   }else{
    this.g[u]=Infinity;this.update(u)
    for(const p of neighbors[u])this.update(p)
   }
  }
  if(!Number.isFinite(this.g[start]))return null
  const path=[pose(start)];let i=start
  while(i!==this.goal){
   let next=null,best=Infinity
   for(const j of neighbors[i]){
    const cost=this.edge(i,j)+this.g[j]
    if(cost<best){next=j;best=cost}
   }
   if(next===null||!(this.g[next]<this.g[i])||path.length>N)throw Error('Invalid incremental path')
   i=next;path.push(pose(i))
  }
  return {path,expanded}
 }
}
export function createIncrementalPlanner(){
 const graphs=new Map(),stats={calls:0,expanded:0,edgeChecks:0,refreshChecks:0,changedEdges:0,newGraphs:0}
 const search=(start,goal,obstacles,radius=0)=>{
  stats.calls++
  if(!validJoint(start)||!validJoint(goal)||!clearPose(start,obstacles,radius)||!clearPose(goal,obstacles,radius))return null
  const k=id(goal)+':'+radius
  if(!graphs.has(k)){
   graphs.set(k,new Graph(id(goal),radius,obstacles,stats));stats.newGraphs++
  }
  return graphs.get(k).find(id(start),obstacles)
 }
 search.stats=stats;return search
}
