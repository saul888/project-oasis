"""Controlled outlier/missing-report cases for the actual 062 estimator.
No physical simulation; analytical bounds are conditional on honest localization error.
"""
import argparse
import json
import math
import random
from pathlib import Path
from late_commitment import AGREE, estimate

class FakeIO:
    def __init__(self, xs):self.xs=iter(xs);self.reads=0
    def sense(self):
        self.reads+=1;x=next(self.xs)
        return {} if x is None else {'goal':dict(xyz=[*x,0.],top=0.,width=.13,pixels=50)}


def run():
    rng=random.Random(62004);rows=[]
    for eps in (0.,.003,.006,.012,.020):
        for fault in ('none','missing','arbitrary'):
            counts={m:dict(cases=0,accepted=0,rejected=0,reads=0,bound_checks=0,max_error=0.) for m in ('full-three','adaptive-two-three')}
            for _ in range(200):
                truth=(rng.uniform(.3,.7),rng.uniform(-.25,.25));xs=[];bad=rng.randrange(3)
                for i in range(3):
                    radius=eps*math.sqrt(rng.random());angle=rng.uniform(0,2*math.pi)
                    xy=(truth[0]+radius*math.cos(angle),truth[1]+radius*math.sin(angle))
                    if i==bad and fault=='missing':xy=None
                    elif i==bad and fault=='arbitrary':xy=(truth[0]+rng.uniform(-.2,.2),truth[1]+rng.uniform(-.2,.2))
                    xs.append(xy)
                for m,z in counts.items():
                    io=FakeIO(xs);rec=[];v=estimate(io,'goal',m,rec,'synthetic');z['cases']+=1;z['reads']+=io.reads
                    if v is None:z['rejected']+=1;assert eps>AGREE/2;continue
                    z['accepted']+=1;err=math.dist(v['xyz'][:2],truth)
                    bound=math.sqrt(2)*eps if io.reads==3 and all(x is not None for x in xs) else eps+AGREE/2
                    assert err<=bound+1e-12,(eps,xs,truth,v,bound)
                    z['bound_checks']+=1;z['max_error']=max(z['max_error'],err)
            rows.extend(dict(epsilon=eps,fault=fault,mode=m,**z) for m,z in counts.items())
    # Deliberate budget violation: identical wrong reports cause an undetectable wrong agreement.
    io=FakeIO([(.6,.2),(.6,.2),(.4,.2)]);rec=[];v=estimate(io,'goal','adaptive-two-three',rec,'synthetic')
    err=math.dist(v['xyz'][:2],(.4,.2));assert err>.19 and io.reads==2
    return dict(rows=rows,summary={m:{k:sum(r[k] for r in rows if r['mode']==m) for k in ('cases','accepted','rejected','reads','bound_checks')} for m in ('full-three','adaptive-two-three')},out_of_model_correlated_false_accept_m=err)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();x=run();Path(a.output).write_text(json.dumps(x,indent=2)+'\n');print(json.dumps(x['summary']))
