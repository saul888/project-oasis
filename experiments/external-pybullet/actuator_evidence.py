"""Experiment 029: task-scoped evidence reuse on physical prismatic actuators.
No task policy reads mass, actuator gain, gravity, or hidden changes."""
import argparse,json,random,math
from pathlib import Path
import pybullet as p

DT=1/240
STEPS=90
FORCE=4.
NOISE=.00005 # half encoder quantization step
DA=.012 # assumed per-epoch slope drift in bounded family
DB=.0015 # assumed per-epoch bias drift
TOL=.015
CHANNELS=3
EPOCHS=18
MODES=["full","task-fresh","fixed3","residual","certificate","certificate-feedback"]

class Rig:
    def __init__(self):
        self.client=p.connect(p.DIRECT)
        p.setTimeStep(DT)
        p.setPhysicsEngineParameter(numSolverIterations=60)
        self.bodies=[]
        for i in range(CHANNELS):
            b=p.createMultiBody(baseMass=0,basePosition=[0,i*.5,.4],
                linkMasses=[1.],linkCollisionShapeIndices=[-1],linkVisualShapeIndices=[-1],
                linkPositions=[[0,0,0]],linkOrientations=[[0,0,0,1]],
                linkInertialFramePositions=[[0,0,0]],linkInertialFrameOrientations=[[0,0,0,1]],
                linkParentIndices=[0],linkJointTypes=[p.JOINT_PRISMATIC],linkJointAxis=[[1,0,0]])
            p.setJointMotorControl2(b,0,p.VELOCITY_CONTROL,force=0)
            p.changeDynamics(b,0,jointDamping=0,linearDamping=0,angularDamping=0)
            self.bodies.append(b)
        self.params=None; self.pulses=0;self.steps=0;self.last_true=None
    def set_epoch(self,params):
        self.params=params
        p.setGravity(params["gx"],0,-9.81)
        for b,m in zip(self.bodies,params["mass"]):p.changeDynamics(b,0,mass=m)
    def pulse(self,j,u):
        assert -1<=u<=1
        # resettable task rig; every pulse charged, including failed tasks
        b=self.bodies[j]
        p.resetJointState(b,0,0,0)
        for _ in range(STEPS):
            p.setJointMotorControl2(b,0,p.TORQUE_CONTROL,force=FORCE*self.params["gain"][j]*u)
            p.stepSimulation()
        self.steps+=STEPS;self.pulses+=1
        self.last_true=p.getJointState(b,0)[0]
        return round(self.last_true,4)
    def close(self):p.disconnect(self.client)

