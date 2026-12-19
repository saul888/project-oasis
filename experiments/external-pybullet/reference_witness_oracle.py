"""Independent lattice endpoint enumeration for axis/whole-bank hypotheses."""
import argparse,itertools,json,random
from pathlib import Path
import numpy as np
from reference_witness import reference_bound

def integer_reference(rows,single):
    # Generated observations have integer-mm extrema; exact extrema of
    # endpoint constraints occur at integers. Free axes are explicitly unknown.
    groups=[(0,)] if single else list(itertools.combinations(range(3),2))
    out=[];checks=0
    L,H=np.meshgrid(np.arange(-132,272),np.arange(-132,272),indexing='ij')
    valid=(L<=H)&(H-L<=105)
    for g in groups:
        axes=[];bad=False
        for a in (0,1):
            rs=[r['interval'] for r in rows if r['axis']==a and r['bank'] in g and r['interval'] is not None]
            if not rs:axes.append(None);continue
            mask=valid.copy()
            for lo,hi in rs:mask&=(L<=lo+6)&(H>=hi-6)
            checks+=int(valid.sum())
            if not np.any(mask):bad=True;axes.append(None)
            else:axes.append([int(L[mask].min()),int(H[mask].max())])
        out.append(('inconsistent' if bad else 'unknown' if None in axes else 'bounded',axes))
    possible=[a for s,a in out if s!='inconsistent'];axes=[]
    for a in (0,1):
        axes.append([min(v[a][0] for v in possible),max(v[a][1] for v in possible)] if possible and all(v[a] is not None for v in possible) else None)
    return ('inconsistent' if not possible else 'unknown' if None in axes else 'bounded'),axes,out,checks

def to_m(rows):
    return [dict(r,interval=None if r['interval'] is None else [v/1000 for v in r['interval']]) for r in rows]
def run():
    rng=random.Random(7000);stats=dict(cases=0,comparisons=0,lattice_checks=0,monotone=0,bounded=0,inconsistent=0,unknown=0)
    def sample():
        x=rng.randrange(-20,140)
        return dict(bank=rng.randrange(3),axis=rng.randrange(2),tile=0,interval=None if rng.random()<.18 else [x,x+rng.randrange(0,min(161-x,30))])
    for k in range(360):
        rows=[sample() for _ in range(rng.randrange(0,18))];stats['cases']+=1
        for single in (False,True):
            s,axes,branches,checks=integer_reference(rows,single);b=reference_bound(to_m(rows),single)
            assert b['status']==s
            assert [q['status'] for q in b['hypotheses']]==[v[0] for v in branches]
            for x,y in zip(b['axes'],axes):
                if y is None:assert x is None
                else:assert np.allclose(np.array(x)*1000,y,atol=1e-6)
            stats[s]+=1;stats['comparisons']+=1;stats['lattice_checks']+=checks
            after=reference_bound(to_m(rows+[sample()]),single)
            if s=='inconsistent':assert after['status']=='inconsistent'
            if s=='bounded':
                assert after['status']!='unknown'
                if after['status']=='bounded':
                    assert np.all(np.array(after['box'][0])>=np.array(b['box'][0])-1e-9)
                    assert np.all(np.array(after['box'][1])<=np.array(b['box'][1])+1e-9)
            stats['monotone']+=1
    return stats
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();r=run();Path(a.output).write_text(json.dumps(r,indent=2)+'\n');print(r)
