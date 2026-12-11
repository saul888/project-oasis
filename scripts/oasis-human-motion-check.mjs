import assert from 'node:assert/strict'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
import {createHumanMotion,updateHumanMotion,HUMAN_JOINTS} from '../src/core/extras/humanMotion.js'
const state=createHumanMotion(179)
let pose
for(let i=0;i<180;i++)pose=updateHumanMotion(state,{dt:1/60,velocity:[0,0,1.1],lookYaw:100})
assert.equal(pose.mode,'walk');assert.ok(state.speed>1)
assert.ok(Math.abs(state.gazeYaw)<=50)
assert.ok(Math.abs(pose.yaw)<1)
assert.ok(HUMAN_JOINTS.every(k=>pose.angles[k].every(Number.isFinite)))
for(let i=0;i<180;i++)pose=updateHumanMotion(state,{dt:1/60,velocity:[0,0,3]})
assert.equal(pose.mode,'run')
for(let i=0;i<90;i++)pose=updateHumanMotion(state,{dt:1/60,grounded:false,velocity:[0,2,0]})
assert.equal(pose.mode,'airborne')
for(let i=0;i<180;i++)pose=updateHumanMotion(state,{dt:1/60})
assert.equal(pose.mode,'idle')
assert.ok(Math.abs(pose.angles.leftUpperLeg[0])<.01)
console.log('PASS bounded motion, walk/run/air/idle transitions, finite joint angles and gaze')
if(!process.env.OASIS_PLAYWRIGHT_DIR)process.exit(0)
const {chromium}=await import(pathToFileURL(path.join(process.env.OASIS_PLAYWRIGHT_DIR,'node_modules/playwright/index.mjs')).href)
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']})
try{
 const page=await browser.newPage({viewport:{width:800,height:600}})
 const errors=[];page.on('pageerror',e=>errors.push(e.message))
 await page.goto('http://127.0.0.1:3000/reality/?session=1&backend=webgl&mode=walk&auto=0')
 await page.waitForFunction(()=>window.__realityLab?.ready&&window.__realityLab.session()?.connected,undefined,{timeout:180000})
 await page.waitForFunction(()=>window.__realityLab.avatars().some(a=>a.id==='reality-guide-01'&&a.joints>=15),undefined,{timeout:60000})
 const guide=()=>page.evaluate(()=>window.__realityLab.avatars().find(a=>a.id==='reality-guide-01'))
 const first=await guide()
 assert.ok(first.rotations.head&&first.rotations.leftFoot&&first.rotations.rightLowerArm)
 await page.waitForFunction(a=>{const b=window.__realityLab.avatars().find(x=>x.id===a.id);return b&&JSON.stringify(b.rotations)!==JSON.stringify(a.rotations)},first,{timeout:60000})
 const current=await guide()
 assert.ok(Object.values(current.rotations).every(q=>q.every(Number.isFinite)&&Math.abs(Math.hypot(...q)-1)<.01))
 await page.locator('#view').click()
 await page.waitForFunction(()=>window.__realityLab.avatars().some(a=>a.id===window.__realityLab.session().id&&a.joints>=15),undefined,{timeout:60000})
 await page.locator('#scene').click({position:{x:750,y:300}})
 await page.keyboard.down('KeyW')
 try{await page.waitForFunction(()=>window.__realityLab.avatars().some(a=>a.id===window.__realityLab.session().id&&a.mode==='walk'&&a.speed>.1),undefined,{timeout:60000})}
 finally{await page.keyboard.up('KeyW')}
 await page.waitForFunction(()=>window.__realityLab.avatars().some(a=>a.id===window.__realityLab.session().id&&a.mode==='idle'),undefined,{timeout:60000})
 await page.screenshot({path:'world-reality-lab/human-motion.png',timeout:90000})
 assert.deepEqual(errors,[])
 console.log('PASS actual captured-world avatar rig, finite animated quaternions, local walk and idle transitions')
}finally{await browser.close()}
