import os
import json
import lzma
from pathlib import Path

import numpy as np
import strategy_generation as old

OUT = Path(os.environ["OUT"])
PREVIOUS = Path(os.environ["PREVIOUS"])

old.START = 131500
old.BLOCKS = 8
old.WORKERS = 3

old.MODES = {
    "nominal": "nominal",
    "opposite": "opposite",
    "read": "read",
    "reverse_read": "read"
}

REGIMES = tuple(old.REGIMES)
ACTIONS = ("read", "hidden", "reverse_read")

# Deterministic midpoint quadrature over uniform
# recovery-camera availability.
Q = (np.arange(1000) + 0.5) / 1000

def save(name, data):
    (OUT / name).write_text(
        json.dumps(data, indent=2, allow_nan=False)
    )

def load_previous():
    table = {}

    with lzma.open(
        PREVIOUS / "fresh_runs.jsonl.xz", "rt"
    ) as f:

        for line in f:
            entry = json.loads(line)
            row = entry["run"]

            key = (
                entry["regime"],
                row["scene"]["seed"],
                entry["mode"],
                row["side"]
            )

            assert key not in table
            table[key] = row

    assert len(table) == 2304

    return table

def audit_regression(table):
    report = {}

    for regime in REGIMES:

        report[regime] = {}

        for mode in ("read", "center", "learned_read"):

            rows = [
                row for key, row in table.items()
                if key[0] == regime
                and key[2] == mode
                and key[3] == -1
            ]

            assert len(rows) == 64

            errors = np.array([
                r["first_error"] for r in rows
            ])

            actual = np.array([
                r["xy"][0]
                - r["history"][0][-1]["x"]
                for r in rows
            ])

            predicted = np.array([
                r["attempted"][0][1]["x"]
                - r["history"][0][-1]["x"]
                for r in rows
            ])

            report[regime][mode] = {
                "mean_error_mm": float(
                    errors.mean() * 1000
                ),
                "rmse_mm": float(
                    np.sqrt((errors**2).mean()) * 1000
                ),
                "actual_left_over_25mm_percent":
                    float(100*np.mean(actual < -0.025)),
                "actual_right_over_25mm_percent":
                    float(100*np.mean(actual > 0.025)),
                "predicted_within_25mm_of_center_percent":
                    float(100*np.mean(
                        np.abs(predicted) <= 0.025
                    )),
                "first_success_percent":
                    float(100*np.mean([
                        old.components(r)[0]
                        for r in rows
                    ]))
            }

    return report

def arrays(table):

    seeds = sorted({k[1] for k in table})
    result = {}

    for regime in REGIMES:

        values = []

        for seed in seeds:

            sides = []

            for side in (-1, 1):

                modes = (
                    "read",
                    old.route(1, side),
                    "reverse_read"
                )

                sides.append([
                    old.components(
                        table[regime, seed, mode, side]
                    )
                    for mode in modes
                ])

            values.append(sides)

        result[regime] = np.asarray(
            values, dtype=float
        )

    return seeds, result

def choose(coefficients, permitted):

    expected = (
        coefficients[:, 0, None]
        + coefficients[:, 1, None] * Q
    )

    allowed = list(permitted)

    return np.array(allowed)[
        np.argmax(expected[allowed], axis=0)
    ]

def learn(train):

    model = {
        regime: values.mean(axis=(0, 1))
        for regime, values in train.items()
    }

    pooled = np.mean(
        list(model.values()), axis=0
    )

    policies = {
        "always_read":
            np.zeros(len(Q), dtype=int),

        "always_hidden":
            np.ones(len(Q), dtype=int),

        "always_reverse":
            np.full(len(Q), 2, dtype=int),

        "original_OASIS":
            np.where(Q < old.THRESHOLD, 0, 1),

        "learned_two_actions":
            choose(pooled, (0, 1)),

        "learned_three_actions":
            choose(pooled, (0, 1, 2))
    }

    reference = {
        regime: choose(coefficients, (0, 1, 2))
        for regime, coefficients in model.items()
    }

    return model, policies, reference

