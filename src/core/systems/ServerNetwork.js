import { RealityTaskService } from '../extras/realityTaskService'
import { HALL_SHA, HALL_SPAWN, validZone, validZoneMotion } from '../extras/realityZones'
import { findWalkingSpawn, bodyClear } from '../extras/realityWalk'
import { REALITY_WORLD, REALITY_SPAWN, validRealityMotion, createRealityCollision } from '../extras/realitySpace'
import { REALITY_GUIDE, GUIDE_NAME, realityResident, chooseGuideRoute, guidePose, answerRealityGuide } from '../extras/realityResident'
import { makeResident, residentPose, guideReply, RESIDENT_ID, RESIDENT_NAME } from '../extras/genesisResident'
import moment from 'moment'
import fs from 'node:fs/promises'
import { writePacket } from '../packets'
import { Socket } from '../Socket'
import { uuid } from '../utils'
import { System } from './System'
import { createJWT, readJWT } from '../utils-server'
import { cloneDeep, isNumber } from 'lodash-es'
import * as THREE from '../extras/three'
import { Ranks } from '../extras/ranks'

const SAVE_INTERVAL = parseInt(process.env.SAVE_INTERVAL || '60') // seconds
const PING_RATE = 10 // seconds
const defaultSpawn = '{ "position": [0, 0, 0], "quaternion": [0, 0, 0, 1] }'

const HEALTH_MAX = 100

/**
 * Server Network System
 *
 * - runs on the server
 * - provides abstract network methods matching ClientNetwork
 *
 */
export class ServerNetwork extends System {
  constructor(world) {
    super(world)
    this.id = 0
    this.ids = -1
    this.sockets = new Map()
    this.socketIntervalId = setInterval(() => this.checkSockets(), PING_RATE * 1000)
    this.saveTimerId = null
    this.dirtyBlueprints = new Set()
    this.dirtyApps = new Set()
    this.isServer = true
    this.queue = []
  }

  init({ db }) {
    this.db = db
  }

  async start() {
    // get spawn
    const spawnRow = await this.db('config').where('key', 'spawn').first()
    this.spawn = JSON.parse(spawnRow?.value || defaultSpawn)
    if (process.env.WORLD === REALITY_WORLD) {
      this.spawn = {position:REALITY_SPAWN.slice(),quaternion:[0,0,0,1]}
      const grid=JSON.parse(await fs.readFile('world-reality-lab/collision.json','utf8'))
      const capture=JSON.parse(await fs.readFile('world-reality-lab/capture.json','utf8'))
      if(grid.captureSha256!==capture.sha256)throw Error('Collision capture mismatch')
      this.realityCollision=createRealityCollision(grid)
      if(this.realityCollision.hit(REALITY_SPAWN))throw Error('Captured spawn obstructed')
      const spawn=findWalkingSpawn(this.realityCollision,REALITY_SPAWN)
      if(!spawn)throw Error('No body-clear walking spawn found')
      this.spawn.position=spawn
      console.log('REALITY_WALK_SPAWN '+JSON.stringify(spawn))
      const hall=await fs.readFile('world-reality-lab/hall.json','utf8').then(JSON.parse).catch(()=>null)
      this.realityHallEnabled=hall?.sha256===HALL_SHA
      this.realityTasks=new RealityTaskService(this.db)
      await this.realityTasks.initWorkbench()
      // Locate a small non-solid research hologram in surveyed free cells near the spawn.
      this.workbenchAnchor=null
      const [sx,sy,sz]=spawn
      for(const dx of [0,.5,-.5,1,-1])for(const dz of [-1.5,-2,-1,-2.5]){
        if(this.workbenchAnchor)continue
        const p=[sx+dx,sy-.55,sz+dz]
        const samples=[p,...[-.65,0,.65].flatMap(x=>[-.65,0,.65].flatMap(z=>[0,.5,1].map(y=>[p[0]+x,p[1]+y,p[2]+z])))]
        if(samples.every(v=>!this.realityCollision.hit(v)))this.workbenchAnchor=p
      }
      console.log('REALITY_WORKBENCH_ANCHOR '+JSON.stringify(this.workbenchAnchor))
    }
    // hydrate blueprints
    const blueprints = await this.db('blueprints')
    for (const blueprint of blueprints) {
      const data = JSON.parse(blueprint.data)
      this.world.blueprints.add(data, true)
    }
    // hydrate entities
    const entities = await this.db('entities')
    for (const entity of entities) {
      const data = JSON.parse(entity.data)
      data.state = {}
      this.world.entities.add(data, true)
    }
    // hydrate settings
    let settingsRow = await this.db('config').where('key', 'settings').first()
    try {
      const settings = JSON.parse(settingsRow?.value || '{}')
      this.world.settings.deserialize(settings)
      this.world.settings.setHasAdminCode(!!process.env.ADMIN_CODE)
    } catch (err) {
      console.error(err)
    }
    // Opt-in, private Genesis preview. No external AI calls or simulated user accounts.
    if (['world-genesis','world-genesis-next'].includes(process.env.WORLD) && process.env.OASIS_RESIDENTS === '1') {
      const data = makeResident()
      data.avatar = this.world.settings.avatar?.url || 'asset://avatar.vrm'
      this.oasisResident = this.world.entities.add(data, false)
      this.oasisResidentStart = this.getTime()
      this.oasisResidentNext = this.oasisResidentStart
    }
    if (process.env.WORLD === REALITY_WORLD) {
      const data=realityResident()
      data.zone='apartment'
      if(!this.realityCollision.hit(data.position)){
        data.avatar='asset://avatar.vrm'
        this.realityRoute=chooseGuideRoute(data.position,this.realityCollision)
        this.realityGuide=this.world.entities.add(data,false)
        console.log('REALITY_GUIDE_ROUTE '+JSON.stringify(this.realityRoute))
        this.realityGuideStart=this.getTime()
        this.realityGuideNext=this.realityGuideStart
      }
    }
    // watch settings changes
    this.world.settings.on('change', this.saveSettings)
    // queue first save
    if (SAVE_INTERVAL) {
      this.saveTimerId = setTimeout(this.save, SAVE_INTERVAL * 1000)
    }
  }

