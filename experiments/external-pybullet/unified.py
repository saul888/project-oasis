"""Experiment 030: unified perception, motion repair, tactile feedback and scoped skill memory.
Development benchmark; not a certified general-purpose policy. No object pose/ID in observations."""
import argparse,json,math,random,time
from pathlib import Path
import numpy as np
import pybullet as p
import pybullet_data
from pilot import WIDTH,HEIGHT,VIEW,PROJ,INV,DOWN,HOME,ARM,FINGERS,TIP

MODES=("fresh","fixed-high","periodic","residual","unified","unified-no-memory")
FAMILIES=("static","relocate","layout","goal-shift","load-shift","combined","new-shape","lift")
FORCES=(15.,30.,45.)
PARK=[.35,.34,.35]
def dist(a,b): return math.dist(a[:2],b[:2])

def specs(seed):
    r=random.Random(seed)
    out=[]
    for t,f in enumerate(FAMILIES):
        color="magenta" if t in (3,6) else "red"
        shape="cylinder" if f=="new-shape" else "box" if t==6 else "cube"
        out.append(dict(epoch=t,family=f,color=color,shape=shape,
            initial=[.47+r.uniform(-.03,.03),-.15+r.uniform(-.025,.025),.026],
            goal=[.46+r.uniform(-.025,.025),.20+r.uniform(-.02,.02)],
            task="lift" if f=="lift" else "place"))
    return out

