# What happens when the target moves under cover?

In the eight-frame test, the adaptive arm made **69 stable placements in 96 scenes**, compared with **60** for a controller that used tray geometry and could retry at the other endpoint. The adaptive arm took fewer grasp attempts but spent more on sensing and intervention. More camera access did not fix the hand disturbing cylinders after release.

[Plan and outcome definition](PROTOCOL_115.md) · [Frozen code](https://github.com/saul888/project-oasis/commit/834b12be5ee707257e2b123aa2c9f78a65a0cc93) · [Results](results/115_summary.json) · [All trials](results/115.jsonl.xz) · [CI replication](https://github.com/saul888/project-oasis/actions/runs/50657272165)

## End-to-end outcomes

The 1,344 executions cover 96 scene seeds, seven policies and two separate camera budgets. Each table entry counts verified stable placements out of 96. All policies could use the same two intervention slots, two grasp attempts and 6,000 simulation steps.

| Controller | 4 frames | 8 frames |
| --- | ---: | ---: |
| Direct visual tracking | 39 | 39 |
| Periodic monitoring | 38 | 43 |
| Geometry prediction | 38 | 38 |
| Geometry with alternate endpoint | 60 | 60 |
| One probe | 52 | 58 |
| Probe with observation retry | 52 | 63 |
| Adaptive | **65** | **69** |

The primary eight-frame contrast produced 12 wins, three losses and 81 ties. The paired increase was 9.38 percentage points, with a 95% stratified bootstrap interval of 2.08 to 16.67 points. The two-sided sign test gives p = 0.0352. At four frames there were ten wins and five losses. The interval for the 5.21-point increase ranged from −2.08 to 12.50, so the direction remains uncertain at this cap.

| Eight-frame resource mean | Adaptive | Geometry with retry | Paired change and 95% interval |
| --- | ---: | ---: | --- |
| Camera requests | 4.17 | 3.52 | +0.65 [0.60, 0.69] |
| Probe cycles | 1.00 | 0 | +1.00 [1.00, 1.00] |
| Grasps | 1.17 | 1.52 | −0.35 [−0.40, −0.31] |
| Simulation steps | 3,898 | 4,201.75 | −303.75 [−347.50, −260.00] |
| Combined index | 2.254 | 1.901 | +0.353 [0.322, 0.385] |

The equal-weight index penalizes probes. Its weights are a modeling choice. Neither this index nor elapsed simulator time establishes real-world efficiency.

## Inspecting failures

The eight-frame controller made 16 forecasts more than 12 mm from the actual post-command target. Eight came from a mapping switch after the probe and eight from an externally relocated target. A new observation or a different endpoint recovered some misses. The arm achieved 6/8 stable placements after a late move and 4/8 on reversed motion. All 27 end-to-end failures exceeded both speed thresholds. Three also exceeded the horizontal tolerance. [Experiment 116](PROTOCOL_116.md) investigates hand withdrawal using fresh seeds.

Seed 21506 illustrates successful recovery. The first grasp missed after the target changed trays again. The measured finger opening was under 0.001 mm. The controller took a fifth frame, moved to the new location and lifted the target on its second attempt. Maximum horizontal error during the six scoring samples was 9.22 mm or less.

The replay audit recomputes decisions from sensor records and checks budget, pairing and stability summaries. The archive contains per-trial readings and scoring maxima, not raw image sequences. GitHub separately reran the first 168 physics trials and matched all compared outcomes and resource counts. The study uses a recognizable red cylinder, supplied actuator instructions, a calibrated camera and synthetic frame loss.

## Earlier evidence checked

The [support replay](results/110-114_support_replay.json) uses the original seed ranges. Runs 110 and 111 now count missing evidence as unknown. All 360 and 480 replay rows respectively were still correct. Geometry-first used one intervention on connected targets and three on independent targets in 111. Run 113 yielded **165 correct and 75 unknown** out of 240, with zero wrong classifications.

In 114 the two approaches used the same 160 seed-condition combinations. The single pass classified 85 correctly and left 75 unknown. Retrying classified 147 correctly and left 13 unknown. Neither made a wrong classification. Pairing shows **63 newly resolved cases and one regression**, a net gain of 62. Mean probes increased from 3.00 to 4.375. These are support classifications, not successful robot tasks. [Original run](https://github.com/saul888/project-oasis/actions/runs/50652914724)

The release timeout in 088 retains the grip constraint until teardown, matching 112. GitHub reran [088](https://github.com/saul888/project-oasis/actions/runs/50656900225), [110](https://github.com/saul888/project-oasis/actions/runs/50656900230) and [111](https://github.com/saul888/project-oasis/actions/runs/50656900260) successfully.
