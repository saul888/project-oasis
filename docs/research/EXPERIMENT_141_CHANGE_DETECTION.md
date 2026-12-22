# Experiment 141 — change detection in synthetic navigation

22 December 2026. Local CPU evaluation, no Codespaces or new robot physics. Prior 140 source snapshot checksums verified. Internal prospective protocol fixed before fresh evaluation. 640 independent episodes, 115,200 tasks, 1,382,400 policy outcomes; five scenarios (stationary, upper-return, lower-return, upper-then-lower, unequal-cell-return). 128 episodes/scenario, 180 tasks each. Fresh seed ranges start at 2100000 + 100000*scenario index. Same three initial routes, known map and one BFS recovery as 138–140.

Candidate: structural greedy with forced revisits after 15 unselected tasks, per-route two-sided Bernoulli likelihood-ratio CUSUM of selected first success (alternative shift .25, clipped .05–.95, threshold 3.5). Alarm triggers GLOBAL reset and 12 round-robin calibration tasks, neutral prior .65; not a selective per-arm reset. Matched forced-revisit greedy baseline has no detector. Structural model assumes equal independent cell probabilities within lanes. Reward-only baselines receive no such model. Privileged reference knows distribution, not realized blockers. Sliding-window reward UCB is a simple implementation, not a direct published reproduction.

Primary: equal-weight episode mean across upper-return and lower-return disruption phases and both disruption phases of upper-then-lower.

|Policy|Success %|
|---|---:|
|Detector|84.7396|
|Forced greedy|83.2161|
|Structural TS|82.7995|
|Structural greedy|81.9944|
|Reward TS|82.7083|
|Window UCB|84.1775|
|Random|81.8077|
|Frozen|77.3459|
|Fixed upper|78.5026|
|Fixed middle|78.9670|
|Fixed lower|87.6389|
|Privileged|90.2713|

Candidate minus forced greedy +1.5234 pp [1.1567,1.8924], minus structural TS +1.9401 [1.4931,2.3829]. Both fixed primary gates pass (10,000 stratified paired episode bootstrap draws). Window UCB +0.5621 [0.1389,0.9809], random +2.9319 [2.4435,3.4245], fixed lower -2.8993 [-3.3290,-2.4782]; secondary comparisons descriptive, nominal intervals. No general superiority claim.

Stationary episodes with at least one false alarm: 60.15625% (77/128), 1.08594 alarms per episode. Fraction with alarm during first disruption: upper-return 96.09375%, lower-return 95.3125%, upper-then-lower 98.4375%. Mean phase-relative first alarm among episodes with an alarm: 15.33,17.84,15.38 tasks (zero-based). These are alarm occurrence rates, not precise detection accuracy. Return-to-normal penalty: upper-return detector 85.94% vs forced greedy 88.75%; lower-return 86.45% vs 89.11%. Unequal-cell disruption detector 83.87%, forced greedy 83.88%, window UCB 84.97%, fixed lower 88.59%. No demonstrated robustness gain under misspecification.

Outcome audit regenerated all 640 worlds and checked 1,382,400 outcomes against simulator lookup, not independent policy reexecution. Frozen inputs and 14 archive checksum entries verified. Complete code, protocol, traces and results are packaged locally in oasis-experiment-141.zip; this commit saves summary only. Cumulative prior robot physics executions unchanged at 26,720.

Change-detection bandits predate this work: Liu, Lee and Shroff (AAAI 2018), https://doi.org/10.1609/aaai.v32i1.11746; Garivier and Moulines, https://arxiv.org/abs/0805.3415. Candidate combination does not establish scientific novelty. Next justified test: uncertainty-calibrated selective resets or soft memory mixtures with a stationary false-alarm criterion and matched exploration; avoid further tuning on the same evaluation data. External benchmark and physical transfer remain untested.
