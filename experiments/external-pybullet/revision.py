"""Experiment 033: corrected approach, task-scoped validation and safe recovery.
Development revision. All policy variants share improved motion and perception."""
import argparse,json,math,time
from pathlib import Path
import pybullet as p
from pilot import ARM,FINGERS,TIP,DOWN
from unified import World,IO,dist,specs
from composition import PersistentWorld,CASES,parse

MODES=("fresh","fixed-high","periodic","residual","staged-fresh","unified")
PARK=[.33,.32,.35]
FORCES=(30.,40.,45.)

class WorldV2(World):
    def _settle(self,n):
        # Fix the old drop counter: intended lowering is not a drop.
        for _ in range(n):
            p.stepSimulation();self.steps+=1
            if self.obstacle is not None:
                if p.getContactPoints(bodyA=self.robot,bodyB=self.obstacle):self.obstacle_contact_steps+=1
                if p.getContactPoints(bodyA=self.obj,bodyB=self.obstacle):self.object_obstacle_steps+=1
            if self.closed:
                z=p.getBasePositionAndOrientation(self.obj)[0][2]
                if z>.12:self.holding=True
                if self.holding and z<.055:
                    tip=p.getLinkState(self.robot,TIP,computeForwardKinematics=True)[4][2]
                    if tip>.14:self.drops+=1
                    self.holding=False
    def move(self,xyz):
        q=p.calculateInverseKinematics(self.robot,TIP,list(xyz),DOWN,maxNumIterations=160,residualThreshold=1e-5)
        for j in ARM:p.setJointMotorControl2(self.robot,j,p.POSITION_CONTROL,targetPosition=q[j],force=100,maxVelocity=1.15)
        self._settle(290);self.moves+=1
        if self.moves==1:self._approach_event()
        if self.closed and xyz[2]>=.19 and not self.carry_event:self._carry_event()

class PersistentV2(PersistentWorld,WorldV2):pass

def controller(io,task,mode,memory,epoch):
    color=task["color"];kind=task["task"]
    stats={"replans":0,"retries":0,"reuses":0,"expired":0,"invalidations":0,"staged_checks":0,"staged_failures":0}
    reason="retry budget exhausted";first=None;key=None;force=30.;carrying=False;source=None;high=.23
    def finish(ok,why):
        return {"observed_success":ok,"reason":why,"first_attempt":bool(first),**stats}
    def scan():
        scene=io.sense()
        if color not in scene:
            io.move(PARK);scene=io.sense()
        return scene
    def remember():
        if mode in ("periodic","residual","unified"):
            memory[key]={"force":force,"epoch":epoch,"risk":risk}
    def invalidate():
        if key in memory:memory.pop(key);stats["invalidations"]+=1
    for attempt in range(3):
        if attempt:
            stats["retries"]+=1;invalidate()
            # If the fingers still support an object, return it to the observed pickup
            # vicinity before release; no uncommanded high release as routine recovery.
            if carrying and source is not None and io.tactile()["held"]:
                io.move([source[0],source[1],high]);io.move([source[0],source[1],z])
            io.fingers(.04);carrying=False;io.move(PARK)
        scene=scan()
        if color not in scene:return finish(False,"target not observed")
        original=scene[color];x=original["xyz"]
        io.fingers(.04);io.move([x[0],x[1],.22])
        latest=io.sense();retreated=False
        if color not in latest or latest[color]["pixels"]<.75*original["pixels"]:
            io.move(PARK);retreated=True;latest=io.sense()
        if color not in latest:return finish(False,"target occluded")
        fresh=latest[color];new=fresh["xyz"]
        changed=dist(x,new)>.018
        if changed:stats["replans"]+=1
        # Critical correction: after retreat, re-establish the overhead approach even
        # when the target did not move. Never descend diagonally from the park pose.
        if retreated or changed:
            x=new;io.move([x[0],x[1],.22])
        else:
            # Do not replace a clear center with a slightly biased occluded estimate.
            x=original["xyz"]
        geom=fresh if retreated or changed else original
        z=max(.025,min(.05,geom["top"]-.015))
        source=x[:2];key=(color,round(geom["top"]/.025),round(geom["width"]/.025))
        obstacle=latest.get("obstacle",scene.get("obstacle"))
        high=max(.23,min(.36,obstacle["top"]+.14)) if obstacle else .23
        goal=latest.get("goal",scene.get("goal"))
        if kind=="place" and goal is None:return finish(False,"goal not observed")
        risk=bool(obstacle or kind=="lift")
        stage=False
        if attempt==0:
            rec=memory.get(key);force=45. if mode=="fixed-high" else 30.
            if rec and mode in ("periodic","residual","unified"):
                age=epoch-rec["epoch"]
                limit=3 if mode=="periodic" else (2 if risk else 4)
                expired=mode!="residual" and age>=limit
                if expired:stats["expired"]+=1
                else:force=rec["force"];stats["reuses"]+=1
                if mode=="unified":stage=expired or rec["risk"]!=risk
            elif mode=="unified":stage=True
            if mode=="staged-fresh":stage=True
        else:
            force=min(FORCES[-1],force+10.);stage=mode in ("unified","staged-fresh")
        io.move([x[0],x[1],z]);io.fingers(0,force)
        if not io.tactile()["held"]:
            if first is None:first=False
            reason="no bilateral contact";continue
        carrying=True
        if stage:
            stats["staged_checks"]+=1
            io.move([x[0],x[1],.12])
            if not io.tactile()["held"]:
                stats["staged_failures"]+=1
                if first is None:first=False
                reason="lost contact at validation lift";continue
        io.move([x[0],x[1],high])
        if not io.tactile()["held"]:
            if first is None:first=False
            reason="lost contact on lift";continue
        if kind=="lift":
            if first is None:first=True
            remember();return finish(True,"lift contact verified")
        after=io.sense();newgoal=after.get("goal")
        if newgoal is None:
            if first is None:first=False
            reason="goal occluded after lift";continue
        if dist(goal["xyz"],newgoal["xyz"])>.018:stats["replans"]+=1
        g=newgoal["xyz"]
        if "obstacle" in after:high=max(high,min(.36,after["obstacle"]["top"]+.14))
        io.move([g[0],g[1],high])
        if not io.tactile()["held"]:
            if first is None:first=False
            reason="lost contact on transport";continue
        io.move([g[0],g[1],z]);io.fingers(.04);carrying=False
        io.move([g[0],g[1],high]);io.move(PARK)
        final=io.sense();o=final.get(color);g2=final.get("goal")
        ok=bool(o and g2 and dist(o["xyz"],g2["xyz"])<.065 and o["top"]<.095)
        if first is None:first=ok
        if ok:remember();return finish(True,"placement observed")
        reason="placement not verified"
    # Terminal abstention: if supported, lower at source before release.
    if carrying and source is not None and io.tactile()["held"]:
        io.move([source[0],source[1],high]);io.move([source[0],source[1],z]);io.fingers(.04);io.move(PARK)
    return finish(False,reason)

