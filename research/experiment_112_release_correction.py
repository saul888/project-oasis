"""Experiment 088: feedback-based release instead of fixed braking delay.

The controller samples measured object velocity while holding at the target,
and releases when speed is below a threshold for consecutive frames.
Scripted constraint grasp and perfect sensing remain explicit limitations.
"""
import argparse
import json
import math
import unittest
import pybullet as p


def episode(displaced=True, observe=True, speed_threshold=.07,
            consecutive=3, max_brake_steps=120, settle_steps=480):
    if speed_threshold<=0 or consecutive<1 or max_brake_steps<1:
        raise ValueError("invalid release controller parameters")
    cid=p.connect(p.DIRECT)
    try:
        p.setGravity(0,0,-9.81,physicsClientId=cid)
        p.setTimeStep(1/240,physicsClientId=cid)
        floor=p.createCollisionShape(p.GEOM_BOX,halfExtents=[3,3,.05],physicsClientId=cid)
        p.createMultiBody(0,floor,basePosition=[0,0,-.05],physicsClientId=cid)
        sphere=p.createCollisionShape(p.GEOM_SPHERE,radius=.05,physicsClientId=cid)
        ball=p.createMultiBody(.1,sphere,basePosition=[0,0,.05],physicsClientId=cid)
        grip=p.createMultiBody(0,-1,basePosition=[0,0,.4],physicsClientId=cid)
        for _ in range(100):p.stepSimulation(physicsClientId=cid)
        original=p.getBasePositionAndOrientation(ball,physicsClientId=cid)[0]
        if displaced:
            p.resetBasePositionAndOrientation(ball,[.4,0,.05],[0,0,0,1],physicsClientId=cid)
            p.resetBaseVelocity(ball,[0,0,0],[0,0,0],physicsClientId=cid)
            for _ in range(30):p.stepSimulation(physicsClientId=cid)
        actual=p.getBasePositionAndOrientation(ball,physicsClientId=cid)[0]
        observed=actual if observe else original
        replanned=math.dist(observed,original)>.1
        if math.dist(observed,actual)>.07:
            return {"grasp":False,"released":False,"settled":False,
                    "replanned":replanned,"reason":"stale_target"}
        p.resetBasePositionAndOrientation(grip,observed,[0,0,0,1],physicsClientId=cid)
        constraint=p.createConstraint(grip,-1,ball,-1,p.JOINT_FIXED,
            [0,0,0],[0,0,0],[0,0,0],physicsClientId=cid)
        goal=[-.4,0,.35]
        for i in range(120):
            f=(i+1)/120
            pos=[observed[k]*(1-f)+goal[k]*f for k in range(3)]
            p.resetBasePositionAndOrientation(grip,pos,[0,0,0,1],physicsClientId=cid)
            p.stepSimulation(physicsClientId=cid)
        streak=0
        trace=[]
        released=False
        for step in range(1,max_brake_steps+1):
            p.resetBasePositionAndOrientation(grip,goal,[0,0,0,1],physicsClientId=cid)
            p.stepSimulation(physicsClientId=cid)
            velocity=p.getBaseVelocity(ball,physicsClientId=cid)[0]
            speed=math.sqrt(sum(v*v for v in velocity))
            trace.append(speed)
            streak=streak+1 if speed<=speed_threshold else 0
            if streak>=consecutive:
                released=True
                break
        if not released:
            # Hold until simulation teardown; do not command release.
            retained=p.getConstraintInfo(constraint,physicsClientId=cid) is not None
            return {"grasp":True,"released":False,"settled":False,
                    "replanned":replanned,"brake_steps":max_brake_steps,
                    "reason":"release_safety_timeout","constraint_retained":retained,"speed_trace":trace}
        p.removeConstraint(constraint,physicsClientId=cid)
        for _ in range(settle_steps):p.stepSimulation(physicsClientId=cid)
        final=p.getBasePositionAndOrientation(ball,physicsClientId=cid)[0]
        v=p.getBaseVelocity(ball,physicsClientId=cid)[0]
        settled=(math.hypot(final[0]+.4,final[1])<.12
                 and abs(final[2]-.05)<.03
                 and math.sqrt(sum(x*x for x in v))<.1)
        return {"grasp":True,"released":True,"settled":settled,
                "replanned":replanned,"brake_steps":len(trace),
                "speed_at_release":trace[-1],"final":list(final),
                "speed_trace":trace}
    finally:p.disconnect(cid)


def benchmark():
    return {"experiment":"088","cases":{
        "displaced_feedback":episode(True,True),
        "stationary_feedback":episode(False,True),
        "stale_observation":episode(True,False),
        "timeout_control":episode(True,True,speed_threshold=1e-12,max_brake_steps=5)},
        "limitations":["Perfect position and velocity state observations",
                       "Fixed constraint instead of articulated grasp",
                       "Single deterministic geometry and destination",
                       "Feedback threshold manually chosen, not learned"]}


class Tests(unittest.TestCase):
    def test_invalid(self):
        with self.assertRaises(ValueError):episode(speed_threshold=0)
    def test_stale_target(self):
        self.assertFalse(episode(True,False)["grasp"])
    def test_timeout_does_not_release(self):
        r=episode(True,True,speed_threshold=1e-12,max_brake_steps=5)
        self.assertFalse(r["released"])
        self.assertTrue(r["constraint_retained"])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--test",action="store_true")
    args=parser.parse_args()
    if args.test:unittest.main(argv=["experiment_088.py"])
    else:print(json.dumps(benchmark(),indent=2))
