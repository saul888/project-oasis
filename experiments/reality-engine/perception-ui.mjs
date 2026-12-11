import {generateTask,makeTask,gripOracle,freshGrip,transferGrip,executeTask} from './manipulation.mjs'
import {captureTask,planFromImages} from './perception.mjs'
const $=id=>document.getElementById(id)
const prior=freshGrip(gripOracle(makeTask())).capability
let index=1,task,frames
function draw(){
 for(const f of frames){
  const ctx=$(f.name).getContext('2d'),img=ctx.createImageData(f.width,f.height)
  for(let i=0,j=0;i<f.data.length;i+=3,j+=4){img.data[j]=f.data[i];img.data[j+1]=f.data[i+1];img.data[j+2]=f.data[i+2];img.data[j+3]=255}
  ctx.putImageData(img,0,0)
 }
}
function scene(){task=generateTask(1729,index);frames=captureTask(task,1729+index);draw();$('status').textContent='New scene '+index+' · observe to estimate targets';$('evidence').textContent='No observation yet.'}
$('next').onclick=()=>{index++;scene()}
$('occlude').onclick=()=>{frames[0].data.fill(0);draw();$('status').textContent='Top camera unavailable. Attempt an observation.'}
$('scan').onclick=()=>{
 const observation=planFromImages(frames)
 if(!observation.ok){$('status').textContent='Declined: '+observation.reason;$('evidence').textContent=JSON.stringify(observation.seen||{},null,2);return}
 const sensor=gripOracle(task),transfer=transferGrip(sensor,prior),fit=transfer.accepted?transfer:freshGrip(sensor)
 const validation=executeTask(task,observation.plan,fit?.effort)
 $('status').textContent=validation.success?'Validated cargo placement':'Independent simulator rejected plan: '+validation.reason
 $('evidence').textContent=JSON.stringify({observed:observation.seen.objects,inferredPick:observation.pick,inferredPlace:observation.place,approachMoves:observation.plan.approach.path.length-1,carryMoves:observation.plan.carry.path.length-1,graspProbes:sensor.count(),validated:validation.success},null,2)
}
scene()