  preFixedUpdate() {
    this.flush()
    const now = this.getTime()
    if (this.realityGuide && now>=this.realityGuideNext){
      this.realityGuideNext=now+.2
      const p=guidePose(now-this.realityGuideStart,this.realityRoute)
      if(p&&this.realityCollision.clear(this.realityGuide.data.position,p)){
        const pose={id:REALITY_GUIDE,p}
        this.realityGuide.modify(pose)
        this.send('entityModified',pose)
      }
    }
    if (this.oasisResident && now >= this.oasisResidentNext) {
      this.oasisResidentNext = now + 0.2
      const pose = residentPose(now - this.oasisResidentStart)
      this.oasisResident.modify(pose)
      this.send('entityModified', pose)
    }
  }

  send(name, data, ignoreSocketId) {
    // console.log('->>>', name, data)
    const packet = writePacket(name, data)
    const scoped=process.env.WORLD===REALITY_WORLD&&['entityAdded','entityModified','entityRemoved'].includes(name)
    const entityId=name==='entityRemoved'?data:data?.id
    const zone=scoped?(data?.zone||this.sockets.get(entityId)?.realityZone||(entityId===REALITY_GUIDE?'apartment':null)):null
    this.sockets.forEach(socket => {
      if (socket.id === ignoreSocketId) return
      if(scoped&&(!zone||socket.realityZone!==zone))return
      socket.sendPacket(packet)
    })
  }

  sendTo(socketId, name, data) {
    const socket = this.sockets.get(socketId)
    socket?.send(name, data)
  }

  checkSockets() {
    // see: https://www.npmjs.com/package/ws#how-to-detect-and-close-broken-connections
    const dead = []
    this.sockets.forEach(socket => {
      if (!socket.alive) {
        dead.push(socket)
      } else {
        socket.ping()
      }
    })
    dead.forEach(socket => socket.disconnect())
  }

  enqueue(socket, method, data) {
    if (process.env.WORLD === REALITY_WORLD && !['onEntityModified','onPing','onCommand'].includes(method)) return
    this.queue.push([socket, method, data])
  }

