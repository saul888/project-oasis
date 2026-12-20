"""View selection must depend only on the history available at a miss."""

import json
import lzma
import unittest
from pathlib import Path

import experiment_117_compound as stress
import experiment_118_view as views


class Tests(unittest.TestCase):
    def test_switch_rule(self):
        missing = [[1488, "confirm", None], [2388, "gap", 0.0]]
        self.assertTrue(views.select_view(missing, "recovery", True))
        self.assertFalse(views.select_view(missing, "recovery", False))
        self.assertFalse(views.select_view(missing, "initial", True))
        self.assertFalse(views.select_view([], "recovery", True))
        self.assertFalse(
            views.select_view([[1488, "confirm", {"x": 0.47}]], "recovery", True)
        )

    def test_fresh_trajectories(self):
        root = Path(__file__).parent / "results"
        count = 0
        for module, number, seeds in (
            (stress, 117, {41500, 41524}),
            (views, 118, {51500, 51524}),
        ):
            with lzma.open(root / f"{number}.jsonl.xz", "rt") as f:
                for job, line in zip(module.design(), f, strict=True):
                    if job[0].seed not in seeds or job[2] != "adaptive":
                        continue
                    raw = module.run(job)
                    saved = json.loads(line)
                    for key in (
                        "success",
                        "frames",
                        "probes",
                        "attempts",
                        "steps",
                        "missing",
                        "reason",
                    ):
                        self.assertEqual(raw[key], saved[key], (job, key))
                    count += 1
        self.assertEqual(count, 10)


if __name__ == "__main__":
    unittest.main()
