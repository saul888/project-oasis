# Experiment 123 — proposed physical validation

Status: protocol only; no physical data collected. Number provisional pending reconciliation with existing experiment registry.

## Question
Does recovery-camera visibility change the relative final success of two first-attempt grasp strategies on physical hardware?

## Design
Use a guarded tabletop robot arm, a movable tray, graspable objects, an occluder and calibrated cameras. Reproduce the exact strategy definitions and camera conditions from the submitted manuscript before collecting confirmatory data. Compare both fixed strategies and the frozen recovery-aware rule. Randomize strategy and camera condition within matched scene blocks; reset scene geometry between runs. Use a separate pilot to assess feasibility and choose sample size based on paired variability and the minimum meaningful interaction. Freeze the protocol, rule, exclusions and sample size before confirmatory collection.

## Outcomes
Primary: task success within two attempts. Secondary: first-attempt success, recovery success conditional on failure, attempts, elapsed time and safety stops. Report strategy-by-camera interaction and paired scene-level confidence intervals; compare the frozen rule against both fixed strategies. Keep all assigned trials in the primary analysis; document missing outcomes and sensitivity analyses. No selective reruns.

## Evidence
Record scene ID, object, geometry, camera condition, assigned policy, first and final success, retry count, duration, stop reason, calibration ID, software revision and video reference. Preserve raw logs and analysis scripts. Report null or contradictory results as well as positive results.

## Safety and prerequisites
Obtain laboratory permission, trained supervision, hardware-specific risk assessment and emergency-stop checks. Use approved speed/force limits, a clear workspace and no human intervention inside the active robot envelope. No autonomous hardware execution until local approval. Hardware, manuscript details, pilot data and laboratory access are not yet verified.
