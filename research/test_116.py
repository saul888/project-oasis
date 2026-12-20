"""Check physical replication of the original arm and replay of a matched scene."""

import json
import lzma
import unittest
from pathlib import Path

from analyze_115 import audit
from experiment_115_integrated import make_scene, trial
from experiment_116_transport import design, run


class Tests(unittest.TestCase):
    def test_original_is_unchanged(self):
        job = make_scene(21509, "reverse", True), 8, "adaptive"
        old = trial(job)
        new = run((*job, "original"))
        for key, value in old.items():
            self.assertEqual(new[key], value, key)

    def test_withdrawal_uses_same_time_budget(self):
        scene = make_scene(21509, "reverse", True)
        for variant in ("original", "withdraw", "gear", "gear_withdraw"):
            row = run((scene, 8, "adaptive", variant))
            audit(row, (scene, 8, "adaptive"))
            self.assertEqual(row["steps"], 3708)
            self.assertIsNotNone(row["open_speed"])

    def test_replicate_archive(self):
        path = Path(__file__).parent / "results" / "116.jsonl.xz"
        count = 0
        with lzma.open(path, "rt") as stream:
            for job in design(31500, 1):
                if job[0].seed != 31500:
                    break
                stored = json.loads(next(stream))
                observed = run(job)
                for k in (
                    "scene",
                    "policy",
                    "budget",
                    "variant",
                    "frames",
                    "probes",
                    "attempts",
                    "steps",
                    "success",
                    "reason",
                ):
                    self.assertEqual(observed[k], stored[k], k)
                count += 1
        self.assertEqual(count, 17)


if __name__ == "__main__":
    unittest.main()
