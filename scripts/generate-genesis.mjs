import fs from 'node:fs/promises'
import path from 'node:path'
import crypto from 'node:crypto'
import * as THREE from 'three'

const out = path.resolve('world-genesis')
await fs.mkdir(out, {recursive:true})
const gltf = {asset:{version:'2.0',generator:'OASIS Genesis v0.1'},scene:0,scenes:[{nodes:[]}],nodes:[],meshes:[],materials:[],accessors:[],bufferViews:[],buffers:[{byteLength:0}],images:[],textures:[],samplers:[{magFilter:9729,minFilter:9987,wrapS:10497,wrapT:10497}]}
let offset=0
const chunks=[]
function append(bytes,target) {
  const data=Buffer.from(bytes)
  const id=gltf.bufferViews.length
  gltf.bufferViews.push({buffer:0,byteOffset:offset,byteLength:data.length,...(target?{target}:{})})
  chunks.push(data)
  offset+=data.length
  const pad=(4-offset%4)%4
  if(pad){chunks.push(Buffer.alloc(pad));offset+=pad}
  return id
}
const manifest={version:1,license:'Original OASIS geometry; optional Poly Haven assets CC0',assets:[],notes:[]}
async function photoTexture(asset,kind='diff') {
  // Optional source; CI verifies downloaded content, or generates the same geometry without it.
  const headers={'User-Agent':'ProjectOASIS/0.1 (Genesis development prototype)'}
  try {
    const response=await fetch('https://api.polyhaven.com/files/'+asset,{headers,signal:AbortSignal.timeout(15000)})
    if(!response.ok)throw Error('metadata HTTP '+response.status)
    const info=await response.json()
    const channel=Object.keys(info).find(k=>kind==='diff'?/^(diff|diffuse|albedo|base_?color|color)$/i.test(k):/^(nor_gl|normal_gl|normal_opengl)$/i.test(k))
    const formats=info[channel]?.['1k']
    const spec=formats?.jpg||formats?.jpeg
    if(!spec)throw Error('No 1k diffuse JPEG; available channels: '+Object.keys(info).join(',')+'; formats: '+Object.keys(formats||{}).join(','))
    if(!spec?.url||new URL(spec.url).hostname!=='dl.polyhaven.org'||new URL(spec.url).protocol!=='https:'||!Number.isFinite(Number(spec.size))||Number(spec.size)>4000000)throw Error('unexpected asset metadata')
    const r=await fetch(spec.url,{headers,signal:AbortSignal.timeout(20000),redirect:'error'})
    if(!r.ok)throw Error('texture HTTP '+r.status)
    const bytes=Buffer.from(await r.arrayBuffer())
    if(bytes.length!==Number(spec.size)||bytes.length>4000000||bytes[0]!==255||bytes[1]!==216)throw Error('invalid texture')
    if(spec.md5&&crypto.createHash('md5').update(bytes).digest('hex')!==spec.md5.toLowerCase())throw Error('checksum mismatch')
    const view=append(bytes)
    gltf.images.push({bufferView:view,mimeType:'image/jpeg',name:asset+' '+kind})
    gltf.textures.push({sampler:0,source:0})
    manifest.assets.push({name:'Concrete Pavers',source:'https://polyhaven.com/a/'+asset,url:spec.url,license:'CC0',sha256:crypto.createHash('sha256').update(bytes).digest('hex'),bytes:bytes.length})
    return gltf.textures.length-1
  } catch(e) {
    manifest.notes.push(asset+' '+kind+' unavailable: '+e.message)
    return null
  }
}
const photo=process.env.OASIS_PHOTO_TEXTURES==='1'
const tex=photo?await photoTexture('concrete_pavers'):null
const pavingNormal=photo?await photoTexture('concrete_pavers','normal'):null
const stoneTex=photo?await photoTexture('plaster_stone_wall_01'):null
const stoneNormal=photo?await photoTexture('plaster_stone_wall_01','normal'):null
const barkTex=photo?await photoTexture('tree_bark_03'):null
function mat(name,color,roughness,metallic=0,texture=null,normal=null){
  const c=new THREE.Color(color)
  const pbr={baseColorFactor:[c.r,c.g,c.b,1],roughnessFactor:roughness,metallicFactor:metallic}
  if(texture!==null){pbr.baseColorFactor=[1,1,1,1];pbr.baseColorTexture={index:texture}}
  gltf.materials.push({name,pbrMetallicRoughness:pbr,...(normal!==null?{normalTexture:{index:normal,scale:.7}}:{})})
  return gltf.materials.length-1
}
const paving=mat('Concrete pavers',0xaaa297,.92,0,tex,pavingNormal)
const stone=mat('Warm limestone',0xc3b7a4,.82,0,stoneTex,stoneNormal)
const mortar=mat('Dark stone joints',0x55534d,.95)
const frame=mat('Anodized dark bronze',0x444944,.34,.8)
const glass=mat('Reflective architectural glazing',0x617b82,.13,.65)
const timber=mat('Oiled timber',0x856449,.58)
const earth=mat('Planting soil',0x44382b,.98)
const leaf=[0x4d693b,0x657d42,0x395a35].map((c,i)=>mat('Foliage '+i,c,.94))
const bark=mat('Tree bark',0x675746,.9,0,barkTex)
const white=mat('Light plaster',0xe3ded0,.8)
const meshes=new Map()
function geometryMesh(key,geo,m,uvScale=[1,1]){
  if(meshes.has(key)){geo.dispose();return meshes.get(key)}
  const attrs={}
  for(const [name,semantic] of [['position','POSITION'],['normal','NORMAL'],['uv','TEXCOORD_0']]){
    const a=geo.getAttribute(name);if(!a)continue
    const data=new Float32Array(a.array)
    if(name==='uv')for(let i=0;i<data.length;i+=2){data[i]*=uvScale[0];data[i+1]*=uvScale[1]}
    const bv=append(Buffer.from(data.buffer),34962)
    const ac={bufferView:bv,componentType:5126,count:a.count,type:a.itemSize===3?'VEC3':'VEC2'}
    if(name==='position'){geo.computeBoundingBox();ac.min=geo.boundingBox.min.toArray();ac.max=geo.boundingBox.max.toArray()}
    attrs[semantic]=gltf.accessors.push(ac)-1
  }
  const ix=geo.index
  const idx=new Uint32Array(ix.array)
  const indices=gltf.accessors.push({bufferView:append(Buffer.from(idx.buffer),34963),componentType:5125,count:idx.length,type:'SCALAR'})-1
  const id=gltf.meshes.push({name:key,primitives:[{attributes:attrs,indices,material:m,mode:4}]})-1
  meshes.set(key,id);geo.dispose();return id
}
function node(name,mesh,pos,extras,children){
  const obj={name,...(mesh===null?{}:{mesh}),translation:pos,...(extras?{extras}:{}),...(children?{children}:{})}
  return gltf.nodes.push(obj)-1
}
let count=0
function add(name,g,key,m,pos,collision=false,uv=[1,1]){
  const mesh=geometryMesh(key,g,m,uv)
  const visual=node(name+'-'+(++count),mesh,pos,{castShadow:true,receiveShadow:true})
  gltf.scenes[0].nodes.push(visual)
  if(collision){
    const collider=node(name+'-collider-'+count,mesh,[0,0,0],{node:'collider',convex:false,layer:'environment'})
    const body=node(name+'-body-'+count,null,pos,{node:'rigidbody',type:'static'},[collider])
    gltf.scenes[0].nodes.push(body)
  }
}
function box(name,x,y,z,w,h,d,m,collision=false,uv=[1,1]){
  add(name,new THREE.BoxGeometry(w,h,d),'box:'+JSON.stringify([w,h,d,m,uv]),m,[x,y,z],collision,uv)
}
function sphere(name,x,y,z,w,h,d,m){add(name,new THREE.SphereGeometry(1,18,12).scale(w,h,d),'sphere:'+JSON.stringify([w,h,d,m]),m,[x,y,z])}
function cylinder(name,x,y,z,r1,r2,h,m){add(name,new THREE.CylinderGeometry(r1,r2,h,12),'cyl:'+JSON.stringify([r1,r2,h,m]),m,[x,y,z])}
// Real-world dimensions in metres. Ground top y=0. Entry is at the origin.
box('plaza',0,-.12,0,38,.24,38,paving,true,[19,19])
// Separate paving strips and narrow expansion joints.
for(let i=-17;i<=17;i+=2){
  box('paving-joint-x',i,.002,0,.025,.004,36,mortar)
  box('paving-joint-z',0,.003,i,36,.004,.025,mortar)
}
// Original courtyard architecture: two facades, human-scale bays, recessed glazing.
box('north-building',0,3.5,-15,26,7,5,stone,true,[13,3.5])
box('north-roof-cap',0,7.05,-15,26.3,.18,5.3,white)
for(let x=-11;x<=11;x+=2.2){
  for(const y of [1.7,4.8]){
    box('window-surround',x,y,-12.43,1.9,2.55,.16,frame)
    box('window',x,y,-12.32,1.75,2.4,.065,glass)
    box('mullion',x,y,-12.27,.045,2.4,.045,frame)
  }
}
box('west-building',-15,2.75,0,5,5.5,22,stone,true,[11,2.75])
for(let z=-9;z<=9;z+=2.25){
  box('west-window-frame',-12.43,2.6,z,.16,2.9,1.9,frame)
  box('west-window',-12.32,2.6,z,.065,2.75,1.75,glass)
}
box('canopy',0,3.4,-10.6,16,.18,3.4,white)
for(const x of [-7.5,-2.5,2.5,7.5])box('canopy-column',x,1.7,-9.05,.2,3.4,.2,frame,true)
// Planting islands, benches and lighting fixtures.
for(const [x,z] of [[-8,-4],[8,-4],[-8,7],[8,7]]){
  box('planter',x,.28,z,3.6,.56,3.6,stone,true)
  box('soil',x,.57,z,3.3,.04,3.3,earth)
  cylinder('trunk',x,1.8,z,.11,.19,2.5,bark)
  for(let j=0;j<9;j++){
    const a=j*2.399963
    sphere('canopy-leaves',x+Math.cos(a)*.7,3.3+(j%3)*.35,z+Math.sin(a)*.7,.8,.8,.8,leaf[j%3])
  }
  for(let j=0;j<5;j++)box('bench-seat-slat',x+(j-2)*.12,.47,z+2.4,.10,.075,2.2,timber)
  for(const k of [-.8,.8])box('bench-leg',x,.23,z+2.4+k,.45,.46,.1,frame)
}
for(const [x,z] of [[-5,-8],[5,-8],[-5,10],[5,10]]){
  cylinder('light-pole',x,1.65,z,.055,.085,3.3,frame)
  box('light-head',x+.23,3.3,z,.65,.12,.25,white)
}
// Perimeter collision boundaries prevent leaving the first scene.
for(const x of [-18.8,18.8])box('boundary',x,.6,0,.25,1.2,38,stone,true)
for(const z of [-18.8,18.8])box('boundary',0,.6,z,38,1.2,.25,stone,true)
gltf.buffers[0].byteLength=offset
if(!gltf.images.length){delete gltf.images;delete gltf.textures;delete gltf.samplers}
const json=Buffer.from(JSON.stringify(gltf))
const padded=Buffer.concat([json,Buffer.alloc((4-json.length%4)%4,32)])
const bin=Buffer.concat(chunks)
const head=Buffer.alloc(12);head.writeUInt32LE(0x46546c67);head.writeUInt32LE(2,4);head.writeUInt32LE(12+8+padded.length+8+bin.length,8)
const jh=Buffer.alloc(8);jh.writeUInt32LE(padded.length);jh.writeUInt32LE(0x4e4f534a,4)
const bh=Buffer.alloc(8);bh.writeUInt32LE(bin.length);bh.writeUInt32LE(0x004e4942,4)
const glb=Buffer.concat([head,jh,padded,bh,bin])
if(glb.length>15*1024*1024)throw Error('Genesis model exceeds asset budget')
manifest.model={file:'genesis.glb',sha256:crypto.createHash('sha256').update(glb).digest('hex'),bytes:glb.length,nodes:gltf.nodes.length,colliders:gltf.nodes.filter(n=>n.extras?.node==='collider').length}
await fs.writeFile(path.join(out,'genesis.glb'),glb)
await fs.writeFile(path.join(out,'genesis-manifest.json'),JSON.stringify(manifest,null,2)+'\n')
console.log('GENESIS_MODEL '+JSON.stringify(manifest))
