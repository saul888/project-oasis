# OASIS 122 · Can a forecast improve the choice to probe?

**Research author · Denzel Mboya**

This is a planned follow-up after reviewing 119–121. The new element is a known probability q that an additional independent shutter will pass the recovery frame. This probability is given before a pulse. The realized shutter state, true direction and target visibility are unavailable. The initial camera is unaffected. When the frame is blocked, stop after the miss. The panel can still occlude the target when the shutter opens.

## Frozen rule and design

Use the 121 panel generator and dynamics without tuning on new scenes. Use 384 fresh seeds 91500–91883, both panel orientations and three complete physical policies per scene and side (read, no-pulse positive, no-pulse negative). Keep all 2,304 executions. Hidden-first equals the positive controller for left-visible and the negative controller for right-visible. All controllers have the same opportunity to retry and the same frame budget.

Under perfect two-endpoint grasps, symmetric direction retention a = 0.70 and perfect visibility on the uncovered side, expected success for read is a + q(1−a)/2 and for hidden-first is 1/2 + q/2. The latter overtakes the former at 2−1/a = 4/7. Freeze the routing policy at this theoretical crossing even if actual dynamics violate the assumptions. Use read below 4/7 and hidden-first otherwise. The inverted rule swaps these choices. The new study is separate from the earlier reversal test.

## Analysis

Give each side equal mass. Average exactly over an independent, uniformly distributed, perfectly calibrated q on [0,1]. For an interval [l,h] of q on which the policy stays fixed, integrate stable placements as (h−l)F + (h²−l²)R/2. F and R are disjoint success indicators on the first and second attempts with the shutter open. This integration is exact for the modeled shutter because loss of the entire recovery frame terminates the trial and cannot influence the earlier trajectory. Report expected attempts using one initial grasp plus the same weighted retry indicator, and probe frequency. These are model-based expectations from complete simulator branches. No hardware or extra physical executions are implied.

Primary comparisons are routed minus always read, and routed minus always hidden-first. Require both estimates positive with both paired 95% percentile intervals above zero for evidence of improvement over both under this distribution. Retain both sides for every scene. Resample 48 consecutive eight-scene blocks together across all policies, using 10,000 draws with NumPy generator seed 122. Report positive, negative and inverted alternatives as secondary controls. No scanning for better thresholds or adjustment after observing outcomes. Uniform availability is an explicit design choice, with no claim to represent a real camera population.
