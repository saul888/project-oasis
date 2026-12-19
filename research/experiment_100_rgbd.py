"""Calibrated RGB-D perception pilot; ground truth used only for scoring."""
import json,random,math
import numpy as np
import pybullet as p
import pybullet_data

def trial(seed,clutter):
    rng=random.Random(seed);c=p.connect(p.DIRECT)
    try:
        p.setAdditionalSearchPath(pybullet_data.getDataPath())
        p.loadURDF("plane.urdf")
        pos=[rng.uniform(.3,.65),rng.uniform(-.25,.25),.025]
        shape=p.createVisualShape(p.GEOM_BOX,halfExtents=[.025]*3,rgbaColor=[1,.02,.02,1])
        p.createMultiBody(baseMass=0,baseVisualShapeIndex=shape,basePosition=pos)
        for i in range(clutter):
            s=p.createVisualShape(p.GEOM_BOX,halfExtents=[.025]*3,rgbaColor=[.02,.2,1,1])
            p.createMultiBody(baseMass=0,baseVisualShapeIndex=s,basePosition=[rng.uniform(.3,.65),rng.uniform(-.25,.25),.025])
        w=h=320
        view=p.computeViewMatrix([.48,0,.9],[.48,0,0],[0,1,0])
        proj=p.computeProjectionMatrixFOV(55,1,.02,2)
        _,_,rgba,depth,_=p.getCameraImage(w,h,view,proj,renderer=p.ER_TINY_RENDERER)
        rgb=np.asarray(rgba).reshape(h,w,4).astype(float)
        mask=(rgb[:,:,0]>80)&(rgb[:,:,0]>2*rgb[:,:,1])&(rgb[:,:,0]>2*rgb[:,:,2])
        ys,xs=np.where(mask)
        if not len(xs):return {"success":False,"error_m":None,"pixels":0}
        d=np.asarray(depth).reshape(h,w)[ys,xs]
        clip=np.stack([2*(xs+.5)/w-1,1-2*(ys+.5)/h,2*d-1,np.ones(len(xs))])
        inv=np.linalg.inv(np.array(proj).reshape(4,4,order="F")@np.array(view).reshape(4,4,order="F"))
        world=inv@clip;world=world[:3]/world[3]
        estimate=np.median(world,axis=1);estimate[2]-=.025
        error=math.dist(estimate,pos)
        return {"success":error<.02,"error_m":error,"pixels":len(xs)}
    finally:p.disconnect(c)
def evaluate():
    rows={}
    for n in (0,5,15):
        v=[trial(s,n) for s in range(40)]
        rows[str(n)]={"successes":sum(x["success"] for x in v),"trials":len(v),"details":v}
    return {"rows":rows,"limitations":["Distinct red target and blue distractors","Known camera calibration and object height","Static localization only","No learned recognition or grasp integration","Occlusion may cause failure"]}
if __name__=="__main__":print(json.dumps(evaluate(),indent=2))
