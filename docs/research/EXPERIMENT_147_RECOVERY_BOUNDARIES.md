# Experiment 147 — recovery advantage boundaries

23 December 2026. Local CPU, no new robot physics or Codespaces. All 23 Experiment 146 archive checks passed. Initial import failed for missing copied training/calibration JSONs; restored exact prior dependencies and updated frozen input manifest before any evaluation. No changes to policy code or protocol.

Two verified external maps from 146, eight new eligible pairs per map, excluding 145/146 pairs in either orientation. Two internally disjoint candidate paths, shortest length 8–24, alternative at most four longer. Four per-cell independent risk levels .05/.15/.30/.45, all 16 ordered combinations; five budgets shortest+0/2/4/8/12; five calibrated disclosure probabilities 0/.25/.5/.75/1. One BFS retry (except no-retry ablation), collision costs one step. 6400 equally weighted contexts, 128 independent conditional samples each, 819200 sampled scenarios and 4096000 matched policy lookup outcomes. Known-distribution oracle selection, not a trained agent.

Let F(a) denote first success and Rc(a), Ro(a) unconditional probabilities of first failure followed by rescue under closed/open observation. S(a,q)=F(a)+Rc(a)+q(Ro(a)-Rc(a)). Recovery-aware selection beats first-only iff a feasible alternative's rescue advantage exceeds its first-success disadvantage. For two actions define D0=S(1,0)-S(0,0), D1=S(1,1)-S(0,1). Select 1 iff (1-q)D0+qD1>0; strict interior crossing q*=-D0/(D1-D0) if endpoint signs differ. 6400 checks against direct mask enumeration, max error 4.44e-16; 53 of 1280 pair-budget-risk combinations exhibit strict interior crossing. This is total probability, not a novel theorem; oracle optimality within the action set is by construction.

| Policy | Exact expected success % |
|---|---:|
| Forecast recovery |84.842967|
| Static recovery q=.5 |84.809153|
| First-only with retry |83.621720|
| Shortest with retry |81.525704|
| First-only no retry |70.917578|

Forecast vs first +1.221248 pp, positive in 719/6400 contexts (11.234375%), average gain when positive +10.870633 pp. Sampled gain +1.223145 pp with conditional sampling normal interval [1.193589,1.252700]; not map population inference. Gain by extra steps 0/2/4/8/12: 0/2.967190/2.362557/.564431/.212061 pp. No selection gain in 1120 contexts with only one feasible route. Both feasible: 5280 contexts, mean gain +1.480300 pp. Forecast minus static +.033814 pp, minus inverted forecast +.302008 pp. Enabling retry for first-only gives +12.704142 pp. Frequency and magnitude depend on the equally weighted design grid.

Post-hoc illustration: random map pair 3, slack 4, per-cell risks .45/.30, q=1; F=.3025/.49, Ro=.6975/0, expected total 1/.49. Initially less reliable action wins because recovery is possible. Not a general guarantee under estimated probabilities.

All 4096000 recorded outcomes and context results reproduced exactly via deterministic re-execution (decompressed traces hash verified). 31 archive file checks passed. Full source, protocol, maps, context records, sampled outcomes, dependencies and audit packaged locally in oasis-experiment-147.zip; commit records summary only. Not millions of independent physics executions; prior 26720 recorded physics runs unchanged. Same two external maps, custom dynamic overlay not official benchmark, hypothetical disclosure and known risks; no demonstrated scientific novelty. Next: consolidate evidence and test estimated margins under misspecification rather than assuming oracle access. Do not tune on these test outcomes.
