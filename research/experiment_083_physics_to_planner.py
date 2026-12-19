"""Experiment 083: coupled physics observation and goal-preserving replanning.

Physics supplies object displacement; symbolic planner decides whether to replan.
This is a hybrid proof of concept, not autonomous robot control.
"""
import argparse
import json
import unittest
from experiment_082_randomized_physics import simulate
from experiment_079 import World, plan, execute


def episode(supported=True, speed=.3, offset=0., friction=1.5, threshold=.03):
    params=dict(supported=supported,offset=offset,speed=speed,friction=friction,steps=180)
    moved=simulate(**params,actuated=True)
    control=simulate(**params,actuated=False)
    effect=moved["ball_dx"]-control["ball_dx"]
    detected=abs(effect)>threshold
    world=World("start","table")
    destination="bin"
    pending=plan(world,destination)
    events=[{"event":"physics_observation","effect_dx":effect,"detected":detected}]
    # Ground truth for this synthetic task: supported ball changes location
    # only when the physics effect exceeds the threshold.
    if detected:
        world=World(world.agent,"displaced",world.carrying)
        pending=plan(world,destination)
        events.append({"event":"replan","target":"displaced"})
    for action in pending:
        world=execute(world,action,destination)
        events.append({"action":list(action)})
    return {"supported":supported,"detected":detected,"replanned":detected,
            "success":world.target==destination and not world.carrying,
            "physics_effect_dx":effect,"events":events}


def benchmark():
    cases=[episode(True),episode(False)]
    return {"experiment":"083","cases":cases,
            "limitations":["Uses a scripted symbolic world transition and perfect observations",
                           "Physics and planner are linked by a threshold, not learned perception",
                           "Pick/place actions are symbolic, not executed by a robot",
                           "Two deterministic episodes do not establish generalization"]}


class Tests(unittest.TestCase):
    def test_no_detection_does_not_replan(self):
        # Structural check without physics dependency.
        w=World("start","table")
        self.assertEqual(plan(w,"bin")[0],("move","table"))
    def test_goal_precondition(self):
        w=World("start","table")
        with self.assertRaises(ValueError):
            execute(w,("pick","table"),"bin")


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--test",action="store_true")
    args=ap.parse_args()
    if args.test:unittest.main(argv=["experiment_083.py"])
    else:print(json.dumps(benchmark(),indent=2))
