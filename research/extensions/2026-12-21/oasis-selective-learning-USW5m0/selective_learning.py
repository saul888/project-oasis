import os
import json
import lzma
import math
import random

from pathlib import Path
from dataclasses import replace
from collections import defaultdict, deque
from concurrent.futures import ProcessPoolExecutor
from statistics import mean

from panel_replication import design121, trial
from analyze_coverage import audit
from availability_policy import route, THRESHOLD

OUT = Path(os.environ["OUT"])
SOURCE = Path(os.environ["SOURCE"])

BLOCKS = 8
START = 127500
REPLAYS = 256
WINDOW = 24
EXPLORATION = 0.10
PRIOR_WEIGHT = 8
ALARM_THRESHOLD = 3.0
WORKERS = 3

REGIMES = {
    "normal": 0.70,
    "changed": 0.35
}

ACTIONS = ("probe", "hidden")

POLICIES = (
    "always_probe",
    "always_hidden",
    "original_OASIS",
    "original_matched_exploration",
    "frozen_learned",
    "continuous_learning",
    "selective_learning"
)

def save(name, data):
    (OUT / name).write_text(
        json.dumps(data, indent=2, allow_nan=False)
    )

def extract(row):
    return (
        int(row["stable"] and row["release"] == 1),
        int(row["stable"] and row["release"] == 2)
    )

def get_outcome(table, regime, seed, side, action):
    arm = (
        "read" if action == "probe"
        else route(1, side)
    )
    return table[regime, seed, arm, side]

def training_prior():
    table = {}

    with lzma.open(
        SOURCE / "training_runs.jsonl.xz", "rt"
    ) as f:
        for line in f:
            record = json.loads(line)

            if record["condition"] != "baseline":
                continue

            r = record["run"]

            key = (
                "normal",
                r["scene"]["seed"],
                r["arm"],
                r["side"]
            )

            if key in table:
                raise ValueError("Duplicate training row")

            table[key] = extract(r)

    seeds = sorted({k[1] for k in table})

    assert len(seeds) == 32
    assert not set(seeds) & set(
        range(START, START + BLOCKS * 8)
    )

    prior = {}

    for action in ACTIONS:
        rows = [
            get_outcome(
                table, "normal", seed, side, action
            )
            for seed in seeds
            for side in (-1, 1)
        ]

        first = sum(f for f, r in rows)
        rescue = sum(r for f, r in rows)

        prior[action] = (
            (first + 1) / (len(rows) + 2),
            (rescue + 1) / (len(rows) - first + 2)
        )

    return prior

