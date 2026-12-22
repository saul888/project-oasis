"""Independent scalar projection test and shared-frame nonidentifiability check."""
import argparse,itertools,json,math
from pathlib import Path
import numpy as np
from symmetry_geometry import project_box_free,min_depth_window,NPIX,WINDOW,POINT,HALF,DEPTH_PAD
from symmetry_geometry_probe import cameras

def scalar(center,witness,m,depth):
    coords=[];ds=[]
    for a,b,c in itertools.product((-1,1),repeat=3):
        q=[2*center[0]-witness[0]+a*(2*HALF+POINT),2*center[1]-witness[1]+b*(2*HALF+POINT),witness[2]+c*POINT,1.]
        v=[sum(m[i,j]*q[j] for j in range(4)) for i in range(4)]
        if v[3]<=0:return False
        coords.append((math.floor((v[0]/v[3]+1)*NPIX/2),math.floor((1-v[1]/v[3])*NPIX/2)));ds.append(v[3])
    lo=[min(x[i] for x in coords) for i in (0,1)];hi=[max(x[i] for x in coords) for i in (0,1)];mid=[(a+b)//2 for a,b in zip(lo,hi)]
    if any(a<0 or b>=NPIX or m-a>WINDOW or b-m>WINDOW or m-WINDOW<0 or m+WINDOW>=NPIX for a,b,m in zip(lo,hi,mid)):return False
    return max(ds)+DEPTH_PAD < min(float(depth[y,x]) for x in range(mid[0]-WINDOW,mid[0]+WINDOW+1) for y in range(mid[1]-WINDOW,mid[1]+WINDOW+1))

def run():
    _,_,matrices=cameras();rng=np.random.default_rng(65101);n=0;positive=0;negative=0;translation_checks=0
    for m in matrices:
        for k in range(20):
            depth=rng.uniform(.6,1.8)+rng.uniform(-.02,.02,size=(NPIX,NPIX));mind=min_depth_window(depth)
            p=rng.uniform([.35,-.25,.006],[.65,.0,.075])
            cs=rng.uniform([.24,-.38],[.76,.20],size=(100,2))
            actual=project_box_free(cs,p,m,mind)
            ref=np.array([scalar(c,p,m,depth) for c in cs],bool)
            assert np.array_equal(actual,ref),(k,np.where(actual!=ref))
            n+=len(cs);positive+=int(actual.sum());negative+=int((~actual).sum())
            # Coherent world-coordinate translations are unobservable without an
            # external fixed anchor: M' = M T(-shift), p' = p+shift, c'=c+shift.
            d=rng.uniform(-.1,.1,size=2);T=np.eye(4);T[:2,3]=-d
            translated=project_box_free(cs+d,p+np.r_[d,0],m@T,mind)
            assert np.array_equal(actual,translated)
            translation_checks+=len(cs)
    return dict(projection_comparisons=n,free_results=positive,not_free_results=negative,coherent_translation_invariance_checks=translation_checks)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True);p=a.parse_args()
    r=run();Path(p.output).write_text(json.dumps(r,indent=2)+'\n');print(r)
