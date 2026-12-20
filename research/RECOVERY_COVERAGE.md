# When a better first grasp loses after a retry

**Denzel Mboya** · Carnegie Mellon University Africa  
[Research citation](CITATION.cff)

In OASIS, a simulated Panda reaches for a red object that moves on a tray. Two controllers make the same diagnostic motion. One uses the displacement reading to aim. The other always aims in the nominal positive direction. **Changing only which half of the image is available after a miss reverses their ranking by final placement success.** A change in the view cannot affect the first grasp of either controller.

These are four CPU simulation studies, 6,144 executions on 768 distinct scenes. The first two compare equal numbers of image columns. The next two render an opaque visual screen. The decision test in 122 integrates a separate, hypothetical camera outage. No real robot, learned policy or measured outage data are involved.

## Decisions fixed before the evaluation seeds

| Study | Question and design | Protocol and code at design time | Recorded outputs |
| --- | --- | --- | --- |
| 119 | Can two equal crops reverse the effect of using the probe? Controlled unit gains, cylinders, 128 scenes. | [119–120](https://github.com/saul888/project-oasis/blob/33abd06f4fb2bf8f39c0de4627c30957e526719c/research/PROTOCOL_119_120.md) | [Summary](results/119_summary.json) · [Runs](results/119.jsonl.xz) |
| 120 | Does the result survive variable gain, imperfect return, cubes and cylinders, and 2 mm coordinate noise? 128 scenes. | [119–120](https://github.com/saul888/project-oasis/blob/33abd06f4fb2bf8f39c0de4627c30957e526719c/research/PROTOCOL_119_120.md) | [Summary](results/120_summary.json) · [Runs](results/120.jsonl.xz) |
| 121 | What happens under a rendered screen, camera offsets and independent sign draws? 128 scenes. | [121](https://github.com/saul888/project-oasis/blob/e2ee2b2ebbc1be57468a8ce22c98e7ef918783fa/research/PROTOCOL_121.md) | [Summary](results/121_summary.json) · [Runs](results/121.jsonl.xz) |
| 122 | Is the choice to probe improved by knowing recovery-frame availability? 384 scenes, both orientations, three physical alternatives. | [122](https://github.com/saul888/project-oasis/blob/2303818e9ba8bee1243db85bb4424b9ab9a0cda6/research/PROTOCOL_122.md) | [Summary](results/122_summary.json) · [Runs](results/122.jsonl.xz) |

The pilot already showed a reversal. The idealized calculation motivated 119. We designed 121 after seeing 119, then 122 after 119–121. These protocol commits document design choices and chronology, with no external preregistration. Pilot scenes are excluded from all estimates. All planned evaluation runs are included.

## First placement, recovery and overall differences

Each pair of counts below gives first stable placements plus additional stable placements after a miss, out of 128 original scenes. A failed detection stops recovery, even if a second attempt was available. Effects are read minus withheld in percentage points. The interaction subtracts the left effect from the right. Parentheses give paired 95% percentile intervals.

| Study | Visible side | Read | Withheld | Paired wins / losses | Final difference | Interaction |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 119 | Left | 96 + 16 | 64 + 64 | 0 / 16 | −12.5 | +50.0 |
| 119 | Right | 96 + 16 | 64 + 0 | 48 / 0 | +37.5 | |
| 120 | Left | 93 + 17 | 59 + 64 | 4 / 17 | −10.2 (−14.1, −5.5) | +48.4 (46.1, 50.0) |
| 120 | Right | 93 + 16 | 59 + 1 | 49 / 0 | +38.3 (35.2, 41.4) | |
| 121 | Left | 80 + 31 | 54 + 71 | 3 / 17 | −10.9 (−19.5, −3.9) | +45.3 (38.3, 53.1) |
| 121 | Right | 80 + 20 | 54 + 2 | 44 / 0 | +34.4 (26.6, 42.2) | |

First-attempt advantages are +25.0, +26.6 (22.7, 31.3) and +20.3 (7.0, 32.8) points. Each reversal requires opposite signs in the two final differences. Every study had 16 positive block interactions out of 16, giving a descriptive two-sided sign test of 2/65536 in each. We resampled the same 16 blocks of eight scenes across views and policies 10,000 times. The fixed direction schedule makes 119 intervals degenerate. These intervals concern variation within the specified generator. The independent units are scenes grouped into blocks.

**Physical control.** Withheld versus the positive no-probe policy was 0 in both views of 119 and 121. In 120 it was −0.8 (−5.5, 3.9) on the left and 0 (−3.9, 3.9) on the right. Withheld and read had matched tray commands, measured camera prefixes and target coordinates after the command. Their first grasp aims were allowed to differ.

**Installation-aware control.** Hidden first uses the known side of the camera and no pulse. It aims at the side the recovery camera cannot reliably see. It equaled or exceeded every other policy by final count in all six rows but required more attempts than read. Policies using a positive or negative prior have symmetric opportunities in the controlled design. The summaries include both directions. When the negative prior is used instead of positive, the sign of the left/right advantage switches. This directional dependence is the mechanism of the counterexample.

## Resource and failure accounting

Each row covers 128 executions. Steps are simulator ticks at 240 Hz, including evaluation time. Lost counts missing recovery detections. Bad releases fail at least one stability or position threshold. The full summaries include the remaining controls and all paired differences.

| Study | Visible | Policy | Placed | Attempts | Frames | Pulses | Steps | Lost | Bad releases |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 119 | Left | read | 112 | 144 | 288 | 128 | 481344 | 16 | 0 |
| 119 | Left | withheld | 128 | 192 | 320 | 128 | 547584 | 0 | 0 |
| 119 | Left | hidden first | 128 | 192 | 320 | 0 | 547584 | 0 | 0 |
| 119 | Right | read | 112 | 144 | 288 | 128 | 481344 | 16 | 0 |
| 119 | Right | withheld | 64 | 128 | 320 | 128 | 428544 | 64 | 0 |
| 119 | Right | hidden first | 128 | 192 | 320 | 0 | 547584 | 0 | 0 |
| 120 | Left | read | 110 | 145 | 289 | 128 | 482484 | 16 | 2 |
| 120 | Left | withheld | 123 | 192 | 321 | 128 | 546864 | 1 | 4 |
| 120 | Left | hidden first | 124 | 192 | 320 | 0 | 547584 | 0 | 4 |
| 120 | Right | read | 109 | 144 | 289 | 128 | 480624 | 17 | 2 |
| 120 | Right | withheld | 60 | 129 | 321 | 128 | 429684 | 64 | 4 |
| 120 | Right | hidden first | 125 | 192 | 323 | 0 | 545424 | 3 | 0 |
| 121 | Left | read | 111 | 159 | 304 | 128 | 497724 | 17 | 0 |
| 121 | Left | withheld | 125 | 199 | 327 | 128 | 555564 | 0 | 3 |
| 121 | Left | hidden first | 125 | 199 | 327 | 0 | 555564 | 0 | 3 |
| 121 | Right | read | 100 | 148 | 304 | 128 | 477264 | 28 | 0 |
| 121 | Right | withheld | 56 | 130 | 327 | 128 | 427224 | 69 | 3 |
| 121 | Right | hidden first | 123 | 188 | 317 | 0 | 542304 | 1 | 4 |

## A pre-probe choice with an availability forecast

Suppose the probe sign agrees with the task sign with probability a in each direction. With two symmetric endpoints, perfect grasps and perfect detection on the visible side given an open shutter, the success curves are a + q(1−a)/2 for read and 1/2 + q/2 for hidden first. Here q is the known probability an independent shutter passes the recovery frame. Their crossing is 2−1/a. Using the design value a = 0.70, [the rule](availability_policy.py) probes for q below 4/7. Otherwise it chooses the no-probe direction opposite the visible side. It does not know the realized shutter or the true target motion.

Study 122 uses both rendered orientations and all three physical alternatives. For a fixed policy, successful placement probability is F + qR where F and R are disjoint first and second stable placement frequencies under an open shutter. A blocked frame simply ends the trial after a miss. Integrating over a uniform q independent of the scene yields the following modeled expectations. The inverted rule deliberately switches the two choices. No extra physical run is counted for these derived policies.

| Strategy | Success | Attempts | Pulses | Rule minus strategy in points (paired 95% interval) |
| --- | ---: | ---: | ---: | ---: |
| Fixed rule | 79.87% | 1.195 | 0.571 | — |
| Always probe and read | 77.21% | 1.080 | 1 | +2.66 (1.46, 3.83) |
| Always hidden first | 73.63% | 1.251 | 0 | +6.24 (3.94, 8.56) |
| Inverted rule | 70.97% | 1.136 | 0.429 | +8.90 (7.76, 10.01) |
| Always positive | 62.89% | 1.127 | 0 | +16.98 (13.49, 20.51) |
| Always negative | 60.42% | 1.136 | 0 | +19.46 (15.11, 23.68) |

Both planned contrasts against always probing and hidden first clear zero under 10,000 paired resamples of 48 eight-scene blocks. The same two orientations stay together for every scene. The empirical curves (532 + 122q)/768 and (373 + 385q)/768 cross at 159/263, or 60.5%. We retained the fixed 57.1% threshold. The policy reduces pulses by 42.9% relative to always probing but adds 0.115 attempts per scene. No elapsed-time advantage is claimed.

**Exploratory sensitivity.** If the provided forecast is an independent uniform draw, the same 4/7 frequency of probing gives M = (4 × 0.77213542 + 3 × 0.73632812)/7 = 0.75679 success. If a fraction b of forecasts are exact and the rest are independent uniform noise, the expected rate is M + b(0.79872183 − M). On these data this exceeds always probing only for b above approximately 0.366. This is a post hoc calculation under a particular corruption model, with no physical outage measurements. It is not a universal calibration threshold.

## Reproduce from the repository root

Use Python 3.11 with NumPy 2.4.6 and PyBullet 3.2.7 as in the [setup instructions](README.md). The [automated checks](../.github/workflows/oasis-recovery-coverage.yml) verify checksums, rebuild summary objects, audit all decisions and scores, reject corrupted records and resimulate 36 selected runs.

```bash
export OPENBLAS_NUM_THREADS=1
sha256sum --check research/results/119-121.sha256 research/results/122.sha256
python research/test_coverage.py -v
python research/test_availability.py -v
```

For full regeneration use a new directory. Omitting the run flag in 122 reads an existing archive. Earlier studies have separate runners and analyzers. On different physics builds retain and investigate numerical differences.

```bash
set -eu
export OPENBLAS_NUM_THREADS=1
out=$(mktemp -d)
for n in 119 120; do
  python research/recovery_coverage.py "$n" "$out/$n.jsonl.xz"
done
python research/panel_replication.py "$out/121.jsonl.xz"
for n in 119 120 121; do
  python research/analyze_coverage.py "$n" "$out/$n.jsonl.xz" > "$out/${n}_summary.json"
done
python research/availability_study.py "$out/122.jsonl.xz" --run > "$out/122_summary.json"
for n in 119 120 121 122; do
  diff -u "research/results/${n}_summary.json" "$out/${n}_summary.json"
done
```

Each line in a decompressed archive is one execution. Side −1 means left visible and +1 means right visible. Positive and negative controls are called nominal and opposite in the code. Camera rows in history contain the tick, observation slot, red pixel counts in the two halves and a position estimate or null. A gap row records the opening. Scene truth, motion logs and stability maxima are audit fields. First success requires a stable release on attempt one. Rescue requires a stable release on attempt two.

## Scope

This is a deliberately restricted manipulation task. The panel replication changes several factors jointly. The same simulation engine, position estimator and gripper controller are reused throughout. The exposure of interest is following a fixed probe-based prediction. A controller that may ignore information can always recover the corresponding uninformed strategy. The result supports reporting which errors are recoverable and evaluating camera-aware controls. See the [prior-work comparison](RECOVERY_RELATED_WORK.md) for the boundary of the contribution.
