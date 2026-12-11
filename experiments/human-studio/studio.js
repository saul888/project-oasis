import * as pc from './engine/playcanvas.mjs'
import {HUMAN_JOINTS,createHumanMotion,updateHumanMotion} from './humanMotion.js'
const canvas=document.getElementById('scene'),status=document.getElementById('status'),metrics=document.getElementById('metrics')
const params=new URLSearchParams(location.search)
try{
 const requested=params.get('backend')==='webgl'?'webgl':'webgpu'
 const device=await pc.createGraphicsDevice(canvas,{deviceTypes:[requested==='webgpu'?pc.DEVICETYPE_WEBGPU:pc.DEVICETYPE_WEBGL2],antialias:true})
 const options=new pc.AppOptions();options.graphicsDevice=device
 options.componentSystems=[pc.CameraComponentSystem,pc.RenderComponentSystem,pc.LightComponentSystem]
 options.resourceHandlers=[pc.TextureHandler,pc.ContainerHandler,pc.BinaryHandler]
 const app=new pc.AppBase(canvas);app.init(options)
 function resize(){device.maxPixelRatio=1;app.setCanvasResolution(pc.RESOLUTION_FIXED,Math.max(1,canvas.clientWidth),Math.max(1,canvas.clientHeight))}
 resize();addEventListener('resize',resize)
 const camera=new pc.Entity('Studio camera');camera.addComponent('camera',{clearColor:new pc.Color(.075,.09,.11),fov:36,nearClip:.025,farClip:30});app.root.addChild(camera)
 app.scene.ambientLight=new pc.Color(.52,.52,.52)
 for(const [name,angle,color,intensity] of [['Key',[38,35,0],[1,.94,.86],1.8],['Fill',[22,-65,0],[.80,.90,1],.75],['Rim',[35,155,0],[.95,.97,1],1.2]]){
  const light=new pc.Entity(name);light.addComponent('light',{type:'directional',color:new pc.Color(...color),intensity});light.setEulerAngles(...angle);app.root.addChild(light)
 }
 const response=await fetch('./human.json');if(!response.ok)throw Error('Human metadata unavailable')
 const meta=await response.json(),boneNames=meta.bones
 const asset=new pc.Asset('Human','container',{url:'./human.glb'})
 app.assets.add(asset)
 await new Promise((resolve,reject)=>{asset.ready(resolve);asset.once('error',reject);app.assets.load(asset)})
 const entity=asset.resource.instantiateRenderEntity({castShadows:false,receiveShadows:false});app.root.addChild(entity)
 const head=entity.findByName(boneNames.head),feet=[entity.findByName(boneNames.leftFoot),entity.findByName(boneNames.rightFoot)].filter(Boolean)
 if(!head||!feet.length)throw Error('Missing avatar calibration bones')
 const footY=Math.min(...feet.map(n=>n.getPosition().y))-.08,headY=head.getPosition().y+.15,height=headY-footY
 if(!Number.isFinite(height)||height<.5||height>3)throw Error('Unexpected humanoid height '+height)
 const centerX=head.getPosition().x,centerZ=head.getPosition().z
 entity.setPosition(-centerX,-footY,-centerZ)
 const modelBase=entity.getPosition().clone()
 function buildHumanRig(entity){
   const rig={}
   for(const key of HUMAN_JOINTS){
     const node=boneNames[key]&&entity.findByName(boneNames[key])
     if(!node)continue
     const rest=node.getLocalRotation().clone()
     const inverse=node.parent.getRotation().clone().invert()
     const axes=[new pc.Vec3(1,0,0),new pc.Vec3(0,1,0),new pc.Vec3(0,0,1)].map(axis=>inverse.transformVector(axis).normalize())
     if(key==='leftUpperArm'||key==='rightUpperArm'){
       const child=entity.findByName(boneNames[key.replace('Upper','Lower')])
       if(child){
         const direction=child.getPosition().clone().sub(node.getPosition()).normalize()
         const sign=Math.sign(direction.x)|| (key.startsWith('left')?1:-1)
         const relaxed=new pc.Vec3(sign*.22,-.97,0).normalize()
         const axis=new pc.Vec3().cross(direction,relaxed)
         if(axis.length()>.001){
           const angle=Math.acos(Math.max(-1,Math.min(1,direction.dot(relaxed))))*180/Math.PI
           rest.copy(new pc.Quat().setFromAxisAngle(inverse.transformVector(axis.normalize()),Math.min(100,angle)).mul(rest))
         }
       }
     }
     rig[key]={node,rest,axes}
   }
   return rig
 }
 function applyHumanPose(rig,pose){
   for(const [key,joint] of Object.entries(rig)){
     const angles=pose.angles[key]||[0,0,0]
     const q=joint.rest.clone()
     for(let i=0;i<3;i++)q.copy(new pc.Quat().setFromAxisAngle(joint.axes[i],angles[i]).mul(q))
     joint.node.setLocalRotation(q)
   }
 }

 const joints=buildHumanRig(entity),motion=createHumanMotion(0)
 let mode='idle',jumpTime=0,azimuth=0,elevation=5,zoom=height*1.85,targetHeight=height*.51,targetX=0,targetZ=0
 function setMode(next){mode=next;if(next==='jump')jumpTime=0;for(const b of document.querySelectorAll('[data-mode]'))b.setAttribute('aria-pressed',String(b.dataset.mode===mode))}
 document.getElementById('motion').onclick=e=>{const m=e.target.closest('[data-mode]')?.dataset.mode;if(m)setMode(m)}
 function body(){targetHeight=height*.51;zoom=height*1.85;elevation=5}
 document.getElementById('front').onclick=()=>azimuth=0
 document.getElementById('back').onclick=()=>azimuth=180
 document.getElementById('side').onclick=()=>azimuth=90
 document.getElementById('face').onclick=()=>{targetHeight=height-.13;zoom=height*.39;elevation=0}
 document.getElementById('body').onclick=body
 document.getElementById('reset').onclick=()=>{azimuth=0;body();setMode('idle');document.getElementById('gaze').value=0;document.getElementById('pitch').value=0}
 let drag=false;canvas.onpointerdown=e=>{drag=true;canvas.setPointerCapture(e.pointerId)}
 canvas.onpointerup=canvas.onpointercancel=()=>drag=false
 canvas.onpointermove=e=>{if(drag){azimuth-=e.movementX*.35;elevation=Math.max(-45,Math.min(65,elevation+e.movementY*.25))}}
 canvas.addEventListener('wheel',e=>{e.preventDefault();zoom=Math.max(height*.22,Math.min(height*5,zoom*Math.exp(e.deltaY*.001)))},{passive:false})
 let frames=0,fps=0,last=performance.now(),pose=null
 const backend=device.isWebGPU?'WebGPU':'WebGL2'
 app.on('update',dt=>{
  dt=Math.min(.1,dt);let lift=0,grounded=true
  if(mode==='jump'){jumpTime+=dt;lift=Math.max(0,2.8*jumpTime-4.9*jumpTime*jumpTime);grounded=false;if(jumpTime>=2.8/4.9){setMode('idle');grounded=true;lift=0}}
  pose=updateHumanMotion(motion,{dt,velocity:[0,0,mode==='walk'?1.25:mode==='run'?3:0],grounded,lookYaw:Number(document.getElementById('gaze').value),lookPitch:Number(document.getElementById('pitch').value)})
  entity.setPosition(modelBase.x,modelBase.y+pose.bob+lift,modelBase.z);applyHumanPose(joints,pose)
  const a=azimuth*Math.PI/180,e=elevation*Math.PI/180
  const x=targetX+Math.sin(a)*Math.cos(e)*zoom,y=targetHeight+Math.sin(e)*zoom,z=targetZ+Math.cos(a)*Math.cos(e)*zoom
  camera.setPosition(x,y,z);camera.lookAt(targetX,targetHeight,targetZ)
  frames++;const now=performance.now();if(now-last>=1000){fps=frames*1000/(now-last);frames=0;last=now;metrics.textContent=backend+' · '+fps.toFixed(1)+' FPS · '+canvas.width+'×'+canvas.height}
 })
 window.__humanStudio={ready:true,joints:Object.keys(joints),height,backend,state:()=>({mode,animation:pose?.mode,speed:pose?.speed,phase:motion.phase,gaze:motion.gazeYaw,zoom,azimuth,rotations:Object.fromEntries(Object.entries(joints).map(([k,j])=>[k,[j.node.getLocalRotation().x,j.node.getLocalRotation().y,j.node.getLocalRotation().z,j.node.getLocalRotation().w]]))})}
 status.textContent='Human ready · '+Object.keys(joints).length+' animated joints · '+Object.keys(boneNames).length+' rig bones';app.start()
}catch(e){if(params.get('backend')!=='webgl'){params.set('backend','webgl');location.replace(location.pathname+'?'+params)}else{status.textContent='Unable to load human: '+e.message;window.__humanStudio={ready:false,error:e.message};console.error(e)}}
