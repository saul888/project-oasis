"""Repeated hidden-time disturbances with periodic visual plan updates."""
import math,json,random
import numpy as np
import pybullet as p
import pybullet_data

def trial(seed,adaptive,displaced,policy="periodic"):
    rng=random.Random(seed);c=p.connect(p.DIRECT)
    try:
        p.setAdditionalSearchPath(pybullet_data.getDataPath());p.setGravity(0,0,-9.81)
        p.loadURDF("plane.urdf")
        robot=p.loadURDF("franka_panda/panda.urdf",useFixedBase=True)
        for j,v in enumerate([0,-.5,0,-2.4,0,2,.8]):p.resetJointState(robot,j,v)
        for j in (9,10):
            p.resetJointState(robot,j,.04);p.changeDynamics(robot,j,lateralFriction=1.5)
        half=rng.uniform(.017,.024)
        shape=p.createCollisionShape(p.GEOM_BOX,halfExtents=[half]*3)
        visual=p.createVisualShape(p.GEOM_BOX,halfExtents=[half]*3,rgbaColor=[1,.02,.02,1])
        start=[.48,rng.uniform(-.12,-.06),half+.001]
        end=[.48,rng.uniform(.10,.16),half+.001] if displaced else start
        dest=[.55,-.24,half]
        obj=p.createMultiBody(baseMass=rng.uniform(.035,.085),baseCollisionShapeIndex=shape,baseVisualShapeIndex=visual,basePosition=start)
        p.changeDynamics(obj,-1,lateralFriction=rng.uniform(.6,1.4))
        ori=p.getQuaternionFromEuler([math.pi,0,0])
        clock=0
        events=[(rng.randint(100,350),end),(rng.randint(1050,1550),[.48,rng.uniform(-.16,-.08),half+.001])] if displaced else []
        def step(n):
            nonlocal clock
            for _ in range(n):
                clock+=1
                if events and clock==events[0][0]:
                    _,position=events.pop(0)
                    p.resetBasePositionAndOrientation(obj,position,[0,0,0,1])
                    p.resetBaseVelocity(obj,[0,0,0],[0,0,0])
                p.stepSimulation()
        def fingers(v):
            p.setJointMotorControlArray(robot,[9,10],p.POSITION_CONTROL,targetPositions=[v,v],forces=[30,30])
        def move(x,y,z,n=360):
            q=p.calculateInverseKinematics(robot,11,[x,y,z],ori,maxNumIterations=300,residualThreshold=1e-5)
            p.setJointMotorControlArray(robot,list(range(7)),p.POSITION_CONTROL,targetPositions=q[:7],forces=[87]*4+[12]*3)
            step(n)
        def observe():
            w=h=320
            view=p.computeViewMatrix([.48,0,.9],[.48,0,0],[0,1,0])
            proj=p.computeProjectionMatrixFOV(55,1,.02,2)
            _,_,rgba,depth,_=p.getCameraImage(w,h,view,proj,renderer=p.ER_TINY_RENDERER)
            rgb=np.asarray(rgba).reshape(h,w,4).astype(float)
            ys,xs=np.where((rgb[:,:,0]>80)&(rgb[:,:,0]>2*rgb[:,:,1])&(rgb[:,:,0]>2*rgb[:,:,2]))
            if len(xs)<10:return None
            d=np.asarray(depth).reshape(h,w)[ys,xs]
            clip=np.stack([2*(xs+.5)/w-1,1-2*(ys+.5)/h,2*d-1,np.ones(len(xs))])
            inv=np.linalg.inv(np.array(proj).reshape(4,4,order="F")@np.array(view).reshape(4,4,order="F"))
            world=inv@clip;world=world[:3]/world[3]
            est=np.median(world,axis=1);est[2]=.02
            return est
        fingers(.04);step(60)
        initial=observe()
        if initial is None:return {"seed":seed,"success":False,"reason":"initial visibility"}
        estimate=initial
        observations=1
        replans=0
        # Fixed cadence independent of hidden disturbance schedule.
        # Observe from a clear pose, then approach in short chunks.
        for k in range(8):
            move(estimate[0],estimate[1],.22,60)
            inspect=adaptive and (policy=="periodic" or (policy=="sparse" and k in (3,7)) or (policy in ("final","recovery","blind_retry") and k==7))
            if inspect:
                move(.30,-.30,.35,60)
                updated=observe()
                observations+=1
                if updated is None:continue
                if np.linalg.norm(updated-estimate)>.025:
                    replans+=1
                    estimate=updated
            else:
                step(60)  # equal approach duration across policies
        x,y,z=estimate
        move(x,y,.18);move(x,y,z+.005);fingers(0);step(240);move(x,y,.22);step(240)
        # Verify grasp via finger contacts, not target pose. Retry from camera if empty.
        def grasp_detected():
            # Proprioception: closed fingers with a remaining gap indicate an obstruction.
            gap=sum(p.getJointState(robot,j)[0] for j in (9,10))
            return gap>.012
        retries=0
        while policy in ("recovery","blind_retry") and retries<2 and (policy=="blind_retry" and retries==0 or policy=="recovery" and not grasp_detected()):
            retries+=1
            fingers(.04);move(.30,-.30,.35)
            updated=observe();observations+=1
            if updated is None:break
            x,y,z=updated
            move(x,y,.18);move(x,y,z+.005);fingers(0);step(240);move(x,y,.22);step(240)
        # Ground truth is used only to score the completed trajectory.
        move(dest[0],dest[1],.22,480);move(dest[0],dest[1],.032,480)
        fingers(.04);step(240);move(dest[0],dest[1],.22);step(480)
        final=p.getBasePositionAndOrientation(obj)[0];vel=p.getBaseVelocity(obj)[0]
        error=math.dist(final,dest)
        return {"seed":seed,"elapsed_steps":clock,"observations":observations,"replans":replans,"retries":retries,"error_m":error,"success":error<.045 and abs(final[2]-half)<.01 and math.sqrt(sum(v*v for v in vel))<.01}
    finally:p.disconnect(c)
def evaluate():
    rows={}
    for policy in ("final","recovery","blind_retry"):
        for displaced in (False,True):
            v=[trial(s,True,displaced,policy) for s in range(100,160)]
            rows[policy+"_"+str(displaced)]={"successes":sum(x["success"] for x in v),"trials":len(v),"mean_steps":sum(x.get("elapsed_steps",0) for x in v)/len(v),"mean_observations":sum(x.get("observations",1) for x in v)/len(v),"details":v}
    return {"rows":rows,"limitations":["Late disturbance can occur during descent or closure","Finger gap is a heuristic and cannot identify held object","Blind retry is a comparator, but actual time and observations differ","Matched initial approach duration only","Known color; nominal grasp height fixed, randomized cube size and mass","No learned causal model"]}
if __name__=="__main__":print(json.dumps(evaluate(),indent=2))
