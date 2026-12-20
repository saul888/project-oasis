# Experiment 115 · Adapting a grasp when the target moves

This is an internal evaluation plan frozen after development on cubes (11500–11511). It is not an external preregistration. It implements the integration test requested in [validation gate 112](VALIDATION_GATE_112.md).

## Question and decision

Can an articulated arm place a target more reliably under lost vision by measuring how a planned actuator command affects it, retaining a camera frame for recovery, and revising its grasp after a miss? The primary comparison is **adaptive minus geometry_retry** at eight RGB-D frames. The latter has the same alternate endpoint search and can use all the same actions. Compare all seven policies at both four and eight frames. Report losses and costs even if the result is negative. Do not tune on these trials. A positive result only applies to this mixture of simulated scenes.

## Frozen test set

Use the committed generator with `--heldout --start 21500 --blocks 8`. Each block has one new seed per family, giving 96 independent scenes and 1,344 policy runs. Hold out **cylinders** and narrower trays with randomized half-widths of 82–104 mm. Development used cubes and 120 mm trays. The equal family frequencies are a deliberate stress test, not deployment prevalence. Reuse each scene at both caps with each policy. Do not pool the two budgets as independent observations.

| Family | Disturbance |
| --- | --- |
| visible | Nominal motor behavior, unobscured confirmation |
| covered | Nominal mapping, shutter closed after command |
| rewired | Opposite tray actuated, shutter closed |
| independent | Only the other tray moves, shutter closed |
| intermittent | Rewired, first probe window lost, then shutter closed after command |
| switched | Mapping changes between probing and execution under cover |
| late | External relocation after approach begins, before finger closure |
| small | Command below the 12 mm probing threshold |
| partial | Unseen gain of 0.38–0.62 on occupied tray, shutter closed |
| reverse | Negative gain on occupied tray, shutter closed |
| redirect | External transfer after the command, before confirmation |
| unchanged | No initial transfer and only the unoccupied tray moves |

Scenes randomize target dimensions, mass, friction, lateral offset and motion. Some include an earlier external transfer. Channel, commanded travel, camera calibration, support surface height, target color and drop zone are known. The policy receives no scene identity, actual lane, motor gain, object poses or simulator contacts. RGB-D shutter loss is a synthetic whole-frame mask. The large relocations are resets by the environment. Grasp, lift, transport and release use simulated joint motors and contact. Active probes affect physics and can leave residual drift. They do not reset the state.

## Policies and budgets

- **direct** uses initial and final vision. **periodic** spends available frames at fixed slots. Both reobserve after an empty grasp if possible.
- **geometry** predicts from visible lane and nominal channel mapping. **geometry_retry** can also try the other nominal endpoint if vision remains unavailable after a miss.
- **probe_once** estimates a signed displacement ratio from one 30 mm out-and-back test. **probe_retry** can repeat an inconclusive test if a frame remains for confirmation.
- **adaptive** also defers its final frame when a measured effect is available and just one frame remains. After an empty grasp it reobserves or tries the alternative endpoint under persistent loss of vision. This last maneuver is for isolated simulation only. A finger gap indicates obstruction, not object identity.

All controllers have two probe slots, two possible grasps, the same fixed approach clock and a hard 6,000-step bound at 240 Hz. Unused probe slots idle. All camera requests consume a frame, including masked readings. A missed grasp can shorten a run. Report elapsed simulation steps, frames, attempts and probes separately, including failures. For a transparent combined cost index sum the fractions of the four caps consumed (steps/6000 + frames/budget + probes/2 + attempts/2). This equal-weight index is a convention, not measured energy or wall time. Do not interpret shorter failed runs as speedups.

## Outcome and analysis

Success requires a commanded release and six consecutive stable samples, spaced 20 ticks apart after a 240-tick wait. At every sample require horizontal error below 45 mm, vertical error below 10 mm, speed below 0.01 m/s and angular speed below 0.10 rad/s. The evaluator alone reads true poses and velocities. Distinguish predicted post-command location from the first grasp estimate and from placement. A late intervention can occur after both estimates.

Report paired means, wins, losses, and two-sided 95% percentile intervals using 10,000 paired seed resamples within each family, with equal family weights and RNG seed 115. Report an exact two-sided sign test on discordant pairs for the primary contrast as a sensitivity check. Other contrasts are descriptive. A bootstrap can be degenerate for uniform outcomes. Do not generalize to different family frequencies, unseen mechanisms, hardware or research priority. Retain every trial, including invalid forecasts and unsuccessful placements.
