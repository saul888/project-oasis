// Integration test only: use a disposable, local OASIS test server.
import assert from 'node:assert/strict'
import { readPacket, writePacket } from '../src/core/packets.js'
const base = 'http://127.0.0.1:3000'
const sockets = []
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms))
async function connect(name) {
  const ws = new WebSocket('ws://127.0.0.1:3000/ws?name=' + encodeURIComponent(name))
  sockets.push(ws)
  ws.binaryType = 'arraybuffer'
  const messages = []
  ws.addEventListener('message', e => messages.push(readPacket(Buffer.from(e.data))))
  function send(type, data) { ws.send(writePacket(type, data)) }
  async function next(method, predicate = () => true) {
    const until = Date.now() + 10000
    while (Date.now() < until) {
      const i = messages.findIndex(([m,d]) => m === method && predicate(d))
      if (i >= 0) return messages.splice(i, 1)[0][1]
      if (ws.readyState === WebSocket.CLOSED) throw new Error('Socket closed before ' + method)
      await sleep(25)
    }
    throw new Error('Timed out waiting for ' + method)
  }
  const snapshot = await next('onSnapshot')
  assert.ok(snapshot.id && snapshot.authToken)
  return { ws, snapshot, send, next }
}
async function barrier(client, value) {
  client.send('ping', value)
  await client.next('onPong', data => data === value)
}
try {
  const alice = await connect('OasisTestA')
  const bob = await connect('OasisTestB')
  const a = alice.snapshot.id, b = bob.snapshot.id
  assert.notEqual(a,b)
  assert.ok(bob.snapshot.entities.some(e => e.id === a && e.type === 'player'))
  alice.send('entityModified',{id:a,p:[1,0,2]})
  await bob.next('onEntityModified',d => d.id === a && d.p?.[0] === 1)
  console.log('PASS two independent sessions and movement synchronization')
  // Negative tests are scoped to this isolated CI process.
  alice.send('entityModified',{id:a,rank:2})
  alice.send('entityModified',{id:b,name:'unauthorized-change'})
  await barrier(alice,12345)
  const observer = await connect('OasisTestObserver')
  const entities = observer.snapshot.entities
  assert.equal(entities.find(e=>e.id===a).rank,0)
  assert.equal(entities.find(e=>e.id===b).name,'OasisTestB')
  console.log('PASS visitor rank and cross-player mutation rejected')
  const response = await fetch(base+'/api/upload-check?filename='+'a'.repeat(64)+'.glb',{
    headers:{Authorization:'Bearer '+alice.snapshot.authToken}
  })
  assert.equal(response.status,403)
  console.log('PASS authenticated visitor cannot use builder uploads')
  const status = await (await fetch(base+'/status')).json()
  assert.equal(status.connectedCount,3)
  assert.deepEqual(status.connectedUsers,[])
  console.log('PASS aggregate-only status with three connected users')
} finally {
  for (const ws of sockets) ws.close()
}