  flush() {
    while (this.queue.length) {
      try {
        const [socket, method, data] = this.queue.shift()
        this[method]?.(socket, data)
      } catch (err) {
        console.error(err)
      }
    }
  }

  getTime() {
    return performance.now() / 1000 // seconds
  }

  save = async () => {
    const counts = {
      upsertedBlueprints: 0,
      upsertedApps: 0,
      deletedApps: 0,
    }
    const now = moment().toISOString()
    // blueprints
    for (const id of this.dirtyBlueprints) {
      const blueprint = this.world.blueprints.get(id)
      try {
        const record = {
          id: blueprint.id,
          data: JSON.stringify(blueprint),
        }
        await this.db('blueprints')
          .insert({ ...record, createdAt: now, updatedAt: now })
          .onConflict('id')
          .merge({ ...record, updatedAt: now })
        counts.upsertedBlueprints++
        this.dirtyBlueprints.delete(id)
      } catch (err) {
        console.log(`error saving blueprint: ${blueprint.id}`)
        console.error(err)
      }
    }
    // app entities
    for (const id of this.dirtyApps) {
      const entity = this.world.entities.get(id)
      if (entity) {
        // it needs creating/updating
        if (entity.data.uploader || entity.data.mover) {
          continue // ignore while uploading or moving
        }
        try {
          const data = cloneDeep(entity.data)
          data.state = null
          const record = {
            id: entity.data.id,
            data: JSON.stringify(entity.data),
          }
          await this.db('entities')
            .insert({ ...record, createdAt: now, updatedAt: now })
            .onConflict('id')
            .merge({ ...record, updatedAt: now })
          counts.upsertedApps++
          this.dirtyApps.delete(id)
        } catch (err) {
          console.log(`error saving entity: ${entity.data.id}`)
          console.error(err)
        }
      } else {
        // it was removed
        await this.db('entities').where('id', id).delete()
        counts.deletedApps++
        this.dirtyApps.delete(id)
      }
    }
    // log
    const didSave = counts.upsertedBlueprints > 0 || counts.upsertedApps > 0 || counts.deletedApps > 0
    if (didSave) {
      console.log(
        `world saved (${counts.upsertedBlueprints} blueprints, ${counts.upsertedApps} apps, ${counts.deletedApps} apps removed)`
      )
    }
    // queue again
    this.saveTimerId = setTimeout(this.save, SAVE_INTERVAL * 1000)
  }

  saveSettings = async () => {
    const data = this.world.settings.serialize()
    const value = JSON.stringify(data)
    await this.db('config')
      .insert({
        key: 'settings',
        value,
      })
      .onConflict('key')
      .merge({
        value,
      })
  }

