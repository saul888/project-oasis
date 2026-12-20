"""Learn which motorized support moves a visual target, without object pose input."""
import json,random,math
import numpy as np
import pybullet as p
import pybullet_data

def infer_support(effects):
    """A missing observation cannot rule out an unobserved support."""
    positives = [i for i, effect in effects if effect > .015]
    if len(positives) == 1:
        return positives[0]
    if positives or {i for i, effect in effects if 0 <= effect <= .015} != {0, 1, 2}:
        return "unknown"
    return None


def trial(seed,policy,changed):
    rng=random.Random(seed);c=p.connect(p.DIRECT)
    try:
        p.setAdditionalSearchPath(pybullet_data.getDataPath());p.setGravity(0,0,-9.81)
        p.loadURDF("plane.urdf")
        supports=[]
        for y in (-.25,0,.25):
            shape=p.createCollisionShape(p.GEOM_BOX,halfExtents=[.12,.09,.025])
            visual=p.createVisualShape(p.GEOM_BOX,halfExtents=[.12,.09,.025],rgbaColor=[.3,.4,.6,1])
            body=p.createMultiBody(baseMass=0,basePosition=[.45,y,.025],linkMasses=[2],linkCollisionShapeIndices=[shape],linkVisualShapeIndices=[visual],linkPositions=[[0,0,.05]],linkOrientations=[[0,0,0,1]],linkInertialFramePositions=[[0,0,0]],linkInertialFrameOrientations=[[0,0,0,1]],linkParentIndices=[0],linkJointTypes=[p.JOINT_PRISMATIC],linkJointAxis=[[1,0,0]])
            supports.append(body)
            p.setJointMotorControl2(body,0,p.POSITION_CONTROL,targetPosition=0,force=100)
        parent=rng.randrange(3)
        shape=p.createCollisionShape(p.GEOM_BOX,halfExtents=[.02]*3)
        visual=p.createVisualShape(p.GEOM_BOX,halfExtents=[.02]*3,rgbaColor=[1,.02,.02,1])
        obj=p.createMultiBody(baseMass=.05,baseCollisionShapeIndex=shape,baseVisualShapeIndex=visual,basePosition=[.45,(-.25,0,.25)[parent],.121])
        def step(n):
            for _ in range(n):p.stepSimulation()
        def observe():
            w=h=320
            v=p.computeViewMatrix([.45,0,1.2],[.45,0,0],[0,1,0]);q=p.computeProjectionMatrixFOV(55,1,.02,2)
            _,_,rgba,depth,_=p.getCameraImage(w,h,v,q,renderer=p.ER_TINY_RENDERER)
            rgb=np.asarray(rgba).reshape(h,w,4).astype(float)
            ys,xs=np.where((rgb[:,:,0]>80)&(rgb[:,:,0]>2*rgb[:,:,1])&(rgb[:,:,0]>2*rgb[:,:,2]))
            if len(xs)<10:return None
            d=np.asarray(depth).reshape(h,w)[ys,xs]
            clip=np.stack([2*(xs+.5)/w-1,1-2*(ys+.5)/h,2*d-1,np.ones(len(xs))])
            inv=np.linalg.inv(np.array(q).reshape(4,4,order="F")@np.array(v).reshape(4,4,order="F"))
            world=inv@clip
            return np.median(world[:3]/world[3],axis=1)
        step(240);effects=[]
        order=list(range(3));rng.shuffle(order)
        for i in order:
            before=observe()
            p.setJointMotorControl2(supports[i],0,p.VELOCITY_CONTROL,targetVelocity=.08,force=100)
            step(120);after=observe()
            effects.append((i,abs(float(after[0]-before[0])) if before is not None and after is not None else -1))
            p.setJointMotorControl2(supports[i],0,p.VELOCITY_CONTROL,targetVelocity=0,force=100)
            step(120)
        predicted=infer_support(effects)
        # Transfer target to another support, then test stale versus updated dependency.
        new_parent=None if changed=="independent" else rng.choice([i for i in range(3) if i!=parent]) if changed else parent
        pos=p.getLinkState(supports[new_parent],0)[0] if new_parent is not None else [.72,0,-.025]
        p.resetBasePositionAndOrientation(obj,[pos[0],pos[1]+rng.uniform(-.035,.035),pos[2]+.046],[0,0,0,1])
        p.resetBaseVelocity(obj,[0,0,0],[0,0,0]);step(240)
        updated=[]
        probe_order=([predicted]+[i for i in order if i!=predicted]) if policy=="prior_first" and isinstance(predicted, int) else order
        if policy=="geometry_first":
            seen=observe()
            if seen is not None:
                probe_order=sorted(order,key=lambda i:abs(float(seen[1])-(-.25,0,.25)[i]))
        for i in probe_order:
            before=observe()
            p.setJointMotorControl2(supports[i],0,p.VELOCITY_CONTROL,targetVelocity=-.08,force=100)
            step(120);after=observe()
            updated.append((i,abs(float(after[0]-before[0])) if before is not None and after is not None else -1))
            p.setJointMotorControl2(supports[i],0,p.VELOCITY_CONTROL,targetVelocity=0,force=100)
            step(120)
            if policy!="exhaustive" and updated[-1][1]>.015:break
        revised=infer_support(updated)
        return {"seed":seed,"predicted":predicted,"actual":parent,"effects":effects,"success":predicted==parent,"stale_success":predicted==new_parent,"unknown":revised=="unknown","updated_success":revised==new_parent,"updated_effects":updated,"policy":policy,"changed":changed,"probes":len(updated),"new_parent":new_parent,"revised":revised}
    finally:p.disconnect(c)
if __name__=="__main__":
    results={}
    for policy in ("exhaustive","random_first","prior_first","geometry_first"):
        for changed in (False,True,"independent"):
            rows=[trial(s,policy,changed) for s in range(400,440)]
            results[f"{policy}_{changed}"]={"trials":len(rows),"successes":sum(x["updated_success"] for x in rows),"unknown":sum(x["unknown"] for x in rows),"mean_probes":sum(x["probes"] for x in rows)/len(rows),"details":rows}
    print(json.dumps(results,indent=2))
