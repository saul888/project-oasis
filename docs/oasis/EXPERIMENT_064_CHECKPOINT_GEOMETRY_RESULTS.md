# Experiment 064 — calibrated, cumulative checkpoint geometry results

## Scope and interpretation

This extends Experiment 063, without changing the existing OASIS controllers. The research question is whether a conditional 20 mm horizontal source-command certificate can survive shared localization bias, isolated outliers across time, declared motion, and unfamiliar object geometry. It is a PyBullet RGB-D **pose/command probe**, not an end-to-end robotic manipulation test. The calibration disk is known and fixed in this dedicated probe; faults were injected into rendered measurement extrema, not raw camera hardware. None of the variants requested selective images; each got the same four rendered views.

The protocol and four experiment sources were committed and remotely hash-verified before the held-out simulation (protocol commit `eb75322a42f5f6c4abb1774933732e6980450fbd`). Development used different seeds 64001–64002, and the synthetic oracle was exercised in development. The subsequent contract and minimum enclosing circle checks are explicitly post-protocol diagnostics.

## Conditional guarantee

For each assumed-good subset of view pairs, let U be the intersection of necessary intervals on x+b, and B the interval for the shared unknown XY translation b deduced from observations of a public static reference. For fixed support and error contracts, the projection onto x is the coordinate-wise interval difference U-B clipped to workspace. It is exact in the necessary-box abstraction: a permitted x has a compatible b per axis, not necessarily a physically realizable image. Bias can change between checkpoints.

Maintain boxes annotated by total excluded-pair cost. A subsequent feasible center must belong to a preceding feasible box expanded by declared coordinate-wise drift and to a currently feasible observation box, paying its exclusion cost. Induction gives the exact union of feasible endpoints for the abstract model in real arithmetic. A subset box with a greater or equal cost is redundant whenever another box contains it. A command is authorized only if its worst-case distance over the union's enclosing rectangle is at most 20 mm; an empty set does not authorize a command. A previously authorized command requires a new distance bound after a transition. Numerical padding is conservative for the exercised coordinate ranges, not a formally verified floating-point proof.

The independent development oracle uses integer-aligned necessary intervals and enumerates biases for each point on a 10 mm lattice, then performs min-cost lattice drift propagation. 96 histories, 384 checkpoints, 998,784 grid cost comparisons, 192 true-history inclusion checks, 176 certified legal-history commands, zero violations, 94 inconsistent checkpoints (may include multiple consecutive rejections); peak seven retained branches. The hand-constructed counterexample shows that resetting the cap to one at each checkpoint admits the second of two checkpoints each requiring one exclusion, unlike the cumulative cap of one.

## Related work and priority

