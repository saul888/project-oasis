"""Independent checks of the forecast-based choice and shutter integration."""

import json
import lzma
import unittest
from collections import defaultdict
from pathlib import Path

import numpy as np
from availability_policy import route
from availability_study import evaluate, integrate, jobs
from panel_replication import trial

ROOT = Path(__file__).parent / "results"


class AvailabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with lzma.open(ROOT / "122.jsonl.xz", "rt") as f:
            cls.rows = list(map(json.loads, f))

    def test_rule(self):
        for side, arm in ((-1, "nominal"), (1, "opposite")):
            for q in (0, 0.5, 4 / 7 - 1e-8):
                self.assertEqual(route(q, side), "read")
            for q in (4 / 7, 0.95, 1):
                self.assertEqual(route(q, side), arm)
        for q, side in ((1.1, 1), (-1, 1), (0.7, 0), (float("nan"), -1)):
            with self.assertRaises(ValueError):
                route(q, side)

    def test_shutter(self):
        # Loss never retroactively changes an initial placement or pulse.
        for r in self.rows:
            passed = [int(r["stable"]), len(r["attempted"]), int(r["pulse"])]
            blocked = [int(r["stable"] and r["release"] == 1), 1, int(r["pulse"])]
            expected = np.mean([passed, blocked], axis=0)
            np.testing.assert_allclose(integrate(r, 0, 1), expected)

    def test_archives_and_independent_quadrature(self):
        self.assertEqual(len(self.rows), 2304)
        report = evaluate(self.rows)
        self.assertEqual(report, json.loads((ROOT / "122_summary.json").read_text()))
        # Seven equal cells split at 4/7. Midpoint quadrature integrates each
        # linear piece exactly without calling integrate().
        by_scene = defaultdict(dict)
        for r in self.rows:
            by_scene[r["scene"]["seed"], r["side"]][r["arm"]] = r
        self.assertEqual(len(by_scene), 768)
        values = []
        for (_, side), arms in by_scene.items():
            for k in range(7):
                q = (k + 0.5) / 7
                r = arms[route(q, side)]
                success = r["stable"] * (1 if r["release"] == 1 else q)
                values.append([success, 1 + q * (len(r["attempted"]) - 1), r["pulse"]])
        np.testing.assert_allclose(
            np.mean(values, axis=0), report["rate_attempts_pulses"]["route"], atol=1e-8
        )
        with self.assertRaises(ValueError):
            evaluate(self.rows[:-1])

    def test_new_physics(self):
        for job, saved in list(zip(jobs(1), self.rows))[:6]:
            row = trial(job)
            for k in ("arm", "side", "frames", "release", "stable", "steps"):
                self.assertEqual(row[k], saved[k])


if __name__ == "__main__":
    unittest.main()
