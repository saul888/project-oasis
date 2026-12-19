"""Experiment 079: goal-preserving symbolic replanning after displacement.

Standalone deterministic prototype, NOT a robot controller.
Run: python research/experiment_079.py --test
     python research/experiment_079.py
"""
from dataclasses import dataclass
import argparse
import json
import unittest


@dataclass(frozen=True)
class World:
    agent: str
    target: str
    carrying: bool = False


def plan(world: World, destination: str) -> list[tuple[str, str]]:
    if world.carrying:
        return [("move", destination), ("place", destination)]
    return [("move", world.target), ("pick", world.target),
            ("move", destination), ("place", destination)]


def execute(world: World, action: tuple[str, str], destination: str) -> World:
    verb, location = action
    if verb == "move":
        return World(location, world.target, world.carrying)
    if verb == "pick":
        if world.carrying or world.agent != world.target:
            raise ValueError("pick precondition violated")
        return World(world.agent, world.target, True)
    if verb == "place":
        if not world.carrying or world.agent != destination or location != destination:
            raise ValueError("place precondition violated")
        return World(world.agent, destination, False)
    raise ValueError("unknown action")


def run(displace_at=1, new_target="shelf", budget=20):
    if budget < 1:
        raise ValueError("budget must be positive")
    world = World("start", "table")
    destination = "bin"
    actions = plan(world, destination)
    events = []
    replans = 0
    for step in range(budget):
        if step == displace_at and not world.carrying:
            world = World(world.agent, new_target, world.carrying)
            events.append({"step": step, "event": "displacement", "target": new_target})
        # Check target location against the next planned pick before execution.
        # This is an oracle observation; perception is future work.
        if not world.carrying and ("pick", world.target) not in actions:
            actions = plan(world, destination)
            replans += 1
            events.append({"step": step, "event": "replan"})
        if not actions:
            break
        action = actions.pop(0)
        try:
            world = execute(world, action, destination)
        except ValueError:
            actions = plan(world, destination)
            replans += 1
            events.append({"step": step, "event": "replan_after_failed_precondition"})
            continue
        events.append({"step": step, "action": list(action)})
        if world.target == destination and not world.carrying:
            break
    return {"experiment": "079", "success": world.target == destination and not world.carrying,
            "replans": replans, "events": events, "final_world": world.__dict__,
            "limitations": ["Symbolic location labels, not physics or motion planning",
                            "Perfect observation and target identity assumed",
                            "No obstacles, uncertainty, or collision safety model"]}


class Tests(unittest.TestCase):
    def test_no_displacement(self):
        self.assertTrue(run(displace_at=-1)["success"])

    def test_displacement(self):
        r = run(displace_at=1)
        self.assertTrue(r["success"])
        self.assertGreaterEqual(r["replans"], 1)

    def test_budget(self):
        self.assertFalse(run(displace_at=-1, budget=1)["success"])

    def test_invalid_budget(self):
        with self.assertRaises(ValueError):
            run(budget=0)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--test", action="store_true")
    args = p.parse_args()
    if args.test:
        unittest.main(argv=["experiment_079.py"])
    else:
        print(json.dumps(run(), indent=2))
