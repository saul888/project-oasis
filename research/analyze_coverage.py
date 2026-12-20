"""Paired inference, action replay and design checks for OASIS 119–121."""

import argparse
import json
import lzma
import math
from dataclasses import asdict

import numpy as np
from adaptation_115 import Target
from recovery_coverage import ARMS, N_BLOCKS, decide, design


def check(ok, message):
    if not ok:
        raise ValueError(message)


def unpack(obs):
    return Target(**obs) if obs is not None else None


def audit(r, job):
    scene, meta, arm, side = job
    check(r["scene"] == asdict(scene) and r["meta"] == meta, "scene mismatch")
    check((r["arm"], r["side"]) == (arm, side), "unpaired or reordered row")
    pulse = arm in ("withheld", "read")
    check(r["pulse"] == pulse, "incorrect pulse")
    h = r["history"]
    check(
        [(e[0], e[1]) for e in h[:3]] == [(240, 0), (768, 1), (2388, "gap")],
        "wrong prefix",
    )
    check(r["frames"] == sum(e[1] != "gap" for e in h) <= 3, "frame count")
    for e in h:
        if e[1] != "gap":
            visible = (
                e[2] + e[3]
                if e[1] != 2 or meta["experiment"] in (121, 122)
                else e[2 if side < 0 else 3]
            )
            check((visible >= 10) == (e[4] is not None), "pixel threshold")
    check(0 < r["steps"] <= 6000, "time limit")
    check(len(r["motion"]) == (3 if pulse else 1), "pulse not matched")
    check(r["motion"][-1][:3] == [1272, "drive", scene.channel], "command timing")
    check(math.isclose(r["motion"][-1][3], scene.gear * scene.travel), "drive distance")
    if pulse:
        for e, t, d in zip(
            r["motion"][:2], (600, 768), (0.03, -0.03 * meta["return_scale"])
        ):
            check(
                e[:3] == [t, "drive", scene.channel]
                and math.isclose(e[3], d * meta["initial_gain"]),
                "pulse geometry",
            )
    first = decide(
        arm,
        side,
        unpack(h[0][-1]),
        unpack(h[1][-1]) if arm == "read" else None,
        scene.travel,
    )
    check(
        first is not None and r["attempted"][0] == [1488, asdict(first)],
        "bad first action",
    )
    check(
        math.isclose(r["first_error"], math.dist([first.x, first.y], r["xy"])),
        "bad first error",
    )
    grasp1 = 0.012 < h[2][2] < 0.067
    release = 1 if grasp1 else 0
    if grasp1:
        check(len(h) == 3 and len(r["attempted"]) == 1, "retry after occupied grasp")
    else:
        check(h[3][:2] == [2628, 2], "recovery time")
        if h[3][-1] is None:
            check(len(h) == 4 and len(r["attempted"]) == 1, "blind retry")
        else:
            check(len(h) == 5 and h[4][:2] == [3528, "gap"], "second gap")
            check(
                len(r["attempted"]) == 2 and r["attempted"][1] == [2628, h[3][-1]],
                "bad second attempt",
            )
            if 0.012 < h[4][2] < 0.067:
                release = 2
    check(release == r["release"], "release mismatch")
    check(
        r["steps"]
        == (3708 if grasp1 else 2988 + 900 * (len(h) == 5) + 960 * (release == 2)),
        "clock mismatch",
    )
    check(
        len(r["maxima"]) == 4 and all(math.isfinite(v) and v >= 0 for v in r["maxima"]),
        "bad scoring sample",
    )
    stable = bool(release) and all(
        x < t for x, t in zip(r["maxima"], (0.045, 0.010, 0.01, 0.1))
    )
    check(stable == r["stable"], "bad stable outcome")