def score(values, selected):

    first = values[:, :, selected, 0]
    rescue = values[:, :, selected, 1]

    # Integrate expected success for each scene,
    # preserving both camera orientations.
    return (first + rescue*Q).mean(axis=(1, 2))

def evaluate(test, policies, reference):

    report = {}
    all_scores = {}

    for regime, values in test.items():

        choices = dict(policies)

        # Privileged reference: knows the regime.
        choices["known_regime_reference"] = (
            reference[regime]
        )

        scores = {
            name: score(values, choice)
            for name, choice in choices.items()
        }

        all_scores[regime] = scores

        report[regime] = {
            "success_percent": {
                name: round(
                    100*float(v.mean()), 4
                )
                for name, v in scores.items()
            }
        }

    overall = {
        name: np.mean([
            all_scores[r][name]
            for r in REGIMES
        ], axis=0)
        for name in scores
    }

    report["overall"] = {
        "success_percent": {
            name: round(100*float(v.mean()), 4)
            for name, v in overall.items()
        },
        "paired_comparisons": {
            f"three_actions_minus_{name}":
                old.bootstrap(
                    overall["learned_three_actions"]
                    - overall[name]
                )
            for name in (
                "original_OASIS",
                "learned_two_actions",
                "always_hidden",
                "always_reverse"
            )
        }
    }

    return report

def main():

    archived = load_previous()

    print("=== AUDIT PREVIOUS REGRESSION FAILURE ===")

    audit = audit_regression(archived)

    save("REGRESSION_AUDIT.json", audit)

    print(json.dumps(audit, indent=2))

    print("=== TRAIN OUTCOME-AWARE POLICIES ===")

    train_seeds, train = arrays(archived)

    assert len(train_seeds) == 64

    assert not set(train_seeds) & set(range(
        old.START,
        old.START + old.BLOCKS*8
    ))

    model, policies, reference = learn(train)

    frozen = {
        "actions": ACTIONS,
        "training_seeds": train_seeds,
        "model": {
            r: v.tolist()
            for r, v in model.items()
        },
        "policies": {
            name: v.tolist()
            for name, v in policies.items()
        },
        "known_regime_reference": {
            r: v.tolist()
            for r, v in reference.items()
        },
        "availability_grid": Q.tolist()
    }

    save("FROZEN_POLICIES.json", frozen)

    save("manifest.json", {
        "status": "prospective_exploratory_test",
        "test_seed_start": old.START,
        "test_scenes": old.BLOCKS*8,
        "regimes": old.REGIMES,
        "physical_modes": old.MODES,
        "bootstrap_resamples": 10000,
        "primary_comparison":
            "learned_three_actions_vs_learned_two_actions",
        "availability_quadrature_points": len(Q)
    })

    print("=== FROZEN ACTION SELECTION RATES ===")

    for name, choice in policies.items():

        print(name, {
            action: round(
                100*float(np.mean(choice == i)), 2
            )
            for i, action in enumerate(ACTIONS)
        })

    # Retain the previous movement model for
    # compatibility with the inherited simulator.
    movement_model = json.loads(
        (PREVIOUS / "frozen_model.json").read_text()
    )

    print("=== FRESH PHYSICS SIMULATIONS ===")

    fresh = old.simulate(movement_model)

    assert len(fresh) == 1536

    test_seeds, test = arrays(fresh)

    assert not set(train_seeds) & set(test_seeds)

    report = evaluate(
        test, policies, reference
    )

    summary = {
        "status": "completed_exploratory_experiment",
        "fresh_physics_executions": len(fresh),
        "fresh_scenes": len(test_seeds),
        "training_scenes": len(train_seeds),
        "results": report
    }

    save("OUTCOME_RESULTS.json", summary)

    print(json.dumps(summary, indent=2))
    print("OUTCOME LEARNING COMPLETE")

if __name__ == "__main__":
    main()
