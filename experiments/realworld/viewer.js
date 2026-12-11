import * as pc from './engine/playcanvas.mjs'
const canvas=document.getElementById('scene'), status=document.getElementById('status'), metrics=document.getElementById('metrics')
const params=new URLSearchParams(location.search)
const requested=params.get('backend')==='webgl'?'webgl':'webgpu'
try {
 const device=await pc.createGraphicsDevice(canvas,{deviceTypes:[requested==='webgpu'?pc.DEVICETYPE_WEBGPU:pc.DEVICETYPE_WEBGL2],antialias:false})
 const options=new pc.AppOptions()
 options.graphicsDevice=device
 options.componentSystems=[pc.CameraComponentSystem,pc.GSplatComponentSystem]
 options.resourceHandlers=[pc.TextureHandler,pc.GSplatHandler,pc.BinaryHandler]
 const app=new pc.AppBase(canvas)
 app.init(options)
 let ratio=1
 function resize(){device.maxPixelRatio=1;app.setCanvasResolution(pc.RESOLUTION_FIXED,Math.max(1,Math.floor(innerWidth*ratio)),Math.max(1,Math.floor(innerHeight*ratio)))}
 resize();addEventListener('resize',resize)
 const camera=new pc.Entity('Camera')
 camera.addComponent('camera',{clearColor:new pc.Color(.12,.14,.17),fov:60,nearClip:.03,farClip:150})
 app.root.addChild(camera)
 let yaw=0,pitch=0
 function reset(){camera.setPosition(-3.8,.4,7.2);camera.lookAt(0,.4,0);const e=camera.getEulerAngles();yaw=e.y;pitch=e.x}
 reset()
 const asset=new pc.Asset('Apartment','gsplat',{url:'./apartment.sog'})
 app.assets.add(asset)
 const ready=new Promise((resolve,reject)=>{asset.ready(resolve);asset.once('error',reject)})
 app.assets.load(asset)
 app.start()
 await ready
 const splat=new pc.Entity('Captured apartment')
 splat.setEulerAngles(180,0,0)
 splat.addComponent('gsplat',{asset})
 app.root.addChild(splat)
 let session=null, peers=[]
 if(params.get('session')==='1'){
   const net=await import('./session.js')
   session=net.connectReality({
     onCorrection:p=>camera.setPosition(...p),
     onPlayers:list=>{peers=list},
     onStatus:message=>status.textContent=message
   })
   document.getElementById('reset').onclick=()=>location.reload()
 }
 const markers=new Map()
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
 addEventListener('keydown',e=>{if(['KeyW','KeyA','KeyS','KeyD','KeyQ','KeyE','ShiftLeft','ShiftRight'].includes(e.code)){keys.add(e.code);e.preventDefault()}})
 addEventListener('keyup',e=>keys.delete(e.code));addEventListener('blur',()=>keys.clear())
 let drag=false
 canvas.addEventListener('pointerdown',e=>{drag=true;canvas.setPointerCapture(e.pointerId);canvas.focus()})
 canvas.addEventListener('pointerup',()=>drag=false);canvas.addEventListener('pointercancel',()=>drag=false)
 canvas.addEventListener('pointermove',e=>{if(drag){yaw-=e.movementX*.12;pitch=Math.max(-85,Math.min(85,pitch-e.movementY*.12))}})
 document.getElementById('reset').onclick=session?()=>location.reload():reset
 document.getElementById('quality').onclick=()=>{ratio=ratio===1?.65:1;resize();document.getElementById('quality').textContent=ratio===1?'Reduce resolution':'Restore resolution'}
 const backend=device.isWebGPU?'WebGPU':'WebGL2'
 let frames=0,windowStart=performance.now(),fps=0
 app.on('update',dt=>{
  dt=Math.min(dt,.1)
  const p=document.hasFocus()&&!document.hidden?Array.from(navigator.getGamepads?.()||[]).find(p=>p?.connected&&p.mapping==='standard'):null
  const x=(keys.has('KeyD')?1:0)-(keys.has('KeyA')?1:0)+dead(p?.axes[0])
  const z=(keys.has('KeyS')?1:0)-(keys.has('KeyW')?1:0)+dead(p?.axes[1])
  const y=(keys.has('KeyE')?1:0)-(keys.has('KeyQ')?1:0)
  yaw-=dead(p?.axes[2])*110*dt;pitch=Math.max(-85,Math.min(85,pitch-dead(p?.axes[3])*85*dt))
  camera.setEulerAngles(pitch,yaw,0)
  const speed=(keys.has('ShiftLeft')||keys.has('ShiftRight')||p?.buttons[5]?.pressed?3:1.5)*dt
  // Limit combined input speed, then apply the shared exploration boundaries.
  const magnitude=Math.max(1,Math.hypot(x,y,z))
  camera.translateLocal(x*speed/magnitude,0,z*speed/magnitude);camera.translate(0,y*speed/magnitude,0)
  if(session){
    const p=camera.getPosition()
    camera.setPosition(Math.max(-5,Math.min(5,p.x)),Math.max(-2,Math.min(3,p.y)),Math.max(-5,Math.min(9,p.z)))
    session.send(camera.getPosition().toArray())
    renderMarkers()
  }
  frames++;const now=performance.now()
  if(now-windowStart>=1000){fps=frames*1000/(now-windowStart);metrics.textContent=backend+(params.has('fallback')?' (fallback)':'')+' · '+fps.toFixed(1)+' FPS · '+canvas.width+'×'+canvas.height;frames=0;windowStart=now}
 })
 if(!session)status.textContent='Captured scene loaded'
 window.__realityLab={backend,ready:true,fallback:params.has('fallback')||(requested==='webgpu'&&!device.isWebGPU),position:()=>camera.getPosition().toArray(),fps:()=>fps,resolution:()=>[canvas.width,canvas.height],session:()=>session?.state()||null}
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
