"""Synthetic one-step value-of-information benchmark; not a novelty claim."""
import random
import math
import json
import statistics

METHODS=("no_probe","random_probe","uncertainty_probe","goal_voi")
def update(q,y):
    a=.9 if y else .1
    return q*a/(q*a+(1-q)*(1-a))
def utility(q,changed,k):
    ordered=sorted(changed,key=lambda i:q[i],reverse=True)
    return math.prod(1-q[i] for i in ordered[k:])
def choose(q,changed,budget):
    best=utility(q,changed,budget)
    chosen=None
    for i in changed:
        py=.1+.8*q[i]
        u=0
        for y,w in ((True,py),(False,1-py)):
            r=q.copy();r[i]=update(q[i],y)
            u+=w*utility(r,changed,budget-1)
        if u>best+1e-12:
            best=u;chosen=i
    return chosen
def run(seed,budget,method):
    rng=random.Random(seed);prng=random.Random(seed+999999)
    n=24;q=[1/6]*n;relevant=set(rng.sample(range(n),4))
    successes=probes=0
    for t in range(120):
        if rng.random()<.035:relevant=set(rng.sample(range(n),4))
        changed=rng.sample(range(n),8)
        noise=[rng.random() for _ in range(n)]
        q=[.965*x+.035/6 for x in q]
        k=budget
        i=None
        if method=="random_probe":i=prng.randrange(n)
        elif method=="uncertainty_probe":i=max(changed,key=lambda j:q[j]*(1-q[j]))
        elif method=="goal_voi":i=choose(q,changed,k)
        if i is not None:
            q[i]=update(q[i],noise[i]<(.9 if i in relevant else .1))
            k-=1;probes+=1
        selected=sorted(changed,key=lambda j:q[j],reverse=True)[:k]
        successes+=set(changed).intersection(relevant).issubset(selected)
        # Inspections reveal whether a changed variable matters, equally for all methods.
        for j in selected:q[j]=float(j in relevant)
        assert len(selected)+(i is not None)<=budget
    return successes/120,probes/120
def evaluate():
    rows=[]
    for b in (2,4,6):
        vals={m:[run(s,b,m) for s in range(3000,3200)] for m in METHODS}
        comparisons={}
        for m in METHODS[:-1]:
            d=[x[0]-y[0] for x,y in zip(vals["goal_voi"],vals[m])]
            rng=random.Random(91+b)
            boot=sorted(statistics.mean(rng.choices(d,k=len(d))) for _ in range(1000))
            comparisons[m]={"difference":statistics.mean(d),"ci95":[boot[25],boot[974]]}
        rows.append({"budget":b,"means":{m:statistics.mean(x[0] for x in v) for m,v in vals.items()},
            "probe_rates":{m:statistics.mean(x[1] for x in v) for m,v in vals.items()},"paired":comparisons})
    return {"experiment":"091","rows":rows,"limitations":["Myopic expected utility, conventional value of information",
        "Independent marginal approximation despite fixed cardinality",
        "Inspections reveal exact relevance; supplied candidates; synthetic task",
        "No long-horizon information benefit in probe decision",
        "Results may reject proposed method"]}
if __name__=="__main__":print(json.dumps(evaluate(),indent=2))
