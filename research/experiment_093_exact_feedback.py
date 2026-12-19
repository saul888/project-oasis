"""Exact 64-state belief benchmark. Exploratory; known group structure.
Every policy learns from binary task outcomes. Exact optimal repair selection.
"""
import random,json,statistics,itertools
N=6
STATES=range(1<<N)
METHODS=("feedback_only","random_probe","entropy_probe","goal_voi","future_voi")
def predict(w,h):
    w=w.copy()
    for g in range(N):
        bit=1<<g
        for s in STATES:
            if not s&bit:
                a,b=w[s],w[s|bit]
                w[s]=(1-h)*a+h*b;w[s|bit]=h*a+(1-h)*b
    return w
def normalize(w):
    z=sum(w)
    if z<=0:raise ValueError("impossible observation")
    return [x/z for x in w]
def options(c,k):
    # Omitted variables must all be noncritical; contradictory polarities impossible.
    out={}
    for omitted in itertools.combinations(c,len(c)-k):
        mask=bits=0;valid=True
        for i in omitted:
            bit=1<<(i//4);v=(1-i%2)*bit
            if mask&bit and bits&bit!=v:valid=False;break
            mask|=bit;bits|=v
        if valid:out[(mask,bits)]=tuple(s for s in STATES if s&mask==bits)
    return list(out.values()) or [()]
def best(w,opts):
    return max(opts,key=lambda ss:sum(w[s] for s in ss))
def probe(w,g,y):
    return [x*(.9 if ((s>>g)&1)==y else .1) for s,x in enumerate(w)]
def run(seed,k,h,method):
    rng=random.Random(seed);prng=random.Random(seed+100000)
    state=rng.randrange(64);w=[1/64]*64;success=probes=0
    for t in range(100):
        for g in range(N):
            if rng.random()<h:state^=1<<g
        w=predict(w,h)
        c=rng.sample(range(24),8);noise=[rng.random() for _ in range(N)]
        opts=options(c,k);less=options(c,k-1)
        base=sum(w[s] for s in best(w,opts));g=None
        if method=="random_probe":g=prng.randrange(N)
        elif method=="entropy_probe":g=max(range(N),key=lambda j:sum(w[s] for s in STATES if s&(1<<j))*(1-sum(w[s] for s in STATES if s&(1<<j))))
        elif method in ("goal_voi","future_voi"):
            score=base
            for j in range(N):
                u=sum(sum(v[s] for s in best(v,less)) for v in (probe(w,j,0),probe(w,j,1)))
                p=sum(w[s] for s in STATES if s&(1<<j))
                if method=="future_voi":u+=.15*p*(1-p)
                if u>score+1e-12:score=u;g=j
        if g is not None:
            y=int(noise[g]<(.9 if state&(1<<g) else .1))
            w=normalize(probe(w,g,y));opts=less;probes+=1
        ss=best(w,opts);ok=state in ss;success+=ok
        w=normalize([x if (s in ss)==ok else 0 for s,x in enumerate(w)])
    return success/100,probes/100
def evaluate():
    rows=[]
    for h in (.01,.15):
        for k in (3,5,7):
            vals={m:[run(s,k,h,m) for s in range(5000,5040)] for m in METHODS}
            rows.append({"hazard":h,"budget":k,"success":{m:statistics.mean(x[0] for x in v) for m,v in vals.items()},"probe_rate":{m:statistics.mean(x[1] for x in v) for m,v in vals.items()}})
    return {"rows":rows,"limitations":["Known latent structure and transition rate","40 exploratory seeds","Future bonus heuristic","No physical embodiment","Exact state enumeration scales exponentially"]}
if __name__=="__main__":print(json.dumps(evaluate(),indent=2))
