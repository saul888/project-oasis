// Provisional flat walking plane aligned to the original camera spawn.
// This is not a measured apartment floor. Keep flight available for diagnostics.
export const EYE_HEIGHT=1.55
export const PREVIEW_FLOOR=-1.15
export const GROUND_EYE=PREVIEW_FLOOR+EYE_HEIGHT
const bodyOffsets=[0,-.42,-.84,-1.26]
export function bodyClear(collision,from,to){
 return bodyOffsets.every(y=>collision.clear([from[0],from[1]+y,from[2]],[to[0],to[1]+y,to[2]]))
}
// Search near the photographed starting viewpoint for a full-body-clear spawn.
// Require room to walk toward the capture and jump, not merely a clear camera centre.
export function findWalkingSpawn(collision,preferred){
 const candidates=[]
 for(let dx=-12;dx<=12;dx++)for(let dz=-12;dz<=12;dz++){
  const p=[preferred[0]+dx*.25,GROUND_EYE,preferred[2]+dz*.25]
  const distance=Math.hypot(p[0],p[2])
  if(distance<.1)continue
  const forward=[p[0]-.75*p[0]/distance,p[1],p[2]-.75*p[2]/distance]
  if(!bodyClear(collision,p,forward)||!bodyClear(collision,p,[p[0],p[1]+.5,p[2]])||!bodyClear(collision,forward,[forward[0],forward[1]+.5,forward[2]]))continue
  candidates.push({p,score:dx*dx+dz*dz})
 }
 candidates.sort((a,b)=>a.score-b.score)
 return candidates[0]?.p||null
}
export function createWalker(collision,spawn){
 const initial=[spawn[0],GROUND_EYE,spawn[2]]
 if(!bodyClear(collision,initial,initial))return null
 let p=initial,vy=0,grounded=true,jumpWas=false
 return {
  position:()=>p.slice(),
  grounded:()=>grounded,
  correct(next){
   p=next.slice();vy=0;grounded=p[1]<=GROUND_EYE+1e-5
  },
  step({x,z,jump=false,run=false,dt}){
   dt=Math.min(.1,Math.max(0,Number.isFinite(dt)?dt:0))
   x=Number.isFinite(x)?x:0;z=Number.isFinite(z)?z:0
   const length=Math.max(1,Math.hypot(x,z)),speed=run?3:1.5
   if(jump&&!jumpWas&&grounded){vy=3.2;grounded=false}
   jumpWas=jump
   // Small fixed substeps avoid tunneling even with a slow renderer.
   const n=Math.max(1,Math.ceil(dt/(1/60))),h=dt/n
   for(let i=0;i<n;i++){
    for(const [axis,v] of [[0,x],[2,z]]){
     const next=p.slice();next[axis]+=v/length*speed*h
     if(bodyClear(collision,p,next))p=next
    }
    vy-=9.8*h
    const next=p.slice();next[1]=Math.max(GROUND_EYE,p[1]+vy*h)
    if(bodyClear(collision,p,next)){
      p=next;grounded=p[1]<=GROUND_EYE+1e-5
      if(grounded)vy=0
    }else{
      grounded=vy<0;vy=0
    }
   }
   return p.slice()
  }
 }
}
export function safeCameraOffset(collision,eye,desired){
 // Stop a third-person camera before crossing an occupied voxel.
 let best=eye.slice()
 for(let i=1;i<=20;i++){
  const next=eye.map((v,j)=>v+(desired[j]-v)*i/20)
  if(!collision.clear(best,next))break
  best=next
 }
 return best
}
export function graphicsScale(scale,fps,slowWindows,fastWindows){
 if(!Number.isFinite(fps)||fps<=0)return scale
 if(slowWindows>=2&&fps<24)return Math.max(.5,Math.round((scale-.15)*100)/100)
 if(fastWindows>=5&&fps>50)return Math.min(1,Math.round((scale+.1)*100)/100)
 return scale
}
