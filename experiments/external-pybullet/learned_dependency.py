"""Experiment 035: intervention-learned cross-actuator dependencies and task-aware probing.
All decisions use noisy encoder observations, not hidden wiring or change factors."""
import argparse,json,itertools,math,time
from pathlib import Path
import numpy as np
import pybullet as p

N=4; D=N*(N+1); DT=1/240; STEPS=72; FORCE=5.; SCALE=FORCE*DT**2*STEPS*(STEPS+1)/2
SIGMA=.0008; TOL=.012; EPOCHS=18; TRAIN_EPOCHS=12
TRAIN_SEEDS=[3501,3502,3503,3504,3505,3506]
TEST_SEEDS=[35101,35102,35103,35104,35105,35106]
MODES=["fresh","residual","periodic","global","task-diag","task-dense","task-budget","task-no-feedback"]
FAMILIES=["shared","abrupt","novel"]
PROBES=[np.zeros(N)]+[np.eye(N)[j]*s*.8 for j in range(N) for s in [1,-1]]+[np.array(s)*.5 for s in itertools.product([-1,1],repeat=N)]
BASIS=[np.zeros(N)]+[np.eye(N)[j]*.8 for j in range(N)]
def design(u):return np.kron(np.eye(N),np.r_[u,1.].reshape(1,-1))
def sym(a):return (a+a.T)/2
def psd(a,floor=1e-10):
    v,U=np.linalg.eigh(sym(a));return (U*np.maximum(v,floor))@U.T

class Rig:
    def __init__(self):
        self.client=p.connect(p.DIRECT);p.setTimeStep(DT);p.setGravity(0,0,0)
        self.bodies=[]
        for i in range(N):
            b=p.createMultiBody(baseMass=0,basePosition=[0,i*.5,.4],linkMasses=[1.],linkCollisionShapeIndices=[-1],linkVisualShapeIndices=[-1],linkPositions=[[0,0,0]],linkOrientations=[[0,0,0,1]],linkInertialFramePositions=[[0,0,0]],linkInertialFrameOrientations=[[0,0,0,1]],linkParentIndices=[0],linkJointTypes=[p.JOINT_PRISMATIC],linkJointAxis=[[1,0,0]])
            p.setJointMotorControl2(b,0,p.VELOCITY_CONTROL,force=0)
            p.changeDynamics(b,0,jointDamping=0,linearDamping=0,angularDamping=0);self.bodies.append(b)
        self.pulses=0;self.steps=0;self.last_true=None
    def set_world(self,A):self.A=A.copy()
    def pulse(self,u,noise):
        assert len(u)==N and max(abs(u))<=1+1e-8
        effort=self.A@np.r_[u,1.]
        for b in self.bodies:p.resetJointState(b,0,0,0)
        for _ in range(STEPS):
            for j,b in enumerate(self.bodies):p.setJointMotorControl2(b,0,p.TORQUE_CONTROL,force=float(FORCE*effort[j]))
            p.stepSimulation()
        self.pulses+=1;self.steps+=STEPS
        self.last_true=np.array([p.getJointState(b,0)[0] for b in self.bodies])
        return self.last_true+noise
    def close(self):p.disconnect(self.client)

def structure():
    # Hidden, sparse intervention-response matrix and three correlated drift directions.
    # Controller never receives these arrays.
    r=np.random.default_rng(35000);A=np.c_[np.eye(N),np.zeros(N)]
    for i,j in [(0,1),(1,2),(2,0),(3,1),(2,3)]:A[i,j]=r.uniform(.13,.25)*r.choice([-1,1])
    factors=np.zeros((3,N,N+1))
    for k,edges in enumerate([[(0,0),(0,1),(2,2),(2,3)],[(1,1),(1,2),(3,3),(3,1)],[(0,4),(1,4),(2,4),(3,4)]]):
        for i,j in edges:factors[k,i,j]=r.uniform(.6,1.2)*r.choice([-1,1])
    return A,factors

