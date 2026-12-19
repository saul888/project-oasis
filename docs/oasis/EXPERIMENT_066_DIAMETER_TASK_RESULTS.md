# Experiment 066 — origin-free containment: a useful negative result

**Status:** frozen protocol executed; model validated, physical end-to-end certificate failed to authorize release. Do not claim breakthrough or world-first.

Protocol and controller committed before held-out evaluation (protocol commit 414f809d78cc61ae8b3de4691f5e964634ee3509). Existing OASIS controllers were not changed. Four seeds 66051–66054 × nine families × four policies = 144 independently reset PyBullet trials. Each trial uses the same exploratory grasp heuristic, visual observations and physical Panda arm control. Goal is a 280 mm square region, not 065's 20 mm origin tolerance.

## Model result

For arbitrary nonempty occupied set with known maximum axis diameter D, valid positive witness coordinate errors at most epsilon, and stationary target, every occupied coordinate lies in [max(witness)-D-epsilon, min(witness)+D+epsilon]. The bounds are tight in the axis-aligned bbox abstraction: the extreme endpoints can be saturated while satisfying the witness constraints and diameter inequality. Enumerating whole-packet exclusions covers the true bbox if the fault cap holds; an admissible no-witness subset is unbounded. For a translated footprint with bounded outward endpoint drift, the padded enclosure yields an exact robust translation interval within this abstraction. There is no requirement for a shape centroid or latent origin. The independent lattice oracle checked 600 cases (281 finite, 97 unknown, 222 inconsistent), 5,415,000 bbox membership comparisons, 384,689 integer action checks and 145 nondegenerate certified translation cases. With identical occupied geometry but two possible latent origins 50 mm apart, shared 20 mm origin placement is impossible; a common region-containment translation can nevertheless be certified. This is a task-specification distinction, not a direct improvement in 20 mm localization.

## Held-out intended-model results (28 trials per method)

| Policy | True final success | Verified final success | Certified pre-goal transport | Certified release | Images total | Task images |
|---|---:|---:|---:|---:|---:|---:|
| Point median, full views, no action certification | 28/28 | 28/28 | 0/28 | 0/28 | 896 | 672 |
| Diameter, zero bad packets, full views | 0/28 | 0/28 | 24/28 | 0/28 | 1256 | 1032 |
| Diameter, one bad packet, full views | 0/28 | 0/28 | 28/28 | 0/28 | 1400 | 1176 |
| Diameter, one bad packet, adaptive early stop | 0/28 | 0/28 | 28/28 | 0/28 | 974 | 750 |

All 112 intended-model trials actually lifted the target. The point baseline succeeded including each asymmetric/shift/fault family. In the one-bad-packet policies every initial carry translation was authorized and the actual immediate post-transport footprint fit the predicted enclosure and goal, including 4/4 one-fault and 4/4 physically shifted-source trials each. Zero-fault abstained at carry on all four one-fault trials. No one-bad-packet trial authorized opening: all 28 fixed and all 28 adaptive trials reached the grounded release stage and then recovered after the release check remained unresolved. Zero-fault had 24 grounded refusals and four carry refusals. Thus **no complete certified placement**, not zero observed error among successful releases. Abstention is not a success. The point baseline has no pre-action certificate; its successful end verification is a separate measure.

Adaptive used 426 fewer total images than fixed (30.43%) and 426 fewer task images (36.22%) on the same 28 trial pairs, fewer on every pair, with neither method finishing a certified release. This is efficiency on matched failed-task trajectories, not demonstrated improved completed-task efficiency. Fixed-snapshot offline diagnostic: 196 acquisitions; 112 certifiable, 2,760 subset candidates checked; 1,176 images full, 752 fixed-order prefix, 732 clairvoyant minimum (counts cap six upon abstention). This suggests little extra image saving from viewpoint ordering at these snapshots compared with the primary release bottleneck. Not an online oracle comparison.

## Measured assumptions and negative controls

