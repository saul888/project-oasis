import fs from 'node:fs/promises'
import crypto from 'node:crypto'
const folder=process.env.OASIS_GENESIS_DIR||'world-genesis'
if(!['world-genesis','world-genesis-next'].includes(folder))throw Error('Unexpected Genesis directory')
const asset=process.env.OASIS_SUNNY_SKY==='1'?'kloofendal_43d_clear_puresky':'kloppenheim_03_puresky'
const dest=folder+'/genesis-sky.hdr'
const manifest=folder+'/genesis-sky.json'
const max=8*1024*1024
await fs.mkdir(folder,{recursive:true})
try{
  const existing=await fs.readFile(dest)
  const info=JSON.parse(await fs.readFile(manifest,'utf8'))
  if(info.source==='https://polyhaven.com/a/'+asset&&existing.length<=max&&info.sha256===crypto.createHash('sha256').update(existing).digest('hex')){
    console.log('PASS cached photographic sky');process.exit(0)
  }
}catch{}
const headers={'User-Agent':'ProjectOASIS/0.4 (private research prototype)'}
const res=await fetch('https://api.polyhaven.com/files/'+asset,{headers,signal:AbortSignal.timeout(15000)})
if(!res.ok)throw Error('HDR metadata HTTP '+res.status)
const info=await res.json()
const spec=info.hdri?.['2k']?.hdr
if(!spec?.url||new URL(spec.url).hostname!=='dl.polyhaven.org'||new URL(spec.url).protocol!=='https:'||!Number.isFinite(Number(spec.size))||Number(spec.size)>max)throw Error('Unexpected HDR metadata')
const r=await fetch(spec.url,{headers,signal:AbortSignal.timeout(30000),redirect:'error'})
if(!r.ok)throw Error('HDR download HTTP '+r.status)
const bytes=Buffer.from(await r.arrayBuffer())
if(bytes.length!==Number(spec.size)||bytes.length>max||!/^#\?(RADIANCE|RGBE)/.test(bytes.subarray(0,20).toString()))throw Error('Invalid HDR')
if(spec.md5&&crypto.createHash('md5').update(bytes).digest('hex')!==spec.md5.toLowerCase())throw Error('HDR checksum mismatch')
await fs.writeFile(dest+'.tmp',bytes)
await fs.rename(dest+'.tmp',dest)
const meta={source:'https://polyhaven.com/a/'+asset,credit:'Powered by Poly Haven',license:'CC0',url:spec.url,sha256:crypto.createHash('sha256').update(bytes).digest('hex'),bytes:bytes.length}
await fs.writeFile(manifest,JSON.stringify(meta,null,2)+'\n')
console.log('GENESIS_PHOTO_SKY '+JSON.stringify(meta))
