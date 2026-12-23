import json,random,statistics,sys,platform,time,tracemalloc,hashlib,os
from dataclasses import asdict
from pathlib import Path
from functools import lru_cache
import numpy as np
from planner import *

def check_freeze():
    for line in Path('FREEZE.sha256').read_text().splitlines():
        digest,name=line.split()
        if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=digest: raise RuntimeError('Frozen input changed: '+name)

def timed(m,seed,reps):
    r=random.Random(seed)
    records={p:[] for p in METHODS}
    for rep in range(reps):
        order=list(METHODS); r.shuffle(order)
        for p in order: records[p].append(solve(m,p))
    d={}
    for p,raw in records.items():
        assert max(x['success'] for x in raw)-min(x['success'] for x in raw)<1e-10
        d[p]=dict(raw[0],seconds=statistics.median(x['seconds'] for x in raw),timings=[x['seconds'] for x in raw])
        assert d[p]['success']<=records['exact'][0]['success']+1e-9
    return d

def boot(data,kind,seed):
    a=np.asarray(data,float); rng=np.random.default_rng(seed)
    samples=a[rng.integers(0,len(a),size=(10000,len(a)))]
    stats=samples.mean(axis=1) if kind=='mean' else np.median(samples,axis=1)
    return [float(x) for x in np.quantile(stats,[.025,.975])]

def summarise(groups,seed):
    # Each row in groups is a cluster of matched scenarios.
    scores={p:[statistics.mean(row['results'][p]['success'] for row in cluster) for cluster in groups] for p in METHODS}
    by={}
    for p in METHODS:
        diff=[100*(x-y) for x,y in zip(scores[p],scores['exact'])]
        ratio=[sum(row['results'][p]['seconds'] for row in cluster)/sum(row['results']['exact']['seconds'] for row in cluster) for cluster in groups]
        by[p]=dict(success_percent=100*statistics.mean(scores[p]),difference_vs_exact_pp=statistics.mean(diff),
                   difference_ci95_pp=boot(diff,'mean',seed),
                   median_time_ratio=statistics.median(ratio),median_time_ratio_ci95=boot(ratio,'median',seed+1),
                   below_exact_gt_1pp=sum(x< -1-1e-9 for x in diff),
                   worst_gap_pp=min(diff),mean_states=statistics.mean(row['results'][p]['states'] for cluster in groups for row in cluster),
                   mean_seconds=statistics.mean(row['results'][p]['seconds'] for cluster in groups for row in cluster))
    return by

def mismatch(m,method):
    # Actual joint experiment has a known true independent model and a
    # different agent hazard model. Evaluate feedback policy under true
    # transitions; observables identify the corresponding believed branch.
    wrong=Map(**dict(asdict(m),hazard=.04))
    real=Model(m); belief=Model(wrong)
    @lru_cache(None)
    def plan(p,b,t):
        if p==m.goal:return 1.,None
        if t<belief.d[p] or t==0:return 0.,None
        opts=belief.actions(p) if method=='exact' else [belief.choice(method,p,b,t)]
        best=-1.; act=None
        for a in opts:
            value=sum(w*plan(q,post,t-1)[0] for w,q,post in belief.transitions(p,b,a))
            if value>best+1e-12: best,act=value,a
        return best,act
    @lru_cache(None)
    def evaluate(p,b,c,t):
        if p==m.goal:return 1.
        if not t or t<real.d[p]:return 0.
        _,a=plan(p,c,t)
        tr=real.transitions(p,b,a); assumed=belief.transitions(p,c,a)
        # Hazards and noise strictly positive: all stochastic branches
        # remain positive; move success then failure, probe positive then
        # negative, same ordering and observed positions in both models.
        assert len(tr)==len(assumed)
        total=0.
        for (w,q,post),(_,qa,ca) in zip(tr,assumed):
            assert q==qa
            total+=w*evaluate(q,post,ca,t-1)
        return total
    return evaluate(m.start,m.priors,m.priors,m.budget)

