# Experiment 143 — transfer to unseen maps

23 December 2026. Local CPU execution, no new robot physics or Codespaces. All 16 prior archive checksum entries verified. Internal prospective protocol and code hashes saved before running. Four previously unused, hand-designed corridor layouts: differing lengths, vertical distances, junctions and counts of possible blocked cells. Same underlying grid simulator, three candidate routes, one BFS recovery, six potential blocker cells. All routes fit minimum budget. Geometry and candidate blocker locations known to structural policies; actual masks and probabilities hidden. Original per-lane first-success prior rescaled by obstacle count. Discount, CUSUM, calibrated threshold, forced revisit and reset lengths unchanged from 142. New map lookup calculated from known geometry; not blind zero-shot or autonomous map discovery.

64 independent episodes per map-scenario cell, 120 tasks per episode, three scenarios (stationary, changing, misspecified). Total 768 episodes, 92,160 tasks, 921,600 selected policy outcomes. Fresh seed formula 14300000+100000*map+10000*scenario+episode. Changing: normal, lower-reliable, upper-reliable; misspecified: correlated pairs of unequal-risk obstacles with lower recovery availability in middle phase. Common exogenous inputs across policies. Primary mean over eight map-disruption cells, equal weight per cell. Both post-change phases of changing and middle phase of misspecified. No physical data, external benchmark or external preregistration.

| Policy | Primary success % |
|---|---:|
| Neutral-prior forced greedy |87.1875|
| Selective reset |86.5869|
| Transferred-prior forced greedy |86.3599|
| Calibrated global reset |85.9814|
| Fixed lower |85.3906|
| Window UCB |85.3687|
| Discounted reward TS |84.2261|
| Random |83.4131|
| Fixed middle |82.6855|
| Fixed upper |81.8481|

Selective vs global +0.6055 pp [0.3491,0.8569]; vs transferred-prior forced greedy +0.2271 [0.0220,0.4297]. Both predeclared primary gates pass. 10,000 paired episode bootstrap draws stratified by map-scenario cell; nominal intervals conditional on the four fixed layouts, not population-level map generalization. Other comparisons descriptive: selective vs fixed lower +1.1963 [0.7056,1.6821], window UCB +1.2183 [0.7935,1.6455], reward TS +2.3608 [1.9482,2.7808], random +3.1738 [2.7197,3.6279], neutral greedy -0.6006 [-0.9106,-0.2978]. Neutral-prior greedy is the strongest observed method. Its matched comparison to transferred-prior forced greedy differs only in prior and is descriptively +0.8276 pp. Selective vs neutral changes both prior and reset mechanism; cannot isolate causal contribution of prior from that contrast. Stationary alarm occurrence 14.0625% for both detectors (36/256 each); cannot directly compare to experiment 142's longer episodes.

Full code, frozen protocol, source inputs, traces, results, execution log, dependencies and audit packaged locally in oasis-experiment-143.zip. All 921,600 policy outcomes, alarms and exogenous inputs matched deterministic re-execution; 16 archive checksum entries passed. Re-execution checks consistency, not independent implementation or validation. GitHub commit stores this summary only. Earlier 26,720 recorded robot physics executions unchanged.

Conclusion: small selective-reset benefit over matched primary baselines in this test mixture, but no general superiority. Frozen source prior may be unhelpful in new maps; investigate transfer robustness using a matched prior ablation and external environment, not tuning on test results. Known geometry and candidate routes, one recovery, hypothetical observation and fixed corridor-family layouts constrain claims. Scientific novelty and physical transfer remain unestablished.
