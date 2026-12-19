"""Exploratory structure recovery, with hidden signed groups.
No ground-truth group IDs are provided to the learner.
"""
import random,statistics,json,itertools,math

def trial(seed,samples,noise,hazard):
    rng=random.Random(seed)
    n=24
    labels=[i//4 for i in range(n)];rng.shuffle(labels)
    signs=[rng.randrange(2) for _ in range(n)]
    state=[rng.randrange(2) for _ in range(6)]
    counts=[[0]*n for _ in range(n)]
    sums=[[0]*n for _ in range(n)]
    for t in range(samples):
        for g in range(6):
            if rng.random()<hazard:state[g]^=1
        # Two simultaneous noisy observations; no group identity exposed.
        i,j=rng.sample(range(n),2)
        a=state[labels[i]]^signs[i]^int(rng.random()<noise)
        b=state[labels[j]]^signs[j]^int(rng.random()<noise)
        i,j=sorted((i,j))
        counts[i][j]+=1;sums[i][j]+=1 if a==b else -1
    pairs=list(itertools.combinations(range(n),2))
    # Rank by absolute agreement, with shrinkage for sparse pairs.
    ranked=sorted(pairs,key=lambda ij:abs(sums[ij[0]][ij[1]])/(counts[ij[0]][ij[1]]+4),reverse=True)
    truth={(i,j) for i,j in pairs if labels[i]==labels[j]}
    selected=set(ranked[:36])
    precision=len(selected&truth)/36
    correct_sign=sum((sums[i][j]>0)==(signs[i]==signs[j]) for i,j in selected&truth)
    return precision,correct_sign/max(1,len(selected&truth))
def evaluate():
    rows=[]
    for samples in (500,2000,8000):
        for noise in (.05,.2):
            for hazard in (.01,.15):
                v=[trial(s,samples,noise,hazard) for s in range(6000,6060)]
                rows.append({"samples":samples,"noise":noise,"hazard":hazard,"precision_at_36":statistics.mean(x[0] for x in v),"sign_accuracy":statistics.mean(x[1] for x in v),"random_precision":36/276})
    return {"rows":rows,"limitations":["Paired observations are passive, not interventions","Correlation cannot establish causal direction","Known number of true edges used for evaluation ranking cutoff","Hidden groups fixed across episode","No downstream planner integration","Conventional agreement estimator"]}
if __name__=="__main__":print(json.dumps(evaluate(),indent=2))
