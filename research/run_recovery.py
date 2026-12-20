"""Run a single OASIS simulation with a guarded second grasp.

The 115–118 benchmarks retain the simulated alternate-endpoint comparator.
This demo instead stops when a missed grasp has no fresh recovery observation.
"""

import argparse
import json

import pybullet as p
from adaptation_115 import Command, plan
from experiment_115_integrated import Interface, make_scene
from experiment_118_view import MODES, DualView


class NoRecoveryView(Exception):
    """An empty grasp could not be followed by a fresh target observation."""


class GuardedInterface(Interface):
    def __init__(self, bench):
        super().__init__(bench)
        self._look = self.look
        self.look = self.guarded_look

    def guarded_look(self, label):
        target = self._look(label)
        if label == "recovery" and target is None:
            raise NoRecoveryView
        return target


def demonstrate(seed, case, mode, policy):
    scene = make_scene(seed, case, True)
    shutter = {"late": "covered", "reverse": "both_missing"}[case]
    cid = p.connect(p.DIRECT)
    try:
        bench = DualView(scene, 8, (shutter, mode))
        try:
            decision = plan(
                policy, Command(scene.channel, scene.travel), GuardedInterface(bench)
            )
            action = decision["reason"]
        except NoRecoveryView:
            action = "stopped_no_recovery_view"
        score = bench.score()
        return {
            "seed": seed,
            "case": case,
            "view": mode,
            "policy": policy,
            "action": action,
            "attempts": score["attempts"],
            "frames": score["frames"],
            "camera_switches": bench.camera_switches,
            "probes": score["probes"],
            "stable_placement_by_simulator": score["success"],
            "observations": score["history"],
        }
    finally:
        p.disconnect(cid)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=51500)
    parser.add_argument("--case", choices=("late", "reverse"), default="late")
    parser.add_argument("--view", choices=MODES, default="independent")
    parser.add_argument(
        "--policy", choices=("adaptive", "geometry_retry"), default="adaptive"
    )
    args = parser.parse_args()
    print(
        json.dumps(demonstrate(args.seed, args.case, args.view, args.policy), indent=2)
    )