  async onConnection(ws, params) {
    try {
      // check player limit
      const playerLimit = this.world.settings.playerLimit
      if (isNumber(playerLimit) && playerLimit > 0 && this.sockets.size >= playerLimit) {
        const packet = writePacket('kick', 'player_limit')
        ws.send(packet)
        ws.close()
        return
      }

      // check connection params
      let authToken = params.authToken
      let name = params.name
      let avatar = params.avatar

      const reality=process.env.WORLD===REALITY_WORLD
      const zone=reality?(params.zone||'apartment'):null
      if(reality){
        if(!validZone(zone)||(zone==='hall'&&!this.realityHallEnabled)){ws.send(writePacket('kick','invalid_destination'));ws.close();return}
        authToken=null;name=null;avatar=null
      }

      // get or create user
      let user
      let realityId=null
      if(reality&&typeof params.realityCookie==='string'){
        const claims=await readJWT(params.realityCookie)
        if(claims?.purpose==='oasis-reality-visitor'&&typeof claims.userId==='string'&&/^[0-9a-f-]{36}$/.test(claims.userId)&&Number.isFinite(claims.exp)&&claims.exp>Date.now()/1000){
          realityId=claims.userId
          user=await this.db('users').where('id',realityId).first()
        }
      }
      if (authToken) {
        try {
          const { userId } = await readJWT(authToken)
          user = await this.db('users').where('id', userId).first()
        } catch (err) {
          console.error('failed to read authentication token')
        }
      }
      if (!user) {
        user = {
          id: realityId||uuid(),
          name: 'Anonymous',
          avatar: null,
          rank: 0,
          createdAt: moment().toISOString(),
        }
        if(reality){await this.db('users').insert(user).onConflict('id').ignore();user=await this.db('users').where('id',user.id).first()}
        else{await this.db('users').insert(user);authToken=await createJWT({userId:user.id})}
      }

      // disconnect if user already in this world
      if (this.sockets.has(user.id)) {
        const packet = writePacket('kick', 'duplicate_user')
        ws.send(packet)
        ws.close()
        return
      }

      // livekit options
      const livekit = await this.world.livekit.serialize(user.id)

      // create socket
      const socket = new Socket({ id: user.id, ws, network: this })

      if(reality)socket.realityZone=zone
      // spawn player
      socket.player = this.world.entities.add(
        {
          id: user.id,
          type: 'player',
          position: reality&&zone==='hall'?HALL_SPAWN.slice():this.spawn.position.slice(),
          ...(reality?{zone}:{}),
          quaternion: this.spawn.quaternion.slice(),
          owner: socket.id, // deprecated, same as userId
          userId: user.id, // deprecated, same as userId
          name: process.env.WORLD === REALITY_WORLD ? 'Visitor '+user.id.slice(0,6) : name || user.name,
          health: HEALTH_MAX,
          avatar: user.avatar || this.world.settings.avatar?.url || 'asset://avatar.vrm',
          sessionAvatar: avatar || null,
          rank: reality?0:user.rank,
          enteredAt: Date.now(),
        },
        true
      )

      // send snapshot
      socket.send('snapshot', {
        id: socket.id,
        serverTime: performance.now(),
        assetsUrl: process.env.ASSETS_BASE_URL,
        apiUrl: process.env.PUBLIC_API_URL,
        maxUploadSize: process.env.PUBLIC_MAX_UPLOAD_SIZE,
        collections: this.world.collections.serialize(),
        settings: this.world.settings.serialize(),
        chat: this.world.chat.serialize(),
        ai: this.world.ai.serialize(),
        blueprints: this.world.blueprints.serialize(),
        entities: this.world.entities.serialize().filter(e=>!reality||(e.type==='player'&&e.zone===zone)),
        ...(reality?{zone,...(zone==='apartment'?{workbench:{...this.realityTasks.publicWorkbench(),anchor:this.workbenchAnchor}}:{})}:{}),
        livekit,
        authToken: reality?null:authToken,
        hasAdminCode: reality?false:!!process.env.ADMIN_CODE,
      })

      this.sockets.set(socket.id, socket)

      // enter events on the server are sent after the snapshot.
      // on the client these are sent during PlayerRemote.js entity instantiation!
      this.world.events.emit('enter', { playerId: socket.player.data.id })
    } catch (err) {
      console.error(err)
    }
  }

  onChatAdded = async (socket, msg) => {
    // Trust the authenticated socket, never a client-supplied sender identity.
    if (typeof msg?.body !== 'string' || !msg.body.trim() || msg.body.length > 1000) return
    const now = this.getTime()
    if (now - (socket.oasisChatLast ?? -Infinity) < 0.5) return
    socket.oasisChatLast = now
    const safe = {id:uuid(),from:String(socket.player.data.name||'Visitor').slice(0,80),fromId:socket.player.data.id,body:msg.body.trim(),createdAt:new Date().toISOString()}
    this.world.chat.add(safe, false)
    this.send('chatAdded', safe, socket.id)
  }

