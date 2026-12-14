"""Experiment 038: regime-aware uncertainty for selective diagnostic acquisition."""
import argparse,json,math
from pathlib import Path
import numpy as np
from learned_dependency import N,D,SIGMA,TOL,EPOCHS,PROBES,BASIS,Rig,learn,calibrate,design,psd,update,posterior_cov
from selective_probes import episodes,robust_command,score,uncertainty,stats
VAL=[38011,38012,38013]
TEST=[38101,38102,38103,38104,38105,38106]
VF=["quiet","shared","abrupt"]
TF=["quiet","shared","abrupt","novel","localized"]
GRID=[.006,.012,.022,.035]
TUNED=["fixed-task","scale-task","mixture-task","mixture-global","periodic"]
MODES=["fresh","residual","always",*TUNED]
TRANS=np.array([[.95,.045,.005],[.15,.80,.05],[.04,.26,.70]])
def mix(means,covs,w):
    m=np.sum(w[:,None]*means,axis=0)
    P=sum(a*(C+np.outer(x-m,x-m)) for a,x,C in zip(w,means,covs))
    return m,psd(P)
class Filter:
    def __init__(self,Q,kind):
        self.Q=Q;self.kind=kind;self.scale=1.;self.w=np.array([.25,.50,.25]);self.means=None
    def reset(self,mean):
        self.means=np.array([mean.copy() for _ in range(3 if self.kind=="mixture" else 1)])
        self.covs=np.array([np.eye(D)*4*SIGMA**2 for _ in self.means])
    def estimate(self):
        return mix(self.means,self.covs,self.w) if self.kind=="mixture" else (self.means[0],self.covs[0])
    def predict(self):
        if self.kind=="mixture":
            old=self.w.copy();w=old@TRANS
            pairs=[mix(self.means,self.covs,old*TRANS[:,j]/w[j]) for j in range(3)]
            self.means=np.array([m for m,P in pairs])
            self.covs=np.array([psd(P+s*self.Q+np.eye(D)*1e-8) for (_,P),s in zip(pairs,[.015,.20,1.])])
            self.w=w
        else:self.covs[0]=psd(self.covs[0]+self.Q*(self.scale if self.kind=="scale" else 1.))
    def observe(self,u,y):
        H=design(u);m,P=self.estimate();S=H@P@H.T+SIGMA**2*np.eye(N);e=y-H@m
        nis=float(e@np.linalg.solve(S,e))
        logs=[];new=[]
        for a,C in zip(self.means,self.covs):
            R=H@C@H.T+SIGMA**2*np.eye(N);r=y-H@a
            logs.append(-.5*(np.linalg.slogdet(R)[1]+r@np.linalg.solve(R,r)))
            x,Q,_=update(a,C,u,y);new.append((x,Q))
        if self.kind=="mixture":
            lw=np.log(np.maximum(self.w,1e-300))+np.array(logs);w=np.exp(lw-max(lw));self.w=w/sum(w)
        if self.kind=="scale":
            self.scale=float(np.clip(self.scale*np.exp(.35*(np.clip(nis/N,.05,8)-1)),.015,4.))
        self.means=np.array([m for m,P in new]);self.covs=np.array([psd(P+np.eye(D)*(.00015 if nis>18.47 else 0)) for m,P in new])
def run_one(seed,family,mode,Q,param):
    kind="mixture" if mode.startswith("mixture") else "scale" if mode=="scale-task" else "fixed"
    filt=Filter(Q,kind);rig=Rig();rows=[]
    try:
        for t,(A,ids,target,noise) in enumerate(episodes(seed,family)):
            rig.set_world(A);i=cal=diag=attempts=0
            def pulse(u):
                nonlocal i
                y=rig.pulse(u,noise[i]);i+=1;return y
            def refresh():
                nonlocal cal
                filt.reset(calibrate(pulse));cal+=len(BASIS)
            if t==0 or mode=="fresh":refresh()
            else:filt.predict()
            mean,P=filt.estimate();u=robust_command(mean,P,ids,target)
            global_gate=mode=="mixture-global"
            before=score(mean,P,u,ids,target,global_gate)
            want=mode=="always" or (mode=="periodic" and t%int(param)==0) or (mode in ("fixed-task","scale-task","mixture-task","mixture-global") and before>param)
            if t and want:
                def probe_score(v):
                    C=posterior_cov(P,design(v))
                    return float(np.trace(C)) if global_gate else float(np.sum(uncertainty(C,u,ids)))
                v=min(PROBES,key=probe_score);filt.observe(v,pulse(v));diag+=1
                mean,P=filt.estimate();u=robust_command(mean,P,ids,target)
            after=score(mean,P,u,ids,target)
            y=pulse(u);attempts+=1;first=float(max(abs(rig.last_true[ids]-target)));err=first
            sensed=float(max(abs(y[ids]-target)));filt.observe(u,y)
            if sensed>TOL-.002:
                refresh();mean,P=filt.estimate();u=robust_command(mean,P,ids,target)
                y=pulse(u);attempts+=1;err=float(max(abs(rig.last_true[ids]-target)));filt.observe(u,y)
            rows.append(dict(seed=seed,family=family,mode=mode,epoch=t,param=param,success=err<=TOL,first_success=first<=TOL,first_error=first,error=err,
                calibration_pulses=cal,diagnostic_pulses=diag,attempts=attempts,eligible=t>0,skipped=t>0 and diag==0,
                skipped_failure=t>0 and diag==0 and first>TOL,gate_score=before,task_score=after,mode_weights=filt.w.tolist() if kind=="mixture" else None,process_scale=filt.scale if kind=="scale" else None))
        assert rig.pulses==sum(r["calibration_pulses"]+r["diagnostic_pulses"]+r["attempts"] for r in rows)
        return rows
    finally:rig.close()
def evaluate(seeds,families,mode,Q,param):
    return [r for seed in seeds for family in families for r in run_one(seed,family,mode,Q,param)]
def run():
    _,_,Q,training=learn();validation={};chosen={}
    for mode in TUNED:
        candidates=[dict(param=t,**stats(evaluate(VAL,VF,mode,Q,t))) for t in ([1,2,3,4,6] if mode=="periodic" else GRID)]
        eligible=[x for x in candidates if x["first_success"]/x["tasks"]>=.97]
        best=min(eligible,key=lambda x:(x["total_pulses"],-x["first_success"],x["param"])) if eligible else min(candidates,key=lambda x:(-x["first_success"],x["total_pulses"],x["param"]))
        validation[mode]=candidates;chosen[mode]=dict(param=best["param"],validation_met_target=bool(eligible))
    rows=[]
    for mode in MODES:rows.extend(evaluate(TEST,TF,mode,Q,chosen.get(mode,{}).get("param",.006)))
    summary={m+"/"+f:stats([r for r in rows if r["mode"]==m and (f=="all" or r["family"]==f)]) for m in MODES for f in ["all",*TF]}
    assert len(rows)==len(MODES)*len(TEST)*len(TF)*EPOCHS
    return dict(training=training,validation=validation,chosen=chosen,validation_total_pulses=sum(x["total_pulses"] for a in validation.values() for x in a),validation_seeds=VAL,test_seeds=TEST,summary=summary,rows=rows)
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--output",default="regime-probes.json");args=a.parse_args()
    r=run();Path(args.output).write_text(json.dumps(r,indent=2))
    print("REGIME_RESULTS "+json.dumps({k:v for k,v in r.items() if k!="rows"}),flush=True)
    for row in r["rows"]:print("REGIME_TRIAL "+json.dumps(row),flush=True)
