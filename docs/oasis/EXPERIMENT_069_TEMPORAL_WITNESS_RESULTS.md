# Experiment 069 — persistent fault memory: sensing savings, switch-budget failure and safe-under-local-contract prioritization

[Protocol](EXPERIMENT_069_TEMPORAL_WITNESS_PROTOCOL.md) frozen at commit 12be321cabdbadffe892083529ad8e7cb61964b5 before held-out seeds 69051–69054. Existing 066–068 controllers unchanged; 14 inherited source hashes match 068 evidence. Physical PyBullet simulation only, not hardware. 400 held-out task resets in 200 ordered two-task sequences (four seeds × ten families × five policies × two tasks). Separate 100 developmental tasks (69001) also archived. Only fault-group memory persists across the two tasks; object/location and simulator world reset. No previous object pose, ground-truth target identity or injected fault schedule enters the decision. Source grasp/hover RGB-D remains clean. Public diameter, sensor error and endpoint drift hypotheses unchanged from 068.

## Primary held-out outcomes

Entries are actual resting full-footprint task success with authorized release, withdrawal and final verification. Actual task success counts equal these counts for this dataset. Parentheses report whole two-task sequences completing both tasks.

| Test group | Memory-free 068 | Local prune | Soft priority | Hard K=0 | Hard K=1 |
|---|---:|---:|---:|---:|---:|
| Persistent (32 tasks, 16 sequences) | 32 (16) | 32 (16) | 32 (16) | 32 (16) | 32 (16) |
| One switch (32 tasks, 16 sequences) | 32 (16) | 32 (16) | 32 (16) | 17 (4) | 32 (16) |
| Alternating (8 tasks, 4 sequences) | 8 (4) | 8 (4) | 8 (4) | 1 (0) | 8 (4) |
| Common-mode controls (8 tasks, 4 sequences) | 4 (0) | 4 (0) | 4 (0) | 4 (0) | 4 (0) |
| All (80 tasks, 40 sequences each) | 76 (36) | 76 (36) | 76 (36) | 54 (20) | 76 (36) |

Common-mode task 1 has camera-only bias and succeeds; task 2 has all channels shifted together and fails (see below). Do not mix out-of-model success with conditional certificate validation. Among the 72 local-model tasks for the unrestricted policies (persistent, one-switch and alternating), all three completed 72/72 with full observed contract. Hard K=0 completed and passed full measured contract 32/32 on its 32 declared persistent tasks. Hard K=1 did so 64/64 on the 64 declared persistent/one-switch tasks. It completed 8/8 alternate tasks but none pass full declared *temporal* contract; observed geometric/physical endpoint success does not establish switch-budget validity. Full measured contract across all families: 76/80 memory-free/local/soft, 48/80 hard-0, 68/80 hard-1 (some initial tasks of negative sequences remain legal).

## Sensing results: separate modality costs

| Persistent tasks (32 per policy) | All RGB-D images | Range packets | Individual rays | Gripper contact reads | Pressure reads |
|---|---:|---:|---:|---:|---:|
| Memory-free | 487 | 206 | 163,432 | 64 | 224 |
| Local prune | 487 | 165 | 129,936 | 64 | 224 |
| Soft priority | 485 | 148 | 117,440 | 64 | 224 |
| Hard K=0 | 453 | 80 | 70,992 | 64 | 224 |
| Hard K=1 | 487 | 165 | 129,936 | 64 | 224 |

All 256 source images per policy; counts above include source. Hard K=0 reduced camera images 6.98%, range packets 61.17%, range rays 56.56% against memory-free, with identical achieved task score and 108/160 single-admitted-group checkpoint priors. Soft memory reduced camera images 0.41%, range packets 28.16%, rays 28.14%. Local pruning alone reduces range packets 19.90%; thus hard memory's improvement is not all attributable to local early stopping. In second task alone (16 per policy, 128 source images each): baseline 242 images / 100 range packets; soft 240 / 69; hard K=0 220 / 32. This is a paired sensing-count observation, not wall-clock, energy, hardware acquisition cost, or proof of optimality.

| All local-model cases (72 per unrestricted policy) | Completed with full measured contract | Camera images | Range packets | Rays |
|---|---:|---:|---:|---:|
| Memory-free | 72 | 1,039 | 422 | 343,656 |
| Local prune | 72 | 1,039 | 306 | 257,188 |
| Soft priority | 72 | 1,095 | 266 | 231,768 |

