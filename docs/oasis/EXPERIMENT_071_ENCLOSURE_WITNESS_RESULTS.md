# Experiment 071 — size-prior-free conditional occupancy enclosure

## Outcome

Implemented and froze the negative-occupancy enclosure and adaptive acquisition in the existing research branch before held-out simulation (protocol commit 2dbf739c4d91175e18ff73a31634b6e03ab192e8). No earlier source altered: all 19 reused source blob hashes match Experiment 070. Exact discrete oracle passed 800/800 comparisons, 800/800 monotonicity checks, and missingness test. Development 71001 (65 final trials); four disjoint held seeds 71051–71054, 13 families × 5 modes = 260 trials. Python 3.12.16, PyBullet 3.2.7, NumPy 1.26.4, Linux x86_64. No hardware or new world-first claim.

The size bound is eliminated by a stronger, different premise: survey domain and sufficiently detectable occupied-cell projection in two common good banks. This trades positive-witness size/association assumptions for negative-witness coverage and fault-budget assumptions. A measurement is not a physical guarantee. Exact enclosure in the discrete model does not imply exact continuous shape. Every unqueried or missing column remains potentially occupied; robot and clutter hits block clearance. The algorithm does not infer an object truly violates 105 mm merely because its enclosure exceeds 105 mm.

## Held-out comparison (all families, 52 trials per policy)

| Mode | Actual resting goal | Final verified | False final verification | Certified checkpoints excluding truth | Survey queries | Rays |
|---|---:|---:|---:|---:|---:|---:|
| positive-070 | 41 | 47 | 6 | 89 / 237 | n/a | n/a |
| negative-single | 34 | 35 | 1 | 35 / 175 | 3338 | 147010 |
| negative-full | 38 | 38 | 0 | 40 / 190 | 12852 | 519048 |
| negative-prefix | 37 | 38 | 1 | 35 / 190 | 10411 | 419624 |
| negative-selective | 37 | 38 | 1 | 35 / 190 | 7701 | 320824 |

Actual resting goal and nominal verification differ; even successful physical placement can have a false geometric enclosure. Full negative mode's zero false final verifications does not validate its 40 false checkpoint certificates. Positive comparator uses different hardware assumptions and original positive-report corruption instead of new false-clear corruption, so cross-architecture cost/fault comparisons are not matched hardware experiments. The selective method reduces survey calls 40.08% vs exhaustive and 26.03% vs fixed prefix, emitted rays 38.19% and 23.54%, respectively, over the complete 52-trial cohorts. No wall-clock latency, power or real hardware costs claimed. Full and selective match 30/44 actual verified successes in intended conditions, not identical overall outcomes because thin-wing failures differ.

## Intended conditions (all families except thin-wing and two-falseclear, 44 trials/mode)

| Mode | Actual success | Verified | False final verified | Certified truth exclusions |
|---|---:|---:|---:|---:|
| positive-070 | 37 | 40 | 3 | 52 / 200 |
| negative-single | 27 | 27 | 0 | 0 / 135 |
| negative-full | 30 | 30 | 0 | 0 / 150 |
| negative-prefix | 30 | 30 | 0 | 0 / 150 |
| negative-selective | 30 | 30 | 0 | 0 / 150 |

There are 164 intended acquisitions (including noncertificates) for each of the three robust negative policies, all measured legal. The selective policy completed 4/4 clean, small, source-shift, common-pos, oversize, common-bad0 and common-drop0; 2/4 wide. It refused carry in 4/4 too-wide, 4/4 clutter, 4/4 all-missing and 2/4 wide. A refusal here means no certified task transport; source lifting and fallback retreat still occur.

### Diameter challenge

| Shape | Positive-070 actual / false checkpoint certificates | Negative-selective actual / false checkpoint certificates |
|---|---:|---:|
| 142 mm oversize | 4/4; 12/20 | 4/4; 0/20 |
| 185 mm wide | 4/4; 20/20 | 2/4; 0/10 |
| 242 mm too-wide | 1/4; 20/20 | 0/4; 0/0 (4 carry refusals) |

