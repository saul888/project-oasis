import 'ses'
import '../core/lockdown'
import './bootstrap'

import fs from 'fs-extra'
import path from 'path'
import Fastify from 'fastify'
import ws from '@fastify/websocket'
import cors from '@fastify/cors'
import compress from '@fastify/compress'
import statics from '@fastify/static'
import multipart from '@fastify/multipart'

import { createServerWorld } from '../core/createServerWorld'
import { getDB } from './db'
import { Storage } from './Storage'
import { assets } from './assets'
import { collections } from './collections'
import { cleaner } from './cleaner'
import { randomUUID } from 'node:crypto'
import { readJWT, createJWT } from '../core/utils-server'
import { REALITY_WORLD } from '../core/extras/realitySpace'
import { seedGenesis } from './seedGenesis'

const rootDir = path.join(__dirname, '../')
const worldDir = path.join(rootDir, process.env.WORLD)
const port = process.env.PORT

// check envs
if (!process.env.WORLD) {
  throw new Error('[envs] WORLD not set')
}
if (!process.env.PORT) {
  throw new Error('[envs] PORT not set')
}
if (!process.env.JWT_SECRET || process.env.JWT_SECRET.trim().length < 32) {
  throw new Error('[envs] JWT_SECRET must be at least 32 characters')
}
if (!process.env.ADMIN_CODE || process.env.ADMIN_CODE.trim().length < 16) {
  throw new Error('[envs] ADMIN_CODE must be at least 16 characters')
}
if (!process.env.SAVE_INTERVAL) {
  throw new Error('[envs] SAVE_INTERVAL not set')
}
if (!process.env.PUBLIC_MAX_UPLOAD_SIZE) {
  throw new Error('[envs] PUBLIC_MAX_UPLOAD_SIZE not set')
}
if (!process.env.PUBLIC_WS_URL) {
  throw new Error('[envs] PUBLIC_WS_URL not set')
}
if (!process.env.PUBLIC_WS_URL.startsWith('ws')) {
  throw new Error('[envs] PUBLIC_WS_URL must start with ws:// or wss://')
}
if (!process.env.PUBLIC_API_URL) {
  throw new Error('[envs] PUBLIC_API_URL must be set')
}
if (!process.env.ASSETS) {
  throw new Error(`[envs] ASSETS must be set to 'local' or 's3'`)
}
if (!process.env.ASSETS_BASE_URL) {
  throw new Error(`[envs] ASSETS_BASE_URL must be set`)
}
if (process.env.ASSETS === 's3' && !process.env.ASSETS_S3_URI) {
  throw new Error(`[envs] ASSETS_S3_URI must be set when using ASSETS=s3`)
}

const fastify = Fastify({ logger: { level: 'error' } })

// create world folder if needed
await fs.ensureDir(worldDir)

// init assets
await assets.init({ rootDir, worldDir })

// init collections
await collections.init({ rootDir, worldDir })

// init db
const db = await getDB({ worldDir })
await seedGenesis({ db, assets, worldDir })

// init cleaner
await cleaner.init({ db })

// init storage
const storage = new Storage(path.join(worldDir, '/storage.json'))

// create world
const world = createServerWorld()
await world.init({
  assetsDir: assets.dir,
  assetsUrl: assets.url,
  db,
  assets,
  storage,
  collections: collections.list,
})

