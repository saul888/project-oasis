# OASIS Intelligence · Recovery after a target moves

**Recovery visibility studies 119–122 · Denzel Mboya**  
[How to cite this work](CITATION.cff) · [Study report](RECOVERY_COVERAGE.md)

An articulated arm tries to place a red cylinder on a pad. If the target moves while the arm approaches, the controller can revise the grasp, check the finger opening, and take another camera reading. The original placement goal stays fixed throughout.

**Latest research · [When a better first grasp loses after a retry](RECOVERY_COVERAGE.md).** Studies 119–122 add 6,144 paired executions on 768 new scenes. The recovery view reversed the effect of following a probe reading. A rule based on forecast camera availability achieved 79.87% expected placement versus 77.21% for always probing and 73.63% for trying the hidden side first under a uniform independent shutter model. The rule used more attempts than always probing. See the [related work and limitations](RECOVERY_RELATED_WORK.md).

**Earlier [technical report](RESULTS_116_118.md).** The strongest result was 96/96 stable placements at each camera budget on one simulated test set. Combining a hidden move with camera loss exposed a failure. When a backup view was usable, both the adaptive controller and a simpler geometry controller achieved 48/48. With both views lost, those controllers achieved 0/48.

## Run one recovery

Use Python 3.11 from the repository root. These commands run PyBullet locally without a server, robot, GPU or API key.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install numpy==2.4.6 pybullet==3.2.7
python research/run_recovery.py
python research/run_recovery.py --view shared
python research/run_recovery.py --case reverse --seed 51524 --policy geometry_retry
```

The default case uses a second calibrated camera for the recovery frame after an empty grasp and a missing confirmation. It should release the cylinder on the second attempt. With shared camera loss, the demo stops after the first miss and reports `stopped_no_recovery_view`. The simulator scores stability separately. The guarded demo is a follow-up to the archived experiments. It deliberately omits their blind second grasp when no recovery reading is available.

The demo check covered 48 scenes in three visibility modes. It recovered all 48 with an independent view and stopped in the other 96 runs. Those checks reuse experiment 118 scenes. They are not independent evidence.

## Evidence and reproduction for 115–118

| Study | Question | Scene seeds | Runs | Evidence |
| --- | --- | --- | ---: | --- |
| 115 | Can one policy sense, predict, retry and place? | 21500–21595 | 1,344 | [Protocol](PROTOCOL_115.md) · [Results](RESULTS_115.md) |
| 116 | What destabilizes a released object? | 31500–31595 | 1,632 | [Protocol](PROTOCOL_116.md) · [Results](results/116_summary.json) |
| 117 | Does recovery survive overlapping disruptions? | 41500–41547 | 288 | [Results](results/117_summary.json) |
| 118 | Can a different camera help without extra frames? | 51500–51547 | 432 | [Results](results/118_summary.json) |

Studies 115–118 contribute 3,696 [trial records](results/) across 288 distinct scenes. The [new experiments](RECOVERY_COVERAGE.md) have separate reproduction commands. A record includes camera estimates or missing readings, actuator events, finger gaps, actions, costs, outcome and stability maxima. Seed pairs, not individual frames or all runs pooled together, are the experimental units.

### Replay recorded evidence

Each command checks the full scene design and recomputes the analysis from archived observations. Regenerating physics is a separate check. The checksum commands below use GNU coreutils.

```bash
sha256sum --check research/results/*.sha256
python research/analyze_115.py research/results/115.jsonl.xz
python research/analyze_116.py research/results/116.jsonl.xz
python research/experiment_117_compound.py research/results/117.jsonl.xz
python research/experiment_118_view.py research/results/118.jsonl.xz
python research/test_recovery_demo.py --all-scenes
```

### Regenerate the physics trials

Use new output paths on repeated runs. This avoids overwriting the archived experiments.

```bash
export OPENBLAS_NUM_THREADS=1
out=$(mktemp -d)
python research/experiment_115_integrated.py --heldout --start 21500 --blocks 8 --out "$out/115.jsonl"
python research/analyze_115.py "$out/115.jsonl" > "$out/115_summary.json"
python research/experiment_116_transport.py --out "$out/116.jsonl"
python research/analyze_116.py "$out/116.jsonl" > "$out/116_summary.json"
python research/experiment_117_compound.py "$out/117.jsonl.xz" --run > "$out/117_summary.json"
python research/experiment_118_view.py "$out/118.jsonl.xz" --run > "$out/118_summary.json"
for n in 115 116 117 118; do
  diff -u "research/results/${n}_summary.json" "$out/${n}_summary.json"
done
```

Small numerical differences between physics builds can affect outcomes near a threshold. Retain any differences. The [115](../.github/workflows/oasis-exp115.yml), [116](../.github/workflows/oasis-exp116.yml) and [view recovery](../.github/workflows/oasis-view-recovery.yml) workflows run the archive checks and repeat selected physics trials.

## Scope

The research code lives alongside the existing OASIS platform. It runs in simulation only. It has no production actuator connection. It assumes a calibrated camera, a single red target, known actuator commands and a fixed destination. The recovery model estimates a signed displacement from interventions during the current trial. It has no persistent learned model or proof of general adaptation.