class World:
    def __init__(self,s):
        self.s=s;self.client=p.connect(p.DIRECT)
        p.setAdditionalSearchPath(pybullet_data.getDataPath());p.resetSimulation()
        p.setTimeStep(1/240);p.setPhysicsEngineParameter(numSolverIterations=100,deterministicOverlappingPairs=1)
        p.setGravity(0,0,-9.81);self.plane=p.loadURDF("plane.urdf")
        self.robot=p.loadURDF("franka_panda/panda.urdf",useFixedBase=True)
        for j,q in zip(ARM,HOME):p.resetJointState(self.robot,j,q)
        for j in FINGERS:
            p.resetJointState(self.robot,j,.04);p.changeDynamics(self.robot,j,lateralFriction=1.1,spinningFriction=.01)
        rgb=[.95,.02,.02,1] if s["color"]=="red" else [.92,.02,.85,1]
        if s["shape"]=="cylinder":
            col=p.createCollisionShape(p.GEOM_CYLINDER,radius=.024,height=.05)
            vis=p.createVisualShape(p.GEOM_CYLINDER,radius=.024,length=.05,rgbaColor=rgb)
        else:
            col=p.createCollisionShape(p.GEOM_BOX,halfExtents=[.025,.025,.025])
            vis=p.createVisualShape(p.GEOM_BOX,halfExtents=[.025,.025,.025],rgbaColor=rgb)
        self.obj=p.createMultiBody(baseMass=.10,baseCollisionShapeIndex=col,baseVisualShapeIndex=vis,basePosition=s["initial"])
        p.changeDynamics(self.obj,-1,lateralFriction=.75,rollingFriction=.002)
        v=p.createVisualShape(p.GEOM_CYLINDER,radius=.065,length=.001,rgbaColor=[.02,.9,.02,1])
        self.goal=s["goal"][:];self.marker=p.createMultiBody(baseMass=0,baseVisualShapeIndex=v,basePosition=[*self.goal,.001])
        self.obstacle=None;self.frames=self.moves=self.steps=self.finger_cmds=self.tactile_reads=self.force_sum=0
        self.events=[];self.obstacle_contact_steps=0;self.object_obstacle_steps=0;self.drops=0;self.holding=False;self.closed=False;self.carry_event=False
        self._settle(100)
    def _settle(self,n):
        for _ in range(n):
            p.stepSimulation();self.steps+=1
            if self.obstacle is not None:
                if p.getContactPoints(bodyA=self.robot,bodyB=self.obstacle):self.obstacle_contact_steps+=1
                if p.getContactPoints(bodyA=self.obj,bodyB=self.obstacle):self.object_obstacle_steps+=1
            # Evaluator only: count physical drop events after a lift, before commanded release.
            if self.closed:
                z=p.getBasePositionAndOrientation(self.obj)[0][2]
                if z>.12:self.holding=True
                if self.holding and z<.055:self.drops+=1;self.holding=False
    def _approach_event(self):
        f=self.s["family"]
        if f in ("relocate","combined"):
            x,y,z=p.getBasePositionAndOrientation(self.obj)[0]
            p.resetBasePositionAndOrientation(self.obj,[x+.065,y-.065,z],[0,0,0,1]);p.resetBaseVelocity(self.obj,[0,0,0],[0,0,0]);self.events.append("relocate")
        if f in ("layout","combined"):
            col=p.createCollisionShape(p.GEOM_BOX,halfExtents=[.035,.035,.09])
            vis=p.createVisualShape(p.GEOM_BOX,halfExtents=[.035,.035,.09],rgbaColor=[.02,.04,.95,1])
            self.obstacle=p.createMultiBody(baseMass=0,baseCollisionShapeIndex=col,baseVisualShapeIndex=vis,basePosition=[.47,.015,.09])
            self.events.append("obstacle")
        if f in ("load-shift","combined"):
            p.changeDynamics(self.obj,-1,mass=.32,lateralFriction=.22);p.setGravity(0,0,-13.);self.events.append("load")
        self._settle(80)
    def _carry_event(self):
        self.carry_event=True
        if self.s["family"] in ("goal-shift","combined"):
            self.goal=[self.goal[0]+.065,self.goal[1]-.055]
            p.resetBasePositionAndOrientation(self.marker,[*self.goal,.001],[0,0,0,1]);self.events.append("goal")
        if self.s["family"]=="load-shift":
            p.changeDynamics(self.obj,-1,mass=.42,lateralFriction=.15);self.events.append("carry-load")
        self._settle(80)
    def move(self,xyz):
        q=p.calculateInverseKinematics(self.robot,TIP,list(xyz),DOWN,maxNumIterations=160,residualThreshold=1e-5)
        for j in ARM:p.setJointMotorControl2(self.robot,j,p.POSITION_CONTROL,targetPosition=q[j],force=100,maxVelocity=1.6)
        self._settle(220);self.moves+=1
        if self.moves==1:self._approach_event()
        if self.closed and xyz[2]>=.19 and not self.carry_event:self._carry_event()
    def fingers(self,opening,force=25.):
        self.closed=opening<.01
        if not self.closed:self.holding=False
        for j in FINGERS:p.setJointMotorControl2(self.robot,j,p.POSITION_CONTROL,targetPosition=opening,force=force,maxVelocity=.1)
        self._settle(160);self.finger_cmds+=1
        if self.closed:self.force_sum+=force
    def tactile(self):
        self.tactile_reads+=1
        # aggregate finger contact forces and joint encoders; no contacted body IDs
        normal=[sum(max(0.,x[9]) for x in p.getContactPoints(bodyA=self.robot,linkIndexA=j)) for j in FINGERS]
        gap=sum(p.getJointState(self.robot,j)[0] for j in FINGERS)
        return {"normal":normal,"gap":gap,"held":min(normal)>.05 and gap>.006}
    def sense(self):
        self.frames+=1
        _,_,rgba,depth,_=p.getCameraImage(WIDTH,HEIGHT,VIEW,PROJ,renderer=p.ER_TINY_RENDERER)
        rgb=np.asarray(rgba).reshape(HEIGHT,WIDTH,4)[:,:,:3].astype(float)
        d=np.asarray(depth).reshape(HEIGHT,WIDTH);r,g,b=rgb.transpose(2,0,1)
        masks={"red":(r>75)&(r>1.65*g)&(r>1.65*b),
               "magenta":(r>65)&(b>65)&(r>1.65*g)&(b>1.65*g)&(b>.55*r),
               "goal":(g>70)&(g>1.65*r)&(g>1.65*b),
               "obstacle":(b>75)&(b>1.65*r)&(b>1.65*g)}
        out={}
        for name,mask in masks.items():
            rows,cols=np.where(mask)
            if len(rows)<5:continue
            pts=np.stack((2*(cols+.5)/WIDTH-1,1-2*(rows+.5)/HEIGHT,2*d[rows,cols]-1,np.ones(len(rows))))
            xyz=INV@pts;xyz=xyz[:3]/xyz[3]
            out[name]={"xyz":np.median(xyz,axis=1).tolist(),"top":float(np.percentile(xyz[2],85)),
                       "width":float(np.percentile(xyz[0],90)-np.percentile(xyz[0],10)),"pixels":len(rows)}
        return out
    def evaluate(self):
        xyz=p.getBasePositionAndOrientation(self.obj)[0]
        success=xyz[2]>.15 if self.s["task"]=="lift" else dist(xyz,self.goal)<.065 and .005<xyz[2]<.065
        return dict(success=bool(success),final_xyz=list(xyz),goal=self.goal[:],frames=self.frames,moves=self.moves,steps=self.steps,
                    finger_commands=self.finger_cmds,tactile_reads=self.tactile_reads,force_sum=self.force_sum,
                    obstacle_contact_steps=self.obstacle_contact_steps,object_obstacle_steps=self.object_obstacle_steps,
                    drops=self.drops,events=self.events[:])
    def close(self):p.disconnect(self.client)

