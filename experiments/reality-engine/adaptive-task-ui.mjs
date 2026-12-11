import {makeDiscoveryScene,captureDepth} from './object-discovery.mjs'
import {ExperienceMemory,createDiscoveryOracle,runAdaptiveTask} from './adaptive-task.mjs'
const $=id=>document.getElementById(id),key='oasis.adaptive-experience.v1'
let memory
try{memory=new ExperienceMemory(JSON.parse(localStorage.getItem(key)||'null'))}catch{memory=new ExperienceMemory()}
let scene,index=0
function persist(){
 try{localStorage.setItem(key,JSON.stringify(memory.snapshot()));$('memory-status').textContent='Saved in this browser.'}catch{$('memory-status').textContent='Browser storage unavailable; session memory only.'}
 $('memory').textContent=JSON.stringify(memory.snapshot(),null,2)
}
function draw(canvas,frame,depth=false){
 const ctx=canvas.getContext('2d'),im=ctx.createImageData(frame.width,frame.height)
 for(let i=0;i<frame.depth.length;i++){
  const j=i*4,k=i*3,v=Math.min(255,Math.round(frame.depth[i]*52))
  im.data.set(depth?[v,v,v,255]:[frame.rgb[k],frame.rgb[k+1],frame.rgb[k+2],255],j)
 }
 ctx.putImageData(im,0,0)
}
function next(){
 scene=null
 for(let i=0;i<100&&!scene;i++)scene=makeDiscoveryScene(1729,++index)
 if(!scene){$('status').textContent='Unable to generate scene';$('run').disabled=true;return}
 const frame=captureDepth(scene)
 draw($('initial'),frame);draw($('current'),frame,true)
 $('instruction').value=scene.request
 $('status').textContent='Scene '+index+' ready.';$('evidence').textContent='No execution yet.';$('run').disabled=false
}
$('next').onclick=next
$('run').onclick=()=>{
 if(!scene)return
 const instruction=$('instruction').value,oracle=createDiscoveryOracle(scene,{instruction,move:$('moving').checked}),events=[]
 const result=runAdaptiveTask(oracle,instruction,memory,{onEvent:e=>events.push(e)})
 draw($('current'),captureDepth(oracle.display()),true)
 $('status').textContent=(result.success?'Success: ':'Declined: ')+result.reason
 $('evidence').textContent=JSON.stringify({result,events},null,2);persist()
}
$('clear').onclick=()=>{memory=new ExperienceMemory();persist()}
next();persist()
