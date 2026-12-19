"""Experiment 081: actuated platform, rather than teleporting a static body.

Uses a motor-driven prismatic joint. Results must be measured in GitHub CI.
"""
import json
import pybullet as p


def trial(on_platform, moving, steps=240):
    cid=p.connect(p.DIRECT)
    try:
        p.setGravity(0,0,-9.81,physicsClientId=cid)
        p.setTimeStep(1/240,physicsClientId=cid)
        p.setPhysicsEngineParameter(numSolverIterations=100,physicsClientId=cid)
        ground=p.createCollisionShape(p.GEOM_BOX,halfExtents=[3,3,.05],physicsClientId=cid)
        p.createMultiBody(0,ground,basePosition=[0,0,-.05],physicsClientId=cid)
        platform_shape=p.createCollisionShape(p.GEOM_BOX,halfExtents=[.5,.5,.05],physicsClientId=cid)
        # MultiBody joint with base fixed: slider platform is physically actuated.
        visual=-1
        platform=p.createMultiBody(baseMass=0,baseCollisionShapeIndex=-1,
            basePosition=[0,0,0],linkMasses=[10.0],
            linkCollisionShapeIndices=[platform_shape],linkVisualShapeIndices=[visual],
            linkPositions=[[0,0,.55]],linkOrientations=[[0,0,0,1]],
            linkInertialFramePositions=[[0,0,0]],linkInertialFrameOrientations=[[0,0,0,1]],
            linkParentIndices=[0],linkJointTypes=[p.JOINT_PRISMATIC],
            linkJointAxis=[[1,0,0]],physicsClientId=cid)
        p.changeDynamics(platform,0,lateralFriction=1.5,physicsClientId=cid)
        sphere=p.createCollisionShape(p.GEOM_SPHERE,radius=.08,physicsClientId=cid)
        pos=[0,0,.68] if on_platform else [1.5,0,.08]
        ball=p.createMultiBody(.1,sphere,basePosition=pos,physicsClientId=cid)
        p.changeDynamics(ball,-1,lateralFriction=1.5,physicsClientId=cid)
        p.setJointMotorControl2(platform,0,p.VELOCITY_CONTROL,targetVelocity=0,force=100,physicsClientId=cid)
        for _ in range(240):p.stepSimulation(physicsClientId=cid)
        start=p.getBasePositionAndOrientation(ball,physicsClientId=cid)[0][0]
        p.setJointMotorControl2(platform,0,p.VELOCITY_CONTROL,
                                targetVelocity=.3 if moving else 0,force=100,physicsClientId=cid)
        for _ in range(steps):p.stepSimulation(physicsClientId=cid)
        end=p.getBasePositionAndOrientation(ball,physicsClientId=cid)[0][0]
        joint=p.getJointState(platform,0,physicsClientId=cid)[0]
        return {"ball_dx":end-start,"platform_dx":joint}
    finally:p.disconnect(cid)


def benchmark(threshold=.03):
    rows=[]
    for steps in (60,120,240):
        for supported in (True,False):
            moved=trial(supported,True,steps)
            control=trial(supported,False,steps)
            effect=moved["ball_dx"]-control["ball_dx"]
            rows.append({"steps":steps,"supported":supported,"moved":moved,
                         "control":control,"paired_effect_dx":effect,
                         "detected":abs(effect)>threshold})
    return {"experiment":"081","rows":rows,
            "limitations":["Fixed single scene and deterministic initial positions",
                           "Prismatic-joint platform is not a robot arm",
                           "No vision, uncertainty, replanning, or task completion",
                           "Multiple step counts are not independent statistical trials"]}


if __name__=="__main__":
    print(json.dumps(benchmark(),indent=2))
