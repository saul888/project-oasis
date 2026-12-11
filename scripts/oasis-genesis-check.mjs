import assert from 'node:assert/strict'
import fs from 'node:fs/promises'
import crypto from 'node:crypto'
import {readPacket} from '../src/core/packets.js'
const manifest=JSON.parse(await fs.readFile((process.env.OASIS_GENESIS_DIR||'world-genesis')+'/genesis-manifest.json','utf8'))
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
  const jsonLength=bytes.readUInt32LE(12)
  const model=JSON.parse(bytes.subarray(20,20+jsonLength).toString('utf8'))
  assert.ok(model.nodes.some(n=>n.name.startsWith('tree-branches')))
  assert.equal(model.nodes.filter(n=>n.name.startsWith('tree-leaves-')).length,12)
  assert.equal(model.nodes.filter(n=>n.name.startsWith('canopy-leaves')).length,0)
  if(model.textures){
    assert.equal(new Set(model.textures.map(t=>t.source)).size,model.textures.length)
    for(const t of model.textures)assert.ok(model.images[t.source])
    for(const m of model.materials){
      if(m.normalTexture && m.pbrMetallicRoughness?.baseColorTexture){
        assert.notEqual(model.textures[m.normalTexture.index].source,model.textures[m.pbrMetallicRoughness.baseColorTexture.index].source)
      }
    }
  }
  if(manifest.architecture){
    assert.equal(manifest.architecture.instances,105)
    assert.ok(manifest.architecture.uniqueTriangles<=35000)
    assert.equal(model.nodes.filter(n=>n.name.startsWith('real-facade-')).length,105)
    assert.ok(model.nodes.some(n=>n.name.startsWith('north-building-back-collider')))
    assert.ok(model.nodes.some(n=>n.name.startsWith('west-building-back-collider')))
    assert.equal(model.nodes.filter(n=>n.name.startsWith('window-surround-')).length,0)
    console.log('PASS detailed architectural modules and retained collision shells')
  }
  if(manifest.scan){
    assert.equal(manifest.scan.instances,2)
    assert.ok(manifest.scan.triangles<=200000)
    assert.equal(model.nodes.filter(n=>n.name.startsWith('realistic-plant-instance-')).length,2)
    const a=model.nodes.filter(n=>n.name.startsWith('realistic-plant-0-')&&n.mesh!==undefined)
    const b=model.nodes.filter(n=>n.name.startsWith('realistic-plant-1-')&&n.mesh!==undefined)
    assert.equal(a.length,4)
    assert.deepEqual(a.map(n=>n.mesh),b.map(n=>n.mesh))
    assert.equal(model.nodes.filter(n=>n.name.startsWith('realistic-pot-collider-')).length,2)
    console.log('PASS detailed plants share geometry; two simple physics proxies')
  }
  console.log('PASS detailed tree geometry and independent texture bindings')
  const page=await fetch('http://127.0.0.1:3000/')
  assert.equal(page.status,200)
  assert.match(await page.text(),/OASIS — Genesis/)
  console.log('PASS Genesis scene seeded, advertised and downloadable; model bytes and hash verified')
}finally{ws.close()}