def summarize(rows, experiment, blocks=N_BLOCKS, development=False):
    group = {}
    if experiment == 121:
        from panel_replication import design121

        jobs = design121(blocks, development)
    else:
        jobs = design(experiment, blocks, development)
    for row, job in zip(rows, jobs, strict=True):
        audit(row, job)
        group.setdefault((job[2], job[3]), []).append(row)
    n = blocks * 8
    for i in range(n):
        for arm in ARMS:
            l, r = [group[arm, s][i] for s in (-1, 1)]
            check(
                l["xy"] == r["xy"] and l["history"][:2] == r["history"][:2],
                "unmatched prefix",
            )
            if arm != "hidden_first":
                check(
                    l["attempted"][0] == r["attempted"][0]
                    and l["history"][:3] == r["history"][:3],
                    "crop leaks",
                )
                check(
                    (l["release"] == 1 and l["stable"])
                    == (r["release"] == 1 and r["stable"]),
                    "first success differs",
                )
        for side in (-1, 1):
            a, b = [group[k, side][i] for k in ("read", "withheld")]
            check(
                a["motion"] == b["motion"]
                and a["xy"] == b["xy"]
                and a["history"][:2] == b["history"][:2],
                "unequal probing",
            )
    rng = np.random.default_rng(experiment)
    draw = rng.integers(0, blocks, size=(10000, blocks))

    def stats(d):
        d = d.astype(float)
        perblock = d.reshape(-1, 8).mean(1)
        ci = np.percentile(perblock[draw].mean(1), [2.5, 97.5])
        return [round(float(v), 7) for v in (d.mean(), *ci)]

    measures = {}
    totals = {}
    for (arm, side), g in group.items():
        values = {
            "stable": [r["stable"] for r in g],
            "first": [r["stable"] and r["release"] == 1 for r in g],
            "rescued": [r["stable"] and r["release"] == 2 for r in g],
            "attempts": [len(r["attempted"]) for r in g],
            "lost": [r["frames"] == 3 and r["history"][3][-1] is None for r in g],
            "frames": [r["frames"] for r in g],
            "pulses": [r["pulse"] for r in g],
            "steps": [r["steps"] for r in g],
            "released_unstable": [r["release"] > 0 and not r["stable"] for r in g],
        }
        measures[arm, side] = {k: np.array(v, dtype=int) for k, v in values.items()}
        totals[f"{arm}_{side}"] = {k: sum(v) for k, v in values.items()}
    contrasts = {}
    for a, b in (
        ("read", "withheld"),
        ("withheld", "nominal"),
        ("read", "nominal"),
        ("hidden_first", "read"),
        ("opposite", "nominal"),
    ):
        for side in (-1, 1):
            left, right = measures[a, side], measures[b, side]
            diff = left["stable"] - right["stable"]
            contrasts[f"{a}-{b}_{side}"] = {
                "wins": int((diff == 1).sum()),
                "losses": int((diff == -1).sum()),
                "mean_lo_hi": {k: stats(left[k] - right[k]) for k in left},
            }

    def effect(side):
        return measures["read", side]["stable"] - measures["withheld", side]["stable"]

    interaction = effect(1) - effect(-1)
    bd = interaction.reshape(-1, 8).sum(1)
    pos = int((bd > 0).sum())
    neg = int((bd < 0).sum())
    p = min(
        1.0,
        2
        * sum(math.comb(pos + neg, i) for i in range(min(pos, neg) + 1))
        / 2 ** (pos + neg),
    )
    return {
        "experiment": experiment,
        "scenes": n,
        "runs": 10 * n,
        "totals": totals,
        "paired": contrasts,
        "interaction": stats(interaction),
        "positive_negative_zero": [pos, neg, blocks - pos - neg],
        "block_sign_p": p,
        "blocks": bd.tolist(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("experiment", type=int, choices=(119, 120, 121))
    parser.add_argument("trace")
    parser.add_argument("--blocks", type=int, default=N_BLOCKS)
    parser.add_argument("--development", action="store_true")
    args = parser.parse_args()
    with lzma.open(args.trace, "rt") as stream:
        print(
            json.dumps(
                summarize(
                    map(json.loads, stream),
                    args.experiment,
                    args.blocks,
                    args.development,
                ),
                indent=2,
            )
        )
