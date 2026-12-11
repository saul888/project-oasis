import fs from 'node:fs/promises'
import {createWriteStream} from 'node:fs'
import {Readable,Transform} from 'node:stream'
import {pipeline} from 'node:stream/promises'
import crypto from 'node:crypto'
import path from 'node:path'
const out='world-reality-lab'
const source='https://raw.githubusercontent.com/playcanvas/engine/main/examples/assets/splats/apartment.sog'
const max=80*1024*1024
await fs.mkdir(out,{recursive:true})
const dest=path.join(out,'apartment.sog')
const meta=path.join(out,'capture.json')
let cached=false
try{
 const m=JSON.parse(await fs.readFile(meta,'utf8'))
 const b=await fs.readFile(dest)
 cached=m.source===source&&b.length<=max&&b.length===m.bytes&&crypto.createHash('sha256').update(b).digest('hex')===m.sha256
}catch{}
if(!cached){
 const res=await fetch(source,{redirect:'error',signal:AbortSignal.timeout(120000)})
 if(!res.ok||!res.body)throw Error('Capture download HTTP '+res.status)
 let bytes=0
 const hash=crypto.createHash('sha256')
 try{
  await pipeline(Readable.fromWeb(res.body),new Transform({transform(chunk,enc,cb){bytes+=chunk.length;if(bytes>max)return cb(Error('Capture exceeds 80 MiB budget'));hash.update(chunk);cb(null,chunk)}}),createWriteStream(dest+'.tmp'))
  const handle=await fs.open(dest+'.tmp','r')
  const head=Buffer.alloc(4);await handle.read(head);await handle.close()
  if(head.readUInt32LE()!==0x04034b50)throw Error('Expected SOG ZIP container')
  await fs.rename(dest+'.tmp',dest)
  const manifest={title:'Apartment',author:'Stephane Agullo (sa3d.fr)',license:'CC BY 4.0',licenseUrl:'https://creativecommons.org/licenses/by/4.0/',source,creditReference:'https://sparkjs.dev/radix/examples/sogs/catalog.ts.html',bytes,sha256:hash.digest('hex')}
  await fs.writeFile(meta,JSON.stringify(manifest,null,2)+'\n')
 }catch(e){await fs.rm(dest+'.tmp',{force:true});throw e}
}
console.log('REALITY_CAPTURE '+await fs.readFile(meta,'utf8'))
