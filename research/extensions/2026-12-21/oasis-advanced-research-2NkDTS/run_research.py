import os
import json
import lzma
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from panel_replication import design121, trial
from analyze_coverage import audit
from availability_policy import route, THRESHOLD

OUT = Path(os.environ["STUDY"])
TRAIN_BLOCKS = int(os.environ["TRAIN_BLOCKS"])
TEST_BLOCKS = int(os.environ["TEST_BLOCKS"])
WORKERS = int(os.environ["WORKERS"])

CONDITIONS = (
    "baseline",
    "noise_only",
    "camera_only",
    "combined",
)

ARMS = ("read", "nominal", "opposite")
TRAIN_START = 125500
TEST_START = 126500
BOOTSTRAPS = 10000

POLICIES = (
    "always_probe",
    "always_hidden",
    "original_OASIS",
    "learned_global",
    "learned_environment",
)

def save(name, value):
    path = OUT / name
    path.write_text(
        json.dumps(value, indent=2, allow_nan=False)
    )

def build_jobs(blocks, start, condition):
    for scene, meta, arm, side in design121(
        blocks=blocks,
        start=start,
        experiment=122
    ):
        if arm not in ARMS:
            continue

        meta = dict(meta)

        if condition in ("noise_only", "combined"):
            meta["noise"] = 0.004

        if condition in ("camera_only", "combined"):
            meta["camera_y"] = (
                0.20 if meta["camera_y"] >= 0
                else -0.20
            )

        yield scene, meta, arm, side

def execute_job(job):
    row = trial(job)
    audit(row, job)
    return row

def outcomes(row):
    first = int(
        row["stable"] and row["release"] == 1
    )
    rescue = int(
        row["stable"] and row["release"] == 2
    )
    return first, rescue

def run_dataset(name, blocks, start):
    result = {}
    total = blocks * 8 * 6 * len(CONDITIONS)
    count = 0

    print(
        f"\n=== {name.upper()}: {total} EXECUTIONS ===",
        flush=True
    )

    trace = OUT / f"{name}_runs.jsonl.xz"

    with lzma.open(trace, "xt") as archive:
        with ProcessPoolExecutor(WORKERS) as pool:

            for condition in CONDITIONS:
                table = {}

                jobs = list(
                    build_jobs(blocks, start, condition)
                )

                for row in pool.map(
                    execute_job, jobs, chunksize=1
                ):
                    key = (
                        row["scene"]["seed"],
                        row["arm"],
                        row["side"]
                    )

                    if key in table:
                        raise ValueError("Duplicate execution")

                    table[key] = row

                    archive.write(json.dumps({
                        "dataset": name,
                        "condition": condition,
                        "run": row
                    }, allow_nan=False) + "\n")

                    count += 1

                    if count % 24 == 0 or count == total:
                        print(
                            f"{name}: {count}/{total}",
                            flush=True
                        )

                values = []

                for seed in range(
                    start, start + blocks * 8
                ):
                    for arm in ARMS:
                        left = table[seed, arm, -1]
                        right = table[seed, arm, 1]

                        if (
                            left["history"][:3]
                            != right["history"][:3]
                            or left["attempted"][0]
                            != right["attempted"][0]
                            or left["xy"] != right["xy"]
                            or outcomes(left)[0]
                            != outcomes(right)[0]
                        ):
                            raise ValueError(
                                "Unmatched first attempts"
                            )

                    paired = []

                    for side in (-1, 1):
                        read = table[seed, "read", side]

                        hidden = table[
                            seed, route(1, side), side
                        ]

                        fr, rr = outcomes(read)
                        fh, rh = outcomes(hidden)

                        paired.append([fr, rr, fh, rh])

                    values.append(paired)

                result[condition] = np.array(
                    values, dtype=float
                )

    assert count == total

    return result

def expected(x, threshold):
    """
    Expected placement success under uniform
    recovery-camera availability q.

    Probe if q is below the threshold.
    Otherwise choose hidden-side-first.
    """
    t = float(threshold)

    fr, rr, fh, rh = np.moveaxis(x, -1, 0)

    return (
        fr * t
        + rr * t * t / 2
        + fh * (1 - t)
        + rh * (1 - t * t) / 2
    )

def learn_threshold(x):
    candidates = sorted(set(
        np.linspace(0, 1, 101).tolist()
        + [float(THRESHOLD)]
    ))

    return float(max(
        candidates,
        key=lambda t: (
            float(expected(x, t).mean()),
            -abs(t - THRESHOLD)
        )
    ))

def thresholds(condition, learned):
    return {
        "always_probe": 1.0,
        "always_hidden": 0.0,
        "original_OASIS": float(THRESHOLD),
        "learned_global": learned["global"],
        "learned_environment":
            learned["environment"][condition],
    }

