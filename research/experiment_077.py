"""Experiment 077: infer causal influence from controlled interventions.

Synthetic structural causal model benchmark; not a physics engine or robot.
Run: python3 research/experiment_077.py --test
     python3 research/experiment_077.py
"""
import argparse
import json
import random
import unittest


def intervene(parent, child, *, rng, coupled, noise=0.005):
    delta = rng.choice((-1.0, 1.0)) * rng.uniform(0.15, 0.75)
    response = (delta if coupled else 0.0) + rng.uniform(-noise, noise)
    return delta, response


def infer_edge(parent, child, oracle, *, rng, repeats=12, threshold=0.5):
    if repeats < 1:
        raise ValueError("repeats must be positive")
    ratios = []
    for _ in range(repeats):
        dx, dy = intervene(parent, child, rng=rng, coupled=oracle.get((parent, child), False))
        ratios.append(dy / dx)
    gain = sum(ratios) / len(ratios)
    return {"gain": gain, "edge": abs(gain) >= threshold}


def benchmark(seed=77, trials=100, repeats=12):
    if trials < 1 or repeats < 1:
        raise ValueError("trials and repeats must be positive")
    rng = random.Random(seed)
    nodes = ("table", "apple", "lamp", "floor")
    oracle = {("table", "apple"): True, ("floor", "table"): True}
    pairs = [(a, b) for a in nodes for b in nodes if a != b]
    tp = fp = tn = fn = 0
    for _ in range(trials):
        for a, b in pairs:
            predicted = infer_edge(a, b, oracle, rng=rng, repeats=repeats)["edge"]
            truth = oracle.get((a, b), False)
            if predicted and truth: tp += 1
            elif predicted: fp += 1
            elif truth: fn += 1
            else: tn += 1
    return {"experiment": "077", "seed": seed, "trials": trials, "repeats": repeats,
            "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
            "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None,
            "limitations": [
                "Uses an oracle-defined synthetic causal model, not learned visual perception",
                "Interventions are simulated and have no physical cost or safety constraints",
                "No confounding, nonlinear coupling, occlusion, or contact discontinuity",
                "Causal direction is assumed identifiable from isolated interventions",
                "No robot task completion or PyBullet results are claimed"]}


class Tests(unittest.TestCase):
    def test_true_coupling(self):
        self.assertTrue(infer_edge("table", "apple", {("table", "apple"): True}, rng=random.Random(3))["edge"])

    def test_uncoupled(self):
        self.assertFalse(infer_edge("lamp", "apple", {}, rng=random.Random(3))["edge"])

    def test_directionality(self):
        oracle = {("table", "apple"): True}
        self.assertFalse(infer_edge("apple", "table", oracle, rng=random.Random(3))["edge"])

    def test_reproducible(self):
        self.assertEqual(benchmark(seed=12), benchmark(seed=12))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            benchmark(trials=0)

    def test_confusion_counts(self):
        b = benchmark(trials=10)
        self.assertEqual(sum(b["confusion"].values()), 120)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--test", action="store_true")
    p.add_argument("--trials", type=int, default=100)
    p.add_argument("--seed", type=int, default=77)
    args = p.parse_args()
    if args.test:
        unittest.main(argv=["experiment_077.py"])
    else:
        print(json.dumps(benchmark(seed=args.seed, trials=args.trials), indent=2))
