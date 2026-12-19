"""Pilot 090: charge every probe and inspection to a common budget.
Synthetic independent binary dependencies; no robotics or novelty claim.
"""
import random
import statistics
import json

METHODS=("random","static","forgetting","switching","switching_active")

def run(seed,budget,method):
    rng=random.Random(seed)
    prng=random.Random(seed+999999)
    n=24
    relevant=set(rng.sample(range(n),4))
    a=[1.]*n;b=[1.]*n;posterior=[1/6]*n
    successes=0;spent=0
    for t in range(120):
        if rng.random()<.035:
            relevant=set(rng.sample(range(n),4))
        changed=rng.sample(range(n),8)
        # Common potential intervention outcomes, independent of policy.
        noise=[rng.random() for _ in range(n)]
        if method=="forgetting":
            a=[1+.97*(x-1) for x in a];b=[1+.97*(x-1) for x in b]
        posterior=[.965*x+.035/6 for x in posterior]
        def score(i):
            return posterior[i] if method.startswith("switching") else a[i]/(a[i]+b[i])
        remaining=budget
        # One charged probe, leaving at least one inspection.
        if budget>=2:
            if method=="switching_active":
                probe=max(changed,key=lambda i:posterior[i]*(1-posterior[i]))
            else:
                probe=prng.randrange(n)
            y=noise[probe]<(.9 if probe in relevant else .1)
            a[probe]+=int(y);b[probe]+=int(not y)
            q=posterior[probe];lik1=.9 if y else .1;lik0=1-lik1
            posterior[probe]=q*lik1/(q*lik1+(1-q)*lik0)
            remaining-=1;spent+=1
        order=prng.sample(changed,len(changed)) if method=="random" else sorted(changed,key=score,reverse=True)
        selected=set(order[:remaining])
        spent+=len(selected)
        successes+=(set(changed)&relevant).issubset(selected)
    assert spent<=120*budget
    return successes/120

def evaluate():
    rows=[]
    for budget in (2,4,6):
        vals={m:[run(s,budget,m) for s in range(2000,2200)] for m in METHODS}
        comparisons={}
        for m in METHODS[:-1]:
            d=[x-y for x,y in zip(vals["switching_active"],vals[m])]
            rng=random.Random(900+budget)
            boot=sorted(statistics.mean(rng.choices(d,k=len(d))) for _ in range(1000))
            comparisons[m]={"difference":statistics.mean(d),"ci95":[boot[25],boot[974]]}
        rows.append({"budget":budget,"means":{m:statistics.mean(v) for m,v in vals.items()},"paired":comparisons})
    return {"experiment":"090","rows":rows,"limitations":["Synthetic binary relevance and supplied change candidates","Known observation noise and switching hazard in Bayesian method","No-probe allocation baseline not yet included","Uncertainty heuristic is conventional, not original","Independent marginal beliefs ignore graph structure"]}
if __name__=="__main__":
    print(json.dumps(evaluate(),indent=2))
