# Experiment 061 — embodied task-certificate integration and simulated routing

## Status: executed and audited, local simulation pilot
A separate JSON-lines adapter wraps the 060 task session and retains the existing 050 bridge, world, baseline policies and controller unchanged. The opt-in Python harness reuses RoutingWorld, camera observations and the simulated Panda pick/place controller, adding task-hybrid to repeat-all, one-read, greedy and exact modes. Ground truth is used for trial generation and evaluation, not sent to the task bridge. The task bridge receives the declared initial bits, history, budgets, weights, threshold and observation costs. Fault responses contain no answer; the new mode does not invoke the robot controller on a fault. The runner now reports decision/actuation wall time separately and treats startup/shutdown failures as faults. Three injected startup/shutdown/normal mock checks passed locally. Existing policies are not labeled certified. No mode or file was removed.

## Executed software checks
- Original preflight: 24 synthetic four-bit trajectories, seeds 61001–61024, 94 read requests, 404 assertions. The checked-in script was executed locally on Node v24.24.0; its counts reproduced exactly. [Original evidence](results/experiment-061-protocol-preflight.json).
- New independent Python exhaustive endpoint oracle and real Node JSON-lines subprocess: 60 new synthetic cases, seeds 61100–61159, n=3–6, E and B in 0–2, signed integer weights, 219 exact range checks, 159 diagnostic reads, 129 fault checks, 60/60 correct terminal certificates. The oracle maintains per-state/per-error minimum accumulated excess across all binary endpoints and independently checks every response range and terminal decision. [CLI raw evidence and source blob IDs](results/experiment-061-cli-regression.json).

## Frozen physical pilot, executed
Ran all 60 simulated robot trials on Python 3.12.16, Node v24.24.0, PyBullet 3.2.7 and NumPy 1.26.4. Four originally specified fresh seeds (61051–61054), three existing families (quiet, excess, corrupt), and five policies, one matched trial per seed/family/policy. No seed was dropped or replaced. All 60 measured trials satisfied the declared E=B=1 joint budget; all 60 actuated; no policy faults on this in-model subset. The camera-based four-bit markers are engineered simulator indicators, not unstructured real-world object detection.

| Policy | True-task placements | Diagnostic frames | Weighted diagnostic cost | Decision wall time, total ms |
|---|---:|---:|---:|---:|
| repeat-all | 12/12 | 144 | 261 | 5064 |
| one-read | 10/12 | 48 | 87 | 1758 |
| greedy | 12/12 | 73 | 96 | 3726 |
| exact | 12/12 | 45 | 88 | 4164 |
| task-hybrid | 12/12 | 53 | 74 | 3055 |

Historical camera frames were 60 per mode and are separate from diagnostic frames. Weighted observation cost sums predefined per-station costs, not actual money or measured energy. Task-hybrid yielded 71.65% lower weighted diagnostic cost than repeat-all, 22.92% lower than greedy, and 15.91% lower than exact in aggregate. It had lower/equal/higher cost than exact in 6/1/5 matched scenarios, vs greedy in 7/5/0. Exact minimizes worst-case policy cost, not the realized cost of a specific observation transcript. Therefore the hybrid is not shown to dominate or outperform exact minimax generally. Exact used fewer diagnostic frames (45 vs 53); task-hybrid chose cheaper frames. One-read was faster and used fewer frames but chose the wrong goal in two corrupt cases (61053, 61054). The manipulation controller achieved its commanded goal in those cases, illustrating why controller success is not a substitute for true-task success.

Decision wall time measures the same interval for all modes, including per-mode observation and any subprocess setup/shutdown, but excludes common history construction and the manipulation phase. Summed decision wall time is descriptive for one local run. Internal planning_ms is not directly comparable: the legacy agent times solve after initialization; the task agent includes initialization and has millisecond clock resolution. Do not interpret either as policy-only computational speedup without further instrumentation.

Calibration measured 80 raw uninjected diagnostic camera images in quiet worlds, 0 classifier errors, plus 20 quiet-history images, 0 errors. These are repeated images of engineered markers, not 100 independent real-world samples. All seven runner protocol checks passed; a deliberately inconsistent history was rejected with no answer. An out-of-model false report remained consistent with an incorrect certificate in the separate counterexample (declared E=0, actual error=1); the mechanism does not detect all budget violations. No robot command was issued in those counterexample checks.

## Evidence and reproducibility
[Verified physical trial records](results/experiment-061-physical-routing.json) include the 60 raw rows, aggregate metrics, calibration, environment, code blob hashes, source-output hash and independent audit results. Console trial rows matched the saved results verbatim as parsed JSON. The independent result audit recomputed metrics, checked the Cartesian trial grid, budget indicators, selected and actual goal positions, and paired weighted-cost differences. It cannot independently reconstruct diagnostic costs without a per-read transcript; that is a follow-up logging improvement. Re-run from the research branch:
```sh
node experiments/external-pybullet/task_certificate_preflight.mjs
python experiments/external-pybullet/task_certificate_cli_test.py --output cli-regression.json
python -m pip install -r experiments/external-pybullet/requirements.txt
OPENBLAS_NUM_THREADS=1 python experiments/external-pybullet/task_certificate_routing.py --output task-routing.json
python experiments/external-pybullet/task_certificate_result_audit.py task-routing.json
```
Local installation succeeded by building PyBullet from its pinned source package with GCC after the default missing Clang compiler caused the first attempt to fail. The proposed GitHub Actions workflow remains a template outside .github/workflows; an earlier attempt to create the active file failed and no active CI result is claimed. The local results supersede the original execution blocker.

## Research boundary and next gate
061 is a successful small simulated demonstration of the protocol integrated with the existing marker-based task and manipulation controller, not a real-robot experiment, proof of general adaptation, proof of statistical significance, or proof of scientific novelty. Only four independent seed clusters and one engineered routing task were exercised; the three families within a seed are related, and policy-dependent first-read corruption is not a shared fixed sensor-error transcript. The original human-like embodied robot-under-moving-object research problem remains a separate evaluation requirement. Next: pre-register a larger held-out suite with independently designed object/scene perturbations, fixed/task-independent noise processes, per-read transcripts and timing parity; compare competitive observation/replanning baselines and review the current literature before any priority or NeurIPS claim.
