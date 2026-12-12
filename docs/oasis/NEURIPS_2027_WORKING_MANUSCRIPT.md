# From Changing Environments to Changing Worlds: Selective Knowledge Adaptation in Embodied AI

**Internal working manuscript — December 2026. Not submitted, not peer reviewed.**
Author list and affiliations to be determined with research supervision; no claim of NeurIPS acceptance or originality.

## Abstract (preliminary)
Embodied agents acting in dynamic environments face a trade-off between maintaining valid knowledge and repeatedly reconstructing beliefs, plans and physical models. We study a conservative selective-reuse architecture that invalidates explicit belief dependencies after observations disagree, revalidates previously computed trajectories, and retains physical-model parameters only when diagnostic observations support them. In a controlled synthetic manipulation pilot (432 paired-condition executions), selective repair and matched full replanning each completed 108 of 108 trials, while selective repair reduced path searches from 406 to 313. On a distinct public development split with A* search, fixed and risk-based monitoring reduced observations with equal observed completion counts, but the risk heuristic did not improve over fixed cadence. In a separate continuous control chamber, selective dynamics recalibration completed 168 of 168 trials, as did full recalibration, with 1,128 versus 1,344 agent probes. An independent MiniGrid adapter completed 32 of 32 episodes per policy and reduced planning calls, at the cost of more actions in dynamic navigation. A D* Lite-style comparison was more expensive on our small graph. These are exploratory results with restricted sensors, actions and model classes. We do not establish arbitrary-task generalization, noninferiority, or a new scientific method. A joint decision policy and independent confirmation remain necessary.

## 1 Introduction
A change in an object's pose should not force the agent to forget its goal or an unaffected grasp capability. A changed contact law may require recalibration even when the geometry is unchanged. The practical question is which evidence and computations are necessary for recovery under resource constraints.

## 2 Related work and novelty gate
- Levihn et al., Foresight and reconsideration in hierarchical planning and execution (2013): already monitors beliefs and selectively replans, including real robot evaluation. https://dspace.mit.edu/entities/publication/a518b422-c74e-4f38-a495-9c713a9cd9eb
- Kaelbling and Lozano-Perez, Integrated task and motion planning in belief space (2013): uncertainty-aware joint perception/planning. https://doi.org/10.1177/0278364913484072
- DynaMem (ICRA 2025): dynamic spatial-semantic memory and open-world object localization. https://doi.org/10.1109/ICRA55743.2025.11127619
- Koenig and Likhachev, D* Lite (2002): established incremental heuristic search. https://publications.ri.cmu.edu/d-lite
- Variational Causal Dynamics (TMLR 2023): modular world models and invariance across environments. https://mlanthology.org/tmlr/2023/lei2023tmlr-variational/
- Angelopoulos and Bates, A Gentle Introduction to Conformal Prediction (2021): distribution-free marginal calibration under assumptions. https://arxiv.org/abs/2107.07511
- AsgardBench (2026): visually grounded interactive household planning. https://microsoft.github.io/AsgardBench/
- MiniGrid official environments: https://minigrid.farama.org/
The overlap is substantial. Neither belief revision, trajectory reuse, selective sensing nor modular dynamics adaptation alone is new. A possible contribution is a unified resource-aware policy deciding what to observe, retain, revalidate and recalibrate under combined spatial and physical changes. Current heuristics do not yet establish that contribution. A full-paper and code comparison against the closest work is required; abandon or revise the novelty hypothesis if it is already solved.

## 3 Method (current implementation)
The agent port contains permitted observations and action acceptance; simulator truth is restricted to the evaluator. A DAG stores roots (target, goal, geometry, payload radius, grip) and derived pose/plan records. Missing evidence is distinct from disagreement. Affected records are stale until prerequisites are valid and explicit checks pass. Spatial observations use known object silhouettes in an idealized camera. A split stationary displacement score estimates a no-change threshold; the conservative detector floor dominates at the measured noise level. The risk-aware sensing rule checks near a known obstacle, at fixed intervals and before grasp. In the continuous chamber, residuals trigger diagnostic probes; a second diagnostic checks compatibility before retaining drag and actuator gains. The combined manipulation extension separately validates grip and replans carry trajectories, with a support/interlock abstraction. These are currently modular hand-designed procedures, not a learned joint policy.

## 4 Evaluation
Use the exact public seeds in committed scripts, report generated and requested counts, actual delivered interventions, failures, collision/interlock checks and all agent-side work. Compare matched full replanning, always replanning, open-loop, A*, incremental search, fixed sensing, and fresh dynamics calibration. MiniGrid uses a separate Python adapter and encoded local observations, not the same agent. Results are descriptive; cluster bootstrap intervals group repeated conditions by scene, with small sample caveats. Do not pool unlike tasks or time measurements from different runners.

## 5 Exploratory results (verified CI)
- 009: selective/full 108/108 each; 313/406 path searches; 276/406 IK calls; 93 reused paths. Always 104/108; open-loop 58/108.
- 010: all five policies 42/48; full A* 301 observations, selective A* 301, fixed3 153, risk 154. Calibration covers 58/60 stationary pairs; threshold 0.0027370452880859375, below original conservative detector floor.
- 011: full/selective 168/168, stale 48/168; full/selective 1,344/1,128 probes; zero boundary contacts in both adaptive arms.
- 012: 32/32 each; full/selective 773/409 planning calls, 805/848 actions. Separate adapter, not raw-image transfer.
- 013: 100 incremental-vs-A* path equivalence checks; all four policies 25/30. Full A* 2,972 edge checks, full incremental 31,612, selective A* 2,292, selective incremental 21,408. Incremental map refresh overhead is important on this graph.
- 014: full, selective and spatial-only each 70/72; full/selective/spatial-only used 1,893/1,725/1,897 probes, respectively. All policies failed twice because a carry target was unreachable. Selective used 191 path searches vs 202 for full. Actual carry events: 60 per arm; zero grip interlocks.
Exact logs: docs/oasis/results/experiments-009-013.json and experiment-014.json (run/job IDs and original JSON). Paired descriptive bootstrap results for 009–013: docs/oasis/results/paired-statistics.json. These are exploratory scene-cluster intervals, not a confirmation of noninferiority. No independent test or significance claim.

## 6 Limitations and next scientific gate
Known shape families, finite instructions, idealized masks and grip probes, no photorealistic perception, no contact-rich mechanics, small public development seeds, no hidden holdout, no learned policy or validated arbitrary tasks. MiniGrid success does not demonstrate cross-embodiment transfer. We have not shown a benefit of risk sensing over fixed cadence, and the incremental implementation is not optimized. No calibrated posterior uncertainty, unified optimizer, external 3D manipulation validation or real robot result. Before submission: full literature comparison; freeze a primary cost metric and reliability margin; independently generate unseen test seeds; implement and compare the unified decision policy with matched observation/action budgets and strong tuned alternatives; report negative results and all exclusions; seek faculty review and verify venue rules.

## 7 Reproducibility and responsible claims
All experiments run on CPU-only open-source code with no paid model APIs. Use commit IDs, CI logs and raw artifacts. Preserve existing OASIS Human and Worlds; do not interpret simulator interlocks as real-world safety. Do not claim AGI, novelty, or guaranteed funding.
