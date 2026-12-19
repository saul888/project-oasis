"""Exact independent coordinate-pair enumeration, monotonicity and missingness."""
import itertools,json,numpy as np
from enclosure_witness import initial,update,enclosure,LOW,N,STEP
def test():
    rng=np.random.default_rng(71000);checks=0
    for _ in range(400):
        raw=[rng.random((3,n))>rng.uniform(.01,.99) for n in N]
        for single in (False,True):
            b,ps,_=enclosure(raw,single);cell=np.zeros(N,dtype=bool)
            for group in ([(0,)] if single else itertools.combinations(range(3),2)):
                allowed=[]
                for ax,n in enumerate(N):
                    allowed.append([i for i in range(n) if all(any(raw[ax][j,k] for k in range(max(0,i-1),min(n,i+2))) for j in group)])
                for i,j in itertools.product(*allowed):cell[i,j]=True
            x,y=np.nonzero(cell)
            assert np.array_equal(ps[0],cell.any(1)) and np.array_equal(ps[1],cell.any(0))
            if not len(x):assert b['status']=='inconsistent' and b['box'] is None
            else:
                expect=[[LOW[0]+STEP*x.min(),LOW[1]+STEP*y.min()],[LOW[0]+STEP*(x.max()+1),LOW[1]+STEP*(y.max()+1)]]
                assert np.allclose(b['box'],expect,atol=1e-10)
            shrunk=[a & (rng.random(a.shape)>.2) for a in raw]
            _,ps2,_=enclosure(shrunk,single)
            assert all(np.all(~v|u) for v,u in zip(ps2,ps))
            checks+=1
    raw=initial();before=enclosure(raw)[0];update(raw,dict(bank=0,axis=0,tile=1,clear=None));assert before==enclosure(raw)[0]
    return dict(exact_enumerations=checks,monotonicity=checks,missing_unchanged=True)
if __name__=='__main__':print(json.dumps(test()))
