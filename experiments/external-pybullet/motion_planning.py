"""Experiment 032: camera-derived obstacle proxy and shadow-robot motion checking.
Sampled check is a planning heuristic, not a formal continuous collision guarantee."""
import argparse,json,math,time
from pathlib import Path
import numpy as np
import pybullet as p
import pybullet_data
from pilot import ARM,FINGERS,TIP,DOWN
from unified import World,IO,controller,specs

class NoRoute(Exception):pass

class PlanningIO:
    def __init__(self,io,proprioception):
        self.io=io;self.proprioception=proprioception
        self.client=p.connect(p.DIRECT)
        p.setAdditionalSearchPath(pybullet_data.getDataPath(),physicsClientId=self.client)
        self.robot=p.loadURDF("franka_panda/panda.urdf",useFixedBase=True,physicsClientId=self.client)
        self.obstacle=None;self.proxy_signature=None;self.closed=False
        self.plan_queries=self.path_checks=self.rejected_routes=self.detours=self.abstentions=0
        col=p.createCollisionShape(p.GEOM_SPHERE,radius=.038,physicsClientId=self.client)
        self.payload=p.createMultiBody(baseMass=0,baseCollisionShapeIndex=col,basePosition=[-2,0,0],physicsClientId=self.client)
    def sense(self):
        obs=self.io.sense();o=obs.get("obstacle")
        if o:
            x,y,_=o["xyz"];top=max(.04,o["top"])
            # RGB-D top surface; inflate partial-width estimate and assume square footprint.
            half=max(.045,o["width"]/2+.02)
            signature=tuple(round(v,3) for v in [x,y,top,half])
            if signature!=self.proxy_signature:
                if self.obstacle is not None:p.removeBody(self.obstacle,physicsClientId=self.client)
                col=p.createCollisionShape(p.GEOM_BOX,halfExtents=[half,half,top/2+.01],physicsClientId=self.client)
                self.obstacle=p.createMultiBody(baseMass=0,baseCollisionShapeIndex=col,basePosition=[x,y,top/2],physicsClientId=self.client)
                self.proxy_signature=signature
        return obs
    def fingers(self,opening,force=25.):
        self.closed=opening<.01
        return self.io.fingers(opening,force)
    def tactile(self):return self.io.tactile()
    def pose(self,q,f):
        for j,v in zip(ARM,q):p.resetJointState(self.robot,j,v,physicsClientId=self.client)
        for j,v in zip(FINGERS,f):p.resetJointState(self.robot,j,v,physicsClientId=self.client)
    def clear(self,q,f):
        self.pose(q,f);self.path_checks+=1
        p.performCollisionDetection(physicsClientId=self.client)
        if p.getClosestPoints(self.robot,self.obstacle,.004,physicsClientId=self.client):return False
        if self.closed:
            tip=p.getLinkState(self.robot,TIP,computeForwardKinematics=True,physicsClientId=self.client)[4]
            p.resetBasePositionAndOrientation(self.payload,tip,[0,0,0,1],physicsClientId=self.client)
            if p.getClosestPoints(self.payload,self.obstacle,.004,physicsClientId=self.client):return False
        return True
    def route(self,waypoints,q,f):
        for xyz in waypoints:
            self.pose(q,f)
            sol=np.asarray(p.calculateInverseKinematics(self.robot,TIP,list(xyz),DOWN,maxNumIterations=160,residualThreshold=1e-5,physicsClientId=self.client)[:7])
            self.pose(sol,f)
            pos=p.getLinkState(self.robot,TIP,computeForwardKinematics=True,physicsClientId=self.client)[4]
            if math.dist(pos,xyz)>.025:return False
            # Interpolated joint-space path with conservative proxy; actual motor tracking differs.
            for t in np.linspace(0,1,25):
                if not self.clear(q+(sol-q)*t,f):return False
            q=sol
        return True
    def move(self,xyz):
        if self.obstacle is None:return self.io.move(xyz)
        self.plan_queries+=1
        q,f,tip=self.proprioception();q=np.asarray(q)
        target=list(xyz)
        z=max(.32,tip[2],target[2])
        candidates=[[target],[[tip[0],tip[1],z],[target[0],target[1],z],target],
                    [[.34,tip[1],z],[.34,target[1],z],[target[0],target[1],z],target],
                    [[.65,tip[1],z],[.65,target[1],z],[target[0],target[1],z],target]]
        for seq in candidates:
            if self.route(seq,q,f):
                if len(seq)>1:self.detours+=1
                for v in seq:self.io.move(v)
                return
            self.rejected_routes+=1
        self.abstentions+=1;raise NoRoute("no checked route in candidate library")
    def stats(self):return {k:getattr(self,k) for k in ["plan_queries","path_checks","rejected_routes","detours","abstentions"]}
    def close(self):p.disconnect(self.client)

def run(seeds):
    rows=[]
    for seed in seeds:
        for s in [x for x in specs(seed) if x["family"] in ("static","layout","combined","load-shift")]:
            for mode in ["clearance","shadow"]:
                w=World(s);planner=None;start=time.perf_counter()
                try:
                    io=IO(w)
                    if mode=="shadow":
                        def proprioception():
                            return ([p.getJointState(w.robot,j)[0] for j in ARM],
                                    [p.getJointState(w.robot,j)[0] for j in FINGERS],
                                    p.getLinkState(w.robot,TIP,computeForwardKinematics=True)[4])
                        planner=PlanningIO(io,proprioception);io=planner
                    try:info=controller(io,{"color":s["color"],"task":s["task"]},"unified",{},s["epoch"])
                    except NoRoute as e:info={"observed_success":False,"reason":str(e)}
                    stats=planner.stats() if planner else {k:0 for k in ["plan_queries","path_checks","rejected_routes","detours","abstentions"]}
                    row={"seed":seed,"family":s["family"],"mode":mode,**info,**w.evaluate(),**stats,"elapsed_ms":(time.perf_counter()-start)*1000}
                    rows.append(row);print("MOTION_TRIAL "+json.dumps(row),flush=True)
                finally:
                    if planner:planner.close()
                    w.close()
    summary={}
    for mode in ["clearance","shadow"]:
        r=[x for x in rows if x["mode"]==mode]
        summary[mode]={"trials":len(r),**{k:sum(x[k] for x in r) for k in ["success","observed_success","moves","frames","drops","obstacle_contact_steps","object_obstacle_steps","plan_queries","path_checks","rejected_routes","detours","abstentions","elapsed_ms"]}}
    assert len(rows)==len(seeds)*4*2
    return {"summary":summary,"rows":rows,"seeds":seeds}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--output",default="motion.json");a.add_argument("--seeds",nargs="+",type=int,default=[32051,42051,52051])
    args=a.parse_args();r=run(args.seeds);Path(args.output).write_text(json.dumps(r,indent=2))
    print("MOTION_RESULTS "+json.dumps(r["summary"]),flush=True)
