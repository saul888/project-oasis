"""Synthetic pilot, not robotics or a novelty claim.
Randomized single-variable interventions with noisy observed effects.
All policies receive identical intervention histories and candidate change signals.
"""
import random
import json
import math
import statistics

METHODS=("random","recency","static","adaptive","oracle")

def episode(seed, budget, method, n=24, rounds=120):
    rng=random.Random(seed)
    policy_rng=random.Random(seed+1000000)
    relevant=set(rng.sample(range(n),4))
    alpha=[1.]*n
    beta=[1.]*n
    static_a=[1.]*n
    static_b=[1.]*n
    last=[-1]*n
    successes=0
    for t in range(rounds):
        if t in (40,80):
            relevant=set(rng.sample(range(n),4))
        # Randomized probe: intervention identity and noisy response observed.
        probe=rng.randrange(n)
        response=int(rng.random() < (.9 if probe in relevant else .1))
        for i in range(n):
            alpha[i]=1+.97*(alpha[i]-1)
            beta[i]=1+.97*(beta[i]-1)
        alpha[probe]+=response
        beta[probe]+=1-response
        static_a[probe]+=response
        static_b[probe]+=1-response
        last[probe]=t
        changed=rng.sample(range(n),8)
        critical=set(changed)&relevant
        if method=="random":
            order=policy_rng.sample(changed,len(changed))
        elif method=="recency":
            order=sorted(changed,key=lambda i:last[i],reverse=True)
        elif method=="static":
            order=sorted(changed,key=lambda i:static_a[i]/(static_a[i]+static_b[i]),reverse=True)
        elif method=="adaptive":
            order=sorted(changed,key=lambda i:alpha[i]/(alpha[i]+beta[i]),reverse=True)
        elif method=="oracle":
            order=sorted(changed,key=lambda i:i in relevant,reverse=True)
        else:
            raise ValueError(method)
        # Simplified task succeeds iff every critical change is inspected.
        successes+=critical.issubset(set(order[:budget]))
    return successes/rounds

def evaluate():
    rows=[]
    for budget in (1,2,4,6):
        results={m:[episode(s,budget,m) for s in range(1000,1200)] for m in METHODS}
        rng=random.Random(89+budget)
        comparisons={}
        for m in ("random","recency","static"):
            diffs=[a-b for a,b in zip(results["adaptive"],results[m])]
            boot=sorted(statistics.mean(rng.choices(diffs,k=len(diffs))) for _ in range(1000))
            comparisons[m]={"difference":statistics.mean(diffs),"ci95":[boot[25],boot[974]]}
        rows.append({"budget":budget,"mean":{m:statistics.mean(v) for m,v in results.items()},
                     "paired_adaptive_comparisons":comparisons})
    return {"experiment":"089","rows":rows,"seeds":[1000,1199],
            "limitations":["Synthetic binary dependencies and scripted success criterion",
            "All methods receive one free randomized intervention per round; cost not modeled",
            "Change candidates are supplied, not perceived",
            "Adaptive method is ordinary exponential forgetting, not a novel algorithm",
            "No uncertainty-only or published planner baseline yet; pilot only"]}

if __name__=="__main__":
    print(json.dumps(evaluate(),indent=2))
