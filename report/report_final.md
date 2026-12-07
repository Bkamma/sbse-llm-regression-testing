# Interactive LLM-Seeded NSGA-II for VP8 Configuration Regression Testing

Nishanth Patri and Bharath Kamma

## Abstract

Selecting configurations for regression testing requires tradeoffs between detection effectiveness, configuration coverage, and execution time. We study suite selection for adjacent releases of the VP8 encoder using the Performance Evolution dataset. We compare random search, coverage-greedy search, NSGA-II, GPT-5.6 Luna-seeded NSGA-II, and a preference-guided seeded variant. The dataset contains 41,040 observations of 2,736 configurations across 15 releases. We ran 30 stochastic searches per method, release pair, and threshold, using a 120-evaluation budget. At the 5% threshold, the standard NSGA-II median hypervolume exceeded the seeded variant on the illustrative v1.3.0-v1.4.0 instance, but the pairwise difference was not statistically significant after within-instance correction. The optimizer uses measured later-release outcomes, so this is an oracle-based retrospective study rather than a prospective predictor.

## 1. Introduction

A software release can change performance for only a subset of configurations, making single-configuration testing insufficient. Kaltenecker et al. observed configuration-dependent performance changes across configurable systems and releases [1]. Running every configuration can itself be costly. VP8 has 2,736 measured configurations; even selecting a subset yields up to 2^2736 candidate suites. The task is to select configurations that offer useful detection and feature coverage at an affordable cumulative runtime.

We examine whether a multi-objective evolutionary search can find suite tradeoffs, whether an LLM's proposed starting suites affect search, and whether a simulated or human-supplied preference directs search toward a useful region. These are research questions rather than claimed outcomes. The direct measurement-based oracle is intentionally retrospective, and a practical future system would require a predictive objective using information available before testing.

## 2. Related work

Deb et al. introduced NSGA-II, including elitist non-dominated sorting and crowding-distance-based diversity [2]. Henard et al. proposed genetic search for product-line test generation that balances the number of configurations, optional features exercised, and testing cost [3]. Hierons et al. studied many-objective selection and prioritization in software product lines and emphasize that fault-revealing products are normally unknown in advance [4]. Laaber et al. compared search-based microbenchmark prioritization with greedy methods, providing a reason to include simple baselines rather than assuming search always improves outcomes [5].

Lange et al. studied LLMs as recombination operators for black-box evolutionary search [6]. That setting differs from our use of a model to initialize configuration suites. Kaltenecker et al.'s dataset provides a measured basis for investigating configuration-dependent changes in VP8 [1]. The proposed contribution is an empirical comparison of initialization and preference guidance on this dataset under a shared evaluation budget. None of these sources establishes that an LLM seed or an interactive preference will improve the outcome for VP8; that question must be answered by the recorded experiments.

## 3. Data and problem formulation

The source dataset contains measurements for 15 VP8 revisions from v0.9.1 to v1.8.0 and 2,736 feature configurations per revision [1]. The source README documents five repetitions and reports that, in v1.4.0 and later, settings with rtQuality=1 and twoPass=1 actually ran with twoPass=0. We exclude the 480 affected rows in each such revision and intersect eligible configurations of each adjacent release pair. The pair v1.3.0 to v1.4.0 consequently has 2,256 eligible configurations. At the 5% threshold four of the 14 adjacent pairs contain no qualifying regressions, so recall for them is undefined. Recorded runtime is retained in source units, because the supplied VP8 README does not state the unit.

For a release pair, let C be the eligible configurations, let t_old(i) and t_new(i) be measured runtime, and let x_i indicate inclusion in the selected suite S. Let r_i be 1 when t_new(i)/t_old(i) - 1 exceeds threshold tau, and 0 otherwise. At the primary threshold tau=0.05, regression recall is R(S)=sum(x_i r_i)/sum(r_i). When the denominator is zero, recall is undefined. Let P(C) be all observed pairs of values over distinct encoded feature columns, and P(S) those covered by at least one selected configuration. Pair coverage is Q(S)=|P(S)|/|P(C)|. Cost is T(S)=sum(x_i t_new(i)). The objectives are to maximize R and Q and minimize T. Severity is reported separately as sum(x_i r_i [t_new(i)/t_old(i)-1]).

Coverage uses all 27 encoded binary columns, including mandatory and derived indicator columns. It measures representation coverage and does not establish fault detection. Suite cost sums already measured runtimes, without modeling shared setup, parallel execution, or measurement overhead. Since both recall and cost use the later release's measurements, the fitness is an oracle available only after complete measurement. It evaluates search behavior under ideal knowledge, not a deployable pre-test selector.

