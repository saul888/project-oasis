"""050: physical camera indicators -> JS joint certificates -> Panda pick/place.
The routing policy receives no simulator poses, true status bits, or corruption flags."""
import argparse,json,math,random,subprocess,time
from pathlib import Path
import numpy as np
import pybullet as p
from revision import WorldV2,controller
from unified import IO

N=4
E=B=1
GOALS={0:[.43,.20],1:[.62,.20]}
MODES=["repeat-all","one-read","greedy","exact"]
FAMILIES=["quiet","excess","corrupt"]
BRIDGE=Path(__file__).resolve().parents[1]/"external-pybullet"/"certificate_agent.mjs"

class Bridge:
    def __init__(self):
        self.proc=subprocess.Popen(["node",str(BRIDGE)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
    def call(self,msg):
        self.proc.stdin.write(json.dumps(msg)+"\n");self.proc.stdin.flush()
        line=self.proc.stdout.readline()
        if not line:raise RuntimeError("agent terminated")
        v=json.loads(line)
        if "error" in v:raise RuntimeError(v["error"])
        return v
    def close(self):
        self.proc.stdin.close();self.proc.wait(timeout=10)
        if self.proc.returncode:raise RuntimeError("bridge nonzero exit")

class RoutingWorld(WorldV2):
    def __init__(self,seed,family):
        self.rng=random.Random(seed)
        super().__init__({"family":"static","color":"red","shape":"cube","task":"place",
            "initial":[.47+self.rng.uniform(-.025,.025),-.15+self.rng.uniform(-.02,.02),.026],"goal":GOALS[0]})
        self.truth=[self.rng.randrange(2) for _ in range(N)]
        self.initial_bits=self.truth[:];self.family=family;self.indicators=[]
        self.status_frames=0;self.history_frames=0;self.report_errors=0;self.excess=0
        # Indicators are simulated physical marker positions away from the robot workspace.
        # A narrow overhead camera views only the selected station.
        for i in range(N):
            cx=2.+i*.35
            plate=p.createVisualShape(p.GEOM_BOX,halfExtents=[.065,.065,.003],rgbaColor=[.82,.82,.82,1])
            p.createMultiBody(baseMass=0,baseVisualShapeIndex=plate,basePosition=[cx,0,.003])
            col=p.createCollisionShape(p.GEOM_BOX,halfExtents=[.017,.017,.016])
            vis=p.createVisualShape(p.GEOM_BOX,halfExtents=[.017,.017,.016],rgbaColor=[.02,.02,.95,1])
            b=p.createMultiBody(baseMass=0,baseCollisionShapeIndex=col,baseVisualShapeIndex=vis,
                basePosition=[cx+(.035 if self.truth[i] else -.035),0,.023])
            self.indicators.append(b)
        self.weights=[1+self.rng.randrange(3) for _ in range(N)]
        self.threshold=math.ceil(sum(self.weights)/2)
        self.cost=[1+self.rng.randrange(3) for _ in range(N)]
        self.history=self.build_history()
    def camera_bit(self,i):
        cx=2.+i*.35
        view=p.computeViewMatrix([cx,0,.24],[cx,0,0],[0,1,0])
        proj=p.computeProjectionMatrixFOV(38,1,.025,.5)
        _,_,rgba,_,_=p.getCameraImage(48,48,view,proj,renderer=p.ER_TINY_RENDERER)
        rgb=np.asarray(rgba).reshape(48,48,4)[:,:,:3].astype(float)
        r,g,b=rgb.transpose(2,0,1)
        rows,cols=np.where((b>65)&(b>1.5*r)&(b>1.5*g))
        if len(cols)<4:raise RuntimeError("indicator unreadable")
        return int(np.median(cols)>=24)
    def move_indicator(self,i):
        self.truth[i]^=1
        p.resetBasePositionAndOrientation(self.indicators[i],[2.+i*.35+(.035 if self.truth[i] else -.035),0,.023],[0,0,0,1])
    def build_history(self):
        history=[]
        for t in range(3):
            k=1
            count=0 if self.family=="quiet" else (2 if self.family=="excess" and t==1 else 1)
            self.excess+=max(0,count-k)
            for i in self.rng.sample(range(N),count):self.move_indicator(i)
            self._settle(5)
            ids=self.rng.sample(range(N),2 if t<2 else 1)
            obs=[]
            for i in ids:
                y=self.camera_bit(i);self.history_frames+=1
                # Count unintended classifier errors too, never silently correct them.
                self.report_errors+=int(y!=self.truth[i])
                obs.append([i,y])
            history.append({"k":k,"obs":obs})
        return history
    def read(self,i):
        y=self.camera_bit(i)
        if self.family=="corrupt" and self.status_frames==0:y^=1
        self.status_frames+=1;self.report_errors+=int(y!=self.truth[i])
        return y
    def select_goal(self,answer):
        # Route command from agent selects a publicly specified destination.
        # The evaluator does NOT choose this from the correct answer.
        self.goal=GOALS[answer][:]
        p.resetBasePositionAndOrientation(self.marker,[*self.goal,.001],[0,0,0,1])
    def correct_answer(self):return int(sum(v*w for v,w in zip(self.truth,self.weights))>=self.threshold)
    def assess(self,answer):
        xyz=p.getBasePositionAndOrientation(self.obj)[0]
        target=GOALS[self.correct_answer()]
        correct=bool(math.dist(xyz[:2],target)<.065 and .005<xyz[2]<.065)
        return {"decision_correct":answer==self.correct_answer(),"physical_task_success":correct,
                "actual_excess":self.excess,"actual_errors":self.report_errors,
                "assumptions_met":self.excess<=B and self.report_errors<=E,
                "true_answer":self.correct_answer(),"final_xyz":list(xyz)}

def route(read,initial,history,weights,threshold,cost,mode):
    frames=paid=0;elapsed=0.;stats={}
    def observe(i):
        nonlocal frames,paid
        frames+=1;paid+=cost[i];return read(i)
    if mode in ("repeat-all","one-read"):
        times=2*E+1 if mode=="repeat-all" else 1
        bits=[int(sum(observe(i) for _ in range(times))>times//2) for i in range(N)]
        answer=int(sum(v*w for v,w in zip(bits,weights))>=threshold)
    else:
        bridge=Bridge()
        try:
            r=bridge.call({"op":"init","initial":initial,"history":history,"E":E,"B":B,"w":weights,"threshold":threshold,"cost":cost,"mode":mode})
            elapsed+=r["ms"]
            while r["i"] is not None:
                i=r["i"];r=bridge.call({"op":"read","i":i,"y":observe(i)});elapsed+=r["ms"]
            answer=r["answer"];stats=r["stats"]
        finally:bridge.close()
    return {"answer":answer,"diagnostic_frames":frames,"diagnostic_cost":paid,"planning_ms":elapsed,**stats}

def run(seeds):
    rows=[]
    for seed in seeds:
        for family in FAMILIES:
            for mode in MODES:
                w=RoutingWorld(seed,family)
                try:
                    start=time.perf_counter()
                    decision=route(w.read,w.initial_bits,w.history,w.weights,w.threshold,w.cost,mode)
                    w.select_goal(decision["answer"])
                    result=controller(IO(w),{"color":"red","task":"place"},"residual",{},0)
                    row={"seed":seed,"family":family,"mode":mode,**decision,**result,**w.evaluate(),**w.assess(decision["answer"]),
                         "history_frames":w.history_frames,"elapsed_ms":(time.perf_counter()-start)*1000}
                    assert w.status_frames==decision["diagnostic_frames"]
                    rows.append(row);print("ROUTING_TRIAL "+json.dumps(row),flush=True)
                finally:w.close()
    summary={}
    for mode in MODES:
        r=[x for x in rows if x["mode"]==mode]
        summary[mode]={"trials":len(r),**{k:sum(x[k] for x in r) for k in ["decision_correct","physical_task_success","success","assumptions_met","diagnostic_frames","diagnostic_cost","history_frames","frames","moves","planning_ms","elapsed_ms"]}}
    assert len(rows)==len(seeds)*len(FAMILIES)*len(MODES)
    return {"seeds":seeds,"summary":summary,"rows":rows}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--output",default="routing.json");a.add_argument("--seeds",nargs="+",type=int,default=[50051,50052,50053,50054])
    args=a.parse_args();r=run(args.seeds);Path(args.output).write_text(json.dumps(r,indent=2))
    print("ROUTING_RESULTS "+json.dumps(r["summary"]),flush=True)
