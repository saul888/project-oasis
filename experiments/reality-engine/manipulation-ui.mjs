import * as THREE from './vendor/three.module.js'
import {HOME,makeTask,generateTask,joints,gripOracle,freshGrip,transferGrip,planTask,executeTask,directTask} from './manipulation.mjs'
const $=id=>document.getElementById(id)
let prior=null,task=generateTask(1729,1),index=1,busy=false
const scene=new THREE.Scene();scene.background=new THREE.Color(0x09131f)
const camera=new THREE.PerspectiveCamera(45,1,.1,60);camera.position.set(6,5,7);camera.lookAt(0,1.5,0)
const renderer=new THREE.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));$('viewport').append(renderer.domElement)
scene.add(new THREE.GridHelper(8,16,0x53708d,0x2b4057),new THREE.HemisphereLight(0xd7efff,0x263045,2))
const light=new THREE.DirectionalLight(0xffffff,3);light.position.set(5,8,4);scene.add(light)
const material=color=>new THREE.MeshStandardMaterial({color,metalness:.35,roughness:.35})
const ball=(r,color)=>new THREE.Mesh(new THREE.SphereGeometry(r,24,16),material(color))
const base=new THREE.Mesh(new THREE.CylinderGeometry(.26,.38,1.4,24),material(0x8196b0));base.position.y=.7;scene.add(base)
const links=[0,1].map(()=>new THREE.Mesh(new THREE.CylinderGeometry(.09,.09,1,16),material(0xd0d9e5)))
const jointMeshes=[0,1,2].map(()=>ball(.14,0x8196b0))
const cargo=ball(1,0x40a9ff),target=new THREE.Mesh(new THREE.TorusGeometry(.35,.04,12,40),new THREE.MeshBasicMaterial({color:0x75e7ae}))
target.rotation.x=Math.PI/2
scene.add(...links,...jointMeshes,cargo,target)
let obstacles=[]
function resize(){const el=$('viewport'),w=Math.max(1,el.clientWidth),h=Math.max(1,el.clientHeight);renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();renderer.render(scene,camera)}
new ResizeObserver(resize).observe($('viewport'));resize()
function pose(q,objectPosition){
 const p=joints(q).map(v=>new THREE.Vector3(...v))
 for(let i=0;i<2;i++){const d=p[i+1].clone().sub(p[i]);links[i].position.copy(p[i]).addScaledVector(d,.5);links[i].scale.y=d.length();links[i].quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),d.normalize())}
 jointMeshes.forEach((m,i)=>m.position.copy(p[i]));cargo.position.fromArray(objectPosition);renderer.render(scene,camera)
}
function controls(){for(const id of ['learn','generate','incompatible','run','reset'])$(id).disabled=busy||(id==='run'&&!prior)}
function show(){
 for(const o of obstacles){scene.remove(o);o.geometry.dispose();o.material.dispose()}
 obstacles=task.obstacles.map(o=>{const m=ball(o.radius,0xdb9b42);m.position.fromArray(o.center);scene.add(m);return m})
 cargo.scale.setScalar(task.radius);target.position.fromArray(joints(task.place)[2]);pose(task.start,joints(task.pick)[2])
 $('task').textContent='Cargo mass: '+task.mass.toFixed(2)+' · gravity ['+task.gravity.map(x=>x.toFixed(2)).join(', ')+'] · obstacles: '+task.obstacles.length
 controls()
}
function log(s){if($('evidence').textContent==='No measurements yet.')$('evidence').textContent='';$('evidence').textContent+=s+'\n'}
$('learn').onclick=()=>{const oracle=gripOracle(makeTask()),fit=freshGrip(oracle);prior=fit.capability;log('Source calibration: '+oracle.count()+' binary slip probes.');$('status').textContent='Grasp capability learned.';controls()}
$('generate').onclick=()=>{task=generateTask(1729,++index);$('status').textContent='New cargo, gravity and obstacle layout.';show()}
$('incompatible').onclick=()=>{task=makeTask({...task,coefficient:7});$('status').textContent='Hidden contact capacity changed.';show()}
$('reset').onclick=()=>{prior=null;index=1;task=generateTask(1729,index);$('evidence').textContent='No measurements yet.';$('status').textContent='Learn a grasp first.';show()}
const pause=()=>new Promise(r=>setTimeout(r,100))
$('run').onclick=async()=>{busy=true;controls();try{
 const oracle=gripOracle(task),transfer=transferGrip(oracle,prior),grip=transfer.accepted?transfer:freshGrip(oracle)
 log('Capability '+(transfer.accepted?'accepted':'rejected')+' · total '+oracle.count()+' probes'+(transfer.accepted?'':' including fresh calibration'))
 const path=planTask(task),result=executeTask(task,path,grip?.effort)
 const direct=executeTask(task,directTask(task),grip?.effort)
 log('Direct motion: '+direct.reason+'; collision-checked planner: '+result.reason)
 if(!result.success){$('status').textContent='Task rejected: '+result.reason;return}
 for(const q of path.approach.path){pose(q,joints(task.pick)[2]);await pause()}
 for(const q of path.carry.path){pose(q,joints(q)[2]);await pause()}
 $('status').textContent='Cargo placed · '+result.steps+' joint moves · '+oracle.count()+' calibration probes.'
 log('Execution validated at target ['+result.finalPosition.map(x=>x.toFixed(2)).join(', ')+']')
}catch(e){$('status').textContent=e.message}finally{busy=false;controls()}}
show()
