"""Physical finger grasp pilot; no artificial object attachment."""
import math,random,json
import pybullet as p
import pybullet_data

def trial(seed,adaptive,displaced):
    rng=random.Random(seed);c=p.connect(p.DIRECT)
    try:
        p.setAdditionalSearchPath(pybullet_data.getDataPath())
        p.setGravity(0,0,-9.81);p.setTimeStep(1/240)
        p.loadURDF("plane.urdf")
        robot=p.loadURDF("franka_panda/panda.urdf",useFixedBase=True)
        for j,v in enumerate([0,-.5,0,-2.4,0,2,.8]):p.resetJointState(robot,j,v)
        for j in (9,10):
            p.resetJointState(robot,j,.04)
            p.changeDynamics(robot,j,lateralFriction=1.5)
        shape=p.createCollisionShape(p.GEOM_BOX,halfExtents=[.02]*3)
        start=[.48,rng.uniform(-.12,-.06),.021]
        end=[.48,rng.uniform(.10,.16),.021] if displaced else start
        obj=p.createMultiBody(baseMass=.05,baseCollisionShapeIndex=shape,basePosition=start)
        p.changeDynamics(obj,-1,lateralFriction=1.2)
        ori=p.getQuaternionFromEuler([math.pi,0,0])
        def step(n):
            for _ in range(n):p.stepSimulation()
        def fingers(v):
            p.setJointMotorControlArray(robot,[9,10],p.POSITION_CONTROL,targetPositions=[v,v],forces=[30,30])
        def move(x,y,z,n=360):
            q=p.calculateInverseKinematics(robot,11,[x,y,z],ori,maxNumIterations=300,residualThreshold=1e-5)
            p.setJointMotorControlArray(robot,list(range(7)),p.POSITION_CONTROL,targetPositions=q[:7],forces=[87]*4+[12]*3)
            step(n)
        fingers(.04);move(start[0],start[1],.22,120)
        p.resetBasePositionAndOrientation(obj,end,[0,0,0,1])
        p.resetBaseVelocity(obj,[0,0,0],[0,0,0]);step(30)
        x,y,z=p.getBasePositionAndOrientation(obj)[0] if adaptive else start
        move(x,y,.18);move(x,y,z+.005)
        fingers(0);step(240)
        contacts=[bool(p.getContactPoints(robot,obj,linkIndexA=j)) for j in (9,10)]
        move(x,y,.22);step(240)
        final=p.getBasePositionAndOrientation(obj)[0]
        held=[bool(p.getContactPoints(robot,obj,linkIndexA=j)) for j in (9,10)]
        return {"seed":seed,"initial_contacts":contacts,"final_contacts":held,"height":final[2],"success":final[2]>.12 and all(held)}
    finally:p.disconnect(c)
def evaluate():
    rows={}
    for name,a,d in [("stationary",False,False),("stale",False,True),("adaptive",True,True)]:
        v=[trial(s,a,d) for s in range(10)]
        rows[name]={"successes":sum(x["success"] for x in v),"trials":len(v),"details":v}
    return {"rows":rows,"limitations":["Perfect target pose","Scripted disturbance","Single cube geometry","No placement or learned dependency integration","Exploratory pilot"]}
if __name__=="__main__":print(json.dumps(evaluate(),indent=2))
