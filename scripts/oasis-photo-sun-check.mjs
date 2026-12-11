import assert from 'node:assert/strict'
import {measurePhotoSun} from '../src/core/extras/photoSun.js'
const w=128,h=64,data=new Float32Array(w*h*4).fill(1)
assert.equal(measurePhotoSun(data,w,h),null)
const x=64,y=16
for(let k=0;k<3;k++)data[(y*w+x)*4+k]=1000
const sun=measurePhotoSun(data,w,h)
assert.ok(sun.contrast>8)
assert.ok(sun.towardsSun[0]>.65&&sun.towardsSun[1]>.65&&Math.abs(sun.towardsSun[2])<.05)
assert.ok(Math.abs(Math.hypot(...sun.towardsSun)-1)<1e-9)
assert.equal(measurePhotoSun([],w,h),null)
console.log('PASS measured HDR sun direction, normalized vector, overcast fallback')
