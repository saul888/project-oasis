import assert from 'node:assert/strict'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
import {readPacket,writePacket} from '../src/core/packets.js'
import {REALITY_SPAWN,validRealityMotion,validRealityPosition,createRealityCollision} from '../src/core/extras/realitySpace.js'
const sleep=ms=>new Promise(r=>setTimeout(r,ms))
const {chromium}=await import(pathToFileURL(path.join(process.env.OASIS_PLAYWRIGHT_DIR,'node_modules/playwright/index.mjs')).href)
assert.equal(validRealityPosition([NaN,0,0]),false)
assert.equal(validRealityMotion(REALITY_SPAWN,[0,0,0],.1),false)
assert.equal(validRealityMotion(REALITY_SPAWN,[-3.8,.4,7],.1),true)
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']})
let peer
try{
 const page=await browser.newPage({viewport:{width:640,height:360}})
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 await page.goto('http://127.0.0.1:3000/reality/?session=1&backend=webgl',{waitUntil:'domcontentloaded'})
 await page.waitForFunction(()=>window.__realityLab?.ready&&window.__realityLab.session()?.connected,{timeout:180000})
 const grid=await (await fetch('http://127.0.0.1:3000/reality/collision.json')).json()
 const collision=createRealityCollision(grid)
 assert.ok(collision.count>100)
 assert.ok(!collision.hit(REALITY_SPAWN))
 const [x,y,z]=[Math.floor(grid.occupied[0]/(20*56)),Math.floor(grid.occupied[0]/56)%20,grid.occupied[0]%56]
 assert.ok(collision.hit([grid.origin[0]+(x+.5)*grid.step,grid.origin[1]+(y+.5)*grid.step,grid.origin[2]+(z+.5)*grid.step]))
 assert.equal(await page.evaluate(()=>window.__realityLab.collisionCells()),collision.count)
 console.log('PASS matching real capture-derived collision grid in browser and server')
 await page.waitForFunction(()=>window.__realityLab.avatars().some(a=>a.id==='reality-guide-01'&&a.joints>=6&&a.enabled),{},{timeout:60000})
 console.log('PASS real skinned guide model instantiated with six animation joints')
 await page.locator('#question').fill('How do I use a gamepad?')
 await page.locator('#guide button[type="submit"]').click()
 await page.waitForFunction(()=>document.getElementById('answer').textContent.includes('left stick'))
 console.log('PASS interactive local guide dialogue')
 const self=await page.evaluate(()=>window.__realityLab.session())
 assert.ok(self.id)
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
 await next('onEntityModified',d=>d.id==='reality-guide-01'&&validRealityPosition(d.p))
 console.log('PASS server-controlled resident patrol')
 peer.send(writePacket('entityModified',{id:snapshot.id,p:[-3.8,.4,7]}))
 await page.waitForFunction(id=>window.__realityLab.session()?.peers.some(p=>p.id===id&&Math.abs(p.position[2]-7)<.001),snapshot.id,{timeout:60000})
 console.log('PASS browser receives synchronized position from second Hyperfy session')
 // An invalid jump must be corrected to the last accepted position.
 await sleep(200)
 peer.send(writePacket('entityModified',{id:snapshot.id,p:[100,0,100]}))
 const corrected=await next('onEntityModified',d=>d.id===snapshot.id)
 assert.deepEqual(corrected.p,[-3.8,.4,7])
 peer.send(writePacket('entityModified',{id:self.id,p:[1,0,1]}))
 peer.send(writePacket('ping',42))
 await next('onPong',d=>d===42)
 const unchanged=await page.evaluate(()=>window.__realityLab.position())
 assert.ok(Math.hypot(...unchanged.map((v,i)=>v-REALITY_SPAWN[i]))<.001)
 console.log('PASS server rejects out-of-bounds and forged movement')
 await page.keyboard.down('KeyW')
 try{await next('onEntityModified',d=>d.id===self.id&&Math.hypot(...d.p.map((v,i)=>v-REALITY_SPAWN[i]))>.1)}
 finally{await page.keyboard.up('KeyW')}
 console.log('PASS actual captured-scene keyboard motion synchronizes to remote peer')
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
}finally{peer?.close();await browser.close()}
