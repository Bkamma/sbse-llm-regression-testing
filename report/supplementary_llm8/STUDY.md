# Selecting VP8 regression tests under a runtime budget

Nishanth Patri and Bharath Kamma

## Research question

Can standard NSGA-II find useful tradeoffs between regression detection, feature coverage, and suite cost? Does replacing eight random starting suites with cached LLM suggestions help on the next VP8 upgrade? We test the latter against both standard NSGA-II and a random initialization that matches the LLM suite sizes.

## Data and formulation

The VP8 subset contains 41,040 measurements across 15 releases and 2,736 configurations. The study uses the Sintel trailer benchmark and the runtime measure. The dataset records a compatibility problem when `rtQuality` and `twoPass` coincide in later releases. We exclude the affected combination uniformly, leaving 2,256 configurations and 1,077 observed feature-value pairs in each study instance.

For suite S and an adjacent measured upgrade, let d_i be the relative change `new_runtime / old_runtime − 1`. Let G contain configurations where d_i > 0.05. The search uses the following historical objectives.

| Objective | Definition | Direction |
|---|---|---|
| Detection | One half of the sum of regression recall and severity recall. Recall = number of selected regressions / number in G. Severity recall = sum of d_i for selected regressions / sum of d_i in G. | Maximize |
| Pairwise coverage | Number of distinct eligible feature-value pairs covered by S / 1,077. | Maximize |
| Cost | Sum of the selected configurations' new runtimes on the historical upgrade. | Minimize |

A nonempty 2,256-bit vector encodes a suite. Every bit refers to a valid whole configuration. If G is empty, recall and severity recall are undefined and detection is neutral for ranking. Cost retains the dataset's source units. The cost fractions in this report use the full eligible suite for the same release as denominator.

NSGA-II selects parents by Pareto rank and crowding, uses uniform crossover and independent bit flips, then selects survivors from parents and offspring. The archive retains nondominated solutions across all evaluations. Coverage saturates, and many one-bit moves leave detection and coverage unchanged. Running multiple objectives allows the search to keep cheap suites and larger, more comprehensive suites on the same front.

## Experimental design

Search uses the A-to-B transition as history, selects a suite, and then evaluates outcomes on B-to-C. For selection, choose the archived suite with the highest `2 × historical recall + coverage` under an estimated cost of 10% of all eligible B runtimes. Break ties by lower cost and use the cheapest suite if none meets the estimated target.

The three targets are the upgrades for which the teammate's prospective full-pool LLM responses are available. Each method receives 400 objective evaluations per run, with 30 stochastic search seeds per target. Each NSGA-II population contains 40 individuals. Mutation probability is 0.0004 per bit. Random Search samples intact suites, and sampled coverage-greedy evaluates up to 16 candidate additions per step and selects by coverage then lower cost.

The three evolutionary conditions share the last 32 initial suites and the evolutionary random seed. Standard NSGA-II uses 40 random suites. LLM-8 replaces the first eight with cached proposals. Size-matched random replaces those eight with randomly chosen configurations at sizes 4, 8, 12, 16, 24, 32, 48, and 64. The three conditions use the same optimization code and objective budget. Each historical LLM prompt is verified against the eligible candidates and A-to-B runtimes. The caches contain one response per target. Two caches required random fills of one and 18 slots out of 208 proposed slots, respectively.

## Results

The cells show median held-out recall across 30 searches. The number beside each target is the denominator for run-level recall.

| Method | v0.9.5 to v0.9.6 (1) | v1.3.0 to v1.4.0 (13) | v1.5.0 to v1.6.1 (54) |
|---|---:|---:|---:|
| Standard NSGA-II | 0% | 7.7% | 1.9% |
| Random Search | 0% | 7.7% | 3.7% |
| Sampled coverage-greedy | 0% | 0% | 1.9% |
| LLM-8 | 100% | 7.7% | 3.7% |
| Size-matched random | 0% | 7.7% | 1.9% |

