# Experiment 072 — complementary cross-view coverage challenge

Protocol/source frozen before holdout at commit 5641ee52d72766ba0fd48da27bd0872c328dd152. Continue 071 without altering previous implementation. 17 families, four modes and four held seeds 72051–72054: 272 held-out trials. Separate 68 development trials at seed 72001. 500 exact union enumeration cases, 500 monotonicity cases, one explicit intersection counterexample and missing-data test passed. Prior 24 source hashes from 071 match unchanged. All results below held-out unless identified as development.

## Contribution and scope

The new vertical projection strip scans complement fixed-height horizontal rays. Per-modality two-out-of-three whole-bank hypotheses from 071 remain intact. Rather than intersect modalities, take the hull of their UNION. If at least one modality has two common coverage-legal banks, all target projection cells are included. This permits systematic blind spots or multiple false-clear banks confined to the other modality; it does not require both good. It also requires the object to be in the bounded horizontal domain, with coverage at each checkpoint; stationarity and motion premises remain separate. This is an exact necessary discrete model, not exact volumetric reconstruction, calibrated sensor validation, continuous free-space proof, universally safe release or a world-first result. At a prefix unknown cells may mask inadequate eventual sampling. Missing modalities remain unknown rather than silently pruned. A false-negative-free continuous sampling contract is not established.

## Full held-out comparison (68 trials per policy)

| Mode | Actual resting goal | Nominal final verified | False final verified | Certified truth exclusions / certificates | H queries | V queries | H rays | V rays |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| horizontal-071 | 49 | 55 | 6 | 85/275 | 10557 | 0 | 442224 | 0 |
| vertical-only | 46 | 50 | 4 | 54/250 | 0 | 10014 | 0 | 5711936 |
| hybrid-full | 50 | 50 | 0 | 40/250 | 16884 | 16884 | 692712 | 9943360 |
| hybrid-active | 46 | 50 | 4 | 38/250 | 9935 | 9236 | 422306 | 5391888 |

Actual success is whole footprint resting inside the goal at termination, not proof that all prior certificates contained the true footprint. Hybrid-active uses 19171 total queries vs 33768 full (43.23% reduction) and 5814194 total rays vs 10636072 (45.34%). However, it emits ~13.15× as many rays as horizontal-only (442224); vertical strips are much more expensive per query. It emits ~1.018× as many rays as vertical-only. These are query/ray counts, not comparable real hardware latency, energy or costs. Full and active hybrids have equal intended placement counts but different negative-control trajectories. No claim that fewer false exclusions from early stopping establish better physical detectability.

## Intended design group (60 paired trials per mode; except thin-crossfault and needle)

| Mode | Actual success | Nominal verified | False final verification | Certified truth exclusion | Measured legal acquisitions |
|---|---:|---:|---:|---:|---:|
| horizontal-071 | 45 | 47 | 2 | 45/235 | 203/248 |
| vertical-only | 42 | 42 | 0 | 15/210 | 213/228 |
| hybrid-full | 42 | 42 | 0 | 0/210 | 228/228 |
| hybrid-active | 42 | 42 | 0 | 0/210 | 228/228 |

15 intended families include two deliberate single-modality fault challenges; single-modality baselines have narrower premises. The active hybrid succeeded 4/4 each clean, small, source-shift, common-pos, oversize, common-bad0, common-drop0, two-falseclear, vertical-two-bad and thin-offset, and 2/4 wide. It refused carry 4/4 each 242 mm too-wide, physical clutter, all-missing, and 210 mm thin-wing, plus 2/4 wide. Refusal means no task transport authorized, not no source lift/fallback movement. Retaining robot/obstacle blockage is conservative; a refusal does not prove physical impossibility. Hybrid-full matches these counts. Horizontal alone completed 3/4 wide and 2/4 thin-wing, but attempted all four thin-wing movements and falsely verified two. The combined hull covers the remaining legitimate alternative rather than trusting a single local action certificate.

### Localization and fault challenge

| Family | Horizontal-only actual / false certs | Vertical-only actual / false certs | Hybrid-active actual / false certs |
|---|---:|---:|---:|
| thin-wing 210 mm | 2/4; 20/20 | 0/4; 0/0 | 0/4; 0/0 |
| thin-offset 138 mm | 4/4; 10/20 | 4/4; 0/20 | 4/4; 0/20 |
| two-falseclear (H) | 4/4; 15/20 | 4/4; 0/20 | 4/4; 0/20 |
| vertical-two-bad (V) | 4/4; 0/20 | 4/4; 15/20 | 4/4; 0/20 |
| thin-crossfault (H blind + V corrupted) | 2/4; 20/20 | 2/4; 20/20 | 2/4; 20/20 |
| needle (joint sparse sampling blind spot) | 2/4; 20/20 | 2/4; 19/20 | 2/4; 18/20 |

