# OASIS Experiment 151 — exact belief-state comparison
24 December 2026 | Project lead: Denzel Mboya | AI-assisted research implementation

## Result
Both locally frozen primary criteria passed on the specified small-map distribution: the static recovery heuristic's mean terminal probability was 93.6200%, exact optimal 93.6817% (difference -0.06176 pp, paired map-cluster bootstrap 95% CI [-0.15344,-0.00279] pp; noninferiority margin -1 pp). The median paired full-policy solution-time ratio was 0.33244 (95% CI [0.25923,0.38856]; upper bound below 0.5). Thus 66.8% median time reduction relative to the exact solver in this implementation. Time includes preprocessing and full reachable-policy value computation, not just action-selection latency. The mean absolute exact time was 0.836 ms versus 0.202 ms for static recovery (exact is already cheap on these maps). Python allocations measured separately on 64 matched scenarios: median 13,380 bytes exact, 9,424 static. No process RSS or hardware peak claim. These are numerical expected probabilities, not counts of physical robot successes.

| Method | Mean success % | Difference to exact pp | Median paired time ratio |
|---|---:|---:|---:|
| Exact belief-state planner | 93.6817 | 0 | 1 |
| Static recovery (OASIS candidate) | 93.6200 | -0.0618 | 0.3324 |
| Known-model terminal-macro heuristic | 93.6126 | -0.0691 | 0.5460 |
| First-attempt probability heuristic | 93.5227 | -0.1590 | 0.1278 |
| Shortest-path replanning | 81.3737 | -12.3080 | 0.1130 |

128 independently seeded held-out maps, each with a stationary and a changing blocker regime (256 matched map-regime scenarios); 64 separate development maps; 288 disjoint stress maps and 64 separate mismatch maps. Model: independent binary stochastic edges, collision and noisy incident-edge observation, unit costs, finite budget, transitions after every action. Exact reference evaluated all available primitive actions and passed 24 tiny independent brute-force joint-world comparisons, additional analytic and dominance tests. Policy evaluation sums probability rather than sampling trajectories. No new physical executions. No external preregistration.

## Important negative and boundary findings
The simpler first-only comparator is extremely strong: OASIS gains just +0.09726 pp (post-hoc paired 95% CI [-0.06669,0.28891] pp), and median paired time is 2.47x first-only. This provides no demonstrated advantage over first-only after accounting for computation. 216/256 exact scenarios already achieve 100%; 124/128 map clusters show zero OASIS-exact gap; two clusters lose more than 1 pp, worst -4.73 pp (seed 1511102). Primary evidence is therefore limited by a ceiling effect. Stationary approximation equals exact; changing mode difference -0.12353 pp. The gate is not a safety guarantee and the effect is not a verified novel method.

| Stress (independent seed count) | Exact % | Static recovery % | First-only % |
|---|---:|---:|---:|
| Noisy probe (64) | 96.27 | 96.10 | 96.27 |
| Three blockers (64) | 92.50 | 92.29 | 92.13 |
| Zero slack (64) | 85.14 | 85.14 | 85.14 |
| Slack 5 (64) | 98.87 | 98.44 | 98.87 |
| 4x4 (32) | 94.43 | 94.43 | 94.43 |

Mismatch (true hazard .12, believed .04; 64 separate maps) shows no observed performance change for any policy on these particular maps. This is not evidence of general robustness; likely weak stress because many solutions avoid uncertain edges. Correlated blockers not included. All tests locally frozen (code and development hash) before held-out generation; margins selected without advisor approval. No novelty claim, no physical proof, no submission. 

## Reproduce
Python 3.12 and NumPy 2.3.5 used; CPU/platform recorded in RESULTS.json. Run `sha256sum -c SHA256SUMS.txt`, `python -m unittest -v test_planner`, `python audit_151.py`. To rerun the frozen experiment, copy the package to a new directory, run `sha256sum -c FREEZE.sha256`, then `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python run_151.py`; timings and timing CIs will vary. Do not overwrite archived evidence. development.py is provided for reproducing development results separately (rerunning changes its measured timing and breaks the frozen hash). Raw JSON and logs included.

## Next validation (152, not yet run)
Use a prospectively specified harder graph generator: institutionalized choke points where every plausible route crosses uncertain edges and recovery alternatives compete for slack; include correlated blockers and changing hazards, and separate full primitive-action exact planning versus strong first-only, terminal-macro, and adaptive receding-horizon policies. Use development-only sample sizing and frozen out-of-sample maps. Predeclare a primary gain over first-only at a practical planning budget rather than only equivalence versus exact; choose application-relevant margins with an advisor. Include independent implementation and replication in a recognized simulator. Until then, focus paper on controlled first-versus-terminal ranking reversals rather than claiming broadly superior planning.

Evidence archive SHA-256: `2aa5625064f547fb2b21345a865a9bdcf3acbc27d7b966b861811f8211e0f630` (full reproducibility bundle retained separately).