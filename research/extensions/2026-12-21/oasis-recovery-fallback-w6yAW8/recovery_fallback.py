import os
import sys
import json
import random

from pathlib import Path
from collections import defaultdict
from statistics import mean

PREVIOUS = Path(os.environ["PREVIOUS"])
OUT = Path(os.environ["OUT"])

sys.path.insert(0, str(PREVIOUS))

import selective_learning as old

old.START = 128500
old.BLOCKS = 8
old.WORKERS = 3

REPLAYS = 256
ACTIONS = ("probe", "hidden")

POLICIES = (
    "always_probe",
    "always_hidden",
    "original_OASIS",
    "original_matched_exploration",
    "continuous_learning",
    "selective_learning",
    "alarm_fallback",
    "change_informed_reference"
)

def save(name, data):
    (OUT / name).write_text(
        json.dumps(data, indent=2, allow_nan=False)
    )

def evaluate(table, prior, scenario):

    totals = defaultdict(list)
    records = []
    alarms = []

    seeds = list(range(
        old.START,
        old.START + old.BLOCKS * 8
    ))

    midpoint = len(seeds) // 2

    for repeat in range(REPLAYS):

        rng = random.Random(2027127 + repeat)

        order = seeds.copy()
        rng.shuffle(order)

        continuous = old.Learner(
            prior, "continuous"
        )

        selective = old.Learner(
            prior, "selective"
        )

        fallback = old.Learner(
            prior, "selective"
        )

        scores = defaultdict(list)

        for index, seed in enumerate(order):

            changed = (
                scenario == "changing"
                and index >= midpoint
            )

            regime = (
                "changed" if changed
                else "normal"
            )

            phase = (
                "first_half" if index < midpoint
                else "second_half"
            )

            side = rng.choice((-1, 1))
            q = rng.random()
            shutter = rng.random() < q

            explore = (
                rng.random() < old.EXPLORATION
            )

            random_action = rng.choice(ACTIONS)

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

                "original_matched_exploration": (
                    random_action if explore
                    else original
                ),

                "continuous_learning":
                    continuous.choose(
                        q, explore, random_action
                    ),

                "selective_learning":
                    selective.choose(
                        q, explore, random_action
                    ),

                "alarm_fallback": (
                    random_action if explore
                    else fallback_action
                ),

                "change_informed_reference": (
                    "hidden" if changed
                    else original
                )
            }

            learners = {
                "continuous_learning": continuous,
                "selective_learning": selective,
                "alarm_fallback": fallback
            }

            for policy, action in actions.items():

                first, rescue = old.get_outcome(
                    table, regime, seed,
                    side, action
                )

                success = int(
                    first or (shutter and rescue)
                )

                scores[policy, phase].append(success)
                scores[policy, "overall"].append(success)

                if policy in learners:

                    learners[policy].update(
                        action, first, rescue,
                        shutter, index
                    )

        alarms.append(fallback.alarm_at)

        record = {
            "fallback_alarm": fallback.alarm_at
        }

        for key, values in scores.items():
            rate = mean(values) * 100
            totals[key].append(rate)
            record["/".join(key)] = rate

        records.append(record)

        if (repeat + 1) % 32 == 0:
            print(
                f"{scenario}: "
                f"{repeat + 1}/{REPLAYS}",
                flush=True
            )

    rates = {
        phase: {
            policy: round(
                mean(totals[policy, phase]), 4
            )
            for policy in POLICIES
        }
        for phase in (
            "first_half",
            "second_half",
            "overall"
        )
    }

    early = sum(
        a is not None and a < midpoint
        for a in alarms
    )

    late = [
        a - midpoint + 1
        for a in alarms
        if a is not None and a >= midpoint
    ]

    report = {
        "success_percent": rates,

        "fallback_minus_original_pp": round(
            rates["overall"]["alarm_fallback"]
            - rates["overall"]["original_OASIS"],
            4
        ),

        "fallback_minus_hidden_pp": round(
            rates["overall"]["alarm_fallback"]
            - rates["overall"]["always_hidden"],
            4
        ),

        "fallback_minus_selective_pp": round(
            rates["overall"]["alarm_fallback"]
            - rates["overall"]["selective_learning"],
            4
        ),

        "fallback_alarm_counts": {
            "first_half": early,
            "second_half": len(late),
            "no_alarm": sum(
                a is None for a in alarms
            )
        },

        "false_alarm_rate_percent": (
            round(
                100 * sum(
                    a is not None for a in alarms
                ) / REPLAYS, 4
            )
            if scenario == "stationary"
            else round(100 * early / REPLAYS, 4)
        ),

        "mean_post_change_alarm_delay": (
            mean(late)
            if late and scenario == "changing"
            else None
        )
    }

    save(f"{scenario}_replays.json", records)

    return report

def main():

    prior = old.training_prior()

    recorded_prior = json.loads(
        (PREVIOUS / "frozen_prior.json").read_text()
    )

    assert (
        json.loads(json.dumps(prior))
        == recorded_prior
    ), "Training prior changed"

    save("manifest.json", {
        "status": "prospective_exploratory_test",
        "fresh_seed_start": old.START,
        "fresh_scenes": old.BLOCKS * 8,
        "regimes": old.REGIMES,
        "replays_per_scenario": REPLAYS,
        "scenarios": ["changing", "stationary"],
        "policies": POLICIES,
        "alarm_threshold": old.ALARM_THRESHOLD,
        "exploration": old.EXPLORATION,
        "fallback": "hidden_first_after_first_alarm",
        "return_to_original": False,
        "prior": prior
    })

    print("=== GENERATE FRESH PHYSICS DATA ===")

    table = old.simulate()

    print("=== TEST CHANGING ENVIRONMENT ===")

    changing = evaluate(
        table, prior, "changing"
    )

    print("=== TEST STATIONARY ENVIRONMENT ===")

    stationary = evaluate(
        table, prior, "stationary"
    )

    summary = {
        "status": "completed_exploratory_experiment",
        "fresh_physics_executions":
            old.BLOCKS * 8 * 12,
        "fresh_scenes": old.BLOCKS * 8,
        "replays_per_scenario": REPLAYS,
        "changing": changing,
        "stationary": stationary
    }

    save("FALLBACK_RESULTS.json", summary)

    print(json.dumps(summary, indent=2))
    print("FALLBACK EXPERIMENT COMPLETE")

if __name__ == "__main__":
    main()