  onCommand = async (socket, data) => {
    const { args } = data || {}
    if (!Array.isArray(args) || !args.length || args.length > 30 || args.some(a=>typeof a!=='string'||a.length>180)) return
    if (process.env.WORLD === REALITY_WORLD){
      if(!this.realityGuide||socket.realityZone!=='apartment')return
      if(args[0]==='task'||args[0]==='workbench'){
        const shared=args[0]==='workbench'
        const now=this.getTime()
        if(now-(socket.realityTaskLast??-Infinity)<2)return
        socket.realityTaskLast=now
        const instruction=args.slice(1).join(' ')
        const evidence=shared&&instruction.trim().toLowerCase()==='reset'?await this.realityTasks.resetWorkbench():await this.realityTasks.run(socket.id,instruction,{shared})
        if(evidence.workbench){
          const update={...evidence.workbench,anchor:this.workbenchAnchor}
          for(const peer of this.sockets.values())if(peer.realityZone==='apartment'&&!peer.closed)peer.send('realityWorkbench',update)
        }
        if(socket.closed||this.sockets.get(socket.id)!==socket)return
        const body=evidence.error||(!evidence.result?'Shared workbench reset.':('Research chamber: '+(evidence.result.success?'validated placement':'declined — '+evidence.result.reason)+'. '+evidence.result.probes+' calibration probes; '+evidence.result.replans+' replans. Saved experience records: '+evidence.experienceCount+'.'))
        socket.send('chatAdded',{id:uuid(),from:GUIDE_NAME,fromId:REALITY_GUIDE,body,taskEvidence:{...evidence,workbench:undefined},createdAt:new Date().toISOString()})
        return
      }
      if(args[0]!=='guide')return
      const now=this.getTime()
      if(now-(socket.realityGuideLast??-Infinity)<2)return
      socket.realityGuideLast=now
      const result=answerRealityGuide(args.slice(1).join(' '),socket.realityGuideContext)
      socket.realityGuideContext={topic:result.topic}
      socket.send('chatAdded',{id:uuid(),from:GUIDE_NAME,fromId:REALITY_GUIDE,body:result.body,createdAt:new Date().toISOString()})
      return
    }
    if (args[0] === 'guide' && this.oasisResident) {
      const now = this.getTime()
      if (now - (socket.oasisGuideLast ?? -Infinity) < 2) return
      socket.oasisGuideLast = now
      socket.send('chatAdded',{id:uuid(),from:RESIDENT_NAME,fromId:RESIDENT_ID,body:guideReply(args.slice(1).join(' ')),createdAt:new Date().toISOString()})
      return
    }
    // handle slash commands
    const player = socket.player
    const playerId = player.data.id
    const [cmd, arg1, arg2] = args
    // become admin command
    if (cmd === 'admin') {
      const code = arg1
      if (process.env.ADMIN_CODE && process.env.ADMIN_CODE === code) {
        const id = player.data.id
        const userId = player.data.userId
        const granted = !player.isAdmin()
        let rank
        if (granted) {
          rank = Ranks.ADMIN
        } else {
          rank = Ranks.VISITOR
        }
        player.modify({ rank })
        this.send('entityModified', { id, rank })
        socket.send('chatAdded', {
          id: uuid(),
          from: null,
          fromId: null,
          body: granted ? 'Admin granted!' : 'Admin revoked!',
          createdAt: moment().toISOString(),
        })
        await this.db('users').where('id', userId).update({ rank })
      }
    }
    if (cmd === 'name') {
      const name = arg1
      if (name) {
        const id = player.data.id
        const userId = player.data.userId
        player.data.name = name
        player.modify({ name })
        this.send('entityModified', { id, name })
        socket.send('chatAdded', {
          id: uuid(),
          from: null,
          fromId: null,
          body: `Name set to ${name}!`,
          createdAt: moment().toISOString(),
        })
        await this.db('users').where('id', userId).update({ name })
      }
    }
    if (cmd === 'spawn') {
      const op = arg1
      this.onSpawnModified(socket, op)
    }
    if (cmd === 'chat') {
      const op = arg1
      if (op === 'clear' && socket.player.isBuilder()) {
        this.world.chat.clear(true)
      }
    }
    if (cmd === 'server') {
      const op = arg1
      if (op === 'stats') {
        function send(body) {
          socket.send('chatAdded', {
            id: uuid(),
            from: null,
            fromId: null,
            body,
            createdAt: moment().toISOString(),
          })
        }
        const stats = await this.world.monitor.getStats()
        send(`CPU: ${stats.currentCPU.toFixed(3)}%`)
        send(
          `Memory: ${stats.currentMemory} / ${stats.maxMemory} MB (${((stats.currentMemory / stats.maxMemory) * 100).toFixed(1)}%)`
        )
      }
    }
    // emit event for all except admin
    if (cmd !== 'admin') {
      this.world.events.emit('command', { playerId, args })
    }
  }

