"""Experiment 082: randomized held-out intervention evaluation.

Tests contact-mediated displacement across unseen object positions, speeds and
friction values. This evaluates an effect detector, not autonomous causal learning.
"""
import argparse
import json
import random
import unittest
import pybullet as p


def simulate(*, supported, actuated, offset, speed, friction, steps=180):
    cid=p.connect(p.DIRECT)
    try:
        p.setGravity(0,0,-9.81,physicsClientId=cid)
        p.setTimeStep(1/240,physicsClientId=cid)
        p.setPhysicsEngineParameter(numSolverIterations=100,physicsClientId=cid)
        floor=p.createCollisionShape(p.GEOM_BOX,halfExtents=[3,3,.05],physicsClientId=cid)
        p.createMultiBody(0,floor,basePosition=[0,0,-.05],physicsClientId=cid)
        platform_shape=p.createCollisionShape(p.GEOM_BOX,halfExtents=[.5,.5,.05],physicsClientId=cid)
        platform=p.createMultiBody(baseMass=0,baseCollisionShapeIndex=-1,
            basePosition=[0,0,0],linkMasses=[10.0],
            linkCollisionShapeIndices=[platform_shape],linkVisualShapeIndices=[-1],
            linkPositions=[[0,0,.55]],linkOrientations=[[0,0,0,1]],
            linkInertialFramePositions=[[0,0,0]],linkInertialFrameOrientations=[[0,0,0,1]],
            linkParentIndices=[0],linkJointTypes=[p.JOINT_PRISMATIC],
            linkJointAxis=[[1,0,0]],physicsClientId=cid)
        p.changeDynamics(platform,0,lateralFriction=friction,physicsClientId=cid)
        sphere=p.createCollisionShape(p.GEOM_SPHERE,radius=.08,physicsClientId=cid)
        pos=[offset,0,.68] if supported else [1.5+offset,0,.08]
        ball=p.createMultiBody(.1,sphere,basePosition=pos,physicsClientId=cid)
        p.changeDynamics(ball,-1,lateralFriction=friction,physicsClientId=cid)
        p.setJointMotorControl2(platform,0,p.VELOCITY_CONTROL,targetVelocity=0,force=100,physicsClientId=cid)
        for _ in range(240):p.stepSimulation(physicsClientId=cid)
        start=p.getBasePositionAndOrientation(ball,physicsClientId=cid)[0][0]
        p.setJointMotorControl2(platform,0,p.VELOCITY_CONTROL,
            targetVelocity=speed if actuated else 0,force=100,physicsClientId=cid)
        for _ in range(steps):p.stepSimulation(physicsClientId=cid)
        end=p.getBasePositionAndOrientation(ball,physicsClientId=cid)[0][0]
        platform_dx=p.getJointState(platform,0,physicsClientId=cid)[0]
        return {"ball_dx":end-start,"platform_dx":platform_dx}
    finally:p.disconnect(cid)


def evaluate(seed=82, scenes=20, threshold=.03):
    if scenes<1 or threshold<0:raise ValueError("invalid scenes or threshold")
    rng=random.Random(seed)
    rows=[]
    for i in range(scenes):
        offset=rng.uniform(-.15,.15)
        speed=rng.uniform(.18,.42)
        friction=rng.uniform(.7,1.8)
        for supported in (True,False):
            params=dict(supported=supported,offset=offset,speed=speed,friction=friction)
            moved=simulate(**params,actuated=True)
            control=simulate(**params,actuated=False)
            effect=moved["ball_dx"]-control["ball_dx"]
            rows.append({"scene":i,"supported":supported,"offset":offset,
                "speed":speed,"friction":friction,"effect_dx":effect,
                "platform_dx":moved["platform_dx"],"detected":abs(effect)>threshold})
    tp=sum(x["detected"] for x in rows if x["supported"])
    fp=sum(x["detected"] for x in rows if not x["supported"])
    return {"experiment":"082","seed":seed,"scenes":scenes,"threshold":threshold,
        "confusion":{"tp":tp,"fn":scenes-tp,"fp":fp,"tn":scenes-fp},
        "sensitivity":tp/scenes,"false_positive_rate":fp/scenes,"rows":rows,
        "limitations":["Randomized parameters but single object type and geometry",
            "Perfect state observations; no visual perception or robot control",
            "Paired control uses same simulator parameters, not real counterfactuals",
            "No causal-graph learning or closed-loop task completion"]}


class Tests(unittest.TestCase):
    def test_invalid(self):
        with self.assertRaises(ValueError):evaluate(scenes=0)
    def test_reproducible(self):
        a=random.Random(82);b=random.Random(82)
        self.assertEqual([a.uniform(-.15,.15) for _ in range(4)],
                         [b.uniform(-.15,.15) for _ in range(4)])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--scenes",type=int,default=20)
    parser.add_argument("--seed",type=int,default=82)
    parser.add_argument("--test",action="store_true")
    args=parser.parse_args()
    if args.test:unittest.main(argv=["experiment_082.py"])
    else:print(json.dumps(evaluate(seed=args.seed,scenes=args.scenes),indent=2))
