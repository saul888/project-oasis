# Experiment 145 — external-map pilot

23 December 2026. All 17 previous archive checks passed. MiniGrid install unavailable; direct official map download blocked by DNS. Retrieved Moving AI MAPF random-32-32-10.map from https://github.com/Kei18/lacam/blob/dev/assets/random-32-32-10.map and verified exact Git blob SHA 1bade05615f6a8afc556d824a080c1b7b96e8cfe. Benchmark attribution: https://www.movingai.com/benchmarks/grids.html and Sturtevant (2012), Benchmarks for Grid-Based Pathfinding. Custom single-agent disruption overlay, not official MAPF scenarios or scores.

Prospective internal protocol and code hashes frozen before evaluation. Twelve seed-selected start-goal pairs on one 32x32 map, three internally node-disjoint candidate paths sorted by length, two candidate blockers per path, four-neighbor movements, budget longest candidate path +0/4/8. One recovery after collision, full blocker disclosure with probability q or only collided cell otherwise. 24 independent episodes per pair, 90 tasks per episode: normal, disruption, normal, 30 each. Cell probabilities (.22,.10,.30) normal and (.08,.36,.15) disruption by route rank. Common exogenous inputs. 288 episodes, 25,920 tasks, 259,200 selected policy outcomes. Frozen 144 adaptive mixture, fixed mixture, neutral and source only; arbitrary mapping from source route index to path length rank. Matched neutral first-success-only ablation, reward Thompson sampling (neutral prior), random and three fixed routes. All policies use same recovery. Structural policies know candidate blocker locations and geometry.

Primary mean success during middle phase:
|Policy|Success %|
|---|---:|
|Fixed shortest candidate|98.35648|
|Neutral|97.87037|
|Adaptive mixture|97.62731|
|Fixed mixture|97.58102|
|Source only|97.44213|
|First-success neutral|96.89815|
|Reward TS|96.12269|
|Fixed second|95.97222|
|Random|95.65972|
|Fixed third|93.26389|

Adaptive vs neutral -0.24306 pp [-0.48611,-0.03472]; adaptive vs fixed mixture +0.04630 [-0.08102,0.13889]. Both predeclared primary gates fail. Secondary descriptive contrasts: random +1.96759 [1.31944,2.62731], reward TS +1.50463 [.97222,2.00260], first-neutral +.72917 [.11574,1.35417], source +.18519 [.09259,.28935], fixed shortest candidate -.72917 [-1.26157,-.12731]. Pair-clustered paired bootstrap 10000 draws, nominal intervals conditional on one map and 12 pairs, no multiplicity correction. Adaptive phase success 98.32176/97.62731/97.46528%. Fixed shortest candidate 96.25/98.35648/96.44676%. Mean steps adaptive 18.6051, fixed shortest candidate 17.4833. High ceiling plausibly reflects alternative paths and generous budget. Disruptions are between tasks, not mid-task; known static map, hypothetical recovery and three candidate actions constrain external validity.

All 259,200 policy outcomes, exogenous inputs and adaptive weights reproduced exactly in deterministic rerun. 20 archive checksum entries passed. Full code, map, traces, protocol, pair definitions and audit packaged locally in oasis-experiment-145.zip; commit records summary only. No extra Codespaces credits or new robot physics. Prior 26,720 recorded physics executions unchanged. No established novelty or general superiority. Next prioritize synthesis, a larger externally sourced map suite with tighter fixed budgets and ordinary shortest-path/replanning baselines; do not optimize on these pilot results.
