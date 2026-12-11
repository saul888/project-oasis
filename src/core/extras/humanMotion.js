// Procedural animation, not motion capture or full-body inverse kinematics.
export const HUMAN_JOINTS=['hips','spine','chest','upperChest','neck','head','leftUpperLeg','rightUpperLeg','leftLowerLeg','rightLowerLeg','leftFoot','rightFoot','leftUpperArm','rightUpperArm','leftLowerArm','rightLowerArm','leftHand','rightHand']
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v))
const mix=(a,b,t)=>a+(b-a)*t
const smooth=(dt,rate)=>1-Math.exp(-dt*rate)
const wrap=a=>((a+180)%360+360)%360-180
const RAD=Math.PI/180
export function createHumanMotion(yaw=0){return {yaw,speed:0,phase:0,age:0,air:0,gazeYaw:0,gazePitch:0,run:0}}
export function updateHumanMotion(state,{dt,velocity=[0,0,0],grounded=true,lookYaw=null,lookPitch=0}){
 dt=clamp(Number.isFinite(dt)?dt:0,0,.1)
 const speed=clamp(Math.hypot(velocity[0],velocity[2])||0,0,4)
 const alpha=smooth(dt,7)
 state.speed=mix(state.speed,speed,alpha)
 if(speed>.065)state.yaw+=wrap(Math.atan2(velocity[0],velocity[2])/RAD-state.yaw)*smooth(dt,10)
 state.yaw=wrap(state.yaw)
 state.run=mix(state.run,clamp((state.speed-1.45)/1.35,0,1),alpha)
 state.air=mix(state.air,grounded?0:1,smooth(dt,9))
 state.age+=dt
 // Distance-driven phase keeps the stride rate tied to travel, with a longer running stride.
 const stepLength=mix(.58,.92,state.run)
 state.phase=(state.phase+dt*state.speed*Math.PI/stepLength)%(2*Math.PI)
 const walk=clamp(state.speed/.55,0,1)*(1-state.air)
 const gaze=Number.isFinite(lookYaw)?clamp(wrap(lookYaw-state.yaw),-50,50):0
 state.gazeYaw=mix(state.gazeYaw,gaze,smooth(dt,5))
 state.gazePitch=mix(state.gazePitch,clamp(lookPitch||0,-22,22),smooth(dt,5))
 const s=Math.sin(state.phase),c=Math.cos(state.phase),breath=Math.sin(state.age*2.1)
 const angles={
  hips:[mix(1,7,state.run)*walk,2.8*s*walk,2.2*c*walk],
  spine:[-2.5*state.run*walk+breath*.6,-3.5*s*walk,-2*c*walk],
  chest:[breath*.9,-2.5*s*walk,0],
  upperChest:[breath*.4,0,0],
  neck:[state.gazePitch*.35,state.gazeYaw*.35,0],
  head:[state.gazePitch*.65,state.gazeYaw*.65,-c*.8*walk]
 }
 for(const [side,offset] of [['left',0],['right',Math.PI]]){
  const p=state.phase+offset,cycle=Math.sin(p),swing=Math.max(0,cycle)
  angles[side+'UpperLeg']=[-cycle*mix(24,40,state.run)*walk-15*state.air,0,0]
  angles[side+'LowerLeg']=[(6+mix(35,56,state.run)*swing)*walk+25*state.air,0,0]
  angles[side+'Foot']=[(-8*cycle-12*swing)*walk-8*state.air,0,0]
  angles[side+'UpperArm']=[cycle*mix(16,28,state.run)*walk-12*state.air,0,0]
  angles[side+'LowerArm']=[-(9+state.run*36)*walk-10*state.air,0,0]
  angles[side+'Hand']=[-2*cycle*walk,0,0]
 }
 return {angles,yaw:state.yaw,speed:state.speed,mode:state.air>.5?'airborne':state.speed<.08?'idle':state.run>.5?'run':'walk',bob:(1-Math.cos(2*state.phase))*.009*walk+breath*.002}
}
