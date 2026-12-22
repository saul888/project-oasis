# Experiment 074 — physical simulation results

Run: https://github.com/saul888/project-oasis/actions/runs/50522431349
Source commit: a7178e573adfd0c4c2697e2492596cba07f4c125. All four seed jobs completed successfully; each reported 14 trials and the independent signed-trace audit reported 14 audited trials. The 56 logged trial summaries, job IDs and artifact hashes are preserved in `docs/oasis/results/experiment-074-physical-ci.json`. Raw traces and per-seed audits are in the four workflow artifacts (expire in January 2027); this continuation verified run status and decoded job logs, not a separate local replay of the downloaded archives.

| Family | Legacy revoked | Fresh revoked | Legacy verified | Fresh verified |
|---|---:|---:|---:|---:|
| Clean | 0/4 | 0/4 | 4/4 | 4/4 |
| Push | 4/4 | 4/4 | 0/4 | 0/4 |
| Teleport | 4/4 | 4/4 | 0/4 | 0/4 |
| Loss | 4/4 | 4/4 | 0/4 | 0/4 |
| Replay | 0/4 | 4/4 | 0/4 | 0/4 |
| Relabelled replay | 0/4 | 4/4 | 0/4 | 0/4 |
| Freshly signed stale source | 0/4 | 0/4 | 0/4 | 0/4 |

Replay and relabelled replay: fresh controller revoked at simulation tick 12 for all eight trials, legacy continued to tick 740 and final verification failed. Loss revoked at tick 12 in both modes. Push revoked at tick 24; teleport revoked at tick 12. Clean verified in all eight trials. Every source-stale trial completed withdrawal without revocation and failed final verification: the physical stale-source problem remains open. Actual success and verified task completion are distinct in the logged rows; revocation after teleport cannot prevent the instantaneous displacement. No physical-world robot test, braking guarantee, or independent reproduction beyond the CI audit is claimed.

Experiment 075 examines independent task-conditioned cell sampling as a separate synthetic candidate.
