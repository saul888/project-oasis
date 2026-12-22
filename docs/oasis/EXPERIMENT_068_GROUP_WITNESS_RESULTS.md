# Experiment 068 — adaptive contact-anchored whole-modality fault certificates

Protocol frozen at commit 06e878316d8990d2d9a8e27ba45eef83d3dfc421, before held-out seeds 68051–68054; see [protocol and assumptions](EXPERIMENT_068_GROUP_WITNESS_PROTOCOL.md). Existing 066/067 controllers unchanged. Four seeds × 15 families × five policies = 300 reset trials (220 intended-group-model, 80 negative controls); PyBullet 3.2.7, NumPy 1.26.4, Python 3.12.16 on Linux x86-64. Results are simulation, not real hardware or a universal physical guarantee.

## Main result

The contact-anchored union of camera-good and range-good hypotheses allows physical correction of systematic bias in either remote modality before initial transport. A mandatory gripper contact anchor during elevated acquisition and mandatory floor pressure anchor during supported placement constrain both hypotheses. A camera-good group permits one arbitrary camera packet; a range-good group permits no arbitrary range packet; the other entire remote group may be arbitrary. Unknown groups are not presumed clean: a missing group contributes the anchor-only hypothesis. The same 105 mm public axis diameter, 6 mm positive-witness error, 280 mm square goal, 35 mm transport endpoint allowance and 12 mm supported-release/withdraw endpoint allowances apply.

| Intended-group policy (44 each) | Actual success | Release authorized | Verified actual success | Measured full contract pass | RGB-D images | Range packets | Individual rays | Contact reads | Pressure reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Legacy 067 | 40 | 40 | 40 | 40 | 938 | 0 | 0 | 0 | 298 |
| Camera + anchor | 40 | 40 | 40 | 40 | 608 | 0 | 0 | 84 | 280 |
| Range + anchor | 36 | 36 | 36 | 36 | 352 | 66 | 63,232 | 80 | 252 |
| Full group | 44 | 44 | 44 | 44 | 1,672 | 880 | 685,344 | 88 | 308 |
| Adaptive group | 44 | 44 | 44 | 44 | 628 | 246 | 190,400 | 88 | 308 |

Both new group variants succeeded 4/4 in each of all 11 intended families: nominal, rectangular, small, asym-offset, balanced-offset, source-shift, single-fault, camera-shift, range-shift, load-friction, range-clutter. Each covered the actual footprint on 220/220 legal checkpoints, zero observed exclusions. All 44 actual initial transport endpoints and 44 total-release and withdrawal endpoints satisfied the corresponding recorded predicted/actual goal checks and physical drift allowances. Adaptive used 62.44% fewer camera images, 72.05% fewer range packets, 72.22% fewer individual rays, same contact and pressure reads as group-full. Of 220 adaptive certificates, 136 required the anchor alone (10/44 initial carry certificates). 33.05% fewer images than legacy but extra modalities; there is no claim of reduced total hardware cost, power, compute or wall-clock latency. Single-group comparators have narrower fault contracts; their lower measurement counts include abstentions.

| Key held-out family (4 each) | Legacy 067 | Camera + anchor | Range + anchor | Full group | Adaptive group |
|---|---:|---:|---:|---:|---:|
| Systematic camera bias | 0 | 0 | 4 | 4 | 4 |
| Systematic range bias | 4 | 4 | 0 | 4 | 4 |
| Physical range clutter | 4 | 4 | 0 | 4 | 4 |

Camera shift: all 4 legacy carries had wrong physical endpoints followed by pre-unload refusal; camera-only refused carry. Both group variants found only the range hypothesis feasible at initial carry and corrected all four. Range shift and physical range clutter: the camera hypothesis alone was feasible at initial carry in both group variants, which completed all eight. Range-only refused those eight. Diagnosis is conditional incompatibility of a group with the good-anchor/model hypotheses, not identification of adversary or sensor root cause.

| Observed endpoint drift (mm) | Full group max | Full median | Adaptive max | Adaptive median | Declared allowance |
|---|---:|---:|---:|---:|---:|
| Initial transport | 31.785 | 3.867 | 31.786 | 3.747 | 35 |
| Total release through withdrawal | 2.791 | 0.268 | 1.282 | 0.316 | 12 |
| Withdrawal only | 0.597 | 0.00168 | 0.257 | 0.00053 | 12 |

These are outward horizontal bounding-box endpoint drift measurements, not continuous path or grasp safety. Development seed 68003 range-clutter full-group tipped at release (51.49 mm total drift despite actual goal success); the 12 mm hypothesis was retained unchanged prior to testing. It is demonstrably not universal. The held-out evidence does not erase that failure.

## Negative controls (four per policy per family)

- Both remote groups shifted, correct contact: both group policies refused initial carry 4/4. No false transport or release, no task completion.
- Camera and pressure shifted, good contact and range during carry: both group policies corrected initial carry 4/4; refused pre-unload 4/4 and recovered to source. Grounded anchor violates the model. No completed task.
- All modalities shifted together: both group policies incorrectly authorized transport, release and withdrawal in all 4/4; physical target outside goal. Final verifier refused all four; that does not undo the earlier wrong actions. Range-only falsely verified 3/4. Common-mode bias remains a critical failure.
- Oversize (142 mm vs public 105 mm maximum): full-group refused four initial carries; adaptive and the two single-group anchor controls authorized four each (actual transport footprints were still inside goal) and refused subsequent release. No completed or falsely verified task. Adaptive early stopping is not a universal detector of invalid size prior, even with clean measurements.

