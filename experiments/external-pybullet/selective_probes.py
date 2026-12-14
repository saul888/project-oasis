"""Experiment 037: uncertainty-minimizing task-equivalent controls and selective probes."""
import argparse,json,math
from pathlib import Path
import numpy as np
from learned_dependency import (N,D,SIGMA,TOL,EPOCHS,PROBES,BASIS,Rig,worlds,structure,
                                learn,calibrate,command,design,psd,update,posterior_cov)
VAL=[37011,37012,37013]
TEST=[37101,37102,37103,37104,37105,37106]
VF=["shared","quiet","abrupt"]
TF=["shared","quiet","abrupt","novel","localized"]
GRID=[.006,.009,.012,.016,.022,.030,.045]
TUNED=["global-gate","task-gate","robust-global-gate","robust-task-gate"]
MODES=["fresh","residual","global-always","robust-always",*TUNED]
def episodes(seed,family):
    if family not in ("quiet","localized"):
        return worlds(seed,family,EPOCHS)
    r=np.random.default_rng(seed);base,F=structure();z=r.normal(0,.05,3);extra=np.zeros_like(base);out=[]
    for t in range(EPOCHS):
        if t:z=np.clip(.99*z+r.normal(0,.004,3),-.25,.25)
        if family=="localized" and t in (5,11):
            row=(t//5-1)%N
            extra[row,:N]+=r.normal(0,.18,N)
        A=base+np.einsum("k,kij->ij",z,F)+extra
        ids=[int(r.integers(N))] if t%3==0 else sorted(r.choice(N,2,replace=False).tolist())
        target=r.uniform(.045,.105,len(ids))*r.choice([-1,1],len(ids))
        out.append((A,ids,target,r.normal(0,SIGMA,(12,N))))
    return out
def uncertainty(P,u,ids):
    H=design(u)[ids]
    return np.maximum(0,np.diag(H@P@H.T))
def score(mean,P,u,ids,target,global_gate=False):
    err=(mean.reshape(N,N+1)[ids]@np.r_[u,1.])-target
    q=np.sqrt(np.maximum(0,uncertainty(P,u,ids)+err**2))
    if global_gate:
        q=np.r_[q,np.sqrt(uncertainty(P,u,list(range(N))))]
    return float(max(q))
def robust_command(mean,P,ids,target):
    # Preserve nominal output along null-space directions, when feasible.
    # Minimize sum of output variances plus a small input penalty within the task null space.
    M=mean.reshape(N,N+1);A=M[ids,:N];u=command(mean,ids,target)
    _,sv,V=np.linalg.svd(A,full_matrices=True)
    rank=int(np.sum(sv>1e-9));Z=V[rank:].T
    if not Z.shape[1]:return u
    G=sum(P[j*(N+1):(j+1)*(N+1),j*(N+1):(j+1)*(N+1)] for j in ids)
    W=G[:N,:N]+1e-6*np.eye(N);g=G[:N,N]
    shift=-Z@np.linalg.solve(Z.T@W@Z,Z.T@(W@u+g))
    upper=1.
    for a,b in zip(u,shift):
        if b>1e-12:upper=min(upper,(1-a)/b)
        elif b< -1e-12:upper=min(upper,(-1-a)/b)
    alt=np.clip(u+max(0.,upper)*shift,-1,1)
    assert np.max(np.abs(A@(alt-u)))<1e-7
    # Include nominal bias; never prefer higher modeled task squared error.
    def loss(v):
        e=M[ids]@np.r_[v,1.]-target
        return float(np.sum(uncertainty(P,v,ids)+e**2))
    return alt if loss(alt)<loss(u) else u
def run_one(seed,family,mode,prior,threshold):
    mean,P,Q=[v.copy() for v in prior];rig=Rig();rows=[]
    robust=mode.startswith("robust");global_gate=mode in ("global-gate","robust-global-gate")
    try:
        for t,(A,ids,target,noise) in enumerate(episodes(seed,family)):
            rig.set_world(A);P=psd(P+Q);i=cal=diag=attempts=0
            def pulse(u):
                nonlocal i
                y=rig.pulse(u,noise[i]);i+=1;return y
            def refresh():
                nonlocal mean,P,cal
                mean=calibrate(pulse);P=np.eye(D)*4*SIGMA**2;cal+=len(BASIS)
            def assimilate(u,y):
                nonlocal mean,P
                mean,P,v=update(mean,P,u,y)
                if v>18.47:P=psd(P+np.eye(D)*.00015)
            def action():
                return robust_command(mean,P,ids,target) if robust else command(mean,ids,target)
            if t==0 or mode=="fresh":refresh()
            u=action();before=score(mean,P,u,ids,target,global_gate)
            want=mode in ("global-always","robust-always") or (mode.endswith("-gate") and before>threshold)
            if t and want:
                def probe_score(v):
                    post=posterior_cov(P,design(v))
                    return float(np.trace(post)) if mode in ("global-always","global-gate","robust-global-gate") else float(np.sum(uncertainty(post,u,ids)))
                v=min(PROBES,key=probe_score);y=pulse(v);diag+=1;assimilate(v,y);u=action()
            after=score(mean,P,u,ids,target)
            y=pulse(u);attempts+=1;first_err=float(max(abs(rig.last_true[ids]-target)))
            sensed=float(max(abs(y[ids]-target)));assimilate(u,y)
            err=first_err
            if sensed>TOL-.002:
                refresh();u=action();y=pulse(u);attempts+=1;err=float(max(abs(rig.last_true[ids]-target)));assimilate(u,y)
            rows.append(dict(seed=seed,family=family,epoch=t,mode=mode,threshold=threshold,
                success=err<=TOL,first_success=first_err<=TOL,first_error=first_err,error=err,
                calibration_pulses=cal,diagnostic_pulses=diag,attempts=attempts,
                eligible=t>0,skipped=t>0 and diag==0,gate_score=before,task_score=after,
                skipped_failure=t>0 and diag==0 and first_err>TOL))
        assert rig.pulses==sum(r["calibration_pulses"]+r["diagnostic_pulses"]+r["attempts"] for r in rows)
        return rows
    finally:rig.close()
def stats(rows):
    keys=["success","first_success","calibration_pulses","diagnostic_pulses","attempts","eligible","skipped","skipped_failure"]
    s={k:sum(r[k] for r in rows) for k in keys}
    s.update(tasks=len(rows),total_pulses=s["calibration_pulses"]+s["diagnostic_pulses"]+s["attempts"],
             mean_first_error=float(np.mean([r["first_error"] for r in rows])))
    return s
def evaluate(seeds,families,mode,prior,threshold):
    return [r for seed in seeds for f in families for r in run_one(seed,f,mode,prior,threshold)]
def run():
    mean,P,Q,training=learn();prior=(mean,P,Q);validation={};chosen={}
    for mode in TUNED:
        candidates=[dict(threshold=t,**stats(evaluate(VAL,VF,mode,prior,t))) for t in GRID]
        eligible=[x for x in candidates if x["first_success"]/x["tasks"]>=.97]
        best=min(eligible,key=lambda x:(x["total_pulses"],-x["first_success"],x["threshold"])) if eligible else min(candidates,key=lambda x:(-x["first_success"],x["total_pulses"],x["threshold"]))
        validation[mode]=candidates;chosen[mode]=dict(threshold=best["threshold"],validation_met_target=bool(eligible))
    rows=[]
    for mode in MODES:rows.extend(evaluate(TEST,TF,mode,prior,chosen.get(mode,{}).get("threshold",.006)))
    summary={m+"/"+f:stats([r for r in rows if r["mode"]==m and (f=="all" or r["family"]==f)]) for m in MODES for f in ["all",*TF]}
    assert len(rows)==len(MODES)*len(TEST)*len(TF)*EPOCHS
    return dict(training=training,validation=validation,chosen=chosen,validation_total_pulses=sum(x["total_pulses"] for a in validation.values() for x in a),validation_seeds=VAL,test_seeds=TEST,summary=summary,rows=rows)
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--output",default="selective-probes.json");args=a.parse_args()
    r=run();Path(args.output).write_text(json.dumps(r,indent=2))
    print("SELECTIVE_PROBE_RESULTS "+json.dumps({k:v for k,v in r.items() if k!="rows"}),flush=True)
    for row in r["rows"]:print("SELECTIVE_PROBE_TRIAL "+json.dumps(row),flush=True)
