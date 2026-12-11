export {HUMAN_JOINTS,createHumanMotion,updateHumanMotion} from '../../src/core/extras/humanMotion.js'
import {readPacket,writePacket} from '../../src/core/packets.js'
import {boundRealityPosition,validRealityPosition,REALITY_SPAWN,createRealityCollision} from '../../src/core/extras/realitySpace.js'
export {boundRealityPosition,REALITY_SPAWN,createRealityCollision}
export {createWalker,findWalkingSpawn,safeCameraOffset,graphicsScale} from '../../src/core/extras/realityWalk.js'
import {validZonePosition,boundHall,HALL_SPAWN} from '../../src/core/extras/realityZones.js'
export {boundHall,HALL_SPAWN}
export function connectReality({onCorrection,onPlayers,onStatus,onGuide,onTask,onWorkbench,zone='apartment'}){
 const peers=new Map()
 let id=null,lastSend=0,closed=false
 const url=new URL('/ws',location.href)
 url.protocol=location.protocol==='https:'?'wss:':'ws:'
 url.searchParams.set('zone',zone)
 const ws=new WebSocket(url)
 ws.binaryType='arraybuffer'
 const emit=()=>onPlayers([...peers.values()])
 const add=p=>{
  if(p?.type==='player'&&p.id!==id&&validZonePosition(zone,p.position))
   peers.set(p.id,{id:p.id,name:String(p.name||'Visitor').slice(0,80),position:p.position.slice()})
 }
 ws.addEventListener('message',e=>{
  if(!(e.data instanceof ArrayBuffer))return
  const [method,data]=readPacket(new Uint8Array(e.data))
  if(method==='onSnapshot'){
   if(data.zone!==zone){ws.close();return}
   id=data.id;peers.clear()
   for(const p of data.entities||[])add(p)
   const self=data.entities?.find(p=>p.id===id)
   if(self&&validZonePosition(zone,self.position))onCorrection(self.position)
   if(zone==='apartment'&&data.workbench)onWorkbench?.(data.workbench)
   onStatus('Connected to private multiplayer realm');emit()
  }else if(method==='onChatAdded'&&data?.fromId==='reality-guide-01'){if(data.taskEvidence)onTask?.(data.taskEvidence,String(data.body).slice(0,500));else onGuide?.(String(data.body).slice(0,500))}
  else if(method==='onRealityWorkbench'&&zone==='apartment'){onWorkbench?.(data)}
  else if(method==='onEntityAdded'){add(data);emit()}
  else if(method==='onEntityModified'&&validZonePosition(zone,data?.p)){
   if(data.id===id)onCorrection(data.p)
   else if(peers.has(data.id)){peers.get(data.id).position=data.p.slice();emit()}
  }else if(method==='onEntityRemoved'){peers.delete(data);emit()}
 })
 ws.addEventListener('error',()=>onStatus('Connection error — local preview only'))
 ws.addEventListener('close',()=>{closed=true;id=null;peers.clear();emit();onStatus('Disconnected — reload to reconnect')})
 return {
  send(p){const now=performance.now();if(closed||!id||ws.readyState!==WebSocket.OPEN||now-lastSend<100||ws.bufferedAmount>8192||!validZonePosition(zone,p))return;lastSend=now;ws.send(writePacket('entityModified',{id,p}))},
  workbench(instruction){if(id&&ws.readyState===WebSocket.OPEN&&typeof instruction==='string'&&instruction.trim()&&instruction.length<=120){ws.send(writePacket('command',{args:['workbench',instruction.trim()]}));return true}return false},
  task(instruction){if(id&&ws.readyState===WebSocket.OPEN&&typeof instruction==='string'&&instruction.trim()&&instruction.length<=120){ws.send(writePacket('command',{args:['task',instruction.trim()]}));return true}return false},
  ask(question){if(id&&ws.readyState===WebSocket.OPEN&&typeof question==='string'&&question.trim()&&question.length<=180)ws.send(writePacket('command',{args:['guide',question.trim()]}))},
  close(){return new Promise(resolve=>{if(ws.readyState===WebSocket.CLOSED){resolve();return}const timer=setTimeout(resolve,1500);ws.addEventListener('close',()=>{clearTimeout(timer);resolve()},{once:true});ws.close()})},
  state(){return {connected:!!id,id,zone,peers:[...peers.values()].map(p=>({...p,position:p.position.slice()}))}}
 }
}
