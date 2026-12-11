// These are conservative exploration limits, not a measured apartment collision mesh.
// Coordinates match the first verified capture camera. Real room collisions require calibration.
export const REALITY_WORLD = 'world-reality-session'
export const REALITY_SPAWN = [-3.8, .4, 7.2]
export const REALITY_MIN = [-5, -2, -5]
export const REALITY_MAX = [5, 3, 9]
export function validRealityPosition(p){
  return Array.isArray(p)&&p.length===3&&p.every((v,i)=>Number.isFinite(v)&&v>=REALITY_MIN[i]&&v<=REALITY_MAX[i])
}
export function boundRealityPosition(p){
  return p.map((v,i)=>Math.min(REALITY_MAX[i],Math.max(REALITY_MIN[i],v)))
}
export function validRealityMotion(previous,next,elapsed){
  if(!validRealityPosition(previous)||!validRealityPosition(next)||!Number.isFinite(elapsed)||elapsed<0)return false
  // 3 m/s sprint plus tolerance for tick/network jitter, capped to prevent long-idle teleports.
  return Math.hypot(...next.map((v,i)=>v-previous[i]))<=.2+4*Math.min(elapsed,.5)
}

export function createRealityCollision(doc){
  if(doc?.version!==1||doc.step!==.25||JSON.stringify(doc.origin)!=='[-5,-2,-5]'||JSON.stringify(doc.dims)!=='[40,20,56]'||!Array.isArray(doc.occupied)||doc.occupied.length>44800||!doc.occupied.every(v=>Number.isInteger(v)&&v>=0&&v<44800))throw Error('Invalid captured collision proxy')
  const cells=new Set(doc.occupied)
  const hit=p=>{
    if(!validRealityPosition(p))return true
    // Conservative camera sphere. Boundaries are checked for its centre.
    for(const offset of [[0,0,0],[.16,0,0],[-.16,0,0],[0,.16,0],[0,-.16,0],[0,0,.16],[0,0,-.16]]){
      const a=p.map((v,i)=>Math.floor((v+offset[i]-doc.origin[i])/doc.step))
      if(a.some((v,i)=>v<0||v>=doc.dims[i]))continue
      if(cells.has((a[0]*doc.dims[1]+a[1])*doc.dims[2]+a[2]))return true
    }
    return false
  }
  const clear=(from,to)=>{
    if(!validRealityPosition(from)||!validRealityPosition(to))return false
    const count=Math.max(1,Math.ceil(Math.hypot(...to.map((v,i)=>v-from[i]))/.08))
    for(let i=0;i<=count;i++)if(hit(from.map((v,j)=>v+(to[j]-v)*i/count)))return false
    return true
  }
  const slide=(from,to)=>{
    const out=from.slice()
    for(const axis of [0,2,1]){
      const next=out.slice();next[axis]=boundRealityPosition(to)[axis]
      if(clear(out,next))out[axis]=next[axis]
    }
    return out
  }
  return {hit,clear,slide,count:cells.size}
}

// Small non-solid research model: check a bounded envelope against the capture proxy.
// This is an approximate visual placement, not a surveyed or physical work surface.
export const WORKBENCH_SCALE=.12
export function findWorkbenchAnchor(collision,spawn){
 const candidates=[]
 for(let x=-4.5;x<=4.5;x+=.25)for(let z=-4.5;z<=8.5;z+=.25){
  const d=Math.hypot(x-spawn[0],z-spawn[2]);if(d>=.9&&d<=5)candidates.push({p:[x,spawn[1]-.25,z],d})
 }
 candidates.sort((a,b)=>a.d-b.d)
 for(const {p} of candidates){
  let clear=true
  for(const dx of [-.4,-.2,0,.2,.4])for(const dz of [-.4,-.2,0,.2,.4])for(const dy of [-.04,.1,.25,.4,.55])if(collision.hit([p[0]+dx,p[1]+dy,p[2]+dz]))clear=false
  if(clear)return p
 }
 return null
}
