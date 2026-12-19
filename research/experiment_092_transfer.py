"""Pilot: cross-task transfer with shared latent dependencies.
Not a novelty claim. Probe and repair both cost one unit.
"""
import random, json, statistics, math
METHODS=("repair_only","random_probe","uncertainty","transfer")
def run(seed,budget,method,hazard):
    rng=random.Random(seed);prng=random.Random(seed+99999)
    n=24;groups=6
    latent=[rng.randrange(2) for _ in range(groups)]
    q=[.5]*groups
    success=probes=0
    for t in range(150):
        for g in range(groups):
            if rng.random()<hazard:latent[g]^=1
            q[g]=hazard+(1-2*hazard)*q[g]
        candidates=rng.sample(range(n),8)
        noise=[rng.random() for _ in range(groups)]
        # Each group contains two variables of each polarity.
        def prob(i):return q[i//4] if i%2 else 1-q[i//4]
        def critical(i):return latent[i//4]==i%2
        def utility(k):
            order=sorted(candidates,key=prob,reverse=True)
            omitted=order[k:]
            # Exact probability under independent group beliefs.
            u=1.
            for g in range(groups):
                vals={i%2 for i in omitted if i//4==g}
                if len(vals)==2:return 0.
                if vals:u*=1-q[g] if 1 in vals else q[g]
            return u
        k=budget;g=None
        if method=="random_probe":g=prng.randrange(groups)
        elif method=="uncertainty":g=max(range(groups),key=lambda j:q[j]*(1-q[j]))
        elif method=="transfer":
            best=utility(k)
            for j in range(groups):
                old=q[j];expected=0
                for y in (0,1):
                    p=.1+.8*old if y else .9-.8*old
                    q[j]=old*(.9 if y else .1)/p
                    expected+=p*utility(k-1)
                q[j]=old
                # Heuristic future value: reduction in group uncertainty.
                gain=old*(1-old)*.15
                if expected+gain>best+1e-12:best=expected+gain;g=j
        if g is not None:
            y=int(noise[g]<(.9 if latent[g] else .1))
            p=.1+.8*q[g] if y else .9-.8*q[g]
            q[g]=q[g]*(.9 if y else .1)/p
            k-=1;probes+=1
        chosen=sorted(candidates,key=prob,reverse=True)[:k]
        success+=all(i in chosen for i in candidates if critical(i))
        # Repairs do not reveal causal labels; task feedback is not used.
    return success/150,probes/150
def evaluate():
    rows=[]
    for h in (.01,.05,.15):
        for b in (3,5,7):
            vals={m:[run(s,b,m,h) for s in range(4000,4200)] for m in METHODS}
            rows.append({"hazard":h,"budget":b,"success":{m:statistics.mean(x[0] for x in v) for m,v in vals.items()},"probe_rate":{m:statistics.mean(x[1] for x in v) for m,v in vals.items()}})
    return {"rows":rows,"limitations":["Known group structure and hazard","Heuristic future bonus not derived from optimal control","Repair-only ignores task feedback","Greedy repair selection is not necessarily optimal for correlated variables","Synthetic task, exploratory seeds"]}
if __name__=="__main__":print(json.dumps(evaluate(),indent=2))
