import os
import json
import lzma
import random

from pathlib import Path
from dataclasses import replace
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import recovery_coverage as rc
import analyze_coverage as ac

from adaptation_115 import Target, estimate_response
from panel_replication import design121, trial
from availability_policy import route, THRESHOLD

OUT = Path(os.environ["OUT"])
CAL = Path(os.environ["CAL"])

START = 130500
BLOCKS = 8
WORKERS = 3

REGIMES = {
    "normal": 0.70,
    "intermediate": 0.50,
    "degraded": 0.35
}

MODES = {
    "nominal": "nominal",
    "opposite": "opposite",
    "read": "read",
    "center": "nominal",
    "reverse_read": "read",
    "learned_read": "read"
}

ORIGINAL_DECIDE = rc.decide

def save(name, data):
    (OUT / name).write_text(
        json.dumps(data, indent=2, allow_nan=False)
    )

def fit_model():
    features = []
    targets = []
    all_targets = []
    seen = set()

    with lzma.open(
        CAL / "fresh_runs.jsonl.xz", "rt"
    ) as f:
        for line in f:
            entry = json.loads(line)
            row = entry["run"]

            if row["arm"] != "read":
                continue

            if row["side"] != -1:
                continue

            key = (
                entry["regime"],
                row["scene"]["seed"]
            )

            assert key not in seen
            seen.add(key)

            anchor = Target(
                **row["history"][0][-1]
            )

            peak_data = row["history"][1][-1]

            peak = (
                Target(**peak_data)
                if peak_data is not None
                else None
            )

            observed = estimate_response(
                anchor, peak
            )

            actual_gain = (
                (row["xy"][0] - anchor.x)
                / row["scene"]["travel"]
            )

            all_targets.append(actual_gain)

            if observed is not None:
                features.append([1.0, observed])
                targets.append(actual_gain)

    assert len(seen) == 128
    assert len(features) >= 16

    assert not {
        seed for regime, seed in seen
    } & set(range(START, START + BLOCKS * 8))

    coefficients = np.linalg.lstsq(
        np.array(features),
        np.array(targets),
        rcond=None
    )[0]

    return {
        "intercept": float(coefficients[0]),
        "slope": float(coefficients[1]),
        "fallback_gain": float(np.mean(all_targets)),
        "training_scenes": len({
            seed for regime, seed in seen
        }),
        "training_observations": len(features),
        "gain_limits": [-1.35, 1.35]
    }

def make_decision(mode, model):

    def decide(arm, side, anchor, peak, travel):

        if anchor is None:
            return None

        if mode in ("nominal", "opposite", "read"):
            return ORIGINAL_DECIDE(
                arm, side, anchor, peak, travel
            )

        if mode == "center":
            gain = 0.0

        else:
            measured = estimate_response(
                anchor, peak
            )

            if mode == "reverse_read":
                gain = (
                    -measured
                    if measured is not None
                    else -1.0
                )

            elif mode == "learned_read":
                gain = (
                    model["intercept"]
                    + model["slope"] * measured
                    if measured is not None
                    else model["fallback_gain"]
                )

            else:
                raise ValueError(mode)

        gain = float(np.clip(gain, -1.35, 1.35))

        return anchor.shifted(gain * travel)

    return decide

def jobs(model):

    for regime, agreement in REGIMES.items():

        for scene, meta, arm, side in design121(
            blocks=BLOCKS,
            start=START,
            experiment=122
        ):

            if arm != "read":
                continue

            rng = random.Random(
                8130500 + scene.seed
            )

            pre = (
                1 if meta["initial_gain"] > 0
                else -1
            )

            post = (
                pre if rng.random() < agreement
                else -pre
            )

            scene = replace(
                scene,
                gear=post * abs(scene.gear)
            )

            for mode, actual_arm in MODES.items():

                yield (
                    regime,
                    mode,
                    model,
                    (
                        scene,
                        dict(meta),
                        actual_arm,
                        side
                    )
                )

def execute(item):

    regime, mode, model, job = item

    decision = make_decision(mode, model)

    previous_rc = rc.decide
    previous_ac = ac.decide

    try:
        rc.decide = decision
        ac.decide = decision

        row = trial(job)
        ac.audit(row, job)

        return regime, mode, row

    finally:
        rc.decide = previous_rc
        ac.decide = previous_ac

def components(row):

    first = int(
        row["stable"] and row["release"] == 1
    )

    rescue = int(
        row["stable"] and row["release"] == 2
    )

    return first, rescue

def integrate(row, lo=0.0, hi=1.0):

    first, rescue = components(row)

    return (
        first * (hi-lo)
        + rescue * (hi*hi-lo*lo)/2
    )

