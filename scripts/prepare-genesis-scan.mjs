import fs from 'node:fs/promises'
import crypto from 'node:crypto'
import path from 'node:path'
const name=({architecture:'modular_urban_apartments_facade',tree:'tree_small_02'})[process.env.OASIS_ASSET_KIND]||'potted_plant_01'
const folder=process.env.OASIS_GENESIS_DIR||'world-genesis'
if(!['world-genesis','world-genesis-next'].includes(folder))throw Error('Unexpected Genesis directory')
const out=path.join(folder,name==='potted_plant_01'?'scan-candidate':name==='tree_small_02'?'tree-candidate':'architecture-candidate')
const headers={'User-Agent':'ProjectOASIS/0.4 (private development; Powered by Poly Haven)'}
// Large source meshes are allowed only in the offline optimization job, never served raw.
const max=(name==='potted_plant_01'?8:name==='tree_small_02'&&process.env.OASIS_OFFLINE_OPTIMIZE==='1'?512:32)*1024*1024
let remaining=max
const sources=[]
async function download(spec){
  const u=new URL(spec.url)
  const size=Number(spec.size)
  if(u.protocol!=='https:'||u.hostname!=='dl.polyhaven.org'||!Number.isSafeInteger(size)||size<=0||size>remaining)throw Error('Invalid or over-budget asset metadata')
  const res=await fetch(u,{headers,redirect:'error',signal:AbortSignal.timeout(30000)})
  if(!res.ok)throw Error('Asset download HTTP '+res.status)
  const bytes=Buffer.from(await res.arrayBuffer())
  if(bytes.length!==size)throw Error('Asset size mismatch')
  if(spec.md5&&crypto.createHash('md5').update(bytes).digest('hex')!==spec.md5.toLowerCase())throw Error('Asset MD5 mismatch')
  remaining-=bytes.length
  sources.push({url:spec.url,bytes:bytes.length,sha256:crypto.createHash('sha256').update(bytes).digest('hex')})
  return bytes
}
const meta=await fetch('https://api.polyhaven.com/files/'+name,{headers,signal:AbortSignal.timeout(15000)})
if(!meta.ok)throw Error('Metadata HTTP '+meta.status)
const info=await meta.json()
console.log('SCAN_METADATA '+JSON.stringify(Object.fromEntries(Object.entries(info).map(([k,v])=>[k,Object.keys(v||{})]))))
const spec=info.gltf?.['1k']?.gltf
if(!spec)throw Error('No verified 1k glTF metadata')
const main=await download(spec)
const gltf=JSON.parse(main)
if(gltf.asset?.version!=='2.0'||gltf.skins?.length||gltf.animations?.length)throw Error('Expected static glTF model')
const includes=spec.include||{}
const files=new Map()
for(const item of [...(gltf.buffers||[]),...(gltf.images||[])]){
  const uri=item.uri
  if(!uri||uri.startsWith('data:'))continue
  if(!/^[a-zA-Z0-9_./-]+$/.test(uri)||uri.startsWith('/')||uri.split('/').includes('..'))throw Error('Unsafe external asset path')
  if(files.has(uri))continue
  const dep=includes[uri]
  if(!dep)throw Error('No verified dependency metadata for '+uri+'; available: '+Object.keys(includes).join(','))
  files.set(uri,await download(dep))
}
await fs.mkdir(out,{recursive:true})
await fs.writeFile(path.join(out,'model.gltf'),main)
for(const [uri,bytes] of files){
  const dest=path.join(out,uri)
  await fs.mkdir(path.dirname(dest),{recursive:true})
  await fs.writeFile(dest,bytes)
}
const manifest={name,source:'https://polyhaven.com/a/'+name,license:'CC0',credit:'Powered by Poly Haven',bytes:max-remaining,sources,meshes:gltf.meshes?.length||0,materials:gltf.materials?.length||0}
await fs.writeFile(path.join(out,'manifest.json'),JSON.stringify(manifest,null,2)+'\n')
console.log('GENESIS_SCAN_CANDIDATE '+JSON.stringify(manifest))
console.log('ASSET_LAYOUT '+JSON.stringify({nodes:gltf.nodes?.map((n,i)=>({i,name:n.name,mesh:n.mesh,children:n.children,translation:n.translation,scale:n.scale})),extensions:gltf.extensionsUsed,materials:gltf.materials?.map(m=>({name:m.name,extensions:m.extensions,alphaMode:m.alphaMode}))}))
