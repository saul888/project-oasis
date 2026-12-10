import assert from 'node:assert/strict'
import fs from 'node:fs/promises'
import {pathToFileURL} from 'node:url'
import path from 'node:path'
const {chromium}=await import(pathToFileURL(path.join(process.env.OASIS_PLAYWRIGHT_DIR,'node_modules/playwright/index.mjs')).href)
const manifest=JSON.parse(await fs.readFile('world-genesis/genesis-manifest.json','utf8'))
const human=await fs.readFile('world-genesis/genesis-human.json','utf8').then(JSON.parse).catch(()=>null)
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']})
const failures=[]
try {
  const page=await browser.newPage({viewport:{width:1280,height:720}})
  page.on('pageerror',e=>{failures.push(e.message); console.log('PAGE_ERROR '+e.message)})
  page.on('console',m=>{if(m.type()==='error')console.log('BROWSER_ERROR '+m.text().slice(0,500))})
  const modelResponse=page.waitForResponse(r=>r.url().endsWith(manifest.model.sha256+'.glb')&&r.status()===200,{timeout:60000})
  const avatarResponse=human?page.waitForResponse(r=>r.url().endsWith(human.sha256+'.vrm')&&r.status()===200,{timeout:60000}):null
  await page.goto('http://127.0.0.1:3000/',{waitUntil:'domcontentloaded',timeout:60000})
  await page.locator('canvas').first().waitFor({state:'visible',timeout:60000})
  await modelResponse
  if(avatarResponse)await avatarResponse
  await page.waitForTimeout(3000)
  const view=await page.locator('canvas').first().boundingBox()
  assert.ok(view&&view.width>100&&view.height>100)
  const shot=await page.screenshot({path:'world-genesis/genesis-browser.png'})
  const sky=await page.evaluate(async data=>{
    const im=new Image(); im.src='data:image/png;base64,'+data; await im.decode()
    const c=document.createElement('canvas');c.width=im.width;c.height=im.height
    const ctx=c.getContext('2d');ctx.drawImage(im,0,0)
    const {data:p}=ctx.getImageData(Math.floor(c.width*.3),5,Math.floor(c.width*.4),25)
    let bright=0
    for(let i=0;i<p.length;i+=4)if(p[i]+p[i+1]+p[i+2]>240)bright++
    return bright/(p.length/4)
  },shot.toString('base64'))
  assert.ok(sky>.7,'Top sky region still dark: '+sky)
  console.log('PASS visible daylight sky, bright pixel fraction '+sky.toFixed(3))
  if(human)console.log('PASS human VRM downloaded in browser; visual animation quality still requires inspection')
  assert.deepEqual(failures,[])
  console.log('PASS Chromium visible canvas and successful Genesis model download; screenshot captured')
}finally{await browser.close()}
