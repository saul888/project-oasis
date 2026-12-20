# Experiment 116 · What destabilizes a placed cylinder?

In experiment 115, all 27 adaptive failures at eight frames exceeded both speed thresholds, and only three also exceeded the horizontal error tolerance. On seed 21509 the cylinder came to rest after opening but moved again as the hand retracted. This follow-up changes the robot mechanics and withdrawal, leaving the perception policy, object dynamics, success thresholds, test distribution and clock unchanged.

## Development and selection

The first 24 scenes of 115 became development data for 116. On those scenes, adaptive at eight frames achieved 0/24 with smoother loaded joint paths and a 5 mm set-down offset, 2/24 with smoother loaded paths and 12 mm, and 19/24 with a 5 mm offset alone. These were discarded. Four configurations reached 24/24 in screening, including linked fingers alone and controlled withdrawal alone. Screening results are descriptive only. The two-factor test below separates those changes.

The primary candidate synchronizes the two fingers to reflect the mimic joint specified by the Panda model. This is a gripper constraint only. The object is held by contact. A second factor smooths only the empty hand's retreat, using a quintic ramp followed by a hold within the same 240 ticks.

## Locked evaluation

Use untouched seeds 31500–31595, eight per family as in [115](PROTOCOL_115.md). Run all seven policies on the synchronized gripper at both budgets. Also run the eight-frame adaptive policy with the original gripper and retreat, with only smooth withdrawal, and with both changes. This yields 1,632 rows.

Primary comparison is synchronized fingers versus original, using adaptive at eight frames. Also compare the adaptive controller to all six baselines on identical synchronized hardware. Report paired outcomes, resource differences and 95% stratified bootstrap intervals using the method in 115. Use a two-sided exact sign test for the primary comparison. Measure the number of ticks with positive arm-to-object normal force during withdrawal and speed before retreat for diagnosis only. Do not let these measurements steer any action. Report a stable placement only under the unchanged six-sample rule. Do not combine results across experiments or treat simulator settings as hardware evidence.
