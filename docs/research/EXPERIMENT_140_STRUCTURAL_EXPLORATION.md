# Experiment 140: structured exploration under changing route reliability

22 December 2026. Completed locally with the custom navigation grid from 138, frozen prior from 139, no new robot physics or Codespaces use. 512 episodes, 92,160 navigation tasks, 1,013,760 selected policy outcomes. 128 fresh independent episodes per scenario (stationary, shift, return, transfer), 180 tasks each. Internal protocol frozen before evaluation, not externally preregistered. All archived outcomes audited against deterministic simulator lookup; all 12 checksum entries passed. Complete source, traces, protocol, results and dependency versions packaged for the user in oasis-experiment-140.zip; this commit records summary only.

Candidate structural Thompson sampling pools first success across budgets, assumes independent equal blockage rates within each lane, maps first success f to per-cell p=1-sqrt(f), integrates all 64 masks and unknown shutter using known simulator geometry. Discount .90, prior weight 3, beta pseudo-count .01. The candidate has generator structure not supplied to model-free baselines; it does not see realized condition or unchosen outcome. Greedy structural ablation uses posterior mean instead of sampling. Standard pooled and budget-specific reward Thompson baselines use matched discount and prior weight. Prior factorized 139 unchanged. All fixed routes included.

Primary success, equal average of shifted portions of deterioration and return:

|Policy|Success %|
|---|---:|
|Shortest|75.3548|
|Frozen|75.7454|
|Factorized 139|78.6165|
|Context reward TS|80.5078|
|Pooled reward TS|82.0475|
|Random|82.4121|
|Structural TS|83.5742|
|Structural greedy|83.8672|
|Fixed lower|84.1667|
|Fixed upper|87.0736|
|Privileged reference|88.1348|

Candidate minus random +1.1621 pp [0.6250,1.7155]; minus pooled reward TS +1.5267 [1.0124,2.0508]. Both protocol primary gates pass (10,000 paired episode bootstrap draws stratified by scenario, nominal intervals). Candidate minus prior 139 +4.9577 [4.4466,5.4720]; minus structural greedy -0.2930 [-0.7487,0.1693]; minus fixed upper -3.4993 [-3.9583,-3.0273], minus fixed lower -0.5924 [-1.1426,-0.0358]. No general superiority claim or evidence that Thompson sampling itself is the improvement.

Return scenario structural TS success 88.06%, 83.44%, 87.98% by phase; structural greedy 90.21%,83.50%,90.20%. Transfer to previously unused lower-reliable distribution (.35,.25,.08): candidate 82.7604%, random 82.5260%, pooled reward TS 83.7500%, fixed lower 92.1615%, privileged 92.7344%. Candidate selects lower lane only 10.31% in this phase. Transfer results descriptive; failure to adapt quickly to new best route. The original model has no actual change detector, and geometry and initial routes remain predefined. The synthetic changes occur between tasks. Prior 26,720 robot physics executions unchanged.

Next justified question: whether structure-aware change detection and exploration can avoid neglecting a formerly unattractive option under model misspecification. Compare against nonstationary bandits, greedy structural baseline and fixed policies on independently generated shifts; do not claim scientific novelty without prior work and stronger external validation.
