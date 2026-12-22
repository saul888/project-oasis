import os
import json
import lzma
import random

from pathlib import Path
from collections import defaultdict, deque
from statistics import mean

from availability_policy import route, THRESHOLD

SOURCE = Path(os.environ["SOURCE"])
OUT = Path(os.environ["OUT"])

REPLAYS = 256
WINDOW = 24
EXPLORATION = 0.10
PRIOR_WEIGHT = 8

POLICIES = (
    "always_probe",
    "always_hidden",
    "original_OASIS",
    "frozen_learned",
    "online_adaptive",
)

def load(name):
    table = {}

    with lzma.open(
        SOURCE / f"{name}_runs.jsonl.xz", "rt"
    ) as f:
        for line in f:
            record = json.loads(line)
            row = record["run"]

            key = (
                record["condition"],
                row["scene"]["seed"],
                row["arm"],
                row["side"]
            )

            if key in table:
                raise ValueError("Duplicate execution")

            first = int(
                row["stable"] and row["release"] == 1
            )

            rescue = int(
                row["stable"] and row["release"] == 2
            )

            table[key] = (first, rescue)

    return table

def outcome(table, condition, seed, side, action):
    arm = (
        "read" if action == "probe"
        else route(1, side)
    )

    return table[condition, seed, arm, side]

def learn_prior(table, seeds):
    result = {}

    for action in ("probe", "hidden"):
        rows = [
            outcome(
                table, "baseline", seed, side, action
            )
            for seed in seeds
            for side in (-1, 1)
        ]

        first = sum(f for f, r in rows)
        failures = len(rows) - first
        rescue = sum(r for f, r in rows)

        result[action] = (
            (first + 1) / (len(rows) + 2),
            (rescue + 1) / (failures + 2)
        )

    return result

class Learner:
    def __init__(self, prior, adaptive):
        self.prior = prior
        self.adaptive = adaptive

        self.memory = {
            a: deque(maxlen=WINDOW)
            for a in ("probe", "hidden")
        }

    def estimates(self, action):
        p_first, p_rescue = self.prior[action]
        rows = self.memory[action]

        first = (
            PRIOR_WEIGHT * p_first
            + sum(f for f, r in rows)
        ) / (PRIOR_WEIGHT + len(rows))

        visible_failures = [
            r for f, r in rows
            if f == 0 and r is not None
        ]

        rescue = (
            PRIOR_WEIGHT * p_rescue
            + sum(visible_failures)
        ) / (
            PRIOR_WEIGHT + len(visible_failures)
        )

        return first, rescue

    def choose(self, q, explore, random_action):
        if explore:
            return random_action

        def value(action):
            first, rescue = self.estimates(action)

            return first + (1 - first) * q * rescue

        return max(
            ("probe", "hidden"),
            key=value
        )

    def update(self, action, first, rescue, shutter):
        if not self.adaptive:
            return

        # Learn only from the selected action.
        # Recovery outcomes are censored when
        # the recovery camera is unavailable.

        observed_rescue = (
            rescue if not first and shutter
            else None
        )

        self.memory[action].append(
            (first, observed_rescue)
        )

def main():
    print("=== LOAD SIMULATION EVIDENCE ===")

    train = load("training")
    test = load("heldout")

    train_seeds = sorted({
        k[1] for k in train
    })

    test_seeds = sorted({
        k[1] for k in test
    })

    assert not set(train_seeds) & set(test_seeds)
    assert len(train_seeds) == 32
    assert len(test_seeds) == 64

    for condition in ("baseline", "noise_only"):
        for seed in test_seeds:
            for side in (-1, 1):
                for action in ("probe", "hidden"):
                    outcome(
                        test, condition, seed,
                        side, action
                    )

    prior = learn_prior(train, train_seeds)

    print("Training scenes:", len(train_seeds))
    print("Replay scenes:", len(test_seeds))
    print("Initial learned estimates:")
    print(json.dumps(prior, indent=2))

    totals = defaultdict(list)
    replay_results = []

    print("\n=== ONLINE ADAPTATION REPLAYS ===")

    for replay in range(REPLAYS):
        rng = random.Random(2027125 + replay)

        seeds = list(test_seeds)
        rng.shuffle(seeds)

        learners = {
            "frozen_learned": Learner(
                prior, adaptive=False
            ),
            "online_adaptive": Learner(
                prior, adaptive=True
            ),
        }

        results = defaultdict(list)

        for index, seed in enumerate(seeds):
            condition = (
                "baseline" if index < 32
                else "noise_only"
            )

            phase = (
                "before_change" if index < 32
                else "after_change"
            )

            side = rng.choice((-1, 1))

            # Hypothetical camera availability forecast.
            q = rng.random()
            shutter = rng.random() < q

            explore = rng.random() < EXPLORATION

            random_action = rng.choice(
                ("probe", "hidden")
            )

            actions = {
                "always_probe": "probe",
                "always_hidden": "hidden",
                "original_OASIS": (
                    "probe" if q < THRESHOLD
                    else "hidden"
                ),
            }

            for name, learner in learners.items():
                actions[name] = learner.choose(
                    q, explore, random_action
                )

            for policy, action in actions.items():
                first, rescue = outcome(
                    test, condition, seed,
                    side, action
                )

                success = int(
                    first or (shutter and rescue)
                )

                results[policy, phase].append(success)
                results[policy, "overall"].append(success)

                if policy in learners:
                    learners[policy].update(
                        action, first, rescue, shutter
                    )

        record = {}

        for key, values in results.items():
            rate = mean(values) * 100
            totals[key].append(rate)
            record["/".join(key)] = rate

        replay_results.append(record)

        if (replay + 1) % 32 == 0:
            print(
                f"Completed {replay + 1}/{REPLAYS}",
                flush=True
            )

    summary = {
        "status": "exploratory_online_replay",
        "new_physics_executions": 0,
        "unique_replay_scenes": len(test_seeds),
        "replays": REPLAYS,
        "episodes_per_policy": (
            REPLAYS * len(test_seeds)
        ),
        "window": WINDOW,
        "exploration": EXPLORATION,
        "prior_weight": PRIOR_WEIGHT,
        "initial_estimates": prior,
        "success_percent": {},
    }

    for phase in (
        "before_change",
        "after_change",
        "overall"
    ):
        summary["success_percent"][phase] = {
            policy: round(
                mean(totals[policy, phase]), 4
            )
            for policy in POLICIES
        }

    summary["online_minus_original_pp"] = round(
        mean(
            a - b for a, b in zip(
                totals["online_adaptive", "overall"],
                totals["original_OASIS", "overall"]
            )
        ), 4
    )

    summary["online_minus_frozen_pp"] = round(
        mean(
            a - b for a, b in zip(
                totals["online_adaptive", "overall"],
                totals["frozen_learned", "overall"]
            )
        ), 4
    )

    (OUT / "ONLINE_RESULTS.json").write_text(
        json.dumps(summary, indent=2)
    )

    (OUT / "replay_results.json").write_text(
        json.dumps(replay_results, indent=2)
    )

    print("\n=== FINAL RESULTS ===")
    print(json.dumps(summary, indent=2))
    print("\nEvidence directory:", OUT)
    print("ONLINE LEARNING PILOT COMPLETE")

if __name__ == "__main__":
    main()
