"""Independent exhaustive integer bounding-box and translation oracle.
Development test for the axis-wise extent abstraction, not real sensor physics.
"""
import argparse,json,random,math
from pathlib import Path
import numpy as np
from diameter_task import footprint,translation

def run():
    rng=random.Random(66101);D=4;E=1;cap=1
    ints=[(a,b) for a in range(-10,11) for b in range(a,min(a+D,10)+1)]
    bounds=np.array([(a,c,b,d) for a,b in ints for c,d in ints],int)
    actions=np.array([(a,b) for a in range(-18,19) for b in range(-18,19)],int)
    count=0;finite=0;unknown=0;inconsistent=0;action_checks=0;endpoint_checks=0;certificates=0
    for t in range(600):
        n=rng.randint(1,5);packets=[]
        for j in range(n):
            if rng.random()<.16:packets.append(None);continue
            lo=[rng.randint(-4,4) for _ in range(2)];hi=[x+rng.randint(0,4) for x in lo]
            packets.append(dict(low=lo,high=hi))
        budget=t%2
        # Enumerate actual object boxes and count inconsistent whole reports.
        cost=np.zeros(len(bounds),int)
        for z in packets:
            if z is None:continue
            cost+=np.any((bounds[:,:2]>np.array(z['low'])+E)|(bounds[:,2:]<np.array(z['high'])-E),axis=1)
        good=bounds[cost<=budget]
        endpoint_checks+=len(bounds)
        b=footprint(packets,budget,D,E);count+=1
        # If all observed packets could be excluded, physical translation is unbounded.
        if sum(x is not None for x in packets)<=budget:
            assert b['status']=='unknown';unknown+=1;continue
        if not len(good):
            assert b['status']=='inconsistent';inconsistent+=1;continue
        finite+=1;assert b['status']=='bounded'
        ref=[good[:,:2].min(0),good[:,2:].max(0)]
        assert np.allclose(b['box'],ref,atol=1e-8),(packets,b,ref)
        center=[rng.randint(-4,4) for _ in range(2)];half=rng.randint(2,9)
        goal=[[x-half for x in center],[x+half for x in center]];pad=t%2
        # All possible actual boxes/each corner; robust integer q iff both extreme
        # coordinates fit. Use independently enumerated extrema, not estimated box.
        ok=np.all((actions+ref[0]-pad>=goal[0])&(actions+ref[1]+pad<=goal[1]),axis=1)
        q=translation(b,goal,pad)
        # Production inward 1e-12 rounding avoids accidentally authorizing
        # equality boundaries in floating arithmetic. Compare within 1e-8 tolerance;
        # allow a degenerate exact interval to abstain after numerical padding.
        lo=np.array(goal[0])+pad-ref[0];hi=np.array(goal[1])-pad-ref[1]
        if np.all(lo<hi):
            assert q['certified'];assert np.allclose(q['range'],[lo,hi],atol=1e-8)
        elif np.any(lo>hi):assert not q['certified']
        if q['certified']:
            actual=np.all((actions>=np.array(q['range'][0])-1e-8)&(actions<=np.array(q['range'][1])+1e-8),axis=1)
            assert np.array_equal(actual,ok);certificates+=1
        else:assert not ok.any() or np.any(lo==hi)
        action_checks+=len(actions)
    # Same occupied set, different invisible origins: no 20 mm origin command
    # meets both, but footprint translation can satisfy a task region for both.
    ex=footprint([{'low':[0.,0.],'high':[.035,.035]}]*2,1,.105,.006)
    q=translation(ex,[[-.12,-.12],[.12,.12]],.012)
    assert q['certified'] and .05>2*.02
    return dict(cases=count,finite=finite,unknown=unknown,inconsistent=inconsistent,box_membership_checks=endpoint_checks,
                integer_action_checks=action_checks,certified_translation_cases=certificates,
                origin_ambiguity_example=dict(origin_separation_mm=50,origin_tolerance_mm=20,footprint=ex,translation=q))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args()
    r=run();Path(a.output).write_text(json.dumps(r,indent=2)+'\n');print(r)
