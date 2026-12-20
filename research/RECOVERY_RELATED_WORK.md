# Recovery visibility · Prior work and claim boundaries

**Research author · Denzel Mboya**

Targeted search through 20 December 2026. This is a comparison with the closest work located, with no claim of a complete systematic review. The search used web and arXiv records, proceedings, journal abstracts and available full texts. Search terms combined active system identification, sensory ablation, next-best-view grasping, grasp failure, retry under occlusion, recovery benchmarks, ranking reversal, sensor reliability and planning under partial observability. Some recent comparisons rely on abstracts or preprints.

## What is already established?

| Area | Sources | Implication for OASIS |
| --- | --- | --- |
| Interactive sensing and sequential decisions | [Bohg et al.](https://doi.org/10.1109/TRO.2017.2721939) and [Garg, Hsu and Lee](https://doi.org/10.1109/ICRA.2019.8793818) | Acting to reveal information and planning grasp actions under uncertainty are established. Our finite two-attempt calculation illustrates the mechanism. |
| Keeping a probe and changing the sensory input | [Sundaresan, Belkhale and Sadigh, §4.3](https://proceedings.mlr.press/v205/sundaresan23a/sundaresan23a.pdf) | Their feeding study compares different sensory inputs following a common probing action. A measurement control alone is insufficient for a priority claim. |
| Inferring physics from interaction | [Chen et al.](https://arxiv.org/abs/2612.07122) and [X. Zhu et al.](https://arxiv.org/abs/2612.13239), preprints | Recent work estimates physical properties for manipulation. We use a simple displacement estimate and isolate the recovery conditions under which following it helps. |
| View selection | [Breyer et al.](https://jenjenchung.github.io/anthropomorphic/Papers/Breyer2022closed.pdf) and [Zhang et al.](https://proceedings.mlr.press/v229/zhang23i.html) | Planning where to look for a grasp is established. In 119–120 we change only the recovery crop for the main paired comparison. |
| Action after failure | [F. Zhu et al.](https://doi.org/10.3389/fnbot.2021.570507) and [Yang et al., FIRE-Grasp](https://doi.org/10.1109/LRA.2026.3706934) | Failure handling under occlusion and corrections from first-attempt evidence both have precedent. Our outcome includes missed recoveries, including cases where another reach is never initiated. |
| Ranking and robustness evaluation | [SIMPLER](https://proceedings.mlr.press/v270/li25c.html) and [ROEP](https://www.mdpi.com/1424-8220/26/15/4757) | Earlier work evaluates policy rankings, perturbation sensitivity and failure types. We report two signed paired contrasts, the interaction, placements by attempt and resource costs. |
| Recovery, occlusion and active perception benchmarks | [LIBERO-RECOVER](https://arxiv.org/abs/2609.05178), [LIBERO-Occ](https://arxiv.org/abs/2606.10862), [ActiveArena](https://arxiv.org/abs/2609.24124), preprints | Benchmarks address these capabilities directly. OASIS tests one mechanism in a small controlled task family and makes no performance comparison with the benchmarked models. |

## Proposed contribution

[Experiments 119–122](RECOVERY_COVERAGE.md) test whether the ranking of a measurement-following controller and a matched measurement-withheld controller changes sign when only the recovery half-image changes. We predicted both signs before evaluating the fresh scenes, observed the reversal under noisier dynamics and a rendered screen, then evaluated a pre-specified decision threshold on a separate set of scenes. The last comparison uses an analytic outage model. The fixed rule needs an availability forecast and knowledge of the installation.

No exact match for this combined empirical comparison was located in the sources above. Broader priority, real-world robustness and advantage over learned controllers remain unverified. The intervention tests the value of a particular action rule. It does not show that having access to additional information lowers optimal performance.

## Tests that could overturn or narrow the conclusion

- Repeat matched pulse and withheld conditions on another simulator and a physical bench with counterbalanced directions. A common sign across views fails the directional transfer test.
- Compare with a learned controller, a planner with an explicit belief over the two locations and a policy using actual camera reliability from an independent calibration period. Keep the hidden-first control.
- Include more than two destinations, partial visibility on both sides, target displacement caused by a miss and unequal retry costs. Report missing detections and unstable releases over the original set of tasks.
- Search for experiments with the same paired measurement intervention and opposed post-miss visibility before claiming priority. Revise the contribution if a closer precedent is identified.