No claim that out-of-model refusals constitute a general fail-safe detector. Correct association and independent anchor are premises; the camera/range corruption experiments manipulate reports, not physical calibration disturbances. Range clutter is a simulated physical obstacle, sensor coordinates and self-mask idealized.

## Replay and post-protocol diagnostics

Independent replay: 300 trials, 5,422 numerical prefixes (4,694 group prefixes), 60 matched source groups; zero group-full/adaptive intended exceptions. Seventy recorded exceptions in all trials (includes 4 legacy camera-shift initial transport failures under its narrower camera model, 66 deliberate negative-control exceptions). Raw visible camera extrema/association checked for 4,252 reports, zero observed failures. Among range packets, 44 raw and 306 reported extrema/association failures; 32/444 valid-present contact and 187/1,655 valid-present pressure packets violated contract. These are necessary numerical witness checks, not validation of every pixel, every individual hit or actual hardware. All numeric prefixes are retained; raw RGB/depth and individual ray hit arrays, continuous trajectories not retained.

Separate finite integer-mm oracle: 600 random inputs, 1,800 mode comparisons (1,612 bounded, 47 inconsistent, 141 no anchor), 40,856,746 axis endpoint checks, 5,000 compatible mask pairs, 1,612 monotonicity checks passed. This validates the combinatorial bbox abstraction for those cases.

Post-protocol clairvoyant subset enumeration on identical full/adaptive initial carry snapshots (same truth, anchor and prefix observations): all 44 intended snapshots certifiable, 45,056 subset evaluations; full used 440 remote packets, adaptive 136; clairvoyant minimum 102. Adaptive achieved exact minimum on 10/44, used 34 excess total packets over the oracle. The oracle is not an executable acquisition policy and uses all future packets to identify a sufficient subset. It quantifies future acquisition-policy headroom, not a latency or competitive ratio guarantee. See index for each Pareto camera/range frontier and negative controls.

## Reproducibility

- [Frozen protocol](EXPERIMENT_068_GROUP_WITNESS_PROTOCOL.md)
- [Evidence index with per-family stats, paired counts, raw numeric archive hashes, source blob hashes, offline diagnostic, and oracle](results/experiment-068-index.json)
- 20 base64-gzip chunks in results/, three families per chunk and seed. Hash refers to *decompressed compact JSON*.
- Source: [group witness](../../experiments/external-pybullet/group_witness.py), [physical runner](../../experiments/external-pybullet/group_witness_robot.py), [independent replay](../../experiments/external-pybullet/group_witness_audit.py), [integer oracle](../../experiments/external-pybullet/group_witness_oracle.py), [pack and verify](../../experiments/external-pybullet/group_witness_pack.py).

From repository root in the specified Python environment:
```sh
export OPENBLAS_NUM_THREADS=1
python experiments/external-pybullet/group_witness_oracle.py --output /tmp/068-oracle.json
python experiments/external-pybullet/group_witness_robot.py --seeds 68051 68052 68053 68054 --output /tmp/068-held.json > /tmp/068-held.log
python experiments/external-pybullet/group_witness_audit.py /tmp/068-held.json /tmp/068-audit.json
python experiments/external-pybullet/group_witness_pack.py docs/oasis/results/experiment-068-index.json --verify
```
Last command independently decompresses/hash-checks all 20 chunks, checks trial order, recomputes audit/paired/offline results and returns 300. Measured elapsed times are not expected identical in reruns.

## Research assessment and next test

Prior work already treats corrupted sensor subsets and feasible unions (e.g. [Secure State Estimation with Byzantine Sensors](https://arxiv.org/abs/1903.05698), [Reach Set-Based Secure State Estimation against Sensor Attacks with Interval Hull Approximation](https://doi.org/10.9746/jcmsi.11.399), [Set-membership multi-sensor secure fusion estimation against two-channel malicious attacks](https://doi.org/10.1016/j.ins.2023.119172)). Candidate contribution: task-conditioned, origin-free hierarchical whole-modality certificates anchored by contact, with early stopping and physically correcting persistent systematic error. Novelty not established; no world-first or publication-readiness claim. Four seeds, one simulator, public diameter/noise and contact assumptions, synthetic faults and selected scenarios restrict external validity. Source grasp/recovery and contact elevation are not motion safety guarantees.

A next experiment should test persistent diagnosis across stages under explicit temporal fault bounds, comparing memory-free vs memory-aware sensing, with falsification by switching faults, bias in the anchor, and nonstationary objects. Independently calibrated real contact/range/vision, realistic noisy association and physical release characterization, diverse randomized/hardware benchmarks, strong literature baselines and prospective protocol are needed before drawing publication-level conclusions. All-common-mode bias is unidentifiable from coherent evidence alone without a genuinely independent reference.
