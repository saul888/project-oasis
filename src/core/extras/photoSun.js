// RGBELoader's unflipped image data starts at the top of the panorama.
// Match Three.js equirectangular mapping: u=atan2(z,x)/(2*pi)+.5.
export function measurePhotoSun(data,width,height,decode=x=>x){
  if(!data||width<8||height<4)return null
  const channels=data.length/(width*height)
  if(channels!==3&&channels!==4)return null
  let peak=0,px=0,py=0,sum=0,count=0
  const luminance=(x,y)=>{
    const i=(y*width+x)*channels
    return .2126*decode(data[i])+.7152*decode(data[i+1])+.0722*decode(data[i+2])
  }
  for(let y=1;y<Math.floor(height*.49);y++)for(let x=0;x<width;x++){
    const l=luminance(x,y)
    if(!Number.isFinite(l)||l<0)continue
    sum+=l;count++
    if(l>peak){peak=l;px=x;py=y}
  }
  const mean=sum/Math.max(count,1)
  if(!(peak>mean*8&&mean>0))return null
  // Average nearby high-radiance pixels so the estimate is not a single noisy pixel.
  let sx=0,sy=0,sz=0
  for(let dy=-4;dy<=4;dy++)for(let dx=-4;dx<=4;dx++){
    const y=py+dy,x=(px+dx+width)%width
    if(y<0||y>=height/2)continue
    const l=luminance(x,y)
    if(!Number.isFinite(l)||l<peak*.25)continue
    const phi=((x+.5)/width-.5)*2*Math.PI
    const elevation=(.5-(y+.5)/height)*Math.PI
    sx+=l*Math.cos(elevation)*Math.cos(phi)
    sy+=l*Math.sin(elevation)
    sz+=l*Math.cos(elevation)*Math.sin(phi)
  }
  const norm=Math.hypot(sx,sy,sz)
  if(!(norm>0))return null
  return {towardsSun:[sx/norm,sy/norm,sz/norm],contrast:peak/mean}
}
