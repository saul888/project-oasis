import os
import json
import lzma
import random

from pathlib import Path
from collections import defaultdict
from statistics import mean

import selective_learning as old

OUT = Path(os.environ["OUT"])
CAL = Path(os.environ["CAL"])

old.START = 129500
old.BLOCKS = 16
old.WORKERS = 3

REPLAYS = 256
HAZARD = 0.04
INITIAL_CHANGED = 0.05
ACTIONS = ("probe", "hidden")

SCENARIOS = (
    "stationary_normal",
    "stationary_changed",
    "deterioration",
    "recovery",
    "repeated_changes"
)

POLICIES = (
    "always_probe",
    "always_hidden",
    "original_OASIS",
    "original_matched_exploration",
    "continuous_learning",
    "one_way_fallback",
    "frozen_mixture",
    "bayesian_first_only",
    "bayesian_full",
    "known_regime_reference"
)

def save(name, obj):
    (OUT / name).write_text(
        json.dumps(obj, indent=2, allow_nan=False)
    )

def calibrate():
    table = {}

    with lzma.open(
        CAL / "fresh_runs.jsonl.xz", "rt"
    ) as f:
        for line in f:
            entry = json.loads(line)
            row = entry["run"]

            key = (
                entry["regime"],
                row["scene"]["seed"],
                row["arm"],
                row["side"]
            )

            assert key not in table
            table[key] = old.extract(row)

    seeds = sorted({k[1] for k in table})

    assert len(seeds) == 64

    assert not set(seeds) & set(range(
        old.START,
        old.START + old.BLOCKS * 8
    ))

    model = {}

    for regime in ("normal", "changed"):
        model[regime] = {}

        for action in ACTIONS:
            rows = [
                old.get_outcome(
                    table, regime, seed, side, action
                )
                for seed in seeds
                for side in (-1, 1)
            ]

            first = sum(f for f, r in rows)
            rescue = sum(r for f, r in rows)

            model[regime][action] = {
                "first":
                    (first + 1) / (len(rows) + 2),
                "rescue":
                    (rescue + 1) /
                    (len(rows) - first + 2)
            }

    return model

def value(model, regime, action, q):
    m = model[regime][action]
    f = m["first"]
    r = m["rescue"]

    return f + (1 - f) * q * r

def best_action(model, belief, q):
    return max(
        ACTIONS,
        key=lambda a: (
            (1 - belief) *
            value(model, "normal", a, q)
            + belief *
            value(model, "changed", a, q)
        )
    )

class Bayesian:

    def __init__(self, model, full):
        self.model = model
        self.full = full
        self.belief = INITIAL_CHANGED

    def predict(self):
        self.belief = (
            HAZARD
            + (1 - 2 * HAZARD) * self.belief
        )

    def choose(self, q):
        return best_action(
            self.model, self.belief, q
        )

    def update(self, action, first, rescue, shutter):
        def likelihood(regime):
            m = self.model[regime][action]

            p = (
                m["first"]
                if first else 1 - m["first"]
            )

            if self.full and not first and shutter:
                p *= (
                    m["rescue"]
                    if rescue else 1 - m["rescue"]
                )

            return p

        changed = (
            self.belief * likelihood("changed")
        )

        normal = (
            (1 - self.belief) *
            likelihood("normal")
        )

        self.belief = changed / (changed + normal)

