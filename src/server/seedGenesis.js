import fs from 'fs-extra'
import path from 'path'
import crypto from 'node:crypto'

export async function seedGenesis({db,assets,worldDir}) {
  if (process.env.WORLD !== 'world-genesis') return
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
  const now = new Date().toISOString()
  await db.transaction(async trx=>{
    await trx('blueprints').where({id:bp.id}).update({data:JSON.stringify({...bp,name:'Genesis Courtyard',model,script:null,props:{},version:bp.version+1,preload:true}),updatedAt:now})
    const row = await trx('config').where({key:'settings'}).first()
    const settings = JSON.parse(row?.value||'{}')
    await trx('config').insert({key:'settings',value:JSON.stringify({...settings,title:'OASIS — Genesis',desc:'Original walkable courtyard preview',rank:0,ao:true})}).onConflict('key').merge()
    await trx('config').insert({key:'spawn',value:JSON.stringify({position:[0,0.1,5],quaternion:[0,0,0,1]})}).onConflict('key').merge()
    await trx('config').insert({key:'oasisGenesisVersion',value:'1'})
  })
  console.log('Genesis scene seeded: '+hash)
}
