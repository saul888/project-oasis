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
