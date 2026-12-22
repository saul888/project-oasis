# Experiment 124 — proposed generalization protocol

Status: proposed, not executed. Number provisional.

Question: Does the frozen recovery-aware rule retain an advantage on unseen object geometries and environment layouts?

Separate development and held-out test sets by object family and layout family, not individual executions. Freeze the policy, thresholds, simulator version, seeds and test manifest before evaluating held-out scenes. Include both fixed strategies and the frozen rule under identical matched conditions. Report final success within two attempts, first success, recovery success, attempts and elapsed time. Report paired scene contrasts, uncertainty intervals and per-family results, including failures. Do not tune on held-out outcomes; subsequent tuning requires a new untouched test set.

Use a pilot outside the held-out set to determine sample size and feasibility. Record simulator assumptions, camera calibration, object properties, occlusion and perturbations. Physical generalization is a separate claim requiring hardware evidence.

Prerequisites: reconcile experiment registry, retrieve exact prior strategy definitions and executable simulator, verify integrated analysis, and freeze the test manifest. No new results claimed.
