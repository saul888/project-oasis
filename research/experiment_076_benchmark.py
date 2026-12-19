"""Reproducible symbolic proxy benchmark for Experiment 076 (not physics)."""
from __future__ import annotations
import argparse
import json
import random
import unittest


def closure(target, dependencies):
    found = {target}
    pending = [target]
    while pending:
        for child in dependencies.get(pending.pop(), ()):
            if child not in found:
                found.add(child)
                pending.append(child)
    return found


def evaluate(seed=76, trials=1000, distractors=20):
    if trials <= 0 or distractors < 0:
        raise ValueError("trials must be positive and distractors nonnegative")
    rng = random.Random(seed)
    methods = ("full_scene", "target_only", "dependency_closure")
    totals = {m: {"detections": 0, "critical_events": 0, "measurements": 0,
                  "false_alarms": 0} for m in methods}
    for _ in range(trials):
        names = ["apple", "table", "path"] + [f"distractor_{i}" for i in range(distractors)]
        dependencies = {"apple": {"table"}, "table": {"path"}}
        critical = closure("apple", dependencies)
        changed = rng.choice(names)
        selections = {"full_scene": set(names), "target_only": {"apple"},
                      "dependency_closure": critical}
        for method, selected in selections.items():
            out = totals[method]
            out["measurements"] += len(selected)
            if changed in critical:
                out["critical_events"] += 1
                out["detections"] += int(changed in selected)
            elif changed in selected:
                out["false_alarms"] += 1
    for out in totals.values():
        out["critical_recall"] = (out["detections"] / out["critical_events"]
                                  if out["critical_events"] else None)
        out["mean_measurements"] = out["measurements"] / trials
    return {"experiment": "076", "benchmark": "oracle_dependency_proxy",
            "seed": seed, "trials": trials, "distractors": distractors,
            "results": totals,
            "caveats": ["Symbolic changes, not images or physics",
                        "Dependencies and criticality supplied by oracle",
                        "No latency, replanning, or task-completion measurement",
                        "Does not establish novelty or robot performance"]}


class BenchmarkTests(unittest.TestCase):
    def test_closure(self):
        self.assertEqual(closure("a", {"a": {"b"}, "b": {"c"}, "c": {"a"}}), {"a", "b", "c"})

    def test_reproducible(self):
        self.assertEqual(evaluate(seed=5, trials=100), evaluate(seed=5, trials=100))

    def test_full_recall(self):
        r = evaluate(trials=500)["results"]
        self.assertEqual(r["full_scene"]["critical_recall"], 1.0)
        self.assertEqual(r["dependency_closure"]["critical_recall"], 1.0)

    def test_lower_measurements(self):
        r = evaluate(trials=10, distractors=10)["results"]
        self.assertLess(r["dependency_closure"]["mean_measurements"], r["full_scene"]["mean_measurements"])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            evaluate(trials=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--seed", type=int, default=76)
    parser.add_argument("--trials", type=int, default=1000)
    parser.add_argument("--distractors", type=int, default=20)
    args = parser.parse_args()
    if args.test:
        unittest.main(argv=["benchmark"])
    else:
        print(json.dumps(evaluate(args.seed, args.trials, args.distractors), indent=2))
