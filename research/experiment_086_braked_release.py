"""Experiment 086: velocity-aware release and settled placement.

Tests a controlled stop before release against the unmodified Experiment 085
baseline. This remains a scripted kinematic gripper, not an autonomous robot.
"""
import argparse
import json
import math
import unittest
import pybullet as p


def episode(displaced=True, observe=True, brake_steps=120, settle_steps=480):
    if brake_steps < 0 or settle_steps < 0:
        raise ValueError("step counts must be nonnegative")
    cid=p.connect(p.DIRECT)
    try:
        p.setGravity(0,0,-9.81,physicsClientId=cid)
        p.setTimeStep(1/240,physicsClientId=cid)
        floor=p.createCollisionShape(p.GEOM_BOX,halfExtents=[3,3,.05],physicsClientId=cid)
        p.createMultiBody(0,floor,basePosition=[0,0,-.05],physicsClientId=cid)
        shape=p.createCollisionShape(p.GEOM_SPHERE,radius=.05,physicsClientId=cid)
        ball=p.createMultiBody(.1,shape,basePosition=[0,0,.05],physicsClientId=cid)
        grip=p.createMultiBody(0,-1,basePosition=[0,0,.4],physicsClientId=cid)
        for _ in range(100):p.stepSimulation(physicsClientId=cid)
        original=p.getBasePositionAndOrientation(ball,physicsClientId=cid)[0]
        if displaced:
            p.resetBasePositionAndOrientation(ball,[.4,0,.05],[0,0,0,1],physicsClientId=cid)
            p.resetBaseVelocity(ball,[0,0,0],[0,0,0],physicsClientId=cid)
            for _ in range(30):p.stepSimulation(physicsClientId=cid)
        actual=p.getBasePositionAndOrientation(ball,physicsClientId=cid)[0]
        observed=actual if observe else original
        replan=math.dist(observed,original)>.1
        if math.dist(observed,actual)>.07:
            return {"grasp":False,"settled":False,"replanned":replan,"reason":"stale_target"}
        p.resetBasePositionAndOrientation(grip,observed,[0,0,0,1],physicsClientId=cid)
        constraint=p.createConstraint(grip,-1,ball,-1,p.JOINT_FIXED,[0,0,0],
            [0,0,0],[0,0,0],physicsClientId=cid)
        goal=[-.4,0,.35]
        for i in range(120):
            f=(i+1)/120
            pos=[observed[k]*(1-f)+goal[k]*f for k in range(3)]
            p.resetBasePositionAndOrientation(grip,pos,[0,0,0,1],physicsClientId=cid)
            p.stepSimulation(physicsClientId=cid)
        for _ in range(brake_steps):
            p.resetBasePositionAndOrientation(grip,goal,[0,0,0,1],physicsClientId=cid)
            p.stepSimulation(physicsClientId=cid)
        pre_release_velocity=p.getBaseVelocity(ball,physicsClientId=cid)[0]
        p.removeConstraint(constraint,physicsClientId=cid)
        for _ in range(settle_steps):p.stepSimulation(physicsClientId=cid)
        final=p.getBasePositionAndOrientation(ball,physicsClientId=cid)[0]
        vel=p.getBaseVelocity(ball,physicsClientId=cid)[0]
        settled=(math.hypot(final[0]+.4,final[1])<.12
                 and abs(final[2]-.05)<.03
                 and math.sqrt(sum(v*v for v in vel))<.1)
        return {"grasp":True,"settled":settled,"replanned":replan,
                "brake_steps":brake_steps,"pre_release_velocity":list(pre_release_velocity),
                "final":list(final),"final_velocity":list(vel)}
    finally:p.disconnect(cid)


def benchmark():
    return {"experiment":"086","cases":{
        "displaced_braked":episode(True,True),
        "stationary_braked":episode(False,True),
        "displaced_unobserved":episode(True,False),
        "displaced_unbraked":episode(True,True,brake_steps=0)},
        "limitations":["Scripted fixed-constraint grasp and perfect observations",
                       "No obstacles, articulated arm or collision-aware motion planning",
                       "Single deterministic scenario per condition",
                       "Braking dwell is manually specified, not learned"]}


class Tests(unittest.TestCase):
    def test_invalid(self):
        with self.assertRaises(ValueError):episode(brake_steps=-1)
    def test_stale_target(self):
        self.assertFalse(episode(True,False)["grasp"])
    def test_braked_replans(self):
        self.assertTrue(episode(True,True)["replanned"])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--test",action="store_true")
    args=parser.parse_args()
    if args.test:unittest.main(argv=["experiment_086.py"])
    else:print(json.dumps(benchmark(),indent=2))
