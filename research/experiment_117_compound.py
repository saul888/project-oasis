"""Frozen controller stress checks. Add one extra shutter interval to matched scenes."""

import argparse
import json
import lzma
import math
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pybullet as p
from adaptation_115 import Command, plan
from analyze_115 import audit, require
from experiment_115_integrated import Interface, make_scene
from experiment_116_transport import Transport

POLICIES = ("geometry_retry", "probe_retry", "adaptive")
CONDITIONS = {
    "late": ("visible", "covered"),
    "reverse": ("first_missing", "both_missing"),
}


class Shutters(Transport):
    """Sensor availability depends on the clock, never the chosen action."""

    def __init__(self, scene, budget, condition):
        super().__init__(scene, budget, "gear")
        self.condition = condition

    def look(self, label):
        original = self.covered
        if self.condition == "covered" and self.clock >= 1440:
            self.covered = True
        if self.condition in ("first_missing", "both_missing"):
            until = 936 if self.condition == "first_missing" else 1272
            if 600 < self.clock <= until:
                self.covered = True
        try:
            return super().look(label)
        finally:
            self.covered = original


def design():
    for family, (case, conditions) in enumerate(CONDITIONS.items()):
        for seed in range(41500 + 24 * family, 41524 + 24 * family):
            scene = make_scene(seed, case, True)
            for condition in conditions:
                for policy in POLICIES:
                    yield scene, 8, policy, condition


def run(job, bench_type=Shutters):
    scene, budget, policy, condition = job
    cid = p.connect(p.DIRECT)
    try:
        bench = bench_type(scene, budget, condition)
        state = plan(policy, Command(scene.channel, scene.travel), Interface(bench))
        score = bench.score()
        if state["grasped"] and not score["success"]:
            state["reason"] = "unstable_or_misplaced"
        for key in ("forecast", "first_guess"):
            pos = state[key]
            score[key + "_error"] = (
                None if pos is None else math.dist(pos, bench.after_xy)
            )
        return {
            "scene": vars(scene),
            "budget": budget,
            "policy": policy,
            "condition": condition,
            **(
                {"camera_switches": bench.camera_switches}
                if hasattr(bench, "camera_switches")
                else {}
            ),
            **state,
            **score,
        }
    finally:
        p.disconnect(cid)


def summarize(rows):
    checked = []
    for row, job in zip(rows, design(), strict=True):
        require(row["condition"] == job[-1], "shutter mismatch")
        checked.append(audit(row, job[:3]))
    summary = {}
    for case, conditions in CONDITIONS.items():
        summary[case] = {}
        for policy in POLICIES:
            groups = [
                [r for r in checked if r["policy"] == policy and r["condition"] == c]
                for c in conditions
            ]
            a, b = groups
            require(len(a) == len(b) == 24, "pair count")
            require(
                all(x["scene"] == y["scene"] for x, y in zip(a, b)), "scene mismatch"
            )
            summary[case][policy] = {
                "new_wins": sum(
                    y["success"] and not x["success"] for x, y in zip(a, b)
                ),
                "new_losses": sum(
                    x["success"] and not y["success"] for x, y in zip(a, b)
                ),
                "conditions": {
                    c: {
                        "successes": sum(r["success"] for r in group),
                        "trials": len(group),
                        "frames": sum(r["frames"] for r in group),
                        "probes": sum(r["probes"] for r in group),
                        "failures": dict(
                            Counter(r["reason"] for r in group if not r["success"])
                        ),
                    }
                    for c, group in zip(conditions, groups)
                },
            }
    return {"trials": len(checked), "comparisons": summary}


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
