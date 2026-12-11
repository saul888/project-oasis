// Bluetooth pairing is handled by the OS. Custom mappings stay on this browser.
export const PROFILE_KEY='oasis.gamepad.profile.v1'
const neutral=Object.freeze({connected:false,index:-1,x:0,z:0,lookX:0,lookY:0,jump:false,run:false,view:false})
export function validProfile(p){
  return p&&typeof p.id==='string'&&p.id.length<=512&&Array.isArray(p.axes)&&p.axes.length===4&&new Set(p.axes).size===4&&p.axes.every(n=>Number.isInteger(n)&&n>=0&&n<32)&&Array.isArray(p.invert)&&p.invert.length===4&&p.invert.every(v=>typeof v==='boolean')&&Array.isArray(p.buttons)&&p.buttons.length===3&&p.buttons.every(n=>Number.isInteger(n)&&n>=0&&n<64)
}
function stick(x,y,dead=.16){
  x=Number.isFinite(x)?Math.max(-1,Math.min(1,x)):0
  y=Number.isFinite(y)?Math.max(-1,Math.min(1,y)):0
  const length=Math.hypot(x,y)
  if(length<=dead)return [0,0]
  const strength=(Math.min(length,1)-dead)/(1-dead)
  return [x/length*strength,y/length*strength]
}
export function readDesktopGamepad(pads,active=true,preferred=-1,profile=null){
  if(!active||!pads)return neutral
  const custom=validProfile(profile)?profile:null
  const mapped=p=>custom&&p.id===custom.id&&custom.axes.every(n=>n<p.axes.length)&&custom.buttons.every(n=>n<p.buttons.length)
  const candidates=Array.from(pads).filter(p=>p?.connected&&p.mapping!=='xr-standard'&&(mapped(p)||(p.mapping==='standard'&&p.axes.length>=4)))
  const pad=candidates.find(p=>p.index===preferred)||candidates[0]
  if(!pad)return neutral
  const config=mapped(pad)?custom:null
  const axes=config?config.axes.map((n,i)=>pad.axes[n]*(config.invert[i]?-1:1)):pad.axes
  const [x,z]=stick(axes[0],axes[1])
  const [lookX,lookY]=stick(axes[2],axes[3],.18)
  const down=i=>!!pad.buttons[i]?.pressed||pad.buttons[i]?.value>.5
  return {connected:true,index:pad.index,x,z,lookX,lookY,jump:down(config?.buttons[0]??0),run:config?down(config.buttons[1]):down(10)||down(5),view:down(config?.buttons[2]??3)}
}
let profileRaw, profile
export function pollDesktopGamepad(previous=-1){
  if(typeof navigator==='undefined'||typeof document==='undefined')return neutral
  try{
    const focused=document.hasFocus()&&!document.hidden&&!document.activeElement?.matches('input,textarea,select,[contenteditable=true]')
    const raw=localStorage.getItem(PROFILE_KEY)
    if(raw!==profileRaw){profileRaw=raw;try{profile=JSON.parse(raw)}catch{profile=null}}
    return readDesktopGamepad(navigator.getGamepads?.(),focused,previous,profile)
  }catch{return neutral}
}
