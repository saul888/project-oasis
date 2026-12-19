# Experiment 062 — late commitment revalidation: held-out results

**Status: completed, audited, mixed/negative integrative result. Do not replace the existing controller.** [Frozen pre-test protocol](EXPERIMENT_062_LATE_COMMITMENT_PROTOCOL.md). All 160 originally specified trials executed locally on Python 3.12.16, Node v24.24.0, PyBullet 3.2.7, NumPy 1.26.4, OPENBLAS_NUM_THREADS=1. Eight seeds 62051–62058 × five families × four policies. No held-out results were discarded, replaced or used to tune the frozen source. Local development used different seeds; the single-view prototype showed occlusion failures, and two views were selected before the held-out test. Existing controllers and 061 code remain unchanged.

## Results
| Policy | True-task success | First attempt success | Sensing queries | RGB-D renders | Moves | Retries | Off-goal releases | Decision+action wall time (s total) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| legacy 033 | 28/40 | 7/40 | 288 | 576 | 603 | 51 | 51 | 61.9 |
| single-refresh | 24/40 | 23/40 | 411 | 822 | 501 | 34 | 8 | 68.7 |
| full-three | 24/40 | 23/40 | 1158 | 2316 | 492 | 34 | 8 | 155.2 |
| adaptive-two-three | 24/40 | 23/40 | 790 | 1580 | 492 | 34 | 8 | 111.8 |

A sensing query renders two oblique views. Off-goal releases include intentional recovery releases away from the destination; they are not automatically unsafe, accidental, or final-task failures. All reported controller successes matched the evaluator's success metric; the new policies each recorded two simulated drops compared to zero in legacy. Timing is descriptive single-run wall time, no hardware speed claim.

Adaptive had 31.78% fewer sensing queries than fixed-three (368 fewer); lower in all 40 matched trials with identical final success, first-attempt success, moves and off-goal release counts. It was not better than single-refresh on any matched final success; nine fewer total moves against 379 more sensing queries. Relative to legacy, adaptive succeeded where legacy failed on 4 matched trials, failed where legacy succeeded on 8, and tied on 28. It improved first-attempt success in 18 cases, worsened in 2 and tied in 20; final success was 24/40 versus 28/40, so the controller is not a general upgrade. Lower retry totals partly reflect abstention/failure to reach manipulation. Do not describe the redundant sensing or checkpoint strategy as a general efficiency improvement.

### Success by task family (out of 8)
| Family | legacy | single-refresh | full-three | adaptive |
|---|---:|---:|---:|---:|
| static | 8 | 6 | 6 | 6 |
| source-twice | 8 | 4 | 4 | 4 |
| goal-late | 4 | 5 | 5 | 5 |
| goal-late-noisy | 4 | 5 | 5 | 5 |
| combined-late | 4 | 4 | 4 | 4 |

All policies experienced all 32 scheduled source shifts. Legacy reached all 24 scheduled goal shifts and all 16 first-report corruptions; each new policy reached 16/24 goal shifts and 10/16 potential corruptions because earlier failures prevented the remaining events. This is an intention-to-test grid, not a comparison restricted to successful arrivals. Action-boundary disturbances are not fixed wall-clock events; they happen after the relevant move settles, rather than continuously while the action is in flight. In particular, the test does not establish safety throughout approach/descent or arbitrary unfolding environments.

## Critical post-hoc diagnosis
The held-out evidence corrected a preliminary occlusion hypothesis: **all 378 adaptive checks accepted a report** (368 two-read and 10 three-read), all 10 noisy cases that reached the injected report escalated to three, zero checks were rejected. Nonetheless, 14 of 16 failed adaptive trials terminated with unresolved source commitment; two lost contact on transport. Source observation estimates could oscillate after replanning to a slightly different robot configuration; agreement at a stationary query does not ensure pose-independent accuracy across adjacent checkpoints.

