# Experiment 061 — opt-in embodied task-certificate integration

## Implemented, not yet physically validated
A separate JSON-lines adapter wraps the 060 task session and retains the existing 050 bridge, world, baseline policies and controller unchanged. A new Python harness reuses RoutingWorld, camera observations and Panda pick/place controller, and adds task-hybrid to repeat-all, one-read, greedy and exact modes. It keeps simulator ground truth in evaluation, not in the task bridge. Fault responses contain no answer; the new mode does not invoke the robot controller on a fault. The harness checks protocol validity and has a bounded response timeout. Baseline decisions are not labeled certified. The new mode is opt-in, not the deployed/default controller.

## Executed preflight
24 synthetic four-bit trajectories, seeds 61001–61024, E=B=1, 94 acquisition requests, 404 assertions passed, including correct terminal decisions, read cap, malformed/unsolicited/post-terminal reads, fault latching, session reset and invalid reinitialization. These are isolated JavaScript handler tests against actual repository module bodies, not Node stdin/stdout or physical simulation. Reproduction script task_certificate_preflight.mjs mirrors the executed assertions; the direct Node entrypoint was not executed. Evidence: [experiment-061-protocol-preflight.json](results/experiment-061-protocol-preflight.json).

## Frozen physical pilot plan (unexecuted)
Four new seeds 61051–61054, three existing families, five policies, 60 planned simulated robot trials. Measure task correctness, physical placement, diagnostic frames, weighted observation cost, planning and elapsed time, fault/non-actuation, actual model-budget compliance. Separate raw camera sample calibration, limited to the existing engineered marker environment. Test detectable inconsistent history rejection and illustrate an undetectable budget violation: an out-of-model false report can remain consistent with a wrong feasible world. No physical superiority, real-world sensor guarantee, calibration result or originality claim. No independently designed physical task family yet.

## Blocker and reproduction
Local runtime has Node 22 but no PyBullet; GitHub network access from local runtime failed. Attempted creation of the active GitHub Actions workflow returned an action failure; subsequent fetch confirmed it did not exist. Exact cause unverified. The proposed workflow is preserved at experiments/external-pybullet/task-certificate-routing.workflow.yml outside .github/workflows; it is not active. An authorized repository maintainer can install it or run the following from a checkout of the research branch:
```sh
node experiments/external-pybullet/task_certificate_preflight.mjs
python -m pip install -r experiments/external-pybullet/requirements.txt
OPENBLAS_NUM_THREADS=1 python experiments/external-pybullet/task_certificate_routing.py --output task-routing.json
```
Physical/CLI tests, performance comparison, and scientific priority remain outstanding. Do not mark 061 physical validation complete until raw results are checked. No existing modes or files were removed.
