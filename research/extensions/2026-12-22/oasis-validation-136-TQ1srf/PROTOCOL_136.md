# Independent evaluation protocol: side-pooled recovery-aware adaptation (136)

Frozen proposal, 22 December 2026. This is an internal time-stamped protocol, not external preregistration. No new evidence has been collected. Do not run until the CPU-credit budget is acceptable.

## Motivation and scope

The final batch at a2edd5b found side-pooled adaptive success of 74.5361% vs hidden-first 71.3867% in the unseen-extremes scenario. That is post hoc, and the main batch primary comparisons failed to establish a benefit. Experiment 136 tests the candidate on independent episodes. It is a fresh simulator validation, not physical validation or a priority claim.

The source of the candidate is the frozen model_F_R in research/extensions/2026-12-22/oasis-final-batch-VDQ3GG/FROZEN_MODEL.json at a2edd5b, calibrated on experiment 129. The state model, initial belief [0.90,0.05,0.05], hazard .04 and greedy F+qR decision are unchanged. Pooling averages the two camera-orientation outcome coefficient arrays, but the hidden-first action still uses the actual visible orientation. All action candidates were defined previously. No parameter tuning is allowed on these new results.

## Design fixed before fresh data

- Primary: 32 independent episodes, 64 unique scene seeds each. 16 episodes alternate high/low sign agreement every 16 tasks, 16 low/high. Agreement values .85/.15 are out of the calibrated .35/.50/.70 range. They are parameter shifts within the same scene family, not novel task types.
- Negative control: eight additional independent 64-task episodes, stationary .70 agreement.
- Seed allocation: 140000–142559 inclusive, sequential episode/task assignment. Exogenous sign draw, side, forecast q and shutter are generated from separate fixed seed streams; q uniform and shutter Bernoulli(q). Shutter is applied in replay, not physically sampled in the engine. Both read and reverse use the diagnostic pulse. Hidden targets the side opposite the known recovery view, without pulse.
- Per task: generate three matched physics executions, read, hidden and reverse, all at the assigned side and condition. 7,680 executions total (6,144 primary, 1,536 control). No replay repetitions are counted as new physics. Evaluate each policy sequentially on its own feedback only, with common exogenous variables. All outcomes including failures are retained. No sampling of unchosen actions is exposed to a policy.
- Models have access to stable first-placement feedback and, if first fails and shutter opens, successful rescue feedback, as in final-batch replay. This is a modeled observation assumption; not a claim that a deployed robot can determine stability automatically.

## Comparators and analysis

Primary endpoint: side-pooled minus always-hidden final stable success, average over all 32 primary independent episodes, in percentage points. Estimate paired episode differences. Report two-sided approximate 95% paired t interval (n=32; t=2.039513446) and a stratified episode bootstrap (10,000 draws, resampling within the two start-direction groups). No claim of superiority unless the primary interval excludes zero in the favorable direction; use the t interval as the decision rule, bootstrap as sensitivity. Practical importance threshold: 3 percentage points; a point improvement below 3 pp is small even if statistically distinguishable. A lower confidence bound above 3 pp would establish a benefit larger than this margin in the specified generator.

Key secondary comparison is side-pooled vs side-specific adaptive with the same action library and feedback. Test this at the same nominal level only if the primary gate passes (hierarchical testing); otherwise treat as descriptive. Report always-read, always-reverse, original fixed-threshold and pooled nonadaptive three-action baselines. Report probe frequency and illustrative utility S-0.01*probe rate; the cost is hypothetical. Negative control shows stationary trade-offs, not a powered noninferiority test. No additional exploratory scenario can substitute for a failed primary endpoint.

## Sample-size sensitivity and budget

A 3 pp true paired improvement, 32 episodes, two-sided alpha=.05, approximate paired t-test power: 98.4%, 78.2%, 53.8%, 37.6% for between-episode paired SDs of 4, 6, 8, 10 pp respectively. These are calculated assumptions, not measured episode SDs. The previous repeated replay runs are not independent episodes and cannot supply a definitive power estimate. A larger study may be needed; the 32-episode budget is a compromise, not a claim of adequate power under every condition. Do not extend selectively after looking at the effect. If compute is insufficient, stop, preserve partial evidence, and do not call incomplete data confirmatory.

## Reproducibility and publication

Use original simulator commit 125ab7453af5b7ef9926b1d8e8ae4963e4bcc701, previously verified source hashes and archived experiment 129 model. Preserve script, frozen model, task plan, raw traces, episode metrics, dependency versions and checksums. Keep existing manuscript and branch intact. Report failure to reproduce honestly. A positive result still needs stronger external baselines, measured feedback assumptions and independent physical or cross-simulator validation. No new submission until overlap with existing manuscript and venue rules have been checked.

## Related literature checked 22 December 2026

- [Towards informative sensor-based grasp planning (2014)](https://www.sciencedirect.com/science/article/pii/S0921889013001838) uses failed grasp feedback to refine knowledge and replan.
- [Failure Handling of Robotic Pick and Place Tasks With Multimodal Cues Under Partial Object Occlusion (2021)](https://doi.org/10.3389/fnbot.2021.570507) evaluates visual/proprioceptive recovery.
- [FIRE-Grasp](https://ieeexplore.ieee.org/abstract/document/11576551) uses failure evidence to adjust regrasp plans and reports real-robot results.
- [LIBERO-RECOVER](https://arxiv.org/abs/2609.05178) and [RoboRecover](https://arxiv.org/abs/2609.28952) explicitly benchmark recovery; broad claims that recovery has not been studied are untenable.

Targeted search, not an exhaustive systematic review; no claim that pooling or the proposed study is first-ever.
