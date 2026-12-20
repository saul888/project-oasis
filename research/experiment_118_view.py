"""Change the recovery viewpoint at equal frame cost. Check common-mode loss."""

import argparse
import json
import lzma
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pybullet as p
from analyze_115 import audit, require
from experiment_115_integrated import Bench, make_scene
from experiment_117_compound import Shutters
from experiment_117_compound import run as run_shutter

MODES = ("primary", "independent", "shared")
POLICIES = ("direct", "geometry_retry", "adaptive")


def select_view(history, label, enabled):
    # Only the most recent public confirmation and requested action matter.
    confirmations = [value for _, name, value in history if name == "confirm"]
    return bool(
        enabled and label == "recovery" and confirmations and confirmations[-1] is None
    )


class DualView(Shutters):
    def __init__(self, scene, budget, condition):
        shutter, self.mode = condition
        super().__init__(scene, budget, shutter)
        self.camera_switches = 0

    def look(self, label):
        if not select_view(self.history, label, self.mode != "primary"):
            return super().look(label)
        self.camera_switches += 1
        saved = self.view, self.inv, self.covered
        try:
            self.view = p.computeViewMatrix(
                [0.61, -0.12, 0.95], [0.47, 0, 0], [0, 1, 0]
            )
            self.inv = np.linalg.inv(
                np.reshape(self.proj, (4, 4), order="F")
                @ np.reshape(self.view, (4, 4), order="F")
            )
            self.covered = self.mode == "shared"
            return Bench.look(self, label)
        finally:
            self.view, self.inv, self.covered = saved


def design():
    for index, (case, shutter) in enumerate(
        (("late", "covered"), ("reverse", "both_missing"))
    ):
        for seed in range(51500 + 24 * index, 51524 + 24 * index):
            scene = make_scene(seed, case, True)
            for policy in POLICIES:
                for mode in MODES:
                    yield scene, 8, policy, (shutter, mode)


def run(job):
    return run_shutter(job, DualView)


def summarize(rows):
    checked = []
    for row, job in zip(rows, design(), strict=True):
        require(row["condition"] == list(job[-1]), "mismatched treatment")
        history = row["history"]
        expected = sum(
            select_view(history[:i], label, job[-1][1] != "primary")
            for i, (_, label, _) in enumerate(history)
        )
        require(expected == row["camera_switches"] <= 1, "unexpected camera switch")
        checked.append(audit(row, job[:3]))
    report = {}
    for case in ("late", "reverse"):
        report[case] = {}
        for policy in POLICIES:
            groups = [
                [
                    r
                    for r in checked
                    if r["scene"]["case"] == case
                    and r["policy"] == policy
                    and r["condition"][1] == mode
                ]
                for mode in MODES
            ]
            for base, independent, shared in zip(*groups, strict=True):
                require(
                    base["scene"] == independent["scene"] == shared["scene"], "unpaired"
                )
                require(
                    base["frames"] == independent["frames"] == shared["frames"],
                    "frame disparity",
                )
                require(
                    base["history"] == shared["history"],
                    "shared masking changed evidence",
                )
                require(
                    base["success"] == shared["success"],
                    "shared mask gave an advantage",
                )
            report[case][policy] = {
                m: {
                    "successes": sum(r["success"] for r in group),
                    "trials": len(group),
                    "frames": sum(r["frames"] for r in group),
                    "probes": sum(r["probes"] for r in group),
                    "switches": sum(r["camera_switches"] for r in group),
                    "mean_steps": sum(r["steps"] for r in group) / len(group),
                }
                for m, group in zip(MODES, groups)
            }
    return {"trials": len(checked), "comparisons": report}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("trace", type=Path)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    if args.run:
        with (
            lzma.open(args.trace, "xt") as stream,
            ProcessPoolExecutor(args.workers) as pool,
        ):
            for row in pool.map(run, design()):
                print(
                    json.dumps(row, allow_nan=False, separators=(",", ":")), file=stream
                )
    with lzma.open(args.trace, "rt") as stream:
        print(json.dumps(summarize(map(json.loads, stream)), indent=2))