def worlds(seed,family,T):
    r=np.random.default_rng(seed);base,factors=structure()
    z=r.normal(0,.05,3);extra=np.zeros_like(base);out=[]
    for t in range(T):
        if t:z=np.clip(.96*z+r.normal(0,.045,3),-.25,.25)
        if family=="abrupt" and t in (6,12):z=np.clip(z+r.choice([-1,1],3)*.18,-.32,.32)
        if family=="novel" and t>=6:
            extra[0,3]=.21;extra[3,0]=-.24;extra[2,1]=.17
            extra[1,1]=-.16
        A=base+np.einsum("k,kij->ij",z,factors)+extra
        # Training only single-channel tasks; test includes new two-channel goals.
        ids=[int(r.integers(N))] if family=="train" or t%3==0 else sorted(r.choice(N,2,replace=False).tolist())
        target=r.uniform(.045,.105,len(ids))*r.choice([-1,1],len(ids))
        out.append((A,ids,target,r.normal(0,SIGMA,(12,N))))
    return out

def calibrate(pulse):
    ys=np.asarray([pulse(u) for u in BASIS])
    A=np.c_[((ys[1:]-ys[0])/.8).T,ys[0]]
    return A.ravel()

def learn():
    rig=Rig();snapshots=[];diffs=[];error=[];truth_edges=[]
    try:
        for seed in TRAIN_SEEDS:
            previous=None
            for A,_,_,noise in worlds(seed,"train",TRAIN_EPOCHS):
                rig.set_world(A);i=0
                def pulse(u):
                    nonlocal i
                    y=rig.pulse(u,noise[i]);i+=1;return y
                w=calibrate(pulse);snapshots.append(w)
                if previous is not None:diffs.append(w-previous)
                previous=w;error.append(float(np.max(np.abs(w.reshape(N,N+1)-SCALE*A))))
                truth_edges.append(abs(A[:,:N])>.06)
        X=np.asarray(snapshots);Q=np.cov(np.asarray(diffs),rowvar=False)
        # No subtraction of calibration noise; apply a fixed eigenvalue floor;
        # keep a small full-rank process floor to permit previously unseen dependencies.
        Q=psd(Q,2e-6);P=psd(np.cov(X,rowvar=False),4e-6);mean=X.mean(axis=0)
        pred=abs(mean.reshape(N,N+1)[:,:N]/SCALE)>.06
        truth=np.mean(truth_edges,axis=0)>.5
        tp=int(np.sum(pred&truth));fp=int(np.sum(pred&~truth));fn=int(np.sum(~pred&truth))
        return mean,P,Q,{"training_pulses":rig.pulses,"training_epochs":len(X),"max_calibration_error":max(error),
          "edge_precision":tp/max(1,tp+fp),"edge_recall":tp/max(1,tp+fn),"learned_edges":pred.astype(int).tolist(),
          "process_eigenvalues":np.linalg.eigvalsh(Q)[::-1].tolist()}
    finally:rig.close()

def command(mean,ids,target):
    M=mean.reshape(N,N+1);A=M[ids,:N];b=M[ids,N]
    u=A.T@np.linalg.solve(A@A.T+1e-6*np.eye(len(ids)),target-b)
    return np.clip(u,-1,1)
def risk(P,u,ids):
    H=design(u)[ids];return float(np.trace(H@P@H.T))
def posterior_cov(P,H):
    C=P@H.T;S=H@C+SIGMA**2*np.eye(N)
    return sym(P-C@np.linalg.solve(S,C.T))
def update(mean,P,u,y):
    H=design(u);C=P@H.T;S=H@C+SIGMA**2*np.eye(N)
    K=np.linalg.solve(S,C.T).T;res=y-H@mean
    return mean+K@res,psd(P-K@C.T),float(res@np.linalg.solve(S,res))
def choose(P,u,ids,global_score=False):
    def score(v):
        post=posterior_cov(P,design(v))
        return float(np.trace(post)) if global_score else risk(post,u,ids)
    return min(PROBES,key=score)

