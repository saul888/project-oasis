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