def run(seeds,modes,composed=False):
    rows=[]
    for seed in seeds:
        for mode in modes:
            if not composed:
                memory={}
                for s in specs(seed):
                    w=WorldV2(s);start=time.perf_counter()
                    try:
                        result=controller(IO(w),{"color":s["color"],"task":s["task"]},mode,memory,s["epoch"])
                        row={"seed":seed,"case":0,"mode":mode,"family":s["family"],"epoch":s["epoch"],"task":s["task"],**result,**w.evaluate(),"elapsed_ms":(time.perf_counter()-start)*1000}
                        rows.append(row);print("REVISION_TRIAL "+json.dumps(row),flush=True)
                    finally:w.close()
            else:
                for case,(instruction,goals,families) in enumerate(CASES):
                    memory={};w=PersistentV2(seed)
                    try:
                        for t,(task,goal,family) in enumerate(zip(parse(instruction),goals,families)):
                            w.begin(task,goal,family);start=time.perf_counter()
                            result=controller(IO(w),task,mode,memory,t)
                            row={"seed":seed,"case":case,"mode":mode,"epoch":t,"family":family,**task,**result,**w.evaluate(),"elapsed_ms":(time.perf_counter()-start)*1000}
                            rows.append(row);print("REVISION_TRIAL "+json.dumps(row),flush=True)
                    finally:w.close()
    summary={}
    keys=["success","observed_success","first_attempt","moves","frames","steps","finger_commands","tactile_reads","force_sum","drops","retries","replans","reuses","expired","invalidations","staged_checks","staged_failures","obstacle_contact_steps","object_obstacle_steps"]
    for mode in modes:
        rs=[r for r in rows if r["mode"]==mode]
        summary[mode]={"trials":len(rs),**{k:sum(r[k] for r in rs) for k in keys},
                       "false_observed_success":sum(r["observed_success"] and not r["success"] for r in rs)}
        if composed:
            summary[mode]["whole_sequences_success"]=sum(all(r["success"] for r in rs if r["seed"]==seed and r["case"]==case) for seed in seeds for case in range(len(CASES)))
            summary[mode]["sequences"]=len(seeds)*len(CASES)
            summary[mode]["other_object_displaced"]=sum(r["other_object_displaced"] for r in rs)
    assert len(rows)==len(seeds)*len(modes)*8
    return {"seeds":seeds,"composed":composed,"summary":summary,"rows":rows}

if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--output",default="revision.json");a.add_argument("--seeds",nargs="+",type=int,default=[30031,40031,60031]);a.add_argument("--modes",nargs="+",choices=MODES,default=list(MODES));a.add_argument("--composed",action="store_true")
    args=a.parse_args();r=run(args.seeds,args.modes,args.composed);Path(args.output).write_text(json.dumps(r,indent=2))
    print("REVISION_RESULTS "+json.dumps(r["summary"]),flush=True)