  onModifyRank = async (socket, data) => {
    if (!socket.player.isAdmin()) return
    const { playerId, rank } = data
    if (!playerId) return
    if (![Ranks.VISITOR, Ranks.BUILDER, Ranks.ADMIN].includes(rank)) return
    const player = this.world.entities.get(playerId)
    if (!player || !player.isPlayer) return
    player.modify({ rank })
    this.send('entityModified', { id: playerId, rank })
    await this.db('users').where('id', playerId).update({ rank })
  }

  onKick = (socket, playerId) => {
    const player = this.world.entities.get(playerId)
    if (!player) return
    // admins can kick builders + visitors
    // builders can kick visitors
    // visitors cannot kick anyone
    if (socket.player.data.rank <= player.data.rank) return
    const tSocket = this.sockets.get(playerId)
    if (!tSocket) return
    tSocket.send('kick', 'moderation')
    tSocket.disconnect()
  }

  onMute = (socket, data) => {
    const player = this.world.entities.get(data.playerId)
    if (!player) return
    // admins can mute builders + visitors
    // builders can mute visitors
    // visitors cannot mute anyone
    if (socket.player.data.rank <= player.data.rank) return
    this.world.livekit.setMuted(data.playerId, data.muted)
  }

  onBlueprintAdded = (socket, blueprint) => {
    if (!socket.player.isBuilder()) {
      return console.error('player attempted to add blueprint without builder permission')
    }
    this.world.blueprints.add(blueprint)
    this.send('blueprintAdded', blueprint, socket.id)
    this.dirtyBlueprints.add(blueprint.id)
  }

  onBlueprintModified = (socket, data) => {
    if (!socket.player.isBuilder()) {
      return console.error('player attempted to modify blueprint without builder permission')
    }
    if (!data || typeof data.id !== 'string') return
    const blueprint = this.world.blueprints.get(data.id)
    if (!blueprint) return
    // if new version is greater than current version, allow it
    if (data.version > blueprint.version) {
      this.world.blueprints.modify(data)
      this.send('blueprintModified', data, socket.id)
      this.dirtyBlueprints.add(data.id)
    }
    // otherwise, send a revert back to client, because someone else modified before them
    else {
      socket.send('blueprintModified', blueprint)
    }
  }

  onEntityAdded = (socket, data) => {
    if (!socket.player.isBuilder()) {
      return console.error('player attempted to add entity without builder permission')
    }
    if (!data || data.type !== 'app' || typeof data.id !== 'string' || this.world.entities.get(data.id)) return
    const entity = this.world.entities.add(data)
    this.send('entityAdded', data, socket.id)
    if (entity.isApp) this.dirtyApps.add(entity.data.id)
  }

  onEntityModified = async (socket, data) => {
    if (!data || typeof data !== 'object' || typeof data.id !== 'string') return
    const entity = this.world.entities.get(data.id)
    if (!entity) return
    if (process.env.WORLD === REALITY_WORLD) {
      // Separate, private capture preview: only finite, bounded self-motion is accepted.
      if (!entity.isPlayer || entity.data.id !== socket.player?.data.id || Object.keys(data).some(k=>!['id','p'].includes(k))) return
      const now=this.getTime()
      const elapsed=now-(socket.realityMotionTime??now-.1)
      if(elapsed<.05)return
      socket.realityMotionTime=now
      if(!validZoneMotion(socket.realityZone,entity.data.position,data.p,elapsed)||(socket.realityZone==='apartment'&&!bodyClear(this.realityCollision,entity.data.position,data.p))){
        socket.send('entityModified',{id:data.id,p:entity.data.position})
        return
      }
      const pose={id:data.id,p:data.p}
      entity.modify(pose)
      this.send('entityModified',pose,socket.id)
      return
    }
    // A client may update its own movement/profile, never its rank or another player.
    if (entity.isPlayer) {
      if (entity.data.id !== socket.player.data.id) return
      const allowed = new Set(['id', 'p', 'q', 'm', 'a', 'g', 'e', 'ef', 't', 'name', 'avatar', 'sessionAvatar'])
      if (Object.keys(data).some(key => !allowed.has(key))) return
    } else if (entity.isApp) {
      if (!socket.player.isBuilder()) return
      const allowed = new Set(['id', 'blueprint', 'uploader', 'mover', 'position', 'quaternion', 'scale', 'pinned', 'state'])
      if (Object.keys(data).some(key => !allowed.has(key))) return
    } else {
      return
    }
    entity.modify(data)
    this.send('entityModified', data, socket.id)
    if (entity.isApp) {
      // mark for saving
      this.dirtyApps.add(entity.data.id)
    }
    if (entity.isPlayer) {
      // persist player name and avatar changes
      const changes = {}
      let changed
      if (data.hasOwnProperty('name')) {
        changes.name = data.name
        changed = true
      }
      if (data.hasOwnProperty('avatar')) {
        changes.avatar = data.avatar
        changed = true
      }
      if (changed) {
        await this.db('users').where('id', entity.data.userId).update(changes)
      }
    }
  }

