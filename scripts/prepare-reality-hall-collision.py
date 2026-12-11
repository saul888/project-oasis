"""Generate candidate occupancy and floor evidence for the hall, not live physics."""
import hashlib,io,json,math,zipfile
from collections import Counter,defaultdict
from pathlib import Path
from PIL import Image
root=Path("world-reality-lab")
raw=(root/"hall.sog").read_bytes()
meta=json.loads((root/"hall.json").read_text())
assert hashlib.sha256(raw).hexdigest()==meta["sha256"]=="2c9ef67e619878cdb85d8f972cc6b1b8a8c76cbd7b4ed1137ac97bbd78785202"
origin=[-15,-5,-15]
step=.5
dims=[60,34,70]
counts=Counter()
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    assert sum(i.file_size for i in z.infolist())<=400*1024*1024
    m=json.loads(z.read("meta.json"))
    assert m["version"]==2 and 0<m["count"]<=8000000
    def pixels(name,mode):
        with Image.open(io.BytesIO(z.read(name))) as im:
            assert m["count"]<=im.width*im.height<=10000000
            return im.convert(mode).tobytes()
    low,high=[pixels(n,"RGB") for n in m["means"]["files"]]
    color=pixels(m["sh0"]["files"][0],"RGBA")
    size=pixels(m["scales"]["files"][0],"RGB")
    scales=[math.exp(v) for v in m["scales"]["codebook"]]
    for i in range(m["count"]):
        if color[4*i+3]<170 or max(scales[v] for v in size[3*i:3*i+3])>.6:continue
        cell=[]
        for j in range(3):
            k=3*i+j
            q=(high[k]*256+low[k])/65535
            v=m["means"]["mins"][j]+q*(m["means"]["maxs"][j]-m["means"]["mins"][j])
            value=math.copysign(math.expm1(abs(v)),v)*(1 if j==0 else -1)
            cell.append(math.floor((value-origin[j])/step))
        if all(0<=v<dims[j] for j,v in enumerate(cell)):
            counts[tuple(cell)]+=1
occupied=sorted(k for k,v in counts.items() if v>=15)
assert 100<len(occupied)<math.prod(dims)*.7
layers=Counter(y for x,y,z in occupied)
# A broad horizontal layer may be a floor OR a ceiling. Report candidates only.
candidates=[{"heightBand":[origin[1]+y*step,origin[1]+(y+1)*step],"occupiedColumns":n} for y,n in layers.most_common(8)]
result={"version":1,"captureSha256":meta["sha256"],"origin":origin,"dims":dims,"step":step,"occupied":[(x*dims[1]+y)*dims[2]+z for x,y,z in occupied],"floorCandidates":candidates,"method":"high-opacity small Gaussian centers, >=15 per voxel","status":"candidate only; requires visual and walkability review"}
(root/"hall-collision-candidate.json").write_text(json.dumps(result,separators=(",",":"))+"\n")
print("HALL_COLLISION_CANDIDATE",json.dumps({"cells":len(occupied),"floorCandidates":candidates,"sourceSplats":m["count"]}))
