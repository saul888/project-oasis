# OASIS research protocol 089 (proposed, not preregistered)

## Question
Under a fixed observation budget, can online estimates of changing task-relevant dependencies improve goal completion relative to strong noncausal and causal baselines?

## Related work and novelty risks
- SCALE: https://openreview.net/pdf?id=WmF-fagWdD — causal context discovery via simulation.
- Causal Robot Learning for Manipulation: https://publications.ri.cmu.edu/causal-robot-learning-for-manipulation — relevant causal features and robustness.
- Revisiting active perception: https://doi.org/10.1007/s10514-017-9615-3 — goal-directed sensing.
- CausGround (preprint): https://arxiv.org/abs/2610.29702 — causal interaction grounding for adaptive planning. Closely overlapping; full paper and additional literature must be reviewed before claiming novelty.

## Candidate method
Maintain uncertain dependency estimates from action-conditioned observations. Allocate observation budget according to estimated reduction in goal-failure risk per observation cost. Invalidate affected plan segments only; revise dependency estimates when evidence contradicts them. Compare with uncertainty-only selection to isolate the causal contribution. This is a proposed method, not a novelty claim.

## Evaluation
Separate development seeds from locked evaluation seeds. Generate multiple object geometries, dependency graphs, irrelevant changes, hidden changes, and changes in dependency structure. Give each non-oracle method identical observations, intervention access, budget, and planner. Prevent ground-truth graph leakage. Compare random, target-only, recency, uncertainty-only, full-scene (report actual cost), static learned graph, and oracle graph (upper-bound reference). Add closest published reproducible methods after full-text review.

Primary outcome: task completion at matched observation budget. Secondary: observation cost, latency, replanning count, missed critical changes, and calibration. Report paired differences and bootstrap confidence intervals across independent scene seeds, not repeated deterministic frames. Include failure cases and ablations. Use a held-out budget sweep; do not tune on test seeds.

## Falsification
If the method does not outperform strong matched-budget baselines or its advantage disappears without oracle state, reject or revise the hypothesis. No guaranteed publication or novelty.

## Existing work
Preserve experiments 076–088 as engineering evidence. They do not establish learned causal adaptation or articulated robot control. Prior perfect-state and scripted-grasp assumptions must be removed in subsequent evaluation.
