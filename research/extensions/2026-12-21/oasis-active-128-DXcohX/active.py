import os
import json
import lzma
import math
import random
from pathlib import Path
from statistics import mean
from collections import defaultdict

BASE = Path(os.environ["BASE"])
OUT = Path(os.environ["OUT"])

REPLAYS = 256
HAZARD = 0.04
COST = 0.01
INFO_WEIGHT = 0.05
THRESHOLD = 4 / 7

ACTIONS = ("probe", "hidden")
REGIMES = ("normal", "changed")

SCENARIOS = (
    "stationary_normal",
    "stationary_changed",
    "deterioration",
    "recovery",
    "repeated_changes"
)

POLICIES = (
    "original",
    "always_hidden",
    "bayesian_greedy",
    "information_gain",
    "active_OASIS",
    "known_regime"
)

model = json.loads(
    (BASE / "calibrated_model.json").read_text()
)

table = {}

with lzma.open(
    BASE / "fresh_runs.jsonl.xz", "rt"
) as f:
    for line in f:
        entry = json.loads(line)
        r = entry["run"]

        key = (
            entry["regime"],
            r["scene"]["seed"],
            r["arm"],
            r["side"]
        )

        assert key not in table

        table[key] = (
            int(r["stable"] and r["release"] == 1),
            int(r["stable"] and r["release"] == 2)
        )

seeds = sorted({k[1] for k in table})

assert len(seeds) == 128
assert len(table) == 1536

def predict(b):
    return HAZARD + (1 - 2 * HAZARD) * b

def coefficients(regime, action):
    m = model[regime][action]
    f = m["first"]
    r = m["rescue"]

    return f, (1 - f) * r

def line(b, action):
    f0, r0 = coefficients("normal", action)
    f1, r1 = coefficients("changed", action)

    return (
        (1-b)*f0 + b*f1
        - COST * (action == "probe"),
        (1-b)*r0 + b*r1
    )

def utility(b, action, q):
    x, y = line(b, action)
    return x + y*q

def future_value(b):
    # Integrate the best action over uniform
    # future recovery-camera availability.

    b = predict(b)

    a0, a1 = line(b, "probe")
    h0, h1 = line(b, "hidden")

    points = [0.0, 1.0]

    if abs(a1-h1) > 1e-12:
        cross = (h0-a0)/(a1-h1)

        if 0 < cross < 1:
            points.append(cross)

    points.sort()

    total = 0.0

    for lo, hi in zip(points, points[1:]):
        mid = (lo+hi)/2

        if a0+a1*mid >= h0+h1*mid:
            x, y = a0, a1
        else:
            x, y = h0, h1

        total += x*(hi-lo) + y*(hi*hi-lo*lo)/2

    return total

def likelihood(regime, action, q):
    f, r = coefficients(regime, action)

    return (
        f,
        (1-f)*(1-q),
        q*r,
        q*(1-f-r)
    )

def possible_updates(b, action, q):
    normal = likelihood("normal", action, q)
    changed = likelihood("changed", action, q)

    for n, c in zip(normal, changed):
        probability = (1-b)*n+b*c

        if probability > 0:
            yield probability, b*c/probability

def entropy(b):
    if b <= 0 or b >= 1:
        return 0.0

    return -b*math.log2(b)-(1-b)*math.log2(1-b)

def choose(policy, b, q):

    def score(action):
        value = utility(b, action, q)

        if policy == "information_gain":
            remaining = sum(
                p*entropy(post)
                for p, post in possible_updates(
                    b, action, q
                )
            )

            value += INFO_WEIGHT*(
                entropy(b)-remaining
            )

        elif policy == "active_OASIS":
            value += sum(
                p*future_value(post)
                for p, post in possible_updates(
                    b, action, q
                )
            )

        return value

    return max(ACTIONS, key=score)

def posterior(b, action, q, observation):
    n = likelihood(
        "normal", action, q
    )[observation]

    c = likelihood(
        "changed", action, q
    )[observation]

    denominator = (1-b)*n+b*c

    return b*c/denominator if denominator else b

