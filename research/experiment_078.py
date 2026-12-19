"""Experiment 078: PyBullet contact-mediated causal discovery.
Requires: pip install pybullet
Run: python research/experiment_078.py --trials 20
"""
import argparse
import json
import unittest

def trial(intervene, on_platform, steps=120):
    import pybullet as p
    cid = p.connect(p.DIRECT)
    try:
        p.setGravity(0, 0, -9.81, physicsClientId=cid)
        p.setTimeStep(1/240, physicsClientId=cid)
        ground = p.createCollisionShape(p.GEOM_BOX, halfExtents=[3,3,.05], physicsClientId=cid)
        p.createMultiBody(0, ground, basePosition=[0,0,-.05], physicsClientId=cid)
        top = p.createCollisionShape(p.GEOM_BOX, halfExtents=[.45,.45,.05], physicsClientId=cid)
        table = p.createMultiBody(0, top, basePosition=[0,0,.55], physicsClientId=cid)
        sphere = p.createCollisionShape(p.GEOM_SPHERE, radius=.08, physicsClientId=cid)
        pos = [0,0,.68] if on_platform else [1.5,0,.08]
        ball = p.createMultiBody(.1, sphere, basePosition=pos, physicsClientId=cid)
        p.changeDynamics(ball, -1, lateralFriction=1., physicsClientId=cid)
        for _ in range(120):
            p.stepSimulation(physicsClientId=cid)
        before = p.getBasePositionAndOrientation(ball, physicsClientId=cid)[0][0]
        for i in range(steps):
            if intervene:
                p.resetBasePositionAndOrientation(table, [(i+1)*.002,0,.55], [0,0,0,1], physicsClientId=cid)
            p.stepSimulation(physicsClientId=cid)
        after = p.getBasePositionAndOrientation(ball, physicsClientId=cid)[0][0]
        return after-before
    finally:
        p.disconnect(cid)

def benchmark(trials=20, threshold=.03):
    if trials < 1 or threshold < 0:
        raise ValueError("invalid trials or threshold")
    rows = []
    for i in range(trials):
        for on_platform in (True, False):
            intervention_dx = trial(True, on_platform)
            control_dx = trial(False, on_platform)
            effect = intervention_dx-control_dx
            rows.append(dict(trial=i, on_platform=on_platform, intervention_dx=intervention_dx,
                             control_dx=control_dx, effect_dx=effect, detected=abs(effect)>threshold))
    tp = sum(r["detected"] for r in rows if r["on_platform"])
    fp = sum(r["detected"] for r in rows if not r["on_platform"])
    return dict(experiment="078", engine="PyBullet DIRECT", trials_per_condition=trials,
                threshold=threshold, tp=tp, fn=trials-tp, fp=fp, tn=trials-fp, rows=rows,
                limitations=["Single geometry, no vision or robot planner",
                             "Platform is repositioned rather than actuated",
                             "No general causal identification or task success"])

class Tests(unittest.TestCase):
    def test_bad_trials(self):
        with self.assertRaises(ValueError): benchmark(trials=0)
    def test_bad_threshold(self):
        with self.assertRaises(ValueError): benchmark(threshold=-1)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=20)
    ap.add_argument("--threshold", type=float, default=.03)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        unittest.main(argv=["experiment_078.py"])
    else:
        print(json.dumps(benchmark(a.trials, a.threshold), indent=2))
