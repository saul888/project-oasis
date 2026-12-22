# Experiment 065 — shape-template-free task certificates using reflection and free-space evidence

## Scope

Experiment 064's broad 45 mm support envelope covered all 432 in-contract checkpoints but could not authorize at 20 mm. Experiment 065 tests a different necessary geometric constraint, without changing the earlier OASIS world or controllers. Known exact shape/size and orientation are not supplied (central symmetry, upright orientation, broad support and calibrated camera contracts **are** supplied). This is an RGB-D simulation of two stationary observation checkpoints with a physical Panda model, not a real robot, contact/placement demo, or end-to-end system. The six views per snapshot are all actually rendered; the selected-image counts are paired counterfactual acquisition counts, not timing or energy measurements.

The algorithm, probe, evaluator, projection test and protocol are on the research branch, remotely hash-verified before held-out inspection. Protocol commit `07a66a3335c07d8b00ec10709070bbdce6678e0b`. Development seeds 65001–65002 were used to improve the guard and fix the selector's deterministic tie handling. The final run uses 65051–65060 only. The scalar projection test is development evidence; paired and clairvoyant subset diagnostics are explicitly post-protocol.

## Conditional claim

Cover the continuous target XY workspace by closed 5 mm cells. For every good RGB-D occupied witness p, its true position is assumed within a coordinate-wise 6 mm box. Upright central symmetry about the requested center c implies (2c_x-p_x, 2c_y-p_y, p_z) is occupied. The interval obtained over one uncertain center cell and uncertain p has XY half-width 11 mm and Z half-width 6 mm. Perspective coordinates are linear-fractional over the interval box and attain extrema at vertices when clip-w stays positive. Thus, under the free-pixel-footprint depth contract in the protocol, candidate cells are rejected only when the entire reflected witness box is within contracted free volume. An ordinary depth ray is not itself proof that its complete surrounding footprint is free. Our 6 mm numerical/physical contract is explicit and has not been established for real sensors or all rendered geometries.

For good packets, the broad-support inequalities contain the true center cell and no reflection can lie wholly in valid free space. The added positive-witness check discards mutually inconsistent occupied/depth evidence and the anchor check rejects evidence outside the declared public disk support. If one packet is arbitrarily corrupt, excluding it leaves a subset containing the true cell; taking the union over all exclusions therefore preserves the true cell. This is sound conditional set inclusion, not completeness of the inverse problem or a grasp safety theorem. Empty sets are inconsistent and block authorization. For the proposed command at the midpoint of the enclosing rectangle, the maximum over all retained square corners bounds XY distance to every feasible center. The optional anchor gate requires ≥2 distinct acquired views with valid nontrivial registrations, but does not establish the symmetry or full camera-calibration contract. A common-mode bias consistent with all rays but without independently grounded information is unobservable.

This is a **one bad packet per observation checkpoint** model, not 064's cumulative temporal budget. These components are not yet integrated. The positive/free/anchor checks are necessary, not sufficient, for a model to be appropriate.

## Independent development checks

12,000 scalar-versus-vectorized projection comparisons (4,297 free, 7,703 not free), all matched. Another 12,000 coherent coordinate-shift comparisons matched exactly: translating the target points and candidate centers, and composing the inverse translation into all camera matrices, preserves the free-space test. This is a concrete gauge ambiguity check; a fixed world reference or other independent measurement is needed to detect such a shift. These tests validate the arithmetic abstraction and show an identifiability boundary, not the correctness of the real sensor footprint assumption.

## Related work and research priority