def regime_at(scenario, i, n):
    if scenario == "stationary_normal":
        return "normal"

    if scenario == "stationary_changed":
        return "changed"

    if scenario == "deterioration":
        return "normal" if i < n//2 else "changed"

    if scenario == "recovery":
        return "changed" if i < n//2 else "normal"

    return (
        "normal"
        if (i//(n//4)) % 2 == 0
        else "changed"
    )

# Basic mathematical consistency checks.
for b in (0.05, 0.25, 0.5, 0.75, 0.95):
    for q in (0.1, 0.5, 0.9):
        for action in ACTIONS:
            updates = list(
                possible_updates(b, action, q)
            )

            assert abs(
                sum(p for p, post in updates)-1
            ) < 1e-9

            assert abs(
                sum(p*post for p, post in updates)-b
            ) < 1e-9

            assert sum(
                p*future_value(post)
                for p, post in updates
            ) >= future_value(b)-1e-9

print("MATHEMATICAL CHECKS PASSED")

def evaluate(scenario):
    totals = defaultdict(list)
    records = []

    for replay in range(REPLAYS):

        rng = random.Random(2027128+replay)

        order = seeds.copy()
        rng.shuffle(order)

        beliefs = {
            p: 0.05
            for p in (
                "bayesian_greedy",
                "information_gain",
                "active_OASIS"
            )
        }

        outcomes = defaultdict(list)
        probes = defaultdict(list)

        for i, seed in enumerate(order):
            regime = regime_at(
                scenario, i, len(order)
            )

            side = rng.choice((-1, 1))
            q = rng.random()
            shutter = rng.random() < q

            for p in beliefs:
                beliefs[p] = predict(beliefs[p])

            actions = {
                "original": (
                    "probe" if q < THRESHOLD
                    else "hidden"
                ),
                "always_hidden": "hidden",
                "known_regime": choose(
                    "bayesian_greedy",
                    float(regime == "changed"),
                    q
                )
            }

            for p, b in beliefs.items():
                actions[p] = choose(p, b, q)

            for p, action in actions.items():

                arm = (
                    "read" if action == "probe"
                    else (
                        "opposite" if side == 1
                        else "nominal"
                    )
                )

                first, rescue = table[
                    regime, seed, arm, side
                ]

                success = int(
                    first or (shutter and rescue)
                )

                outcomes[p].append(success)
                probes[p].append(
                    int(action == "probe")
                )

                if p in beliefs:
                    observation = (
                        0 if first else
                        1 if not shutter else
                        2 if rescue else 3
                    )

                    beliefs[p] = posterior(
                        beliefs[p], action,
                        q, observation
                    )

        record = {}

        for p in POLICIES:
            success = mean(outcomes[p])
            probe_rate = mean(probes[p])

            record[p] = {
                "success": success,
                "probe_rate": probe_rate,
                "utility": success-COST*probe_rate
            }

            for metric, value in record[p].items():
                totals[p, metric].append(value)

        records.append(record)

        if (replay+1) % 32 == 0:
            print(
                f"{scenario}: {replay+1}/{REPLAYS}",
                flush=True
            )

    return {
        p: {
            metric: round(
                100*mean(totals[p, metric]), 4
            )
            for metric in (
                "success", "probe_rate", "utility"
            )
        }
        for p in POLICIES
    }, records

results = {}
details = {}

for scenario in SCENARIOS:
    results[scenario], details[scenario] = evaluate(
        scenario
    )

overall = {
    p: {
        metric: round(mean(
            results[s][p][metric]
            for s in SCENARIOS
        ), 4)
        for metric in (
            "success", "probe_rate", "utility"
        )
    }
    for p in POLICIES
}

summary = {
    "status": "exploratory_replay",
    "new_physics_executions": 0,
    "unique_scenes": len(seeds),
    "replays_per_scenario": REPLAYS,
    "probe_cost": COST,
    "information_weight": INFO_WEIGHT,
    "hazard": HAZARD,
    "scenario_results": results,
    "overall": overall,
    "active_minus_greedy_utility_pp": round(
        overall["active_OASIS"]["utility"]
        - overall["bayesian_greedy"]["utility"], 4
    ),
    "active_minus_information_gain_utility_pp": round(
        overall["active_OASIS"]["utility"]
        - overall["information_gain"]["utility"], 4
    )
}

(OUT / "ACTIVE_RESULTS.json").write_text(
    json.dumps(summary, indent=2)
)

(OUT / "replay_details.json").write_text(
    json.dumps(details, indent=2)
)

print(json.dumps(summary, indent=2))
print("ACTIVE UNCERTAINTY EXPERIMENT COMPLETE")
