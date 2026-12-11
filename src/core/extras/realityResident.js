export const REALITY_GUIDE='reality-guide-01'
export const GUIDE_NAME='Ari [NPC]'
const route=[[-1.4,.4,5.5]]
export function realityResident(){
 return {id:REALITY_GUIDE,type:'player',owner:REALITY_GUIDE,userId:REALITY_GUIDE,name:GUIDE_NAME,rank:0,health:100,position:route[0].slice(),quaternion:[0,0,0,1],enteredAt:Date.now(),npc:true}
}
export function chooseGuideRoute(start,collision){
 // Find a continuous clear segment, not disconnected time-based waypoints.
 let best=start.slice(),length=0
 for(let i=0;i<16;i++){
  const a=i*Math.PI/8
  for(let d=.1;d<=1.5;d+=.1){
   const p=[start[0]+Math.cos(a)*d,start[1],start[2]+Math.sin(a)*d]
   if(!collision.clear(start,p))break
   if(d>length){best=p;length=d}
  }
 }
 return {start:start.slice(),end:best,length}
}
export function guidePose(seconds,route){
 const t=Math.max(0,seconds)%12
 const u=t<5?t/5:t<6?1:t<11?1-(t-6)/5:0
 return route.start.map((v,j)=>v+(route.end[j]-v)*u)
}
// Local deterministic dialogue; no LLM, external tools, web access or private data.
export function answerRealityGuide(question,context={}){
 const q=String(question).trim().toLowerCase().slice(0,240)
 let topic=/controller|gamepad|move|keyboard|walk|look/.test(q)?'controls':/photo|splat|realism|capture|room|apartment|world/.test(q)?'world':/collision|wall|floor|fly|obstacle/.test(q)?'physics':/gpu|fps|slow|performance/.test(q)?'performance':/who|name|ai|human/.test(q)?'identity':null
 if(!topic&&/more|why|how|explain|again/.test(q))topic=context.topic
 const answers={
  controls:'WASD or the left stick moves you. Drag or use the right stick to look around. Q/E changes height. Hold Shift to move faster.',
  world:'This apartment was reconstructed from photographs as Gaussian splats. You can explore it with other visitors; the original capture is credited on screen.',
  physics:'The collision proxy estimates dense captured surfaces. It can miss thin objects or block open gaps, and this preview uses free flight rather than surveyed floors.',
  performance:'Reduce resolution if the frame rate is low. WebGPU is preferred when compatible; WebGL2 is the fallback. Your device renders the scene.',
  identity:'I am Ari, a server-controlled guide. I use a small local dialogue policy and remember your last topic during this connection, not a language model.'
 }
 return {topic:topic||null,body:answers[topic]||'Ask me about movement, the apartment, collisions or graphics performance.'}
}
