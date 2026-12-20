"""OASIS 115. Articulated, vision-guided pick and place on actuated supports.

Run from the repository root. Each worker owns one DIRECT physics connection.
"""

import argparse
import json
import math
import random
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pybullet as p
import pybullet_data
from adaptation_115 import POLICIES, PROBE, Command, Target, plan

LANES = (-0.105, 0.105)
SURFACE = 0.10
DROP = (0.48, -0.323)
CASES = (
    "visible",
    "covered",
    "rewired",
    "independent",
    "intermittent",
    "switched",
    "late",
    "small",
    "partial",
    "reverse",
    "redirect",
    "unchanged",
)
LIMIT = 6000


@dataclass(frozen=True)
class Scene:
    seed: int
    case: str
    channel: int
    lane: int
    offset: float
    travel: float
    half: float
    mass: float
    friction: float
    width: float
    cylinder: bool
    early: bool
    late_step: int
    gear: float


def make_scene(seed, case, heldout):
    if case not in CASES:
        raise ValueError(case)
    rng = random.Random(seed)
    channel = rng.randrange(2)
    # Balance which lane carries the target independently of the command.
    lane = channel if case in ("partial", "reverse") else rng.randrange(2)
    return Scene(
        seed,
        case,
        channel,
        lane,
        rng.uniform(-0.023, 0.023),
        rng.choice((-1, 1)) * (0.006 if case == "small" else rng.uniform(0.043, 0.060)),
        rng.uniform(0.017, 0.023),
        rng.uniform(0.04, 0.08),
        rng.uniform(0.65, 1.25),
        rng.uniform(0.082, 0.104) if heldout else 0.12,
        heldout,
        False if case == "unchanged" else bool(rng.randrange(2)),
        rng.randrange(36, 132),
        rng.uniform(0.38, 0.62)
        if case == "partial"
        else rng.uniform(-1.05, -0.78)
        if case == "reverse"
        else 1.0,
    )


