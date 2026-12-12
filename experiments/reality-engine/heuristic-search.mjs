// Exact A* baseline on the existing discrete joint graph; no simulator truth.
import {validJoint,clearPose,clearEdge} from './manipulation.mjs'
const key=q=>q.join(',')
export function jointHeuristic(a,b){
 const dy=Math.abs(a[0]-b[0])
 return Math.min(dy,12-dy)+Math.abs(a[1]-b[1])+Math.abs(a[2]-b[2])
}
export function aStarSearch(start,goal,obstacles,radius=0,stats=null){
 if(stats)stats.calls++
 if(!validJoint(start)||!validJoint(goal)||!clearPose(start,obstacles,radius)||!clearPose(goal,obstacles,radius))return null
 const first=key(start),last=key(goal),open=[{q:start.slice(),g:0,h:jointHeuristic(start,goal)}],best=new Map([[first,0]]),prev=new Map([[first,null]])
 let expanded=0
 while(open.length){
  // Small bounded graph (588 states); simple deterministic priority queue.
  open.sort((a,b)=>(b.g+b.h)-(a.g+a.h)||b.h-a.h||key(b.q).localeCompare(key(a.q)))
  const {q,g}=open.pop(),k=key(q)
  if(g!==best.get(k))continue
  expanded++;if(stats)stats.expanded++
  if(k===last){
   const path=[];for(let n=k;n!==null;n=prev.get(n))path.push(n.split(',').map(Number))
   return {path:path.reverse(),expanded}
  }
  for(let axis=0;axis<3;axis++)for(const delta of [-1,1]){
   const n=q.slice();n[axis]+=delta;if(axis===0)n[0]=(n[0]+12)%12
   if(!validJoint(n)||g+1>=(best.get(key(n))??Infinity))continue
   if(stats)stats.edgeChecks++
   if(!clearEdge(q,n,obstacles,radius))continue
   best.set(key(n),g+1);prev.set(key(n),k);open.push({q:n,g:g+1,h:jointHeuristic(n,goal)})
  }
 }
 return null
}
