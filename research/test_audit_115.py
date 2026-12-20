"""Reject inconsistent evidence and incomplete matched designs."""

import copy
import unittest

from analyze_115 import analyze, audit, sign_test
from experiment_115_integrated import make_scene, trial


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.job = (make_scene(11500, "visible", False), 4, "adaptive")
        cls.row = trial(cls.job)

    def test_good_trace(self):
        self.assertGreater(audit(self.row, self.job)["index"], 0)

    def test_reject_tampering(self):
        for key, changed in [
            ("steps", 6001),
            ("probes", 3),
            ("frames", 5),
            ("success", False),
            ("reason", "unseen"),
            ("response", 4.0),
            ("stages", {}),
            ("motion", []),
            ("maxima", [0.05, 0, 0, 0]),
            ("history", self.row["history"][:-1]),
        ]:
            with self.subTest(field=key), self.assertRaises(ValueError):
                audit({**self.row, key: changed}, self.job)

    def test_modified_sensor_trace(self):
        row = copy.deepcopy(self.row)
        row["history"][2][2]["x"] += 0.2
        with self.assertRaises(ValueError):
            audit(row, self.job)

    def test_incomplete_design(self):
        with self.assertRaises(ValueError):
            analyze([self.row], 11500, 1, False)

    def test_sign(self):
        self.assertEqual(sign_test(0, 0), 1.0)
        self.assertEqual(sign_test(6, 0), 0.03125)
        self.assertEqual(sign_test(0, 6), 0.03125)


if __name__ == "__main__":
    unittest.main()
