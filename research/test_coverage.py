"""Regressions for paired outcomes, masked inputs and opposite camera coverage."""

import copy
import json
import lzma
import unittest
from pathlib import Path

from adaptation_115 import Target
from analyze_coverage import summarize
from panel_replication import design121, trial
from recovery_coverage import decide, design, run

ROOT = Path(__file__).parent / "results"


def archive(exp):
    with lzma.open(ROOT / f"{exp}.jsonl.xz", "rt") as stream:
        return [json.loads(x) for x in stream]


class Tests(unittest.TestCase):
    def test_matched_treatments(self):
        anchor = Target(0.47, 0.1, 0.14)
        peak = anchor.shifted(-0.03)
        for side in (-1, 1):
            self.assertAlmostEqual(decide("read", side, anchor, peak, 0.05).x, 0.42)
            self.assertAlmostEqual(decide("withheld", side, anchor, None, 0.05).x, 0.52)
            self.assertAlmostEqual(
                decide("hidden_first", side, anchor, None, 0.05).x, 0.47 - side * 0.05
            )
            with self.assertRaises(ValueError):
                decide("withheld", side, anchor, peak, 0.05)

    def test_design_and_reanalysis(self):
        for exp in (119, 120, 121):
            rows = archive(exp)
            report = summarize(rows, exp)
            self.assertEqual(
                report, json.loads((ROOT / f"{exp}_summary.json").read_text())
            )
            self.assertEqual(len(rows), 1280)

    def test_tamper_detection(self):
        block = archive(119)[:80]
        for kind in ("pair", "physics", "reading", "score", "crop"):
            rows = copy.deepcopy(block)
            if kind == "pair":
                rows[0] = rows[1]
            elif kind == "physics":
                rows[4]["xy"][0] += 0.01
            elif kind == "reading":
                rows[4]["history"][1][4]["x"] += 0.02
            elif kind == "crop":
                r = next(
                    x for x in rows if x["frames"] == 3 and x["history"][3][4] is None
                )
                r["history"][3][2 if r["side"] < 0 else 3] = 50
            else:
                rows[0]["stable"] = not rows[0]["stable"]
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                summarize(rows, 119, 1)
        with self.assertRaises(ValueError):
            summarize(block[:-1], 119, 1)

    def test_new_physics(self):
        # One complete paired scene per experiment, including both views.
        for exp in (119, 120, 121):
            jobs = design121(1) if exp == 121 else design(exp, 1)
            repeat = trial if exp == 121 else run
            for j, (job, saved) in enumerate(zip(jobs, archive(exp))):
                if j // 10 != 1:
                    continue
                row = repeat(job)
                for key in ("arm", "side", "frames", "release", "stable", "steps"):
                    self.assertEqual(row[key], saved[key], (exp, j, key))


if __name__ == "__main__":
    unittest.main()
