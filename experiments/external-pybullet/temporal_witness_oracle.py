"""Independent exhaustive history enumeration, plus silent-switch falsification."""
import argparse,itertools,json,random
from pathlib import Path
from temporal_witness import advance,mask_update,bound
from diameter_task import contains,goal_box

def enumerate_costs(masks,k):
    n=len(masks)
    if not n:return [0,0]
    out=[None,None]
    for path in itertools.product(range(2),repeat=n):
        if any(not masks[t][g] for t,g in enumerate(path)):continue
        switches=sum(a!=b for a,b in zip(path,path[1:]))
        if switches<=k and (out[path[-1]] is None or switches<out[path[-1]]):out[path[-1]]=switches
    return out

def packet(xlo,xhi=None,y=.20):
    return dict(low=[xlo,y],high=[xlo if xhi is None else xhi,y],zmin=.2,zmax=.2)

def run():
    n=checks=0
    masks=list(itertools.product((False,True),repeat=2))
    rng=random.Random(69000)
    for seq in itertools.chain(itertools.product(masks,repeat=5),
                               (tuple(rng.choice(masks) for i in range(10)) for _ in range(200))):
        n+=1
        for k in (0,1,2,4,9):
            c=None
            for i,mask in enumerate(seq):
                c=mask_update(advance(c,k),mask)
                assert c==enumerate_costs(seq[:i+1],k)
                checks+=1
    # Stage one establishes a range-only hypothesis; stage two changes which
    # group is good, with range still geometrically compatible but misleading.
    a=packet(.4);b,c=bound(a,[packet(.56),packet(.56)],[a],[0,0]);assert c==[None,0]
    a2=packet(.41);c2=[packet(.31,.41),packet(.31,.41)];r2=[packet(.50)]
    truth=[[.31,.20],[.41,.20]]
    vals={}
    for name,prior in [('hard0',advance(c,0)),('hard1',advance(c,1)),('local',[0,0])]:
        bb,cc=bound(a2,c2,r2,prior)
        vals[name]=dict(prior=prior,bound=bb,costs=cc,release_certified=contains(bb,goal_box(),.012),
                        covers_truth=all(lo<=a+1e-10 and hi>=b-1e-10 for lo,hi,a,b in zip(bb['box'][0],bb['box'][1],truth[0],truth[1])))
    assert vals['hard0']['release_certified'] and not vals['hard0']['covers_truth']
    assert not vals['hard1']['release_certified'] and vals['hard1']['covers_truth']
    assert not vals['local']['release_certified'] and vals['local']['covers_truth']
    return dict(histories=n,dp_prefix_comparisons=checks,silent_switch=vals,actual_truth=truth,goal=goal_box())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();r=run();Path(a.output).write_text(json.dumps(r,indent=2)+'\n');print(r['histories'],r['dp_prefix_comparisons'])
