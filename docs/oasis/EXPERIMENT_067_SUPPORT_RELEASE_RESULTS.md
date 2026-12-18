# Experiment 067 — support-conditioned release: successful conditional endpoint certificates

Protocol frozen at commit 1467bbcab2ba6078608a121e09a1523a4e713883 before held-out seeds 67051–67054. Existing 066 controllers remain unchanged. PyBullet physical simulation, not hardware. Four seeds × 11 families × five policies = 220 reset trials (160 intended-model and 60 negative-control trials). No tuning on these seeds.

## Primary results

All intended-model policies lifted their objects. The 280 mm square goal and 105 mm public axis diameter remain unchanged from 066. The new mechanism uses pressure-supported lowering, three reductions of motor force, and fresh observations before final withdrawal. A trusted pressure packet is never excluded by the one-bad-camera cap. A 12 mm outward footprint endpoint-drift allowance for total release and withdrawal is an empirically motivated hypothesis chosen on development, not a physical theorem. We measure it explicitly.

| Intended-model policy (32 each) | Actual resting full-footprint success | Release authorized | Withdrawal authorized | Verified actual success | RGB-D images | Pressure reads |
|---|---:|---:|---:|---:|---:|---:|
| Point abrupt, no action certificates | 32 | 0 | 0 | 31 | 1024 | 0 |
| Point supported, no action certificates | 32 | 0 | 0 | 32 | 1216 | 224 |
| Robust abrupt, 55 mm release allowance | 0 | 0 | 0 | 0 | 606 | 0 |
| Robust supported, vision-only geometry | 29 | 29 | 29 | 29 | 724 | 209 |
| Robust supported, pressure+vision geometry | 32 | 32 | 32 | 32 | 722 | 224 |

The proposed controller authorized transport, release, and withdrawal and physically completed and verified all 32/32 intended-model tasks, including 4/4 shifted source, 4/4 single-view camera fault, 4/4 original offset tipping shape, 4/4 balanced offset. All 32 certified initial carry endpoints, 32 total-release endpoints, 32 withdrawal endpoints met their measured contract and actual prediction/goal containment, with no measured legal-model exclusions. The old robust abrupt comparator refused every release. The point baselines achieved the same actual task success as the proposed policy but did not condition actions on region certificates; no superiority in actual in-model completion over point baselines is claimed. Point supported with all views used 1,216 RGB-D images versus 722 in proposed method (40.63% fewer), and equally 224 simulated pressure reads; this is a sensing-count comparison, not a hardware latency, energy, or compute claim. New method has extra tactile/pressure sensing compared with point abrupt, and robust abrupt's low image count reflects failure to finish. See index for all costs.

## Release mechanism and paired analysis

| Intended-model executed release | Max absolute outward bbox drift, mm | Median drift, mm |
|---|---:|---:|
| Point abrupt, 32 | 52.463 | 0.0273 |
| Point supported, 32 | 1.228 | 0.5190 |
| Robust supported vision, 29 | 1.080 | 0.3780 |
| Robust supported pressure+vision, 32 | 1.080 | 0.3480 |

For the 32 paired point trajectories, staged mechanism reduced **worst observed** drift from 52.46 to 1.23 mm (97.66%). It improved per-pair drift for 9/32, increased it for 23/32; paired median reduction -0.184 mm. Do not claim lower typical drift: the mechanism traded tiny movements in already stable cases for sharply lower severe tipping. The physics-modeling comparison retains the original offset geometry with near/outside-footprint origin and separately balances the origin to the union-volume centroid. In proposed method, 32/32 completed releases had total drift <=1.081 mm (12 mm budget); maximum separate post-unload withdrawal drift 0.0051 mm. Outward endpoint drift is not per-point displacement or continuous path. Ground/descent and grasp safety are not certified; unload intermediate stage endpoints were inside goal in all 96 intended-model steps, but continuous trajectory was not recorded. Physical balance, no slipping beyond the bound, and correct sensor association are not universal guarantees.

The two robust supported policies share carry and descent, force schedule, and show identical recorded total release drift on 29 jointly completed pairs. Pressure fusion resolved the three missed small-object cases (4/4 vs 1/4) rather than merely changing the mechanics. Three vision-only pre-unload gates abstained, no other intended-model losses. In 32 physically identical paired pre-unload snapshots, replaying the ablation's *same* acquired packets with mandatory pressure increased minimum containment margin by median 0.485 mm (0–33.535 mm); small-object median gain 24.891 mm. Camera prefix counts differ, so this is a post-protocol diagnostic not a counterfactual policy replay. Pressure cannot be excluded as a camera outlier.

## Sensor fault controls (four trials per family and policy)

