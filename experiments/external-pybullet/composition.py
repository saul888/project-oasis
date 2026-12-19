"""Experiment 031: persistent multi-object task composition using Experiment 030 controller.
No physical reset between subgoals; only requested target and task verb enter policy."""
import argparse,json,re,time,random
from pathlib import Path
import pybullet as p
from unified import World,IO,controller,MODES,PARK

def parse(text):
    # Intentionally small formal task grammar; reject unsupported language.
    steps=[]
    for part in text.lower().split(" then "):
        match=re.fullmatch(r"(place|lift) (red|magenta)",part.strip())
        if not match:raise ValueError("unsupported instruction")
        steps.append({"task":match[1],"color":match[2]})
    if not steps or len(steps)>6 or any(s["task"]=="lift" for s in steps[:-1]):
        raise ValueError("lift must be final; maximum six subgoals")
    return steps

class PersistentWorld(World):
    def __init__(self,seed):
        r=random.Random(seed)
        super().__init__({"family":"static","color":"red","shape":"cube","task":"place",
            "initial":[.44+r.uniform(-.02,.02),-.16+r.uniform(-.02,.02),.026],
            "goal":[.44,.19]})
        self.objects={"red":self.obj}
        col=p.createCollisionShape(p.GEOM_CYLINDER,radius=.024,height=.05)
        vis=p.createVisualShape(p.GEOM_CYLINDER,radius=.024,length=.05,rgbaColor=[.92,.02,.85,1])
        magenta=p.createMultiBody(baseMass=.10,baseCollisionShapeIndex=col,baseVisualShapeIndex=vis,
                basePosition=[.60+r.uniform(-.015,.015),-.16+r.uniform(-.02,.02),.026])
        p.changeDynamics(magenta,-1,lateralFriction=.75)
        self.objects["magenta"]=magenta;self._settle(100)
        self.previous={}
    def begin(self,task,goal,family):
        # Evaluator task setup: visual goal marker is moved, objects/robot remain where they are.
        self.s={**task,"family":family};self.obj=self.objects[task["color"]]
        self.goal=list(goal);p.resetBasePositionAndOrientation(self.marker,[*goal,.001],[0,0,0,1])
        self.frames=self.moves=self.steps=self.finger_cmds=self.tactile_reads=self.force_sum=0
        self.events=[];self.obstacle_contact_steps=0;self.object_obstacle_steps=0
        self.drops=0;self.holding=False;self.carry_event=False
        self.previous={k:p.getBasePositionAndOrientation(v)[0] for k,v in self.objects.items() if k!=task["color"]}
    def evaluate(self):
        v=super().evaluate()
        v["other_object_displaced"]=any(__import__("math").dist(x,p.getBasePositionAndOrientation(self.objects[k])[0])>.035 for k,x in self.previous.items())
        return v

CASES=[
    ("place red then place magenta then place red then lift magenta",
     [[.44,.20],[.60,.19],[.42,-.16],[.60,.19]],["static","goal-shift","load-shift","static"]),
    ("place magenta then place red then place magenta then lift red",
     [[.60,.18],[.43,.19],[.57,-.15],[.43,.19]],["static","relocate","combined","static"]),
]

def run(seeds,modes):
    rows=[]
    for seed in seeds:
        for case,(instruction,goals,families) in enumerate(CASES):
            tasks=parse(instruction)
            for mode in modes:
                w=PersistentWorld(seed);memory={}
                try:
                    for t,(task,goal,family) in enumerate(zip(tasks,goals,families)):
                        w.begin(task,goal,family);start=time.perf_counter()
                        info=controller(IO(w),task,mode,memory,t)
                        row={"seed":seed,"case":case,"mode":mode,"epoch":t,"family":family,**task,**info,**w.evaluate(),"elapsed_ms":(time.perf_counter()-start)*1000}
                        rows.append(row);print("COMPOSITION_TRIAL "+json.dumps(row),flush=True)
                        # Continue through failed subgoals to measure cumulative consequences.
                finally:w.close()
    summary={}
    for mode in modes:
        r=[x for x in rows if x["mode"]==mode]
        keys=("success","observed_success","frames","moves","finger_commands","tactile_reads","force_sum","drops","retries","reuses","expired","invalidations","obstacle_contact_steps","object_obstacle_steps","other_object_displaced")
        summary[mode]={"subgoals":len(r),**{k:sum(x[k] for x in r) for k in keys},
                       "whole_sequences_success":sum(all(x["success"] for x in r if x["seed"]==s and x["case"]==c) for s in seeds for c in range(len(CASES))),
                       "sequences":len(seeds)*len(CASES)}
    assert len(rows)==len(seeds)*len(CASES)*len(modes)*4
    assert parse("place red then lift magenta")==[{"task":"place","color":"red"},{"task":"lift","color":"magenta"}]
    for invalid in ["fly","place blue","lift red then place magenta"]:
        try:parse(invalid);raise AssertionError("invalid accepted")
        except ValueError:pass
    return {"summary":summary,"rows":rows,"cases":[x[0] for x in CASES],"seeds":seeds}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--output",default="composition.json");a.add_argument("--seeds",nargs="+",type=int,default=[31041,41041]);a.add_argument("--modes",nargs="+",choices=MODES,default=["fresh","fixed-high","residual","unified"])
    args=a.parse_args();r=run(args.seeds,args.modes);Path(args.output).write_text(json.dumps(r,indent=2))
    print("COMPOSITION_RESULTS "+json.dumps(r["summary"]),flush=True)