class IO:
    def __init__(self,w):
        self.sense=w.sense;self.move=w.move;self.fingers=w.fingers;self.tactile=w.tactile

def controller(io,task,mode,memory,epoch):
    """One controller with spatial repair, grasp checks, goal refresh, scoped memory and abstention.
    Task input is only color and task type; world family/parameters are never provided."""
    color=task["color"];kind=task["task"];replans=0;retries=0;reuses=0;expired=0;invalidations=0;first_attempt=None
    claimed=False;reason="budget exhausted";key=None;force=FORCES[0]
    def finish(ok,why):
        return dict(observed_success=ok,reason=why,first_attempt=bool(first_attempt),replans=replans,retries=retries,
                    reuses=reuses,expired=expired,invalidations=invalidations,readiness_claim=claimed)
    for attempt in range(3):
        if attempt:
            retries+=1
            if key in memory:memory.pop(key);invalidations+=1
            io.fingers(.04);io.move(PARK)
        scene=io.sense()
        if color not in scene:
            io.move(PARK);scene=io.sense()
        if color not in scene:return finish(False,"target not observed")
        obj=scene[color];x=obj["xyz"]
        # Cache key derives from appearance, not hidden object identity or physical parameters.
        key=(color,round(obj["top"]/.025),round(obj["width"]/.025))
        io.fingers(.04);io.move([x[0],x[1],.22])
        latest=io.sense()
        if color not in latest:
            io.move(PARK);latest=io.sense()
        if color not in latest:return finish(False,"target occluded")
        fresh=latest[color];new=fresh["xyz"]
        if dist(x,new)>.022:
            io.move([new[0],new[1],.22]);replans+=1
        x=new
        # Keep geometry from the clear initial view if the second is partly occluded.
        top=obj["top"]
        z=max(.025,min(.055,top-.015))
        clearance=.23
        obstacle=latest.get("obstacle",scene.get("obstacle"))
        if obstacle:clearance=max(clearance,min(.36,obstacle["top"]+.13))
        goal=latest.get("goal",scene.get("goal"))
        if kind=="place" and goal is None:return finish(False,"goal not observed")
        if attempt==0:
            rec=memory.get(key)
            if mode=="fixed-high":force=FORCES[-1]
            elif mode=="fresh" or mode=="unified-no-memory":force=FORCES[0]
            elif rec:
                age=epoch-rec["epoch"]
                if mode=="periodic" and age>=3:expired+=1;force=FORCES[0]
                elif mode=="unified" and age>=(2 if obstacle or kind=="lift" else 4):
                    expired+=1;force=FORCES[0]
                else:
                    force=rec["force"];reuses+=1
                    if mode=="unified" and (obstacle or kind=="lift"):force=min(FORCES[-1],force+15.)
        else:force=min(FORCES[-1],force+15.)
        io.move([x[0],x[1],z]);io.fingers(0,force)
        contact=io.tactile()
        if not contact["held"]:
            if first_attempt is None:first_attempt=False
            reason="no bilateral contact";continue
        io.move([x[0],x[1],clearance])
        contact=io.tactile()
        if not contact["held"]:
            if first_attempt is None:first_attempt=False
            reason="lost contact on lift";continue
        # A readiness claim is an observed contact heuristic, NOT a probability guarantee.
        claimed=True
        if kind=="lift":
            if first_attempt is None:first_attempt=True
            if mode not in ("fresh","fixed-high","unified-no-memory"):memory[key]={"force":force,"epoch":epoch}
            return finish(True,"lift contact verified")
        # Goal and obstacle validity re-evaluated after lift, including unseen changes.
        after=io.sense();new_goal=after.get("goal")
        if new_goal is None:
            if first_attempt is None:first_attempt=False
            reason="goal occluded after lift";continue
        if dist(goal["xyz"],new_goal["xyz"])>.022:replans+=1
        g=new_goal["xyz"]
        obstacle=after.get("obstacle",obstacle)
        if obstacle:clearance=max(clearance,min(.36,obstacle["top"]+.13))
        # Clearance is an RGB-D top-height heuristic, not swept-volume collision planning.
        io.move([g[0],g[1],clearance])
        if not io.tactile()["held"]:
            if first_attempt is None:first_attempt=False
            reason="lost contact on transport";continue
        io.move([g[0],g[1],z]);io.fingers(.04);io.move([g[0],g[1],clearance]);io.move(PARK)
        final=io.sense();o=final.get(color);g2=final.get("goal")
        ok=bool(o and g2 and dist(o["xyz"],g2["xyz"])<.065 and o["top"]<.095)
        if first_attempt is None:first_attempt=ok
        if ok:
            if mode not in ("fresh","fixed-high","unified-no-memory"):memory[key]={"force":force,"epoch":epoch}
            return finish(True,"placement observed")
        reason="placement not verified"
    return finish(False,reason)

