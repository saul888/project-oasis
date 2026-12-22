# Experiment 070 — independent survey-frame action certificates against common-coordinate corruption

[Protocol](EXPERIMENT_070_REFERENCE_WITNESS_PROTOCOL.md) frozen at commit 6cb7b8ff42b76e6a5143d2a357b04dcf54784bcd before held-out seeds 70051–70054. 280 held-out physical PyBullet resets: four seeds × 14 families × five policies. Separate corrected development seed 70002 (70 resets) archived; 70001 was exploratory before the legacy phase-tag correction. Previous 068/069 source preserved, 14 inherited source hashes match. The audit-only obstructed-packet counter was corrected to count boolean packet violations rather than individual wrong hits (commit 5de9aa91a780629f0ee226d4883fe9fc96acdb91); no policy, geometry, model-legal predicate or endpoint metric changed. No tuning on held-out.

## Main result

The independent reference is a simulated set of three surveyed, staggered binary projection beam banks. Each positive witness is a fixed beam coordinate along one axis, not a measured hit location. No target identity, actual pose, or fault schedule reaches the policy. The exact abstract footprint hull is the union over three possible good-bank pairs; any unknown surviving branch prevents certification. This permits at most one arbitrarily bad whole reference bank per acquisition, including unavailability; two good banks must satisfy association and bounded errors. Original camera, continuous range, contact and pressure XY may be wrong together. Old anchor XY is diagnostic only, never used to narrow new hull. Valid binary/height/load gates, independent robot-encoder and goal coordinates, 105 mm axis diameter, 6 mm positive witness error, 35 mm transport and 12 mm supported-release/withdraw endpoint allowances remain conditional assumptions.

| Intended design (36 resets each) | Actual verified authorized success | Full measured reference contract | RGB-D images | Old range packets | Reference tile queries | Reference rays | Contact reads | Pressure reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Legacy 068 | 14 | n/a (12 under old audit) | 486 | 170 | 0 | 0 | 72 | 256 |
| Single reference | 28 | 24 | 288 | 0 | 482 | 27,636 | 68 | 232 |
| Robust full | 36 | 36 | 288 | 0 | 9,180 | 565,392 | 72 | 252 |
| Robust fixed prefix | 36 | 36 | 288 | 0 | 964 | 61,712 | 72 | 252 |
| Robust active | 36 | 36 | 288 | 0 | 1,022 | 65,544 | 72 | 252 |

All three robust reference variants completed all 36/36; all 180/180 legal acquisitions per variant covered the actual footprint and certified. All 36 initial carry, total release and withdrawal endpoints passed measured prediction, actual goal and drift allowances; no intended robust exceptions.

| Family (4 each) | Legacy | Single ref | Robust full | Robust prefix | Robust active |
|---|---:|---:|---:|---:|---:|
| Clean | 4 | 4 | 4 | 4 | 4 |
| Small | 4 | 4 | 4 | 4 | 4 |
| Source-shift | 4 | 4 | 4 | 4 | 4 |
| Common positive shift | 0 | 4 | 4 | 4 | 4 |
| Common negative shift | 2 | 4 | 4 | 4 | 4 |
| Common checkpoint switching | 0 | 4 | 4 | 4 | 4 |
| Common + reference 0 shifted | 0 | 0 | 4 | 4 | 4 |
| Common + reference 0 subtle shift | 0 | 4 | 4 | 4 | 4 |
| Common + reference 0 missing | 0 | 0 | 4 | 4 | 4 |

Across 24 common-bias intended cases, legacy had 24/24 wrong initial transport endpoints; two negative-shift cases nonetheless eventually physically completed/verified (not correct prior certificates). Legacy falsely verified 10/24; single-ref 16/24 actual verified and 4 wrong transport endpoints (bank 0 corrupted); subtle bias 4/4 actual successes but 20/20 false geometric certificates under the invalid single-bank premise. Each robust variant 24/24, all actual initial transport endpoints correct, no false verification, all 120/120 action checkpoints flagged old-anchor incompatibility and independently certified correct action/containment. No incompatibility flag in the 60 clean first-three-family checkpoints for robust policies. The diagnostic is conditional incompatibility of old anchor with reference model; not localization of the original camera/range fault or proof of general attack detection. The controller reconstructs action coordinates independently rather than estimating a correction to the old sensors.

## Selective reference sensing

