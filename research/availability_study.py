"""122: integrate an independent recovery-frame shutter over fresh panel scenes."""

import argparse
import json
import lzma
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from analyze_coverage import audit, check
from availability_policy import THRESHOLD, route
from panel_replication import design121, trial

BLOCKS = 48
ARMS = ("nominal", "opposite", "read")


def jobs(blocks=BLOCKS):
    for j in design121(blocks, start=91500, experiment=122):
        if j[2] in ARMS:
            yield j


def integrate(row, lo, hi):
    """Unnormalized integrals for a uniform prior over shutter availability."""
    first = int(row["stable"] and row["release"] == 1)
    rescue = int(row["stable"] and row["release"] == 2)
    retry = int(len(row["attempted"]) == 2)
    mass, visible = hi - lo, (hi**2 - lo**2) / 2
    return np.array(
        [first * mass + rescue * visible, mass + retry * visible, mass * row["pulse"]]
    )


def evaluate(rows, blocks=BLOCKS):
    table = {}
    for row, job in zip(rows, jobs(blocks), strict=True):
        audit(row, job)
        key = (row["scene"]["seed"], row["arm"], row["side"])
        check(key not in table, "duplicate")
        table[key] = row
    t = THRESHOLD
    n = blocks * 8
    estimates = {}
    for seed in range(91500, 91500 + n):
        for arm in ARMS:
            left, right = (table[seed, arm, s] for s in (-1, 1))
            check(
                left["history"][:3] == right["history"][:3]
                and left["attempted"][0] == right["attempted"][0]
                and left["xy"] == right["xy"]
                and (left["stable"] and left["release"] == 1)
                == (right["stable"] and right["release"] == 1),
                "inconsistent paired first attempt",
            )
        for side in (-1, 1):
            low = route(0, side)
            high = route(1, side)
            for name, a, b in (
                *((arm, arm, arm) for arm in ARMS),
                ("hidden", high, high),
                ("route", low, high),
                ("inverted", high, low),
            ):
                value = integrate(table[seed, a, side], 0, t) + integrate(
                    table[seed, b, side], t, 1
                )
                estimates.setdefault(name, []).append(value)
    stats = {k: np.array(v).reshape(n, 2, 3) for k, v in estimates.items()}
    rng = np.random.default_rng(122)
    draw = rng.integers(0, blocks, size=(10000, blocks))

    def summarize(values):
        cells = values.reshape(blocks, 8, 2).mean((1, 2))
        lo, hi = np.percentile(cells[draw].mean(1), [2.5, 97.5])
        return [round(float(x), 8) for x in [cells.mean(), lo, hi]]

    def means(v):
        return [round(float(x), 8) for x in v.mean((0, 1))]

    return {
        "scenes": n,
        "runs": len(table),
        "threshold": t,
        "rate_attempts_pulses": {k: means(v) for k, v in stats.items()},
        "route_minus_comparator": {
            k: summarize(stats["route"][:, :, 0] - v[:, :, 0])
            for k, v in stats.items()
            if k != "route"
        },
        "first_rescue_retry_counts_per_768": {
            k: [
                sum(
                    (
                        r["stable"] and r["release"] == 1,
                        r["stable"] and r["release"] == 2,
                        len(r["attempted"]) == 2,
                    )[i]
                    for (_, arm, _), r in table.items()
                    if arm == k
                )
                for i in range(3)
            ]
            for k in ARMS
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("trace")
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    if args.run:
        with (
            lzma.open(args.trace, "xt") as stream,
            ProcessPoolExecutor(args.workers) as pool,
        ):
            for r in pool.map(trial, jobs()):
                print(
                    json.dumps(r, separators=(",", ":"), allow_nan=False), file=stream
                )
    with lzma.open(args.trace, "rt") as stream:
        print(json.dumps(evaluate(map(json.loads, stream)), indent=2))