def run(seeds,modes):
    rows=[]
    for seed in seeds:
        for mode in modes:
            memory={}
            for s in specs(seed):
                w=World(s);start=time.perf_counter()
                try:
                    info=controller(IO(w),{"color":s["color"],"task":s["task"]},mode,memory,s["epoch"])
                    row={"seed":seed,"mode":mode,"family":s["family"],"epoch":s["epoch"],"task":s["task"],**info,**w.evaluate(),"elapsed_ms":(time.perf_counter()-start)*1000}
                    rows.append(row);print("UNIFIED_TRIAL "+json.dumps(row),flush=True)
                finally:w.close()
    summary={}
    keys=("success","observed_success","first_attempt","frames","moves","steps","finger_commands","tactile_reads","force_sum","obstacle_contact_steps","object_obstacle_steps","drops","replans","retries","reuses","expired","invalidations")
    for m in modes:
        for f in ("all",*FAMILIES):
            rs=[r for r in rows if r["mode"]==m and (f=="all" or r["family"]==f)]
            summary[m+"/"+f]={"trials":len(rs),**{k:sum(r[k] for r in rs) for k in keys},
                              "false_observed_success":sum(r["observed_success"] and not r["success"] for r in rs),
                              "false_observed_failure":sum(r["success"] and not r["observed_success"] for r in rs)}
    assert len(rows)==len(seeds)*len(modes)*len(FAMILIES)
    return {"seeds":seeds,"modes":modes,"summary":summary,"rows":rows}

if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--output",default="unified.json");a.add_argument("--seeds",nargs="+",type=int,default=[30031,40031,50031]);a.add_argument("--modes",nargs="+",choices=MODES,default=list(MODES))
    args=a.parse_args();r=run(args.seeds,args.modes);Path(args.output).write_text(json.dumps(r,indent=2))
    print("UNIFIED_RESULTS "+json.dumps(r["summary"]),flush=True)