Across 144 trials: 5,472 RGB-D images, 4,200 visible raw packets, zero observed wrong-body pixels or raw-witness extrema violations under the 6 mm necessary extent test. Independent audit replayed 4,320 prefixes and verified matched source observations for 36 seed/family groups. For intended-model one-fault fixed and adaptive respectively, all 196/196 acquisitions met measured diameter and packet-extrema contract, and all 196/196 bounded hulls covered the true footprint. These tests check necessary numerical extrema/ID conditions, not every individual pixel's exact surface distance. For zero-fault 168/172 acquisitions met the declared cap and remaining four had the injected fault; all 168 legal hulls covered truth. Point verifier 112/112 met and covered. All 80 certified in-model transport endpoints (24+28+28) respected the 35 mm outward-drift budget and predicted/goal containment; max 29.63 mm fixed and 30.34 mm adaptive. No certified release endpoint tested the 55 mm release assumption.

Negative controls (eight trials each policy):
- Common coordinate shift: point baseline falsely verified all 4/4 placements despite true goal failure. All three diameter policies authorized the initial transport in 4/4 and violated predicted and actual goal containment (12 exceptions). Although later abstention prevented certified release, the initial transport certificate was invalid outside the model. Consistent biased reports cannot be detected without independent world anchoring.
- Oversize: all four point trials physically succeeded but were not verified. All three diameter policies refused carry on all four oversize trials. These refusals are observed outcomes, not a guaranteed detector for every oversize geometry.

## Failure diagnosis (post-protocol, no controller retuning)

Development used a provisional 14 mm grounded-release budget, with 20/20 successful transfers but eight release drift violations (4/10 per fixed/adaptive method), reaching 52.49 mm. Before held-out testing, we chose 55 mm as a conservative development-derived budget. This is not a proven hardware bound. The held-out baseline's 28 actual unguarded releases exhibited 0.00023–52.37 mm outward drift (median 0.043 mm), showing large rare tipping events despite descent before release.

At recorded grounded acquisitions, even **perfect recentring** of the inferred hull would require the following minimum square side for the 55 mm release pad (best snapshot per trial):
- Full-view robust: 280.65–336.91 mm, median 284.81 mm.
- Adaptive robust: 280.95–337.04 mm, median 284.67 mm.
The fixed and adaptive best observed centered release margins reached only 53.27 and 52.46 mm at most, respectively. Both lower than 55 mm. Therefore the 280 mm region cannot admit release for any of these logged robust hulls even with ideal translation. Recentering alone cannot recover the missing margin without new evidence or a changed physical release mechanism. This is an analysis of logged snapshots, not a claim of counterfactual physical success. The post-protocol diagnostic is separately archived.

## Research direction and related work

Earlier manipulation under pose uncertainty using task-space regions is established: Berenson, Srinivasa, Kuffner, IROS 2009, [Addressing Pose Uncertainty in Manipulation Planning Using Task Space Regions](https://www.ri.cmu.edu/publications/addressing-pose-uncertainty-in-manipulation-planning-using-task-space-regions/). Whole-outlier relaxed intersections also predate OASIS ([Robust set-membership state estimation](https://webperso.ensta.fr/jaulin/paper_sauce_automatica.pdf)). Recent conceptual task-sufficient active perception for mobile manipulation explicitly considers when to stop gathering evidence ([arXiv:2610.23891](https://arxiv.org/abs/2610.23891)). None of these findings supports a world-first claim for our broad idea. A narrow contribution would require a demonstrably useful, mathematically justified origin-free certificate with physical recovery/release and an empirically competitive benchmark.

Next experiment should reduce release uncertainty mechanically, e.g., force-supported placement and low-force opening with controlled withdrawal, measure outward drift under new development seeds, independently anchor world coordinates against coherent bias, and derive tighter sound support constraints from additional geometry or tactile contacts. Do not simply enlarge the region or lower the error budget to manufacture results. Compare against fixed-view, point, and established active-perception/uncertainty methods with new held-out seeds and real hardware ultimately. Distinguish path safety from endpoint containment.

## Reproducibility

Source: experiments/external-pybullet/diameter_task*.py. Frozen constants in protocol. Install pinned dependencies from the external-pybullet environment; run robot with `--output held.json` (defaults to full frozen seeds/families/policies), redirect console log. Alternatively run each seed separately and merge in seed order. Run independent audit, integer oracle and pack verifier. Numeric evidence: results/experiment-066-index.json plus 12 gzip+base64 evidence files; replay verifies each decompressed digest, decision statistics and full trace order. Archive retains numeric records and hashes, not raw images. Failure analysis is post-protocol, separate from frozen controller. Four held-out seeds are limited coverage and simulator camera calibration is assumed. No real hardware or end-to-end safety proof.
