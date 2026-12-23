# Experiment 142 — selective memory adaptation

23 December 2026. Local custom navigation grid, no external benchmark or new robot physics. All 14 prior archive checksum entries verified. Internal prospective protocol and code hashes saved before calibration. 128 stationary calibration episodes; independent evaluation: 896 episodes, 161,280 tasks, 1,935,360 policy outcomes across seven scenarios and 12 policies. Each episode has 180 tasks. Candidate uses the existing structural model, forced revisits and CUSUM, resets the selected route only and samples it for four tasks. Global comparators reset all routes and use 12 round-robin tasks. Threshold calibrated on separate stationary episodes, not test outcomes. Frozen threshold 4.5 (calibration alarm fraction 15.625%).

Primary success: equal-weight disruption average across five scenarios.

| Policy | Success % |
|---|---:|
| Privileged |88.7109|
| Fixed lower |85.4740|
| Original global reset |83.7161|
| Calibrated global reset |83.3594|
| Selective reset |83.0495|
| Window UCB |82.6628|
| Forced greedy |82.5391|
| Reward Thompson sampling |81.7747|
| Random |80.9115|
| Fixed middle |79.1211|
| Fixed upper |78.4857|
| Frozen |77.9987|

Candidate minus forced greedy +0.5104 pp, nominal paired episode bootstrap interval [0.2721,0.7500]; candidate minus calibrated global -0.3099 pp [-0.5807,-0.0404]; candidate minus original global -0.6667 pp [-0.9688,-0.3529]. Stationary test alarm occurrence 20.3125% for both calibrated models vs 53.90625% original global. All planned success gates not met: selective loses to matched global and misses <=20% alarm target. Stationary alarms per episode 0.2422 selective vs 0.2891 calibrated global and 1.0469 original global. Threshold calibration, not selective memory, accounts for reduction in episode alarm occurrence. Candidate improves return phase relative to both global variants in upper-return and lower-return but not forced greedy. No universal superiority. Fixed lower still better on primary mixture. Paired intervals nominal, no multiplicity adjustment, exploratory.

Full source, prospective protocol, frozen calibration, traces, results, execution log, audit and 16 checksum entries packaged locally as oasis-experiment-142.zip. All 896 worlds and 1,935,360 outcomes audited against deterministic simulator lookup, not independent policy reexecution. Additional frozen-policy descriptive comparator was present in code but omitted from written protocol; primary criteria unchanged. This commit is summary only. Prior 26,720 recorded robot physics executions unchanged. Same map, predefined actions and hypothetical shutter; no scientific novelty established.

Recommendation: do not tune the threshold on these test outcomes. Prioritize consolidating the navigation evidence and independent external evaluation, rather than adding more in-generator variants solely to obtain favorable comparisons.
