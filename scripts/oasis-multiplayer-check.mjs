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
  // The optional resident must exist on both clients and remain server-controlled.
  if(process.env.OASIS_RESIDENTS==='1'){
    const npc=alice.snapshot.entities.find(e=>e.id==='oasis-guide-01')
    assert.ok(npc?.npc && npc.rank===0)
    assert.ok(bob.snapshot.entities.some(e=>e.id===npc.id))
    const pose=await bob.next('onEntityModified',d=>d.id===npc.id&&d.m===1)
    assert.ok(pose.p.every(Number.isFinite))
    alice.send('entityModified',{id:npc.id,name:'forged NPC'})
    alice.send('command',{args:['guide','controller']})
    const reply=await alice.next('onChatAdded',d=>d.fromId===npc.id)
    assert.match(reply.body,/left stick/)
    await barrier(alice,5567)
    console.log('PASS autonomous resident patrol, private guide response')
  }
  alice.send('chatAdded',{from:'Ari [NPC]',fromId:'oasis-guide-01',body:'Identity test'})
  const chat=await bob.next('onChatAdded',d=>d.body==='Identity test')
  assert.equal(chat.fromId,a)
  assert.equal(chat.from,'OasisTestA')
  console.log('PASS authenticated chat identity rejects forged resident sender')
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
