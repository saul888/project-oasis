# Embodied research gate (2026-12-14)

Status: working development prototype; **not a confirmed original scientific contribution or submission-ready manuscript**. Original main and secure-preview branches are not modified by this research work.

## Verified evidence before revision
030: 144 trials, fresh 23/24, fixed-high 22/24, periodic 23/24, residual 23/24, unified 22/24, no-memory 23/24. Unified did not beat residual. 031: 64 persistent subgoals, 14/16 for every policy; 2/4 whole sequences for each. 032: 24 trials, clearance 9/12 with 799 robot-obstacle contact steps, shadow 7/12 with zero observed obstacle-contact steps, three shadow no-route abstentions. The shadow approximation is not a safety guarantee; both controllers can fail. Previous drop metric misclassified some intentional lowering and is not suitable for cross-policy claims; corrected definition in 033. Full raw evidence for these runs is tracked in Git.

## Literature and originality blockers
- Grasping Force Control of Multi-Fingered Robotic Hands through Tactile Sensing for Object Stabilization (2020), https://pmc.ncbi.nlm.nih.gov/articles/PMC7070334/: online tactile force control already exists.
- Calibration-free per-finger force-feedback slip control (2026), https://pmc.ncbi.nlm.nih.gov/articles/PMC12926654/: threshold-based online tactile slip correction.
- Event-triggered robot self-assessment to aid in autonomy adjustment (Conlon, Ahmed, Szafir; published 4 Jan 2024), https://www.frontiersin.org/journals/robotics-and-ai/articles/10.3389/frobt.2023.1294533/full: monitors unexpected observations to trigger costly task-competency reassessment; directly overlaps selective validity refresh.
- Decoupling what, how, and when for observing decision-making context in autonomous robots (2026), https://www.frontiersin.org/journals/robotics-and-ai/articles/10.3389/frobt.2026.1847701/full: context-conditioned observers and discussion of validity duration. Requires detailed comparison.
- Diagnose, Recover, Certify (preprint 3 Aug 2026), https://zenodo.org/records/21774280: evidence-gated matched-pulse transport, hidden actuator changes, task-conditioned recovery and selective readiness. Primary abstract accessible; PDF download and arXiv full text failed in review. No verified public implementation located, no reproduction.
- Towards Cost Sensitive Decision Making (Li and Oliva, AISTATS 2025), https://proceedings.mlr.press/v258/li25h.html: active-acquisition POMDP and generative model captures feature dependencies. Published software link available; not reproduced. The robotics experiments use matched engineering baselines, not these published methods.
- See earlier novelty gate and Experiments 020–027 for mathematical prior work. Candidate bound is a specific information relaxation, not priority proven. Do not claim the vision, aging heuristic, feedback or general knowledge retention as a first.

## Confirmatory gate — external review needed
1. Ask independent faculty reviewer to critique the candidate theorem and closest work. No email has been sent or agreement obtained. Do not invent authors or affiliations.
2. Predefine actual hypotheses: task-scoped evidence reduces cost at matched reliability, with prespecified budgets and reliability margin. Freeze code, seeds, task distribution, metric definitions and analysis with reviewer. Do not call public development seeds blind.
3. Compare against optimized residual and always-validate controllers and reproduce relevant published code under matched resources. If unable, explain why and narrow claims. Measure sensor, action, training, reset, computation, task completion, collision and abstention cost.
4. Use independent held-out task sequences and paired seed-level analysis with sample size chosen for target precision. Existing few-cluster bootstrap is descriptive only.
5. Do not submit as a NeurIPS world-first result unless mathematical originality and meaningful empirical advantage are established. No acceptance/funding guarantee. If strongest baselines match or outperform OASIS, revise hypothesis rather than selectively reporting wins.

## Remaining technical boundaries
Restricted colors, similar-size shapes, place/lift grammar, hand-designed risk/expiry, simulated ideal contact observations. No unrestricted language, learned causal dependencies, arbitrary physical law discovery or shared trained general model across all simulators. The current PyBullet controller is an adapter in the repo, not an integrated browser avatar. Continuous collision guarantees and physical hardware validation are absent. Keep negative results.
