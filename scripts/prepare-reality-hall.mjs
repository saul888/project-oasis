import fs from 'node:fs/promises'
import {createWriteStream} from 'node:fs'
import {Readable,Transform} from 'node:stream'
import {pipeline} from 'node:stream/promises'
import crypto from 'node:crypto'
const root='world-reality-lab'
const source='https://raw.githubusercontent.com/playcanvas/engine/main/examples/assets/splats/knock-community-hall.sog'
const max=80*1024*1024
const expected='2c9ef67e619878cdb85d8f972cc6b1b8a8c76cbd7b4ed1137ac97bbd78785202'
const dest=root+'/hall.sog',manifest=root+'/hall.json'
await fs.mkdir(root,{recursive:true})
const digest=b=>crypto.createHash('sha256').update(b).digest('hex')
let cached=false
try{
 const m=JSON.parse(await fs.readFile(manifest,'utf8'))
 const b=await fs.readFile(dest)
 cached=m.source===source&&m.bytes===b.length&&b.length<=max&&digest(b)===m.sha256&&m.sha256===expected
}catch{}
if(!cached){
 const r=await fetch(source,{redirect:'error',signal:AbortSignal.timeout(120000)})
 if(!r.ok||!r.body)throw Error('Hall download HTTP '+r.status)
 let bytes=0
 const hash=crypto.createHash('sha256')
 try{
  await pipeline(Readable.fromWeb(r.body),new Transform({transform(chunk,enc,cb){bytes+=chunk.length;if(bytes>max)return cb(Error('Hall exceeds download budget'));hash.update(chunk);cb(null,chunk)}}),createWriteStream(dest+'.tmp'))
  const h=await fs.open(dest+'.tmp','r');const magic=Buffer.alloc(4);await h.read(magic);await h.close()
  if(magic.readUInt32LE()!==0x04034b50)throw Error('Expected SOG container')
  const sha256=hash.digest('hex')
  if(sha256!==expected)throw Error('Hall source changed; review required')
  await fs.rename(dest+'.tmp',dest)
  await fs.writeFile(manifest,JSON.stringify({title:'Knock Community Hall',author:'scbenoit',license:'CC BY 4.0',licenseUrl:'https://creativecommons.org/licenses/by/4.0/',creditReference:'https://sparkjs.dev/radix/examples/sogs/catalog.ts.html',source,bytes,sha256,view:{position:[1,4.5,11],target:[-1.5,2,.5]},rotation:[180,0,0]},null,2)+'\n')
 }catch(e){await fs.rm(dest+'.tmp',{force:true});throw e}
}
console.log('REALITY_HALL '+await fs.readFile(manifest,'utf8'))