Post-hoc criterion: consecutive accepted source observations where the current phase was source-commit, estimated XY displacement >20 mm, evaluator truth displacement <2 mm. 174/238 qualifying comparisons met this criterion (33/40 adaptive trials), all 14 source-unresolved failures exhibited multiple apparent static shifts. This diagnostic is descriptive, not a causal intervention. Forty of 378 accepted adaptive estimates had >20 mm absolute XY error (36 in failed source-commit checks, 4 in successful source-commit checks). Median accepted error was 12.73 mm; 95th percentile 20.21 mm; max 21.12 mm. Example: static seed 62051, actual object motion nearly zero while reported displacement was 29.03 mm. Same-view repeated reports remove isolated outliers, but cannot correct correlated view-dependent localization bias. Changing the arm pose changes mask geometry/occlusion. The trace demonstrates apparent shifts; precisely isolating projection bias vs changing mask visibility vs pose-dependent camera selection remains for the next study.

## Independent checks
- 160-row Cartesian grid, original console summaries vs saved row records, event times, matched scenario configurations, first post-shift corruption rules, ground-truth placement, frame counts, image counts, move counts, retry metrics, paired comparison totals, all source traces and seed-file SHA-256 digests checked. The audit reconstructed all 378 adaptive and 378 full-three observation decisions; 756 conditional geometric bound checks. The per-check epsilon is computed from observed honest errors in this audit, not a previously validated sensing guarantee.
- Separate 3,000 synthetic cases per acquisition policy (not physical evidence), with honest radial error bounds 0–20 mm, missing or one arbitrary report, independently verified 2,455 accepted and 545 rejected each, zero bound violations among accepted. Fixed three used 9,000 reads; adaptive used 7,767 (13.7% fewer). Constructed two-correlated-error counterexample produced an undetected 0.2 m false accepted estimate, beyond the declared one-outlier model. [Geometry test output](results/experiment-062-geometry-test.json).

## Evidence
[Audit index, aggregate metrics, diagnostics and source hashes](results/experiment-062-late-commitment-index.json). Eight full seed chunks are base64 text of gzip-compressed JSON arrays (each includes all raw trial observations, ground truth confined to evaluator trace, actions, releases, perturbations and check records). Exact persisted blob hashes were verified after upload. [Development seed 62003 full result](results/experiment-062-development-seed62003.json.gz.b64) is a separate prototype smoke result, not included in held-out evidence. Original full output SHA-256 c6e8c63f3e378e445b46445297271151f3bc12599a33cebae2722b9503bf21e3; source and archive digests in index.

```sh
python -m pip install -r experiments/external-pybullet/requirements.txt
OPENBLAS_NUM_THREADS=1 python experiments/external-pybullet/late_commitment.py --output late-commitment.json
python experiments/external-pybullet/late_commitment_audit.py late-commitment.json
python experiments/external-pybullet/late_commitment_audit.py docs/oasis/results/experiment-062-late-commitment-index.json
python experiments/external-pybullet/late_commitment_failure_analysis.py docs/oasis/results/experiment-062-late-commitment-index.json
python experiments/external-pybullet/late_commitment_geometry_test.py --output geometry-test.json
```

## Research gate: no priority claim
The redundant read strategy is an elementary conditional bound and is not an original discovery. Task-oriented perception and online replanning with partial observability are established: Kaelbling & Lozano-Pérez (2013), [Integrated Task and Motion Planning in Belief Space](https://doi.org/10.1177/0278364913484072); Garrett et al. (2020), [Online Replanning in Belief Space for Partially Observable Task and Motion Problems](https://arxiv.org/abs/1911.04577); [context-specific observers](https://doi.org/10.3389/frobt.2026.1847701). This is not a complete priority search. Eight seed clusters, deterministic engineered colors/shapes, no arbitrary moving table, no physical hardware. The adaptive result is a mixed outcome: resource saving vs fixed redundancy and stronger first-attempt performance, worse final-task success compared with legacy.

Next experiment should test action-dependent observability/change validation rather than repeatedly averaging biased reports. A candidate is to retain per-view estimates and visibility/geometry quality instead of winner-by-pixel-count, explicitly distinguish physical change from pose-induced observation change, and re-observe from a different robot/view configuration when evidence is nonidentifying. Develop using a separate diagnostic subset, use fresh held-out seeds, retain the prior 061 task-conditioned bounded-error certificate as the stronger candidate research direction, and test whether its guarantees can extend across moving actuation boundaries without resetting cumulative budgets. 062 alone neither establishes novelty nor general robot adaptation.
