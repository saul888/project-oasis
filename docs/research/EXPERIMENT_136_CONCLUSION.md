# Experiment 136: independent validation conclusion

22 December 2026. Internal research note. The fixed protocol is at [7f9ae4e](https://github.com/saul888/project-oasis/blob/7f9ae4e1e739b00aa3e3219bc3c8f4d5349589fe/docs/research/PROTOCOL_136.md). The completed evidence is at [113f499](https://github.com/saul888/project-oasis/commit/113f499), directory research/extensions/2026-12-22/oasis-validation-136-TQ1srf. Terminal output reports all 12 listed checksum checks passing and a successful GitHub push.

## Fixed primary outcome

32 independent primary episodes, 64 tasks each; eight additional stationary-control episodes. Three matched physics executions per scene: 7,680 fresh physics executions, 2,560 unique scenes. Cumulative recorded physics executions: 26,720. No physical robot trials.

| Policy | Primary successes / 2048 | Success % | Probes |
|---|---:|---:|---:|
| Side-pooled | 1512 | 73.828125 | 383 |
| Hidden first | 1488 | 72.65625 | 0 |
| Side-specific | 1473 | 71.923828125 | 466 |
| Original | 1434 | 70.01953125 | 1146 |
| Static pooled | 1454 | 70.99609375 | 434 |
| Always read | 1265 | 61.767578125 | 2048 |
| Always reverse | 1255 | 61.279296875 | 2048 |

Primary difference +1.171875 percentage points; episode-paired SD 3.505109 pp; t(31)=1.891276, two-sided p=0.067964 (derived from reported summary); paired t 95% interval [-0.091851,2.435601]. Stratified bootstrap interval [0.195313,2.197266] is a planned sensitivity analysis, not the decision criterion. Primary superiority gate failed. The practical 3-point margin was not reached, and the upper t bound is below that margin. Do not substitute bootstrap significance, change to a one-sided test, or extend sample size after seeing outcomes. The secondary comparison against side-specific adaptation (+1.904297 pp, nominal interval [0.518961,3.289633]) remains descriptive under the hierarchical gate. This is not proof of equivalence or no effect.

Hypothetical cost-adjusted utility: side-pooled 73.641113%, hidden first 72.65625%. No measured physical time or energy costs. Relative to original policy, side-pooled used 763 fewer probes across 2048 tasks, but used 383 more than hidden-first for 24 net additional successful placements. This is an aggregate contrast, not the causal effect of each individual probe.

## Stationary control

512 tasks: side-pooled 371 successes (72.460938%), hidden first 364 (71.09375%), original 393 (76.757813%), side-specific 377 (73.632813%). Side-pooled minus original -4.296875 pp, paired t interval [-10.293186,1.699436]. Eight episodes are insufficient to establish stationary noninferiority. 

## Decision

End the planned simulation campaign without claiming learned-policy superiority over hidden-first. Preserve every null and negative result. Original controlled recovery-view interaction remains the strongest evidence, as described in RECOVERY_COVERAGE.md at 125ab7453af5b7ef9926b1d8e8ae4963e4bcc701. Follow-up novelty and physical transfer remain open. Side pooling is a candidate inductive bias, not a validated general improvement. No new runs are warranted simply to obtain statistical significance. Prioritize an independently supervised physical or cross-simulator validation with measured recovery visibility, matched sensing budgets, strong baselines, and an explicit fixed analysis. Any new manuscript must be distinct from the existing submission and satisfy venue rules. No manuscript submitted by this note. 

Limitations: same simulator/task family, known finite action library, hypothetical shutter, assumed observable outcome feedback, internal protocol not external preregistration, no real-world reliability measurements. Counts above are derived from reported rates and task totals; no raw-trace re-execution was performed for this note.
