import * as pc from './engine/playcanvas.mjs'
const canvas=document.getElementById('scene'), status=document.getElementById('status'), metrics=document.getElementById('metrics')
const params=new URLSearchParams(location.search)
let taskTrace=null,taskAnimation=0
const taskDialog=document.getElementById('task-dialog'),taskButton=document.getElementById('task-evidence')
function drawTaskFrame(e,index){
 const c=document.getElementById('task-preview'),ctx=c.getContext('2d'),f=e.frames[index]
 if(!f)return
 const project=p=>[280+46*(p[0]-.65*p[2]),256-46*(p[1]+.27*p[0]+.27*p[2])]
 function line(points,color,width){ctx.beginPath();points.forEach((p,i)=>{const [x,y]=project(p);i?ctx.lineTo(x,y):ctx.moveTo(x,y)});ctx.strokeStyle=color;ctx.lineWidth=width;ctx.lineCap='round';ctx.stroke()}
 function circle(p,r,color){const [x,y]=project(p);ctx.beginPath();ctx.arc(x,y,r*46,0,2*Math.PI);ctx.fillStyle=color;ctx.fill()}
 ctx.clearRect(0,0,c.width,c.height);ctx.fillStyle='#0b1521';ctx.fillRect(0,0,c.width,c.height)
 for(let i=-3;i<=3;i++){line([[i,0,-3],[i,0,3]],'#253a4f',1);line([[-3,0,i],[3,0,i]],'#253a4f',1)}
 for(const o of e.geometry.obstacles)circle(o.center,o.radius,'#c18d4b')
 circle(e.geometry.goal,.14,'#65dca5')
 line(f.arm,'#b4c8db',9);for(const p of f.arm)circle(p,.12,'#6b8cab')
 circle(f.cargo,e.geometry.radius,'#46a8fa')
 ctx.fillStyle='#e2edf9';ctx.font='14px system-ui';ctx.fillText('Verified joint state '+(index+1)+' / '+e.frames.length+' · scene revision '+f.revision,12,22)
}
function playTask(){
 if(!taskTrace||!taskDialog.open)return
 const token=++taskAnimation,e=taskTrace
 let i=0
 const tick=()=>{if(token!==taskAnimation||!taskDialog.open)return;drawTaskFrame(e,i++);if(i<e.frames.length)setTimeout(tick,120)}
 tick()
}
taskButton.onclick=()=>{if(taskTrace){taskDialog.showModal();playTask()}}
document.getElementById('task-replay').onclick=playTask
document.getElementById('task-close').onclick=()=>{taskAnimation++;taskDialog.close()}
function receiveTask(e,message){
 document.getElementById('answer').textContent=message
 taskTrace=e?.result&&Array.isArray(e.frames)&&e.frames.length&&e.geometry?e:null
 taskButton.hidden=!taskTrace
 if(taskTrace)document.getElementById('task-summary').textContent=JSON.stringify({result:e.result,events:e.events,stored:e.stored,experienceCount:e.experienceCount},null,2)
}
const requested=params.get('backend')==='webgl'?'webgl':'webgpu'
try {
 const device=await pc.createGraphicsDevice(canvas,{deviceTypes:[requested==='webgpu'?pc.DEVICETYPE_WEBGPU:pc.DEVICETYPE_WEBGL2],antialias:false})
 const options=new pc.AppOptions()
 options.graphicsDevice=device
 options.componentSystems=[pc.CameraComponentSystem,pc.GSplatComponentSystem,pc.RenderComponentSystem,pc.LightComponentSystem]
 options.resourceHandlers=[pc.TextureHandler,pc.GSplatHandler,pc.BinaryHandler,pc.ContainerHandler]
 const app=new pc.AppBase(canvas)
 app.init(options)
 let ratio=1
 function resize(){device.maxPixelRatio=1;app.setCanvasResolution(pc.RESOLUTION_FIXED,Math.max(1,Math.floor(innerWidth*ratio)),Math.max(1,Math.floor(innerHeight*ratio)))}
 resize();addEventListener('resize',resize)
 const camera=new pc.Entity('Camera')
 camera.addComponent('camera',{clearColor:new pc.Color(.12,.14,.17),fov:60,nearClip:.03,farClip:150})
 app.root.addChild(camera)
 let yaw=0,pitch=0
 let destination='apartment',hall=null
 let leaveSession=async()=>{}
 const navigate=async()=>{await leaveSession();location.replace(location.pathname+'?'+params)}
 const destinationButton=document.getElementById('destination')
 // The hall has its own camera calibration; never apply apartment physics to it.
 {
   try{
     const response=await fetch('./hall.json')
     if(response.ok){
       const candidate=await response.json()
       if(candidate.title==='Knock Community Hall'&&candidate.source==='https://raw.githubusercontent.com/playcanvas/engine/main/examples/assets/splats/knock-community-hall.sog'&&candidate.bytes>0&&candidate.bytes<=80*1024*1024){
         hall=candidate
         destination=params.get('scene')==='hall'?'hall':'apartment'
         destinationButton.hidden=false
         destinationButton.textContent=destination==='hall'?'Return to apartment':'Visit community hall'
         destinationButton.onclick=()=>{params.set('scene',destination==='hall'?'apartment':'hall');params.delete('detail');navigate()}
       }
     }
   }catch{}
 }
 const initialPosition=destination==='hall'?hall.view.position:[-3.8,.4,7.2]
 const initialTarget=destination==='hall'?hall.view.target:[0,.4,0]
 if(destination==='hall'){
   document.getElementById('credit').textContent='Knock Community Hall capture by scbenoit · CC BY 4.0 · free-flight exploration; hall collision geometry is not yet calibrated.'
 }
 function reset(){camera.setPosition(...initialPosition);camera.lookAt(...initialTarget);const e=camera.getEulerAngles();yaw=e.y;pitch=e.x}
 reset()
 // A reduced capture is optional and must match the original collision coordinates.
 let lowDetail=false
 const detailButton=document.getElementById('scene-detail')
 try{
   const [a,b]=await Promise.all([fetch('./capture.json'),fetch('./reduced.json')])
   if(a.ok&&b.ok){
     const full=await a.json(),reduced=await b.json()
     if(destination==='apartment'&&reduced.derivedFrom===full.sha256&&reduced.count===240000&&reduced.bytes<full.bytes){
       lowDetail=params.get('detail')==='low'
       detailButton.hidden=false
       detailButton.textContent=lowDetail?'Use original detail':'Use reduced-detail scene'
       detailButton.onclick=()=>{params.set('detail',lowDetail?'high':'low');navigate()}
     }
   }
 }catch{}
 const asset=new pc.Asset('Apartment','gsplat',{url:destination==='hall'?'./hall.sog':lowDetail?'./apartment-reduced.sog':'./apartment.sog'})
 app.assets.add(asset)
 const ready=new Promise((resolve,reject)=>{asset.ready(resolve);asset.once('error',reject)})
 app.assets.load(asset)
 app.start()
 await ready
 const splat=new pc.Entity('Captured apartment')
 splat.setEulerAngles(180,0,0)
 splat.addComponent('gsplat',{asset})
 app.root.addChild(splat)
 let session=null, peers=[],collision=null,human=null,boneNames=null
 let workbenchState=null,workbenchRoot=null,workbenchMaterials=[]
 function renderWorkbench(state){
  if(!state||!Number.isSafeInteger(state.version)||!Array.isArray(state.cargo)||state.cargo.length!==3||state.version<(workbenchState?.version||0))return
  if(workbenchRoot)workbenchRoot.destroy()
  workbenchMaterials.forEach(m=>m.destroy());workbenchMaterials=[]
  workbenchState=state
  const label=document.getElementById('workbench-status'),focus=document.getElementById('workbench-focus')
  label.hidden=false;label.textContent='Shared workbench v'+state.version+(state.completed?' · placement committed.':' · ready.')+' Non-solid research objects.'
  if(!state.anchor){label.textContent+=' No calibrated preview location.';focus.hidden=true;workbenchRoot=null;return}
  workbenchRoot=new pc.Entity('Shared research workbench');app.root.addChild(workbenchRoot);workbenchRoot.setPosition(...state.anchor);workbenchRoot.setLocalScale(.12,.12,.12)
  function mesh(type,position,scale,color){
   const material=new pc.StandardMaterial();material.diffuse=new pc.Color(...color.map(x=>x/255));material.emissive=new pc.Color(...color.map(x=>x/510));material.update();workbenchMaterials.push(material)
   const e=new pc.Entity('Workbench '+type);e.addComponent('render',{type,material,castShadows:false,receiveShadows:false});workbenchRoot.addChild(e);e.setLocalPosition(...position);e.setLocalScale(...scale);return e
  }
  mesh('box',[0,-.08,0],[6.3,.12,6.3],[45,72,96])
  for(const o of state.cargo){const r=o.radius,extent=o.shape==='cube'?2*r/Math.sqrt(3):o.shape==='cylinder'?2*r/Math.sqrt(2):2*r;mesh(o.shape==='cube'?'box':o.shape,o.center,[extent,extent,extent],o.color)}
  mesh('sphere',state.obstacle.center,Array(3).fill(2*state.obstacle.radius),[190,132,70])
  mesh('cylinder',state.goal.center,[.46,.05,.46],[45,240,145])
  focus.hidden=false;focus.onclick=()=>{camera.lookAt(state.anchor[0],state.anchor[1]+.25,state.anchor[2]);const a=camera.getEulerAngles();yaw=a.y;pitch=a.x;canvas.focus()}
 }
 let net=null,walker=null,eye=camera.getPosition().toArray(),third=false,viewWas=false,autoQuality=false,slowWindows=0,fastWindows=0
 const avatars=new Map()
 const lit=new pc.Entity('Avatar lighting')
 lit.addComponent('light',{type:'directional',color:new pc.Color(1,.95,.88),intensity:1.4})
 lit.setEulerAngles(40,35,0);app.root.addChild(lit)
 app.scene.ambientLight=new pc.Color(.45,.45,.45)
 if(params.get('session')==='1'){
   net=await import('./session.js')
   const get=async name=>{const r=await fetch('./'+name);if(!r.ok)throw Error(name+' HTTP '+r.status);return r.json()}
   const rig=await get('human.json')
   boneNames=rig.bones
   let spawn
   if(destination==='hall'){
     spawn=net.HALL_SPAWN.slice()
   }else{
     const [grid,manifest]=await Promise.all([get('collision.json'),get('capture.json')])
     if(grid.captureSha256!==manifest.sha256)throw Error('Capture collision mismatch')
     collision=net.createRealityCollision(grid)
     spawn=net.findWalkingSpawn(collision,net.REALITY_SPAWN)
     if(!spawn)throw Error('No body-clear spawn')
   }
   eye=spawn.slice();camera.setPosition(...spawn);camera.lookAt(...(destination==='hall'?initialTarget:[0,spawn[1],0]))
   const angles=camera.getEulerAngles();yaw=angles.y;pitch=angles.x
   if(collision&&params.get('mode')==='walk')walker=net.createWalker(collision,spawn)
   autoQuality=params.get('auto')!=='0'&&!!walker
   human=await new Promise((resolve,reject)=>app.assets.loadFromUrl('./human.glb','container',(err,a)=>err?reject(err):resolve(a)))
   session=net.connectReality({
     zone:destination,
     onCorrection:p=>{eye=p.slice();walker?.correct(p);camera.setPosition(...p)},
     onPlayers:list=>{peers=list},
     onStatus:message=>status.textContent=message,
     onGuide:message=>document.getElementById('answer').textContent=message,
     onTask:receiveTask,
     onWorkbench:renderWorkbench
   })
   leaveSession=()=>session.close()
   document.getElementById('guide').hidden=destination==='hall'
   document.getElementById('human-credit').hidden=false
   document.getElementById('mode').hidden=destination==='hall'
   document.getElementById('mode').textContent=walker?'Switch to free flight':'Try grounded walking'
   document.getElementById('mode').onclick=()=>{params.set('mode',walker?'fly':'walk');navigate()}
   document.getElementById('view').hidden=!walker
   document.getElementById('view').onclick=()=>{third=!third}
   document.getElementById('auto-quality').hidden=false
   document.getElementById('auto-quality').textContent=autoQuality?'Auto quality: on':'Auto quality: off'
   document.getElementById('auto-quality').onclick=()=>{autoQuality=!autoQuality;slowWindows=fastWindows=0;document.getElementById('auto-quality').textContent=autoQuality?'Auto quality: on':'Auto quality: off'}
   document.getElementById('walk-status').textContent=destination==='hall'?'Multiplayer hall: bounded free flight; collisions not calibrated.':walker?'Grounded mode: provisional floor, Space/A jumps, V/Y changes camera.':params.get('mode')==='walk'?'Grounded spawn blocked; using free flight safely.':'Free-flight mode; grounded walking available as an experiment.'
   let localAI=null,busy=false
   const aiButton=document.getElementById('local-ai'),aiStatus=document.getElementById('ai-status')
   aiButton.onclick=async()=>{
     if(localAI){localAI.destroy();localAI=null;aiButton.textContent='Enable on-device AI (if already installed)';aiStatus.textContent='Default: server rule-based guide.';return}
     aiButton.disabled=true
     try{
       const api=globalThis.LanguageModel
       const config={initialPrompts:[{role:'system',content:'You are Ari, a fictional virtual-world guide. The player is exploring an apartment reconstructed from photographs. WASD and left stick move, mouse drag and right stick look, Q/E change height. Collisions are approximate. You cannot change the world, execute actions or access personal data. Be concise and acknowledge uncertainty. You are AI, not a human.'}]}
       if(!api||await api.availability(config)!=='available'){aiStatus.textContent='No ready on-device model. No download started; using the server guide.';return}
       localAI=await api.create(config)
       aiStatus.textContent='Local generative AI enabled; responses are private to this browser and may be inaccurate.'
       aiButton.textContent='Disable on-device AI'
     }catch{aiStatus.textContent='On-device AI unavailable. Using the server guide.'}
     finally{aiButton.disabled=false}
   }
   document.getElementById('guide').onsubmit=async e=>{
     e.preventDefault();if(busy)return
     const input=document.getElementById('question'),q=input.value.trim()
     if(!q)return
     input.value='';canvas.focus()
     if(/^workbench:\s*/i.test(q)){taskButton.hidden=true;taskTrace=null;document.getElementById('answer').textContent=session.workbench(q.replace(/^workbench:\s*/i,''))?'Ari is checking the research chamber…':'Task unavailable while disconnected.';return}
     if(/^task:\s*/i.test(q)){taskButton.hidden=true;taskTrace=null;document.getElementById('answer').textContent=session.task(q.replace(/^task:\s*/i,''))?'Ari is checking the research chamber…':'Task unavailable while disconnected.';return}
     if(!localAI){session.ask(q);return}
     busy=true
     try{
       const answer=await localAI.prompt(q,{signal:AbortSignal.timeout(20000)})
       document.getElementById('answer').textContent='Ari (local AI): '+String(answer).slice(0,1200)
     }catch{session.ask(q)}
     finally{busy=false}
   }
   document.getElementById('reset').onclick=()=>location.reload()
 }
 const markers=new Map()
 // Use calibrated parent-space axes, so the imported skeleton's FBX rotations
 // do not turn a nominal knee bend into a sideways twist.
 function buildHumanRig(entity){
   const rig={}
   for(const key of net.HUMAN_JOINTS){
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
 function syncHumans(dt){
   const self=session?.state()?.id
   const visiblePeers=third&&self?[...peers,{id:self,name:'You',position:eye.slice()}]:peers
   for(const [id,entry] of avatars)if(!visiblePeers.some(p=>p.id===id)){entry.entity.destroy();avatars.delete(id)}
   for(const peer of visiblePeers){
     if(!human)continue
     let entry=avatars.get(peer.id)
     if(!entry){
       const entity=human.resource.instantiateRenderEntity({castShadows:false,receiveShadows:false})
       app.root.addChild(entity)
       entity.setPosition(peer.position[0],peer.position[1]-1.55,peer.position[2])
       const joints=buildHumanRig(entity)
       entry={entity,joints,motion:net.createHumanMotion(),target:peer.position.slice(),moving:false,mode:'idle',basePosition:entity.getPosition().clone()};avatars.set(peer.id,entry)
     }
     const p=entry.basePosition,target=new pc.Vec3(peer.position[0],peer.position[1]-1.55,peer.position[2])
     const delta=target.clone().sub(p),distance=delta.length(),velocity=delta.clone().mulScalar(8)
     entry.moving=distance>.025
     p.lerp(p,target,1-Math.exp(-dt*8))
     let lookYaw=null,lookPitch=0
     // The guide turns its head toward a nearby visitor; gaze is local presentation,
     // not a new sensor or server-side perception capability.
     if(peer.id==='reality-guide-01'){
       const near=[{position:eye},...peers.filter(p=>p.id!==peer.id)].sort((a,b)=>Math.hypot(...a.position.map((x,i)=>x-peer.position[i]))-Math.hypot(...b.position.map((x,i)=>x-peer.position[i])))[0]
       if(near){
         const v=near.position.map((x,i)=>x-peer.position[i]),horizontal=Math.hypot(v[0],v[2])
         if(horizontal>.2&&horizontal<3.5){lookYaw=Math.atan2(v[0],v[2])*180/Math.PI;lookPitch=-Math.atan2(v[1],horizontal)*180/Math.PI}
       }
     }else if(peer.id===self){lookYaw=yaw+180;lookPitch=pitch}
     const grounded=destination==='apartment'&&peer.position[1]<.48
     const pose=net.updateHumanMotion(entry.motion,{dt,velocity:velocity.toArray(),grounded,lookYaw,lookPitch})
     entry.mode=pose.mode
     entry.entity.setEulerAngles(0,pose.yaw,0)
     entry.entity.setPosition(p.x,p.y+pose.bob,p.z)
     applyHumanPose(entry.joints,pose)
     entry.entity.enabled=target.clone().sub(camera.getPosition()).length()>1.7
   }
 }
 function renderMarkers(){
   for(const [id,node] of markers)if(!peers.some(p=>p.id===id)){node.remove();markers.delete(id)}
   for(const peer of peers){
     let node=markers.get(peer.id)
     if(!node){node=document.createElement('div');node.className='peer-marker';node.textContent=peer.name;document.body.append(node);markers.set(peer.id,node)}
     const pos=new pc.Vec3(...peer.position), delta=pos.clone().sub(camera.getPosition())
     const screen=camera.camera.worldToScreen(pos)
     const visible=delta.dot(camera.forward)>.15&&screen.x>=0&&screen.x<canvas.clientWidth&&screen.y>=0&&screen.y<canvas.clientHeight
     node.hidden=!visible
     if(visible){node.style.left=screen.x+'px';node.style.top=screen.y+'px'}
   }
 }
 const keys=new Set(),dead=v=>Math.abs(v||0)<.18?0:v
 addEventListener('keydown',e=>{if(e.target?.matches?.('input,textarea,select,[contenteditable=true]'))return;if(['KeyW','KeyA','KeyS','KeyD','KeyQ','KeyE','ShiftLeft','ShiftRight','Space','KeyV'].includes(e.code)){keys.add(e.code);e.preventDefault()}})
 addEventListener('keyup',e=>keys.delete(e.code));addEventListener('blur',()=>keys.clear())
 let drag=false
 canvas.addEventListener('pointerdown',e=>{drag=true;canvas.setPointerCapture(e.pointerId);canvas.focus()})
 canvas.addEventListener('pointerup',()=>drag=false);canvas.addEventListener('pointercancel',()=>drag=false)
 canvas.addEventListener('pointermove',e=>{if(drag){yaw-=e.movementX*.12;pitch=Math.max(-85,Math.min(85,pitch-e.movementY*.12))}})
 document.getElementById('reset').onclick=session?navigate:reset
 document.getElementById('quality').onclick=()=>{autoQuality=false;document.getElementById('auto-quality').textContent='Auto quality: off';ratio=ratio===1?.65:1;resize();document.getElementById('quality').textContent=ratio===1?'Reduce resolution':'Restore resolution'}
 const backend=device.isWebGPU?'WebGPU':'WebGL2'
 let frames=0,windowStart=performance.now(),fps=0
 app.on('update',dt=>{
  dt=Math.min(dt,.1)
  const p=document.hasFocus()&&!document.hidden&&!document.activeElement?.matches('input,textarea,select,[contenteditable=true]')?Array.from(navigator.getGamepads?.()||[]).find(p=>p?.connected&&p.mapping==='standard'):null
  const x=(keys.has('KeyD')?1:0)-(keys.has('KeyA')?1:0)+dead(p?.axes[0])
  const z=(keys.has('KeyS')?1:0)-(keys.has('KeyW')?1:0)+dead(p?.axes[1])
  const y=(keys.has('KeyE')?1:0)-(keys.has('KeyQ')?1:0)
  yaw-=dead(p?.axes[2])*110*dt;pitch=Math.max(-85,Math.min(85,pitch-dead(p?.axes[3])*85*dt))
  camera.setEulerAngles(pitch,yaw,0)
  const speed=(keys.has('ShiftLeft')||keys.has('ShiftRight')||p?.buttons[5]?.pressed?3:1.5)*dt
  // Limit combined input speed, then apply the shared exploration boundaries.
  const magnitude=Math.max(1,Math.hypot(x,y,z))
  if(walker){
    const toggle=keys.has('KeyV')||!!p?.buttons[3]?.pressed
    if(toggle&&!viewWas)third=!third
    viewWas=toggle
    const a=yaw*Math.PI/180
    eye=walker.step({x:x*Math.cos(a)+z*Math.sin(a),z:z*Math.cos(a)-x*Math.sin(a),jump:keys.has('Space')||!!p?.buttons[0]?.pressed,run:keys.has('ShiftLeft')||keys.has('ShiftRight')||!!p?.buttons[5]?.pressed,dt})
    camera.setPosition(...eye)
    if(third){const behind=camera.forward.clone().mulScalar(-2.6);const desired=[eye[0]+behind.x,eye[1]+behind.y+.25,eye[2]+behind.z];camera.setPosition(...net.safeCameraOffset(collision,eye,desired))}
  }else{
    const before=camera.getPosition().toArray()
    camera.translateLocal(x*speed/magnitude,0,z*speed/magnitude);camera.translate(0,y*speed/magnitude,0)
    if(session)camera.setPosition(...(collision?collision.slide(before,camera.getPosition().toArray()):net.boundHall(camera.getPosition().toArray())))
    eye=camera.getPosition().toArray()
  }
  if(session){
    session.send(eye)
    syncHumans(dt)
    renderMarkers()
  }
  frames++;const now=performance.now()
  if(now-windowStart>=1000){fps=frames*1000/(now-windowStart);metrics.textContent=backend+(params.has('fallback')?' (fallback)':'')+' · '+fps.toFixed(1)+' FPS · '+canvas.width+'×'+canvas.height;frames=0;windowStart=now;if(autoQuality){slowWindows=fps<24?slowWindows+1:0;fastWindows=fps>50?fastWindows+1:0;const next=net.graphicsScale(ratio,fps,slowWindows,fastWindows);if(next!==ratio){ratio=next;resize();slowWindows=fastWindows=0}}}
 })
 if(!session)status.textContent='Captured scene loaded'
 window.__realityLab={backend,ready:true,fallback:params.has('fallback')||(requested==='webgpu'&&!device.isWebGPU),position:()=>eye.slice(),destination,detail:lowDetail?'low':'high',walk:()=>({enabled:!!walker,grounded:walker?.grounded()??null,third,qualityScale:ratio,autoQuality}),fps:()=>fps,resolution:()=>[canvas.width,canvas.height],session:()=>session?.state()||null,collisionCells:()=>collision?.count||0,workbench:()=>workbenchState?{version:workbenchState.version,completed:workbenchState.completed,cargo:workbenchState.cargo,goal:workbenchState.goal,rendered:workbenchRoot?.children.length||0}:null,avatars:()=>[...avatars].map(([id,e])=>({id,joints:Object.keys(e.joints).length,enabled:e.entity.enabled,moving:e.moving,mode:e.mode,speed:e.motion.speed,phase:e.motion.phase,gazeYaw:e.motion.gazeYaw,rotations:Object.fromEntries(Object.entries(e.joints).map(([k,j])=>[k,[j.node.getLocalRotation().x,j.node.getLocalRotation().y,j.node.getLocalRotation().z,j.node.getLocalRotation().w]]))}))}
 console.log('REALITY_READY '+backend)
 } catch(e){
 const message=e?.message||String(e)
 if(requested==='webgpu'&&!params.has('strict')){
   status.textContent='WebGPU unavailable; switching to WebGL2…'
   params.set('backend','webgl');params.set('fallback','1')
   location.replace(location.pathname+'?'+params)
 }else{
   status.textContent='Unable to load scene: '+message
   console.error(e)
   window.__realityLab={ready:false,error:message}
 }
}
