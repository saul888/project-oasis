"""Simulator-only paired intervention diagnostic.
Paired queries share exogenous state; charge two evaluations per pair.
"""
import random,json,statistics
N=12
PAIRS=[(i,j) for i in range(N) for j in range(N) if i!=j]
def run(seed,method,budget,noise):
    rng=random.Random(seed);prng=random.Random(seed+10000)
    edges=set(rng.sample(PAIRS,12))
    sums={e:0. for e in PAIRS};counts={e:0. for e in PAIRS}
    scores=[]
    for t in range(2*budget):
        if t==budget:edges=set(rng.sample(PAIRS,12))
        z=rng.gauss(0,1)
        x=[z+rng.gauss(0,.5) for _ in range(N)]
        eps=[rng.gauss(0,noise) for _ in range(N)]
        j=prng.randrange(N);a=prng.choice((-1,1))
        for e in PAIRS:sums[e]*=.995;counts[e]*=.995
        if method=="paired":
            if t%2==0:
                for k in range(N):
                    if k!=j:
                        # Difference of two simulator evaluations sharing x,z.
                        delta=a*int((j,k) in edges)+eps[k]-rng.gauss(0,noise)
                        sums[j,k]+=a*delta;counts[j,k]+=1
        else:
            x[j]+=a
            for k in range(N):
                if k!=j:
                    y=z+eps[k]+sum(x[i] for i in range(N) if (i,k) in edges)
                    sums[j,k]+=a*y;counts[j,k]+=1
        if t in (budget-1,2*budget-1):
            ranked=sorted(PAIRS,key=lambda e:sums[e]/(counts[e]+2),reverse=True)
            scores.append(len(set(ranked[:12])&edges)/12)
    return scores
def evaluate():
    rows=[]
    for b in (120,480,1920):
        for noise in (.2,1.):
            v={m:[run(s,m,b,noise) for s in range(8000,8060)] for m in ("single","paired")}
            rows.append({"budget_per_phase":b,"noise":noise,"precision":{m:[statistics.mean(x[i] for x in a) for i in (0,1)] for m,a in v.items()}})
    return {"rows":rows,"limitations":["Paired simulator access is privileged; not available in arbitrary real environments","Analytical difference represents two evaluations, not actual physics rollouts","Paired method consumes two queries per update","Known edge count used for ranking","Conventional variance reduction, not novelty"]}
if __name__=="__main__":print(json.dumps(evaluate(),indent=2))
