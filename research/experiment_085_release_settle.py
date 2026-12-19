"""Experiment 085: test whether Experiment 084 really places an object.

A fixed-constraint grasp is released above a ground plane. We distinguish
instantaneous proximity from sustained placement after settling.
"""
import argparse
import json
import math
import unittest
import pybullet as p


def episode(displaced=True, observe=True, settle_steps=480):
    if settle_steps < 0:
        raise ValueError("settle_steps must be nonnegative")
    cid = p.connect(p.DIRECT)
    try:
        p.setGravity(0, 0, -9.81, physicsClientId=cid)
        p.setTimeStep(1/240, physicsClientId=cid)
        floor_shape = p.createCollisionShape(p.GEOM_BOX, halfExtents=[3, 3, .05], physicsClientId=cid)
        p.createMultiBody(0, floor_shape, basePosition=[0, 0, -.05], physicsClientId=cid)
        sphere_shape = p.createCollisionShape(p.GEOM_SPHERE, radius=.05, physicsClientId=cid)
        ball = p.createMultiBody(.1, sphere_shape, basePosition=[0, 0, .05], physicsClientId=cid)
        frame = p.createMultiBody(0, -1, basePosition=[0, 0, .4], physicsClientId=cid)
        for _ in range(100):
            p.stepSimulation(physicsClientId=cid)
        initial = p.getBasePositionAndOrientation(ball, physicsClientId=cid)[0]
        if displaced:
            p.resetBasePositionAndOrientation(ball, [.4, 0, .05], [0, 0, 0, 1], physicsClientId=cid)
            p.resetBaseVelocity(ball, [0, 0, 0], [0, 0, 0], physicsClientId=cid)
            for _ in range(30):
                p.stepSimulation(physicsClientId=cid)
        actual = p.getBasePositionAndOrientation(ball, physicsClientId=cid)[0]
        observed = actual if observe else initial
        replan = math.dist(observed, initial) > .1
        if math.dist(observed, actual) > .07:
            return {"grasp_success": False, "released": False, "settled_success": False,
                    "replanned": replan, "reason": "stale_observation"}
        p.resetBasePositionAndOrientation(frame, observed, [0, 0, 0, 1], physicsClientId=cid)
        constraint = p.createConstraint(frame, -1, ball, -1, p.JOINT_FIXED,
            [0, 0, 0], [0, 0, 0], [0, 0, 0], physicsClientId=cid)
        release = [-.4, 0, .35]
        for i in range(120):
            f = (i+1)/120
            pose = [observed[k]*(1-f)+release[k]*f for k in range(3)]
            p.resetBasePositionAndOrientation(frame, pose, [0, 0, 0, 1], physicsClientId=cid)
            p.stepSimulation(physicsClientId=cid)
        at_release = p.getBasePositionAndOrientation(ball, physicsClientId=cid)[0]
        p.removeConstraint(constraint, physicsClientId=cid)
        for _ in range(settle_steps):
            p.stepSimulation(physicsClientId=cid)
        final = p.getBasePositionAndOrientation(ball, physicsClientId=cid)[0]
        velocity = p.getBaseVelocity(ball, physicsClientId=cid)[0]
        # Ground-level target region, not elevated release waypoint.
        settled = (math.hypot(final[0]+.4, final[1]) < .12
                   and abs(final[2]-.05) < .03
                   and math.sqrt(sum(v*v for v in velocity)) < .1)
        return {"grasp_success": True, "released": True, "replanned": replan,
                "at_release": list(at_release), "final": list(final),
                "velocity": list(velocity), "settled_success": settled}
    finally:
        p.disconnect(cid)


def benchmark():
    return {"experiment": "085", "cases": {
        "observed_displaced": episode(True, True),
        "unobserved_displaced": episode(True, False),
        "stationary": episode(False, True)},
        "limitations": ["Kinematic grasp, not articulated robot manipulation",
                        "Perfect object location in observed condition",
                        "Unobstructed floor, no receptacle or obstacles",
                        "Single deterministic scene per condition"]}


class Tests(unittest.TestCase):
    def test_negative_steps(self):
        with self.assertRaises(ValueError):
            episode(settle_steps=-1)
    def test_stale_observation_fails(self):
        self.assertFalse(episode(True, False)["grasp_success"])
    def test_observed_replans(self):
        self.assertTrue(episode(True, True)["replanned"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        unittest.main(argv=["experiment_085.py"])
    else:
        print(json.dumps(benchmark(), indent=2))
