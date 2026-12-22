# Experiment 074 — capture freshness and replay resistance

Continue Experiment 073 on the same research branch without changing its frozen geometry, policy, or results. Experiment 073's committed protocol explicitly identifies synchronized stale pressure and height as an out-of-design failure. The prior session reported 304 held-out trials, but at the start of this continuation the results and raw archives were not present at the branch head; do not reconstruct them from a chat summary.

## Candidate mechanism and threat model

At each monitored withdrawal boundary, a trusted controller issues a session-bound, single-use challenge identifying its capture sequence, simulation tick, and nonce. Each required acquisition endpoint authenticates the challenge, channel identity and detached payload with a distinct HMAC-SHA256 key. The controller consumes exactly one bundle, checks the tag and challenge fields, and latches a revocation on missing, modified, replayed or mismatched reports. Sensor values are permitted to remain identical; repeated values alone are not evidence of a fault. Height evidence is required once the existing 073 encoder activation threshold is met. Geometry, ray acquisition, pressure and height displacement sentinels, and motion schedule remain 073's.

This is a simulated transport contract, not a proof of physical freshness. It assumes independent trustworthy acquisition endpoints, a trusted controller clock, current-request capture and authentication keys inaccessible to the transport. A faulty endpoint can sign stale values with a new challenge; the source-stale negative control deliberately demonstrates that limitation. No real sensor clock, hardware challenge path, braking latency, post-stop stability or security deployment is validated. A freshness failure maps to the existing missing-pressure revocation path. No extra movement is authorized after revocation in the existing simulated controller.

## Executed deterministic transport regression

Run from repository root:

    python experiments/external-pybullet/freshness_witness_test.py

100 deterministic sequences per family (seeds 74051–74150), 1,000 total. At tick 12 inject a missing, replayed, partially replayed, relabelled, cross-session, channel-swapped or modified packet. Negative control: a cooperating acquisition endpoint signs previously captured content with the current challenge. Also compare clean and identical-content fresh captures. Assert results, latched revocation and no later capture request on rejection. These are synthetic protocol cases, not independent physical episodes or estimates of field reliability.

| Outcome | Trials | Rejections |
|---|---:|---:|
| Clean | 100 | 0 |
| Identical fresh content | 100 | 0 |
| Missing | 100 | 100 |
| Replay | 100 | 100 |
| Partial replay | 100 | 100 |
| Relabelled old packet | 100 | 100 |
| Cross-session | 100 | 100 |
| Channel swap | 100 | 100 |
| Payload modification | 100 | 100 |
| Freshly authenticated stale source | 100 | 0 |

Raw deterministic results: `docs/oasis/results/experiment-074-transport.json`. Python syntax checks passed for all three new source files. No PyBullet execution was possible in this continuation environment (module unavailable). Do not claim the physical pilot ran or that source-staleness has been solved.

## Proposed physical pilot (not executed)

    python experiments/external-pybullet/freshness_withdrawal_robot.py --output /tmp/experiment-074-physical.json

4 new seeds 74151–74154 × 7 families × 2 modes = 56 planned trials. Both modes reuse 073 fine-guard scope. Legacy ignores envelope freshness while keeping the original pressure and height sentinels; fresh enforces the new gate. Families: clean, push, teleport, loss, synchronized replay, replay relabel, and source-stale (push with freshly signed old data). Fault schedules inherit 073 tick 12. Freeze before running these seeds; archive full traces, independently replay challenge and acceptance/revocation decisions, and report actual placement, source coverage, completion, drift, monitor overhead and time-to-revocation separately. Keys are ephemeral random simulation secrets; logged packets alone permit structural replay but not independent tag validation without test-key material. Use a separate reproducible audit harness for tag validation, not production keys. This pilot adapter is syntax-checked only.

## Research status

The transport mechanism is conventional authenticated challenge-response applied to the existing task-conditioned evidence gate; not a novelty claim. The meaningful open question is whether acquisition freshness can be established independently of a faulty sensor endpoint, e.g. via independently timed physical challenges, and whether the resulting controller achieves task completion without accepting invalid evidence. A further experiment must compare independently refreshed observations and actively perturbed sensor challenges with the cost of full monitoring; retention of source-stale failures is mandatory.
