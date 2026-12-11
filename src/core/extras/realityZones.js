import {validRealityPosition,validRealityMotion} from './realitySpace.js'
export const HALL_SHA='2c9ef67e619878cdb85d8f972cc6b1b8a8c76cbd7b4ed1137ac97bbd78785202'
export const HALL_SPAWN=[1,4.5,11]
const min=[-15,-5,-15],max=[15,12,20]
export function validZone(zone){return zone==='apartment'||zone==='hall'}
export function validZonePosition(zone,p){
 if(zone==='apartment')return validRealityPosition(p)
 return zone==='hall'&&Array.isArray(p)&&p.length===3&&p.every((v,i)=>Number.isFinite(v)&&v>=min[i]&&v<=max[i])
}
export function boundHall(p){return p.map((v,i)=>Math.min(max[i],Math.max(min[i],v)))}
export function validZoneMotion(zone,from,to,elapsed){
 if(zone==='apartment')return validRealityMotion(from,to,elapsed)
 return validZonePosition(zone,from)&&validZonePosition(zone,to)&&Number.isFinite(elapsed)&&elapsed>=0&&Math.hypot(...to.map((v,i)=>v-from[i]))<=.2+4*Math.min(elapsed,.5)
}
