# Project OASIS — physical validation collaboration brief

Prepared for Denzel Mboya, MSIT, Carnegie Mellon University Africa. 22 December 2026. Proposed work; not an approved experiment or a claim of university sponsorship.

## Research question

Can changing what a robot can see after an unsuccessful grasp reverse the relative performance of two controllers whose initial grasp performance is otherwise unchanged?

The strongest existing simulator evidence is experiment 120: following a diagnostic movement reading improved first stable placement by 26.6 percentage points, but its effect on final placement was -10.2 pp with the left recovery view and +38.3 pp with the right view. See [original research](https://github.com/saul888/project-oasis/blob/125ab7453af5b7ef9926b1d8e8ae4963e4bcc701/research/RECOVERY_COVERAGE.md). The wider campaign recorded 26,720 physics executions, not physical trials. Independent experiment 136 did not establish the superiority of the side-pooled adaptive policy over hidden-first: +1.17 pp, primary 95% paired t interval [-0.09, 2.44]. See [results](https://github.com/saul888/project-oasis/blob/113f499/research/extensions/2026-12-22/oasis-validation-136-TQ1srf/EXPERIMENT_136_RESULTS.json).

## Collaboration requested

A short technical meeting with a faculty member or laboratory researcher; identification of available equipment, safe operating procedures, a feasible research scope, and a supervisor or collaborator. No equipment purchase requested at this stage. No claim that particular hardware is available.

Candidate equipment: programmable robotic arm with gripper, calibrated RGB-D or suitable camera, safe tabletop fixtures, an instrumented or externally controlled moving target support, and workstation for logging. Exact hardware, software, calibration, workspace constraints, and cost must be determined with the lab.

## Initial feasibility and safety

1. Obtain lab permission and supervision; review hardware limits, approved operating procedures, emergency stop, guarded workspace, collision avoidance, and safe reset. Use inert lightweight objects and no people in the motion envelope.
2. Verify coordinate transforms, camera calibration, target localization, motion repeatability, gripper feedback, and placement success criteria. Develop and test the hardware adapter under supervision; do not run the simulator controller directly on hardware.
3. Use a separate pilot to determine feasible target displacement, recovery visibility, measurement accuracy and failure categories. Do not mix pilot results into the independent evaluation.
4. Agree on a fixed protocol and sample size before testing: matched diagnostic pulse/read-withheld conditions, counterbalanced recovery views, hidden-first baseline, identical sensing/attempt budgets and independently calibrated recovery visibility. Randomize trial order and document resets.
5. Primary analysis: paired controller-by-view interaction in final stable placement; report first and recovery outcomes separately, both directional contrasts, uncertainty and all failures. A reversal is supported only when opposite signed contrasts are supported. Do not select conditions after seeing test results.
6. Document deviations, code, logs and equipment settings. Discuss contribution, authorship, data access and existing manuscript overlap with the supervisor before submission.

## Official contact routes

- [CMU-Africa AI and robotics research](https://africa.engineering.cmu.edu/research/artificial-intelligence.html): research-cmuafrica@andrew.cmu.edu.
- [Dr. Aline Ingabire](https://africa.engineering.cmu.edu/about/contact/directory/bios/ingabire-aline.html): aingabir@andrew.cmu.edu; control systems, automation, robotics and AI.
- [Robotics: Principles and Practice](https://www.africa.engineering.cmu.edu/academics/courses/18-799-L.html): relevant course context, not evidence of specific hardware availability.

## Meeting agenda

Explain the controlled ranking reversal and negative adaptive-policy results; demonstrate existing simulation evidence; determine whether a small, supervised physical replication is feasible; agree on lab access, responsibilities, costs and next steps. Target a rigorous distinct follow-up rather than claiming first-ever recovery planning or guaranteed conference acceptance.