## 4. Search and review

A suite is a nonempty binary vector over the eligible configurations for one pair. NSGA-II maintains competing candidates using non-dominated sorting and crowding distance, with tournament selection, uniform crossover, and bit-flip mutation. Every fitness evaluation, including the initial population, must count against the shared budget. Random search and coverage-greedy search use the same evaluator and eligible set.

LLM initialization uses GPT-5.6 Luna with 128 randomly sampled eligible configurations, their encoded features, and the release pair as context. It requests eight diverse suites of 4-20 configurations. Later-release outcomes and regression labels are excluded from the prompt. All eight proposed suites per pair passed validation in this study. One cached response per pair is reused across all runs, while random seeds vary the remaining initial population and subsequent operations. Thus inference about seeding is conditional on the sampled configurations, prompt, model response, and this particular cache.

At the midpoint, the interactive variant shows candidate objective values and accepts a testing-time target and priorities. Subsequent selection favors candidates aligned with the stated preference. Automated runs use a fixed preference profile as a reproducible proxy for the interaction. The proxy is a rule, not evidence of actual human behavior. A team member's live interaction demonstrates the interface, but it is not a user study. In a real prospective workflow, the reviewer would need estimates in place of unknown future-release outcomes.

## 5. Experimental design

The full matrix covers all 14 adjacent release pairs and thresholds 2%, 5%, and 10%. It contains 30 search seeds for each of random search, standard NSGA-II, LLM-seeded NSGA-II, and preference-guided LLM-seeded NSGA-II, plus one deterministic greedy run per pair and threshold, for 5,082 completed runs. LLM cache generation is not repeated across runs. Every method receives 120 objective evaluations, including initialization and rejected greedy candidates. Each run records its front, history, parameters, seed, and time under results/non_llm_main. This is a small evaluation budget relative to the configuration space.

Tuning used population sizes 10, 20, and 40 crossed with mutation rates 0.0002, 0.0004, and 0.0008. Each combination used three seeds on each of two 5% release pairs, v0.9.1–v0.9.2 and v1.2.0–v1.3.0, at 120 evaluations. Population 40 and mutation 0.0004 had the highest mean normalized hypervolume, 0.5842 across six tuning runs, and were used in the full matrix. The selected configuration and all candidates appear in results/tuning/selection.json. The two tuning pairs also appear in the main evaluation, so results for them are not independent held-out evidence of parameter selection.

Hypervolume uses objectives transformed to minimization, total eligible suite cost as the cost scale, and the reference point (1.01, 1.01, 1.01). IGD uses a pooled non-dominated reference front from the recorded runs; this empirical reference is not the true front. The analysis reports two-sided Mann–Whitney U tests, A12 as the probability the first method yields a larger value with ties counting half, and Holm-adjusted p-values over the methods compared for each instance, threshold, and metric. This correction does not cover all release pairs or thresholds. Because greedy has one observation, its p-values are weak evidence and should not be interpreted as a robust stochastic comparison. The seeded and interactive variants share cache and random seed, and their trajectories match before preference review. The Mann-Whitney comparisons do not exploit this pairing; paired analysis is useful as a sensitivity check.

At 5%, four pairs have no qualifying regressions. Recall and three-objective hypervolume are undefined on them and the analysis excludes those runs from hypervolume and IGD comparisons. There are 12, 10, and 3 eligible pairs for these front metrics at thresholds 2%, 5%, and 10%, respectively. The analysis artifacts, bounds, raw per-run metrics, and comparisons are under results/combined_analysis.

## 6. Results

On v1.3.0-v1.4.0 at the 5% threshold, median final hypervolumes for random, standard NSGA-II, seeded NSGA-II, and interactive seeded NSGA-II were 0.6033, 0.6398, 0.6068, and 0.5907, respectively. The greedy run reached 0.0295. For standard versus seeded NSGA-II, the two-sided Mann-Whitney p-value was 0.2398, Holm-adjusted p=0.6347 within this instance and metric, and A12(standard, seeded)=0.5889. For interactive versus seeded, the corresponding values were p=0.0657, adjusted p=0.5161, and A12=0.3611. These observations do not establish a statistically significant advantage for seeding or interaction on this instance.

Across the 10 release pairs with defined recall at the 5% threshold, A12(standard NSGA-II, seeded NSGA-II) exceeded 0.5 on all 10 pairs, but none of these comparisons was significant after the within-instance Holm correction. These instance-level tests are descriptive and are not a correction across release pairs or thresholds. Only one LLM response per pair was used, so this does not establish that every LLM initialization would behave similarly.

