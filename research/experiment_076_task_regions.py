"""Experiment 076: task-critical region discovery (stdlib-only prototype).

Research prototype, not a validated robotics result. No dependency on OASIS runtime.
Run: python3 research/experiment_076_task_regions.py --test
     python3 research/experiment_076_task_regions.py
"""
from __future__ import annotations
from dataclasses import dataclass
import argparse
import json
import unittest


@dataclass(frozen=True)
class ObjectState:
    name: str
    x: float
    y: float
    radius: float = 0.1


@dataclass(frozen=True)
class Action:
    verb: str
    target: str


def discover_regions(actions: list[Action], objects: dict[str, ObjectState],
                     dependencies: dict[str, set[str]], margin: float = 0.15) -> dict[str, tuple[float, float, float, float]]:
    """Select goal-related objects and transitive support dependencies.

    Dependencies must be supplied by a scene model; discovering them is future work.
    """
    if margin < 0:
        raise ValueError("margin must be nonnegative")
    required = {a.target for a in actions}
    pending = list(required)
    while pending:
        current = pending.pop()
        for dep in dependencies.get(current, set()):
            if dep not in required:
                required.add(dep)
                pending.append(dep)
    missing = required.difference(objects)
    if missing:
        raise KeyError(f"Missing scene objects: {sorted(missing)}")
    return {name: (o.x - o.radius - margin, o.y - o.radius - margin,
                   o.x + o.radius + margin, o.y + o.radius + margin)
            for name in sorted(required) for o in [objects[name]]}


def detect_changes(before: dict[str, ObjectState], after: dict[str, ObjectState],
                   selected: set[str], threshold: float = 0.05) -> list[str]:
    if threshold < 0:
        raise ValueError("threshold must be nonnegative")
    changed = []
    for name in sorted(selected):
        old, new = before.get(name), after.get(name)
        if old is None or new is None or ((old.x - new.x) ** 2 + (old.y - new.y) ** 2) ** 0.5 > threshold:
            changed.append(name)
    return changed


def run_demo() -> dict:
    before = {
        "apple": ObjectState("apple", 1.0, 1.0),
        "table": ObjectState("table", 1.0, 1.0, 0.5),
        "lamp": ObjectState("lamp", 3.0, 2.0),
    }
    after = dict(before)
    after["apple"] = ObjectState("apple", 1.7, 1.0)
    regions = discover_regions([Action("pick", "apple")], before, {"apple": {"table"}})
    changes = detect_changes(before, after, set(regions))
    return {
        "experiment": "076",
        "selected_objects": sorted(regions),
        "regions": regions,
        "changed_objects": changes,
        "replan_required": bool(changes),
        "measurement_proxy_selected": len(regions),
        "measurement_proxy_full_scene": len(before),
        "limitations": [
            "Uses provided object states and dependencies, not perception",
            "Replan signal only; no motion planner or robot execution",
            "Object-count proxy is not sensor bandwidth or runtime",
        ],
    }


class Experiment076Tests(unittest.TestCase):
    def setUp(self):
        self.objects = {
            "apple": ObjectState("apple", 0, 0),
            "table": ObjectState("table", 0, 0),
            "lamp": ObjectState("lamp", 5, 5),
        }

    def test_transitive_dependencies(self):
        r = discover_regions([Action("pick", "apple")], self.objects,
                             {"apple": {"table"}, "table": {"lamp"}})
        self.assertEqual(set(r), set(self.objects))

    def test_unrelated_objects_excluded(self):
        r = discover_regions([Action("pick", "apple")], self.objects,
                             {"apple": {"table"}})
        self.assertEqual(set(r), {"apple", "table"})

    def test_missing_dependency_fails_closed(self):
        with self.assertRaises(KeyError):
            discover_regions([Action("pick", "apple")], self.objects,
                             {"apple": {"missing"}})

    def test_changed_target_requires_replan(self):
        after = dict(self.objects)
        after["apple"] = ObjectState("apple", 0.2, 0)
        self.assertEqual(detect_changes(self.objects, after, {"apple"}), ["apple"])

    def test_disappearance_requires_replan(self):
        after = dict(self.objects)
        del after["apple"]
        self.assertEqual(detect_changes(self.objects, after, {"apple"}), ["apple"])

    def test_unrelated_change_not_flagged(self):
        after = dict(self.objects)
        after["lamp"] = ObjectState("lamp", 9, 9)
        self.assertEqual(detect_changes(self.objects, after, {"apple", "table"}), [])

    def test_invalid_threshold(self):
        with self.assertRaises(ValueError):
            detect_changes(self.objects, self.objects, {"apple"}, -1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        unittest.main(argv=["experiment_076_task_regions.py"])
    else:
        print(json.dumps(run_demo(), indent=2))
