# OASIS validation gate 112

## Verified evidence
- 103: all 240 trials succeed; final observation is sufficient in early-disturbance scenes. Run 50627192193.
- 104–105: late disturbance recovery succeeds; proprioceptive recovery avoids unnecessary retry. Runs 50627586371, 50627832083.
- 106: selective recovery 120/120, blind retry 119/120, no recovery 60/120. Stationary steps 4620 vs 6540. Run 50629086485.
- 107: support identification 60/60. Run 50629956320.
- 108: updated support 100/100, stale 0/100 under forced switches. Run 50643451132.
- 109–110: all 720 trials classified correctly; prior-first is worse than random ordering on changed supports. Runs 50644027610, 50644117710.
- 111: pending geometry baseline, run 50644360069.

## Required integration experiment
Use an articulated robot, motorized supports, RGB-D and proprioception. Compare direct visual tracking, geometry-informed tracking, periodic monitoring and learned causal prediction. All controllers must share scene seeds, disturbances, sensing costs, action budgets and termination rules. Include unseen geometries, independent targets, occlusion and late disturbances. No ground-truth pose or support identity in controller inputs. Record failed trials, visibility failures, intervention costs, elapsed steps and final stable placement.

## Acceptance criteria (proposed, not preregistered)
Report paired seed-level confidence intervals for success and total resource costs. Do not claim superiority unless improvement survives strong baselines and held-out scenes. Include no-effect and incorrect-prediction cases. Do not claim novelty before verifying related literature. Existing prototypes are engineering evidence, not a publication-ready algorithm.

## Known defects
Experiment 110 conflates missing visual observations with no detected effect; independent-target success can therefore be overstated. Experiment 088 timeout removes its constraint despite reporting no release. Correct these before relying on their claims.
