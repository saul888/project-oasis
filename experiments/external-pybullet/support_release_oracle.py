"""Independent integer lattice bbox oracle for mandatory pressure+optional camera evidence."""
import argparse,json,random
from pathlib import Path
import numpy as np
from support_release import mandatory_footprint
def run():
    rng=random.Random(67101)
    bounds=np.array([(a,b) for a in range(-200,201) for b in range(a,min(a+105,200)+1)],dtype=np.int32)
    def axis_groups(rs,p,axis):
        valid=(bounds[:,0]<=p['low'][axis]+6)&(bounds[:,1]>=p['high'][axis]-6)
        bits=np.zeros(len(bounds),dtype=np.int32)
        for j,r in enumerate(rs):
            if r is not None:bits|=((bounds[:,0]>r['low'][axis]+6)|(bounds[:,1]<r['high'][axis]-6)).astype(np.int32)<<j
        ans={}
        for bit in [0]+[1<<j for j in range(len(rs))]:
            chosen=bounds[valid&(bits==bit)]
            if len(chosen):ans[bit]=(int(chosen[:,0].min()),int(chosen[:,1].max()))
        return ans
    def pkt():
        lo=[rng.randint(-70,35) for _ in range(2)];hi=[x+rng.randint(0,35) for x in lo]
        return dict(low=lo,high=hi)
    def meters(p):
        return None if p is None else {k:[x/1000 for x in p[k]] for k in ('low','high')}
    result=dict(cases=500,axis_endpoint_checks=0,compatible_mask_pairs=0,bounded=0,inconsistent=0,no_pressure=0)
    for case in range(500):
        p=None if case%11==0 else pkt();rs=[None if rng.random()<.15 else pkt() for _ in range(rng.randint(0,6))]
        b=mandatory_footprint([meters(x) for x in rs],meters(p));state=b['status']
        if p is None:assert state=='unknown';result['no_pressure']+=1;continue
        x,y=axis_groups(rs,p,0),axis_groups(rs,p,1);result['axis_endpoint_checks']+=2*len(bounds)
        # Whole packet exclusion is shared across BOTH axes, not independent.
        ok=[(a,c) for i,a in x.items() for j,c in y.items() if (i|j).bit_count()<=1]
        result['compatible_mask_pairs']+=len(ok)
        if not ok:assert state=='inconsistent';result['inconsistent']+=1;continue
        ref=np.array([[min(a[0] for a,c in ok),min(c[0] for a,c in ok)],[max(a[1] for a,c in ok),max(c[1] for a,c in ok)]])/1000
        assert state=='bounded' and np.allclose(ref,b['box'],atol=1e-8),(rs,p,b,ref)
        result['bounded']+=1
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args()
    z=run();Path(a.output).write_text(json.dumps(z,indent=2)+'\n');print(z)
