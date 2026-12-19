"""Independent enumeration of every admissible coordinate pair in two modalities."""
import itertools,json,numpy as np
from enclosure_witness import LOW,N,STEP,initial,update
from cross_view_witness import evaluate

def cells(raw):
    out=np.zeros(N,dtype=bool)
    for g in itertools.combinations(range(3),2):
        axes=[]
        for a,n in enumerate(N):
            axes.append([i for i in range(n) if all(any(raw[a][b,j] for j in range(max(0,i-1),min(n,i+2))) for b in g)])
        for i,j in itertools.product(*axes):out[i,j]=True
    return out
def test():
    rng=np.random.default_rng(72000);ct=0
    for _ in range(500):
        raw={k:[rng.random((3,n))>rng.uniform(.01,.99) for n in N] for k in ('H','V')}
        h,_=evaluate(raw,True,'translate',0);u=cells(raw['H'])|cells(raw['V']);x,y=np.nonzero(u)
        if not len(x):assert h['bound']['status']=='inconsistent' and h['bound']['box'] is None
        else:
            want=[[LOW[0]+STEP*x.min(),LOW[1]+STEP*y.min()],[LOW[0]+STEP*(x.max()+1),LOW[1]+STEP*(y.max()+1)]]
            assert np.allclose(h['bound']['box'],want,atol=1e-10)
        smaller={k:[v&(rng.random(v.shape)>.3) for v in a] for k,a in raw.items()}
        h2,_=evaluate(smaller,True,'translate',0)
        if h2['bound']['box'] is not None:
            assert h['bound']['box'] is not None
            q=np.array(h2['bound']['box']);p=np.array(h['bound']['box']);assert np.all(q[0]>=p[0]-1e-10) and np.all(q[1]<=p[1]+1e-10)
        ct+=1
    # Explicit asymmetric branch counterexample to intersection.
    raw={k:[np.zeros((3,n),dtype=bool) for n in N] for k in ('H','V')}
    for k,i in [('H',10),('V',40)]:
        for a in (0,1):raw[k][a][:,i]=True
    h,_=evaluate(raw,True,'translate',0)
    assert not np.any(cells(raw['H'])&cells(raw['V'])) and h['bound']['box'] is not None
    missing=initial();b0,_=evaluate({'H':raw['H'],'V':missing},True,'translate',0)
    update(missing,dict(bank=1,axis=0,tile=1,clear=None));b1,_=evaluate({'H':raw['H'],'V':missing},True,'translate',0)
    assert b0==b1 and not b1['certified']
    return dict(exact_union_cases=ct,monotone_cases=ct,intersection_counterexample=True,missing_not_clear=True)
if __name__=='__main__':print(json.dumps(test()))
