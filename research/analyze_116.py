"""Replay 116, checking the matched factorial comparison and gripper baseline."""

import argparse
import json
import lzma
import math
from pathlib import Path

import numpy as np
from analyze_115 import METRICS, analyze, audit, require, sign_test
from experiment_115_integrated import CASES
from experiment_116_transport import VARIANTS, design


def report(rows, start, blocks):
    expected = list(design(start, blocks))
    require(blocks > 0 and len(rows) == len(expected), "incorrect design size")
    policies = []
    arms = {v: [] for v in VARIANTS}
    for r, job in zip(rows, expected):
        scene, budget, policy, variant = job
        require(r["variant"] == variant, "mismatched arm")
        result = audit(r, (scene, budget, policy))
        require(0 <= r["touch_ticks"] <= 240, "bad contact count")
        require((r["open_speed"] is not None) == r["grasped"], "missing release log")
        if r["grasped"]:
            require(
                len(r["open_speed"]) == 2
                and all(math.isfinite(x) and x >= 0 for x in r["open_speed"]),
                "speed trace",
            )
        else:
            require(r["touch_ticks"] == 0, "no withdrawal expected")
        if variant == "gear":
            policies.append(r)
        if budget == 8 and policy == "adaptive":
            arms[variant].append(result)
    paired = analyze(policies, start, blocks, True)
    rng = np.random.default_rng(115)
    size = len(CASES)
    indices = (
        rng.integers(0, blocks, (10000, size, blocks)) * size
        + np.arange(size)[None, :, None]
    ).reshape(10000, -1)
    arm_results = {}
    for label, group in arms.items():
        delta = np.array(
            [
                [float(a[m]) - float(b[m]) for m in METRICS]
                for a, b in zip(group, arms["original"])
            ]
        )
        intervals = {}
        for i, key in enumerate(METRICS):
            lo, hi = np.percentile(delta[:, i][indices].mean(1), [2.5, 97.5])
            intervals[key] = [round(float(v), 6) for v in (delta[:, i].mean(), lo, hi)]
        wins, losses = [int((delta[:, 0] == v).sum()) for v in (1, -1)]
        arm_results[label] = {
            "successes": sum(r["success"] for r in group),
            "attempted_releases": sum(r["grasped"] for r in group),
            "moving_before_retreat": sum(
                r["open_speed"] is not None
                and (r["open_speed"][0] >= 0.01 or r["open_speed"][1] >= 0.1)
                for r in group
            ),
            "contact_during_retreat": sum(r["touch_ticks"] > 0 for r in group),
            "failed_with_contact": sum(
                r["touch_ticks"] > 0 and not r["success"] for r in group
            ),
            "failed_without_contact": sum(
                r["touch_ticks"] == 0 and not r["success"] for r in group
            ),
            "wins": wins,
            "losses": losses,
            "minus_original": intervals,
        }
        if label == "gear":
            arm_results[label]["primary_sign_test_p"] = sign_test(wins, losses)
    return {
        "trials": len(rows),
        "scenes": size * blocks,
        "adaptive_at_eight_frames": arm_results,
        "policies_with_synchronized_fingers": paired,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("trace", type=Path)
    parser.add_argument("--start", type=int, default=31500)
    parser.add_argument("--blocks", type=int, default=8)
    args = parser.parse_args()
    reader = lzma.open if args.trace.suffix == ".xz" else open
    with reader(args.trace, "rt") as f:
        rows = [json.loads(line) for line in f]
    print(json.dumps(report(rows, args.start, args.blocks), indent=2, allow_nan=False))
