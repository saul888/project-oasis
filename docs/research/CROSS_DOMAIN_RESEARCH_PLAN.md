# Cross-domain OASIS research package — 22 December 2026

## Scope and evidence

Original robotics evidence remains at 113f499 (26,720 cumulative simulated physics executions). The fixed primary comparison in Experiment 136 was inconclusive. No physical data, independent cross-domain data, or first-ever novelty claim.

The executable [recovery_core.py](recovery_core.py) implements a finite two-stage model. For initial action a, first success F(a), unconditional failure-mode probabilities p_i(a), observed label z_i, conditional rescue probability r_ij(a), and independent recovery availability q:

S(a,q) = F(a) + q * sum_z max_j sum_(i:z_i=z) p_i(a) r_ij(a).

Here recovery actions are selected separately for each observed label. If the recovery frame is unavailable the episode terminates. If all labels are merged, only a common retry action can be selected. Under identical costs and dynamics, the information-aware optimum cannot be worse than the optimum with merged labels, because it can choose the same retry in every label. Selecting solely by F can be suboptimal. This is a finite-horizon decision calculation, not a new theorem or a general model of recovery without information.

Worked example: A has F=.75 and R=.05; B F=.50 and R=.50. They cross at q=5/9. If B's recovery is blocked (R=0), A is preferred for all q. This illustrates why changing only recovery opportunities can change the ordering.

Executed locally with standard-library Python, seed 137, 10,000 random toy instances, 3 first actions, 3 failure modes and 3 retry actions, exact expected values:
- Myopic first-action selection, optimal conditional retry: 83.8304921783%.
- Recovery-aware full-model oracle: 84.1729999517%.
- Full-model oracle with merged recovery observation labels: 83.6915044042%.
- Strictly inferior myopic first selection in 7.3% of generated instances.
- Five unit tests passed (reversal, blocked recovery, information partition, invalid input, grid enumeration). The full-model comparison is guaranteed by construction; the rates describe only this artificial distribution and are not evidence of learned policy generalization. No new physics executions. Source SHA-256 bffb153e9c76fc481c9b81234b7db362da78e080b5d8771c303fd87990a53192 for the locally executed file.

## External benchmark integration design (not executed)

1. MiniGrid Dynamic Obstacles: https://minigrid.farama.org/v2.2.0/environments/minigrid/DynamicObstaclesEnv/ . Start with official observation/action interfaces and fixed seeded environment episodes. The native collision termination must be respected. If testing a recovery-enabled variant, clearly label it as modified, not an official leaderboard result. Add an explicit nonterminal recoverable disruption before goal completion, with matched first-stage dynamics and separately randomized recovery observations. Record native and modified results separately.
2. ALFWorld: https://alfworld.github.io/ . Text-mode household tasks are a candidate agent test without a GPU. Use official held-out task splits, constrain actions to admissible environment actions, and introduce controlled recoverable changes only where semantics allow. Preserve task goals and expose only permissible observations. No live software accounts or destructive operations.
3. Existing recovery-aware benchmarks should be compared before claiming a new benchmark: https://arxiv.org/abs/2609.05178 (LIBERO-RECOVER). The exact small model above does not reproduce these benchmarks.
4. Freeze perturbation, seeds, budget, primary endpoint, and policies before running. Compare myopic, fixed robust, full-belief or equivalent planning, and learned policies under identical information, horizon and action budgets. Report original-task success, recovery opportunity, final success, costs, and paired task-level uncertainty. An optimal full-model oracle is a reference, not a fair learned comparator. No use of evaluator truth by evaluated policies.
5. MiniGrid, Gymnasium and PyBullet were not installed in the local runtime. No external benchmark execution or completed integration is claimed.

## Hardware-independent interface contract (design only)

Observation: timestamp, frame ID, coordinate frame, target estimate or explicit missing value, measurement quality. Command: bounded, validated proposed action and action ID; execution only through an approved hardware adapter. Feedback: observed result, completion timestamp, reason code (success, missed detection, empty grasp, unstable placement, aborted), and remaining budget. Evaluation truth is isolated in an offline logger, never exposed to the controller.

Adapter responsibilities: calibrated transforms, preflight capability checks, hardware-specific motion bounds and collision checking, explicit stop/abort behavior, controlled reset, audit trail, supervised commissioning. The planner must not bypass the adapter or infer stable success from gripper closure alone. Start with mock transport; do not dispatch commands to hardware until access, supervision, vendor-specific interface and safety checks are approved. No robot driver or live hardware test has been implemented.

## Manuscript structure

1. Research question and relationship to prior sequential planning and recovery.
2. Two-stage model and scope; elementary probability, not mathematical novelty.
3. Matched robotic recovery-view intervention (119–122) with controls and resource accounting, citing original work if permitted.
4. Exploratory extensions and fixed independent test (136), retaining null and negative results.
5. External benchmark and physical replication only after actual results exist.
6. Limitations, provenance, human contribution, AI-use disclosure, and reproducibility.
Before any new submission, verify status of existing paper, overlap rules, authorship, and venue-specific policies. No submission or acceptance claimed.

## Funding and publication tracker (checked 22 December 2026)

- Deep Learning Indaba 2027, Johannesburg, 11–16 July: financial aid applications opened 20 December 2026, close 10 January 2027 23:59 CAT. Registration waiver and possible travel/accommodation grants; limited, not guaranteed. Passport validity for travel grant at least 11 January 2028. Apply independently of paper submission. https://deeplearningindaba.com/2027/applications/ ; https://baobab.deeplearningindaba.com/indaba2027/apply . The publications track offers one author of an accepted paper complimentary attendance and shared accommodation, with stated priority; do not assume travel funding. https://deeplearningindaba.com/2027/call-for-papers/
- IROS 2027: IEEE RAS lists March 1, 2027 paper deadline. https://www.ieee-ras.org/event/2027-ieee-rsj-international-conference-on-intelligent-robots-and-systems-iros-70525/ . Assess fit and readiness before submission.
- NeurIPS 2027: official future-meetings page lists Europe; no confirmed paper deadline or financial assistance details found. https://neurips.cc/Conferences/FutureMeetings . Prior-year aid is not a guarantee of new-year aid.
- ICRA 2027 ordinary paper deadline September 16, 2026 has passed. Do not present travel grants for accepted RAS-member authors as a current open publication route.
- IEEE RAS IDEA 2027 travel-support page says applications open but lists November 15, 2026 deadline; treat as passed unless organizers confirm extension.

Related work: existing sequential planning incorporates future observations and decisions (https://www.sciencedirect.com/science/article/abs/pii/S0951832016300771); recovery through updated domain models predates OASIS (https://doi.org/10.3182/20120905-3-HR-2030.00184). Broad claims of inventing recovery-aware planning are not supported.

Priority: apply for Indaba financial aid and discuss lab access; external evaluations require dependencies and a frozen protocol. No additional cloud computing is needed for the exact toy model.
