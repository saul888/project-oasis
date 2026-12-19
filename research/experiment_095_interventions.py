"""Synthetic directed causal discovery with randomized single-node interventions.
One-step structural effects, hidden shared confounder, changing directed edges.
"""
import random,json,statistics,math
N=12
PAIRS=[(i,j) for i in range(N) for j in range(N) if i!=j]
def run(seed,method,budget,noise):
    rng=random.Random(seed);prng=random.Random(seed+10000)
    edges=set(rng.sample(PAIRS,12))
    sums={e:0. for e in PAIRS};counts={e:0. for e in PAIRS}
    scores=[]
    for t in range(2*budget):
        if t==budget:
            edges=set(rng.sample(PAIRS,12))
        z=rng.gauss(0,1)
        x=[z+rng.gauss(0,.5) for _ in range(N)]
        eps=[rng.gauss(0,noise) for _ in range(N)]
        j=prng.randrange(N)
        if method=="active":
            j=min(range(N),key=lambda i:sum(counts[i,k] for k in range(N) if k!=i))
        a=prng.choice((-1,1))
        if method!="passive":x[j]+=a
        y=[z+eps[k]+sum(x[i] for i in range(N) if (i,k) in edges) for k in range(N)]
        for e in PAIRS:
            sums[e]*=.99;counts[e]*=.99
        if method=="passive":
            for i,k in PAIRS:
                sums[i,k]+=x[i]*y[k];counts[i,k]+=1
        else:
            for k in range(N):
                if k!=j:
                    sums[j,k]+=a*y[k];counts[j,k]+=1
        if t in (budget-1,2*budget-1):
            ranked=sorted(PAIRS,key=lambda e:sums[e]/(counts[e]+5),reverse=True)
            scores.append(len(set(ranked[:12])&edges)/12)
    return scores
def evaluate():
    rows=[]
    for b in (120,480,1920):
        for noise in (.2,1.):
            v={m:[run(s,m,b,noise) for s in range(7000,7040)] for m in ("passive","random","active")}
            rows.append({"budget_per_phase":b,"noise":noise,"precision":{m:[statistics.mean(x[i] for x in a) for i in (0,1)] for m,a in v.items()}})
    return {"rows":rows,"limitations":["Linear synthetic one-step structural model","Full output vector observed per intervention","Known edge count used for evaluation","Active selection balances samples, not novel","Passive comparator is naive covariance, not a strong causal discovery baseline"]}
if __name__=="__main__":print(json.dumps(evaluate(),indent=2))
