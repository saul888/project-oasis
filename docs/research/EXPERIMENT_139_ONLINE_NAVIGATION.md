# Experiment 139 — online navigation adaptation

Custom grid from Experiment 138; no MiniGrid or new robot physics. Local evaluation, 384 independent episodes (128 per scenario), 69,120 tasks, 552,960 selected policy outcomes, all checked against the deterministic simulator. Normal-only, normal-to-shifted, and normal-to-shifted-to-normal; 180 tasks each, phases of 60. Blockages redrawn per task. Frozen prior from Experiment 138, fresh episode seeds beginning 1500000, 1600000, 1700000. The OASIS factorized method estimates first success and conditional rescue by budget and route, from selected outcomes, discount .97 and prior weight 8; online baselines and frozen exploration use shared 10% random exploration. Shutter observation is modeled, available after a failure even when recovery is impossible. Eight strategies. Protocol fixed locally before execution, not externally preregistered.

Primary success, equal average across shifted portions of deterioration and return scenarios:
| Policy | Success % |
|---|---:|
| Shortest |75.6771|
| Random |81.9987|
| Frozen |75.9082|
| Frozen explore |76.5202|
| Discounted reward |78.1738|
| Discounted context |76.8327|
| OASIS factorized |78.6882|
| Privileged reference |88.0371|

OASIS minus discounted reward +0.5143 pp [0.2734,0.7650], minus discounted context +1.8555 [1.4714,2.2559]; both fixed primary gates pass. OASIS minus random -3.3105 [-3.8379,-2.7767]. Paired episode bootstrap, 10,000 draws, separately resampling episodes within scenarios, nominal exploratory intervals, no multiplicity correction. Privileged reference knows the condition distribution but not realized obstacles. No demonstrated general superiority.

During prolonged shift OASIS success 90.09%, 77.28%, 80.70% by phase. Middle-route selection fell from 55.95% to 41.99% to 30.07%; upper increased from 36.38% to 43.52% to 53.29%. In return scenario success 90.87%, 78.39%, 89.09%; middle-route selection 55.95%, 43.28%, 48.71%. Frozen model scored 90.46% in return phase. Adaptation is partial, not full restoration. No explicit change detection or new-route discovery. The model uses a known map and three initial routes with BFS recovery. The experiment uses the same generator family and hypothetical perfect open recovery observation.

Complete code, source snapshot, training coefficients, raw traces, results, protocol, audit and checksum manifest packaged locally in oasis-experiment-139.zip. This commit saves the summary only. Earlier 26,720 recorded robot physics executions remain unchanged. Next research direction: test faster context-sharing or uncertainty-aware exploration against strong fixed mixtures and ordinary bandits in a prospective protocol; do not claim novelty based on these results.