class Bench:
    """Simulator, measurement adapter, and evaluator. The policy uses only methods
    of the action interface below. Calls to object state are confined to scoring.
    """

    def __init__(self, scene, budget):
        self.s, self.remaining = scene, budget
        self.clock = self.probes = self.failed = self.attempts = 0
        self.history = []
        self.stages = {}
        self.motion = []
        self.covered = False
        self.after_xy = None
        self.released = False
        p.setAdditionalSearchPath(pybullet_data.getDataPath())
        p.setGravity(0, 0, -9.81)
        p.setTimeStep(1 / 240)
        p.loadURDF("plane.urdf")
        self.arm = p.loadURDF("franka_panda/panda.urdf", useFixedBase=True)
        self.down = p.getQuaternionFromEuler([math.pi, 0, 0])
        for i, value in enumerate([0, -0.5, 0, -2.4, 0, 2, 0.8]):
            p.resetJointState(self.arm, i, value)
        for i in (9, 10):
            p.resetJointState(self.arm, i, 0.04)
            p.changeDynamics(self.arm, i, lateralFriction=1.5)
        self.trays = [self.tray(y) for y in LANES]
        pad = p.createCollisionShape(p.GEOM_BOX, halfExtents=[0.105, 0.086, 0.05])
        p.createMultiBody(0, pad, basePosition=[*DROP, 0.05])
        h = scene.half
        kind = p.GEOM_CYLINDER if scene.cylinder else p.GEOM_BOX
        shape = p.createCollisionShape(
            kind,
            **(
                {"radius": h, "height": 2 * h}
                if scene.cylinder
                else {"halfExtents": [h] * 3}
            ),
        )
        visual = p.createVisualShape(
            kind,
            rgbaColor=[1, 0.02, 0.02, 1],
            **(
                {"radius": h, "length": 2 * h}
                if scene.cylinder
                else {"halfExtents": [h] * 3}
            ),
        )
        self.obj = p.createMultiBody(
            scene.mass, shape, visual, self.location(scene.lane ^ scene.early)
        )
        p.changeDynamics(self.obj, -1, lateralFriction=scene.friction)
        self.fingers(0.04)
        self.clear()
        self.view = p.computeViewMatrix([0.47, 0, 0.93], [0.47, 0, 0], [0, 1, 0])
        self.proj = p.computeProjectionMatrixFOV(54, 1, 0.02, 2)
        self.inv = np.linalg.inv(
            np.reshape(self.proj, (4, 4), order="F")
            @ np.reshape(self.view, (4, 4), order="F")
        )

    def location(self, lane, dx=0.0):
        return [0.47 + dx, LANES[lane] + self.s.offset, SURFACE + self.s.half + 0.001]

    def tray(self, y):
        half = [self.s.width, 0.079, 0.025]
        geom = p.createCollisionShape(p.GEOM_BOX, halfExtents=half)
        visual = p.createVisualShape(
            p.GEOM_BOX, halfExtents=half, rgbaColor=[0.3, 0.4, 0.6, 1]
        )
        body = p.createMultiBody(
            baseMass=0,
            basePosition=[0.47, y, 0.025],
            linkMasses=[2],
            linkCollisionShapeIndices=[geom],
            linkVisualShapeIndices=[visual],
            linkPositions=[[0, 0, 0.05]],
            linkOrientations=[[0, 0, 0, 1]],
            linkInertialFramePositions=[[0, 0, 0]],
            linkInertialFrameOrientations=[[0, 0, 0, 1]],
            linkParentIndices=[0],
            linkJointTypes=[p.JOINT_PRISMATIC],
            linkJointAxis=[[1, 0, 0]],
        )
        p.setJointMotorControl2(
            body, 0, p.VELOCITY_CONTROL, targetVelocity=0, force=100
        )
        return body

    def step(self, n):
        if self.clock + n > LIMIT:
            raise RuntimeError("step limit")
        self.clock += n
        for _ in range(n):
            p.stepSimulation()

    def fingers(self, width):
        p.setJointMotorControlArray(
            self.arm,
            [9, 10],
            p.POSITION_CONTROL,
            targetPositions=[width] * 2,
            forces=[30] * 2,
        )

    def move(self, x, y, z, steps=180):
        q = p.calculateInverseKinematics(
            self.arm,
            11,
            [x, y, z],
            self.down,
            maxNumIterations=300,
            residualThreshold=1e-5,
        )
        p.setJointMotorControlArray(
            self.arm,
            list(range(7)),
            p.POSITION_CONTROL,
            targetPositions=q[:7],
            forces=[87] * 4 + [12] * 3,
        )
        self.step(steps)

    def clear(self):
        self.fingers(0.04)
        self.move(0.29, -0.31, 0.38, 240)

    def external_move(self, lane, dx=0.0):
        # Simulated human relocation, before closure. Never used to grasp or place.
        p.resetBasePositionAndOrientation(
            self.obj, self.location(lane, dx), [0, 0, 0, 1]
        )
        p.resetBaseVelocity(self.obj, [0] * 3, [0] * 3)
        self.motion.append([self.clock, "external", lane])

    def approach(self, target):
        self.move(target.x if target else 0.47, target.y if target else 0, 0.31, 120)
        if self.s.early:
            self.external_move(self.s.lane)
        self.clear()

    def look(self, label):
        if not self.remaining:
            raise RuntimeError("frame budget")
        self.remaining -= 1
        w = 240
        _, _, rgba, depth, _ = p.getCameraImage(
            w,
            w,
            self.view,
            self.proj,
            renderer=p.ER_TINY_RENDERER,
            flags=p.ER_NO_SEGMENTATION_MASK,
        )
        rgb = np.asarray(rgba).reshape(w, w, 4).astype(np.int16)
        depth = np.asarray(depth).reshape(w, w)
        # A shutter masks both RGB and depth across the work area. Failures
        # depend on a shared physics slot, never on the order of camera calls.
        shutter = self.covered or (
            self.s.case == "intermittent" and 600 < self.clock <= 936
        )
        if shutter:
            rgb[:] = 0
            depth[:] = 1.0
        r, g, b = rgb[:, :, :3].transpose(2, 0, 1)
        ys, xs = np.where((r > 80) & (r > 2 * g) & (r > 2 * b) & (depth < 1))
        target = None
        if len(xs) >= 10:
            clip = np.stack(
                [
                    2 * (xs + 0.5) / w - 1,
                    1 - 2 * (ys + 0.5) / w,
                    2 * depth[ys, xs] - 1,
                    np.ones(len(xs)),
                ]
            )
            points = self.inv @ clip
            target = Target(*map(float, np.median(points[:3] / points[3], axis=1)))
        else:
            self.failed += 1
        self.history.append(
            [self.clock, label, None if target is None else asdict(target)]
        )
        return target

    def drive(self, distance, is_probe):
        # Hidden channel mapping. No target identity or lane is returned.
        reverse = self.s.case in ("rewired", "intermittent") or (
            self.s.case == "switched" and not is_probe
        )
        lane = self.s.channel ^ reverse
        if self.s.case == "independent":
            lane = 1 - self.s.lane  # occupied surface is disconnected
        if self.s.case == "unchanged":
            lane = 1 - self.s.lane
        distance *= self.s.gear
        body = self.trays[lane]
        self.motion.append([self.clock, "drive", lane, distance])
        p.setJointMotorControl2(
            body, 0, p.VELOCITY_CONTROL, targetVelocity=distance * 2, force=100
        )
        self.step(120)
        p.setJointMotorControl2(
            body, 0, p.VELOCITY_CONTROL, targetVelocity=0, force=100
        )
        self.step(48)

    def probe(self, slot, active):
        if not active:
            self.step(336)
            return None
        self.probes += 1
        self.drive(PROBE, True)
        seen = self.look(f"probe{slot}")
        self.drive(-PROBE, True)
        return seen

    def execute_command(self):
        self.drive(self.s.travel, False)
        self.covered = self.s.case in (
            "covered",
            "rewired",
            "independent",
            "intermittent",
            "switched",
            "partial",
            "reverse",
        )
        if self.s.case == "redirect":
            self.external_move(
                1 - self.s.lane, self.s.travel if self.s.channel != self.s.lane else 0
            )
        self.after_xy = p.getBasePositionAndOrientation(self.obj)[0][
            :2
        ]  # evaluator only

    def wait_for_confirmation(self):
        self.step(48)

    def grasp(self, target):
        self.attempts += 1
        x, y = target.x, target.y
        z = SURFACE + 0.5 * (target.top - SURFACE) + 0.005
        if self.attempts == 1:
            self.stages["first_grasp"] = self.clock
        if self.s.case == "late" and self.attempts == 1:
            self.move(x, y, 0.25, self.s.late_step)
            self.external_move(
                1 - self.s.lane, self.s.travel if self.s.channel != self.s.lane else 0
            )
            self.step(180 - self.s.late_step)
        else:
            self.move(x, y, 0.25)
        self.move(x, y, z, 240)
        self.fingers(0)
        self.step(180)
        self.move(x, y, 0.30, 240)
        self.step(60)
        gap = sum(p.getJointState(self.arm, j)[0] for j in (9, 10))
        self.history.append([self.clock, "gap", gap])
        return gap

    def place(self, target):
        self.move(*DROP, 0.30, 300)
        self.move(*DROP, SURFACE + 0.5 * (target.top - SURFACE) + 0.012, 240)
        self.fingers(0.04)
        self.released = True
        self.step(180)
        self.move(*DROP, 0.30, 240)

    def score(self):
        self.step(240)
        samples = []
        for _ in range(6):
            self.step(20)
            pos = p.getBasePositionAndOrientation(self.obj)[0]
            linear, angular = p.getBaseVelocity(self.obj)
            samples.append(
                [
                    math.dist(pos[:2], DROP),
                    abs(pos[2] - SURFACE - self.s.half),
                    math.hypot(*linear),
                    math.hypot(*angular),
                ]
            )
        maxima = [max(v) for v in zip(*samples)]
        stable = all(
            v < threshold for v, threshold in zip(maxima, [0.045, 0.010, 0.01, 0.10])
        )
        return {
            "success": self.released and stable,
            "maxima": maxima,
            "last_position": pos,
            "steps": self.clock,
            "frames": sum(x[1] != "gap" for x in self.history),
            "probes": self.probes,
            "attempts": self.attempts,
            "missing": self.failed,
            "history": self.history,
            "motion": self.motion,
            "stages": self.stages,
            "after_xy": self.after_xy,
        }


