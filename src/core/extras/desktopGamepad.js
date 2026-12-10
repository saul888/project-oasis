// The operating system pairs Bluetooth controllers. The Gamepad API reads their input.
const neutral = Object.freeze({ connected:false, index:-1, x:0,z:0,lookX:0,lookY:0,jump:false,run:false,view:false })
function stick(x,y,dead=.16){
  x=Number.isFinite(x)?Math.max(-1,Math.min(1,x)):0
  y=Number.isFinite(y)?Math.max(-1,Math.min(1,y)):0
  const length=Math.hypot(x,y)
  if(length<=dead)return [0,0]
  const strength=(Math.min(length,1)-dead)/(1-dead)
  return [x/length*strength,y/length*strength]
}
export function readDesktopGamepad(pads,active=true,preferred=-1){
  if(!active||!pads)return neutral
  const candidates=Array.from(pads).filter(p=>p?.connected&&p.mapping==='standard'&&p.axes.length>=4)
  const pad=candidates.find(p=>p.index===preferred)||candidates[0]
  if(!pad)return neutral
  const [x,z]=stick(pad.axes[0],pad.axes[1])
  const [lookX,lookY]=stick(pad.axes[2],pad.axes[3],.18)
  const down=i=>!!pad.buttons[i]?.pressed||pad.buttons[i]?.value>.5
  return {connected:true,index:pad.index,x,z,lookX,lookY,jump:down(0),run:down(10)||down(5),view:down(3)}
}
export function pollDesktopGamepad(previous=-1){
  if(typeof navigator==='undefined'||typeof document==='undefined')return neutral
  try{
    const focused=document.hasFocus()&&!document.hidden&&!document.activeElement?.matches('input,textarea,select,[contenteditable=true]')
    return readDesktopGamepad(navigator.getGamepads?.(),focused,previous)
  }catch{return neutral}
}
