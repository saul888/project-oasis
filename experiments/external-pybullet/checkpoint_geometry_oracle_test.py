"""Independent lattice oracle for 064. Integer-aligned report boxes and transitions.

For each candidate grid center and shared offset, directly count violated report pairs.
No subset enumeration, no box intersection/prediction/pruning from the implementation.
On integer-aligned difference constraints, a feasible integer center has an integer
offset, and an integer endpoint has a feasible integer history whenever it has a
real-valued one. Thus this tests the exact feasible states/costs on the lattice.
"""
import argparse,json,random
from pathlib import Path
import numpy as np
from checkpoint_geometry import (Tracker,decision,BROAD_SUPPORT,POINT_ERROR,REFERENCE_SUPPORT,REFERENCE)

# units: 10 mm; x=25..75, y=-35..15, b=-8..8.
X=np.arange(25,76);Y=np.arange(-35,16);B=np.arange(-8,9)
U=X[:,None]+B[None,:];V=Y[:,None]+B[None,:]
BIG=99

def make_report(lo,hi,r):
    # A necessity interval [lo,hi] for the translated center, in integer units.
    h=r+POINT_ERROR
    return {'high':[a*.01+h for a in lo],'low':[a*.01-h for a in hi]}

def random_report(rng,u,b,bad=False):
    off=(rng.choice((-12,12)),0) if bad else (0,0)
    lo=[v+d-rng.randint(0,2) for v,d in zip(u,off)];hi=[v+d+rng.randint(0,2) for v,d in zip(u,off)]
    z={}
    if rng.random()>.12 or bad:z['source']=make_report(lo,hi,BROAD_SUPPORT)
    if rng.random()>.12:z['goal']=make_report([v+r-rng.randint(0,1) for v,r in zip(b,(48,20))],[v+r+rng.randint(0,1) for v,r in zip(b,(48,20))],REFERENCE_SUPPORT)
    return z

def limits(r,rad):
    return np.rint((np.array(r['high'])-rad-POINT_ERROR)*100).astype(int),np.rint((np.array(r['low'])+rad+POINT_ERROR)*100).astype(int)

def direct_cost(views):
    violations=np.zeros((51,51,17,17),dtype=np.uint8)
    for v in views:
        gx=np.ones((51,17),dtype=bool);gy=gx.copy()
        if 'source' in v:
            lo,hi=limits(v['source'],BROAD_SUPPORT)
            gx&=(U>=lo[0])&(U<=hi[0]);gy&=(V>=lo[1])&(V<=hi[1])
        if 'goal' in v:
            lo,hi=limits(v['goal'],REFERENCE_SUPPORT)
            gx&=(B+48>=lo[0])&(B+48<=hi[0]);gy&=(B+20>=lo[1])&(B+20<=hi[1])
        violations+=~(gx[:,None,:,None]&gy[None,:,None,:])
    return violations.min(axis=(2,3)).astype(int)

def direct_predict(dp,dx,dy):
    padded=np.pad(dp,((dx,dx),(dy,dy)),constant_values=BIG);out=np.full_like(dp,BIG)
    for i in range(2*dx+1):
        for j in range(2*dy+1):
            out=np.minimum(out,padded[i:i+51,j:j+51])
    return out

def represented(tracker):
    out=np.full((51,51),BIG)
    for spent,(lo,hi) in tracker.states:
        ix=np.flatnonzero((X>=lo[0]*100-1e-7)&(X<=hi[0]*100+1e-7))
        iy=np.flatnonzero((Y>=lo[1]*100-1e-7)&(Y<=hi[1]*100+1e-7))
        q=np.ix_(ix,iy);out[q]=np.minimum(out[q],spent)
    return out

def run():
    stats=dict(histories=0,checkpoints=0,grid_cost_checks=0,truth_checks=0,certificates=0,wrong_certificates=0,inconsistent_checkpoints=0,peak_branches=0)
    for seed in range(64101,64197):
        rng=random.Random(seed);cap=seed%3;tracker=Tracker(cap);dp=np.zeros((51,51),dtype=int)
        x,y=46,-15;spent=0;valid=seed%2==1
        for t in range(4):
            dx,dy=(0,0) if t==0 else (rng.randint(0,3),rng.randint(0,3))
            x+=rng.randint(-dx,dx);y+=rng.randint(-dy,dy);b=(rng.randint(-8,8),rng.randint(-8,8));u=(x+b[0],y+b[1])
            bad=bool(rng.random()<.65 and (not valid or spent<cap));spent+=int(bad)
            v=[random_report(rng,u,b,bad and j==0) for j in range(4)]
            dp=direct_predict(dp,dx,dy)+direct_cost(v);dp=np.where(dp<=cap,dp,BIG)
            tracker.predict((dx*.01,dy*.01));tracker.observe(v,'source',BROAD_SUPPORT)
            actual=represented(tracker)
            if not np.array_equal(actual,dp):
                z=np.argwhere(actual!=dp)[0];raise AssertionError((seed,t,z,actual[tuple(z)],dp[tuple(z)],tracker.states))
            stats['grid_cost_checks']+=dp.size;stats['checkpoints']+=1;stats['inconsistent_checkpoints']+=int(not tracker.states)
            stats['peak_branches']=max(stats['peak_branches'],len(tracker.states))
            if valid:
                assert actual[x-25,y+35]<=spent,(seed,t,actual[x-25,y+35],spent)
                stats['truth_checks']+=1
                q=decision(tracker.boxes())
                if q['certified']:
                    err=((q['command'][0]-x*.01)**2+(q['command'][1]-y*.01)**2)**.5
                    stats['certificates']+=1;stats['wrong_certificates']+=int(err>.02000001)
                    assert err<=q['bound']+1e-8
        stats['histories']+=1
    # Two snapshots each require one bad report. A per-checkpoint reset accepts
    # the second, whereas the cumulative budget must reject it.
    a=Tracker(1)
    def packet():
        return [{'source':make_report([u,-15],[u+1,-14],BROAD_SUPPORT),'goal':make_report([48,20],[49,21],REFERENCE_SUPPORT)} for u in (45,45,64)]
    p=packet();a.observe(p,'source',BROAD_SUPPORT);assert a.states and all(e==1 for e,_ in a.states)
    a.predict((0,0));a.observe(p,'source',BROAD_SUPPORT);assert not a.states
    local=Tracker(1);local.observe(p,'source',BROAD_SUPPORT);assert local.states
    stats['reset_counterexample']=dict(cumulative_rejects_second=True,local_accepts_second=True)
    return stats
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args()
    r=run();Path(a.output).write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