def bootstrap(values):
    # Preserve matched orientations and scene blocks.
    scene_means = np.asarray(values).mean(axis=1)
    block_means = scene_means.reshape(-1, 8).mean(axis=1)

    rng = np.random.default_rng(2027124)

    draws = rng.integers(
        0,
        len(block_means),
        size=(BOOTSTRAPS, len(block_means))
    )

    samples = block_means[draws].mean(axis=1)

    low, high = np.percentile(
        samples, [2.5, 97.5]
    )

    return {
        "difference_pp": round(
            float(block_means.mean()) * 100, 4
        ),
        "ci95_low_pp": round(float(low) * 100, 4),
        "ci95_high_pp": round(float(high) * 100, 4),
    }

def evaluate(dataset, learned):
    predictions = {}

    for condition, x in dataset.items():
        predictions[condition] = {
            policy: expected(x, t)
            for policy, t in thresholds(
                condition, learned
            ).items()
        }

    predictions["overall"] = {
        policy: np.stack([
            predictions[c][policy]
            for c in CONDITIONS
        ]).mean(axis=0)
        for policy in POLICIES
    }

    report = {}

    for condition, policies in predictions.items():
        report[condition] = {
            "success_percent": {
                policy: round(
                    float(values.mean()) * 100, 4
                )
                for policy, values in policies.items()
            },
            "paired_comparisons": {
                f"{policy}_minus_{baseline}": bootstrap(
                    policies[policy] - policies[baseline]
                )
                for policy in (
                    "learned_global",
                    "learned_environment"
                )
                for baseline in (
                    "original_OASIS",
                    "always_probe",
                    "always_hidden"
                )
            }
        }

    return report

def main():
    if TRAIN_BLOCKS < 2 or TEST_BLOCKS < 2:
        raise ValueError("Insufficient scene blocks")

    if TRAIN_START + TRAIN_BLOCKS * 8 > TEST_START:
        raise ValueError("Training and test seeds overlap")

    save("research_manifest.json", {
        "status": "exploratory_research_extension",
        "original_threshold": float(THRESHOLD),
        "training_start": TRAIN_START,
        "training_scenes": TRAIN_BLOCKS * 8,
        "test_start": TEST_START,
        "test_scenes": TEST_BLOCKS * 8,
        "conditions": CONDITIONS,
        "bootstrap_resamples": BOOTSTRAPS,
        "availability_distribution": "uniform",
        "threshold_grid_step": 0.01,
    })

    print("\n=== PHASE 2: DIAGNOSTIC AND TRAINING ===")

    train = run_dataset(
        "training", TRAIN_BLOCKS, TRAIN_START
    )

    diagnostic = {
        c: {
            "always_probe": round(
                float(expected(x, 1).mean()) * 100, 4
            ),
            "always_hidden": round(
                float(expected(x, 0).mean()) * 100, 4
            ),
            "original_OASIS": round(
                float(expected(x, THRESHOLD).mean()) * 100, 4
            ),
        }
        for c, x in train.items()
    }

    save("diagnostic_results.json", diagnostic)

    print("\n=== PHASE 3: LEARN DECISION THRESHOLDS ===")

    learned = {
        "global": learn_threshold(
            np.concatenate(list(train.values()), axis=0)
        ),
        "environment": {
            c: learn_threshold(x)
            for c, x in train.items()
        }
    }

    save("frozen_learned_thresholds.json", learned)

    print(json.dumps(learned, indent=2), flush=True)

    print("\n=== PHASE 4: INDEPENDENT TEST DATA ===")

    # Do not modify learned parameters after this point.
    test = run_dataset(
        "heldout", TEST_BLOCKS, TEST_START
    )

    print("\n=== PHASE 5: STATISTICAL ANALYSIS ===")

    report = evaluate(test, learned)

    summary = {
        "status": "completed_simulation",
        "training_executions": TRAIN_BLOCKS * 8 * 24,
        "heldout_executions": TEST_BLOCKS * 8 * 24,
        "total_executions":
            (TRAIN_BLOCKS + TEST_BLOCKS) * 8 * 24,
        "training_scenes": TRAIN_BLOCKS * 8,
        "heldout_scenes": TEST_BLOCKS * 8,
        "original_threshold": float(THRESHOLD),
        "learned_thresholds": learned,
        "heldout_results": report,
    }

    save("FINAL_RESEARCH_RESULTS.json", summary)

    print("\n=== FINAL HELD-OUT SUCCESS RATES ===")

    for condition, result in report.items():
        print("\n" + condition.upper())

        for policy, rate in (
            result["success_percent"].items()
        ):
            print(f"  {policy:25s} {rate:.2f}%")

    print("\n=== OVERALL PAIRED CONFIDENCE INTERVALS ===")

    print(json.dumps(
        report["overall"]["paired_comparisons"],
        indent=2
    ))

    print("\nEvidence directory:", OUT)
    print("SIMULATION AND ANALYSIS COMPLETE")

if __name__ == "__main__":
    main()