| Negative family | Point abrupt: wrong verification | Robust abrupt: wrong release authorization | Robust supported vision: wrong release authorization | Robust supported pressure+vision: wrong release authorization |
|---|---:|---:|---:|---:|
| All visual target reports shifted 160 mm | 4/4 | 0/4 | 4/4 | 0/4 |
| Both camera and pressure shift 160 mm | 4/4 | 0/4 | 4/4 | 4/4 |
| Oversize 142 mm | 0/4 | 0/4 | 0/4 | 0/4 |

For common-shift all four fused pre-unload records were inconsistent with the independent pressure witness and pressure outside goal. At the same snapshots at least two camera packets each conflict directly with the mandatory pressure packet, so dropping at most one camera cannot satisfy the constraints. Vision-only geometry authorized all four wrong releases (and falsely verified one). Fused method refused all four **after an already wrong initial transport**. The negative-control initial carry certificate was false in all common-shift and dual-shift cases for every robust policy; no pressure sensing is available during lift/transport. Thus this is late error detection, not prevention of the erroneous motion. When both sensing channels shared the same bias, fused released incorrectly in 4/4 and falsely verified 1/4; the 12 mm endpoint drift contract was also violated in all four. Both corrupted modalities can agree despite being wrong. This falsifies any unconditional guarantee. Oversize: all robust policies refused carry 4/4; point methods physically completed 4/4 but did not verify. Not universal oversize detection. Negative-control failures are preserved in the primary archive (48 certificate-stage exceptions across modes, all outside intended-model trials).

## Independent mathematical and trace validation

Lattice oracle (500 random cases, 33,542,428 per-axis bbox endpoint membership checks, 1,617 compatible cross-axis fault-mask pairs, 452 bounded, 2 inconsistent, 46 missing pressure). In a valid pressure hypothesis, use exactly the same allowed bad-camera identities across both axes; pressure is mandatory. Each axis feasible bbox outer hull is [max(high)-D-epsilon,min(low)+D+epsilon]. Combining feasible envelopes gives exact robust hull of the abstract axis-aligned bounding boxes. Direct pressure conflicts with two distinct camera packets suffice to disprove any feasible model with only one removable camera; this does not detect every coherent bias and assumes pressure accuracy. The mandatory-pressure assumption is a narrower trust model rather than a novel general outlier estimator.

Independent audit of 220 traces: 3,976 decision prefixes, 44 physically paired source groups, 5,736 camera images, 4,536 visible raw packets (zero observed necessary extrema/ID violations), 881 pressure reads (830 packet-present by policy; 84 measured bad, all from dual-shift). Intended fused: 160/160 acquisitions individually satisfied the measured necessary contracts and covered truth, 223 valid pressure packets, zero measured bad pressure packets. This checks recorded extrema and ID/contact data, not independent raw pixel reconstruction or actual calibrated instrumentation. Independent same-snapshot diagnostic in separate file. Archive replay verifies 220 rows from 16 gzip+base64 chunks, their decompressed hashes, raw trace order, audit, paired metrics, and source blob fingerprints. Raw frames and entire continuous motion paths are not archived.

## Research positioning and next test

Prior work on tactile stability/contact patches, e.g. Ota et al., [Tactile Estimation of Extrinsic Contact Patch for Stable Placement](https://arxiv.org/abs/2309.14552) (2023), and Koval, [Robust Manipulation via Contact Sensing](https://publications.ri.cmu.edu/robust-manipulation-via-contact-sensing) (2016), prevents claiming novelty for force/tactile-guided placement. Robust set-membership and task-oriented perception also predate this project. The narrower candidate is a certificate-directed controller using mandatory independent positive occupancy witnesses and staged physical actions with measured endpoint error contracts. The positive simulation result is a meaningful advance over 066, not a proven NeurIPS-level novelty or world first.

Next: replace ideal floor contact with a realistic noisy sparse sensor model, add independent world registration at carry time, develop identifiable heterogeneous fault budgets with diagnostic witness conflict sets, and attempt targeted re-registration/recovery instead of merely refusing late. Test unseen disturbances, mass/friction/shape/occlusion/clutter, more independent seeds, and external baselines beyond point and same-system ablations; ultimately validate on actual hardware. The fixed 280 mm region, public diameter bound, single target, simulation's idealized pressure mat, small number of seeds, 12 mm empirical drift hypothesis and lack of certified collision-free trajectory limit the conclusions.

## Reproduce

Use frozen seeds/policies/families in support_release.py; redirect console output and save numeric JSON via --output. Audit independently with support_release_audit.py; run support_release_oracle.py and support_release_pack.py --verify on results/experiment-067-index.json. Post-protocol same-snapshot diagnostic: support_release_diagnostics.py and results/experiment-067-diagnostics.json. The experiment does not replace any production controller or change existing OASIS features.
