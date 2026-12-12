# OASIS Intelligence — selective knowledge adaptation research

Status: research proposal and Level 1 engineering pilot, not a novelty claim or accepted publication. Recorded 2026-12-13. Original experimental branch: oasis/secure-preview-realism, parent commit e396972cfdb2dedaa4577e9afa3f6e6a60f0c67f. No existing human or world functionality removed. Research branch: oasis/research-selective-adaptation.

## Research question

Under unannounced changes during an embodied task, can uncertainty-aware dependency-based selective updates of spatial beliefs, action preconditions, learned skills and plan segments reduce total recovery cost, while preserving task success and avoiding unsafe stale reuse, relative to matched full-replanning and incremental-planning baselines?

This is a falsifiable hypothesis, not a verified gap. Pure object tracking, detecting changes, reusing a plan, updating a map or adapting modular dynamics are not individually new. The proposed distinction is the joint decision about which knowledge to re-observe, retain, invalidate, recalibrate and repair, with evidence from both spatial and dynamics changes. If existing systems already solve this, or our comparison shows no benefit, revise or abandon the hypothesis.

## Initial literature map (not an exhaustive systematic review)

- DynamicTHOR (2026), dynamic scene dataset with human-driven object changes and navigation benchmarks: https://www.nature.com/articles/s41597-026-07201-7
- DynaMem (ICRA 2025), continually updates spatial-semantic point memory as objects move and supports open-world mobile manipulation: https://dynamem.github.io/ ; https://doi.org/10.1109/ICRA55743.2025.11127619
- AsgardBench (2026), visual observations and minimal action feedback for interactive plan adaptation: https://arxiv.org/abs/2603.15888
- ADAPT / DynAfford (ACL 2026), reasoning about changing affordances and implicit preconditions: https://aclanthology.org/2026.acl-long.1109/
- Inner Monologue, closed-loop language feedback and recovery in manipulation: https://inner-monologue.github.io/
- Kaelbling and Lozano-Perez (2013), integrated belief-space task and motion planning: https://doi.org/10.1177/0278364913484072
- Levihn et al. (2013), belief monitoring and selective hierarchical plan repair: https://dspace.mit.edu/entities/publication/a518b422-c74e-4f38-a495-9c713a9cd9eb
- Monitoring robot plans with semantic knowledge (2008), probabilistic execution monitoring: https://www.sciencedirect.com/science/article/pii/S0921889008001152
- D* Lite (2002), incremental search: https://publications.ri.cmu.edu/d-lite
- RRT^X (2015), dynamic graph repair for motion planning: https://doi.org/10.1177/0278364915594679
- LIBERO (NeurIPS 2023), declarative and procedural knowledge transfer in lifelong robot learning: https://papers.neurips.cc/paper_files/paper/2023/hash/8c3c666820ea055a77726d66fc7d447f-Abstract-Datasets_and_Benchmarks.html
- Variational Causal Dynamics (TMLR 2023), factorized latent dynamics and reusable mechanisms: https://mlanthology.org/tmlr/2023/lei2023tmlr-variational/
- Continual learning for robotics survey: https://www.sciencedirect.com/science/article/pii/S1566253519307377
- World models for robotic manipulation survey: https://doi.org/10.1002/smb2.70053

Next literature gate: search Semantic Scholar / OpenReview / Google Scholar / IEEE / ACM for 2010–2027 dependency-directed belief revision, plan repair, active sensing, dynamic semantic memory, online change-point detection, causal modular adaptation and related benchmark work. Follow backward/forward citations for closest methods, inspect full papers and public implementations, and maintain a table of observation interfaces, update scope, action and compute budgets, empirical evaluations and limitations. Do not claim novelty from search absence.

## Verified historical reference

GitHub Actions run https://github.com/saul888/project-oasis/actions/runs/48771642770 completed successfully: 80/80 recognized, 78/80 static completion, 78/80 moving completion, 78 actual changes and replans, two conservative path failures in each condition; 20 alternative-object trials completed; memory persistence and browser checks passed. The old agent has simulator revision feedback, known shape classes, idealized depth and a grip/load oracle. It uses full replanning. The historical benchmark also shares experience across trials in sequence. It is not a blinded test of autonomous change perception or a fair comparison to a fresh-memory agent.

## Experiment 007 — Level 1 pilot

Code: experiments/reality-engine/perceptual-adaptation.mjs.
Runner: scripts/oasis-perceptual-adaptation-check.mjs.
Original baseline reproduction: node scripts/oasis-adaptive-task-check.mjs.
New pilot: node scripts/oasis-perceptual-adaptation-check.mjs (optional OASIS_RESULTS_PATH for JSON rows).

The adapter keeps simulator revision tokens within the environment to satisfy the legacy API, using the current revision on every action so stale-revision rejection cannot signal changes. Agent methods expose only synthetic depth/RGB, joint encoders, held flag, the inherited idealized load/probe interface, and boolean action acceptance. No display(), report(), revision, change flag, hidden positions or reason strings are exposed through this port. Evaluator separately receives truth and validates placement. This is an API separation, not a malicious-code sandbox.

