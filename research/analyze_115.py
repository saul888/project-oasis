"""Audit every recorded action and recompute paired, scene-level comparisons."""

import argparse
import json
import lzma
import math
from collections import Counter
from dataclasses import asdict
from pathlib import Path

import numpy as np
from adaptation_115 import POLICIES, Command, Target, plan
from experiment_115_integrated import CASES, LIMIT, jobs

METRICS = (
    "success",
    "index",
    "frames",
    "probes",
    "attempts",
    "steps",
    "missing",
    "replans",
    "retries",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Replay:
    """Read only the public action trace, never the simulator's scoring fields."""

    def __init__(self, history, budget):
        self.events = list(reversed(history))
        self.remaining = budget
        self.probes = 0
        self.released = False

    def read(self, label):
        require(self.events, "truncated trace")
        _, observed, value = self.events.pop()
        require(observed == label, "unexpected action")
        return value

    def look(self, label):
        self.remaining -= 1
        value = self.read(label)
        return None if value is None else Target(**value)

    def probe(self, slot, active):
        if active:
            self.probes += 1
            return self.look(f"probe{slot}")

    def grasp(self, target):
        return self.read("gap")

    def place(self, target):
        self.released = True

    def clear(self):
        pass

    def approach(self, target):
        pass

    def execute_command(self):
        pass

    def wait_for_confirmation(self):
        pass


def audit(row, expected):
    scene, budget, policy = expected
    require(row["scene"] == asdict(scene), "wrong seed or mismatched scene")
    require(
        (row["budget"], row["policy"]) == (budget, policy), "missing or duplicate pair"
    )
    history = row["history"]
    require(all(0 <= e[0] <= row["steps"] for e in history), "invalid time")
    require([e[0] for e in history] == sorted(e[0] for e in history), "time reversal")
    require(0 < row["steps"] <= LIMIT, "time budget")
    require(sum(e[2] is None for e in history) == row["missing"], "missing frame tally")
    gaps = sum(e[1] == "gap" for e in history)
    require(gaps == row["attempts"] <= 2, "grasp budget")
    require(
        row["stages"].get("first_grasp") == (1488 if gaps else None), "clock mismatch"
    )
    drives = [e for e in row["motion"] if e[1] == "drive"]
    require(
        len(drives) == 2 * row["probes"] + 1 and drives[-1][0] == 1272,
        "intervention mismatch",
    )
    replay = Replay(history, budget)
    state = plan(policy, Command(scene.channel, scene.travel), replay)
    require(not replay.events, "unused readings")
    require(0 <= replay.remaining == budget - row["frames"], "frame budget")
    require(replay.probes == row["probes"] <= 2, "probe budget")
    require(replay.released == row["grasped"], "release mismatch")
    require(len(row["maxima"]) == 4, "missing stability evidence")
    require(
        all(math.isfinite(x) and x >= 0 for x in row["maxima"]), "invalid measurements"
    )
    stable = all(
        x < threshold for x, threshold in zip(row["maxima"], [0.045, 0.01, 0.01, 0.1])
    )
    require(row["success"] == (stable and replay.released), "outcome mismatch")
    if replay.released and not stable:
        state["reason"] = "unstable_or_misplaced"
    require(all(row[k] == v for k, v in state.items()), "policy replay mismatch")
    for label in ("forecast", "first_guess"):
        position = row[label]
        error = None if position is None else math.dist(position, row["after_xy"])
        require(error == row[label + "_error"], "prediction score mismatch")
    return {
        **row,
        "index": row["steps"] / LIMIT
        + row["frames"] / budget
        + row["probes"] / 2
        + gaps / 2,
    }


def sign_test(wins, losses):
    n = wins + losses
    return min(
        1.0, 2 * sum(math.comb(n, i) for i in range(min(wins, losses) + 1)) / 2**n
    )


def analyze(data, start, blocks, heldout):
    require(blocks > 0, "invalid blocks")
    expected = list(jobs(start, blocks, heldout))
    require(len(data) == len(expected), "incomplete or extra rows")
    rows = [audit(r, e) for r, e in zip(data, expected)]
    rng = np.random.default_rng(115)
    # Resample whole seeds within family. One draw applies to every controller,
    # budget and outcome for the same scene.
    size = len(CASES)
    draw = (
        rng.integers(0, blocks, (10000, size, blocks)) * size
        + np.arange(size)[None, :, None]
    )
    draw = draw.reshape(10000, -1)
    summary = {
        "trials": len(rows),
        "seeds": size * blocks,
        "start": start,
        "heldout": heldout,
        "interval": "95% paired stratified percentile bootstrap, 10000 draws",
        "budgets": {},
    }
    for budget in (4, 8):
        stats = {}
        values = {}
        for policy in POLICIES:
            group = [r for r in rows if r["budget"] == budget and r["policy"] == policy]
            values[policy] = np.array(
                [[r[m] for m in METRICS] for r in group], dtype=float
            )
            errors = [
                r["forecast_error"] for r in group if r["forecast_error"] is not None
            ]
            stats[policy] = {
                "successes": sum(r["success"] for r in group),
                "by_family": {
                    case: sum(r["success"] for r in group if r["scene"]["case"] == case)
                    for case in CASES
                },
                "failed": dict(Counter(r["reason"] for r in group if not r["success"])),
                "forecast_over_12mm": sum(x > 0.012 for x in errors)
                if errors
                else None,
                "alternate_uses": sum(r["alternate"] for r in group),
                "means": dict(zip(METRICS, values[policy].mean(0).round(6).tolist())),
            }
        paired = {}
        for name in POLICIES:
            if name == "adaptive":
                continue
            delta = values["adaptive"] - values[name]
            wins, losses = [int((delta[:, 0] == d).sum()) for d in (1, -1)]
            diffs = {}
            for i, key in enumerate(METRICS):
                boot = delta[:, i][draw].mean(1)
                lo, hi = np.percentile(boot, [2.5, 97.5])
                diffs[key] = [round(float(v), 6) for v in (delta[:, i].mean(), lo, hi)]
            paired[name] = {"wins": wins, "losses": losses, "delta_low_high": diffs}
            if name == "geometry_retry" and budget == 8:
                paired[name]["exact_two_sided_p"] = sign_test(wins, losses)
        summary["budgets"][budget] = {"controllers": stats, "adaptive_minus": paired}
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("trace", type=Path)
    parser.add_argument("--start", type=int, default=21500)
    parser.add_argument("--blocks", type=int, default=8)
    parser.add_argument("--development", action="store_true")
    args = parser.parse_args()
    reader = lzma.open if args.trace.suffix == ".xz" else open
    with reader(args.trace, "rt") as f:
        data = [json.loads(line) for line in f]
    report = analyze(data, args.start, args.blocks, not args.development)
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
