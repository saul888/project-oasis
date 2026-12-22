# Experiment 138 — recovery-aware navigation

22 December 2026. Local custom discrete grid experiment, NOT an official MiniGrid benchmark. MiniGrid and Gymnasium were absent and pip could not locate the dependency. No new robot physics or Codespaces executions.

## Design

Three corridor routes with two internal junctions, known static geometry, hidden blocked cells drawn before each episode. One initial route and one shortest-path recovery plan, with identical information and retry budgets across policies. Collision cell is observed by all; an open recovery observation reveals remaining blockers, otherwise only the hit cell is known. A blocked attempt consumes one movement step. Budget is 12, 16 or 20. Training 3,000 worlds; independent matched and shifted test sets of 3,000 each. Seed ranges begin 1380000, 1390000 and 1400000 respectively. Obstacle probabilities per candidate cell upper/middle/lower .22/.10/.30 in training and matched, .12/.36/.15 in shifted. Frozen empirical F, R_closed, R_open per budget. Recovery-aware selection maximizes F+(1-q)R_closed+qR_open. Forecast q uniform, shutter Bernoulli(q), common across policies. No test-time learning.

| Policy | Matched final % | Shifted final % |
|---|---:|---:|
| Shortest | 90.10 | 74.40 |
| First-success selection | 90.10 | 74.40 |
| Static recovery | 90.3333 | 74.4333 |
| Forecast recovery | 90.40 | 75.10 |
| Forecast without budget context | 90.10 | 74.40 |
| Random | 83.9333 | 81.80 |

Paired nominal bootstrap 95% intervals (10,000 draws) for forecast recovery minus shortest: matched +0.30 pp [-0.20,0.8333]; shifted +0.70 pp [-0.1333,1.5333]. Forecast recovery vs static recovery shifted +0.6667 pp [0.20,1.1667]. No multiplicity adjustment, exploratory comparisons. Mean movement steps for forecast recovery vs shortest: matched 10.2123 vs 8.6663; shifted 11.0127 vs 10.318.

Post-hoc fixed-route check: upper/middle/lower final success 84.1333/90.10/77.90% matched, 87.1333/74.40/83.5333% shifted. The best shifted fixed route is selected retrospectively, not a confirmatory comparison. All 36,000 archived policy outcomes were rechecked against regenerated worlds and trajectories. Local source, raw JSONL, output, diagnostics and checksum manifest were packaged in oasis-experiment-138.zip for the user; this GitHub commit records the summary only, not the archive. Python 3.13.5, NumPy 2.3.5. The initial test fixture chose the wrong blocked lane for the deterministic BFS tie-break and was corrected before model calibration or outcome evaluation.

## Decision

The frozen model has not established superiority to shortest-path selection and is worse than random under the specified shift. It accounts for recovery observations but cannot learn changed route reliability. The synthetic change occurs across evaluation splits, not mid-episode. One generator, one geometry, perfect open observation and one retry limit external validity. No external preregistration or new scientific novelty claim. A prospective next experiment could test online route reliability estimation against ordinary online planning/bandit baselines with independent worlds. No need to increase robot physics count. Cumulative prior recorded physics executions remain 26,720.
