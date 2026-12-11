import assert from 'node:assert/strict'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
const {chromium}=await import(pathToFileURL(path.join(process.env.OASIS_PLAYWRIGHT_DIR,'node_modules/playwright/index.mjs')).href)
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']})
try{
 const page=await browser.newPage({viewport:{width:960,height:540}})
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 const requests=[]
 page.on('response',r=>{if(r.status()===200&&r.url().endsWith('.sog'))requests.push(r.url())})
 await page.goto('http://127.0.0.1:3000/?backend=webgl',{waitUntil:'domcontentloaded'})
 await page.waitForFunction(()=>window.__realityLab?.ready&&window.__realityLab.destination==='apartment',undefined,{timeout:180000})
 assert.ok(requests.some(u=>u.endsWith('/apartment.sog')))
 await page.locator('#destination').click()
 await page.waitForFunction(()=>window.__realityLab?.ready&&window.__realityLab.destination==='hall',undefined,{timeout:180000})
 assert.ok(requests.some(u=>u.endsWith('/hall.sog')))
 assert.equal(await page.evaluate(()=>window.__realityLab.session()),null)
 assert.match(await page.locator('#credit').textContent(),/scbenoit/)
 await page.waitForTimeout(5000)
 const screenshot=await page.screenshot({timeout:90000,path:'world-reality-lab/reality-hall.png'})
 const stats=await page.evaluate(async b=>{
  const image=new Image();image.src='data:image/png;base64,'+b;await image.decode()
  const c=document.createElement('canvas');c.width=image.width;c.height=image.height
  const ctx=c.getContext('2d');ctx.drawImage(image,0,0)
  const p=ctx.getImageData(Math.floor(c.width*.45),Math.floor(c.height*.15),Math.floor(c.width*.5),Math.floor(c.height*.7)).data
  const colors=new Set();let changed=0
  for(let i=0;i<p.length;i+=4){colors.add((p[i]>>4)*256+(p[i+1]>>4)*16+(p[i+2]>>4));if(Math.abs(p[i]-31)+Math.abs(p[i+1]-36)+Math.abs(p[i+2]-43)>45)changed++}
  return {colors:colors.size,nonblank:changed/(p.length/4)}
 },screenshot.toString('base64'))
 assert.ok(stats.colors>25&&stats.nonblank>.2,JSON.stringify(stats))
 await page.locator('#destination').click()
 await page.waitForFunction(()=>window.__realityLab?.ready&&window.__realityLab.destination==='apartment',undefined,{timeout:180000})
 assert.deepEqual(errors,[])
 console.log('PASS captured apartment to hall and back; distinct assets, attribution, isolated physics '+JSON.stringify(stats))
}finally{await browser.close()}
