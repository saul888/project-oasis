"""Experiment 034: integrate revised controller with alternative-yaw joint planning.
Observed obstacle proxy only. Sampled checks do not guarantee real trajectory clearance."""
import argparse,json,math,time
from pathlib import Path
import numpy as np
import pybullet as p
from pilot import ARM,FINGERS,TIP
from unified import IO,specs
from revision import WorldV2,controller
from motion_planning import PlanningIO,NoRoute

class JointWorld(WorldV2):
    def joint_move(self,q,xyz):
        # Execute the same joint target that the shadow model checked.
        current=np.asarray([p.getJointState(self.robot,j)[0] for j in ARM])
        delta=np.abs(np.asarray(q)-current);scale=max(.01,float(max(delta)))
        for i,j in enumerate(ARM):
            p.setJointMotorControl2(self.robot,j,p.POSITION_CONTROL,targetPosition=float(q[i]),force=100,maxVelocity=max(.04,1.15*float(delta[i])/scale))
        self._settle(290);self.moves+=1
        if self.moves==1:self._approach_event()
        if self.closed and xyz[2]>=.19 and not self.carry_event:self._carry_event()

class JointPlanner(PlanningIO):
    def __init__(self,io,proprioception,joint_move):
        super().__init__(io,proprioception)
        self.joint_move=joint_move;self.yaw=0.;self.yaw_changes=0
        self.limits=[p.getJointInfo(self.robot,j,physicsClientId=self.client)[8:10] for j in ARM]
    def check_route(self,waypoints,q,f,yaw):
        result=[];orientation=p.getQuaternionFromEuler([math.pi,0,yaw])
        for xyz in waypoints:
            self.pose(q,f)
            sol=np.asarray(p.calculateInverseKinematics(self.robot,TIP,list(xyz),orientation,maxNumIterations=200,residualThreshold=1e-5,physicsClientId=self.client)[:7])
            if any(v<lo-.001 or v>hi+.001 for v,(lo,hi) in zip(sol,self.limits)):return None
            self.pose(sol,f)
            link=p.getLinkState(self.robot,TIP,computeForwardKinematics=True,physicsClientId=self.client)
            if math.dist(link[4],xyz)>.02 or abs(np.dot(link[5],orientation))<.995:return None
            if any(not self.clear(q+(sol-q)*t,f) for t in np.linspace(0,1,33)):return None
            result.append((sol,xyz));q=sol
        return result
    def move(self,xyz):
        if self.obstacle is None:
            self.yaw=0.;return self.io.move(xyz)
        self.plan_queries+=1
        q,f,tip=self.proprioception();q=np.asarray(q);target=list(xyz)
        z=max(.35,tip[2],target[2])
        routes=[[target],
                [[tip[0],tip[1],z],[target[0],target[1],z],target],
                [[.33,tip[1],z],[.33,target[1],z],[target[0],target[1],z],target],
                [[.65,tip[1],z],[.65,target[1],z],[target[0],target[1],z],target]]
        yaws=[self.yaw]+[a for a in [0.,math.pi/2,-math.pi/2,math.pi] if abs(a-self.yaw)>1e-8]
        for yaw in yaws:
            for seq in routes:
                path=self.check_route(seq,q,f,yaw)
                if path is not None:
                    if len(path)>1:self.detours+=1
                    if abs(yaw-self.yaw)>1e-8:self.yaw_changes+=1
                    for joints,v in path:self.joint_move(joints,v)
                    self.yaw=yaw;return
                self.rejected_routes+=1
        self.abstentions+=1;raise NoRoute("no checked joint route")
    def stats(self):return {**super().stats(),"yaw_changes":self.yaw_changes}

def run(seeds):
    rows=[]
    for seed in seeds:
        for s in [x for x in specs(seed) if x["family"] in ("static","layout","combined","load-shift")]:
            for mode in ("clearance","shadow","joint-shadow"):
                w=JointWorld(s) if mode=="joint-shadow" else WorldV2(s);planner=None;start=time.perf_counter()
                try:
                    io=IO(w)
                    if mode!="clearance":
                        def proprioception():
                            return ([p.getJointState(w.robot,j)[0] for j in ARM],
                                    [p.getJointState(w.robot,j)[0] for j in FINGERS],
                                    p.getLinkState(w.robot,TIP,computeForwardKinematics=True)[4])
                        planner=JointPlanner(io,proprioception,w.joint_move) if mode=="joint-shadow" else PlanningIO(io,proprioception)
                        io=planner
                    try:info=controller(io,{"color":s["color"],"task":s["task"]},"unified",{},s["epoch"])
                    except NoRoute as e:info={"observed_success":False,"reason":str(e)}
                    stats={"plan_queries":0,"path_checks":0,"rejected_routes":0,"detours":0,"abstentions":0,"yaw_changes":0}
                    if planner:stats.update(planner.stats())
                    row={"seed":seed,"family":s["family"],"mode":mode,**info,**w.evaluate(),**stats,"elapsed_ms":(time.perf_counter()-start)*1000}
                    rows.append(row);print("INTEGRATED_TRIAL "+json.dumps(row),flush=True)
                finally:
                    if planner:planner.close()
                    w.close()
    summary={}
    for mode in ("clearance","shadow","joint-shadow"):
        r=[x for x in rows if x["mode"]==mode]
        summary[mode]={"trials":len(r),**{k:sum(x[k] for x in r) for k in ["success","observed_success","moves","frames","drops","obstacle_contact_steps","object_obstacle_steps","plan_queries","path_checks","rejected_routes","detours","abstentions","yaw_changes","elapsed_ms"]}}
    assert len(rows)==len(seeds)*4*3
    return {"summary":summary,"rows":rows,"seeds":seeds}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--output",default="integrated.json");a.add_argument("--seeds",nargs="+",type=int,default=[32051,42051,52051])
    args=a.parse_args();r=run(args.seeds);Path(args.output).write_text(json.dumps(r,indent=2))
    print("INTEGRATED_RESULTS "+json.dumps(r["summary"]),flush=True)