For thin-offset in seeds 72052 and 72053, horizontal-only translation x=0 m (within floating tolerance); hybrid x=-.005 m and -.010 m respectively, same y=.380 m, demonstrating action adaptation from extra evidence rather than simply refusal. Both modes place all four objects, but the horizontal baseline's 10 false certificates expose fragility. Hybrid-active actually changes the command on 2/4 seeds, not all four. At intended checkpoints the active H local geometry alone would permit 9 truth-excluding certificates and the V local geometry 3, but the combined envelope excludes none. The full hybrid has 44 H and 20 V truth-excluding local certificates even though all combined certificates cover truth.

Two simultaneous bank faults confined to a single modality are not the same as guaranteed correction of arbitrary two or more failing sensors. In thin-crossfault the physically blind H and two false-clear V banks jointly violate the disjunctive premise. In needle the crossbar is narrow enough to evade both sparse scans. Active hybrid produces 38 false checkpoint certificates across these out-of-model controls and 4 false final verifications (2 each); actual 4/8. Even exhaustive hybrid has 40 false certificates despite 8/8 real placements. A final outcome cannot establish intermediate coverage. No false-control suppression, post-held tuning or relabeling.

## Independent replay and physical limits

74,602 recorded decision prefixes replayed; 73,107 measured coverage-legal, **zero legal truth exclusions**. 37,376 horizontal and 36,134 vertical packets replayed; 68 paired source observations. Modality-specific acquired clearance bits reconstructed from blocked-ray indices; corruption/drop schedules, exact independent set geometry, sequence, stops, gates and endpoint events independently checked. The measured premise is evaluated with simulator truth after the fact. It cannot be proved by the policy from the partial measurements alone. Development separately 18,062 prefixes, 17,640 legal, zero legal exclusions; 9,055 H and 8,743 V packets. Fixed sampling z slabs chosen during experiment design rather than inferred shape. Deliberately included additional thin-offset family during development and before freeze. All nonfloor hit bodies counted blocked; e.g. intended active recorded H 1156 robot/768 other hits, V 79 robot/0 other hits. V's zero other hits is not a claim no clutter exists: the active policy refused at exhausted H in these cases, never needed V. Simulation shares base frame, collision geometry and renderer; no demonstrated hardware failure independence.

Active observed transport max 26.216 mm (50 endpoints; pad 35), unloading max 2.909 mm (50; pad 12), withdrawal max .0607 mm (50; pad 12); all intended active prediction, goal and drift endpoint checks passed. **New physical failure:** exhaustive hybrid, seed 72051, common-bad0, had withdrawal drift 50.602 mm exceeding the 12 mm contract and predicted box, even though actual endpoint remained in goal and initial enclosure correctly covered truth. This is an intended-condition failure of the physical motion premise independent of geometry, consistent with prior 068's >50 mm counterexample. The conditional geometric guarantee does not imply release safety even under coverage; cannot claim universal physical motion bounds. Full mode has one intended prediction/withdrawal drift violation; controls have further false prediction endpoints. Neither tested mode proves swept-path safety. Four seeds, scripted simulation, limited shapes and artificial fault patterns are insufficient for generalized reliability or real-world deployment. No hardware experiments.

## Reproducibility and next experiment

Source files: cross_view_witness.py, cross_view_witness_robot.py, cross_view_witness_audit.py, cross_view_witness_test.py, cross_view_witness_pack.py. With prior dependencies installed:

    python cross_view_witness_test.py
    python cross_view_witness_robot.py --seeds 72051 72052 72053 72054 --output held.json > held.log
    python cross_view_witness_audit.py held.json held-audit.json
    python cross_view_witness_pack.py ../../docs/oasis/results/experiment-072-held-index.json --verify

Development and held indexes include lossless original trace-row archives (gzip/base64 chunks, uncompressed SHA-256), source blob hashes, audit, paired comparisons, environment and console/output hashes. Elapsed time non-deterministic. All previous controllers preserved. The archive can be independently reconstructed and replayed.

Task-aware active perception, set-membership multisensor state estimation and fault-tolerant certainty grids are established (Koc and Sariel 2024 DOI 10.1016/j.robot.2024.104674; Qian et al. 2026 arXiv:2610.29964; multisensor set-membership IFAC DOI 10.3182/20110828-6-IT-1002.03793; Elmenreich 2008 DOI 10.1016/j.robot.2008.01.001). The candidate contribution is narrowly the conditional task-specific union across complementary coverage hypotheses, selective evidence acquisition and measured falsification against blind geometry and cross-modal faults. No world-first claim. Next: explicitly challenge lateral sampling resolution with adaptive sub-grid transverse offsets, guarantee only under a stated minimum detectable feature model, and evaluate physical release with monitored bounded incremental withdrawals/revocation. Fundamental unidentifiability if all modalities can miss arbitrary geometry or share arbitrary corruption.