Soft memory preserves full local-model union hypotheses and 72/72 success including alternating faults. Compared with 068 it used 36.97% fewer range packets and 32.56% fewer individual rays, **but 5.39% more total camera images** (remote image count 519 vs 463; each policy used 576 source images). Compared with local pruning, soft saved 13.07% of range packets at the cost of additional images. This is a trade-off, not a universal cost improvement. For one-switch alone, soft used 487 images / 97 range packets vs baseline 442 / 173; priority can waste camera sensing when the hint is stale. Local pruning is a useful no-memory baseline and may be preferred for costly cameras.

Hard K=1 (64 declared persistent+one-switch tasks) used 915 images / 260 range packets / 218,824 individual rays vs baseline 929 / 379 / 307,712: 1.51%, 31.40%, 28.89% fewer respectively. One-switch alone 95 vs 173 range packets (45.09% fewer). Hard K=0's lower count in switching families reflects refusals and cannot be interpreted as efficiency at equal task success.

## Physical endpoint evidence

For every declared persistent task (all five modes), every one of the 32 initial transport, total-release and withdrawal endpoints satisfied actual/predicted goal containment, initial witness hull coverage, and measured motion allowance. Max initial carry drift 31.172 mm; max total release 1.016 mm; max withdrawal 0.305 mm in all five modes for that group.

On all 72 local-model tasks, corresponding max drift for memory-free/local-prune: 31.172, 1.016, 0.305 mm; soft: 31.174, 1.016, 0.305 mm. All 360/360 legal acquisitions per unrestricted mode had coverage and certification. Hard K=1 64 declared tasks all passed, maxima 31.172, 1.016, 0.305 mm. Endpoint allowances are 35, 12, 12 mm. These quantify outward bbox endpoint displacement, NOT continuous path or mechanical grasp safety; 068's known developmental physical release drift of 51.49 mm under the 12 mm hypothesis remains unresolved.

## Falsification and failure modes

- Single-switch, hard K=0: 17/32 actual verified (4/8 camera-to-range, 4/8 range-to-camera, 1/8 within-task switch, 8/8 subtle switch); 15 contradictions. Only 4/16 completed both tasks. All four subtle-switch sequences completed yet none qualified as a full temporal two-task contract. The absence of measured false geometry certificates here is not a proof of safe rejection when the budget assumption fails. Alternate, hard K=0: 1/8 verified and 7 contradictions, no two-task sequence succeeded.
- Hard K=1 alternate: 8/8 verified, all outside full temporal contract; the reached good-group path exceeds K, and current observations sometimes do not expose the excess switching. Never treat this as proven harmless.
- Common-mode task 2: every mode authorized 4/4 wrong initial transport, release and withdrawal, zero actual successes. Memory-free, local-prune, hard K=1 each falsely verified 2/4; soft and hard K=0 each falsely verified 4/4. This is a worse failure than an abstention. Some total-release drift violated 12 mm (max 67.876 mm for memory-free/local/K=1 and 48.887 mm soft). No claim of global fail-safe operation. A genuinely independent reference is necessary against common-coordinate corruption.
- Analytic silent-switch counterexample (separate from physical trials): stage one anchor x=.4 m, two camera packets at .56 m (one permitted omission cannot make camera compatible), range at .4 m. Hard K=0 eliminates camera. Stage two actual occupied x=[.31,.41], anchored at .41; good camera reports [.31,.41] twice, bad range reads .50. Hard K=0 admits only range, gives x hull [.389,.521], certifies 12 mm padded release into x goal [.34,.62], despite actual x=.31 outside. K=1 and local union include actual truth and refuse the release. Exact numerical record in index oracle. Thus contradiction-only recovery cannot make hard assumptions safe under unbounded switches. This counterexample meets current local good-group premise, but intentionally violates K=0. No such certified exclusion appeared in physical one-switch/alternating trials; the mathematical counterexample still demonstrates the possible failure.

## Verification and development

Independent replay checked 400 task traces, 5,856 acquisition prefixes, 5,421 prefixes with an actual measured declared good-group path under the compared policy's budget, **zero truth exclusions on those 5,421 prefixes**. 80 paired source measurement groups. A legal good-group path is checked using schedule-declared intact groups, actual recorded packet association/extrema checks, actual diameter and anchor; no claim that every individual pixel/ray hit or continuous trajectory was validated. 154 recorded violation entries all from common-mode controls (multiple entries per task). Sequence order, independent exhaustive history enumeration, numeric bbox geometry, prefix order/early stopping, final containment/rest observations, and endpoint predictions checked. The actual success flag also depends on runner's recorded gripper state. No hidden target data supplied to policy.

