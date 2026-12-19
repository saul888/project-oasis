"""Experiment 080: diagnose why platform-motion causal detection fails.

This is an instrumented physics experiment, NOT evidence of successful adaptation.
Run in CI with PyBullet installed: python research/experiment_080_diagnostics.py
"""
import json
from statistics import mean
from experiment_078 import trial

def diagnose():
    results = []
    for steps in (30, 60, 120, 240):
        for supported in (True, False):
            intervention = trial(True, supported, steps=steps)
            control = trial(False, supported, steps=steps)
            results.append({"steps": steps, "on_platform": supported,
                            "intervention_dx": intervention, "control_dx": control,
                            "paired_effect_dx": intervention - control})
    supported = [r for r in results if r["on_platform"]]
    unsupported = [r for r in results if not r["on_platform"]]
    return {"experiment": "080", "purpose": "diagnose Experiment 078 zero sensitivity",
            "observations": results,
            "mean_absolute_effect_supported": mean(abs(r["paired_effect_dx"]) for r in supported),
            "mean_absolute_effect_unsupported": mean(abs(r["paired_effect_dx"]) for r in unsupported),
            "limitations": [
                "Reuses Experiment 078 geometry and teleportation-based table motion",
                "Sweeps durations, not independent random scene configurations",
                "A nonzero effect does not establish general causal identification",
                "Does not demonstrate closed-loop planning or task completion"]}

if __name__ == "__main__":
    print(json.dumps(diagnose(), indent=2))
