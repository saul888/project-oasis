"""Independent CPU PyBullet pilot. Real contacts; no grasp constraints.
The policy only gets camera and motor commands. Evaluator owns disturbances/truth."""
import argparse
import json
import math
import random
from pathlib import Path
import numpy as np
import pybullet as p
import pybullet_data

WIDTH = HEIGHT = 160
VIEW = p.computeViewMatrix([.50, 0, 1.25], [.50, 0, 0], [1, 0, 0])
PROJ = p.computeProjectionMatrixFOV(48, 1, .05, 2)
INV = np.linalg.inv(np.array(PROJ).reshape((4,4), order="F") @ np.array(VIEW).reshape((4,4), order="F"))
DOWN = p.getQuaternionFromEuler([math.pi,0,0])
HOME = [0,-.5,0,-2.4,0,2.0,.8]
GOAL = np.array([.48,.22])
ARM = list(range(7))
FINGERS = [9,10]
TIP = 11

class World:
    def __init__(self, seed, scenario):
        self.rng = random.Random(seed)
        self.scenario = scenario
        self.client = p.connect(p.DIRECT)
        p.setAdditionalSearchPath(pybullet_data.getDataPath())
        p.resetSimulation()
        p.setPhysicsEngineParameter(numSolverIterations=100, deterministicOverlappingPairs=1)
        p.setTimeStep(1/240)
        p.setGravity(0,0,-9.81)
        p.loadURDF("plane.urdf")
        self.robot = p.loadURDF("franka_panda/panda.urdf", useFixedBase=True)
        for j,q in zip(ARM,HOME): p.resetJointState(self.robot,j,q)
        for j in FINGERS:
            p.resetJointState(self.robot,j,.04)
            p.changeDynamics(self.robot,j,lateralFriction=1.5,spinningFriction=.01)
        x=.48+self.rng.uniform(-.045,.045)
        y=-.14+self.rng.uniform(-.04,.04)
        self.initial = [x,y,.026]
        self.shape = "cylinder" if scenario=="unfamiliar-shape" else "cube"
        if self.shape=="cube":
            collision=p.createCollisionShape(p.GEOM_BOX,halfExtents=[.025]*3)
            visual=p.createVisualShape(p.GEOM_BOX,halfExtents=[.025]*3,rgbaColor=[.95,.025,.025,1])
        else:
            collision=p.createCollisionShape(p.GEOM_CYLINDER,radius=.025,height=.05)
            visual=p.createVisualShape(p.GEOM_CYLINDER,radius=.025,length=.05,rgbaColor=[.95,.025,.025,1])
        self.obj=p.createMultiBody(baseMass=.08,baseCollisionShapeIndex=collision,baseVisualShapeIndex=visual,basePosition=self.initial)
        p.changeDynamics(self.obj,-1,lateralFriction=.8,rollingFriction=.002)
        marker=p.createVisualShape(p.GEOM_CYLINDER,radius=.07,length=.001,rgbaColor=[.02,.8,.02,1])
        p.createMultiBody(baseMass=0,baseVisualShapeIndex=marker,basePosition=[*GOAL,.001])
        self.frames=self.moves=self.steps=self.probes=0
        self.phase=0
        self.events=0
        self.peak_contact=0
        self._settle(100)
    def _settle(self,n):
        for _ in range(n):
            p.stepSimulation()
            self.steps+=1
    def _disturb(self):
        if self.scenario in ("relocation","combined"):
            xyz,_=p.getBasePositionAndOrientation(self.obj)
            p.resetBasePositionAndOrientation(self.obj,[xyz[0]+.075,xyz[1]-.075,.026],[0,0,0,1])
            p.resetBaseVelocity(self.obj,[0,0,0],[0,0,0]);self.events+=1
        if self.scenario in ("physics","combined"):
            p.changeDynamics(self.obj,-1,mass=.22,lateralFriction=.45)
            p.setGravity(0,0,-13);self.events+=1
        if self.scenario=="layout":
            col=p.createCollisionShape(p.GEOM_BOX,halfExtents=[.035,.035,.06])
            vis=p.createVisualShape(p.GEOM_BOX,halfExtents=[.035,.035,.06],rgbaColor=[.2,.25,.8,1])
            p.createMultiBody(baseMass=0,baseCollisionShapeIndex=col,baseVisualShapeIndex=vis,basePosition=[.62,.08,.06]);self.events+=1
        self._settle(80)
    def move(self, xyz):
        q=p.calculateInverseKinematics(self.robot,TIP,list(xyz),DOWN,maxNumIterations=160,residualThreshold=1e-5)
        for j in ARM: p.setJointMotorControl2(self.robot,j,p.POSITION_CONTROL,targetPosition=q[j],force=100,maxVelocity=1.6)
        self._settle(220);self.moves+=1
        self.phase+=1
        if self.phase==1: self._disturb()
    def fingers(self, opening, force=25):
        for j in FINGERS: p.setJointMotorControl2(self.robot,j,p.POSITION_CONTROL,targetPosition=opening,force=force,maxVelocity=.1)
        self._settle(160);self.probes+=1
    def sense(self):
        self.frames+=1
        _,_,rgba,depth,_=p.getCameraImage(WIDTH,HEIGHT,VIEW,PROJ,renderer=p.ER_TINY_RENDERER)
        rgb=np.asarray(rgba).reshape(HEIGHT,WIDTH,4)[:,:,:3].astype(np.float64)
        d=np.asarray(depth).reshape(HEIGHT,WIDTH)
        red=(rgb[:,:,0]>80)&(rgb[:,:,0]>1.7*rgb[:,:,1])&(rgb[:,:,0]>1.7*rgb[:,:,2])
        rows,cols=np.where(red)
        if len(rows)<5: return None
        pts=np.stack((2*(cols+.5)/WIDTH-1,1-2*(rows+.5)/HEIGHT,2*d[rows,cols]-1,np.ones(len(rows))))
        xyz=INV@pts; xyz=xyz[:3]/xyz[3]
        return np.median(xyz,axis=1).tolist()
    def evaluate(self):
        xyz,_=p.getBasePositionAndOrientation(self.obj)
        return {"success": bool(np.linalg.norm(np.array(xyz[:2])-GOAL)<.065 and .005<xyz[2]<.065),
                "distance":float(np.linalg.norm(np.array(xyz[:2])-GOAL)), "final_xyz":list(xyz),
                "frames":self.frames,"moves":self.moves,"steps":self.steps,"gripper_commands":self.probes,
                "events":self.events,"shape":self.shape}
    def close(self): p.disconnect(self.client)