The finite DP test exhaustively enumerated 1,024 five-checkpoint mask histories and 200 seeded ten-checkpoint mask histories, budgets 0,1,2,4,9: 35,600 prefix comparisons against literal path enumeration passed. The geometric proof is conditional: any true model-valid path remains admitted by induction since true current group cannot be refuted by good observations; projecting the feasible path set onto its current group is exact because geometry is independent across checkpoints. Soft memory's order changes neither union assumptions nor coverage. DP correctness and this exact finite test do not imply universal physical safety.

Development seed 69001 retained: 100 tests, 1,419 replayed prefixes, 1,322 legal-temporal prefixes and zero conditional exclusions; 40 violation entries all common-mode control. Each policy falsely verified the common-mode second task; all five authorized wrong transport/release/withdrawal. Development hard-0 completed 4/8 one-switch and 0/2 alternating; hard-1 completed 8/8 one-switch and 2/2 alternating (latter out-of-budget). Persistent all 8/8 each. No results used from held-out before freezing source/protocol. Earlier physical simulator limitations and negative controls preserved.

## Reproducibility

- [Held-out evidence index](results/experiment-069-held-index.json): 20 base64-gzip chunks, decompressed compact JSON SHA-256, paired statistics by family/task, all audit counts and exceptions, integer-state/silent-switch test, source blob hashes.
- [Separate development index](results/experiment-069-dev-index.json): 5 chunks (100 tasks).
- Source: [temporal witness](../../experiments/external-pybullet/temporal_witness.py), [physical runner](../../experiments/external-pybullet/temporal_witness_robot.py), [independent trace audit](../../experiments/external-pybullet/temporal_witness_audit.py), [state oracle](../../experiments/external-pybullet/temporal_witness_oracle.py), [post-protocol pack/verify](../../experiments/external-pybullet/temporal_witness_pack.py).
- Python 3.12.16, Linux x86-64, PyBullet 3.2.7, NumPy 1.26.4, OPENBLAS_NUM_THREADS=1.

From repository root, in this Python environment:
```sh
export OPENBLAS_NUM_THREADS=1
python experiments/external-pybullet/temporal_witness_oracle.py --output /tmp/069-oracle.json
python experiments/external-pybullet/temporal_witness_robot.py --seeds 69051 69052 69053 69054 --output /tmp/069-held.json > /tmp/069-held.log
python experiments/external-pybullet/temporal_witness_audit.py /tmp/069-held.json /tmp/069-audit.json
python experiments/external-pybullet/temporal_witness_pack.py docs/oasis/results/experiment-069-dev-index.json --verify
python experiments/external-pybullet/temporal_witness_pack.py docs/oasis/results/experiment-069-held-index.json --verify
```
Both archive verification commands decompress/hash-check every chunk, verify trial order, and recompute replay/paired metrics; return 100 and 400. Raw full RGB-D frames, individual ray hit arrays and continuous trajectories not archived. Runtime nondeterministic; measurements are counts, not timing claims.

## Research interpretation

Hard memory is productive under a fixed-good-group premise but can silently certify wrong actions outside it. Soft memory is a defensible candidate default under 068's broader local assumption; it trades modalities and is not immune to common-mode bias. Established literature includes [Li et al. on time-varying sensor attacks](https://doi.org/10.1016/j.ifacol.2023.10.1580), [set-valued active diagnosis with discrete fault switches](https://doi.org/10.1016/j.automatica.2016.07.033), and [optimal test/sensor selection for active diagnosis](https://doi.org/10.1016/j.jprocont.2020.06.007). The DP and active fault diagnosis are not new. A candidate research contribution is task-conditioned physical sufficiency certificates and comparison of hard/soft fault memory under explicit switch assumptions and falsification; novelty is **not established**. Four seeds, selected scenarios, simulator self-masking and positive coordinate witnesses, clean source sensing, idealized sensor/error models, common-mode vulnerability and inherited non-universal drift assumptions limit external validity.

Next: an independently calibrated reference challenge that can detect common-coordinate bias before transport/release, with cost-aware selection while retaining memory-free geometric guarantees; include independent reference fault negative controls, switching scenarios, actual sensor calibration, stronger benchmark baselines and broader randomized physical validation. No claim of NeurIPS acceptance, first-ever invention, or hardware readiness.
