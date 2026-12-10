import assert from 'node:assert/strict'
import {readDesktopGamepad} from '../src/core/extras/desktopGamepad.js'
const buttons=Array.from({length:17},()=>({pressed:false,value:0}))
const pad={connected:true,mapping:'standard',index:2,axes:[.04,-.05,0,0],buttons}
const get=()=>readDesktopGamepad([null,pad])
assert.equal(get().x,0);assert.equal(get().z,0)
pad.axes=[0,-1,1,0]
assert.equal(get().z,-1);assert.equal(get().lookX,1)
buttons[0].pressed=true;buttons[5].pressed=true;buttons[3].pressed=true
assert.equal(get().jump,true);assert.equal(get().run,true);assert.equal(get().view,true)
assert.equal(readDesktopGamepad([pad],false).connected,false)
pad.connected=false;assert.equal(get().z,0)
pad.connected=true;pad.mapping='';assert.equal(get().connected,false)
pad.mapping='standard';pad.axes=[1,1,NaN,Infinity]
assert.ok(Math.hypot(get().x,get().z)<=1.000001);assert.equal(get().lookX,0)
console.log('PASS gamepad standard mapping, radial dead zone, focus and disconnect safety')