class Interface:
    # Only the three sensor/actuator functions are handed to policy.
    def __init__(self, world): self.sense=world.sense; self.move=world.move; self.fingers=world.fingers

def policy(io,mode):
    """Known task class: place visible red object at public goal. No pose oracle.
    Shared open-loop contact sequence; selective repair reuses a valid approach.
    Full refresh repeats approach after every pregrasp scan; stale skips that scan."""
    x=io.sense()
    if x is None: return {"reason":"initial detection failed","repairs":0}
    io.fingers(.04)
    io.move([x[0],x[1],.22])
    repairs=0
    if mode!="stale":
        new=io.sense()
        if new is None:
            # Overhead arm occlusion: retreat to a visible home pose before retry.
            io.move([.35,.34,.35])
            new=io.sense()
        if new is None: return {"reason":"pregrasp detection failed","repairs":0}
        moved=math.dist(x[:2],new[:2])>.025
        if mode=="full" or moved:
            io.move([new[0],new[1],.22]);repairs+=1
        x=new
    # Known size class; contact grasp rather than evaluator-provided attachment.
    io.move([x[0],x[1],.035])
    io.fingers(0,30)
    io.move([x[0],x[1],.23])
    io.move([GOAL[0],GOAL[1],.23])
    io.move([GOAL[0],GOAL[1],.035])
    io.fingers(.04)
    io.move([GOAL[0],GOAL[1],.23])
    return {"reason":"executed","repairs":repairs}

def run(seeds):
    rows=[]
    for seed in seeds:
        for scenario in ["static","relocation","layout","unfamiliar-shape","physics","combined"]:
            for mode in ["stale","full","selective"]:
                w=World(seed,scenario)
                try:
                    info=policy(Interface(w),mode)
                    row={"seed":seed,"scenario":scenario,"mode":mode,**info,**w.evaluate()}
                    rows.append(row);print("TRIAL "+json.dumps(row),flush=True)
                finally: w.close()
    summary={}
    for mode in ["stale","full","selective"]:
        for scenario in ["all","static","relocation","layout","unfamiliar-shape","physics","combined"]:
            rs=[r for r in rows if r["mode"]==mode and (scenario=="all" or r["scenario"]==scenario)]
            summary[mode+"/"+scenario]={k:sum(r[k] for r in rs) for k in ["success","frames","moves","steps","repairs","events"]}
            summary[mode+"/"+scenario]["trials"]=len(rs)
    assert len(rows)==len(seeds)*6*3
    assert all(r["events"]==({"relocation":1,"layout":1,"physics":1,"combined":2}.get(r["scenario"],0)) for r in rows if r["moves"]>0)
    return {"summary":summary,"rows":rows,"seeds":seeds,"note":"development pilot; success not forced; no held-out claim"}

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--output",default="pybullet-pilot.json");parser.add_argument("--seeds",nargs="+",type=int,default=[28028,38028,48028])
    args=parser.parse_args();result=run(args.seeds)
    Path(args.output).write_text(json.dumps(result,indent=2))
    print("PYBULLET_PILOT_RESULTS "+json.dumps(result["summary"]),flush=True)