Fixed prefix used 89.50% fewer reference tile queries and 89.09% fewer emitted rays than full scan (same reference geometry/fault assumptions and 36/36 achieved task score, same RGB-D/contact/pressure counts). All 288 images in reference modes for these tasks were source exploration. Unavailable-bank queries emit zero rays and count as attempts. Different sensor types, architecture, and simulation are not equivalent cost units; no overall hardware cost, wall-clock, energy or latency superiority claim.

The task-deficit active heuristic is **not uniformly better than fixed prefix**. On the 24 clean-reference tasks (clean/small/source-shift and common positive/negative/switch), active used 488 queries versus 614 fixed (20.52% fewer), but across all 36 intended active used 1,022 vs 964 fixed (6.02% more); emissions 65,544 vs 61,712 (6.21% more). In bank-0 large shift, active used 268 vs 114 fixed queries; subtle shift 156 vs 117. A corrupt bank can mislead the median query location without corrupting the certificate under the stated fault budget. Prefer fixed prefix as default for this test distribution. No proof of globally optimal scheduling.

| Maximum outward endpoint drift (mm), intended | Carry (35 mm pad) | Total release (12 mm) | Withdrawal (12 mm) |
|---|---:|---:|---:|
| Robust full | 32.704 | 1.166 | 0.006 |
| Robust prefix | 32.710 | 1.165 | 0.166 |
| Robust active | 32.710 | 1.210 | 0.014 |

Not a continuous-path or grasp-safety claim. Prior 068 developmental 51.49 mm release drift falsified universal 12 mm physical bound. Measurements here are outward footprint endpoint drift, not maximum point displacement. Source grasp/recovery, valid gate association and robot/goal coordinate frame still assumed.

## Negative controls (four each)

| Out-of-design/control | Legacy actual verified | Single | Full | Prefix | Active |
|---|---:|---:|---:|---:|---:|
| Two reference banks shifted | 0 | 0 | 0 | 0 | 0 |
| All reference banks shifted | 0 | 0 | 0 | 0 | 0 |
| All reference banks unavailable | 0 | 0 | 0 | 0 | 0 |
| Physical clutter | 4 | 4 | 0 | 4 | 4 |
| Oversize | 0 | 4 | 0 | 4 | 4 |

- Two bad reference banks: every robust policy incorrectly authorized 4/4 initial transports and releases; full/prefix falsely verified 2/4 each, active 3/4. All reference banks shifted: all robust policies incorrectly authorized 4/4 initial transports; full 4/4, prefix 3/4, active 4/4 incorrect release authorizations; false final verification full 2/4, prefix 1/4, active 3/4. Coherent corruption of the supposedly independent reference frame defeats the assumed fault budget; no universal fail-safe claim.
- All reference banks unavailable: all four reference modes refused initial transport 4/4, zero rays emitted. Unknown is not evidence of free space. This is a loss-of-availability control, not necessarily violation of positive-witness geometry.
- Physical clutter: full scan encountered wrong-body positive witnesses in multiple banks (24 raw bad packets over four runs), made all hypotheses inconsistent/refused 4/4. Prefix/active and single-ref completed 4/4 with measured valid acquisitions because selective early scans avoided the clutter. This is not a general association guarantee; full scan can expose model errors that early stopping misses.
- Oversize (142 mm vs public D=105 mm): full refused 4/4 after scanning; single/prefix/active physically completed 4/4 and verified but none passed full measured reference contract. Each had 16/20 certified checkpoints excluding true extent, despite final actual goal success. Early stopping is **not a detector of invalid size priors**. These successes must not be counted as valid geometric certificates.

All-mode aggregate across 56 trials each: legacy 18 true verified / 16 false verified; single 36 / 9; full 36 / 4; prefix 44 / 3; active 44 / 6. The last 8 additional actual successes for prefix/active are clutter/oversize, with only clutter's 4 passing observed reference contract. Full success 36 vs prefix/active 44 must not be interpreted as an unconditional safety improvement.

## Verification