def regime_at(scenario, i, n):

    if scenario == "stationary_normal":
        return "normal"

    if scenario == "stationary_changed":
        return "changed"

    if scenario == "deterioration":
        return "normal" if i < n // 2 else "changed"

    if scenario == "recovery":
        return "changed" if i < n // 2 else "normal"

    return (
        "normal"
        if (i // (n // 4)) % 2 == 0
        else "changed"
    )

def evaluate(table, model, prior, scenario):

    seeds = list(range(
        old.START,
        old.START + old.BLOCKS * 8
    ))

    totals = defaultdict(list)
    records = []
    belief_correct = []

    for repeat in range(REPLAYS):

        rng = random.Random(2027127 + repeat)

        order = seeds.copy()
        rng.shuffle(order)

        continuous = old.Learner(
            prior, "continuous"
        )

        fallback = old.Learner(
            prior, "selective"
        )

        first_only = Bayesian(model, False)
        full = Bayesian(model, True)

        scores = defaultdict(list)
        beliefs = []

        for i, seed in enumerate(order):

            regime = regime_at(
                scenario, i, len(order)
            )

            side = rng.choice((-1, 1))
            q = rng.random()
            shutter = rng.random() < q

            explore = (
                rng.random() < old.EXPLORATION
            )

            random_action = rng.choice(ACTIONS)

            first_only.predict()
            full.predict()

            beliefs.append({
                "task": i,
                "regime": regime,
                "p_changed": full.belief
            })

            belief_correct.append(
                (full.belief >= 0.5)
                == (regime == "changed")
            )

            original = (
                "probe" if q < old.THRESHOLD
                else "hidden"
            )

            fallback_action = (
                "hidden"
                if fallback.alarm_at is not None
                else original
            )

            actions = {
                "always_probe": "probe",
                "always_hidden": "hidden",
                "original_OASIS": original,

                "original_matched_exploration":
                    original,

                "continuous_learning":
                    continuous.choose(
                        q, False, random_action
                    ),

                "one_way_fallback":
                    fallback_action,

                "frozen_mixture":
                    best_action(model, 0.5, q),

                "bayesian_first_only":
                    first_only.choose(q),

                "bayesian_full":
                    full.choose(q),

                "known_regime_reference":
                    best_action(
                        model,
                        float(regime == "changed"),
                        q
                    )
            }

            if explore:
                for policy in (
                    "original_matched_exploration",
                    "continuous_learning",
                    "one_way_fallback",
                    "frozen_mixture",
                    "bayesian_first_only",
                    "bayesian_full"
                ):
                    actions[policy] = random_action

            for policy, action in actions.items():

                first, rescue = old.get_outcome(
                    table, regime, seed,
                    side, action
                )

                success = int(
                    first or (shutter and rescue)
                )

                scores[policy, "overall"].append(
                    success
                )

                scores[policy, regime].append(
                    success
                )

                if policy == "continuous_learning":
                    continuous.update(
                        action, first, rescue,
                        shutter, i
                    )

                elif policy == "one_way_fallback":
                    fallback.update(
                        action, first, rescue,
                        shutter, i
                    )

                elif policy == "bayesian_first_only":
                    first_only.update(
                        action, first, rescue, shutter
                    )

                elif policy == "bayesian_full":
                    full.update(
                        action, first, rescue, shutter
                    )

        rates = {}

        for key, vals in scores.items():
            rate = mean(vals) * 100
            totals[key].append(rate)
            rates["/".join(key)] = rate

        records.append({
            "rates": rates,
            "belief_trace": beliefs
        })

        if (repeat + 1) % 32 == 0:
            print(
                f"{scenario}: {repeat + 1}/{REPLAYS}",
                flush=True
            )

    summary = {}

    for phase in ("overall", "normal", "changed"):
        summary[phase] = {
            policy: round(
                mean(totals[policy, phase]), 4
            )
            for policy in POLICIES
            if (policy, phase) in totals
        }

    overall = summary["overall"]

    report = {
        "success_percent": summary,
        "full_model_minus_comparator_pp": {
            policy: round(
                overall["bayesian_full"]
                - overall[policy], 4
            )
            for policy in POLICIES
            if policy != "bayesian_full"
        },
        "belief_classification_accuracy_percent":
            round(100 * mean(belief_correct), 4)
    }

    save(f"{scenario}_details.json", records)

    return report

def main():

    model = calibrate()

    prior = json.loads(
        (OUT / "frozen_prior.json").read_text()
    )

    save("calibrated_model.json", model)

    save("manifest.json", {
        "status": "exploratory_fresh_scene_test",
        "fresh_seed_start": old.START,
        "fresh_scenes": old.BLOCKS * 8,
        "calibration_scenes": 64,
        "hazard": HAZARD,
        "initial_changed_probability":
            INITIAL_CHANGED,
        "exploration": old.EXPLORATION,
        "scenarios": SCENARIOS,
        "policies": POLICIES,
        "replays_per_scenario": REPLAYS
    })

    print("=== FROZEN ENVIRONMENT MODEL ===")
    print(json.dumps(model, indent=2))

    print("=== FRESH PHYSICS SIMULATION ===")

    table = old.simulate()

    print("=== REVERSIBLE ADAPTATION TESTS ===")

    results = {
        scenario: evaluate(
            table, model, prior, scenario
        )
        for scenario in SCENARIOS
    }

    overall = {
        policy: round(mean(
            results[s]["success_percent"]
            ["overall"][policy]
            for s in SCENARIOS
        ), 4)
        for policy in POLICIES
    }

    summary = {
        "status": "completed_exploratory_experiment",
        "fresh_physics_executions":
            old.BLOCKS * 8 * 12,
        "fresh_scenes": old.BLOCKS * 8,
        "scenario_results": results,
        "equal_weight_scenario_average": overall
    }

    save("REVERSIBLE_RESULTS.json", summary)

    print(json.dumps(summary, indent=2))
    print("REVERSIBLE ADAPTATION COMPLETE")

if __name__ == "__main__":
    main()
