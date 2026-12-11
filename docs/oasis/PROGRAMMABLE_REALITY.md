# OASIS — Programmable Reality research direction

The city and rendering prototypes remain intact. The differentiating research question is whether a resident can learn a capability in one user-modified reality and transfer it to a different reality while detecting when the original assumptions no longer hold.

## Experiment 001

A finite discrete simulator with independent forked worlds, editable directional gravity and an anchored crawler transporting cargo. The learner observes positions and actions and selects consistent physics hypotheses. A bounded breadth-first planner uses the inferred model rather than replaying the demonstration. The demonstrated contact behavior is transferable only if the contact law remains shared; target gravity is re-identified through probes.

The agent has a hand-designed hypothesis space, privileged access to counterfactual probe snapshots, known geometry, and a specified goal. It does not learn arbitrary physical laws, general intelligence or unrestricted natural language. Branches are in memory and reset when the page reloads. Gravity affects the cargo, not the anchored crawler.

## Reproducibility

Run `node scripts/oasis-reality-engine-check.mjs`. The fixed-seed benchmark uses 40 generated held-out layouts across five gravity settings. A ground-truth planning oracle marks feasible tasks; report both feasible and total counts. Compare against replaying the original action sequence. Reject transfer when observations contradict the shared contact model. The baseline is intentionally simple and is not a state-of-the-art comparison.

Run `bash scripts/oasis-start-reality-engine.sh` after stopping the previous port-3000 server. Use a private forwarded port. The demonstration does not modify saved worlds or install a new renderer.

## Gates for further research

1. Validate experimental outcomes and preserve deterministic, replayable branch histories.
2. Improve experimental design: multiple seeds, held-out object properties and stronger planning / online-learning baselines. Separate capability adaptation from model identification.
3. Replace the discrete sandbox with a bounded 3D rigid-body test chamber. Use measurements to learn continuous dynamics, quantify uncertainty and reject unsafe transfers.
4. Integrate user-visible portals, captured environments and authoritative multiplayer branches, with durable versioned state and explicit consent for merging changes.
5. Compare against current counterfactual simulation, world models and embodied learning literature before asserting a novel contribution. No claim of unprecedented technology or AGI is warranted by this prototype.

No external AI API, cloud GPU, paid deployment or public release is required for this experiment.

## Experiment 002 — continuous 3D chamber

The second experiment uses a continuous translational state (3D position and velocity), 60 Hz integration, directional gravity, linear drag, bounded axis-wise force and a spherical body's collisions with a box boundary. An anchored actuator controller moves cargo to a target and must settle within position and velocity tolerances. There are no articulated limbs, general object manipulation, clutter collisions or learned visual perception.

The source calibration estimates effective axis accelerations from resettable interventions. A transferable capability stores *relative* axis response, not absolute mass: mass and actuator gain are not separately identifiable from acceleration alone. In a new world the learner measures gravity, drag and one axis response, predicts the other two axes from that capability, and tests its prediction against an independent mixed-force observation. Incompatible transfers must be rejected and fresh calibration attempted. The held-out residual is a deterministic consistency check, not a statistical confidence interval.

Run `node scripts/oasis-continuous-check.mjs` for 120 trials using four specified random seeds. Compare against full recalibration, stale closed-loop control and fixed action replay. Count all probes including failed attempts and the six source probes when amortizing transfer cost. Both adaptive and fresh calibration use the same controller. The resettable probes and known state measurements are privileges of this research sandbox, not demonstrated capabilities of a real robot. The task is a bounded point-to-point control problem; no claim of AGI or novel scientific result is justified.

Run `bash scripts/oasis-start-reality-chamber.sh` and open `/chamber.html` on the private forwarded port 3000. This is isolated from the photographic world; no database or existing dependency lockfile is changed. The browser uses Three.js for rendering only and the same simulator as the benchmark.

## Experiments 003–005 — manipulation and active perception

Experiment 003 uses a three-joint kinematic arm, discrete joint-space search and sampled swept-link collision checks. Grasp validation is a quasi-static load/capacity abstraction, not dynamic contact mechanics. On 80 deliberately obstacle-challenged tasks, adaptive and freshly calibrated planners both completed 80/80; transfer used 347 binary probes including source calibration versus 880 from scratch. Direct joint motion completed none because obstacles were deliberately placed on its paths.

Experiment 004 reconstructs positions from three calibrated, orthographic, color-coded synthetic RGB views. It uses known spherical objects and semantic color classes, not unrestricted recognition. It completed 73/80 tasks and declined seven incomplete or ambiguous observations.

Experiment 005 adds opposite-side cameras, choosing at most six views based on incomplete silhouettes and cross-view consistency. On the same 80 scenes it recovered all seven fixed-camera declines, with 80/80 validated completions, mean 3.0875 views. With a primary camera unavailable it completed 69/80, mean 4.0875 views. No accepted plan failed the hidden simulator's execution checks in these trials. The benchmark assumes one obstacle of a known appearance class and a fixed calibrated camera set. It does not establish safety in arbitrary scenes, real-world perception, active robotic camera motion, or scientific novelty. Missing both views of an axis, ambiguous extra cargo, and exhausted observation budgets are rejected.

Run `node scripts/oasis-active-perception-check.mjs` to reproduce the benchmark. The private research launcher `bash scripts/oasis-start-reality-chamber.sh` serves `/perception.html`, including the active viewpoint selection controls. Future work should test multi-object ambiguity, physically movable cameras, sensor noise, unlabelled appearances, novel tasks, and stronger active-view baselines on independent scenes.