At 185 mm the grid, padding and other blocked columns may make even a physically feasible object uncertifiable. No certificate does not mean impossible. Two single-bank fault stress modes: robust selective succeeds 4/4 with bank 0 missing and 4/4 with single false-clear bank 0. Single-bank comparator fails 4/4 missing-bank trials. No-reference all-missing refuses every carry. Clutter retained in the enclosure causes 4/4 carry refusals even though positive 070 places 4/4; safety-conservatism cost is explicit. No old 105 mm size upper bound certified by the early-stopping selective policy: it needs only to fit the task envelope, not minimize hull width. Full negative scans establish the old upper bound at 98 checkpoints, but it is never required.

## Independent replay and adversarial controls

Held-out 36,918 prefix decisions, 35,083 measured legal under each respective algorithm, zero legal truth exclusions. Replay checked 34,302 binary survey packets and all 52 paired sources, exact set intersections, whole-bank shared feasibility, recorded block indices and fault schedules, deterministic sequence, certificate, endpoints. Final dev 9,500 prefixes, 9,096 legal, zero legal exclusions; 8,856 binary packets. Measured legal is evaluated after a trial using known actual extents; the deployed policy cannot establish this premise simply from its own data. Missing cells can preserve coverage temporarily and hide an undetectable feature until later clearance. Hence zero legal exclusions evaluates the conditional theorem, not unconditional physical detectability.

Thin-wing: selective reports 4/4 final verified, actually places 3/4; 20/20 certified checkpoints exclude true footprint. Also 1 transport, 1 unload and 1 withdraw endpoint outside goal. Two-falseclear: selective places 4/4 but 15/20 certified checkpoints exclude truth; exhaustive reports 20/20 exclusions despite actual successes. These falsify unconditional safety. No tuning on held-out and no exclusion of controls from full results. Robot obstruction was not hidden: selective counted 934 robot hits and 768 other hits in binary surveys; exhaustive counted 7291 and 768 respectively. Development originally used ground heights through <.105, causing systematic overconservative robot obstruction refusal; final development used lower slab <.036, improving placement but retaining the deliberate thin-feature counterexample. This is a disclosed sensor-design choice, not a universal fix.

Physical endpoint drift for selective: transport max 24.928 mm (38 endpoints, 35 mm budget); unloading 2.013 mm (38, 12 mm budget); withdrawal .257 mm (38, 12 mm budget). No observed drift budget exceedance in any of the five modes in this run, and no endpoint goal/prediction violations in intended negative modes; false-prediction endpoints remain in controls. Does not establish continuous collision avoidance or universal motion bounds (068 had a 51.49 mm counterexample to a 12 mm bound). No real calibrated independent sensing or physical robot validation. Four seeds, limited shapes, deterministic simulated synthetic faults and shared simulation/base frame; not sufficient to estimate general reliability or establish conference novelty.

## Reproduction and archive

Source: enclosure_witness.py, enclosure_witness_robot.py, enclosure_witness_audit.py, enclosure_witness_test.py, enclosure_witness_pack.py in experiments/external-pybullet. Protocol: EXPERIMENT_071_ENCLOSURE_WITNESS_PROTOCOL.md. With dependency requirements installed:

    python enclosure_witness_test.py
    python enclosure_witness_robot.py --seeds 71051 71052 71053 71054 --output held.json > held.log
    python enclosure_witness_audit.py held.json held-audit.json
    python enclosure_witness_pack.py ../../docs/oasis/results/experiment-071-held-index.json --verify

Archive: results/experiment-071-dev-index.json and results/experiment-071-held-index.json, with 7 development + 28 held base64/gzip trace parts in the same directory. Each indexed content hash is SHA-256 of uncompressed JSON trace rows. The indexes also store source blob SHAs, original output and console hashes, all scores, paired comparisons, drift and failure details. Pack implementation underwent an output-statistic field-name correction after protocol freeze; no physics or policy source changed. Elapsed time is non-deterministic; replay uses archived numeric traces, not expected identical run byte hashes. 

## Next research step

The defensible advance is conditional set-valued task certification without a fixed size bound plus selective independent negative evidence. It is neither established unprecedented research nor unconditional safety. Silhouette visual hull reconstruction, space carving, active sensing and fault-tolerant inference are existing fields. The next experiment should challenge detectability with multiple height/vertical view directions, adaptive sampling around possible protrusions, and explicit missing coverage; compare how much extra sensing can reduce false geometric certificates for thin geometry and retained robot blockage without treating sparse ray misses as proven free volume. Arbitrary identical corruption of two or more banks remains beyond the current guarantee.