  onEntityEvent = (socket, event) => {
    const [id, version, name, data] = event
    const entity = this.world.entities.get(id)
    entity?.onEvent(version, name, data, socket.id)
  }

  onEntityRemoved = (socket, id) => {
    if (!socket.player.isBuilder()) return console.error('player attempted to remove entity without builder permission')
    const entity = this.world.entities.get(id)
    if (!entity?.isApp) return
    this.world.entities.remove(id)
    this.send('entityRemoved', id, socket.id)
    this.dirtyApps.add(id)
  }

  onSettingsModified = (socket, data) => {
    if (!socket.player.isBuilder())
      return console.error('player attempted to modify settings without builder permission')
    const allowed = new Set(['title', 'desc', 'image', 'avatar', 'customAvatars', 'voice', 'rank', 'playerLimit', 'ao'])
    if (!data || !allowed.has(data.key)) return
    if (data.key === 'rank' && (!socket.player.isAdmin() || ![Ranks.VISITOR, Ranks.BUILDER].includes(data.value))) return
    this.world.settings.set(data.key, data.value)
    this.send('settingsModified', data, socket.id)
  }

  onSpawnModified = async (socket, op) => {
    if (!socket.player.isBuilder()) {
      return console.error('player attempted to modify spawn without builder permission')
    }
    const player = socket.player
    if (op === 'set') {
      this.spawn = { position: player.data.position.slice(), quaternion: player.data.quaternion.slice() }
    } else if (op === 'clear') {
      this.spawn = { position: [0, 0, 0], quaternion: [0, 0, 0, 1] }
    } else {
      return
    }
    const data = JSON.stringify(this.spawn)
    await this.db('config')
      .insert({
        key: 'spawn',
        value: data,
      })
      .onConflict('key')
      .merge({
        value: data,
      })
    socket.send('chatAdded', {
      id: uuid(),
      from: null,
      fromId: null,
      body: op === 'set' ? 'Spawn updated' : 'Spawn cleared',
      createdAt: moment().toISOString(),
    })
  }

  onPlayerTeleport = (socket, data) => {
    if (!socket.player.isBuilder() || !data) return
    this.sendTo(data.networkId, 'playerTeleport', data)
  }

  onPlayerPush = (socket, data) => {
    if (!socket.player.isBuilder() || !data) return
    this.sendTo(data.networkId, 'playerPush', data)
  }

  onPlayerSessionAvatar = (socket, data) => {
    if (!socket.player.isBuilder() || !data) return
    this.sendTo(data.networkId, 'playerSessionAvatar', data.avatar)
  }

  onAi = (socket, action) => {
    if (!socket.player.isBuilder()) {
      return console.error('player attempted to use ai but they are not a builder')
    }
    this.world.ai.onAction(action)
  }

  onPing = (socket, time) => {
    socket.send('pong', time)
  }

  onDisconnect = (socket, code) => {
    this.world.livekit.clearModifiers(socket.id)
    socket.player.destroy(true)
    this.sockets.delete(socket.id)
  }
}