class Interface:
    """Explicit boundary between evaluation state and agent operations."""

    def __init__(self, bench):
        self._frames = lambda: bench.remaining
        for name in (
            "look",
            "approach",
            "probe",
            "execute_command",
            "wait_for_confirmation",
            "grasp",
            "place",
            "clear",
        ):
            setattr(self, name, getattr(bench, name))

    @property
    def remaining(self):
        return self._frames()


def trial(job):
    scene, budget, policy = job
    cid = p.connect(p.DIRECT)
    try:
        bench = Bench(scene, budget)
        decision = plan(policy, Command(scene.channel, scene.travel), Interface(bench))
        result = bench.score()
        if decision["grasped"] and not result["success"]:
            decision["reason"] = "unstable_or_misplaced"
        for key in ("forecast", "first_guess"):
            pos = decision[key]
            result[key + "_error"] = (
                None if pos is None else math.dist(pos, bench.after_xy)
            )
        return dict(
            scene=asdict(scene), budget=budget, policy=policy, **decision, **result
        )
    finally:
        p.disconnect(cid)


def jobs(start, blocks, heldout):
    for block in range(blocks):
        for i, case in enumerate(CASES):
            scene = make_scene(start + block * len(CASES) + i, case, heldout)
            for budget in (4, 8):
                for policy in POLICIES:
                    yield scene, budget, policy


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=int, default=11500)
    parser.add_argument("--blocks", type=int, default=1)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--heldout", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.blocks < 1:
        parser.error("blocks must be positive")
    with args.out.open("x") as handle, ProcessPoolExecutor(args.workers) as pool:
        for row in pool.map(trial, jobs(args.start, args.blocks, args.heldout)):
            print(
                json.dumps(row, allow_nan=False, separators=(",", ":")),
                file=handle,
                flush=True,
            )


if __name__ == "__main__":
    main()
