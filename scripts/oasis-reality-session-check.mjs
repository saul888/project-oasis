import assert from 'node:assert/strict'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
import {readPacket,writePacket} from '../src/core/packets.js'
import {createWalker,findWalkingSpawn,bodyClear,safeCameraOffset,graphicsScale} from '../src/core/extras/realityWalk.js'
import {REALITY_SPAWN,validRealityMotion,validRealityPosition,createRealityCollision} from '../src/core/extras/realitySpace.js'
const sleep=ms=>new Promise(r=>setTimeout(r,ms))
const {chromium}=await import(pathToFileURL(path.join(process.env.OASIS_PLAYWRIGHT_DIR,'node_modules/playwright/index.mjs')).href)
assert.equal(validRealityPosition([NaN,0,0]),false)
assert.equal(validRealityMotion(REALITY_SPAWN,[0,0,0],.1),false)
assert.equal(validRealityMotion(REALITY_SPAWN,[-3.8,.4,7],.1),true)
const empty=createRealityCollision({version:1,step:.25,origin:[-5,-2,-5],dims:[40,20,56],occupied:[]})
const simulation=createWalker(empty,REALITY_SPAWN)
assert.ok(simulation)
for(let i=0;i<12;i++)simulation.step({x:0,z:0,jump:true,dt:1/60})
assert.ok(simulation.position()[1]>.7)
for(let i=0;i<90;i++)simulation.step({x:0,z:0,jump:false,dt:1/60})
assert.ok(simulation.grounded()&&Math.abs(simulation.position()[1]-.4)<1e-6)
const obstacle=createRealityCollision({version:1,step:.25,origin:[-5,-2,-5],dims:[40,20,56],occupied:[(10*20+9)*56+48]})
assert.equal(bodyClear(obstacle,[-3.8,.4,7.2],[-2,.4,7.2]),false)
assert.ok(safeCameraOffset(obstacle,[-3.8,.4,7.2],[-2,.4,7.2])[0]<-2.5)
assert.equal(graphicsScale(1,15,2,0),.85)
assert.equal(graphicsScale(.5,15,2,0),.5)
assert.equal(graphicsScale(.5,60,0,5),.6)
console.log('PASS fixed-substep gravity, jump, body sweep, camera clipping and bounded adaptive quality')
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']})
let peer
try{
 const page=await browser.newPage({viewport:{width:640,height:360}})
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 await page.goto('http://127.0.0.1:3000/reality/?session=1&backend=webgl&mode=walk&auto=0',{waitUntil:'domcontentloaded'})
 await page.waitForFunction(()=>window.__realityLab?.ready&&window.__realityLab.session()?.connected,{timeout:180000})
 const grid=await (await fetch('http://127.0.0.1:3000/reality/collision.json')).json()
 const collision=createRealityCollision(grid)
 assert.ok(collision.count>100)
 assert.ok(!collision.hit(REALITY_SPAWN))
 const spawn=findWalkingSpawn(collision,REALITY_SPAWN)
 assert.ok(spawn&&bodyClear(collision,spawn,spawn))
 console.log('PASS body-clear walking spawn '+JSON.stringify(spawn))
 const [x,y,z]=[Math.floor(grid.occupied[0]/(20*56)),Math.floor(grid.occupied[0]/56)%20,grid.occupied[0]%56]
 assert.ok(collision.hit([grid.origin[0]+(x+.5)*grid.step,grid.origin[1]+(y+.5)*grid.step,grid.origin[2]+(z+.5)*grid.step]))
 assert.equal(await page.evaluate(()=>window.__realityLab.collisionCells()),collision.count)
 console.log('PASS matching real capture-derived collision grid in browser and server')
 await page.waitForFunction(()=>window.__realityLab.avatars().some(a=>a.id==='reality-guide-01'&&a.joints>=6),{},{timeout:60000})
 console.log('PASS real skinned guide model instantiated with six animation joints')
 await page.locator('#question').fill('How do I use a gamepad?')
 await page.locator('#guide button[type="submit"]').click()
 await page.waitForFunction(()=>document.getElementById('answer').textContent.includes('left stick'))
 console.log('PASS interactive local guide dialogue')
 assert.equal(await page.evaluate(()=>window.__realityLab.walk().enabled),true,'Provisional grounded spawn must be clear')
 const self=await page.evaluate(()=>window.__realityLab.session())
 assert.ok(self.id)
 const cookie=(await page.context().cookies()).find(c=>c.name==='oasis_reality')
 assert.ok(cookie?.httpOnly&&cookie.sameSite==='Strict')
 assert.ok(!(await page.evaluate(()=>document.cookie)).includes('oasis_reality='))
 console.log('PASS persistent identity cookie protected from client scripts')
 const messages=[]
 peer=new WebSocket('ws://127.0.0.1:3000/ws')
 peer.binaryType='arraybuffer'
 peer.addEventListener('message',e=>messages.push(readPacket(Buffer.from(e.data))))
 async function next(method,check=()=>true){
   for(let i=0;i<400;i++){const n=messages.findIndex(([m,d])=>m===method&&check(d));if(n>=0)return messages.splice(n,1)[0][1];await sleep(25)}
   throw Error('Missing '+method)
 }
 const snapshot=await next('onSnapshot')
 assert.notEqual(snapshot.id,self.id)
 assert.ok(snapshot.entities.some(e=>e.id===self.id))
 assert.ok(snapshot.entities.some(e=>e.id==='reality-guide-01'&&e.npc===true))
 const guideStart=snapshot.entities.find(e=>e.id==='reality-guide-01').position
 await next('onEntityModified',d=>d.id==='reality-guide-01'&&validRealityPosition(d.p)&&Math.hypot(...d.p.map((v,i)=>v-guideStart[i]))>.02)
 console.log('PASS server-controlled resident patrol')
 const distance=Math.hypot(spawn[0],spawn[2])
 const peerTarget=[spawn[0]-.2*spawn[0]/distance,spawn[1],spawn[2]-.2*spawn[2]/distance]
 peer.send(writePacket('entityModified',{id:snapshot.id,p:peerTarget}))
 await page.waitForFunction(({id,target})=>window.__realityLab.session()?.peers.some(p=>p.id===id&&p.position.every((v,i)=>Math.abs(v-target[i])<.001)),{id:snapshot.id,target:peerTarget},{timeout:60000})
 console.log('PASS browser receives synchronized position from second Hyperfy session')
 // An invalid jump must be corrected to the last accepted position.
 await sleep(200)
 peer.send(writePacket('entityModified',{id:snapshot.id,p:[100,0,100]}))
 const corrected=await next('onEntityModified',d=>d.id===snapshot.id)
 assert.deepEqual(corrected.p,peerTarget)
 peer.send(writePacket('entityModified',{id:self.id,p:[1,0,1]}))
 peer.send(writePacket('ping',42))
 await next('onPong',d=>d===42)
 const unchanged=await page.evaluate(()=>window.__realityLab.position())
 assert.ok(Math.hypot(...unchanged.map((v,i)=>v-spawn[i]))<.001)
 console.log('PASS server rejects out-of-bounds and forged movement')
 await page.locator('#scene').click({position:{x:600,y:180}})
 assert.equal(await page.evaluate(()=>document.activeElement.id),'scene')
 await page.keyboard.down('KeyW')
 try{await next('onEntityModified',d=>d.id===self.id&&Math.hypot(...d.p.map((v,i)=>v-spawn[i]))>.1)}
 finally{await page.keyboard.up('KeyW')}
 console.log('PASS actual grounded keyboard motion synchronizes to remote peer')
 await page.keyboard.down('Space')
 try{await page.waitForFunction(()=>window.__realityLab.position()[1]>.48,undefined,{timeout:60000})}
 finally{await page.keyboard.up('Space')}
 await page.waitForFunction(()=>window.__realityLab.walk().grounded&&Math.abs(window.__realityLab.position()[1]-.4)<.005,undefined,{timeout:60000})
 console.log('PASS grounded browser jump and gravity return to provisional floor')
 await page.locator('#view').click()
 await page.waitForFunction(()=>window.__realityLab.walk().third&&window.__realityLab.avatars().some(a=>a.id===window.__realityLab.session().id&&a.joints>=6),undefined,{timeout:60000})
 console.log('PASS third-person camera creates the local skinned avatar')
 await page.screenshot({timeout:90000,path:'world-reality-lab/reality-session.png'})
 const human=await fetch('http://127.0.0.1:3000/reality/human.glb')
 assert.equal(human.status,200)
 assert.ok((await human.arrayBuffer()).byteLength>1000000)
 console.log('PASS licensed humanoid GLB served')
 peer.close()
 await page.waitForFunction(id=>!window.__realityLab.session()?.peers.some(p=>p.id===id),snapshot.id,{timeout:60000})
 assert.deepEqual(errors,[])
 const forbidden=await fetch('http://127.0.0.1:3000/reality/db.sqlite')
 assert.equal(forbidden.status,404)
 console.log('PASS disconnect cleanup and private database not served')
 // Connect a hall visitor while the browser is still in the apartment.
 const hallPeer=new WebSocket('ws://127.0.0.1:3000/ws?zone=hall')
 hallPeer.binaryType='arraybuffer'
 const hallMessages=[]
 hallPeer.addEventListener('message',e=>hallMessages.push(readPacket(Buffer.from(e.data))))
 async function hallNext(method,check=()=>true){
   for(let i=0;i<400;i++){const n=hallMessages.findIndex(([m,d])=>m===method&&check(d));if(n>=0)return hallMessages.splice(n,1)[0][1];await sleep(25)}
   throw Error('Missing hall '+method)
 }
 try{
   const hs=await hallNext('onSnapshot')
   assert.equal(hs.zone,'hall')
   assert.deepEqual(hs.entities.map(e=>e.id),[hs.id])
   assert.ok(!(await page.evaluate(id=>window.__realityLab.session().peers.some(p=>p.id===id),hs.id)))
   hallPeer.send(writePacket('entityModified',{id:hs.id,p:[1,4.5,10.8]}))
   hallPeer.send(writePacket('ping',912))
   await hallNext('onPong',d=>d===912)
   assert.ok(!(await page.evaluate(id=>window.__realityLab.session().peers.some(p=>p.id===id),hs.id)))
   console.log('PASS hall snapshot and movement isolated from apartment')
   await page.locator('#destination').click()
   await page.waitForFunction(()=>window.__realityLab?.destination==='hall'&&window.__realityLab.session()?.connected,undefined,{timeout:180000})
   const visitor=await page.evaluate(()=>window.__realityLab.session())
   assert.equal(visitor.zone,'hall')
   assert.equal(visitor.id,self.id,'Visitor identity must survive travel')
   assert.ok(visitor.peers.some(p=>p.id===hs.id))
   assert.ok(!visitor.peers.some(p=>p.id==='reality-guide-01'||p.id===self.id))
   await hallNext('onEntityAdded',d=>d.id===visitor.id)
   await sleep(200)
   hallPeer.send(writePacket('entityModified',{id:hs.id,p:[1,4.5,10.6]}))
   await page.waitForFunction(id=>window.__realityLab.session().peers.some(p=>p.id===id&&Math.abs(p.position[2]-10.6)<.001),hs.id,{timeout:60000})
   console.log('PASS browser travels to hall and synchronizes with hall visitor')
   await page.locator('#destination').click()
   await page.waitForFunction(()=>window.__realityLab?.destination==='apartment'&&window.__realityLab.session()?.connected,undefined,{timeout:180000})
   assert.ok(!(await page.evaluate(id=>window.__realityLab.session().peers.some(p=>p.id===id),hs.id)))
   await hallNext('onEntityRemoved',d=>d===visitor.id)
   assert.equal(await page.evaluate(()=>window.__realityLab.session().id),self.id)
   console.log('PASS return to apartment removes hall presence and preserves visitor identity')
 }finally{hallPeer.close()}
 // Exercise actual server-side worker through the existing guide form.
 await page.setViewportSize({width:1000,height:760})
 async function requestTask(instruction,prefix='task'){
   await page.locator('#question').fill(prefix+': '+instruction)
   await page.locator('#guide button[type="submit"]').click()
   await page.waitForFunction(()=>!document.getElementById('answer').textContent.includes('checking the research chamber'),undefined,{timeout:20000})
   return await page.locator('#answer').textContent()
 }
 let evidence=null
 for(let i=0;i<4;i++){
   const response=await requestTask('Move the cube to the goal')
   assert.match(response,/Research chamber:/)
   await page.locator('#task-evidence').click()
   evidence=JSON.parse(await page.locator('#task-summary').textContent())
   assert.equal(evidence.stored,true)
   assert.ok(evidence.experienceCount>=1)
   if(evidence.result.success)break
   await page.locator('#task-close').click()
   await sleep(2200)
 }
 assert.ok(evidence.result.success&&evidence.result.placed)
 assert.ok(evidence.result.replans>=1)
 assert.ok(evidence.events.some(e=>e.type==='replan'))
 await page.screenshot({timeout:90000,path:'world-reality-lab/reality-task.png'})
 await page.locator('#task-close').click()
 const saved=evidence.experienceCount
 await page.reload()
 await page.waitForFunction(()=>window.__realityLab?.session()?.connected,undefined,{timeout:180000})
 assert.equal(await page.evaluate(()=>window.__realityLab.session().id),self.id)
 await sleep(2200)
 assert.match(await requestTask('Move the cube to the goal'),/Research chamber:/)
 await page.locator('#task-evidence').click()
 const nextEvidence=JSON.parse(await page.locator('#task-summary').textContent())
 assert.equal(nextEvidence.experienceCount,saved+1)
 await page.locator('#task-close').click()
 await sleep(2200)
 assert.match(await requestTask('delete the world'),/Use: Move the sphere/)
 assert.equal(await page.locator('#task-evidence').isVisible(),false)
 assert.deepEqual(errors,[])
 console.log('PASS integrated resident worker, validated task trace, database memory across reconnect and bounded command refusal')
 // The shared workbench is a versioned scene, not the private experiment.
 let before=await page.evaluate(()=>window.__realityLab.workbench())
 assert.ok(before&&before.cargo.length===3)
 assert.equal(before.rendered,6,'Shared workbench must instantiate six scene meshes')
 const observer=new WebSocket('ws://127.0.0.1:3000/ws?zone=apartment')
 observer.binaryType='arraybuffer'
 const observed=[]
 observer.addEventListener('message',e=>observed.push(readPacket(Buffer.from(e.data))))
 async function observerNext(method,predicate=()=>true){
  for(let i=0;i<800;i++){const n=observed.findIndex(([m,d])=>m===method&&predicate(d));if(n>=0)return observed.splice(n,1)[0][1];await sleep(25)}
  throw Error('Missing observer '+method)
 }
 try{
  const snap=await observerNext('onSnapshot')
  assert.equal(snap.workbench.version,before.version)
  assert.equal(snap.workbench.coefficient,undefined)
  observer.send(writePacket('realityWorkbench',{version:99999,cargo:[]}))
  observer.send(writePacket('ping',777))
  await observerNext('onPong',d=>d===777)
  assert.equal(await page.evaluate(()=>window.__realityLab.workbench().version),before.version)
  let after=null
  for(let i=0;i<4;i++){
   await sleep(2300)
   await requestTask('Move the cube to the goal','workbench')
   after=await page.evaluate(()=>window.__realityLab.workbench())
   if(after.completed)break
   assert.equal(after.version,before.version,'Declined tasks must not commit world changes')
   await sleep(2300)
   assert.match(await requestTask('reset','workbench'),/Shared workbench reset/)
   before=await page.evaluate(()=>window.__realityLab.workbench())
  }
  assert.ok(after?.completed)
  assert.equal(after.version,before.version+1)
  const committed=await observerNext('onRealityWorkbench',d=>d.version===after.version)
  assert.equal(committed.completed,true)
  assert.deepEqual(committed.cargo,after.cargo)
  assert.ok(Math.hypot(...after.cargo.find(o=>o.shape==='cube').center.map((x,i)=>x-after.goal.center[i]))<.08)
  assert.equal(after.rendered,6)
  await page.reload()
  await page.waitForFunction(v=>window.__realityLab?.workbench()?.version===v,after.version,{timeout:180000})
  assert.deepEqual(await page.evaluate(()=>window.__realityLab.workbench()),after)
  console.log('PASS server-authoritative shared object placement, observer synchronization, spoof rejection and reconnect persistence')
 }finally{observer.close()}
}finally{peer?.close();await browser.close()}
