import assert from 'node:assert/strict'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
import fs from 'node:fs/promises'
const {chromium}=await import(pathToFileURL(path.join(process.env.OASIS_PLAYWRIGHT_DIR,'node_modules/playwright/index.mjs')).href)
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--enable-unsafe-webgpu']})
try{
 for(const test of (process.env.OASIS_COMPARE_DETAIL==='1'?[{requested:'webgl',detail:'high'},{requested:'webgl',detail:'low'}]:[{requested:'webgl',detail:'high'},{requested:'webgpu',detail:'high'}])){
  const {requested,detail}=test
  const label=process.env.OASIS_COMPARE_DETAIL==='1'?'compare-'+detail:requested
  const page=await browser.newPage({viewport:{width:960,height:540}})
  const errors=[]
  page.on('pageerror',e=>errors.push({message:e.message,url:page.url()}))
  page.on('console',m=>{if(m.type()==='error')console.log('BROWSER_ERROR '+m.text().slice(0,500))})
  await page.goto('http://127.0.0.1:3000/?backend='+requested+'&detail='+detail,{waitUntil:'domcontentloaded'})
  await page.waitForFunction(()=>window.__realityLab!==undefined,{timeout:180000})
  const result=await page.evaluate(()=>({ready:window.__realityLab.ready,backend:window.__realityLab.backend,fallback:window.__realityLab.fallback,error:window.__realityLab.error,resolution:window.__realityLab.resolution?.(),detail:window.__realityLab.detail}))
  assert.ok(result.ready,JSON.stringify(result))
  if(requested==='webgl')assert.equal(result.backend,'WebGL2')
  else if(result.backend!=='WebGPU')assert.ok(result.fallback,'Unexpected unreported WebGPU fallback')
  assert.equal(result.detail,detail,'Requested capture detail must actually load')
  assert.deepEqual(result.resolution,[960,540],'Render buffer does not match requested resolution')
  await page.waitForTimeout(6000)
  const samples=[]
  for(let i=0;i<3;i++){await page.waitForTimeout(1500);samples.push(await page.evaluate(()=>window.__realityLab.fps()))}
  const image=await page.screenshot({timeout:90000,path:'world-reality-lab/reality-'+label+'.png'})
  const stats=await page.evaluate(async data=>{
    const im=new Image();im.src='data:image/png;base64,'+data;await im.decode()
    const c=document.createElement('canvas');c.width=im.width;c.height=im.height
    const ctx=c.getContext('2d');ctx.drawImage(im,0,0)
    const pixels=ctx.getImageData(Math.floor(c.width*.45),Math.floor(c.height*.15),Math.floor(c.width*.5),Math.floor(c.height*.7)).data
    const colors=new Set()
    let changed=0
    for(let i=0;i<pixels.length;i+=4){const r=pixels[i],g=pixels[i+1],b=pixels[i+2];colors.add((r>>4)*256+(g>>4)*16+(b>>4));if(Math.abs(r-31)+Math.abs(g-36)+Math.abs(b-43)>45)changed++}
    return {colors:colors.size,nonblank:changed/(pixels.length/4),fps:window.__realityLab.fps()}
  },image.toString('base64'))
  assert.ok(stats.colors>25&&stats.nonblank>.2,'Blank capture: '+JSON.stringify(stats))
  const start=await page.evaluate(()=>window.__realityLab.position())
  await page.keyboard.down('KeyW')
  try{for(let i=0;i<20;i++){await page.waitForTimeout(500);const p=await page.evaluate(()=>window.__realityLab.position());if(Math.hypot(...p.map((v,j)=>v-start[j]))>.1)break}}finally{await page.keyboard.up('KeyW')}
  const end=await page.evaluate(()=>window.__realityLab.position())
  assert.ok(Math.hypot(...end.map((v,i)=>v-start[i]))>.1,'No camera movement')
  await page.screenshot({timeout:90000,path:'world-reality-lab/reality-'+label+'-moved.png'})
  // Retain and report the known texture upload failure only on the failed WebGPU page.
  // A successful fallback must have no page errors of its own.
  const knownFallback=errors.filter(e=>result.fallback&&requested==='webgpu'&&new URL(e.url).searchParams.get('backend')==='webgpu'&&e.message.includes("copyExternalImageToTexture"))
  assert.deepEqual(errors.filter(e=>!knownFallback.includes(e)),[])
  if(knownFallback.length)console.log('REALITY_FALLBACK_RECOVERED '+JSON.stringify(knownFallback))
  console.log('REALITY_PASS '+JSON.stringify({requested,actual:result.backend,fallback:result.fallback,resolution:result.resolution,detail:result.detail,fpsSamples:samples,...stats,start,end}))
  await page.close()
 }
}finally{await browser.close()}