The reflection/free-space idea itself is established. In particular, J. Ilonen, J. Bohg and V. Kyrki, “Three-dimensional object reconstruction of symmetric objects by fusing visual and tactile sensing,” *International Journal of Robotics Research* 33(2), 321–341 (2014; first online 2013), [DOI 10.1177/0278364913497816](https://doi.org/10.1177/0278364913497816), section 4.2, tests mirrored occupied points against known free space (and credits earlier work). Zhang et al., [Single Depth-image 3D Reflection Symmetry and Shape Prediction, ICCV 2023](https://openaccess.thecvf.com/content/ICCV2023/papers/Zhang_Single_Depth-image_3D_Reflection_Symmetry_and_Shape_Prediction_ICCV_2023_paper.pdf), uses iterative symmetry estimation, shape completion and selected virtual views. Breyer et al., [Closed-Loop Next-Best-View Planning for Target-Driven Grasping](https://jenjenchung.github.io/anthropomorphic/Papers/Breyer2022closed.pdf), combines task-driven stopping with active acquisition and grasp prediction. Jaulin (2009), [DOI 10.1016/j.automatica.2008.06.013](https://doi.org/10.1016/j.automatica.2008.06.013), establishes robust set-membership estimation with bounded outliers. Neither symmetry, depth-space consistency, next-best-view planning, nor bounded-outlier tracking is a world-first discovery here. The specific research hypothesis is whether a conservative set of task-equivalent command alternatives can guide efficient fault-tolerant sensing without requiring exact scene identification. Its originality and comparison to stronger related methods remain open.

## Held-out results

10 seeds × 15 families × 2 checkpoints = 300 paired checkpoints and 1,800 rendered camera images. The 200 checkpoints in the ten **intended** in-model families are reported separately from 100 negative controls, with the measured model violation below. No frames were discarded.

| Method | Truth cell retained / 200 | Authorized / 200 | Actual error >20 mm among authorized | Selected images |
|---|---:|---:|---:|---:|
| Broad support, all, cap 1 |200|25|0|1200|
| Nominal support, all, cap 1 |96|47|7|1200|
| Symmetry, all, cap 0 |179|135|0|1200|
| Symmetry, all, cap 1 |199|146|0|1200|
| Unguarded task prefix |200|146|0|756|
| Guarded all, cap 1 |199|146|0|1200|
| Guarded fixed prefix |200|146|0|770|
| Guarded task prefix |200|146|0|756|
| Anchor-gated task prefix |200|146|0|757|

The anchor-gated task prefix authorizes 73% vs broad support-only 12.5% (121 more; 5.84x as many), with 443 fewer selected images (36.92%) than the six-view baseline. All 146 successful commands stayed within 20 mm; maximum actual error 10.25 mm. This is not proof of unconditional correctness or an end-to-end manipulation result. The matched experiment has different camera configuration/shape and fault schedule from 064, so use this experiment's broad baseline rather than directly pooling past results.

The **selector itself** yields a small cost difference versus ordinary fixed-order stopping: 756 vs 770 images (-14, 1.82%) for identical authorized counts. Paired task heuristic uses fewer images in 11 of 200 checkpoints, ties in 185, uses more in four. Anchor gate adds one image on the in-model set, giving 757. The gain against all six images is mainly conditional stopping, not a dramatic advantage of the task-directed heuristic. At 100 unoccluded unfamiliar-object checkpoints (rotated, small, large, rectangular and sphere), broad-all authorizes 25; nominal-all 20; anchor-gated task prefix 100 using 286 vs 600 selected images (52.33% fewer); all true cells retained. These are unfamiliar templates under a common symmetry-and-support contract, not arbitrary objects.

Severe occlusion remains difficult: among 60 panel-occluded checkpoints the one-bad-packet model authorizes only six, consuming 358 of 360 images with the task prefix. The no-fault symmetry baseline authorizes 15 of 60, illustrating the price of tolerating corruption. Nominal support authorizes seven, all incorrect. In the 20 rotated-object single-bad-view checkpoints, no-exclusion rejects all 20; anchor-gated task prefix authorizes all 20, with 55 selected images and no measured tolerance violations.

## Measured violation and root-cause diagnosis (post-protocol)

The audit found zero wrong-body RGB mask pixels out of 78,401 visible target pixels in the intended in-model families, zero broad raw support violations, zero false unary exclusion in 1,180 good-packet checks and zero rejected good positive-witness consistency checks. However, **2 of 6,980 supposed-good directed pairs exclude the true cell**, both the same seed 65060, view 0 witness versus overhead view 4, parked checkpoint, repeated in the rotated and single-view-fault families. The full one-exclusion union retains truth in the clean rotated case but not in the single-view-fault case because the synthetic corruption already consumes the allowance. Full-view one-exclusion coverage is 199/200, not 200/200. Both commands were still empirically within tolerance; this does not repair the broken set-inclusion guarantee. The early prefix happened not to acquire the offending overhead view, and all its true cells remained.

The evaluator-only rerender locates the specific reflected corner. An occupied object point in the true rotated box is within 2.71 mm per coordinate of the measured witness. Its true symmetric counterpart is inside the candidate's reflection uncertainty box, at overhead pixel (69.1133, 116.6258) and depth 0.831571 m. The sampled 7x7 neighborhood records minimum depth 0.880000 m (background), while the entire reflected box's maximum camera depth plus allowance is 0.843570 m. Thus it incorrectly declares the box free: the rendered sampled rays missed the subpixel rotated-corner fragment. This is precisely a violation of the assumed pixel-footprint-free contract, not a failure of the subset-budget computation. The very small settling tilt does not alter this demonstrated counterexample because the actual occupied mirrored point is within the reflection box. A one-pixel halo (9x9 minimum) lowers the minimum to 0.830011 m and avoids exclusion in this inspected case. **This is only a post-hoc local mitigation.** No frozen result is changed; larger halos cannot be presumed to prove a general continuous free-space contract from sampled rays. See the reproducer and diagnostic JSON.

## Out-of-model negative controls

| Family (20 each) | Unguarded task cert / wrong | Guarded task cert / wrong | Anchor-gated task cert / wrong | Interpretation |
|---|---:|---:|---:|---|
| Target-only shared shift |18 / 18|0 / 0|0 / 0|Original-witness/depth consistency detects these engineered shifts. |
| Coherent frame shift, anchor visible |20 / 20|0 / 0|0 / 0|Public disk rejects the translated coordinate frame in this test. |
| Coherent frame shift, anchor absent |20 / 20|20 / 20|0 / 0|Without gate, geometrically self-consistent bias is unidentifiable. Gate abstains, not relocalizes. |
| Asymmetric shape, within broad support |20 / 20|20 / 20|20 / 20|Symmetry assumption fails; apparent geometric agreement does not validate task origin. |
| Oversize |0 / 0|0 / 0|0 / 0|Declared support incompatible; empty set. |

All 100 negative controls are deliberately out of stated model. The guard plus gate eliminates 58 of 78 erroneous unguarded-prefix authorizations on these controls, but **20 asymmetric-object commands still fail**, maximum 26.33 mm; never infer valid symmetry from passing the checks. All-scene anchor-gated totals are 166 authorized, 20 wrong (>20 mm), 1,066 selected images; the true cell is excluded in out-of-contract coherent and asymmetric families even where the gate abstains. A gating condition is not a proof of correct calibration or a universal fault detector. It costs six selected images per anchor-absent case and does not recover the real coordinate frame.

## Independent evidence replay and offline minimum subset

Decoded and verified 300 rows in the archived original order. Independent conflict hitting-set replay agreed with all **27,000,000** endpoint cell membership comparisons (2,700 method/checkpoint masks). Recomputed 2,214 nonempty command bounds and replayed 4,124 prefix decisions and camera selections. This audits the stored constraint abstraction, not the validity of the footprint physics. Source and archive digests are recorded in the index. Raw RGB-D images are not archived; every numeric/constraint record is preserved, and simulation is reproducible with pinned versions.

Post-protocol clairvoyant minimum-subset search (only the 200 intended in-model checkpoints; camera zero required, anchor gate enabled, same bound), evaluated 2,465 subsets before finding each minimum or exhausting possibilities. It also certifies 146 of 200, with 700 images if uncertifiable cases are charged all six. The online heuristic uses 757, reaches the oracle's minimum on 94 of its 146 certified cases and uses 57 additional images across certified cases. The oracle looks at future masks, so is an offline lower comparison for this restricted camera set, not an available online policy. This quantifies a concrete open acquisition gap rather than claiming optimality.

## Next step

Experiment 066: formalize observation contracts that remain valid under pixel sampling and partial silhouettes, independent of assumed symmetry. Distinguish ambiguity across compatible shape/task-origin hypotheses from an inconsistent observation; derive necessary information and task-equivalent action regions instead of requiring a uniquely identified center. Test a conservative sampling-aware depth-volume rule and tactile/alternate-view evidence against unseen asymmetric shapes, anchor-obscured coherent shifts, multi-packet faults, and genuine occluders. Keep old baseline and frozen 065 failures. Then combine useful stationary certificates with 064's temporal budget and a guarded physically executed grasp-and-place test. A novel, primary-research-level result still needs independent hardware/benchmark evaluation, comparisons to strong published related methods, and a dedicated priority review.

## Reproduction

Python 3.12; PyBullet 3.2.7; NumPy 1.26.4. Set `OPENBLAS_NUM_THREADS=1`.

```sh
python experiments/external-pybullet/symmetry_geometry_projection_test.py --output projection.json
python experiments/external-pybullet/symmetry_geometry_probe.py --output heldout.json > probe.log
python experiments/external-pybullet/symmetry_geometry_pack.py heldout.json --dest evidence --log probe.log
python experiments/external-pybullet/symmetry_geometry_pack.py evidence/experiment-065-index.json --verify
python experiments/external-pybullet/symmetry_geometry_pixel_diagnostic.py --output pixel-diagnostic.json
```

Local runs, no CI/hardware claim. All earlier OASIS features remain intact; this is an additive experiment on the existing research branch.
