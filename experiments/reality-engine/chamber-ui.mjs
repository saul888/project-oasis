import * as THREE from './vendor/three.module.js'
import {makeWorld,ChamberStore,createProbeOracle,calibrate,capability,rollout} from './continuous.mjs'
const $=id=>document.getElementById(id),orig=makeWorld(),gravity={up:[0,3,0],side:[3,0,0],zero:[0,0,0],down:[0,-3,0]}
let store=new ChamberStore(orig),branch=null,prior=null,count=0,busy=false
function chamber(id){
 const el=$(id+'-view'),scene=new THREE.Scene()
 scene.background=new THREE.Color(0x09131f)
 const camera=new THREE.PerspectiveCamera(44,1,.1,100);camera.position.set(15,12,20);camera.lookAt(0,0,0)
 const renderer=new THREE.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));el.append(renderer.domElement)
 const cage=new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(12,12,12)),new THREE.LineBasicMaterial({color:0x516b87}));scene.add(cage)
 const floor=new THREE.GridHelper(12,12,0x526f91,0x263950);floor.position.y=-6;scene.add(floor)
 scene.add(new THREE.HemisphereLight(0xcce9ff,0x25324a,2))
 const light=new THREE.DirectionalLight(0xffffff,3);light.position.set(5,10,8);scene.add(light)
 const cargo=new THREE.Mesh(new THREE.SphereGeometry(.38,32,20),new THREE.MeshStandardMaterial({color:0x40a9ff,metalness:.45,roughness:.28}));scene.add(cargo)
 const target=new THREE.Mesh(new THREE.TorusGeometry(.55,.065,12,48),new THREE.MeshBasicMaterial({color:0x71edaf}));target.rotation.x=Math.PI/2;scene.add(target)
 const arrow=new THREE.ArrowHelper(new THREE.Vector3(0,-1,0),new THREE.Vector3(-4,4,-4),2.8,0xffbf65,.6,.4);scene.add(arrow)
 function resize(){const w=Math.max(1,el.clientWidth),h=Math.max(1,el.clientHeight);renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();renderer.render(scene,camera)}
 new ResizeObserver(resize).observe(el);resize()
 return w=>{cargo.position.fromArray(w.position);target.position.fromArray(w.goal);const g=new THREE.Vector3(...w.rules.gravity);arrow.visible=g.length()>.01;if(arrow.visible){arrow.setDirection(g.normalize());arrow.setLength(2.8,.6,.4)}renderer.render(scene,camera);$(id+'-state').textContent='Gravity ['+w.rules.gravity.join(', ')+'] · tick '+w.tick+' · position ['+w.position.map(x=>x.toFixed(2)).join(', ')+']'}
}
const originalView=chamber('origin'),branchView=chamber('branch')
function render(){originalView(store.read('origin'));branchView(branch?store.read(branch):orig);$('fork').disabled=busy||count>=10;$('learn').disabled=busy;$('transfer').disabled=busy||!branch||!prior;$('reset').disabled=busy}
function log(s){if($('evidence').textContent==='No measurements yet.')$('evidence').textContent='';$('evidence').textContent+=s+'\n'}
$('fork').onclick=()=>{try{branch='branch-'+(++count);store.fork('origin',branch,{gravity:gravity[$('gravity').value],mass:Number($('mass').value),gains:$('changed').checked?[8,7,11]:[8,10,6],goal:[-1,2,2]});$('status').textContent='Branch created. Original unchanged.';render()}catch(e){$('status').textContent=e.message}}
$('learn').onclick=()=>{const fit=calibrate(createProbeOracle(store.read('origin')));prior=capability(fit.model);log('Source: '+fit.probes+' probes; learned relative actuator response '+prior.ratios.map(x=>x.toFixed(3)).join(', '));$('status').textContent='Original capability learned from observed acceleration.';render()}
$('transfer').onclick=async()=>{busy=true;render();try{
 const world=store.read(branch),oracle=createProbeOracle(world),transfer=calibrate(oracle,prior)
 log('Transfer: '+(transfer.accepted?'accepted':'rejected')+'; residual '+transfer.residual.toExponential(3)+'; '+transfer.probes+' probes')
 const fit=transfer.accepted?transfer:calibrate(oracle)
 if(!fit.accepted)throw Error('No validated model')
 if(!transfer.accepted)log('Fresh calibration used after rejecting changed behavior.')
 const result=rollout(world,fit.model)
 for(let i=0;i<result.commands.length;i+=4){for(const force of result.commands.slice(i,i+4))store.act(branch,force);render();await new Promise(r=>requestAnimationFrame(r))}
 $('status').textContent=(result.success?'Goal reached':'Goal not reached')+' · '+oracle.count()+' total probes · original tick '+store.read('origin').tick
 log('Execution '+(result.success?'PASS':'FAIL')+'; '+result.steps+' simulation steps; '+result.contacts+' boundary contacts.')
}catch(e){$('status').textContent=e.message}finally{busy=false;render()}}
$('reset').onclick=()=>{store=new ChamberStore(orig);branch=null;prior=null;count=0;$('status').textContent='Experiment reset.';$('evidence').textContent='No measurements yet.';render()}
render()
