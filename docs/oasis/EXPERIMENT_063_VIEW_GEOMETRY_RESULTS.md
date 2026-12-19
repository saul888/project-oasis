# Experiment 063 — action-relevant multi-view support geometry: held-out results

**Status: successful controlled simulation pilot, independently audited.** [Frozen protocol](EXPERIMENT_063_VIEW_GEOMETRY_PROTOCOL.md), committed before execution. The source estimator and geometric action gate are opt-in; existing 033/061/062 controllers and files are unchanged. Python 3.12.16, PyBullet 3.2.7 and NumPy 1.26.4; local source wheel built with GCC. No held-out seed was dropped, replaced, or used to tune the executed controller.

## Separate perception probe
12 fresh seeds 63101–63112, 11 states each, 132 measured poses and 120 consecutive comparisons (36 actual displacements >20 mm). The four external RGB-D views were physically rendered for each state, 528 images total. The adaptive-prefix count is the number that would be consumed by the sequential rule on those same fixed-pose observations, not a measured wall-time or energy reduction. Occlusion panels are visual-only evaluator interventions and have no collision geometry.

| Estimator | Source present | Center error median (mm) | Correct decisions | Wrong decisions | Ambiguous |
|---|---:|---:|---:|---:|---:|
| 062 largest-mask point (2 views) | 108/132 | 12.71 | 44 | 40 | 36 |
| two-view midpoint | 108/132 | 5.17 | 84 | 0 | 36 |
| fixed four-view midpoint | 132/132 | 3.83 | 120 | 0 | 0 |
| adaptive midpoint | 132/132 | 5.03 | 120 | 0 | 0 |
| two-view interval | 108/132 | 5.17 | 63 | 0 | 57 |
| fixed four-view interval | 132/132 | 3.83 | 113 | 0 | 7 |
| adaptive interval | 132/132 | 5.03 | 86 | 0 | 34 |

On the 108 poses visible to both old and adaptive estimators, median error was 12.71 vs 4.94 mm (descriptive paired visibility subset). All 132 adaptive and fixed-four boxes contained evaluator truth; two-view boxes contained it on all 108 available poses. The 24 poses missing in the original two views were recovered by perpendicular views. Among 36 occlusion-stress transitions, old and two-view midpoint had 36 ambiguous/missing; fixed-four midpoint and adaptive midpoint 36 correct; fixed-four interval 36 definite correct; adaptive interval 18 definite correct and 18 ambiguous. All incorrect old point-estimate decisions were false-move, not missed moves. Adaptive used 355 as-if selected images (76 two-view poses, 21 three-view, 35 four-view) vs 528 fixed four, 32.77% fewer, but had 27 fewer definite interval answers. Point-estimate threshold classification happened to score 120/120 on this grid; it is not a certificate and this result does not establish a guarantee. Interval ambiguity is intentionally not counted as correct.

## Closed-loop manipulation
120 actual PyBullet trials: six new seeds 63051–63056 × five 062 families × four policies. No scripted probe seeds shared with this run. Existing legacy and 062 policies were executed unchanged. The new modes change source measurement and commitment rule, including eliminating repeated identical source observations (no source-report outliers injected); goal revalidation still uses 062 adaptive temporal redundancy and the same injected first goal-report outlier. This comparison does not isolate all components individually.

| Policy | Truth placement | First-attempt | Queries | Actual rendered images | Moves | Retries | Drops | Time, total s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| legacy 033 | 26/30 | 6/30 | 223 | 446 | 450 | 34 | 2 | 46.38 |
| adaptive 062 | 14/30 | 14/30 | 655 | 1310 | 374 | 32 | 0 | 88.64 |
| extent-two | 30/30 | 30/30 | 282 | 564 | 282 | 0 | 0 | 44.78 |
| extent-adaptive | 30/30 | 30/30 | 282 | 564 | 282 | 0 | 0 | 45.05 |

The new modes had identical outcomes on all matched trials. Adaptive geometry improved 16/30 outcomes vs 062 and 4/30 vs legacy, worsened 0 in each comparison. Both geometry policies successfully placed across every one of the five families (6/6 each, including combined late shifts). Legacy failed four combined-late cases; 062 had 16 source-commitment-unresolved cases. 063 adaptive reduced actual rendered images 56.95% and moves 24.60% vs 062. Against legacy, it used **26.46% more images**, but 37.33% fewer moves and higher final/first attempt success. Timing is descriptive single-run local wall time, not hardware speed.

