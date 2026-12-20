"""Policy boundary, evidence and execution regressions for OASIS."""

import unittest
from unittest.mock import Mock

import experiment_110_null_support as null
import experiment_111_geometry_baseline as geom
from adaptation_115 import POLICIES, Command, Target, estimate_response, plan
from experiment_115_integrated import CASES, LIMIT, make_scene, trial


class Stub:
    def __init__(self, budget, readings, gaps):
        self.remaining = budget
        self.readings = readings
        self.gaps = iter(gaps)
        self.probes = 0
        self.place = Mock()
        self.targets = []
        self.events = []

    def look(self, label):
        assert self.remaining > 0
        self.remaining -= 1
        self.events.append(label)
        return self.readings.get(label)

    def grasp(self, target):
        self.targets.append(target)
        return next(self.gaps)

    def probe(self, slot, active):
        if active:
            self.probes += 1
            return self.look(f"probe{slot}")

    def approach(self, target):
        pass

    def execute_command(self):
        pass

    def wait_for_confirmation(self):
        pass

    def clear(self):
        pass


class Tests(unittest.TestCase):
    a = Target(0.47, 0.10, 0.14)
    cmd = Command(1, 0.05)

    def test_independence_requires_evidence(self):
        for module in (null, geom):
            infer = module.infer_support
            self.assertIsNone(infer([(0, 0), (1, 0), (2, 0)]))
            self.assertEqual(infer([(0, 0), (1, 0), (2, -1)]), "unknown")
            self.assertEqual(infer([(0, 0)]), "unknown")
            self.assertEqual(infer([(0, -1), (1, 0.04)]), 1)
            self.assertEqual(infer([(0, 0.04), (1, 0.04)]), "unknown")

    def test_signed_effect_and_abstention(self):
        for gain in (-1, 0, 0.5, 1):
            self.assertAlmostEqual(
                estimate_response(self.a, self.a.shifted(0.03 * gain)), gain
            )
        for absent in (None, self.a.shifted(0.07), Target(0.47, -0.10, 0.14)):
            self.assertIsNone(estimate_response(self.a, absent))

    def test_same_prediction_prior(self):
        for policy in (
            "geometry",
            "geometry_retry",
            "probe_once",
            "probe_retry",
            "adaptive",
        ):
            io = Stub(8, {"initial": self.a, "before": self.a}, [0.04])
            out = plan(policy, self.cmd, io)
            self.assertIsNone(out["response"])
            self.assertAlmostEqual(io.targets[0].x, 0.52)
            self.assertEqual(
                io.probes,
                2
                if policy in ("probe_retry", "adaptive")
                else int(policy == "probe_once"),
            )

    def test_effect_used_by_all_active_policies(self):
        for policy in ("probe_once", "probe_retry", "adaptive"):
            io = Stub(
                8,
                {"initial": self.a, "before": self.a, "probe0": self.a.shifted(-0.03)},
                [0.04],
            )
            out = plan(policy, self.cmd, io)
            self.assertAlmostEqual(out["response"], -1.0)
            self.assertAlmostEqual(io.targets[0].x, 0.42)
            self.assertEqual(io.probes, 1)

    def test_retry_probe_only_when_uncertain(self):
        io = Stub(8, {"initial": self.a, "before": self.a, "probe1": self.a}, [0.04])
        out = plan("adaptive", self.cmd, io)
        self.assertEqual(io.probes, 2)
        self.assertEqual(out["response"], 0.0)
        self.assertEqual(io.targets, [self.a])

    def test_defer_recovery_then_relocate(self):
        new = Target(0.45, -0.10, 0.14)
        io = Stub(
            4,
            {"initial": self.a, "before": self.a, "probe0": self.a, "recovery": new},
            [0, 0.04],
        )
        out = plan("adaptive", self.cmd, io)
        self.assertEqual(io.events, ["initial", "before", "probe0", "recovery"])
        self.assertEqual(io.targets, [self.a, new])
        self.assertFalse(out["alternate"])
        io.place.assert_called_once_with(new)

    def test_ambiguous_endpoint_has_bounded_retry(self):
        for policy in ("adaptive", "geometry_retry"):
            io = Stub(
                8,
                {"initial": self.a, "before": self.a, "probe0": self.a.shifted(0.03)},
                [0, 0],
            )
            out = plan(policy, self.cmd, io)
            self.assertTrue(out["alternate"])
            self.assertEqual(out["retries"], 1)
            self.assertEqual(io.targets[-1], self.a)
            io.place.assert_not_called()

    def test_unseen_never_grasps(self):
        for policy in POLICIES:
            for budget in (4, 8):
                io = Stub(budget, {}, [])
                out = plan(policy, self.cmd, io)
                self.assertFalse(out["grasped"])
                self.assertEqual(io.targets, [])
                self.assertEqual(io.probes, 0)

    def test_skip_low_consequence_probe(self):
        io = Stub(4, {"initial": self.a, "before": self.a}, [0.04])
        plan("adaptive", Command(0, 0.006), io)
        self.assertEqual(io.probes, 0)

    def test_matched_clocks_and_direct_grasp(self):
        scene = make_scene(11500, CASES[0], False)
        rows = [trial((scene, 4, p)) for p in ("direct", "adaptive")]
        for row in rows:
            self.assertEqual(row["stages"]["first_grasp"], 1488)
            self.assertLessEqual(row["steps"], LIMIT)
            self.assertLessEqual(row["frames"], 4)
            self.assertTrue(row["success"])


if __name__ == "__main__":
    unittest.main()