def run_one(seed,family,mode,prior,threshold=.006):
    mean,P,Q=[x.copy() for x in prior]
    if mode=="task-diag":Q=np.diag(np.diag(Q));P=np.diag(np.diag(P))
    if mode=="isotropic":Q=np.eye(D)*.00005;P=np.eye(D)*.0001
    rig=Rig();rows=[]
    try:
        for t,(A,ids,target,noise) in enumerate(worlds(seed,family,EPOCHS)):
            rig.set_world(A);P=psd(P+Q);cal=0;attempts=0;diagnostics=0;noise_i=0
            def pulse(u):
                nonlocal noise_i
                y=rig.pulse(u,noise[noise_i]);noise_i+=1;return y
            def refresh():
                nonlocal mean,P,cal
                mean=calibrate(pulse);P=np.eye(D)*4*SIGMA**2;cal+=len(BASIS)
            def assimilate(u,y):
                nonlocal mean,P
                mean,P,innovation=update(mean,P,u,y)
                if mode=="adaptive-inflate" and innovation>18.47:
                    # Heuristic response to a large four-dimensional innovation, not a formal change detector.
                    P=psd(P+np.eye(D)*.00015)
            if mode=="fresh" or t==0:refresh()
            u=command(mean,ids,target)
            # Global and task-budget purchase exactly one diagnostic each epoch after startup.
            # Task-dense/diag use the same threshold with optional acquisition, no hidden state.
            want=(mode in ("global","task-budget") or (mode=="periodic" and t%3==0) or
                  (mode in ("task-dense","task-diag","task-no-feedback","adaptive-global","adaptive-inflate","isotropic") and math.sqrt(risk(P,u,ids)/len(ids))>threshold))
            if want and t:
                v=PROBES[1+(t%N)*2] if mode=="periodic" else choose(P,u,ids,mode in ("global","adaptive-global","isotropic"))
                y=pulse(v);diagnostics+=1;assimilate(v,y);u=command(mean,ids,target)
            predicted_std=math.sqrt(risk(P,u,ids)/len(ids))
            y=pulse(u);attempts+=1;true_error=float(max(abs(rig.last_true[ids]-target)))
            first=true_error<=TOL;first_error=true_error
            sensed=float(max(abs(y[ids]-target)))
            if mode!="task-no-feedback":assimilate(u,y)
            if sensed>TOL-.002:
                refresh();u=command(mean,ids,target);y=pulse(u);attempts+=1
                true_error=float(max(abs(rig.last_true[ids]-target)))
                if mode!="task-no-feedback":assimilate(u,y)
            rows.append({"seed":seed,"family":family,"mode":mode,"epoch":t,"task_outputs":len(ids),
                         "success":true_error<=TOL,"first_success":first,"first_error":first_error,"error":true_error,
                         "calibration_pulses":cal,"diagnostic_pulses":diagnostics,"attempts":attempts,
                         "predicted_std":predicted_std,"overconfident_failure":not first and predicted_std<threshold})
        assert rig.pulses==sum(r["calibration_pulses"]+r["diagnostic_pulses"]+r["attempts"] for r in rows)
        return rows
    finally:rig.close()

def run(seeds):
    mean,P,Q,training=learn();rows=[];start=time.perf_counter()
    for seed in seeds:
        for family in FAMILIES:
            for mode in MODES:rows.extend(run_one(seed,family,mode,(mean,P,Q)))
    summary={}
    for family in ["all",*FAMILIES]:
        for mode in MODES:
            a=[r for r in rows if r["mode"]==mode and (family=="all" or family==r["family"])]
            s={k:sum(r[k] for r in a) for k in ["success","first_success","calibration_pulses","diagnostic_pulses","attempts","overconfident_failure"]}
            s.update(tasks=len(a),total_pulses=s["calibration_pulses"]+s["diagnostic_pulses"]+s["attempts"],mean_first_error=float(np.mean([r["first_error"] for r in a])))
            summary[family+"/"+mode]=s
    assert len(rows)==len(seeds)*len(FAMILIES)*len(MODES)*EPOCHS
    return {"training":training,"summary":summary,"rows":rows,"seeds":seeds,"elapsed_s":time.perf_counter()-start}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--output",default="dependency.json");a.add_argument("--seeds",nargs="+",type=int,default=TEST_SEEDS)
    args=a.parse_args();result=run(args.seeds);Path(args.output).write_text(json.dumps(result,indent=2))
    print("DEPENDENCY_RESULTS "+json.dumps({k:v for k,v in result.items() if k!="rows"}),flush=True)
    for row in result["rows"]:print("DEPENDENCY_TRIAL "+json.dumps(row),flush=True)
