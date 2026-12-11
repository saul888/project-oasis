"""SOG v2 position decoder: https://developer.playcanvas.com/user-manual/gaussian-splatting/formats/sog-v2/
Approximate occupied cells, not a surveyed or calibrated physics mesh."""
import hashlib, io, json, math, zipfile
from collections import Counter
from pathlib import Path
from PIL import Image
root=Path("world-reality-lab")
source=(root/"apartment.sog").read_bytes()
manifest=json.loads((root/"capture.json").read_text())
assert hashlib.sha256(source).hexdigest()==manifest["sha256"]
origin=[-5,-2,-5]
dims=[40,20,56]
step=.25
with zipfile.ZipFile(io.BytesIO(source)) as z:
    m=json.loads(z.read("meta.json"))
    assert m["version"]==2 and 0<m["count"]<=2000000
    def pixels(name,mode):
        with Image.open(io.BytesIO(z.read(name))) as im:
            assert im.width*im.height>=m["count"] and im.width*im.height<=4000000
            return im.convert(mode).tobytes()
    low,high=[pixels(n,"RGB") for n in m["means"]["files"]]
    color=pixels(m["sh0"]["files"][0],"RGBA")
    size=pixels(m["scales"]["files"][0],"RGB")
    scales=[math.exp(v) for v in m["scales"]["codebook"]]
    counts=Counter()
    for i in range(m["count"]):
        if color[4*i+3]<170 or max(scales[v] for v in size[3*i:3*i+3])>.40: continue
        p=[]
        for j in range(3):
            k=3*i+j
            q=(high[k]*256+low[k])/65535
            v=m["means"]["mins"][j]+q*(m["means"]["maxs"][j]-m["means"]["mins"][j])
            p.append(math.copysign(math.expm1(abs(v)),v)*(1 if j==0 else -1))
        cell=[math.floor((v-origin[j])/step) for j,v in enumerate(p)]
        if all(0<=v<dims[j] for j,v in enumerate(cell)):
            x,y,z0=cell
            counts[(x*dims[1]+y)*dims[2]+z0]+=1
    occupied=sorted(k for k,v in counts.items() if v>=12)
    assert 100<len(occupied)<math.prod(dims)*.7
    result={"version":1,"captureSha256":manifest["sha256"],"origin":origin,"dims":dims,"step":step,"occupied":occupied,"method":"SOG v2 high-opacity center density, >=12 per .25-unit voxel; approximate"}
    (root/"collision.json").write_text(json.dumps(result,separators=(",",":"))+"\n")
    print("REALITY_COLLISION",json.dumps({"cells":len(occupied),"capture":manifest["sha256"]}))
