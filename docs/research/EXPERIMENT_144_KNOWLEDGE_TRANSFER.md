# Experiment 144 — adaptive trust in transferred knowledge

23 December 2026. Completed locally, no Codespaces or new robot physics. Experiment 143 archive verified (16 checks). Prospective internal protocol and source hashes frozen before evaluation. Four new hand-designed corridor maps, 32 independent episodes per map-scenario cell, 120 tasks/episode, four scenarios (source-like stationary, conflicting stationary, source-conflict-source switch, correlated unequal-risk blockers with reduced recovery availability in middle phase). 512 episodes, 61,440 tasks, 614,400 selected policy outcomes. Fresh seeds 14400000+100000*map+10000*scenario+episode. Same known geometry, six candidate blockers, three initial routes, one BFS recovery.

Matched policies use frozen source and neutral first-success priors rescaled for blocker count, strength 3, discount .90, forced revisit after 15 tasks. Adaptive mixture estimates per-route weight via normalized beta-Bernoulli marginal likelihood on discounted selected first outcomes. Equal initial weights; fixed-mixture comparator keeps weights .5. Discounted likelihood is a heuristic under change, not an exact calibrated posterior. No detector or resets in the four matched policies. Other baselines: fixed routes, random, discounted reward Thompson sampling, window UCB. Primary metric equal-weight average across 12 map-scenario cells (all conflicting stationary tasks, middle switching and correlated phases). 10000 paired episode bootstrap draws stratified by cell.

| Policy | Primary success % |
|---|---:|
| Adaptive mixture |90.51215|
| Fixed mixture |90.49913|
| Neutral |90.46875|
| Source only |90.02387|
| Fixed upper |88.61328|
| Window UCB |86.67969|
| Reward TS |85.83984|
| Random |84.37283|
| Fixed lower |83.78906|
| Fixed middle |82.88194|

Adaptive minus neutral +0.04340 pp [-0.20616,0.28429]; minus fixed mixture +0.01302 [-0.09115,0.11502]. Both predeclared primary gates fail. Descriptive contrasts: source only +0.48828 [0.25391,0.71615], fixed upper +1.89887 [1.46050,2.34158], UCB +3.83247 [3.37240,4.28391], reward TS +4.67231 [4.18397,5.15196], random +6.13932 [5.57943,6.69705]. Nominal intervals, conditional on these four fixed maps, no multiplicity adjustment. Structural policies have additional knowledge relative to model-free baselines.

Switching scenario mean source weight for middle route: .510 in source-like phase, .373 in conflict phase, .464 in restored phase. This shows a response in the intended direction, not a calibrated measure of trustworthiness. Mean adaptive success across same phases 91.094%,90.410%,90.078%; fixed mixture 91.035%,90.449%,90.059%. Dynamic weighting offers no established advantage here. Three mixture sanity checks passed. All 512 episodes, 614400 policy outcomes, exogenous inputs and adaptive weights reproduced exactly by deterministic rerun; 17 archive checksum entries passed. Complete code, traces, results, protocol, hashes and audit packaged locally as oasis-experiment-144.zip; this commit stores summary only.

No claim of novelty. Mixture-based dynamic borrowing predates this work: Schmidli et al. (2014), DOI 10.1111/biom.12242. Fixed maps, known routes, hypothetical recovery, selected outcome feedback, structural misspecification and 32 episodes/cell constrain conclusions. Prior 26,720 recorded robot physics executions unchanged. Do not retune on these test outcomes. Prioritize independent external benchmark implementation and synthesis; internal variants have repeatedly shown that simpler matched baselines are hard to improve upon.
