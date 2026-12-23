# Experiment 148 — uncertainty-gated recovery selection

23 December 2026. All 31 previous archive checks passed. Local CPU, no new physics or Codespaces. Prospective internal protocol and source hashes frozen before evaluation. Two previously verified Moving AI maps, eight fresh eligible start-goal pairs each (no overlap 145–147), two disjoint candidate routes, four possible blockers, slack 2/4/8, all ordered per-cell risks .08/.25/.40, q=.2/.5/.8. Training independent blockers; target matched, correlated (half independent/half common uniform latent variable with same marginals), or drift (swapped route risks). Six policies, 11,664 condition/sample-size configurations, 186,624 decision evaluation replicates, 5,971,968 sampled test worlds and 35,831,808 policy outcome lookups. Calibration shared across target conditions. Not physical simulation, online partial feedback or official benchmark.

Two independent offline calibration splits of n=32/128/512 paired worlds each, 16 repetitions/configuration. Split 1 chooses empirical first-success baseline and empirical terminal-success candidate. Split 2 validates paired terminal success difference. Normal gate switches if mean >1.645 SE (heuristic); Hoeffding gate if mean >sqrt(2 log(20)/n) (per-decision bound under iid matching, not simultaneous). All use identical feasible sets and retry rules. Exact target expected success from mask enumeration, separate 32 sampled target worlds per replicate. Primary metric matched n=128 averaged over random calibration replicates. Pair-cluster bootstrap, 10,000 draws within each map, nominal intervals conditional on 16 pairs/two fixed maps.

| Policy | Expected success % |
|---|---:|
| Oracle |89.1543|
| Ungated recovery |89.0686|
| Normal gate |88.9709|
| Hoeffding gate |87.8377|
| Shortest |86.6455|
| First-success |86.3173|

Normal gate vs first +2.65356 pp [1.76627,3.63548]. Harmful rate ungated 3.89660%, normal gate .01929%; reduction +3.87731 pp [2.83565,5.12153]. Both primary gates pass. Harm means lower true expected success than first baseline, denominator all decision replicates, not only switches. Normal gate vs ungated expected success -.09772 pp [-.15957,-.04319], descriptive. Normal gate switches 15.7215% vs ungated 31.0330%. Hoeffding gate observed zero harmful switches on matched test but no universal zero-risk guarantee.

Correlated target n=128: first 86.1140%, normal gate 87.8664%, ungated 87.8224%, harm normal .8054% vs ungated 5.8835%. Drift target: first 81.0889%, normal gate 85.9058%, ungated 86.5497%, shortest 86.6455%, harm normal .0675% vs ungated 1.8711%. Secondary results descriptive. Gate does not detect drift; confidence guarantees do not cover distribution shift. Normal bound is an approximation, not finite-sample guarantee. Offline paired feedback and known geometry constrain claims. No established novelty; sample splitting and confidence gating are established methods.

Exact deterministic re-execution reproduced result file, pair definitions and decompressed aggregate decision records by SHA256. Records contain decisions, exact expectations, per-replicate sampled success fractions and validation summaries, not individual outcome bits; seeds regenerate them. All 33 archive checks passed; full source, frozen protocol, inputs, results, records and audit packaged locally in oasis-experiment-148.zip. This commit stores summary only. Prior 26,720 recorded robot physics executions unchanged. Next consider prospective online partial feedback with shift detection, or synthesize evidence rather than increase synthetic counts.