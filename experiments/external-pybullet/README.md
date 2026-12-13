# OASIS external PyBullet experiments

A CPU-only research adapter in the existing OASIS repository. It is not the browser avatar, a separate deployed product, or a real robot. No GPU or paid API required. Python 3.11; dependencies pinned in requirements.txt.

From repository root:
```bash
python -m venv .venv
# Activate the virtual environment for your platform, then:
python -m pip install -r experiments/external-pybullet/requirements.txt
python experiments/external-pybullet/pilot.py --output pilot.json
python experiments/external-pybullet/actuator_evidence.py --output actuator.json
python experiments/external-pybullet/unified.py --output unified.json
python experiments/external-pybullet/composition.py --output composition.json
python experiments/external-pybullet/motion_planning.py --output motion.json
python experiments/external-pybullet/revision.py --output revision-single.json
python experiments/external-pybullet/revision.py --composed --seeds 31041 41041 --modes fresh residual staged-fresh unified --output revision-composed.json
python experiments/external-pybullet/integrated.py --output integrated.json
python experiments/external-pybullet/paired_analysis.py --output paired-embodied-analysis.json
```

The experiments emit JSON rows and summaries. The corresponding GitHub Actions workflows use the same commands. The tracked result files in docs/oasis/results preserve the raw rows recovered from completed job logs and the commit/run/job provenance. Timing is runner-specific. Failures are not removed; workflow success means code ran and accounting checks passed, not that all manipulation trials succeeded.

## Interpretation
- 028: camera-based contact grasp and spatial relocation.
- 029: separate prismatic actuator bench, aging/feedback, known affine model.
- 030: unified contact/memory controller (initial development).
- 031: persistent multi-object subgoal sequences (restricted grammar).
- 032: approximate camera-derived shadow collision checking.
- 033: revised approach and staged validation; corrected drop metric.
- 034: revised controller integrated with alternative wrist orientations and checked joint targets.
- Earlier JavaScript mathematical proofs and bounds are separate from these empirical controller heuristics; no certified general-purpose manipulation guarantee.
- All seeds are public development cases, not independent confirmatory evaluation. See docs/oasis/FACULTY_REVIEW_AND_CONFIRMATORY_PLAN.md and docs/oasis/EMBODIED_RESEARCH_GATE.md.
