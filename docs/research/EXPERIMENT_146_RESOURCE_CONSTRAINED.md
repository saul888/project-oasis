# Experiment 146 — resource-constrained navigation

23 December 2026. Local CPU evaluation, no additional Codespaces or robot physics. Experiment 145 archive verified (20 checks). Two external Moving AI benchmark maps obtained from GitHub mirrors: random-32-32-10.map (LaCAM dev assets, blob 1bade05615f6a8afc556d824a080c1b7b96e8cfe) and maze-32-32-2.map (mathias1207/MAPF-Multi-Agent-Path-Finding main benchmarks, blob 795556c8e8f16854dda70353030ee8500db51e63). Both hashes and dimensions checked. Attribution https://www.movingai.com/benchmarks/mapf.html and Sturtevant (2012), Benchmarks for Grid-Based Pathfinding. Custom single-agent dynamic obstacle overlay, not official benchmark protocol.

Internal prospective protocol and code/map hashes frozen before successful evaluation. 12 seed-selected start-goal pairs per map, shortest length 8–24 and internally node-disjoint alternative at most 4 steps longer. No pair overlap with 145 on random map. Two opposite reliability shift directions, 24 episodes/pair/direction, 90 tasks/episode, 30 normal/30 swapped/30 restored. Two candidate blockers per route, per-cell .10/.32 risk reversed between phases/scenarios. Four-neighbor movement, budget shortest+0/2/4 uniformly, collision costs one step. Forecast q Beta(2,5), common Bernoulli shutter gives full blocker disclosure or collided cell only. One recovery BFS retry for matched strategies; repeated shortest baseline may replan until budget exhausted. All choose feasible candidate routes only. Alternative feasible in 59.7222% of equally weighted pair-budget combinations. Structural learner estimates route first success with .65 prior weight 3, discount .90, forced revisit after 15 feasible tasks, integrates exact independent blocker-mask probabilities. Matched first-only and static q=.5 ablations. Privileged reference knows risk distribution, not realized blockers. 1152 episodes, 103680 tasks, 829440 policy outcomes.

Primary middle-phase success (%):
|Policy|Success|
|---|---:|
|Privileged|81.3397|
|Static q|79.3403|
|Recovery aware|79.3316|
|First only|77.5231|
|Shortest repeated|77.0862|
|Reward Thompson|76.8837|
|Shortest once|76.4728|
|Random|75.5237|

Candidate minus first-only +1.80845 pp [1.26447,2.39012]; minus repeated shortest +2.24537 [0.50333,4.23329]. Both predeclared primary gates pass. Paired pair-cluster bootstrap, 10000 draws resampling within each map, nominal intervals conditional on two fixed maps. Descriptive contrasts: shortest once +2.85880 [1.09375,4.85250], random +3.80787 [3.06134,4.50810], reward TS +2.44792 [1.99363,2.88194], static q -0.00868 [-0.02315,0], privileged -2.00810 [-2.75174,-1.33970]. Recovery scoring helps in this design, but dynamic q does not improve on static scoring. Per-map primary success candidate/first-only/repeated shortest: random 80.6424/78.6285/78.9236%; maze 78.0208/76.4178/75.2488%. No per-map superiority testing. Mean movement steps candidate 14.5327 vs repeated shortest 14.5676 (all phases, includes failures).

All 829440 policy outcomes and exogenous inputs exactly reproduced by deterministic replay. 23 archive file checks passed. Full code, maps, traces, protocol, pair definitions, dependencies and audit packaged locally in oasis-experiment-146.zip; this commit records summary only. Prior 26720 recorded physics executions unchanged. Pair selection excludes bottleneck cases; fixed maps, known candidate blockers and geometry, modeled shutters and between-task changes limit external validity. Model-free comparators do not exploit the structural model. Not independent scientific replication or demonstrated novelty. Next prioritize synthesis and independently defined conditions to test when static recovery scoring helps; do not optimize on these test results.
