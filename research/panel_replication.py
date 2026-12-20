"""121: explore transfer to a rendered occluder with independent motion draws."""

import argparse
import json
import lzma
import random
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import pybullet as p
from experiment_115_integrated import make_scene
from recovery_coverage import ARMS, SceneRunner, run


def design121(blocks=16, development=False, *, start=81500, experiment=121):
    for i in range(8 * blocks):
        seed = (60500 if development else start) + i
        rng = random.Random(110000 + seed)
        base = make_scene(seed, "visible", True)
        pre = rng.choice([-1, 1])
        post = pre if rng.random() < 0.70 else -pre
        gain = rng.uniform(0.65, 1.15)
        scene = replace(
            base,
            lane=base.channel,
            early=False,
            travel=rng.uniform(0.043, 0.058),
            gear=post * gain * rng.uniform(0.8, 1.2),
            cylinder=rng.random() < 0.5,
        )
        meta = {
            "experiment": experiment,
            "block": i // 8,
            "index": i % 8,
            "initial_gain": pre * gain,
            "return_scale": rng.uniform(0.85, 1.0),
            "x_offset": rng.uniform(-0.010, 0.010),
            "noise": 0.002,
            "edge": rng.uniform(-0.009, 0.009),
            "camera_y": rng.uniform(-0.15, 0.15),
        }
        for arm in ARMS:
            for side in (-1, 1):
                yield scene, meta, arm, side


class Panel(SceneRunner):
    def observe(self, slot, side=0):
        if slot != 2:
            return super().observe(slot, side)
        # An opaque screen between the lens and trays. Visual only. Its edge
        # varies by scene. The retry uses the entire rendered image.
        view = p.computeViewMatrix(
            [0.47, self.meta["camera_y"], 0.93], [0.47, 0, 0], [0, 1, 0]
        )
        inv = np.linalg.inv(
            np.reshape(self.proj, (4, 4), order="F")
            @ np.reshape(view, (4, 4), order="F")
        )
        old = self.view, self.inv
        self.view, self.inv = view, inv
        shape = p.createVisualShape(
            p.GEOM_BOX, halfExtents=[0.28, 0.6, 0.002], rgbaColor=[0.12, 0.14, 0.16, 1]
        )
        screen = p.createMultiBody(
            0, -1, shape, [0.47 + self.meta["edge"] - side * 0.28, 0, 0.50]
        )
        try:
            return super().observe(slot, 0)
        finally:
            p.removeBody(screen)
            self.view, self.inv = old


def trial(job):
    return run(job, Panel)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("trace", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--blocks", type=int, default=16)
    parser.add_argument("--development", action="store_true")
    args = parser.parse_args()
    with lzma.open(args.trace, "xt") as out, ProcessPoolExecutor(args.workers) as pool:
        for row in pool.map(trial, design121(args.blocks, args.development)):
            print(json.dumps(row, allow_nan=False, separators=(",", ":")), file=out)