Independent trace replay: 280 tasks, 16,694 beam query packets including unavailable, 17,699 reference numeric acquisition prefixes, 15,198 prefixes satisfying measured reference model, **zero conditional truth exclusions**; 56 matched physical source groups. Separate legacy 068 replay: 56 tasks and 858 prefixes. 477 recorded violation entries across all policies (many per trial; legacy common-coordinate faults and single-bank failures plus negative controls); zero robust intended exceptions. Positive indices, surveyed beam coordinate extrema and shifts/drop status are checked from raw numeric evidence, evaluator-reported association/actual extent checked, independent pair constraints/unknown and acquisition decision/order/endpoint checks. Full-scan raw bad packets counted as boolean (see audit bookkeeping correction above). The recorded raw evidence is not a real sensor dataset nor continuous path; wrong-hit association count is evaluated from simulator IDs, not independently recovered from hardware. No hidden pose/target ID reaches reference policy; own robot ID is used for idealized self masking.

Independent integer lattice oracle: 360 generated cases, 720 robust/single comparisons, 79,622,483 axis endpoint checks, 720 monotonicity checks, 261 bounded / 109 inconsistent / 350 unknown. Exact integer extrema under generated model constraints. Proof is conditional on at least one feasible good pair; no guarantee outside it.

Corrected development 70002: 70 resets, 4,109 reference packets, 4,361 reference prefixes, 3,770 legal reference prefixes, zero conditional exclusions; each robust variant 9/9 intended with full measured contract, no intended robust exceptions; active 249 vs prefix 237 queries; common-mode reference budget violations and oversize errors observed before held-out. Initial exploratory 70001 (70 resets) guided development before the comparator phase-tag fix; no held-out inference depends on it. Final-source development archive is 70002 only.

## Reproducibility

- [Held-out evidence index](results/experiment-070-held-index.json): 20 base64 compressed numeric trace chunks, verified decompressed SHA-256, paired counts, full independent reference/legacy replay, source blob hashes, integer oracle.
- [Corrected development index](results/experiment-070-dev-index.json): 5 chunks; verified 70 resets.
- Source: [reference geometry](../../experiments/external-pybullet/reference_witness.py), [physical runner](../../experiments/external-pybullet/reference_witness_robot.py), [independent trace replay](../../experiments/external-pybullet/reference_witness_audit.py), [lattice test](../../experiments/external-pybullet/reference_witness_oracle.py), [pack/verify](../../experiments/external-pybullet/reference_witness_pack.py).
- Python 3.12.16, Linux x86-64, PyBullet 3.2.7, NumPy 1.26.4, OPENBLAS_NUM_THREADS=1. From repository root:
```sh
export OPENBLAS_NUM_THREADS=1
python experiments/external-pybullet/reference_witness_oracle.py --output /tmp/070-oracle.json
python experiments/external-pybullet/reference_witness_robot.py --seeds 70051 70052 70053 70054 --output /tmp/070-held.json > /tmp/070-held.log
python experiments/external-pybullet/reference_witness_audit.py /tmp/070-held.json /tmp/070-audit.json
python experiments/external-pybullet/reference_witness_pack.py docs/oasis/results/experiment-070-dev-index.json --verify
python experiments/external-pybullet/reference_witness_pack.py docs/oasis/results/experiment-070-held-index.json --verify
```
Archive verifier decompresses/hash-checks, verifies key order and independently recomputes audit/paired results, returning 70 and 280. Runtime and timestamps are not deterministic. No full RGB-D frame/hit arrays or continuous paths retained.

## Research assessment

Established programmable light-curtain technology and active safety-envelope estimation include [Wang et al., ECCV 2018](https://publications.ri.cmu.edu/programmable-triangulation-light-curtains), [Ancha et al., RSS 2021](https://roboticsconference.org/2021/program/papers/045/index.html), [Active Velocity Estimation, RSS 2019](https://www.roboticsproceedings.org/rss19/p097.html); robust feasible-set unions and secure estimation also established (068/069). Candidate contribution is the task-sufficient deterministic absolute-coordinate witness union under a declared whole-reference-bank fault budget, selectively recovering physical actions from corrupted original reports. Novelty not established. Only four held-out seeds, known size/error priors, simplified simulated beam arrays and self masking, isolated target association, original clean source and valid independent frame/gates. No independent hardware failure evidence or NeurIPS readiness claim. Next should address **invalid size/association assumptions and calibration integrity** with independently validated physical enclosure/negative occupancy evidence, explicit false-free-space controls, realistic clutter/occlusion and simultaneous reference failures; compare fixed and adaptive on broader tasks and actual hardware. No claim that any scheme can infer absolute position when every independent coordinate reference is coherently wrong.
