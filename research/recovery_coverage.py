"""OASIS 119–120. Paired two-attempt grasping with complementary recovery masks."""

import argparse
import json
import lzma
import math
import random
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import pybullet as p
from adaptation_115 import Target, estimate_response
from experiment_115_integrated import make_scene
from experiment_116_transport import Transport

ARMS = ("nominal", "opposite", "withheld", "read", "hidden_first")
START = {119: 61500, 120: 71500}
SIGNS = ((1, 1), (-1, -1), (1, 1), (-1, -1), (1, 1), (-1, -1), (1, -1), (-1, 1))
N_BLOCKS = 16


def generate(experiment, block, index, development=False):
    """Pre-generate all exogenous dynamics separately from the controllers."""
    seed = (59500 if development else START[experiment]) + 8 * block + index
    rng = random.Random(seed + 110000)
    pre, post = SIGNS[index]
    base = make_scene(seed, "visible", True)
    hard = experiment == 120
    travel = rng.uniform(0.043, 0.058)
    gain = rng.uniform(0.60, 1.20) if hard else 1.0
    ratio = rng.uniform(0.78, 1.22) if hard else 1.0
    scene = replace(
        base,
        lane=base.channel,
        early=False,
        travel=travel,
        gear=post * gain * ratio,
        cylinder=not hard or rng.random() < 0.5,
    )
    return scene, {
        "experiment": experiment,
        "block": block,
        "index": index,
        "initial_gain": pre * gain,
        "return_scale": rng.uniform(0.80, 1.0) if hard else 1.0,
        "x_offset": rng.uniform(-0.012, 0.012) if hard else 0.0,
        "noise": 0.002 if hard else 0.0,
    }


def design(experiment, blocks=N_BLOCKS, development=False):
    for block in range(blocks):
        for index in range(8):
            scene, meta = generate(experiment, block, index, development)
            for arm in ARMS:
                for side in (-1, 1):
                    yield scene, meta, arm, side


def decide(arm, side, anchor, peak, travel):
    """No object positions, true gains or engine state enter the policy."""
    if arm not in ARMS or side not in (-1, 1):
        raise ValueError("invalid treatment")
    if arm != "read" and peak is not None:
        raise ValueError("readout exposed to a control")
    if anchor is None:
        return None
    gain = 1.0
    if arm == "opposite":
        gain = -1.0
    elif arm == "hidden_first":
        gain = -side
    elif arm == "read":
        measured = estimate_response(anchor, peak)
        if measured is not None:
            gain = measured
    return anchor.shifted(gain * travel)


class SceneRunner(Transport):
    def __init__(self, scene, meta):
        self.meta = meta
        super().__init__(scene, 3, "gear")

    def location(self, lane, dx=0.0):
        return super().location(lane, dx + self.meta["x_offset"])

    def drive(self, distance, is_probe):
        if is_probe:
            # Inherited drive multiplies by the task gain. Cancel it only for
            # the two legs of the diagnostic pulse.
            if distance < 0:
                distance *= self.meta["return_scale"]
            distance *= self.meta["initial_gain"] / self.s.gear
        super().drive(distance, is_probe)

    def observe(self, slot, side=0):
        if self.remaining < 1:
            raise RuntimeError("observation limit")
        self.remaining -= 1
        w = 240
        _, _, rgba, d, _ = p.getCameraImage(
            w,
            w,
            self.view,
            self.proj,
            renderer=p.ER_TINY_RENDERER,
            flags=p.ER_NO_SEGMENTATION_MASK,
        )
        rgb = np.asarray(rgba).reshape(w, w, 4).astype(np.int16)
        depth = np.asarray(d).reshape(w, w)
        r, g, b = rgb[:, :, :3].transpose(2, 0, 1)
        mask = (r > 80) & (r > 2 * g) & (r > 2 * b) & (depth < 1)
        # Crop image columns. No simulator pose is used for visibility.
        left = int(mask[:, :120].sum())
        right = int(mask[:, 120:].sum())
        if side < 0:
            mask[:, 120:] = False
        elif side > 0:
            mask[:, :120] = False
        ys, xs = np.where(mask)
        result = None
        if len(xs) >= 10:
            uv = np.stack(
                [
                    2 * (xs + 0.5) / w - 1,
                    1 - 2 * (ys + 0.5) / w,
                    2 * depth[ys, xs] - 1,
                    np.ones(len(xs)),
                ]
            )
            pts = self.inv @ uv
            xyz = np.median(pts[:3] / pts[3], axis=1)
            rng = random.Random(self.s.seed * 10 + slot)
            result = Target(
                float(xyz[0]) + rng.gauss(0, self.meta["noise"]),
                float(xyz[1]) + rng.gauss(0, self.meta["noise"]),
                float(xyz[2]),
            )
        self.history.append(
            [self.clock, slot, left, right, None if result is None else asdict(result)]
        )
        return result


def run(job, engine=SceneRunner):
    scene, meta, arm, side = job
    cid = p.connect(p.DIRECT)
    try:
        env = engine(scene, meta)
        anchor = env.observe(0)
        env.approach(anchor)
        pulse = arm in ("read", "withheld")
        if pulse:
            env.drive(0.030, True)
        else:
            env.step(168)
        peak = env.observe(1)
        if pulse:
            env.drive(-0.030, True)
        else:
            env.step(168)
        env.step(336)
        guess = decide(arm, side, anchor, peak if arm == "read" else None, scene.travel)
        env.execute_command()
        env.wait_for_confirmation()
        # Ground truth only for validation. Never passed to decide or retry.
        xy = env.after_xy
        first = guess
        release = 0
        attempts = []
        for attempt in (1, 2):
            if guess is None:
                break
            attempts.append([env.clock, asdict(guess)])
            opening = env.grasp(guess)
            if 0.012 < opening < 0.067:
                env.place(guess)
                release = attempt
                break
            if attempt == 1:
                env.clear()
                guess = env.observe(2, side)
        score = env.score()
        return {
            "scene": asdict(scene),
            "meta": meta,
            "arm": arm,
            "side": side,
            "pulse": pulse,
            "release": release,
            "attempted": attempts,
            "first_error": None if first is None else math.dist([first.x, first.y], xy),
            "stable": score["success"],
            "maxima": score["maxima"],
            "steps": score["steps"],
            "frames": 3 - env.remaining,
            "motion": env.motion,
            "xy": xy,
            "history": env.history,
        }
    finally:
        p.disconnect(cid)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("experiment", type=int, choices=START)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--blocks", type=int, default=N_BLOCKS)
    parser.add_argument("--development", action="store_true")
    args = parser.parse_args()
    if args.blocks < 1:
        parser.error("positive block count required")
    jobs = design(args.experiment, args.blocks, args.development)
    with lzma.open(args.trace, "xt") as f, ProcessPoolExecutor(args.workers) as pool:
        for row in pool.map(run, jobs):
            print(json.dumps(row, allow_nan=False, separators=(",", ":")), file=f)