Compare monitor enabled vs no monitor on identical static and moving scenes, fresh memory for each arm. Monitor observes after each approach move and compares target location against the reference using the sum of two detector uncertainty bounds. This is a deterministic pixel-scale tolerance, not a probability, calibrated confidence interval or learned uncertainty model. If evidence indicates movement, rebuild approach/carry plans from the current observation, keeping the previously calibrated grip; no selective plan repair is implemented yet. Carry-phase perturbations are excluded. The original benchmark runs unchanged before the paired pilot in CI.

Fixed pilot seeds 81013, 92657, 118021, 152111; ten indices each, four paired conditions per generated scene. Log generation failures, all failures, actual changes, detections, false positives, completion, actions, sensor observations, probe counts, plan counts, wall-clock planning/perception/total times and raw event traces. No-monitor is an ablation, not a strong state-of-the-art baseline. Report completion over all requested scenes as well as generated scenes, change-conditioned success, and detection conditioned on actual disturbance; don't conflate unexecuted interventions with failures to detect. Seeds are public development seeds, not a hidden holdout. Interventions are still deterministic and occur after first approach movement, with a known inventory and no occlusion, measurement noise, moving obstacles or unfamiliar semantics. The arm is a discrete kinematic model and grip simulation is quasi-static. The agent cannot infer arbitrary objects, physics or tasks.

CI: .github/workflows/oasis-research-adaptation.yml. Only a standard Linux CPU runner; no paid GPU or external AI API. Verified run: https://github.com/saul888/project-oasis/actions/runs/49033435369 (tested commit a0f92104f2c7c9c82f0688bf724e792a7a283e8d). Original benchmark reproduced exactly. New paired experiment: 40 generated scenes; static 39/40 completed with or without monitoring; moving 0/40 without monitoring versus 39/40 with monitoring. In both moving conditions, 39 actual changes occurred and one initial visual target was unreachable. All 39 actual changes detected and recovered under monitoring; no false-positive detections in 40 static trials. Monitoring cost increased mean sensor observations from 1 to 6.75 in static scenes, with mean elapsed time increasing from 51.79 to 165.56 ms. Moving monitor used 5.9 observations, 11.425 actions and 0.975 replans on average (including initial failure). The 39/39 change-conditioned recovery is not evidence of general intelligence; conditions are ideal and interventions deterministic. Raw per-trial JSON is in the run artifact (30-day retention). Durable summary: results/experiment-007.json.

## Next gates

1. Verify pilot and reproduce raw results. Add random disturbance times/magnitudes/locations, no-op controls, sensor outages, noise/occlusion, repeated moves, moving goal and distractors; separate dev and frozen evaluation splits.
2. Explicit belief records (source, last seen, uncertainty, validity, dependencies) for target, geometry, goal, object affordance and grip/dynamics. Do not erase unrelated memories. Unknown or occluded is not the same as changed. Test confidence calibration and active re-observation.
3. Dependency graph maps beliefs and skills to plan preconditions/segments. Repair affected segments; independently revalidate retained suffixes. Compare full replan with identical sensing, fixed-cadence replan, failure-driven replan, incremental graph repair (D* Lite or RRT^X where appropriate), and an oracle upper-bound. Compare matched safety and task completion; report planning expansions/edge checks plus compute, observation/action cost and recovery latency.
4. Introduce unseen layouts/objects/tasks on an existing benchmark (evaluate AI2-THOR/AsgardBench for high-level planning, LIBERO or MuJoCo/ManiSkill for manipulation). No claim of cross-benchmark comparability until observation/action assumptions match. GPU-heavy training not required for the first CPU pilot.
5. Reuse existing programmable physics and continuous control for held-out dynamics regimes; no physics labels/change notifications at agent boundary. Compare fresh calibration, stale reuse, and modular transfer. Evaluate combined changes in environment and dynamics, not just toy examples.
6. Freeze test protocol before tuning. Include multi-seed paired confidence intervals, per-scene failures, resource accounting, ablations (no uncertainty, no dependency links, no active sensing, no reuse), and reproducible configs/commit IDs. Retain failures. Public repo may compromise anonymous review; check future venue policy before submitting and avoid claiming acceptance or funding.

## NeurIPS 2027 and travel (verify again when calls open)

NeurIPS official future meetings page currently lists Europe in 2027 without exact dates: https://neurips.cc/Conferences/FutureMeetings . 2026 full-paper deadline was May 6, not a 2027 deadline: https://neurips.cc/Conferences/2026/CallForPapers . Aim for an internal draft by April 2027, subject to actual call.
G-Research conference travel grant: https://www.gresearch.com/g-research-at-neurips/ advertises limited fully funded 2027 conference passes, flights, accommodation and daily allowance; interest registration, not confirmed 2027 eligibility/deadline. Separate early career monthly grant has regional eligibility restrictions: https://www.gresearch.com/nextgen/grants/ . Do not assume Rwanda-based student qualifies.
NeurIPS 2026 financial assistance only covered registration and accommodation, explicitly not flights: https://neurips.cc/Conferences/2026/FinancialAssistance . 2027 details unverified.
CMU-Africa Robotics Fund mentions student conference travel: https://africa.engineering.cmu.edu/about/giving.html ; ask faculty/adviser and research office about actual student eligibility, process, funding and preapproval. Do not assume entitlement or book travel without funding.
Deep Learning Indaba 2027 in Johannesburg July 11–16: https://deeplearningindaba.com/2027/ ; delegate applications not yet open on checked page. Alternative research feedback and networking opportunity, not guaranteed funding.
