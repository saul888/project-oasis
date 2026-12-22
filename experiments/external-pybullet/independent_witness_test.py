"""075 preregistered synthetic finite-grid study and exact oracle checks."""
from collections import defaultdict
from fractions import Fraction
from itertools import combinations
import json
import random
from independent_witness import audit, minimum_probes, miss_probability

N=1024
# Fixed public 8x8 release-critical region in a 32x32 height image.
REGION=tuple(y*32+x for y in range(12,20) for x in range(12,20))
OUTSIDE=tuple(i for i in range(N) if i not in REGION)
ALPHA=Fraction(1,20)
DMIN=4
MODES=("task-bound", "uniform-bound", "uniform-same-budget", "full")
FAMILIES=("clean","four-critical","eight-critical","one-critical",
          "four-outside","common-mode","reference-loss","reference-noise")
SEEDS=range(75051,75551)


def exact_tests():
    cases=0
    for n in range(1,10):
        for d in range(n+1):
            for k in range(n+1):
                sets=list(combinations(range(n),k))
                misses=sum(not any(i<d for i in ss) for ss in sets)
                assert miss_probability(n,d,k)==Fraction(misses,len(sets))
                cases+=1
        for d in range(1,n+1):
            k=minimum_probes(n,d,ALPHA)
            assert miss_probability(n,d,k)<=ALPHA
            assert k==0 or miss_probability(n,d,k-1)>ALPHA
    return cases


def trial(seed, family, mode):
    rng=random.Random(seed)
    claimed=[20]*N
    truth=claimed.copy()
    d={"four-critical":4,"eight-critical":8,"one-critical":1,"four-outside":4,"common-mode":4}.get(family,0)
    changed=rng.sample(OUTSIDE if family=="four-outside" else REGION,d)
    for i in changed:truth[i]=35
    # Independent reference premise intentionally broken by common-mode.
    observed=claimed.copy() if family=="common-mode" else truth.copy()
    if family=="reference-noise":
        observed[rng.choice(REGION)]=22
    def reference(i):return None if family=="reference-loss" else observed[i]
    k_local=minimum_probes(len(REGION),DMIN,ALPHA)
    k_global=minimum_probes(N,DMIN,ALPHA)
    region,k={"task-bound":(REGION,k_local),"uniform-bound":(tuple(range(N)),k_global),
              "uniform-same-budget":(tuple(range(N)),k_local),"full":(tuple(range(N)),N)}[mode]
    # Same permutation for uniform modes; deterministic independent of scene RNG.
    r=audit(claimed,reference,region,k,random.Random(seed+171717),tolerance=1)
    actual_d=sum(abs(observed[i]-claimed[i])>1 for i in region)
    for event in r["observations"]:
        assert event["expected"] == claimed[event["index"]]
        assert event["actual"] == reference(event["index"])
    assert len({x["index"] for x in r["observations"]})==r["probes"]
    assert all(x["index"] in region for x in r["observations"])
    if r["ok"]:assert r["probes"]==k and not any(x["disagree"] for x in r["observations"])
    else:assert r["observations"][-1]["disagree"] and not any(x["disagree"] for x in r["observations"][:-1])
    return dict(seed=seed,family=family,mode=mode,accepted=r["ok"],probes=r["probes"],
                actual_critical_mismatches=sum(claimed[i]!=truth[i] for i in REGION),
                reference_mismatches=actual_d,first_mismatch=None if r["ok"] else r["observations"][-1]["index"])


def run():
    oracle=exact_tests()
    rows=[trial(s,f,m) for s in SEEDS for f in FAMILIES for m in MODES]
    groups=defaultdict(list)
    for r in rows:groups[r["family"],r["mode"]].append(r)
    summary=[]
    for (f,m),rr in groups.items():
        summary.append(dict(family=f,mode=m,trials=len(rr),rejections=sum(not r["accepted"] for r in rr),
                    mean_probes=sum(r["probes"] for r in rr)/len(rr)))
    local=minimum_probes(len(REGION),DMIN,ALPHA)
    full=minimum_probes(N,DMIN,ALPHA)
    return dict(scope="synthetic fixed finite-grid; not physical simulation",trials=len(rows),
                exact_oracle_cases=oracle,critical_cells=len(REGION),total_cells=N,
                min_disagreements=DMIN,alpha=float(ALPHA),task_budget=local,uniform_budget=full,
                exact_task_miss=float(miss_probability(len(REGION),DMIN,local)),
                exact_uniform_miss=float(miss_probability(N,DMIN,full)),
                summary=summary,rows=rows)

if __name__=="__main__":print(json.dumps(run(),separators=(",",":")))
