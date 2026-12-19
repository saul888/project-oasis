"""Experiment 087: brake-duration ablation for settled physical placement.

Tests the release controller at different dwell times. These are correlated
deterministic simulations, not independent random-world trials.
"""
import argparse
import json
import unittest
from experiment_086_braked_release import episode


def evaluate():
    cases=[]
    for displaced in (False,True):
        for steps in (0,5,15,30,60,120):
            r=episode(displaced=displaced,observe=True,brake_steps=steps)
            cases.append({"displaced":displaced,"brake_steps":steps,
                          "settled":r["settled"],"grasp":r["grasp"],
                          "pre_release_velocity":r.get("pre_release_velocity"),
                          "final":r.get("final")})
    return {"experiment":"087","cases":cases,
        "limitations":["Only one deterministic geometry and destination",
                       "Braking time is chosen by sweep, not autonomously",
                       "Scripted kinematic grasp, not an articulated arm",
                       "Repeated runs share identical initial conditions"]}


class Tests(unittest.TestCase):
    def test_expected_case_count(self):
        r=evaluate()
        self.assertEqual(len(r["cases"]),12)
    def test_baseline_failure_and_long_dwell(self):
        r=evaluate()
        for displaced in (False,True):
            subset={x["brake_steps"]:x for x in r["cases"] if x["displaced"]==displaced}
            self.assertFalse(subset[0]["settled"])
            self.assertTrue(subset[120]["settled"])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--test",action="store_true")
    args=parser.parse_args()
    if args.test:unittest.main(argv=["experiment_087.py"])
    else:print(json.dumps(evaluate(),indent=2))
