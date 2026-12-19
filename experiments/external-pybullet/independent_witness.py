"""075: finite-population task-scoped independent witness sampling.

Conditional certificate only: assumes a fixed claimed frame, independent accurate
reference observations and a public preregistered critical set. Sampling without
replacement detects mismatch, not physical freshness in unchanged scenes.
"""
from fractions import Fraction
from math import comb
import random


def miss_probability(n, d, k):
    """Exact probability of missing all d mismatches in k uniform probes."""
    if not 0 <= d <= n or not 0 <= k <= n:
        raise ValueError("invalid population")
    return Fraction(comb(n-d, k), comb(n, k)) if k <= n-d else Fraction(0)


def minimum_probes(n, d, alpha):
    if not 1 <= d <= n or not 0 < alpha < 1:
        raise ValueError("d must be positive; alpha must be between zero and one")
    lo, hi = 0, n
    while lo < hi:
        mid = (lo+hi)//2
        if miss_probability(n,d,mid) <= alpha:
            hi = mid
        else:
            lo = mid+1
    return lo


def audit(claimed, reference, region, max_probes, rng, tolerance=0):
    """Reference is a callable returning the independently captured cell value.

    Freeze claimed frame and region before selecting a random permutation.
    Stop at the first disagreement; all absence/errors fail closed.
    """
    region = tuple(region)
    if len(set(region)) != len(region) or not 0 <= max_probes <= len(region):
        raise ValueError("invalid probe region/budget")
    if tolerance < 0:
        raise ValueError("invalid tolerance")
    indices = rng.sample(region, max_probes)
    observations = []
    for i in indices:
        try:
            actual = reference(i)
            expected = claimed[i]
            disagree = actual is None or abs(actual-expected) > tolerance
        except (KeyError, IndexError, TypeError, ValueError):
            actual, expected, disagree = None, None, True
        observations.append(dict(index=i, expected=expected, actual=actual, disagree=disagree))
        if disagree:
            return dict(ok=False, probes=len(observations), observations=observations)
    return dict(ok=True, probes=len(observations), observations=observations)
