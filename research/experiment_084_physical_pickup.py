"""Experiment 084: PyBullet physical pickup after unexpected target displacement.

A scripted kinematic end-effector approaches, attaches via fixed constraint,
transports, and releases a sphere. This is not learned robot manipulation.
"""
import argparse
import json
import math
import unittest
import pybullet as p


def episode(displace=True, observe_after_change=True):
    cid=p.connect(p.DIRECT)
    try:
        p.setGravity(0,0,-9.81,physicsClientId=cid)
        p.setTimeStep(1/240,physicsClientId=cid)
        floor=p.createCollisionShape(p.GEOM_BOX,halfExtents=[3,3,.05],physicsClientId=cid)
        p.createMultiBody(0,floor,basePosition=[0,0,-.05],physicsClientId=cid)
        shape=p.createCollisionShape(p.GEOM_SPHERE,radius=.05,physicsClientId=cid)
        ball=p.createMultiBody(.1,shape,basePosition=[0,0,.05],physicsClientId=cid)
        # Massless, collision-free kinematic grasp frame, not a robot hand.
        gripper=p.createMultiBody(0,-1,basePosition=[0,0,.4],physicsClientId=cid)
        for _ in range(100):p.stepSimulation(physicsClientId=cid)
        original=p.getBasePositionAndOrientation(ball,physicsClientId=cid)[0]
        if displace:
            p.resetBasePositionAndOrientation(ball,[.4,0,.05],[0,0,0,1],physicsClientId=cid)
            p.resetBaseVelocity(ball,[0,0,0],[0,0,0],physicsClientId=cid)
            for _ in range(30):p.stepSimulation(physicsClientId=cid)
        actual=p.getBasePositionAndOrientation(ball,physicsClientId=cid)[0]
        observed=actual if observe_after_change else original
        replanned=math.dist(observed,original)>.1
        # Pickup only succeeds if observation locates the physical object.
        target=observed
        p.resetBasePositionAndOrientation(gripper,target,[0,0,0,1],physicsClientId=cid)
        if math.dist(target,actual)>.07:
            return {"success":False,"replanned":replanned,"reason":"grasp_target_mismatch",
                    "final_ball":list(actual)}
        constraint=p.createConstraint(gripper,-1,ball,-1,p.JOINT_FIXED,[0,0,0],
            [0,0,0],[0,0,0],physicsClientId=cid)
        destination=[-.4,0,.35]
        for i in range(120):
            f=(i+1)/120
            pos=[target[k]*(1-f)+destination[k]*f for k in range(3)]
            p.resetBasePositionAndOrientation(gripper,pos,[0,0,0,1],physicsClientId=cid)
            p.stepSimulation(physicsClientId=cid)
        p.removeConstraint(constraint,physicsClientId=cid)
        final=p.getBasePositionAndOrientation(ball,physicsClientId=cid)[0]
        success=math.dist(final,destination)<.12
        return {"success":success,"replanned":replanned,"final_ball":list(final),
                "destination":destination,"original_ball":list(original),
                "observed_ball":list(observed),
                "limitations":["Scripted kinematic grasp using a fixed constraint",
                               "Perfect object position observation when enabled",
                               "No collision-aware path planning or dexterous manipulation",
                               "Success means object reaches elevated destination before release settles"]}
    finally:p.disconnect(cid)


def benchmark():
    return {"experiment":"084","cases":{
        "displaced_observed":episode(True,True),
        "displaced_unobserved":episode(True,False),
        "stationary":episode(False,True)}}


class Tests(unittest.TestCase):
    def test_displaced_observed(self):
        r=episode(True,True)
        self.assertTrue(r["success"],r)
        self.assertTrue(r["replanned"])
    def test_displaced_unobserved(self):
        self.assertFalse(episode(True,False)["success"])
    def test_stationary(self):
        self.assertTrue(episode(False,True)["success"])


if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("--test",action="store_true")
    args=a.parse_args()
    if args.test:unittest.main(argv=["experiment_084.py"])
    else:print(json.dumps(benchmark(),indent=2))
