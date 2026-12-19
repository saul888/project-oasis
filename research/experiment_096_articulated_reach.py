"""Articulated reaching, not grasping. Perfect target position observations."""
import random,json,math
import pybullet as p
import pybullet_data

def trial(seed,adaptive,displaced):
    rng=random.Random(seed)
    c=p.connect(p.DIRECT)
    try:
        p.setAdditionalSearchPath(pybullet_data.getDataPath())
        p.setGravity(0,0,-9.81)
        p.loadURDF("plane.urdf")
        robot=p.loadURDF("franka_panda/panda.urdf",useFixedBase=True)
        for j,v in enumerate([0,-.5,0,-2.4,0,2,.8]):
            p.resetJointState(robot,j,v)
        start=[.45,rng.uniform(-.18,-.08),.05]
        end=[rng.uniform(.43,.55),rng.uniform(.12,.22),.05] if displaced else start
        shape=p.createCollisionShape(p.GEOM_SPHERE,radius=.025)
        target=p.createMultiBody(baseMass=0,baseCollisionShapeIndex=shape,basePosition=start)
        orientation=p.getQuaternionFromEuler([math.pi,0,0])
        def waypoint():
            x,y,z=p.getBasePositionAndOrientation(target)[0]
            return [x,y,z+.20]
        def command(goal,steps):
            angles=p.calculateInverseKinematics(robot,11,goal,orientation,maxNumIterations=200,residualThreshold=1e-5)
            p.setJointMotorControlArray(robot,list(range(7)),p.POSITION_CONTROL,targetPositions=angles[:7],forces=[87,87,87,87,12,12,12])
            for _ in range(steps):p.stepSimulation()
        original=waypoint()
        command(original,60)
        p.resetBasePositionAndOrientation(target,end,[0,0,0,1])
        command(waypoint() if adaptive else original,480)
        actual=p.getLinkState(robot,11,computeForwardKinematics=True)[4]
        error=math.dist(actual,waypoint())
        return {"seed":seed,"error_m":error,"success":error<.05}
    finally:p.disconnect(c)
def evaluate():
    rows={}
    for name,adaptive,displaced in [("stationary",False,False),("stale",False,True),("adaptive",True,True)]:
        v=[trial(s,adaptive,displaced) for s in range(20)]
        rows[name]={"successes":sum(x["success"] for x in v),"trials":len(v),"details":v}
    return {"rows":rows,"limitations":["Perfect target pose","Scripted disturbance timing","No physical grasp or obstacle avoidance","No learned causal graph integrated yet"]}
if __name__=="__main__":print(json.dumps(evaluate(),indent=2))