def jobs():
    for regime, agreement in REGIMES.items():
        for scene, meta, arm, side in design121(
            blocks=BLOCKS,
            start=START,
            experiment=122
        ):
            if arm not in (
                "read", "nominal", "opposite"
            ):
                continue

            rng = random.Random(
                8127500 + scene.seed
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

            yield regime, (
                scene, dict(meta), arm, side
            )

def execute(item):
    regime, job = item

    row = trial(job)
    audit(row, job)

    return regime, row

def simulate():
    table = {}
    raw = {}
    count = 0
    total = BLOCKS * 8 * 12

    print(
        f"=== FRESH PHYSICS: {total} RUNS ===",
        flush=True
    )

    with lzma.open(
        OUT / "fresh_runs.jsonl.xz", "xt"
    ) as archive:

        with ProcessPoolExecutor(WORKERS) as pool:

            for regime, row in pool.map(
                execute, jobs(), chunksize=1
            ):
                key = (
                    regime,
                    row["scene"]["seed"],
                    row["arm"],
                    row["side"]
                )

                if key in table:
                    raise ValueError("Duplicate row")

                table[key] = extract(row)

                raw[key] = (
                    row["history"][:3],
                    row["attempted"][0],
                    row["xy"],
                    extract(row)[0]
                )

                archive.write(json.dumps({
                    "regime": regime,
                    "run": row
                }, allow_nan=False) + "\n")

                count += 1

                if count % 24 == 0:
                    print(
                        f"Physics: {count}/{total}",
                        flush=True
                    )

    assert count == total

    for regime in REGIMES:
        for seed in range(
            START, START + BLOCKS * 8
        ):
            for arm in (
                "read", "nominal", "opposite"
            ):
                assert (
                    raw[regime, seed, arm, -1]
                    == raw[regime, seed, arm, 1]
                ), "Unmatched first attempts"

    return table

class Learner:

    def __init__(self, prior, mode):
        self.prior = prior
        self.mode = mode

        self.active = mode == "continuous"
        self.alarm_at = None

        self.memory = {
            a: deque(maxlen=WINDOW)
            for a in ACTIONS
        }

        self.cusum = {
            a: [0.0, 0.0]
            for a in ACTIONS
        }

    def estimates(self, action):

        p_first, p_rescue = self.prior[action]

        if not self.active:
            return p_first, p_rescue

        rows = self.memory[action]

        first = (
            PRIOR_WEIGHT * p_first
            + sum(f for f, r in rows)
        ) / (PRIOR_WEIGHT + len(rows))

        rescues = [
            r for f, r in rows
            if not f and r is not None
        ]

        rescue = (
            PRIOR_WEIGHT * p_rescue
            + sum(rescues)
        ) / (PRIOR_WEIGHT + len(rescues))

        return first, rescue

    def choose(self, q, explore, random_action):

        if explore:
            return random_action

        def score(action):
            first, rescue = self.estimates(action)
            return first + (1 - first) * q * rescue

        return max(ACTIONS, key=score)

    def update(
        self, action, first, rescue, shutter, index
    ):
        if self.mode == "frozen":
            return

        observed = (
            rescue if not first and shutter
            else None
        )

        self.memory[action].append(
            (first, observed)
        )

        if self.mode != "selective" or self.active:
            return

        # Two-sided Bernoulli CUSUM detector.
        # Uses only the selected action's outcome.

        p0 = self.prior[action][0]

        alternatives = (
            max(0.01, p0 - 0.20),
            min(0.99, p0 + 0.20)
        )

        for i, p1 in enumerate(alternatives):

            llr = (
                math.log(p1 / p0)
                if first
                else math.log(
                    (1 - p1) / (1 - p0)
                )
            )

            self.cusum[action][i] = max(
                0.0,
                self.cusum[action][i] + llr
            )

        if max(
            self.cusum[action]
        ) >= ALARM_THRESHOLD:

            self.active = True
            self.alarm_at = index

def replay(table, prior):

    totals = defaultdict(list)
    alarms = []
    records = []

    seeds = list(
        range(START, START + BLOCKS * 8)
    )

    midpoint = len(seeds) // 2

    for repeat in range(REPLAYS):

        rng = random.Random(2027126 + repeat)

        order = seeds.copy()
        rng.shuffle(order)

        learners = {
            "frozen_learned": Learner(
                prior, "frozen"
            ),
            "continuous_learning": Learner(
                prior, "continuous"
            ),
            "selective_learning": Learner(
                prior, "selective"
            )
        }

        scores = defaultdict(list)

        for index, seed in enumerate(order):

            regime = (
                "normal" if index < midpoint
                else "changed"
            )

            phase = (
                "before_change"
                if index < midpoint
                else "after_change"
            )

            side = rng.choice((-1, 1))
            q = rng.random()
            shutter = rng.random() < q

            explore = rng.random() < EXPLORATION
            random_action = rng.choice(ACTIONS)

            original = (
                "probe" if q < THRESHOLD
                else "hidden"
            )

            actions = {
                "always_probe": "probe",
                "always_hidden": "hidden",
                "original_OASIS": original,
                "original_matched_exploration": (
                    random_action
                    if explore
                    else original
                )
            }

            for name, learner in learners.items():
                actions[name] = learner.choose(
                    q, explore, random_action
                )

            for policy, action in actions.items():

                first, rescue = get_outcome(
                    table, regime, seed, side, action
                )

                success = int(
                    first or (shutter and rescue)
                )

                scores[policy, phase].append(
                    success
                )

                scores[policy, "overall"].append(
                    success
                )

                if policy in learners:

                    learners[policy].update(
                        action,
                        first,
                        rescue,
                        shutter,
                        index
                    )

        alarm = learners[
            "selective_learning"
        ].alarm_at

        alarms.append(alarm)

        record = {"alarm_at": alarm}

        for key, values in scores.items():

            rate = mean(values) * 100
            totals[key].append(rate)
            record["/".join(key)] = rate

        records.append(record)

        if (repeat + 1) % 32 == 0:
            print(
                f"Replay: {repeat + 1}/{REPLAYS}",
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
            "before_change",
            "after_change",
            "overall"
        )
    }

    false_alarms = sum(
        a is not None and a < midpoint
        for a in alarms
    )

    detections = [
        a - midpoint + 1
        for a in alarms
        if a is not None and a >= midpoint
    ]

    summary = {
        "status": "exploratory_selective_learning",
        "fresh_physics_executions": BLOCKS * 8 * 12,
        "fresh_scenes": len(seeds),
        "replays": REPLAYS,
        "episodes_per_policy": REPLAYS * len(seeds),
        "success_percent": rates,
        "selective_minus_continuous_pp": round(
            rates["overall"]["selective_learning"]
            - rates["overall"]["continuous_learning"],
            4
        ),
        "selective_minus_original_pp": round(
            rates["overall"]["selective_learning"]
            - rates["overall"]["original_OASIS"],
            4
        ),
        "change_detection": {
            "false_alarms": false_alarms,
            "alarms_after_change": len(detections),
            "no_alarm": sum(
                a is None for a in alarms
            ),
            "mean_detected_delay": (
                mean(detections)
                if detections else None
            )
        }
    }

    save("SELECTIVE_LEARNING_RESULTS.json", summary)
    save("replay_details.json", records)

    print(json.dumps(summary, indent=2))

def main():

    save("experiment_manifest.json", {
        "status": "exploratory",
        "start_seed": START,
        "scenes": BLOCKS * 8,
        "regimes": REGIMES,
        "original_threshold": float(THRESHOLD),
        "window": WINDOW,
        "exploration": EXPLORATION,
        "prior_weight": PRIOR_WEIGHT,
        "alarm_threshold": ALARM_THRESHOLD,
        "replays": REPLAYS
    })

    prior = training_prior()
    save("frozen_prior.json", prior)

    print("=== FROZEN TRAINING PRIOR ===")
    print(json.dumps(prior, indent=2))

    table = simulate()

    print("=== SELECTIVE LEARNING EVALUATION ===")

    replay(table, prior)

    print("SELECTIVE LEARNING COMPLETE")

if __name__ == "__main__":
    main()
