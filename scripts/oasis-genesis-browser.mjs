import assert from 'node:assert/strict'
import fs from 'node:fs/promises'
import {pathToFileURL} from 'node:url'
import path from 'node:path'
const {chromium}=await import(pathToFileURL(path.join(process.env.OASIS_PLAYWRIGHT_DIR,'node_modules/playwright/index.mjs')).href)
const manifest=JSON.parse(await fs.readFile('world-genesis/genesis-manifest.json','utf8'))
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']})
const failures=[]
try {
  const page=await browser.newPage({viewport:{width:1280,height:720}})
  page.on('pageerror',e=>{failures.push(e.message); console.log('PAGE_ERROR '+e.message)})
  page.on('console',m=>{if(m.type()==='error')console.log('BROWSER_ERROR '+m.text().slice(0,500))})
  const modelResponse=page.waitForResponse(r=>r.url().endsWith(manifest.model.sha256+'.glb')&&r.status()===200,{timeout:60000})
  await page.goto('http://127.0.0.1:3000/',{waitUntil:'domcontentloaded',timeout:60000})
  await page.locator('canvas').first().waitFor({state:'visible',timeout:60000})
  await modelResponse
  await page.waitForTimeout(3000)
  const view=await page.locator('canvas').first().boundingBox()
  assert.ok(view&&view.width>100&&view.height>100)
  await page.screenshot({path:'world-genesis/genesis-browser.png'})
  assert.deepEqual(failures,[])
  console.log('PASS Chromium visible canvas and successful Genesis model download; screenshot captured')
}finally{await browser.close()}