def main():
    check_freeze()
    n=json.loads(Path('development.json').read_text())['summary']['planned_n']
    primary=[]
    for i in range(n):
        seed=1511000+i
        cluster=[]
        for idx,h in enumerate((0.,.12)):
            m=generate(seed,hazard=h)
            d=timed(m,seed+idx*987654,5)
            if i<32:
                for p in METHODS:
                    tracemalloc.start()
                    solve(m,p)
                    _,peak=tracemalloc.get_traced_memory(); tracemalloc.stop()
                    d[p]['tracemalloc_peak_bytes']=peak
            cluster.append(dict(seed=seed,map=asdict(m),results=d))
        primary.append(cluster)
        if (i+1)%32==0:print('Primary clusters',i+1,'/',n,flush=True)
    summary=summarise(primary,151777)
    static=summary['static_recovery']
    gates=dict(success_noninferiority=static['difference_ci95_pp'][0]>-1,
               planning_cost_ratio=static['median_time_ratio_ci95'][1]<.5)
    memory={p:statistics.median(row['results'][p]['tracemalloc_peak_bytes'] for c in primary[:32] for row in c) for p in METHODS}
    hazard_summary={str(h):summarise([[c[idx]] for c in primary],151777+idx*10) for idx,h in enumerate((0.,.12))}
    Path('primary_raw.json').write_text(json.dumps(primary,indent=2))
    stress={}; stressraw={}
    for name,base,count,kw in [
      ('noisy_probe',1512000,64,{'noise':.15}),('three_blockers',1513000,64,{'blockers':3}),
      ('zero_slack',1514000,64,{'slack':0}),('slack_5',1515000,64,{'slack':5}),
      ('larger_4x4',1516000,32,{'size':4,'blockers':3,'slack':2})]:
        groups=[]
        for i in range(count):
            m=generate(base+i,hazard=.12,**kw)
            groups.append([dict(seed=base+i,map=asdict(m),results=timed(m,base+i,1))])
        stress[name]=summarise(groups,base); stressraw[name]=groups
        print('Stress complete:',name,flush=True)
    mm=[]
    for i in range(64):
        m=generate(1517000+i,hazard=.12,noise=.15)
        mm.append(dict(seed=1517000+i,map=asdict(m),truth={p:solve(m,p)['success'] for p in METHODS},
                       misspecified={p:mismatch(m,p) for p in METHODS}))
    mm_summary={p:dict(known_percent=100*statistics.mean(x['truth'][p] for x in mm),
                       wrong_percent=100*statistics.mean(x['misspecified'][p] for x in mm),
                       wrong_minus_known_ci95_pp=boot([100*(x['misspecified'][p]-x['truth'][p]) for x in mm],'mean',151701))
                for p in METHODS}
    Path('stress_raw.json').write_text(json.dumps(stressraw,indent=2))
    Path('mismatch_raw.json').write_text(json.dumps(mm,indent=2))
    worst=sorted([(100*(statistics.mean(row['results']['static_recovery']['success']-row['results']['exact']['success'] for row in c)),c[0]['seed']) for c in primary])[:10]
    result=dict(status='completed_local_frozen_protocol_not_external_preregistration',new_physics_executions=0,
        primary_independent_seed_clusters=n,primary_matched_scenarios=2*n,stress_independent_seed_clusters=sum(len(x) for x in stressraw.values()),
        mismatch_independent_seed_clusters=len(mm),primary=summary,by_hazard=hazard_summary,primary_gates=gates,
        both_primary_gates_pass=all(gates.values()),median_peak_python_allocation_bytes=memory,
        stress=stress,model_mismatch=mm_summary,worst_primary_cases=worst,
        python=sys.version,platform=platform.platform(),numpy=np.__version__,cpu=next((x.strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'unknown'))
    Path('RESULTS.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({k:result[k] for k in ('primary','primary_gates','both_primary_gates_pass','median_peak_python_allocation_bytes','worst_primary_cases')},indent=2))
if __name__=='__main__':main()
