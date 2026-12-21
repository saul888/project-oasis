"""Experiment 136: independent episodes, frozen side-pooled model.
Read PROTOCOL_136.md before running. CPU only; 7680 physics executions.
"""
import os
import sys
import json
import lzma
import random
from pathlib import Path
from dataclasses import replace
from concurrent.futures import ProcessPoolExecutor
import numpy as np

ROOT = Path.cwd()
OUT = Path(os.environ["OUT"])
P129 = ROOT/"research/extensions/2026-12-21/oasis-strategy-129-TF6MX0"
FINAL = ROOT/"research/extensions/2026-12-22/oasis-final-batch-VDQ3GG"
os.environ["CAL"] = str(ROOT/"research/extensions/2026-12-21/oasis-selective-learning-USW5m0")
sys.path.insert(0,str(P129))
import strategy_generation as old

START, PRIMARY, CONTROL, N = 140000,32,8,64
TOTAL = PRIMARY+CONTROL
ACTIONS = ("read","hidden","reverse_read")
POLICIES = ("side_pooled","side_specific","always_hidden","always_read",
            "always_reverse","original","pooled_static")

def save(name,obj):
    (OUT/name).write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n")

def make_plan():
    plan=[]
    for episode in range(TOTAL):
        for t in range(N):
            seed=START+episode*N+t
            if episode>=PRIMARY:
                condition="normal"
                agreement=.70
            else:
                high=((t//16)%2)==(episode%2)
                condition="unseen_high" if high else "unseen_low"
                agreement=.85 if high else .15
            rng=random.Random(9141000+seed)
            side=rng.choice((-1,1))
            q=rng.random()
            shutter=rng.random()<q
            sign_rng=random.Random(9140000+seed)
            plan.append(dict(episode=episode,task=t,seed=seed,
                condition=condition,agreement=agreement,side=side,
                q=q,shutter=shutter,sign_draw=sign_rng.random()))
    assert len({x["seed"] for x in plan})==TOTAL*N
    return plan

def jobs(plan,movement):
    for scene,meta,arm,side in old.design121(blocks=TOTAL*N//8,start=START,experiment=122):
        x=plan[scene.seed-START]
        if arm!="read" or side!=x["side"]:
            continue
        pre=1 if meta["initial_gain"]>0 else -1
        post=pre if x["sign_draw"]<x["agreement"] else -pre
        scene=replace(scene,gear=post*abs(scene.gear))
        for mode in ("read",old.route(1,side),"reverse_read"):
            actual_arm="read" if mode=="reverse_read" else mode
            yield x["condition"],mode,movement,(scene,dict(meta),actual_arm,side)

def simulate(plan,movement):
    data=np.full((TOTAL,N,3,2),-1,dtype=np.int8)
    expected=TOTAL*N*3
    seen=set()
    with lzma.open(OUT/"fresh_runs.jsonl.xz","xt") as handle:
        with ProcessPoolExecutor(max_workers=3) as pool:
            for count,(condition,mode,row) in enumerate(
                pool.map(old.execute,jobs(plan,movement),chunksize=1),1):
                x=plan[row["scene"]["seed"]-START]
                assert x["side"]==row["side"] and x["condition"]==condition
                action=1 if mode in ("nominal","opposite") else ACTIONS.index(mode)
                if action==1:
                    assert mode==old.route(1,row["side"])
                key=(x["episode"],x["task"],action)
                assert key not in seen
                seen.add(key)
                data[key]=old.components(row)
                handle.write(json.dumps(dict(condition=condition,mode=mode,run=row),
                                        allow_nan=False)+"\n")
                if count%48==0 or count==expected:
                    print(f"Physics: {count}/{expected}",flush=True)
    assert len(seen)==expected and np.all(data>=0) and np.all(data.sum(axis=-1)<=1)
    return data

def choose(coeff,q):
    return int(np.argmax(coeff[:,0]+q*coeff[:,1]))

def evaluate(plan,data,model):
    pooled=model.mean(axis=1)
    static=model.mean(axis=0)
    output=[]
    for e in range(TOTAL):
        for policy in POLICIES:
            belief=np.array([.90,.05,.05])
            successes=probes=0
            for t in range(N):
                x=plan[e*N+t]
                side=0 if x["side"]==-1 else 1
                q=x["q"]
                shutter=x["shutter"]
                adaptive=policy in ("side_pooled","side_specific")
                if adaptive:
                    belief=.96*belief+.02*(1-belief)
                    conditional=pooled if policy=="side_pooled" else model[:,side]
                    coeff=np.sum(belief[:,None,None]*conditional,axis=0)
                    action=choose(coeff,q)
                elif policy=="pooled_static":
                    action=choose(static[side],q)
                elif policy=="original":
                    action=0 if q<4/7 else 1
                else:
                    action={"always_hidden":1,"always_read":0,"always_reverse":2}[policy]
                first,rescue=map(bool,data[e,t,action])
                successes+=int(first or (shutter and rescue))
                probes+=int(action!=1)
                if adaptive:
                    f,r=conditional[:,action,0],conditional[:,action,1]
                    likelihood=f if first else (1-f if not shutter else (r if rescue else 1-f-r))
                    belief*=likelihood
                    belief/=belief.sum()
                    assert np.all(np.isfinite(belief))
            output.append(dict(episode=e,group="primary" if e<PRIMARY else "control",
                start="high" if e<PRIMARY and e%2==0 else "low" if e<PRIMARY else "normal",
                policy=policy,success=successes/N,probe_rate=probes/N,
                utility=(successes-.01*probes)/N))
    return output

def analyze(rows):
    result={}
    for group,n,tcrit in (("primary",PRIMARY,2.039513446),("control",CONTROL,2.364624252)):
        entries=[x for x in rows if x["group"]==group]
        by={p:sorted((x for x in entries if x["policy"]==p),key=lambda x:x["episode"]) for p in POLICIES}
        assert all(len(v)==n for v in by.values())
        metrics={p:{k:100*float(np.mean([x[k] for x in v]))
                    for k in ("success","probe_rate","utility")} for p,v in by.items()}
        comparisons={}
        for p in ("always_hidden","side_specific","original","pooled_static"):
            d=100*np.array([a["success"]-b["success"] for a,b in zip(by["side_pooled"],by[p])])
            m=float(d.mean())
            sd=float(d.std(ddof=1))
            h=tcrit*sd/np.sqrt(n)
            rng=np.random.default_rng(2027136)
            if group=="primary":
                a=d[::2]; b=d[1::2]
                boot=(a[rng.integers(0,len(a),(10000,len(a)))].mean(axis=1)
                     +b[rng.integers(0,len(b),(10000,len(b)))].mean(axis=1))/2
            else:
                boot=d[rng.integers(0,n,(10000,n))].mean(axis=1)
            comparisons[p]=dict(diff_pp=m,paired_sd_pp=sd,
                                ci95_t_pp=[m-h,m+h],
                                ci95_bootstrap_pp=np.percentile(boot,[2.5,97.5]).tolist())
        result[group]=dict(episodes=n,metrics_percent=metrics,comparisons=comparisons)
    primary=result["primary"]["comparisons"]["always_hidden"]
    secondary=result["primary"]["comparisons"]["side_specific"]
    result["decision"]={
        "primary_positive":bool(primary["ci95_t_pp"][0]>0),
        "primary_lower_bound_exceeds_3pp":bool(primary["ci95_t_pp"][0]>3),
        "secondary_gate_passed":bool(primary["ci95_t_pp"][0]>0 and secondary["ci95_t_pp"][0]>0),
        "note":"Only primary positive result opens secondary superiority test; all other contrasts descriptive."
    }
    return result

def main():
    assert os.environ.get("OASIS_136_APPROVE_7680_RUNS")=="YES"
    frozen=json.loads((FINAL/"FROZEN_MODEL.json").read_text())
    assert frozen["states"]==["normal","intermediate","degraded"]
    assert frozen["actions"]==list(ACTIONS)
    assert frozen["hazard"]==.04 and frozen["initial_belief"]==[.90,.05,.05]
    model=np.array(frozen["model_F_R"])
    assert model.shape==(3,2,3,2)
    assert np.all(model>0) and np.all(model.sum(axis=-1)<1)
    assert not set(frozen["training_seeds"])&set(range(START,START+TOTAL*N))
    plan=make_plan()
    save("TASK_PLAN.json",plan)
    save("FROZEN_MODEL.json",frozen)
    save("MANIFEST.json",dict(status="planned_independent_simulator_validation",
         seed_start=START,primary_episodes=PRIMARY,control_episodes=CONTROL,
         scenes_per_episode=N,physics_executions=TOTAL*N*3,workers=3,
         primary="side_pooled minus always_hidden",policies=POLICIES,
         source_commit="125ab7453af5b7ef9926b1d8e8ae4963e4bcc701",
         model_commit="a2edd5b",shutter="hypothetical independent Bernoulli(q)",
         note="No optional stopping for efficacy. No physical robot data."))
    # Test sequential policy evaluation on deterministic synthetic outcomes.
    toy=np.zeros((TOTAL,N,3,2),dtype=np.int8)
    toy[:,:,1,0]=1
    rows=evaluate(plan,toy,model)
    assert all(x["success"]==1 for x in rows if x["policy"]=="always_hidden")
    assert all(x["success"]==0 for x in rows if x["policy"]=="always_read")
    assert analyze(rows)["primary"]["episodes"]==PRIMARY
    print("Synthetic checks passed",flush=True)
    movement=json.loads((P129/"frozen_model.json").read_text())
    data=simulate(plan,movement)
    rows=evaluate(plan,data,model)
    save("EPISODE_METRICS.json",rows)
    result=analyze(rows)
    result["status"]="completed_independent_simulator_validation"
    result["fresh_physics_executions"]=TOTAL*N*3
    result["unique_scenes"]=TOTAL*N
    save("EXPERIMENT_136_RESULTS.json",result)
    print(json.dumps(result,indent=2))
    print("EXPERIMENT 136 ANALYSIS COMPLETE",flush=True)

if __name__=="__main__":
    main()