Preference satisfaction is the best weighted quality among archived suites within 10% of the total eligible suite cost, with weights 2:1 for recall and coverage, or zero when none qualifies. On v1.3.0-v1.4.0, the median scores were 0.4872 for seeded and 0.4869 for interactive. The interactive-versus-seeded Mann-Whitney p=0.1936, adjusted p=0.7935, and A12=0.4028. Across the 10 defined-recall pairs, interactive A12 exceeded 0.5 on five pairs and no comparison was significant after the within-instance correction. The preference rule is a fixed proxy, not a study of human behavior. An exploratory paired Wilcoxon signed-rank test, matching runs by seed and using Pratt handling for ties, yields p=0.0071 for interactive minus seeded hypervolume on v0.9.1-v0.9.2 (median difference -0.0188). The corresponding preference-satisfaction p=0.7489 with 12 tied differences. These paired p-values are unadjusted across instances, and this pair was used for parameter tuning.

The greedy implementation scans candidate single additions in configuration order and charges each attempted evaluation. With 120 evaluations and over 2,000 eligible configurations, the budget is exhausted during its first scan. Its weak front reflects this procedure and budget rather than establishing that a fully executed greedy algorithm is intrinsically poor. Measured algorithm times include search and logging overhead and do not include actual execution of VP8.

![Convergence for the v1.3.0 to v1.4.0 pair at 5%](../results/combined_analysis/convergence_v1.3.0__v1.4.0_0.05.png)

![Final hypervolume comparison for the v1.3.0 to v1.4.0 pair at 5%](../results/combined_analysis/comparison_v1.3.0__v1.4.0_0.05.png)

## 7. Threats to validity

**Internal validity.** Stochastic behavior, parameter choice, reuse of two tuning pairs in evaluation, runtime measurement noise, budget accounting, and LLM response variability may influence the comparison. Fixed seeds, recorded configurations, and repeated runs reduce some sources of uncertainty. Cached LLM outputs reproduce an experiment but do not measure model-output variability. The documented invalid VP8 rows require exclusion.

**Construct validity.** Recall uses a threshold on runtime and may count noise near that threshold. Pair coverage over encoded columns includes mandatory and derived indicators. Cost excludes setup and parallelism. The retrospective oracle exposes later-release outcomes to the optimizer, so the resulting detection effectiveness is an upper-information study rather than a prospective result. The automated preference profile represents a fixed rule and does not measure human judgment.

**External validity.** The study uses one codec, one video workload, historical releases, and the source hardware. Findings need not transfer to other systems, inputs, environments, or regression definitions.

## 8. Conclusion and future work

The implementation frames VP8 configuration selection as a three-objective retrospective search and makes the experimental data and comparison reproducible. For the single cached LLM response per instance and this budget, the results do not show a statistically significant within-instance advantage of either seeding or the preference proxy over its direct comparator at the 5% threshold. Future work should replace oracle fitness with estimates trained only on prior releases, include independent LLM seed sets, evaluate additional workloads and systems, and study preferences with real practitioners.

## References

[1] C. Kaltenecker, S. Mühlbauer, A. Grebhahn, N. Siegmund, and S. Apel, “Performance evolution of configurable software systems: an empirical study,” Empirical Software Engineering, 2023. https://doi.org/10.1007/s10664-023-10338-3

[2] K. Deb, A. Pratap, S. Agarwal, and T. Meyarivan, “A fast and elitist multiobjective genetic algorithm: NSGA-II,” IEEE Transactions on Evolutionary Computation, 2002. https://doi.org/10.1109/4235.996017

[3] C. Henard, M. Papadakis, G. Perrouin, J. Klein, and Y. Le Traon, “Multi-objective test generation for software product lines,” SPLC, 2013. https://orbilu.uni.lu/bitstream/10993/9918/1/p62-henard.pdf

[4] R. M. Hierons, M. Li, X. Liu, J. A. Parejo, S. Segura, and X. Yao, “Many-objective test suite generation for software product lines,” ACM Transactions on Software Engineering and Methodology, 2020. https://doi.org/10.1145/3361146

[5] C. Laaber, T. Yue, and S. Ali, “Evaluating search-based software microbenchmark prioritization,” 2022. https://arxiv.org/abs/2211.13525

[6] R. T. Lange, Y. Tian, and Y. Tang, “Large Language Models As Evolution Strategies,” 2024. https://arxiv.org/abs/2402.18381
