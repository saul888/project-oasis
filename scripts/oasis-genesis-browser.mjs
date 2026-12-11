import assert from 'node:assert/strict'
import fs from 'node:fs/promises'
import {pathToFileURL} from 'node:url'
import path from 'node:path'
import {readPacket} from '../src/core/packets.js'
const {chromium}=await import(pathToFileURL(path.join(process.env.OASIS_PLAYWRIGHT_DIR,'node_modules/playwright/index.mjs')).href)
const folder=process.env.OASIS_GENESIS_DIR||'world-genesis'
const manifest=JSON.parse(await fs.readFile(path.join(folder,'genesis-manifest.json'),'utf8'))
const sunny=process.env.OASIS_SUNNY_SKY==='1'
const human=await fs.readFile(path.join(folder,'genesis-human.json'),'utf8').then(JSON.parse).catch(()=>null)
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']})
const failures=[]
try {
  const page=await browser.newPage({viewport:{width:960,height:540}})
  await page.addInitScript(()=>{
    window.__oasisTestPad={id:'OASIS simulated generic Bluetooth pad',index:0,connected:false,mapping:'standard',axes:[0,0,0,0],buttons:Array.from({length:17},()=>({pressed:false,value:0}))}
    Object.defineProperty(navigator,'getGamepads',{configurable:true,value:()=>[window.__oasisTestPad]})
  })
  const movements=[]
  let photoSun=null
  let playerId=null
  page.on('websocket',ws=>{
    ws.on('framereceived',({payload})=>{
      if(!Buffer.isBuffer(payload))return
      const [method,data]=readPacket(payload)
      if(method==='onSnapshot')playerId=data.id
    })
    ws.on('framesent',({payload})=>{
      if(!Buffer.isBuffer(payload))return
      const [method,data]=readPacket(payload)
      if(method==='onEntityModified'&&data.id===playerId){
        movements.push({mode:data.m,position:data.p,t:Date.now()})
      }
    })
  })
  page.on('pageerror',e=>{failures.push(e.message); console.log('PAGE_ERROR '+e.message)})
  page.on('console',m=>{
    const line=m.text()
    if(m.type()==='error')console.log('BROWSER_ERROR '+line.slice(0,500))
    if(line.startsWith('OASIS_PHOTO_SUN ')){
      photoSun=JSON.parse(line.slice('OASIS_PHOTO_SUN '.length))
      console.log(line)
    }
  })
  // Exercise the real calibration page before loading the world.
  await page.goto('http://127.0.0.1:3000/gamepad.html',{waitUntil:'domcontentloaded',timeout:60000})
  await page.evaluate(()=>{window.__oasisTestPad.connected=true;window.__oasisTestPad.mapping=''})
  await page.locator('#save').waitFor({state:'visible'})
  await page.waitForFunction(()=>!document.getElementById('save').disabled)
  await page.locator('#map0').selectOption('3')
  await page.locator('#map1').selectOption('2')
  await page.locator('#map2').selectOption('1')
  await page.locator('#map3').selectOption('0')
  await page.locator('#save').click()
  const saved=await page.evaluate(()=>JSON.parse(localStorage.getItem('oasis.gamepad.profile.v1')))
  assert.deepEqual(saved.axes,[3,2,1,0])
  console.log('PASS calibration page saves nonstandard controller mapping locally')
  const sunnyResponse=sunny?page.waitForResponse(r=>r.url().endsWith('/oasis/sky.hdr')&&r.status()===200,{timeout:60000}):null
  const modelResponse=page.waitForResponse(r=>r.url().endsWith(manifest.model.sha256+'.glb')&&r.status()===200,{timeout:60000})
  const avatarResponse=human?page.waitForResponse(r=>r.url().endsWith(human.sha256+'.vrm')&&r.status()===200,{timeout:60000}):null
  await page.goto('http://127.0.0.1:3000/',{waitUntil:'domcontentloaded',timeout:60000})
  await page.locator('canvas').first().waitFor({state:'visible',timeout:60000})
  await modelResponse
  if(avatarResponse)await avatarResponse
  if(sunnyResponse)await sunnyResponse
  const view=await page.locator('canvas').first().boundingBox()
  assert.ok(view&&view.width>100&&view.height>100)
  // Asset HTTP success does not imply the scene has actually rendered.
  // Wait for a non-blank lower half; retain the last screenshot on failure.
  let shot, metrics
  for(let attempt=0;attempt<12;attempt++){
    await page.waitForTimeout(2500)
    shot=await page.screenshot({timeout:90000,path:path.join(folder,'genesis-browser.png')})
    metrics=await page.evaluate(async data=>{
    const im=new Image(); im.src='data:image/png;base64,'+data; await im.decode()
    const c=document.createElement('canvas');c.width=im.width;c.height=im.height
    const ctx=c.getContext('2d');ctx.drawImage(im,0,0)
    const {data:p}=ctx.getImageData(Math.floor(c.width*.3),5,Math.floor(c.width*.4),25)
    let bright=0
    for(let i=0;i<p.length;i+=4)if(p[i]+p[i+1]+p[i+2]>240)bright++
    const lower=ctx.getImageData(Math.floor(c.width*.15),Math.floor(c.height*.50),Math.floor(c.width*.70),Math.floor(c.height*.45)).data
    let geometry=0
    const colors=new Set()
    for(let i=0;i<lower.length;i+=4){
      const r=lower[i],g=lower[i+1],b=lower[i+2]
      if(Math.abs(r-168)+Math.abs(g-200)+Math.abs(b-229)>65)geometry++
      colors.add((r>>4)*256+(g>>4)*16+(b>>4))
    }
    return {sky:bright/(p.length/4),geometry:geometry/(lower.length/4),colors:colors.size}
    },shot.toString('base64'))
    console.log('FRAME_METRICS '+JSON.stringify(metrics))
    if(metrics.sky>.7&&metrics.geometry>.35&&metrics.colors>=12)break
  }
  assert.ok(metrics.sky>.7,'Top sky region still dark: '+metrics.sky)
  assert.ok(metrics.geometry>.35&&metrics.colors>=12,'Scene missing or blank: '+JSON.stringify(metrics))
  console.log('PASS visible daylight and nonblank scene '+JSON.stringify(metrics))
  if(sunny){
    for(let i=0;i<20&&!photoSun;i++)await page.waitForTimeout(500)
    assert.ok(photoSun?.contrast>8,'Photographic sun not measured; fallback is not acceptable')
    assert.ok(photoSun.direction[1]<0&&Math.abs(Math.hypot(...photoSun.direction)-1)<1e-5)
    const skyManifest=JSON.parse(await fs.readFile(path.join(folder,'genesis-sky.json'),'utf8'))
    assert.ok(skyManifest.source.endsWith('/kloofendal_43d_clear_puresky'))
    console.log('PASS real sunny HDR downloaded and directional light aligned')
  }
  if(!human){
    assert.ok(playerId,'Missing browser snapshot')
    await page.locator('canvas').first().click({position:{x:480,y:270}})
    const from=movements.length
    await page.evaluate(()=>{window.__oasisTestPad.connected=true;window.__oasisTestPad.mapping='';window.__oasisTestPad.axes[2]=-1})
    try{
      for(let i=0;i<20&&!movements.slice(from).some(m=>m.mode===1);i++)await page.waitForTimeout(500)
      assert.ok(movements.slice(from).some(m=>m.mode===1),'Simulated gamepad walk missing')
    }finally{
      await page.evaluate(()=>{window.__oasisTestPad.connected=false;window.__oasisTestPad.axes[2]=0})
    }
    console.log('PASS calibrated nonstandard gamepad drives actual player walk mode')
  }
  if(human){
    console.log('PASS human VRM downloaded in browser')
    assert.ok(playerId,'Missing authenticated browser snapshot')
    await page.locator('canvas').first().click({position:{x:480,y:270}})
    // Drive the actual game's controls, not a fabricated movement packet.
    const start=movements.length
    await page.keyboard.down('KeyW')
    try{
      // Headless software rendering is slow; wait for real movement evidence, not fixed wall-clock timing.
      for(let i=0;i<30;i++){
        await page.waitForTimeout(500)
        const w=movements.slice(start)
        const p=w.filter(m=>Array.isArray(m.position)).map(m=>m.position)
        if(w.some(m=>m.mode===1)&&p.length>=2&&Math.hypot(p.at(-1)[0]-p[0][0],p.at(-1)[2]-p[0][2])>.2)break
      }
    }finally{await page.keyboard.up('KeyW')}
    await page.screenshot({timeout:90000,path:path.join(folder,'genesis-after-walk.png')})
    await page.waitForTimeout(600)
    const walk=movements.slice(start)
    assert.ok(walk.some(m=>m.mode===1),'Walk mode not observed: '+JSON.stringify(walk.slice(-8)))
    const points=walk.filter(m=>Array.isArray(m.position)).map(m=>m.position)
    assert.ok(points.length>=2,'No browser movement positions')
    const displacement=Math.hypot(points.at(-1)[0]-points[0][0],points.at(-1)[2]-points[0][2])
    assert.ok(displacement>.2&&displacement<12,'Unexpected walking displacement: '+displacement)
    const runStart=movements.length
    await page.keyboard.down('ShiftLeft')
    await page.keyboard.down('KeyW')
    try{
      for(let i=0;i<30&&!movements.slice(runStart).some(m=>m.mode===2);i++)await page.waitForTimeout(500)
    }finally{
      await page.keyboard.up('KeyW')
      await page.keyboard.up('ShiftLeft')
    }
    for(let i=0;i<20&&!movements.slice(runStart).some(m=>m.mode===0);i++)await page.waitForTimeout(500)
    await page.screenshot({timeout:90000,path:path.join(folder,'genesis-after-run.png')})
    const run=movements.slice(runStart)
    assert.ok(run.some(m=>m.mode===2),'Run mode not observed')
    assert.ok(run.some(m=>m.mode===0),'Idle mode not restored')
    console.log('PASS keyboard-driven walk/run/idle network modes, walking distance '+displacement.toFixed(2)+' m')
  }
  assert.deepEqual(failures,[])
  console.log('PASS Chromium visible canvas and successful Genesis model download; screenshot captured')
}finally{await browser.close()}
