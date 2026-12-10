import assert from 'node:assert/strict'
import fs from 'node:fs/promises'
import crypto from 'node:crypto'
import {readPacket} from '../src/core/packets.js'
const manifest=JSON.parse(await fs.readFile('world-genesis/genesis-manifest.json','utf8'))
assert.ok(manifest.model.colliders>=10)
assert.ok(manifest.model.nodes>=100)
assert.ok(manifest.model.bytes<=15*1024*1024)
const ws=new WebSocket('ws://127.0.0.1:3000/ws?name=GenesisCheck')
ws.binaryType='arraybuffer'
try {
  const data=await new Promise((resolve,reject)=>{
    const timer=setTimeout(()=>reject(Error('Genesis snapshot timeout')),15000)
    ws.addEventListener('message',e=>{
      const [method,body]=readPacket(Buffer.from(e.data))
      if(method==='onSnapshot'){clearTimeout(timer);resolve(body)}
    })
    ws.addEventListener('error',()=>{clearTimeout(timer);reject(Error('Genesis WebSocket failed'))},{once:true})
  })
  assert.equal(data.settings.title,'OASIS — Genesis')
  const scene=data.blueprints.find(b=>b.id==='$scene')
  assert.equal(scene.name,'Genesis Courtyard')
  assert.equal(scene.model,'asset://'+manifest.model.sha256+'.glb')
  const result=await fetch(data.assetsUrl+'/'+manifest.model.sha256+'.glb')
  assert.equal(result.status,200)
  const bytes=Buffer.from(await result.arrayBuffer())
  assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),manifest.model.sha256)
  const page=await fetch('http://127.0.0.1:3000/')
  assert.equal(page.status,200)
  assert.match(await page.text(),/OASIS — Genesis/)
  console.log('PASS Genesis scene seeded, advertised and downloadable; model bytes and hash verified')
}finally{ws.close()}
