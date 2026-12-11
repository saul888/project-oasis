// Deterministic offline resident policy. No network, tools, secrets or generated code.
export const RESIDENT_ID='oasis-guide-01'
export const RESIDENT_NAME='Ari [NPC]'
const route=[[-2,0.1,3],[-2,0.1,-5],[2,0.1,-5],[2,0.1,3]]
export function makeResident(){
  return {id:RESIDENT_ID,type:'player',owner:'oasis-resident',userId:RESIDENT_ID,name:RESIDENT_NAME,rank:0,health:100,position:route[0].slice(),quaternion:[0,0,0,1],enteredAt:Date.now(),npc:true}
}
export function residentPose(seconds){
  const t=Math.max(0,Number.isFinite(seconds)?seconds:0)%32
  const i=Math.floor(t/8)
  const a=route[i],b=route[(i+1)%route.length]
  const u=Math.min((t%8)/6,1)
  const yaw=Math.atan2(a[0]-b[0],a[2]-b[2])
  return {id:RESIDENT_ID,p:a.map((v,j)=>v+(b[j]-v)*u),q:[0,Math.sin(yaw/2),0,Math.cos(yaw/2)],m:u<1?1:0,a:u<1?[0,0,-1]:[0,0,0]}
}
export function guideReply(input){
  const s=String(input||'').trim().toLowerCase().slice(0,180)
  if(/controller|gamepad|move|controls|keyboard/.test(s))return 'Use WASD or the left stick to move. Use the right stick to look around. Press A or Cross to jump.'
  if(/where|place|world|explore|courtyard/.test(s))return 'Welcome to Genesis courtyard. Explore the paths and garden. The buildings are currently exterior previews.'
  if(/who|name|human|real|ai/.test(s))return 'I am Ari, a simulated resident. My current dialogue and patrol run locally without a language model.'
  return 'Welcome to OASIS! Ask me about controls, the courtyard or who I am.'
}
