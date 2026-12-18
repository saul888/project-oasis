"""068 independent integer-mm bbox oracle: mandatory anchor and group fault budget."""
import argparse,json,random
from pathlib import Path
import numpy as np
from group_witness import group_bound
def run():
    rng=random.Random(68101)
    bounds=np.array([(a,b) for a in range(-200,201) for b in range(a,min(a+105,200)+1)],dtype=np.int32)
    def groups(cam,ran,p,axis):
        valid=(bounds[:,0]<=p['low'][axis]+6)&(bounds[:,1]>=p['high'][axis]-6)
        bits=np.zeros(len(bounds),dtype=np.int32);rb=np.zeros(len(bounds),bool)
        for j,r in enumerate(cam):
            if r is not None:bits|=((bounds[:,0]>r['low'][axis]+6)|(bounds[:,1]<r['high'][axis]-6)).astype(np.int32)<<j
        for r in ran:
            if r is not None:rb|=(bounds[:,0]>r['low'][axis]+6)|(bounds[:,1]<r['high'][axis]-6)
        # Independent endpoint enumeration, record feasible summaries separately
        # for each camera-violation mask and for zero range violations.
        out={}
        for bit in [0]+[1<<j for j in range(len(cam))]:
            x=bounds[valid&(bits==bit)]
            if len(x):out[('camera',bit)]=(int(x[:,0].min()),int(x[:,1].max()))
        x=bounds[valid&~rb]
        if len(x):out[('range',0)]=(int(x[:,0].min()),int(x[:,1].max()))
        return out
    def pkt():
        lo=[rng.randint(-70,35) for _ in range(2)];hi=[x+rng.randint(0,35) for x in lo]
        return dict(low=lo,high=hi)
    def meters(p):return None if p is None else {k:[x/1000 for x in p[k]] for k in ('low','high')}
    stats=dict(cases=600,axis_endpoint_checks=0,compatible_mask_pairs=0,mode_comparisons=0,monotonicity_checks=0,bounded=0,inconsistent=0,no_anchor=0)
    for t in range(600):
        p=None if t%13==0 else pkt()
        cs=[None if rng.random()<.17 else pkt() for _ in range(rng.randint(0,6))]
        rs=[None if rng.random()<.17 else pkt() for _ in range(rng.randint(0,4))]
        c=[meters(v) for v in cs];r=[meters(v) for v in rs];anchor=meters(p)
        if p is not None:
            x,y=groups(cs,rs,p,0),groups(cs,rs,p,1);stats['axis_endpoint_checks']+=2*len(bounds)
        for mode in ('group','camera','range'):
            z=group_bound(anchor,c,r,mode);stats['mode_comparisons']+=1
            if p is None:assert z['status']=='unknown';stats['no_anchor']+=1;continue
            ok=[(g,a,b) for (g,i),a in x.items() for (h,j),b in y.items() if g==h and mode in ('group',g) and (i|j).bit_count()<=1]
            stats['compatible_mask_pairs']+=len(ok)
            if not ok:assert z['status']=='inconsistent';stats['inconsistent']+=1;continue
            ref=np.array([[min(a[0] for _,a,b in ok),min(b[0] for _,a,b in ok)],[max(a[1] for _,a,b in ok),max(b[1] for _,a,b in ok)]])/1000
            assert z['status']=='bounded' and np.allclose(ref,z['box'],atol=1e-8)
            assert z['feasible_groups']==[g for g in ('camera','range') if any(v[0]==g for v in ok)]
            stats['bounded']+=1
            zz=group_bound(anchor,c+[meters(pkt())],r+[meters(pkt())],mode)
            assert zz['status']=='inconsistent' or (np.all(np.array(zz['box'][0])>=ref[0]-1e-8) and np.all(np.array(zz['box'][1])<=ref[1]+1e-8))
            stats['monotonicity_checks']+=1
    return stats
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args()
    r=run();Path(a.output).write_text(json.dumps(r,indent=2)+'\n');print(r)
