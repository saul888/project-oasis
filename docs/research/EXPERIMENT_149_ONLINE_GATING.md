# Experiment 149 — selected-action online recovery gating

23 December 2026. Local CPU, all 33 prior archive checks passed. Internal prospective protocol and source hashes frozen before evaluation. Two verified external Moving AI maps, 8 fresh pairs each excluding 145–148 in either direction, two disjoint candidate routes, four blockers, slack 4, q=.35, one BFS retry. 32 episodes per pair/scenario, 180 tasks, 60 per phase. Stationary, swap and restore, reverse swap and restore, correlated swap (half common-uniform blockers in middle phase). 2048 episodes, 368640 common tasks, 2949120 policy outcomes. Five online learners share alternating forced exploration every fifth task, observe only selected first and terminal outcomes, discount .95, beta prior .65 strength 2. Gated policy switches from first-mean maximizer to terminal-mean maximizer if difference exceeds 1.645 approximate independent posterior SD. Heuristic, not calibrated confidence under adaptive sampling or drift. Structural comparator uses first means and known geometry with independence assumption. Privileged reference knows distribution, not realized blockers.

Primary disruption success and harmful-action rate (%):
|Policy|Success|Harm|
|---|---:|---:|
|First|91.6330|23.5243|
|Ungated|93.1250|34.0549|
|Gated|91.7567|23.4776|
|Structural|93.5178|23.3963|
|Reward TS|92.7615|30.0716|
|Shortest|91.8631|41.6667|
|Random|90.7389|36.4095|
|Oracle|95.1693|0|

Gated minus first +0.12370 pp [0.00543,0.31467]; ungated minus gated harm +10.57726 pp [3.80306,17.44694]. Both primary gates pass. Harm means terminal expectation lower than true first-optimal action, all tasks including exploration. Not physical safety or regret against terminal-optimal action. Gated minus ungated success -1.36827 pp [-2.69208,-0.09112]; minus structural -1.76107 pp [-3.09250,-0.49040]. Structural has higher success and slightly lower observed harm than gated; no claim of overall safety improvement. Gated remains close to first-only. Pair-cluster bootstrap 10000 draws stratified by map; intervals conditional on two fixed maps, other comparisons descriptive.

All outcomes checked against deterministic simulator lookup; full deterministic re-execution matched results, pair definitions and decompressed trace SHA256 exactly. All 35 archive checksum entries passed. Full code, protocol, maps, traces, dependencies and audit packaged locally in oasis-experiment-149.zip; this commit records summary only. No extra Codespaces credits or physics runs; earlier 26720 recorded physics executions unchanged. Known geometry, predefined routes, simulated between-task shifts and hypothetical recovery limit claims. Not official benchmark or independent replication. Scientific novelty unestablished. Recommend consolidating evidence rather than tuning further on this suite.