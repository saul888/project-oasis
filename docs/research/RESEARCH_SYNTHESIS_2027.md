# Project OASIS: research synthesis and evidence boundaries

Prepared for Denzel Mboya, 22 December 2026. Internal working research note, not a submitted manuscript, not an authorship declaration, and not an externally preregistered protocol.

## Decision

Retain the matched recovery-visibility ranking reversal from experiments 119–122 as the strongest established simulator result. Treat experiments 124–135 as an exploratory extension with positive and negative findings. Do not claim superiority of the three-action adaptive algorithm: the two planned primary comparisons do not support it. Do not rerun or retune until a fresh, falsifiable hypothesis and independent evaluation design are fixed. Preserve the original manuscript and review status; check venue overlap and disclosure requirements before any new submission.

## Evidence and reproducibility

- Original source snapshot: [125ab7453af5b7ef9926b1d8e8ae4963e4bcc701](https://github.com/saul888/project-oasis/tree/125ab7453af5b7ef9926b1d8e8ae4963e4bcc701/research).
- [Original study documentation and results](https://github.com/saul888/project-oasis/blob/125ab7453af5b7ef9926b1d8e8ae4963e4bcc701/research/RECOVERY_COVERAGE.md); [original related-work review](https://github.com/saul888/project-oasis/blob/125ab7453af5b7ef9926b1d8e8ae4963e4bcc701/research/RECOVERY_RELATED_WORK.md).
- Extensions evidence commits [b492642](https://github.com/saul888/project-oasis/commit/b492642), [0bd80bf](https://github.com/saul888/project-oasis/commit/0bd80bf), [1723363](https://github.com/saul888/project-oasis/commit/1723363), [a2edd5b](https://github.com/saul888/project-oasis/commit/a2edd5b).
- [Frozen final-batch pipeline](https://github.com/saul888/project-oasis/blob/a4bc6b64fc7cfc308c9e379bb5b22c0eaf1e4595/docs/research/batch_131_135.py), [protocol](https://github.com/saul888/project-oasis/blob/a2edd5b/research/extensions/2026-12-22/oasis-final-batch-VDQ3GG/PROTOCOL.json), [results](https://github.com/saul888/project-oasis/blob/a2edd5b/research/extensions/2026-12-22/oasis-final-batch-VDQ3GG/FINAL_BATCH_RESULTS.json).
- The recorded cumulative count is 19,040 physics executions (6,144 original + 96 pilot + 2,304 advanced + 768 selective + 768 fallback + 1,536 reversible + 2,304 movement learning + 1,536 outcome learning + 3,584 batch). Replays are not additional physics executions; this is not a count of independent scenes or physical robot trials. Original simulator files are preserved at the original commit and were restored locally in Codespaces; extension commits alone are not a standalone simulator checkout.

## Strongest controlled finding

The measurement-read and measurement-withheld policies execute matched diagnostic motions. The recovery view changes only after the first grasp. This intervention isolates a controller-by-recovery-visibility interaction, not a universal negative value of information.

| Study | First-attempt difference (pp) | Final read-minus-withheld, left (pp) | Final, right (pp) |
|---|---:|---:|---:|
|119|25.0|-12.5|37.5|
|120|26.6|-10.2|38.3|
|121|20.3|-10.9|34.4|

Study 120 paired percentile intervals: first [22.7,31.3]; left [-14.1,-5.5]; right [35.2,41.4]. Study 121 final intervals: left [-19.5,-3.9], right [26.6,42.2]. Each study has 128 scenes. The original documentation explains that the fixed sign schedule of 119 makes its intervals degenerate.

Let F denote probability of stable first placement, R the disjoint additional stable placement probability on the second attempt under open recovery, and q the probability of an exogenous independent recovery shutter opening. Then S(q)=F+qR. For A relative to B, a first-attempt advantage dF>0 reverses if dR<0 and q>dF/(-dR), provided that crossing is feasible. This follows directly from total probability, not a novel theorem. The assumptions matter: shutter failure must not change the first outcome or rescue opportunity except through blocking the recovery frame.

Study 122 evaluates an idealized rule with threshold 4/7, fixed from a=0.70 before the fresh test scenes. For uniform q the modeled expected success is 79.87% versus 77.21% always read and 73.63% hidden-first; paired differences +2.66 [1.46,3.83] and +6.24 [3.94,8.56] pp. These are model-based expectations with simulated physical traces, not measured camera outages. A policy that can ignore extra information need not suffer from obtaining it.

## Extension evidence

The new work explored calibration, online learning, selective alarms, reversible latent-state filtering, active sensing, regression and outcome-based action selection. It has not established a generally superior learned algorithm.

Experiment 129 learned regression toward the center of two possible endpoints. Experiment 130 audits the single-orientation subset: all targets moved beyond 25 mm in either direction; all learned predictions stayed within 25 mm of center; first stable placement was 1.5625% in each of the three conditions. This is evidence of a multimodal regression failure in this simulator, not a new general ML phenomenon.

Final batch: 64 fresh scene seeds grouped into eight blocks, seven matched physics conditions, 3,584 executions. Fourteen replay scenarios include a duplicate intermediate control. The primary endpoint averages deterioration, recovery and repeated changes, rather than all fourteen scenarios.

| Policy | Primary success (%) | Probe rate (%) | Utility (%) |
|---|---:|---:|---:|
| Original | 67.5618 | 57.5134 | 66.9867 |
| Always hidden | 71.8262 | 0 | 71.8262 |
| Adaptive two | 70.4265 | 17.8528 | 70.2479 |
| Adaptive three | 70.2067 | 23.8261 | 69.9685 |
| Side-pooled adaptive | 72.0398 | 20.1904 | 71.8379 |
| Privileged nearest model | 75.0163 | 53.3 | 74.4833 |

Adaptive three minus adaptive two: -0.2198 pp, paired 95% interval [-1.5191,1.6949]. Adaptive three minus always hidden: -1.6195 pp [-3.7326,1.0851]. All reported success contrast intervals include zero. The utility subtracts a hypothetical .01 per probe, not a measured physical cost. The privileged comparator knows the condition but is not an exact optimal oracle.

Side-pooled adaptive was 74.5361% vs hidden-first 71.3867% in the unseen-extremes replay. This is a post hoc candidate observation, not a validated advantage: the primary comparisons were different and no fresh confirmatory interval is provided. The two conditions are previously untrained parameter values of the same scene family, not arbitrary unseen environments. Side pooling retains side-dependent execution through the hidden action mapping. Noise-only and noise-plus-camera results are identical on these traces; this does not establish camera invariance.

## Targeted literature update, 22 December 2026

Search of public scholarly records using combinations of grasp planning, first-attempt failure, recovery, occlusion, sequential replanning, active sensing and ranking reversal. This extends, not replaces, the prior OASIS literature review. Some evidence is from abstracts or preprints; no systematic review or exhaustive priority search is claimed.

1. [Sequential trajectory re-planning with tactile information gain for dexterous grasping under object-pose uncertainty (2013)](https://research.birmingham.ac.uk/en/publications/sequential-trajectory-re-planning-with-tactile-information-gain-f/). Successive attempts update pose beliefs from touch and trade off grasping and information. Rules out novelty of information-directed replanning.
2. [Learning To Grasp Under Uncertainty Using POMDPs (ICRA 2019)](https://doi.org/10.1109/ICRA.2019.8793818). POMDP planning and imitation learning already enable adaptive grasping and recovery under uncertainty.
3. [Failure Handling of Robotic Pick and Place Tasks With Multimodal Cues Under Partial Object Occlusion (2021)](https://doi.org/10.3389/fnbot.2021.570507). Existing physically evaluated visual/proprioceptive recovery under partial occlusion.
4. [FIRE-Grasp: Failure-Informed Regrasping With Multimodal Evidence (RA-L, August 2026)](https://ieeexplore.ieee.org/abstract/document/11576551). Failure diagnosis and planner corrections tested on real robots.
5. [LIBERO-RECOVER (2026 preprint)](https://arxiv.org/abs/2609.05178). Explicit recovery benchmarking from execution failures, including differences between ordinary success and recovery performance. Do not claim the general insight as novel.
6. [RoboRecover (2026 preprint)](https://arxiv.org/abs/2609.28952). Recovery from execution-induced deviations on LIBERO and RoboTwin is evaluated as a distinct capability.

A narrower candidate contribution is a paired, controlled manipulation of post-miss visibility while the pre-miss intervention and observations are matched, combined with an explicit recovery-availability decision rule. This exact combination has not been identified in the reviewed sources, but priority is not established. Do not claim first-ever recovery-aware planning or the first recovery benchmark.

## Next validation gate (proposal; not yet executed)

Do not choose further tests by maximizing observed advantages on the final batch. For an independent follow-up, freeze side-pooled and side-specific models, the hidden-first baseline and the original fixed rule. Fix an unseen-parameter protocol including both alternating directions and a stationary negative control; use independent scene seeds, and choose sample size from a pre-specified smallest meaningful effect and between-block variability. Primary comparison: side-pooled vs hidden-first final stable success with a paired scene-block interval; report probe and attempt costs, calibration, regret, and all outcomes. No claimed benefit if the interval includes zero; a stronger criterion is a lower bound exceeding a prespecified practical margin. Do not pool prior exploratory seeds into confirmatory evidence.

For a physical study, independently calibrate visibility and reliability; use matched pulse/read-withheld controls and counterbalanced views on a safe supervised bench. Freeze protocol before collecting test data. Report all failures including missing detections and unstable releases. Compare against hidden-first and a belief-based planner under the same sensing and attempt budget. Physical access, lab approval where needed, and qualified supervision remain prerequisites. No physical data are available.

## Manuscript direction

Possible new working title: *Recovery Visibility and the Limits of Adaptive Grasp Selection: A Controlled Simulation Study*. A new submission must be sufficiently distinct from any existing manuscript under review and conform to its venue's prior-publication, simultaneous-review and AI-use policies. This working note is not a submission and should not be presented as solely human-written text. Verify author contribution, affiliation and manuscript requirements. The paper should separate original controlled results from exploratory extensions, include the negative primary comparisons, avoid claims of general-purpose intelligence, and publish reproducible code and trace manifests if permitted.

A credible abstract should foreground the controlled mechanism, not the cumulative execution count. The original study has already documented the main result; reuse only with appropriate citation, disclosure and permission as required. A genuinely distinct follow-up contribution would require fresh evidence, preferably independent physical or cross-simulator validation.