Crucial ablation: no extra view was requested in the task suite (all source acquisitions had sufficient geometry from the first two views). Extra-view scheduling has a demonstrated effect in the separate occlusion probe, not in these ordinary manipulation trials. Thus the improvement in the full task is due to the joint change in source representation and action sufficiency/acquisition policy, not proven adaptive camera selection benefit. Need task-level occluders and stronger competitive baselines in a follow-up.

The 063 modes reached all 24 scheduled source shifts, all 18 scheduled goal shifts and all 12 potential injected goal reports per mode. Legacy likewise reached every event. 062 reached 9/18 goal events and 5/12 corruptions because earlier source failures prevented others. The results include all assigned trials. Off-goal releases: legacy 36 (includes intentional recoveries), 062 and both geometry modes 0. No controller-reported success contradicted final evaluator success. Disturbances occur at settled action boundaries, not continually through a trajectory; robustness against arbitrary changes between validation and contact is not established.

## Matched diagnostic and conditional bounds
Using the post-hoc 062 criterion (estimated shift >20 mm while actual source moved <2 mm): 062 181/219 source comparisons, 25/30 trials affected; each geometry mode 0/54 source comparisons. Counts differ because failed 062 trials repeatedly re-approach. New source estimator median error 4.73 mm over 84 accepted checks per mode, max 6.43 mm; 062 accepted source median error 13.16 mm (281 checks, different controller poses). All 84 source truth locations per geometry mode were inside their support box. All 30 geometrically certified command XY locations per mode were within 20 mm of truth at the checked checkpoint. This is a geometric aiming condition, not proof of collision freedom/grasp success outside the tested simulator.

Separate conditional synthetic invariants, seed 63005: 3,000 cases, 24,000 truth inclusion checks, 9,000 monotonic prefix checks, 10,443 definite movement classifications, 1,557 ambiguous, zero wrong definite under the generated bounds. 12,000 command-bound checks, 9,458 commands passing geometric tolerance, zero true error violations under model. A deliberately common-mode shifted mask gave an erroneous accepted command displaced by 0.10 m outside model. [Bound test evidence](results/experiment-063-bound-test.json). Known upright/axis-aligned cube and cylinder support, accurate segmentation, and configured point error margin are assumptions, not guarantees certified for hardware, rotated objects, unknown geometry, or correlated optical faults.

## Evidence and audit
[Perception index](results/experiment-063-probe-index.json) and [task index](results/experiment-063-task-index.json) contain audited aggregates, exact source blob hashes, original output digests, and per-seed SHA-256 digests. Complete rows archived in adjacent gzip/base64 text chunks. All persisted chunk and index blob hashes verified after upload. Task console rows independently matched saved aggregate row records; audit reconstructed box extrema and gate distances, acquisition prefix decisions, paired scenario grid, final physical placement and counts. Audit of the prior 062 source comparisons was added after the run explicitly as a post-hoc diagnostic; no controller code was altered.

```sh
python experiments/external-pybullet/view_geometry_pack.py docs/oasis/results/experiment-063-probe-index.json --verify
python experiments/external-pybullet/view_geometry_pack.py docs/oasis/results/experiment-063-task-index.json --verify
python experiments/external-pybullet/view_geometry_bound_test.py --output bound-test.json
```
For execution refer to the frozen protocol. Source model and test fixture are intentionally small.

## Research status
This is a meaningful repair of the specific 062 failure; **not evidence of scientific priority or general intelligence**. Established active multiview localization and uncertainty-aware grasping include Kim & Likhachev (ICRA 2016), [Planning for Grasp Selection of Partially Occluded Objects](https://www.cs.cmu.edu/~maxim/files/graspplanning_icra16.pdf), Saut et al. (2014), [Grasping objects localized from uncertain point cloud data](https://doi.org/10.1016/j.robot.2014.07.011), and Potthast et al. (2016), [Active multi-view object recognition](https://www.sciencedirect.com/science/article/pii/S0921889016303554). The simple box intersection and extremal displacement are elementary. The study used 12 probe and 6 task seed clusters, engineered known geometry/colors and fixed camera placements, no real robot and no arbitrary object movement mid-motion. No statistical significance claim. The default controller should not be replaced until further validation.

Next: target model misspecification (rotated/unseen shapes, size uncertainty, shared calibration/corruption) and physically occluded manipulation with competing active-view methods. The more defensible theoretical direction is combining the existing 061 task-conditioned bounded-error acquisition certificate with 063 action-conditioned geometry over moving checkpoints **without forgetting cumulative error/change budgets**. Test the abstract model against exhaustive independent oracles and eventually integrate in the existing simulation; investigate specific related formal methods before making a priority claim.
