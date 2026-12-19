# Experiment 075 — task-conditioned independent witness sampling

## Motivation and scope

Experiment 074 authenticates packets but cannot determine whether a cooperating endpoint has signed stale measurements. This **synthetic finite-grid** experiment evaluates a complementary check: randomly sample a fixed public task-critical region using a trusted independent reference acquisition path. It is not a physical proof of freshness; unchanged geometry can legitimately match old observations. No physical robot experiment is claimed.

The input is a frozen claimed 32 × 32 discrete height map (1,024 cells). A public 8 × 8 release-critical region (64 cells) is fixed before selecting any probes. It is deliberately illustrative, not yet derived from the 073 certificate or the real object footprint. The reference returns one independently acquired cell value per query. Disagreement means absolute difference greater than 1 unit, or missing observation. Stop on the first mismatch, but cap checks at a precomputed sample budget. The true state must remain stationary during a check; the fault pattern and claim must be fixed before sample selection. A reference that shares the original sensor fault voids the guarantee.

For a region of N cells with at least d disagreeing cells, a sample of k distinct uniformly chosen cells misses every disagreement with probability at most C(N-d,k)/C(N,k). If k>N-d the probability is zero. The bound is a conditional sampling risk, not a posterior probability of sensor freshness, safety or correctness. We select the smallest k with miss probability <=0.05 for d=4. This classical finite-population audit bound is not novel.

## Fixed experiment

500 seeds 75051–75550 × 8 families × 4 modes = 16,000 synthetic trial-mode combinations, paired on seed and family. Compare task-region bound (33 checks), uniform whole-grid bound (539), uniform whole-grid equal budget (33), and whole-grid full-budget early stopping (1,024). All modes draw random distinct indices and stop upon disagreement. Separate deterministic scene and sampling pseudorandom streams; this is a reproducible simulation, not a cryptographic challenge generator. No hyperparameters selected from observed results. Exact enumeration independently checks 384 small-population cases and minimal budgets. Each trial verifies query uniqueness, observed values, stop behavior and count, then archives its summary row.

Families: clean; four and eight mismatches inside the critical region; one mismatch inside (below guarantee); four mismatches outside (out of scope); common-mode reference (both channels stale); reference loss; one reference measurement noise beyond tolerance. Loss and noise are deliberately retained as false-revocation stress tests. The full-budget comparator still early-exits on disagreement.

## Results

| Family | Task 33 | Uniform 539 | Uniform 33 | Full budget |
|---|---:|---:|---:|---:|
| Four critical mismatches | 467/500 | 475/500 | 73/500 | 500/500 |
| Eight critical mismatches | 499/500 | 498/500 | 107/500 | 500/500 |
| One critical mismatch | 245/500 | 267/500 | 22/500 | 500/500 |
| Four outside | 0/500 | 471/500 | 65/500 | 500/500 |
| Common mode | 0/500 | 0/500 | 0/500 | 0/500 |
| Reference loss | 500/500 | 500/500 | 500/500 | 500/500 |
| Reference noise | 245/500 | 267/500 | 22/500 | 500/500 |
| Clean | 0/500 | 0/500 | 0/500 | 0/500 |

Entries are rejections, not task completions. The exact miss probabilities at four mismatches are 0.0495218579 and 0.0499952841 for task and uniform sufficient budgets. The observed four-critical task detection rate is 93.4%, not 95%; finite-sample observed rates need not equal the theoretical probability. Do not claim observed 95% detection. Under the conditional model the task budget is 93.88% smaller than the whole-grid sufficient budget; clean cases use exactly those counts. Mean probes in four-critical cases are 13.202 vs 206.382 (early-exit both). Real acquisition latency and cost are unmeasured. Region restriction loses visibility outside the region. A single critical mismatch can escape; common-mode faults defeat even exhaustive comparison; noise can trigger undesired stops. This forbids promotion to a safety gate without a defensible physical mismatch lower bound, calibrated independent reference and task-region coverage.

## Reproduce

    python experiments/external-pybullet/independent_witness_test.py > experiment-075-witness.json

Summary: docs/oasis/results/experiment-075-witness-summary.json. The two numbered base64 parts concatenate (strip whitespace), decode to gzip, then decompress to the full JSON. Check SHA-256 recorded in summary. The files contain no physical results.

## Related work and next gate

Classical audit sample sizing and confidence: Aslam, Popa and Rivest, On Estimating the Size and Confidence of a Statistical Audit (EVT 2007), section 4: https://www.usenix.org/legacy/event/evt07/tech/full_papers/aslam/aslam_html/index.html .
Active perception for manipulation: Le, Saxena and Ng, Active Perception: Interactive Manipulation for Improving Object Detection, https://cs.stanford.edu/~quocle/activevision.pdf .
Neither selective sensing nor the finite-population risk formula is a novelty claim. Candidate research next: derive validated minimum mismatch support and inspection strata from OASIS's existing physical task certificates, rather than arbitrarily defining a square; evaluate independent ray/pressure acquisitions against clean, shifted, occluded, one-cell and common-mode controls, and compare end-to-end adaptation cost. Without independently established quality/coverage assumptions, no probabilistic certificate is justified.