fastify.register(cors)
fastify.register(compress)
fastify.get('/', async (req, reply) => {
  if (process.env.WORLD === REALITY_WORLD) return reply.redirect('/reality/?session=1')
  const title = world.settings.title || 'World'
  const desc = world.settings.desc || ''
  const image = world.resolveURL(world.settings.image?.url) || ''
  const url = process.env.ASSETS_BASE_URL
  const filePath = path.join(__dirname, 'public', 'index.html')
  let html = fs.readFileSync(filePath, 'utf-8')
  html = html.replaceAll('{url}', url)
  html = html.replaceAll('{title}', title)
  html = html.replaceAll('{desc}', desc)
  html = html.replaceAll('{image}', image)
  reply.type('text/html').send(html)
})
// Static v11 supplies a Fastify reply instead of a raw Node response.
function setStaticHeader(response, name, value) {
  if (typeof response.header === 'function') response.header(name, value)
  else response.setHeader(name, value)
}
fastify.register(statics, {
  root: path.join(__dirname, 'public'),
  prefix: '/',
  decorateReply: false,
  setHeaders: res => {
    setStaticHeader(res, 'Cache-Control', 'no-cache, no-store, must-revalidate')
    setStaticHeader(res, 'Pragma', 'no-cache')
    setStaticHeader(res, 'Expires', '0')
  },
})
if (world.assetsDir) {
  fastify.register(statics, {
    root: world.assetsDir,
    prefix: '/assets/',
    decorateReply: false,
    setHeaders: res => {
      // all assets are hashed & immutable so we can use aggressive caching
      setStaticHeader(res, 'Cache-Control', 'public, max-age=31536000, immutable') // 1 year
      setStaticHeader(res, 'Expires', new Date(Date.now() + 31536000000).toUTCString()) // older browsers
    },
  })
}
const maxUploadMB = Number(process.env.PUBLIC_MAX_UPLOAD_SIZE)
if (!Number.isFinite(maxUploadMB) || maxUploadMB <= 0 || maxUploadMB > 200) {
  throw new Error('[envs] PUBLIC_MAX_UPLOAD_SIZE must be between 0 and 200 MB')
}
fastify.register(multipart, {
  limits: { fileSize: Math.floor(maxUploadMB * 1024 * 1024), files: 1, parts: 2 },
})
if (process.env.WORLD === REALITY_WORLD) {
  // Do not expose the world directory, database, or arbitrary paths.
  const allowedFiles = {
    '': ['index.html','text/html; charset=utf-8'],
    'viewer.js': ['viewer.js','text/javascript; charset=utf-8'],
    'engine/playcanvas.mjs': ['engine/playcanvas.mjs','text/javascript; charset=utf-8'],
    'engine/LICENSE': ['engine/LICENSE','text/plain; charset=utf-8'],
    'session.js': ['session.js','text/javascript; charset=utf-8'],
    'apartment.sog': ['apartment.sog','application/octet-stream'],
    'apartment-reduced.sog': ['apartment-reduced.sog','application/octet-stream'],
    'reduced.json': ['reduced.json','application/json'],
    'capture.json': ['capture.json','application/json'],
    'hall.json': ['hall.json','application/json'],
    'hall.sog': ['hall.sog','application/octet-stream'],
    'collision.json': ['collision.json','application/json'],
    'human.glb': ['human.glb','model/gltf-binary'],
    'human.json': ['human.json','application/json'],
    'human-license.txt': ['genesis-human-LICENSE.txt','text/plain; charset=utf-8'],
  }
  for (const [route,[file,type]] of Object.entries(allowedFiles)) {
    const source = path.join(rootDir,'world-reality-lab',file)
    fastify.get('/reality/'+route, async (req,reply)=>{
      const stat=await fs.stat(source).catch(()=>null)
      if(!stat?.isFile()) return reply.code(404).send()
      if(route===''){
        const token=realityCookie(req)
        const claims=token?await readJWT(token):null
        if(!validRealityIdentity(claims)){
          const issued=await createJWT({purpose:'oasis-reality-visitor',userId:randomUUID(),exp:Math.floor(Date.now()/1000)+30*86400})
          const secure=process.env.PUBLIC_WS_URL.startsWith('wss:')?'; Secure':''
          reply.header('Set-Cookie','oasis_reality='+issued+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=2592000'+secure)
        }
        reply.header('Cache-Control','no-store')
      }
      return reply.type(type).send(fs.createReadStream(source))
    })
  }
}
fastify.register(ws, process.env.WORLD===REALITY_WORLD?{options:{maxPayload:8192}}:{})
fastify.register(worldNetwork)

const publicEnvs = {}
for (const key in process.env) {
  if (key.startsWith('PUBLIC_')) {
    const value = process.env[key]
    publicEnvs[key] = value
  }
}
if (['world-genesis','world-genesis-next'].includes(process.env.WORLD)) {
  publicEnvs.PUBLIC_OASIS_GENESIS = '1'
  const skyPath = path.join(worldDir,'genesis-sky.hdr')
  if (await fs.pathExists(skyPath)) {
    const skyBytes = await fs.readFile(skyPath)
    if (skyBytes.length <= 8*1024*1024 && /^#\?(RADIANCE|RGBE)/.test(skyBytes.subarray(0,20).toString())) {
      publicEnvs.PUBLIC_OASIS_PHOTO_SKY = '/oasis/sky.hdr'
      if (process.env.OASIS_SUNNY_SKY === '1') publicEnvs.PUBLIC_OASIS_SUNNY = '1'
      fastify.get('/oasis/sky.hdr', async (req,reply)=>reply.type('application/octet-stream').send(skyBytes))
    }
  }
}
const envsCode = `
  if (!globalThis.env) globalThis.env = {}
  globalThis.env = ${JSON.stringify(publicEnvs)}
`
fastify.get('/env.js', async (req, reply) => {
  reply.type('application/javascript').send(envsCode)
})

// Preview policy: only an authenticated, connected builder may upload assets.
async function requireBuilder(req, reply) {
  const token = /^Bearer (\S+)$/.exec(req.headers.authorization || '')?.[1]
  const claims = token ? await readJWT(token) : null
  if (!claims?.userId) return reply.code(401).send({ error: 'Authentication required' })
  const socket = world.network.sockets.get(claims.userId)
  if (!socket?.player || !socket.player.isBuilder()) {
    return reply.code(403).send({ error: 'Builder permission required' })
  }
}
const assetExt = /\.(glb|gltf|vrm|hyp|png|jpe?g|webp|gif|hdr|ktx2|mp3|wav|ogg|mp4|webm|json)$/i
fastify.post('/api/upload', { preHandler: requireBuilder }, async (req, reply) => {
  const mp = await req.file()
  if (!mp) return reply.code(400).send({ error: 'File required' })
  if (!assetExt.test(mp.filename) || /[\\/]/.test(mp.filename)) {
    mp.file.resume()
    return reply.code(415).send({ error: 'Unsupported asset type' })
  }
  // collect into buffer
  const chunks = []
  for await (const chunk of mp.file) {
    chunks.push(chunk)
  }
  if (mp.file.truncated) return reply.code(413).send({ error: 'File too large' })
  const buffer = Buffer.concat(chunks)
  // convert to file
  const file = new File([buffer], mp.filename, {
    type: mp.mimetype || 'application/octet-stream',
  })
  // upload
  await assets.upload(file)
})

fastify.get('/api/upload-check', { preHandler: requireBuilder }, async (req, reply) => {
  if (typeof req.query?.filename !== 'string' || !/^[a-f0-9]{64}\.[a-z0-9]+$/.test(req.query.filename)) {
    return reply.code(400).send({ error: 'Invalid asset filename' })
  }
  const exists = await assets.exists(req.query.filename)
  return { exists }
})

fastify.get('/health', async (request, reply) => {
  try {
    // Basic health check
    const health = {
      status: 'ok',
      timestamp: new Date().toISOString(),
      uptime: process.uptime(),
    }

    return reply.code(200).send(health)
  } catch (error) {
    console.error('Health check failed:', error)
    return reply.code(503).send({
      status: 'error',
      timestamp: new Date().toISOString(),
    })
  }
})

fastify.get('/status', async (request, reply) => {
  try {
    const status = {
      uptime: Math.round(world.time),
      protected: Boolean(process.env.ADMIN_CODE),
      connectedUsers: [],
      commitHash: process.env.COMMIT_HASH,
    }
    // Do not publish player identities or positions on an anonymous endpoint.
    status.connectedCount = world.network.sockets.size

    return reply.code(200).send(status)
  } catch (error) {
    console.error('Status failed:', error)
    return reply.code(503).send({
      status: 'error',
      timestamp: new Date().toISOString(),
    })
  }
})

fastify.setErrorHandler((err, req, reply) => {
  console.error(err)
  reply.status(err.statusCode >= 400 && err.statusCode < 500 ? err.statusCode : 500).send()
})

try {
  await fastify.listen({ port, host: '0.0.0.0' })
} catch (err) {
  console.error(err)
  console.error(`failed to launch on port ${port}`)
  process.exit(1)
}

function realityCookie(req) {
  const match=String(req.headers.cookie||'').match(/(?:^|;\s*)oasis_reality=([A-Za-z0-9_.-]{1,2048})(?:;|$)/)
  return match?.[1]||null
}
function validRealityIdentity(claims) {
  return claims?.purpose==='oasis-reality-visitor'&&typeof claims.userId==='string'&&/^[0-9a-f-]{36}$/.test(claims.userId)&&Number.isFinite(claims.exp)&&claims.exp>Date.now()/1000
}
async function worldNetwork(fastify) {
  fastify.get('/ws', { websocket: true }, (ws, req) => {
    if(process.env.WORLD===REALITY_WORLD){
      const origin=req.headers.origin
      const expected=new URL(process.env.PUBLIC_WS_URL.replace(/^ws/,'http')).origin
      const allowedOrigins=new Set([expected])
      // Accept the other explicit loopback alias only for a local HTTP development origin.
      const configured=new URL(expected)
      if(configured.protocol==='http:'&&['localhost','127.0.0.1'].includes(configured.hostname)){
        configured.hostname=configured.hostname==='localhost'?'127.0.0.1':'localhost'
        allowedOrigins.add(configured.origin)
      }
      if(origin&&!allowedOrigins.has(origin)){ws.close(1008,'Invalid origin');return}
      world.network.onConnection(ws,{...req.query,realityCookie:realityCookie(req)})
    }else world.network.onConnection(ws, req.query)
  })
}

console.log(`server listening on port ${port}`)

// Graceful shutdown
process.on('SIGINT', async () => {
  await fastify.close()
  process.exit(0)
})

process.on('SIGTERM', async () => {
  await fastify.close()
  process.exit(0)
})