def scenario(seed,family):
    r=random.Random(seed)
    m=[r.uniform(.9,1.1) for _ in range(CHANNELS)]
    g=[r.uniform(.9,1.1) for _ in range(CHANNELS)]
    gx=r.uniform(-.15,.15)
    epochs=[]
    for t in range(EPOCHS):
        if t:
            m=[min(1.2,max(.8,x+r.uniform(-.012,.012))) for x in m]
            g=[min(1.2,max(.8,x+r.uniform(-.012,.012))) for x in g]
            gx=min(.3,max(-.3,gx+r.uniform(-.015,.015)))
        # abrupt hidden changes intentionally outside bounded-drift premise
        if family=="abrupt" and t in (6,12):
            j=(t//6-1)%CHANNELS
            g[j]=.8 if g[j]>1 else 1.2
            m[j]=1.2 if m[j]<1 else .8
        channel=[0,0,1,0,1,2][t%6]
        target=r.uniform(.075,.145)*(-1 if r.random()<.5 else 1)
        epochs.append({"mass":m[:],"gain":g[:],"gx":gx,"channel":channel,"target":target})
    return epochs

def clamp(x,a,b):return max(a,min(b,x))

def calibrate(pulse,j,t):
    y1=pulse(j,.8);y2=pulse(j,-.8)
    a=(y1-y2)/1.6;b=(y1+y2)/2
    return {"a":[a-NOISE/.8,a+NOISE/.8],"b":[b-NOISE,b+NOISE],"t":t,"cal_t":t}

def age(record,t):
    d=t-record["t"]
    return {"a":[record["a"][0]-d*DA,record["a"][1]+d*DA],
            "b":[record["b"][0]-d*DB,record["b"][1]+d*DB],"t":t,"cal_t":record["cal_t"]}

def command(record,target):
    a=sum(record["a"])/2;b=sum(record["b"])/2
    return clamp((target-b)/max(.03,a),-1.,1.)

def span(record,u):
    z=[a*u+b for a in record["a"] for b in record["b"]]
    return min(z),max(z)

def certified(record,target):
    u=command(record,target);lo,hi=span(record,u)
    return max(abs(target-lo),abs(target-hi))<=TOL-NOISE

def narrow(record,u,y):
    # Set-membership box update: outer bounds for a*u+b in encoder bin.
    # Never shrinks beyond the constraint's conservative projection.
    a,b=record["a"][:],record["b"][:]
    lo,hi=span(record,u)
    if y+NOISE<lo-1e-9 or y-NOISE>hi+1e-9:return None
    if abs(u)>1e-8:
        v=[(y+d-bb)/u for d in [-NOISE,NOISE] for bb in b]
        a=[max(a[0],min(v)),min(a[1],max(v))]
    v=[y+d-aa*u for d in [-NOISE,NOISE] for aa in a]
    b=[max(b[0],min(v)),min(b[1],max(v))]
    if a[0]>a[1]+1e-9 or b[0]>b[1]+1e-9:return None
    return {**record,"a":a,"b":b}

def run_one(seed,family,mode):
    epochs=scenario(seed,family);rig=Rig();records={};rows=[]
    try:
        for t,world in enumerate(epochs):
            rig.set_epoch(world);j=world["channel"];target=world["target"]
            # task controller only receives channel, target and pulse interface.
            probes=0;attempts=0;contradictions=0
            def refresh(k):
                nonlocal probes
                records[k]=calibrate(rig.pulse,k,t);probes+=2
            if mode=="full":
                for k in range(CHANNELS):refresh(k)
            elif j not in records or mode=="task-fresh" or (mode=="fixed3" and t-records[j]["cal_t"]>=3):
                refresh(j)
            if mode.startswith("certificate"):
                records[j]=age(records[j],t)
                if not certified(records[j],target):refresh(j)
            rec=records[j]
            # Exact physical result is accessed only by evaluator below, not the command decision.
            u=command(rec,target);claimed=mode.startswith("certificate") and certified(rec,target)
            y=rig.pulse(j,u);attempts+=1
            err=abs(rig.last_true-target);initial_error=err
            sensed_error=abs(y-target)
            cert_failed=claimed and err>TOL+1e-9
            if mode=="certificate-feedback":
                upd=narrow(rec,u,y)
                if upd is None:
                    contradictions+=1;records.pop(j,None)
                else:records[j]=upd
            # All policies share the same observed-error recovery budget.
            if sensed_error>TOL-NOISE:
                refresh(j)
                u=command(records[j],target);y=rig.pulse(j,u);attempts+=1
                err=abs(rig.last_true-target)
                if mode=="certificate-feedback":
                    upd=narrow(records[j],u,y)
                    if upd is not None:records[j]=upd
                    else:contradictions+=1;records.pop(j,None)
            rows.append({"seed":seed,"family":family,"mode":mode,"epoch":t,"channel":j,
                         "target":target,"initial_error":initial_error,"error":err,
                         "success":err<=TOL,"first_success":initial_error<=TOL,
                         "calibration_pulses":probes,"attempts":attempts,
                         "certified":claimed,"certificate_failure":cert_failed,
                         "contradictions":contradictions})
        assert rig.pulses==sum(x["calibration_pulses"]+x["attempts"] for x in rows)
        return rows
    finally:rig.close()

def run(seeds):
    rows=[]
    for seed in seeds:
        for family in ["bounded","abrupt"]:
            for mode in MODES:rows.extend(run_one(seed,family,mode))
    summary={}
    for family in ["bounded","abrupt"]:
        for mode in MODES:
            rs=[r for r in rows if r["family"]==family and r["mode"]==mode]
            summary[family+"/"+mode]={"tasks":len(rs),**{k:sum(r[k] for r in rs) for k in
                ["success","first_success","calibration_pulses","attempts","certified","certificate_failure","contradictions"]},
                "mean_error":sum(r["error"] for r in rs)/len(rs)}
    # Check bounded-drift premise empirically via outcomes, not by forcing success.
    return {"seeds":seeds,"summary":summary,"rows":rows,"parameters":{"dt":DT,"steps":STEPS,"tolerance":TOL,"assumed_slope_drift":DA,"assumed_bias_drift":DB,"encoder_half_bin":NOISE}}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--output",default="actuator-evidence.json");a.add_argument("--seeds",nargs="+",type=int,default=[29029,39029,49029,59029,69029,79029])
    args=a.parse_args();result=run(args.seeds);Path(args.output).write_text(json.dumps(result,indent=2))
    print("ACTUATOR_EVIDENCE_RESULTS "+json.dumps(result["summary"]),flush=True)
