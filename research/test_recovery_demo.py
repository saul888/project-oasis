"""Check both independent recovery and the stop condition in the demo."""

import argparse
import unittest
from concurrent.futures import ProcessPoolExecutor

from run_recovery import demonstrate


class Tests(unittest.TestCase):
    def test_demo(self):
        for case, seed in (("late", 51500), ("reverse", 51524)):
            for view in ("primary", "independent", "shared"):
                with self.subTest(case=case, view=view):
                    result = demonstrate(seed, case, view, "adaptive")
                    available = view == "independent"
                    self.assertEqual(result["attempts"], 2 if available else 1)
                    self.assertEqual(result["stable_placement_by_simulator"], available)
                    self.assertEqual(
                        result["action"],
                        "released" if available else "stopped_no_recovery_view",
                    )
                    self.assertLessEqual(result["frames"], 8)


def check_all(workers):
    jobs = [
        (seed, "late" if seed < 51524 else "reverse", view, "adaptive")
        for seed in range(51500, 51548)
        for view in ("primary", "independent", "shared")
    ]
    with ProcessPoolExecutor(workers) as pool:
        for job, row in zip(jobs, pool.map(demonstrate, *zip(*jobs)), strict=True):
            visible = job[2] == "independent"
            expected = (
                ("released", 2, True)
                if visible
                else ("stopped_no_recovery_view", 1, False)
            )
            measured = (
                row["action"],
                row["attempts"],
                row["stable_placement_by_simulator"],
            )
            if measured != expected or row["frames"] > 8:
                raise ValueError((job, measured))
    print("Verified 48 independent-view recoveries and 96 stops with no recovery view.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--all-scenes", action="store_true")
    parser.add_argument("--workers", type=int, default=3)
    options, rest = parser.parse_known_args()
    if options.all_scenes:
        check_all(options.workers)
    else:
        unittest.main(argv=["test_recovery_demo", *rest])