For the first target, LLM-8 caught the sole regression in 20/30 runs, versus 3/30 for standard NSGA-II and 2/30 for size-matched random. For the middle target, the search saw 157 historical regressions, but none of the 13 target regressions were among those 157. Both NSGA-II variants caught a median of one. For the last target, the training upgrade had zero regressions. Coverage and cost drove training, leaving no historical positives for the detection objective. LLM-8 and Random Search each caught a median of two of the 54 target regressions. Their median target cost shares were 2.1% and 3.7%, respectively. These are observations from the recorded runs, with no causal attribution to individual feature choices.

Standard NSGA-II reached median held-out coverage of 100% on all three targets. Sampled greedy also exceeded 99.8% median coverage on each target while using about 0.9% of full-suite target runtime. Its simpler objective favored cheap, broad suites. Two standard NSGA-II suites from the first target exceeded 10% of target cost despite satisfying the historical cap. Local NSGA-II search medians ranged from about 0.12 to 0.15 seconds on the study machine. The archived full-pool API response times ranged from 8.6 to 15.7 seconds and occurred separately from search.

### Paired inference

We paired run seeds within each target and used a two-sided exact sign test on held-out recall. This test uses the direction of nonzero differences and reports ties separately. Holm adjusts for the family of 12 comparisons. The table lists the comparisons against standard NSGA-II. The remaining LLM-8 comparisons against size-matched random are in the result CSV.

| Target | First method vs second | Wins / losses / ties | Adjusted p |
|---|---|---:|---:|
| v0.9.5 to v0.9.6 | LLM-8 vs NSGA-II | 17 / 0 / 13 | 0.00018 |
| v1.3.0 to v1.4.0 | LLM-8 vs NSGA-II | 11 / 7 / 12 | 1.000 |
| v1.5.0 to v1.6.1 | LLM-8 vs NSGA-II | 21 / 3 / 6 | 0.00249 |
| v1.3.0 to v1.4.0 | NSGA-II vs sampled greedy | 19 / 1 / 10 | 0.00044 |
| v1.5.0 to v1.6.1 | NSGA-II vs Random Search | 4 / 18 / 8 | 0.0304 |

LLM-8 also exceeded size-matched random on the first and last targets after adjustment (p = 0.00121 and 0.00728). These estimates are conditional on the archived model response per upgrade. The 30 paired observations are repeated searches, and the study covers one codec and one workload.

### Convergence

The presentation plots median historical archive hypervolume against evaluations, sampled after initialization and each 40-evaluation offspring batch. Hypervolume uses the three minimization coordinates (1 − detection, 1 − coverage, cost/full cost) and reference (1.01, 1.01, 1.01). Standard NSGA-II reached median final hypervolumes of 0.752 and 0.573 on the first two histories. On the third, the neutral detection dimension confines the volume to at most 0.010201, making the first two plots more informative. Historical hypervolume measures archive quality and can improve even when the selected suite misses future regressions.

## Scope and limitations

The proposal included preference-guided interaction, sensitivity analysis, IGD and Wilcoxon tests. This finished comparison holds suite selection fixed to isolate initialization and focuses on chronological held-out recall at a 5% threshold. The code still supports the original interactive retrospective mode. The sign test was chosen for discrete outcomes with many ties. The analysis quantifies effects across stochastic searches. Evidence about model variability, alternate thresholds, other workloads or live encoder execution would require additional experiments.

## References

- Kaltenecker et al., *Performance evolution of configurable software systems: an empirical study*. [Dataset paper](https://doi.org/10.1007/s10664-023-10338-3)
- Deb et al., *A fast and elitist multiobjective genetic algorithm: NSGA-II*. [Algorithm paper](https://doi.org/10.1109/4235.996017)
- Bundled VP8 measurement data, recorded model pools, and `results/final_study/` run records.
