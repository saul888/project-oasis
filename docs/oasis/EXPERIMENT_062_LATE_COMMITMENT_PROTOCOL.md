# Experiment 062 — late commitment revalidation (frozen pilot protocol)

Status at this commit: development smoke cases only; held-out trials not yet run. This extends the existing Panda simulation, not the existing default controller. Prior experiments 030/033 already handle early source relocation and goal changes before transport. The new test intentionally moves the goal **after** the first transport command and moves the pickup object twice, including after a subsequent approach command. This is a controlled phase-triggered disturbance, not a fixed wall-clock event or continual motion. Events occur after a move settles, before the next observation. No event label or truth pose enters the controller.

## Test policies
- legacy: existing revision.py residual controller with its original retry and verification logic, using the same new external sensor.
- single-refresh: same new bounded source/goal checkpoint controller as the next two policies, but one observation per check.
- full-three: three observations per check, require an agreeing pair (XY separation at most 0.012 m), use componentwise median with three present, otherwise agreeing-pair midpoint.
- adaptive-two-three: two observations, accept agreeing pair midpoint, acquire third only upon disagreement/missing report, then same rule as full-three. No agreement means abstain/retry within bounded budget. This is a fixed redundancy strategy/ablation, not a globally optimal sensing policy.

All use the same two oblique fixed RGB-D views and pixel-mask localization; choose the label observation with more mask pixels. Each sensing query renders two images. New policies have identical source/goal approach, grasp, transport, recovery, retry and verification routines, with only acquisition rule varied. The new controller checks after every source approach and goal arrival before committing descent. Each per-attempt source and goal loop is capped at four; three total attempts. A 0.020 m XY shift triggers repositioning. No robot pose or simulator IDs are passed via IO. Grasp/release contact and truth are independent evaluator records. Existing revision.py, unified.py and 061 files stay unchanged.

## Frozen held-out grid
Seeds 62051–62058, five families (static, source-twice, goal-late, goal-late-noisy, combined-late), four policies: 160 matched simulated trials. Seed parity selects red cube vs magenta cylinder and shift direction; seeded position jitter is shared. No held-out seed used in development. Development seeds 62001–62003: the first single-view prototype had serious source occlusion; two-view sensor shared across all modes corrected the issue on the next smoke case. Preliminary development results are not pooled into the held-out test. Any remaining failures in the frozen run must be preserved rather than replaced/tuned.

Two source shifts are scheduled after first and second open-gripper high source approaches; one goal shift after first closed-gripper high transport to the destination. Event coverage is measured because a policy may fail to reach a scheduled event. One synthetic goal localization outlier is injected on the same ordinal first sensing query after the physical goal shift for the two noisy families, only if the goal was observed. The underlying RGB-D images are actually rendered, but the outlier is a controlled corruption of the numeric report, not a validated camera noise model. The event schedule and offset are policy-independent given the action boundary, but physical time and visibility can differ. Raw and reported observations, sample ordinal, truth for evaluator, actions and event log are retained.

## Evaluation commitments
Primary descriptive comparison: true-target placements, first-attempt success, sensing queries and actual rendered images, wrong-target releases, robot moves, retries and measured execution time. Compare adaptive vs full-three for redundancy savings, vs single-refresh for effect of handling report disagreement, and vs legacy for overall checkpoint strategy. Report paired win/tie/loss and family outcomes, all failed runs, actual event coverage, and disagreements/escalations. Do not equate successful manipulation of a commanded destination with correctness; the evaluator uses the final actual goal. Check the full Cartesian grid and recompute success and counters from raw evidence. Eight seed clusters, not 160 independent samples; do not claim significance or generalization from this pilot.

## Conditional geometric reasoning, not physical safety
At a stationary checkpoint assume at most one arbitrary outlier per group and every honest XY report is within epsilon of the true location. If two reports agree within delta, one is honest and their midpoint lies within epsilon + delta/2 by the triangle inequality. A three-report componentwise median with two honest reports lies inside their coordinate bounds (Euclidean error at most sqrt(2)*epsilon in 2D); a missing report can cause abstention. No guarantee applies to arbitrary changes after the check or unbounded/correlated sensor errors, and the camera truth error must be checked empirically rather than assumed. The geometry is elementary; the method is not itself a priority claim.

## Research context
Existing work on context-specific observation for robotic decision making (https://doi.org/10.3389/frobt.2026.1847701) and predictive execution monitoring with fallback replanning (https://pmc.ncbi.nlm.nih.gov/articles/PMC13477910/) already establishes broad ideas of monitoring during action execution. This experiment is an integration test, not a comprehensive literature or novelty review.

## Reproduce
```sh
python -m pip install -r experiments/external-pybullet/requirements.txt
OPENBLAS_NUM_THREADS=1 python experiments/external-pybullet/late_commitment.py --output late-commitment.json
```
