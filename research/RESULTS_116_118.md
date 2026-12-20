# When does a second view help a robot finish a grasp?

**OASIS technical report · 20 December 2026**

## Finding

Two different faults looked like failures to adapt. In one, the open hand touched a cylinder again while pulling away. In the other, the target changed position after the last usable camera reading. Synchronizing the fingers resolved the first problem in a 96-scene simulation. An independently visible second camera resolved the second in 48 paired stress scenes. With this camera, a geometry controller without active probing matched the adaptive controller. The evidence supports a benefit from access to fresh observations in those scenes. It does not establish a unique advantage for learned causal prediction.

## Experimental design

A simulated Panda arm receives a public motor command, calibrated RGB-D observations and measured finger openings. The controller estimates how the target moves under a short reversible motor command, predicts a new grasp location, and revises that location using available observations. A small finger gap after lifting triggers recovery. At four frames, an adaptive controller can save a camera request for that event. The same placement goal is retained.

The evaluator alone sees the true object pose and velocity. Placement requires release followed by six stable samples. Each sample must remain within 45 mm horizontally, 10 mm vertically, 0.01 m/s linearly and 0.10 rad/s angularly. Failed requests count toward the observation budget. The camera model uses a fixed color rule and simulated shutter loss. The arm grasps by contact. Large externally imposed transfers use a simulation reset.

[Experiment 115](RESULTS_115.md) established the integrated comparison. [Experiment 116](PROTOCOL_116.md) fixed the test design before using a new scene set. Experiments 117 and 118 are exploratory stress tests. They use different seeds from one another. Within each experiment, conditions are paired by scene. The records include all failures.

## 116 · The hand can disturb an object after release

On 96 new seeds, with the same eight-frame adaptive policy, the original hand completed 69 placements. In all 96 cases the object met the speed thresholds just before withdrawal. During withdrawal, the simulator measured positive arm-to-object normal force on 28 trials. All 27 failures occurred within those 28 trials.

| Gripper | Withdrawal | Placements | Scenes with contact during withdrawal |
| --- | --- | ---: | ---: |
| Original | Original | 69/96 | 28 |
| Original | Smooth | 96/96 | 14 |
| Synchronized | Original | 96/96 | 0 |
| Synchronized | Smooth | 96/96 | 0 |

Synchronizing the two finger joints alone improved the paired outcome by 28.13 percentage points. The 95% stratified bootstrap interval was 19.79 to 37.50 points. There were 27 wins and no losses, with a two-sided exact sign test p of 1.49 × 10⁻⁸. Smooth withdrawal alone also worked despite residual contact. The intervention changes the simulated gripper, so the gain cannot be attributed to reasoning alone.

### Seven policies on the same synchronized arm

| Policy | Four frames | Eight frames |
| --- | ---: | ---: |
| Direct | 51/96 | 51/96 |
| Periodic | 56/96 | 63/96 |
| Geometry | 52/96 | 52/96 |
| Geometry with retry | 82/96 | 82/96 |
| One probe | 72/96 | 80/96 |
| Probe with retry | 72/96 | 88/96 |
| Adaptive | 96/96 | 96/96 |

The two caps reuse the same scenes. At eight frames the adaptive controller made 16 forecasts with over 12 mm error and recovered before the final outcome. It used 4.17 camera requests, one probe cycle and 1.17 grasps per run, compared with 3.51 requests, zero probes and 1.51 grasps for geometry with retry. It used 282 fewer steps on average, but the combined resource index increased by 0.363 [0.331, 0.395]. All eight extra wins over probe with retry came from the mapping-switch family. All 14 extra wins over geometry with retry came from the partial and reversed motion families. On the other ten families geometry with retry also completed every scene.

[Results](results/116_summary.json) · [Trial records](results/116.jsonl.xz) · [Independent runner checks](https://github.com/saul888/project-oasis/actions/runs/50657969918)

## 117 · Combining disruptions breaks the perfect score

At eight frames, a late target transfer was recoverable in all 24 scenes when visible. Closing the shutter through recovery dropped the adaptive result to 0/24. In a separate set of 24 reversed-motion scenes the controller completed 24/24 with one missing probe window and 0/24 when both probe windows were lost and the final view was blocked. The geometry and probe-retry controllers also scored zero on both hard conditions. There were 288 executions across 48 scenes.

[Results](results/117_summary.json) · [Trial records](results/117.jsonl.xz)

## 118 · A fresh observation can replace another guess

On a further 48 scenes, the arm used the recovery frame from a second calibrated viewpoint only after an absent confirmation and an empty grasp. It did not request extra frames. The shared-loss control used the same camera switch but masked the second view too. The audit checks that primary-only and shared-loss histories agree and that frame counts match across all three conditions.

| Controller | Primary only | Independent view | Both blocked |
| --- | ---: | ---: | ---: |
| Direct | 8/48 | 46/48 | 8/48 |
| Geometry with retry | 0/48 | 48/48 | 0/48 |
| Adaptive | 0/48 | 48/48 | 0/48 |

The direct tracker sometimes succeeded with a stale target estimate. It needed no switch on eight late-transfer trials. The geometry controller used **192 frames and zero probes** to achieve the same 48 placements that cost the adaptive controller **264 frames and 72 probes**. Both averaged 4,848 simulation steps with an independent view. The experiment does not price the extra camera, calibration, physical movement between views or hardware faults.

[Results](results/118_summary.json) · [Trial records](results/118.jsonl.xz) · [Verification](https://github.com/saul888/project-oasis/actions/runs/50658392893)

## Interpretation and research context

The strongest practical rule from these experiments is to check whether a fresh observation is available before spending more actions on a learned motion estimate. A missed grasp under shared camera loss remains unresolved. The separate guarded demo stops at that point. The archived research policies retain their original bounded alternate-grasp behavior so that the baseline comparisons remain reproducible.

Related work already uses interventions and action effects in robotics. [SCALE](https://proceedings.mlr.press/v229/lee23b.html) discovers context variables for manipulation skills in simulation. [ActivePusher](https://elpislab.org/projects/activepusher/) uses targeted interactions to learn dynamics for pushing. [CausGround](https://arxiv.org/abs/2610.29702) describes reusable action preconditions and effects for embodied planning. This limited comparison is insufficient to claim novelty. The OASIS estimator here is a local displacement ratio with hand-set thresholds. No foundation model is trained.

The next scientific test would randomize the availability and cost of another view independently of motion, include visually similar distractors, and compare a policy that chooses between probing and switching views against the cheaper geometry baseline. A realistic deployment claim would also require hardware tests, real occlusions and calibrated uncertainty. There is no evidence here for reliable physical operation, general intelligence, publication acceptance or funding.
