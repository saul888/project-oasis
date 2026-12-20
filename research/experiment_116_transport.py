"""OASIS 116. Factorial check of synchronized fingers and controlled withdrawal."""

import argparse
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pybullet as p
from adaptation_115 import Command, plan
from experiment_115_integrated import DROP, SURFACE, Bench, Interface, jobs

VARIANTS = ("original", "withdraw", "gear_withdraw", "gear")


class Transport(Bench):
    """Preserve the 115 controller. Contact measurements are evaluator-only."""

    def __init__(self, scene, budget, variant):
        if variant not in VARIANTS:
            raise ValueError(variant)
        super().__init__(scene, budget)
        self.variant = variant
        self.touch_ticks = 0
        self.open_speed = None
        if variant in ("gear", "gear_withdraw"):
            # The Panda URDF specifies a mimic joint. Couple only the two
            # prismatic fingers, never the object or a support.
            joint = p.createConstraint(
                self.arm, 9, self.arm, 10, p.JOINT_GEAR, [1, 0, 0], [0, 0, 0], [0, 0, 0]
            )
            p.changeConstraint(joint, gearRatio=-1, erp=0.1, maxForce=50)

    def retreat(self):
        # Identical target and duration to 115. Separate commanded motion from
        # logging physical contacts so the latter cannot steer the controller.
        joints = list(range(7))
        start = [v[0] for v in p.getJointStates(self.arm, joints)]
        end = p.calculateInverseKinematics(
            self.arm,
            11,
            [*DROP, 0.30],
            self.down,
            maxNumIterations=300,
            residualThreshold=1e-5,
        )
        ramp = 192 if self.variant in ("withdraw", "gear_withdraw") else 1
        for tick in range(1, 241):
            if tick == 1 or (ramp > 1 and tick % 2 == 0 and tick <= ramp):
                u = min(1.0, tick / ramp)
                fraction = u**3 * (10 - 15 * u + 6 * u * u)
                desired = (
                    list(end[:7])
                    if ramp == 1
                    else [a + fraction * (b - a) for a, b in zip(start, end)]
                )
                p.setJointMotorControlArray(
                    self.arm,
                    joints,
                    p.POSITION_CONTROL,
                    targetPositions=desired,
                    forces=[87] * 4 + [12] * 3,
                )
            self.step(1)
            contacts = p.getContactPoints(self.arm, self.obj)
            self.touch_ticks += int(any(c[9] > 0 for c in contacts))

    def place(self, target):
        self.move(*DROP, 0.30, 300)
        self.move(*DROP, SURFACE + 0.5 * (target.top - SURFACE) + 0.012, 240)
        self.fingers(0.04)
        self.released = True
        self.step(180)
        self.open_speed = [math.hypot(*v) for v in p.getBaseVelocity(self.obj)]
        self.retreat()


def run(job):
    scene, budget, policy, variant = job
    cid = p.connect(p.DIRECT)
    try:
        bench = Transport(scene, budget, variant)
        decision = plan(policy, Command(scene.channel, scene.travel), Interface(bench))
        score = bench.score()
        if decision["grasped"] and not score["success"]:
            decision["reason"] = "unstable_or_misplaced"
        for key in ("forecast", "first_guess"):
            pos = decision[key]
            score[key + "_error"] = (
                None if pos is None else math.dist(pos, bench.after_xy)
            )
        return {
            "scene": vars(scene),
            "budget": budget,
            "policy": policy,
            "variant": variant,
            "touch_ticks": bench.touch_ticks,
            "open_speed": bench.open_speed,
            **decision,
            **score,
        }
    finally:
        p.disconnect(cid)


def design(start, blocks):
    for scene, budget, policy in jobs(start, blocks, True):
        variants = VARIANTS if budget == 8 and policy == "adaptive" else ("gear",)
        for variant in variants:
            yield scene, budget, policy, variant


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=int, default=31500)
    parser.add_argument("--blocks", type=int, default=8)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.blocks < 1:
        parser.error("blocks must be positive")
    with args.out.open("x") as f, ProcessPoolExecutor(args.workers) as pool:
        for row in pool.map(run, design(args.start, args.blocks)):
            print(
                json.dumps(row, allow_nan=False, separators=(",", ":")),
                file=f,
                flush=True,
            )
