import fs from 'fs-extra'
import path from 'path'
import crypto from 'node:crypto'

export async function seedGenesis({db,assets,worldDir}) {
  if (!['world-genesis','world-genesis-next'].includes(process.env.WORLD)) return
  if (process.env.ASSETS !== 'local' || (process.env.DB_URI && process.env.DB_URI !== 'local')) {
    throw new Error('Genesis preview requires dedicated local database and assets')
  }
  if (await db('config').where({key:'oasisGenesisVersion'}).first()) return
  const bytes = await fs.readFile(path.join(worldDir,'genesis.glb'))
  if (bytes.length > 15*1024*1024 || bytes.readUInt32LE(0)!==0x46546c67) throw new Error('Invalid Genesis model')
  const hash = crypto.createHash('sha256').update(bytes).digest('hex')
  const model = 'asset://'+hash+'.glb'
  // Never replace a scene that has already been used or edited.
  const users = await db('users').count({count:'*'}).first()
  const blueprints = await db('blueprints')
  const entities = await db('entities')
  if (Number(users.count)!==0 || blueprints.length!==1 || entities.length!==1 || blueprints[0].id!=='$scene') {
    throw new Error('Genesis seeding refused: world is not pristine')
  }
  const bp = JSON.parse(blueprints[0].data)
  if (JSON.parse(entities[0].data).blueprint!==bp.id) throw new Error('Genesis seeding refused: unexpected scene')
  await assets.upload(new File([bytes],'genesis.glb',{type:'model/gltf-binary'}))
  let avatar = null
  const avatarFile = path.join(worldDir,'genesis-human.vrm')
  if (process.env.OASIS_EXPERIMENTAL_HUMAN === '1' && await fs.pathExists(avatarFile)) {
    const data = await fs.readFile(avatarFile)
    const info = await fs.readJson(path.join(worldDir,'genesis-human.json'))
    const notice = await fs.readFile(path.join(worldDir,'genesis-human-LICENSE.txt'),'utf8')
    const digest = crypto.createHash('sha256').update(data).digest('hex')
    if(data.length>15*1024*1024 || data.readUInt32LE(0)!==0x46546c67 || digest!==info.sha256 || info.license!=='MIT' || !notice.includes('Permission is hereby granted') || !notice.includes('Microsoft')) throw new Error('Genesis avatar validation failed')
    const noticeHash = crypto.createHash('sha256').update(notice).digest('hex')
    await assets.upload(new File([data],'genesis-human.vrm',{type:'model/gltf-binary'}))
    await assets.upload(new File([notice],'genesis-human-LICENSE.txt',{type:'text/plain'}))
    avatar = {url:'asset://'+digest+'.vrm',type:'avatar',name:'Rocketbox Male Adult 01',licenseUrl:'asset://'+noticeHash+'.txt'}
    console.log('Genesis human avatar seeded: '+digest)
  }
  const now = new Date().toISOString()
  await db.transaction(async trx=>{
    await trx('blueprints').where({id:bp.id}).update({data:JSON.stringify({...bp,name:'Genesis Courtyard',model,script:null,props:{},version:bp.version+1,preload:true}),updatedAt:now})
    const row = await trx('config').where({key:'settings'}).first()
    const settings = JSON.parse(row?.value||'{}')
    await trx('config').insert({key:'settings',value:JSON.stringify({...settings,title:'OASIS — Genesis',desc:'Original walkable courtyard preview',rank:0,ao:true,...(avatar?{avatar}:{})})}).onConflict('key').merge()
    await trx('config').insert({key:'spawn',value:JSON.stringify({position:[0,0.1,5],quaternion:[0,0,0,1]})}).onConflict('key').merge()
    await trx('config').insert({key:'oasisGenesisVersion',value:'1'})
  })
  console.log('Genesis scene seeded: '+hash)
}
