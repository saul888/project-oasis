import fs from 'node:fs/promises'
import path from 'node:path'
import crypto from 'node:crypto'
const hash=b=>crypto.createHash('sha256').update(b).digest('hex')

export async function embedArchitecture({out,gltf,append,manifest}){
  const folder=path.join(out,'architecture-candidate')
  const info=JSON.parse(await fs.readFile(path.join(folder,'manifest.json'),'utf8'))
  if(info.name!=='modular_urban_apartments_facade'||info.license!=='CC0')throw Error('Invalid facade candidate')
  async function verified(uri){
    if(!/^[a-zA-Z0-9_./-]+$/.test(uri)||uri.startsWith('/')||uri.split('/').includes('..'))throw Error('Unsafe architecture URI')
    const b=await fs.readFile(path.join(folder,uri))
    if(!info.sources.some(s=>s.sha256===hash(b)&&s.bytes===b.length))throw Error('Architecture integrity mismatch')
    return b
  }
  const src=JSON.parse(await verified('model.gltf'))
  if(src.extensionsUsed?.length||src.buffers.length!==1||src.skins?.length)throw Error('Unsupported facade format')
  const raw=await verified(src.buffers[0].uri)
  const optimized=JSON.parse(await fs.readFile(path.join(folder,'optimized/manifest.json'),'utf8'))
  const views=new Map(),accessors=new Map(),materials=new Map(),textures=new Map(),meshes=new Map()
  function accessor(i){
    if(accessors.has(i))return accessors.get(i)
    const a=src.accessors[i],v=src.bufferViews[a.bufferView]
    if(a.sparse||v.buffer!==0||(v.byteOffset||0)+v.byteLength>raw.length)throw Error('Unsupported facade buffer')
    if(!views.has(a.bufferView))views.set(a.bufferView,append(raw.subarray(v.byteOffset||0,(v.byteOffset||0)+v.byteLength),v.target))
    const id=gltf.accessors.push({...a,bufferView:views.get(a.bufferView)})-1
    accessors.set(i,id);return id
  }
  async function texture(i){
    const t=src.textures[i],idx=t.source
    if(textures.has(idx))return textures.get(idx)
    const item=optimized.find(r=>r.index===idx)
    const original=await verified(src.images[idx].uri)
    if(!item||item.sourceSha256!==hash(original)||item.file!==idx+'.jpg')throw Error('Unexpected optimized facade map')
    const b=await fs.readFile(path.join(folder,'optimized',item.file))
    if(hash(b)!==item.sha256||b.length!==item.bytes||b[0]!==255||b[1]!==216)throw Error('Facade map integrity mismatch')
    const img=gltf.images.push({name:src.images[idx].name,mimeType:'image/jpeg',bufferView:append(b)})-1
    const id=gltf.textures.push({source:img,sampler:0})-1
    textures.set(idx,id);return id
  }
  async function material(i){
    if(materials.has(i))return materials.get(i)
    const m=structuredClone(src.materials[i])
    for(const t of [m.normalTexture,m.occlusionTexture,m.emissiveTexture,m.pbrMetallicRoughness?.baseColorTexture,m.pbrMetallicRoughness?.metallicRoughnessTexture])if(t)t.index=await texture(t.index)
    if(m.alphaMode==='BLEND'){
      // A dark reflective glazing surface backed by the building shell.
      m.pbrMetallicRoughness.baseColorFactor=[.25,.32,.36,1]
      m.pbrMetallicRoughness.roughnessFactor=.32
      m.pbrMetallicRoughness.metallicFactor=.65
      delete m.alphaMode
    }
    const id=gltf.materials.push(m)-1;materials.set(i,id);return id
  }
  let triangles=0,instances=0
  async function add(name,pos,yaw=0){
    const n=src.nodes.find(n=>n.name===name)
    if(!n||n.mesh===undefined||n.children?.length)throw Error('Missing facade module '+name)
    if(!meshes.has(n.mesh)){
      const m=src.meshes[n.mesh],primitives=[]
      for(const p of m.primitives){
        if(p.targets||p.extensions||(p.mode??4)!==4||p.indices===undefined)throw Error('Unsupported facade primitive')
        triangles+=src.accessors[p.indices].count/3
        primitives.push({...p,indices:accessor(p.indices),material:await material(p.material),attributes:Object.fromEntries(Object.entries(p.attributes).map(([k,v])=>[k,accessor(v)]))})
      }
      meshes.set(n.mesh,gltf.meshes.push({name:'architecture-'+name,primitives})-1)
    }
    const id=gltf.nodes.push({name:'real-facade-'+name+'-'+instances++,mesh:meshes.get(n.mesh),translation:pos,rotation:[0,Math.sin(yaw/2),0,Math.cos(yaw/2)],extras:{castShadow:true,receiveShadow:true}})-1
    gltf.scenes[0].nodes.push(id)
  }
  // The source tiles are three metres wide, facing +Z, and span X=-3..0.
  // North elevation: eight modules, varied door and window types, layered cornices.
  for(let i=0;i<8;i++){
    const x=-9+i*3, z=-12.49
    const door=i===2||i===5
    const ground=door?'door_centered_large_01':i%2?'window_centered_double_01':'window_centered_large_01'
    const upper=i%2?'window_centered_large_01':'window_centered_double_01'
    await add('wall_'+ground,[x,0,z])
    await add(ground,[x,0,z])
    await add('dado_standard_standard_01',[x,3,z])
    await add('cornice_standard_standard_01',[x,3.4,z])
    await add('wall_'+upper,[x,3.6,z])
    await add(upper,[x,3.6,z])
    await add('crown_standard_standard_01',[x,6.6,z])
  }
  // West elevation uses the same meshes and textures, rotated toward the courtyard.
  for(let i=0;i<7;i++){
    const z=-10.5+i*3,x=-12.49,yaw=Math.PI/2
    const kind=i===3?'door_centered_large_01':i%2?'window_centered_large_01':'window_centered_double_01'
    await add('wall_'+kind,[x,0,z],yaw)
    await add(kind,[x,0,z],yaw)
    await add('dado_standard_standard_01',[x,3,z],yaw)
    await add('cornice_standard_standard_01',[x,3.4,z],yaw)
    const upper=i%2?'window_centered_double_01':'window_centered_large_01'
    await add('wall_'+upper,[x,3.6,z],yaw)
    await add(upper,[x,3.6,z],yaw)
    await add('crown_standard_standard_01',[x,6.6,z],yaw)
  }
  if(triangles>35000||instances!==105)throw Error('Unexpected architecture budget')
  manifest.architecture={name:info.name,source:info.source,license:info.license,sourceBytes:info.bytes,uniqueTriangles:triangles,instances,optimizedBytes:optimized.reduce((a,r)=>a+r.bytes,0),sources:info.sources,optimized}
  console.log('GENESIS_ARCHITECTURE '+JSON.stringify({uniqueTriangles:triangles,instances,optimizedBytes:manifest.architecture.optimizedBytes}))
}