def simulate(model):

    table = {}

    total = (
        BLOCKS * 8
        * len(REGIMES)
        * 2
        * len(MODES)
    )

    with lzma.open(
        OUT / "fresh_runs.jsonl.xz", "xt"
    ) as archive:

        with ProcessPoolExecutor(WORKERS) as pool:

            for count, result in enumerate(
                pool.map(
                    execute,
                    jobs(model),
                    chunksize=1
                ),
                1
            ):

                regime, mode, row = result

                key = (
                    regime,
                    row["scene"]["seed"],
                    mode,
                    row["side"]
                )

                assert key not in table

                table[key] = row

                archive.write(json.dumps({
                    "regime": regime,
                    "mode": mode,
                    "run": row
                }, allow_nan=False) + "\n")

                if count % 24 == 0:
                    print(
                        f"Physics: {count}/{total}",
                        flush=True
                    )

    assert len(table) == total

    for regime in REGIMES:
        for seed in range(
            START, START + BLOCKS * 8
        ):
            for mode in MODES:

                left = table[regime, seed, mode, -1]
                right = table[regime, seed, mode, 1]

                assert left["history"][:3] == right["history"][:3]
                assert left["attempted"][0] == right["attempted"][0]
                assert left["xy"] == right["xy"]
                assert components(left)[0] == components(right)[0]

    return table

def bootstrap(values):

    block_means = np.asarray(values).reshape(
        BLOCKS, 8
    ).mean(axis=1)

    rng = np.random.default_rng(2027129)

    draws = rng.integers(
        0, BLOCKS,
        size=(10000, BLOCKS)
    )

    low, high = np.percentile(
        block_means[draws].mean(axis=1),
        [2.5, 97.5]
    )

    return {
        "difference_pp": float(
            100 * block_means.mean()
        ),
        "ci95_low_pp": float(100 * low),
        "ci95_high_pp": float(100 * high)
    }

def analyze(table):

    policies = (
        *MODES,
        "hidden_first",
        "original_OASIS",
        "learned_OASIS"
    )

    report = {}
    all_values = []

    for regime in REGIMES:

        values = {
            mode: [] for mode in policies
        }

        errors = {
            mode: [] for mode in MODES
        }

        for seed in range(
            START, START + BLOCKS * 8
        ):

            scene_values = {
                mode: [] for mode in policies
            }

            for side in (-1, 1):

                rows = {
                    mode: table[
                        regime, seed, mode, side
                    ]
                    for mode in MODES
                }

                hidden = rows[route(1, side)]

                for mode, row in rows.items():

                    scene_values[mode].append(
                        integrate(row)
                    )

                    errors[mode].append(
                        row["first_error"]
                    )

                scene_values["hidden_first"].append(
                    integrate(hidden)
                )

                scene_values["original_OASIS"].append(
                    integrate(rows["read"], 0, THRESHOLD)
                    + integrate(hidden, THRESHOLD, 1)
                )

                scene_values["learned_OASIS"].append(
                    integrate(
                        rows["learned_read"],
                        0, THRESHOLD
                    )
                    + integrate(hidden, THRESHOLD, 1)
                )

            for mode in policies:

                values[mode].append(
                    float(np.mean(scene_values[mode]))
                )

        report[regime] = {
            "expected_success_percent": {
                mode: round(
                    100 * float(np.mean(v)), 4
                )
                for mode, v in values.items()
            },
            "mean_first_grasp_error_mm": {
                mode: round(
                    1000 * float(np.mean(v)), 4
                )
                for mode, v in errors.items()
            },
            "learned_minus_original": bootstrap(
                np.array(values["learned_OASIS"])
                - np.array(values["original_OASIS"])
            )
        }

        all_values.append(values)

    combined = {
        mode: np.mean([
            v[mode] for v in all_values
        ], axis=0)
        for mode in policies
    }

    report["overall"] = {
        "expected_success_percent": {
            mode: round(
                100 * float(np.mean(v)), 4
            )
            for mode, v in combined.items()
        },
        "learned_minus_original": bootstrap(
            combined["learned_OASIS"]
            - combined["original_OASIS"]
        ),
        "learned_read_minus_original_read": bootstrap(
            combined["learned_read"]
            - combined["read"]
        )
    }

    return report

def main():

    model = fit_model()

    save("frozen_model.json", model)

    save("manifest.json", {
        "status": "exploratory_strategy_generation",
        "fresh_seed_start": START,
        "fresh_scenes": BLOCKS * 8,
        "regimes": REGIMES,
        "modes": MODES,
        "threshold": THRESHOLD,
        "training": "experiment_125_archived_data",
        "bootstrap_resamples": 10000,
        "availability_distribution": "uniform"
    })

    print("=== LEARNED MOVEMENT MODEL ===")
    print(json.dumps(model, indent=2))

    print("=== GENERATE FRESH PHYSICS ===")

    table = simulate(model)

    print("=== EVALUATE NEW STRATEGIES ===")

    summary = {
        "status": "completed_exploratory_experiment",
        "fresh_physics_executions": len(table),
        "fresh_scenes": BLOCKS * 8,
        "frozen_model": model,
        "results": analyze(table)
    }

    save("STRATEGY_RESULTS.json", summary)

    print(json.dumps(summary, indent=2))
    print("STRATEGY GENERATION COMPLETE")

if __name__ == "__main__":
    main()