This method is not a claim of first discovery. Robust set-membership state estimation with a bounded number of outliers over time and relaxed intersections has substantial prior art: L. Jaulin, “Robust set-membership state estimation; application to underwater robotics,” Automatica 45(1), 202–206 (2009), DOI [10.1016/j.automatica.2008.06.013](https://doi.org/10.1016/j.automatica.2008.06.013). See also S. Rohou et al., *Reliable Robot Localization* (Wiley-ISTE, 2020), for bounded-error localization, and X. Zhang et al., “Improved set-membership-filtering-based state estimation for target localization system,” Measurement (2026), DOI [10.1016/j.measurement.2026.120653](https://doi.org/10.1016/j.measurement.2026.120653). Minimum enclosing circles are standard computational geometry. OASIS's research objective remains demonstrating an original task-conditioned acquisition/adaptation contribution relative to these foundations, not renaming them.

## Held-out results

Twelve held-out seeds, eleven families, four checkpoints each: 528 checkpoints, 2,112 RGB-D renderings. All policies scored on identical records. The full score breakdown by family is in the archive index. The post-protocol measured-assumption diagnostic found zero broad support violations in 1,620 visible raw target reports and zero reference support violations in 1,719 visible references across the 432 in-contract broad-model checkpoints. There were zero declared drift violations across all 396 actual transitions. On the known-support subset, zero nominal support violations in 540 visible target reports and zero reference violations in 573 visible reference reports. This is empirical validation of the specific renderer/scene and contract, not future calibration.

### Known-support stratum (144 checkpoints)

Nominal, shared-bias and single-view-fault families only.

| Policy | Nonempty | Truth in hull | Authorized | Actual error >20 mm among authorized |
|---|---:|---:|---:|---:|
| 063 fixed four, nominal |132|84|132|48|
| Broad uncalibrated |132|84|0|0|
| Calibrated known, no exclusions |132|132|132|0|
| Calibrated broad, no exclusions |132|132|0|0|
| Calibrated broad, local cap 1 |144|144|0|0|
| Calibrated known, local cap 1 |144|144|114|0|
| Calibrated broad, cumulative cap 1 |144|144|0|0|
| Calibrated known, cumulative cap 1 |144|144|123|0|

The cumulative known model includes truth in the actual union at all 144 checkpoints (not just its hull), authorizes 9 more commands than the local cap-one method (7.9% relative; +6.25 percentage points), with zero measured bound violations. Calibrated no-exclusion authorizes more total commands (132) but returns an empty set at all 12 isolated-fault checkpoints. Its zero-bad-view assumption is violated there, and it correctly abstains. Both cap-one nominal trackers authorize all 12 isolated-fault checkpoints without measured violations. The robust model accommodates the contracted fault without resetting the allowance, but incurs uncertainty and cannot dominate no-exclusion authorization counts. The shared-bias family makes the difference in calibration clear: nominal 063 authorizes all 48 shifted commands and all 48 exceed 20 mm; calibrated known no-exclusion authorizes all 48 correctly. The shared-bias shift is an engineered post-render coordinate translation. This is not 48 independent hardware failures.

Stale-command check: there were 87 transitions after a certified known-size cumulative command; blindly reusing it would exceed 20 mm in 54. Prediction with the declared axis drift caps authorizes none of those 87 old commands. That is conservative rejection, not evidence of action success. Fresh observations allow later certificates. No post-validation contact was attempted.

### Broad-support stratum (432 checkpoints)

Includes nine in-contract families. Nominal methods are misspecified on several novelty families; no guarantee there.

| Policy | Nonempty | Truth in hull | Authorized | Actual error >20 mm |
|---|---:|---:|---:|---:|
| 063 fixed four, nominal |190|133|164|48|
| Broad uncalibrated |408|324|133|36|
| Calibrated known, no exclusions |190|190|142|0|
| Calibrated broad, no exclusions |408|408|0|0|
| Calibrated broad, local cap 1 |432|432|0|0|
| Calibrated known, local cap 1 |240|236|160|0|
| Calibrated broad, cumulative cap 1 |432|432|0|0|
| Calibrated known, cumulative cap 1 |211|209|142|0|

The broad cumulative tracker contains the true center in the actual union on all 432 checkpoints, with peak five branches, but **abstains on all 432 commands** at the frozen tolerance. It is not a useful unknown-shape grasp policy yet. The calibrated broader model without exclusions loses 24 checkpoints, including isolated fault in both relevant families. A precise unknown-shape model needs information beyond the necessary support inequalities. For example, even a perfectly seen aligned object with 24 mm half-support and a declared 45 mm half-support under 6 mm point margin can leave 27 mm uncertainty per coordinate in the pure support-inequality abstraction, before calibration uncertainty. Repeated identical views cannot make this bound narrow enough by themselves.

### Out-of-contract negative controls (96 checkpoints)

On all 48 target-only shared translations, the broad tracker accepts a nonempty but incorrect union; it abstains on all due width. The tighter cumulative nominal model falsely authorizes 41 of 48 commands; all 41 exceed 20 mm. This is a direct counterexample to any unconditional claim of reliability. Calibration assumes the reference and target share the same translation on good view reports. The modeled bad-pair allowance cannot cover a target-only shift in every view. The 48 oversize checkpoints produce empty broad and nominal sets. An inconsistent model can be detected in that control, but not universally.

Across all 528 checkpoints, old 063 authorized 212, including 96 actual tolerance violations. Broad cumulative authorized zero, so reporting zero false authorized commands across all would be misleading without the abstention and target-only failure disclosure. Known cumulative authorized 183, with 41 actual tolerance violations (all out of stated model); narrow support is not justified in arbitrary unfamiliar scenes.

### Post-protocol minimum enclosing circle diagnostic

Enumerate vertices of the union of feasible boxes and compute its minimum enclosing circle (standard planar computational geometry). This removes conservatism of the hull corners. For known-support case, 126 vs 123 certificates with no measured actual violations; maximal radius improvement 1.64 mm. For broad cumulative model, maximal improvement 2.46 mm and still **0 of 432** authorizations. Therefore release of the hull approximation alone does not solve the problem. This analysis is post-hoc and not part of a preregistered superiority claim.

## Next experiment

Selective acquisition should reason over explicit shape/pose hypotheses, independently registered reference evidence and task-relevant command alternatives; measure which observation can shrink the **worst-case** command radius or prove safe equivalence despite ambiguity. Compare against static broad envelopes, exhaustive views, nominal shape priors, and existing robust set-membership baselines; include unknown shapes, common-mode target-only faults, stale commands, and withheld adversaries. A shape bound and sensor contract cannot be presumed validated by agreement. Once useful conditional certificates exist, integrate with grasp-and-place simulation and then independently test a real sensor/robot. This experiment is progress and a falsifiable limitation, not evidence of world-first originality or a NeurIPS acceptance guarantee.

## Reproduction and records

Run from repo root with Python 3.12 and PyBullet 3.2.7 / NumPy 1.26.4; `OPENBLAS_NUM_THREADS=1`.

```sh
python experiments/external-pybullet/checkpoint_geometry_oracle_test.py --output oracle.json
python experiments/external-pybullet/checkpoint_geometry_probe.py --output heldout.json > probe.log
python experiments/external-pybullet/checkpoint_geometry_pack.py heldout.json --dest evidence --log probe.log
python experiments/external-pybullet/checkpoint_geometry_pack.py evidence/experiment-064-index.json --verify
python experiments/external-pybullet/checkpoint_geometry_union_diagnostic.py heldout.json union-diagnostic.json
```

The index records per-seed SHA-256 of uncompressed row records, source blobs, raw-output/console hashes, all audit scores, and measured-contract diagnostics. All 528 rows were decoded in original order and independently re-audited. The compressed trace archive stores numeric extrema and poses, not raw image files. Local test results, not CI runs. Do not conflate with physical robot trials.
