"""Exact finite refinement checks, sentinel invariants and inherited union oracle."""
import itertools,json,numpy as np
from refined_withdrawal import level_plan,refined_plan,guard_decision,height_decision
from cross_view_witness_test import test as union_test

def test():
    rng=np.random.default_rng(73000);ncase=0;saved=0
    for _ in range(500):
        b=int(rng.integers(0,3));air=bool(rng.integers(0,2));n=int(rng.integers(1,9));z,c=level_plan(b,air);L=len(z)
        truth=rng.random((n,L))<rng.uniform(0,.15);all_hits=set(np.flatnonzero(truth).tolist())
        coarse={i*L+j for i in range(n) for j in c};ch=sorted(all_hits&coarse)
        refined,extra=refined_plan(b,air,n,ch);observed=set(ch)|(set(extra)&all_hits)
        assert [not any(j//L==i for j in observed) for i in range(n)]==[not row.any() for row in truth]
        assert not coarse.intersection(extra) and len(coarse)+len(extra)<=n*L
        assert all(len([q for q in extra if q//L==i])==L-len(c) for i in refined)
        saved+=n*L-len(coarse)-len(extra);ncase+=1
    def pressure(low,high):return dict(packet=dict(low=low,high=high),load=.4,robot_contact=False)
    a=pressure([.4,.2],[.45,.24])
    assert guard_decision(a,pressure([.38,.18],[.46,.25]))['ok'] # expansion not translation
    assert not guard_decision(a,pressure([.42,.2],[.47,.24]))['ok']
    assert not guard_decision(a,None)['ok']
    assert guard_decision(a,a)['ok'] # stale identical cannot be caught by this test
    for delta in (-.16,.16,.34):
        b=pressure([.4+delta,.2],[.45+delta,.24]);c=pressure([.42+delta,.2],[.47+delta,.24])
        assert not guard_decision(b,c)['ok'] # constant frame bias cancels
    assert height_decision(None,None)['ok']
    assert height_decision([[1,15],[2,30]],[[1,15],[2,30]])['ok']
    assert not height_decision([[1,15],[2,30]],[[1,20],[2,35]])['ok']
    assert not height_decision([[1,15]],[])['ok']
    return dict(refinement_cases=ncase,exact_clear_equivalence=ncase,synthetic_rays_skipped=saved,pressure_expansion_shift_loss_bias_stale=True,height_change_missing=True,union=union_test())
if __name__=='__main__':print(json.dumps(test()))
