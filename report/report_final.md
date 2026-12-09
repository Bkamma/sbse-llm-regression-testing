# Choosing VP8 Configurations to Retest: NSGA-II With and Without LLM-Seeded Starting Suites

Nishanth Patri and Bharath Kamma

## Abstract

Regression testing a configurable system after every release means choosing which configurations to re-run. That choice trades regression detection against configuration coverage and test time. We formulate suite selection for the VP8 video encoder as a three-objective search problem over 2,256 configurations, solve it with NSGA-II, and evaluate it chronologically. Each search sees only the previous release transition; the chosen suite is locked and then scored on the next transition. Following instructor feedback, standard NSGA-II is the main method, and LLM seeding is studied as a separate, controlled comparison: one suite proposed by gpt-5.6-luna is placed in the initial population, against a size-matched random suite drawn from the same candidates. We also test a midpoint preference that steers the second half of the search. Over 13 transitions and 30 seeds per method (2,340 runs), NSGA-II beats random search and a coverage-greedy baseline on training hypervolume on all 9 transitions with training regressions, and every difference survives Holm correction. The LLM seed does not change hypervolume significantly on any transition, and the size-matched random seed performs the same. On the next release, every method's chosen suite catches regressions at or below chance level. We trace this to the data: no configuration regressed in two consecutive transitions, and last release's regressors almost always got faster next time. The search algorithm works, but regression history is the wrong signal to optimize for prediction.

## 1. Introduction

A software release can change performance for only some configurations. Kaltenecker et al. observed such configuration-dependent changes across releases of several configurable systems [1]. Testing one default configuration can miss them, while running every configuration after each release is costly. VP8 has 2,736 measured configurations per release, and even after removing invalid rows there are 2^2256 possible suites. The task is to pick a small suite that detects slowdowns, exercises many option combinations, and is cheap to run.

The study asks four questions. RQ1: does NSGA-II find better trade-offs than random search and a coverage-greedy heuristic under the same evaluation budget? RQ2: does a single LLM-proposed starting suite change the search, beyond what any small injected suite would do? RQ3: what does a midpoint preference do to the result? RQ4: does a suite chosen on one release transition detect regressions in the next one, and why or why not?

The first proposal used an LLM to seed every search. After instructor feedback that the team should design and study the fitness function and search themselves, standard NSGA-II became the main method, and the LLM became a separate comparative run.

## 2. Related work

Deb et al. introduced NSGA-II, with elitist non-dominated sorting and crowding distance for diversity [2]. Henard et al. used multi-objective genetic search for product-line test generation that balances the number of products, feature coverage and cost [3]. Hierons et al. studied many-objective test-suite generation for software product lines and noted that fault-revealing products are normally unknown in advance [4]. Laaber et al. compared search-based microbenchmark prioritization with greedy heuristics, which motivates keeping simple baselines rather than assuming search always wins [5]. Lange et al. used LLMs inside black-box evolutionary search as recombination operators [6]; we instead use a model only to propose an initial suite. Kaltenecker et al.'s dataset provides the measured VP8 performance history used here [1].

## 3. Data and problem formulation

**Data.** The dataset has 15 VP8 revisions, from v0.9.1 to v1.8.0, with 2,736 configurations each [1]. Its README documents that from v1.4.0 on, configurations with rtQuality=1 and twoPass=1 actually ran with twoPass=0. To keep one consistent search space, we remove those 480 configurations from every revision, not only from v1.4.0 on. Every transition therefore has the same 2,256 configurations. Runtimes stay in the dataset's own units.

**Representation.** A suite is a bit vector x in {0,1}^2256, where x_i = 1 means configuration i is run. A suite must contain at least one configuration.

**Objectives.** Let r_i = 1 when the new runtime exceeds the old runtime by more than the threshold tau = 5%, with t_new(i)/t_old(i) - 1 > tau. Recall R(S) is the fraction of regressing configurations in S. Severity recall SR(S) weights each regression by its relative slowdown. NSGA-II maximizes the detection score D(S) = (R(S) + SR(S))/2. It also maximizes pairwise coverage Q(S): the fraction of the 1,077 observed value pairs over 27 encoded feature columns that at least one chosen configuration exercises. And it minimizes cost C(S), the sum of t_new(i) over the chosen configurations. When a transition has no qualifying regression, D is undefined and the search optimizes Q and C only.

**Chronological evaluation.** For each case A→B→C, the search sees only the measurements of A→B. One suite is chosen from the final front and locked. Only then are the B→C measurements loaded and the suite scored on recall, severity recall, coverage and cost. There are 13 such cases. B→C has qualifying regressions in 9 of them, and A→B has regressions in 9; the two sets overlap only partly. Configurations are matched across releases by their feature encoding.

**Choosing one suite from the front.** We report two rules, both capped at 10% of the full suite's training cost. The coverage+cost rule, the preference stated in our abstract, maximizes 0.5·Q + 0.5·(1 − C/cap). The detection rule maximizes training D, breaking ties by coverage and then by lower cost. It falls back to the coverage+cost rule when training has no regressions. Only the detection rule actually tests whether optimizing detection carries over to the next release.

## 4. Search algorithm and variants

NSGA-II starts from 40 random suites whose sizes are drawn log-uniformly between 1 and 2,256. This covers both tiny, cheap suites and large, high-recall suites. Parents are chosen by binary tournament on Pareto rank and crowding distance. Uniform crossover is used because bit positions are independent configurations. Bit-flip mutation has probability 0.0004 per bit, about 0.9 flips per child. Empty children are repaired, and replacement is elitist (μ+λ) non-dominated sorting with crowding. An archive keeps the non-dominated suites found so far. A small grid of population sizes {10, 20, 40} crossed with mutation rates {0.0002, 0.0004, 0.0008} chose population 40 and mutation 0.0004 by mean hypervolume (Section 7).

Every method gets exactly 640 objective evaluations, including the initial population. That is 16 generations of 40, and the midpoint at evaluation 320 falls on a generation boundary, so all methods run the same generation schedule. The six methods are:

- **Random search:** independent random suites from the same size distribution.
- **Coverage-greedy:** at each step, 16 sampled single-configuration additions are scored and the best one is kept. Every trial evaluation is charged to the budget.
- **NSGA-II:** the main method, as described above.
- **NSGA-II + size-matched random seed:** slot 1 of the initial population holds a random suite of the same size as the LLM suite, drawn from the same 128 candidates the model saw. The other 39 suites are random.
- **NSGA-II + LLM seed:** slot 1 holds the first suite proposed by gpt-5.6-luna for the training pair. The model was shown the release names and the encoded features of 128 sampled configurations, with no runtimes and no regression labels. Its suites have 4–7 configurations. One cached response per pair is reused for all 30 seeds.
- **NSGA-II + LLM seed + midpoint preference:** identical to the LLM seed variant until evaluation 320. After that, ties within a Pareto rank are broken by the coverage+cost preference under the 10% cost cap. The three seeded variants share one random stream, so they evaluate identical suites until the seed slot or the preference takes effect.

## 5. Experimental design

Each method runs 30 seeds (101–130) on each of the 13 cases at tau = 5%, for 2,340 runs. A sensitivity study repeats all six methods at tau = 2% and tau = 10% on three cases (v0.9.2→v0.9.5, v1.1.0→v1.2.0, v1.6.1→v1.7.0), for another 1,080 runs.

Training-front quality is measured by hypervolume, with cost normalized by the full-suite cost, the objectives converted to minimization, and the reference point at 1.01 in each dimension. Hypervolume is 3-D for the 9 cases whose training transition has regressions, and 2-D (coverage and cost) for the other 4. The two are never pooled. The 2-D cases saturate near the maximum of 1.0201 for every method, so the main comparison uses the 9 cases with a 3-D front. IGD against a pooled empirical reference front is also computed.

Statistics are computed per case. The three seeded variants share a random stream, so they are compared with the paired Wilcoxon signed-rank test. All other pairs use the two-sided Mann–Whitney U test. Effect size is the Vargha–Delaney A12, the probability that a run of the first method beats a run of the second, with ties counting half. We also report paired-difference bootstrap intervals. Holm correction is applied across all 195 case × method-pair tests for each metric and threshold. For next-release recall we also report a chance level: the expected recall of a uniformly random suite of the same size as the chosen one.

All raw runs, analysis tables and figures are in `results/abstract_aligned_study/`. The code that produced them is `experiments/abstract_aligned_study.py` and `experiments/analyze_abstract_aligned_study.py`.

## 6. Results

### 6.1 Fitness landscape

![Figure 1. 4,000 random suites on v1.2.0→v1.3.0 (157 regressions). Coverage saturates after a handful of configurations; recall stays at zero until a suite contains a rare regression and then grows roughly in proportion to cost.](../results/abstract_aligned_study/figures_extra/landscape_random_suites.png)

Random sampling shows the shape of the landscape (Figure 1). Suites of at most 20 configurations already reach a median coverage of 0.738, but their median recall is 0. Coverage is therefore a plateau that is reached quickly. Recall is a sparse, needle-like objective that conflicts directly with cost. With conflicting objectives and plateaus, a Pareto-based algorithm with diversity preservation is appropriate. A weighted single objective would hide the trade-off from the tester.

### 6.2 RQ1: NSGA-II against the baselines

![Figure 2. Median training hypervolume after each generation, over the 9 cases with training regressions.](figures/convergence.png)

| Method | Training HV (3-D, 9 cases) | Next-release recall, detection rule | Chance recall | Cost of chosen suite |
|---|---|---|---|---|
| Random search | 0.696 | 0.006 | 0.077 | 7.6% |
| Coverage-greedy | 0.062 | 0.000 | 0.009 | 0.9% |
| NSGA-II | 0.883 | 0.000 | 0.075 | 7.3% |
| NSGA-II + size-matched random seed | 0.902 | 0.009 | 0.079 | 7.4% |
| NSGA-II + LLM seed | 0.902 | 0.019 | 0.073 | 7.8% |
| NSGA-II + LLM seed + midpoint preference | 0.805 | 0.019 | 0.077 | 8.2% |

Table 1 shows medians of per-case medians. Recall and cost are measured on the next release, over the 9 cases with held-out regressions.

All NSGA-II variants keep improving for all 16 generations and pull away from random search after the second generation (Figure 2). NSGA-II's final median hypervolume is 0.883, against 0.696 for random search and 0.062 for coverage-greedy. NSGA-II beats random search on all 9 cases after Holm correction, with a median A12 of 0.97. It beats coverage-greedy on all 9 as well (A12 = 1.00). Coverage-greedy adds configurations only for coverage and never trades for detection, so its fronts are tiny and cheap. RQ1 is answered positively: on the problem as formulated, NSGA-II reliably finds better trade-offs.

### 6.3 RQ2 and RQ3: LLM seeding and the midpoint preference

The LLM-seeded and size-matched-seeded variants both finish with a median hypervolume of 0.902, slightly above unseeded NSGA-II at 0.883. Per case, however, the LLM seed is not significantly different from NSGA-II on any of the 9 cases (median A12 = 0.49). Nor is it significantly different from the size-matched random seed (paired Wilcoxon, 0 of 9 significant, median A12 = 0.53). The size-matched random seed is likewise not different from NSGA-II. Any small benefit comes from injecting one small, cheap suite, not from what the model chose. On next-release recall, the LLM seed and NSGA-II are also not significantly different (0 of 9). The same holds at the 2% and 10% thresholds. These conclusions are conditional on one cached model response per case, reused across seeds.

The midpoint preference lowers training hypervolume on all 9 cases (median A12 = 0.16 against the LLM seed variant). This is expected: after evaluation 320 it stops spreading the front and concentrates on suites under the cost cap. In return, under the coverage+cost rule, its chosen suite has higher coverage than the LLM seed variant's on all 13 cases by A12, significantly so on 3. The preference is a fixed, scripted profile, not a study of real testers.

### 6.4 RQ4: does the chosen suite carry over to the next release?

It does not. Under the coverage+cost rule, chosen suites cost about 0.5% of the full suite, and median next-release recall is 0 for every method. Under the detection rule, the chosen suites cost about 7–8% of the full suite and reach perfect or near-perfect training detection, yet their median next-release recall is between 0 and 0.019. Chance would be about 0.075 (Figure 3). The live demo makes this concrete. On v1.6.1→v1.7.0, NSGA-II finds a 205-configuration suite with training detection 1.0 at 8.6% cost. On v1.7.0→v1.8.0 that suite catches 2 of 17 regressions, which is about what a random suite of that size would catch.

![Figure 3. Next-release recall of the suite chosen by training detection under a 10% cost cap, against the recall a random suite of the same size would achieve.](figures/heldout_vs_chance.png)

![Figure 4. For every case, configurations that regressed in the training transition (grey) and in the next transition (red). The overlap is zero in all 13 cases.](../results/abstract_aligned_study/figures_extra/regression_persistence.png)

The reason lies in the data (Figure 4). In all 13 cases, no configuration regressed in two consecutive transitions. In the median case, every configuration that regressed in A→B became faster in B→C. The correlation between a configuration's runtime change in A→B and in B→C is negative in 12 of 13 cases. Regressions in this dataset behave like temporary slowdowns that get fixed, or like measurement noise around the 5% threshold. They are not persistent weaknesses of particular configurations. A fitness that rewards catching last release's regressions therefore steers the search toward configurations that are among the least likely to regress next, which explains recall below chance.

### 6.5 Where the search helps most

The size of NSGA-II's advantage depends on the case. The largest hypervolume gain over random search, +0.23, is on the case scored on v1.7.0→v1.8.0. Its training transition has only 8 regressions, so a small, targeted suite can catch them all cheaply. NSGA-II finds that suite, and random sampling rarely does. The gain is smallest, +0.03, on the case scored on v1.1.0→v1.2.0, whose training transition has 272 regressions spread across the space. There, recall can only grow by adding cost, so every method faces the same steep front. When the training transition has a single regression, one cheap configuration catches it and all methods saturate. In the 4 cases with no training regressions, the problem reduces to coverage and cost, which every method solves almost perfectly.

### 6.6 Sensitivity to the threshold

At tau = 2%, NSGA-II again beats random search on training hypervolume on all 3 sensitivity cases. The LLM seed again shows no significant difference from NSGA-II or from the matched seed. Next-release recall under the detection rule is between 0.05 and 0.11 for every method, and no seeded variant is significantly different from NSGA-II. At tau = 10%, the three training transitions have at most one regression, so the comparison is uninformative.

## 7. Earlier and supplementary studies

The repository keeps the team's earlier studies. They use different budgets, tests and protocols, so their numbers are not pooled with the final study.

- **Tuning** (`results/tuning`): population {10, 20, 40} crossed with mutation {0.0002, 0.0004, 0.0008}, three seeds on each of two pairs at 120 evaluations. Population 40 with mutation 0.0004 had the highest mean normalized hypervolume, 0.584. The tuning pairs also appear in later evaluations, so this is not held-out evidence.
- **Retrospective matrix** (`results/non_llm_main`, `results/llm_main`, `results/combined_analysis`): 14 pairs × 3 thresholds at 120 evaluations, 5,082 runs. Here the oracle optimizes and evaluates on the same transition. Seeding and interaction showed no Holm-significant advantage. The earlier seeded and interactive implementations did not share batch boundaries, so their comparison could not isolate the preference effect. The final code aligns them, and a test verifies that.
- **Budget study** (`results/budget_*`): three pairs, five seeds, 120/600/3000 evaluations. On v1.3.0→v1.4.0, NSGA-II hypervolume rose from 0.643 to 0.884 to 0.949. This motivated a budget near 600.
- **Matched-seed and pool-size pilots** (`results/matched_seed_study`, `results/pool_size_study`): independent model responses and larger candidate pools. No LLM-versus-baseline comparison was significant after correction. Successful API calls took 8.6–32.8 s, against about 0.2–0.3 s for one search at that budget.
- **Prospective ablation** (`results/prospective`): a historical-risk seed without an LLM. It also failed to beat NSGA-II on held-out recall, consistent with Section 6.4.

## 8. Threats to validity

**Internal validity.** The 640-evaluation budget is small relative to the search space, and the tuning used pairs that also appear in the evaluation. One cached LLM response per case is reused across all 30 seeds, so LLM conclusions are conditional on those responses and do not measure model variability. The LLM saw 128 sampled candidates rather than the full set. The size-matched control removes the confound of suite size and candidate pool, but not that of the specific sample.

**Construct validity.** A 5% threshold on noisy runtimes may count noise as regressions, which is consistent with the reversal pattern in Section 6.4. Coverage counts pairs that include always-on indicator columns, so even one configuration scores well. Cost sums measured runtimes and ignores setup and parallelism. The preference is a fixed rule, not human judgment.

**Statistical validity.** Hypervolume levels from 2-D and 3-D cases are never pooled. Related release transitions are not independent projects, so we summarize per case and report counts of significant cases rather than one pooled test.

**External validity.** The study covers one codec, one workload and one machine's measurements. Other systems may have more persistent regressions, and there history-based selection could work better.

## 9. Conclusion and future work

NSGA-II solves the formulated selection problem well. It beats random search and a coverage-greedy heuristic on every case with a 3-D front, and its fronts keep improving across generations. One LLM-proposed starting suite does not significantly improve on standard NSGA-II, and a size-matched random suite does just as well, so we find no benefit specific to the model. A midpoint preference works as designed, trading front spread for cheap, high-coverage suites. The chosen suites do not detect the next release's regressions better than chance, because in VP8 the configurations that regressed last time never regress again. Future work should replace regression history with a signal that predicts regressions, such as code-change information or a learned model of configuration sensitivity. It should also study real testers in the loop and extend the evaluation beyond VP8.

## Reproducibility

Run `python -m pytest -q tests` for the checks; there are 10 tests. `python -m experiments.build_llm_pools_from_seeds` rebuilds the pools from the cached responses, so no API key is needed. `python -m experiments.abstract_aligned_study --config experiments/abstract_aligned_main.json --output results/abstract_aligned_study/main` reruns the study, and the sensitivity configuration works the same way. `python -m experiments.analyze_abstract_aligned_study --input results/abstract_aligned_study/main --input results/abstract_aligned_study/sensitivity --output results/abstract_aligned_study/analysis` recomputes the statistics. `python -m experiments.export_final_numbers` and `python report/make_report_figures.py` regenerate the numbers and figures in this report, and `python -m experiments.live_demo` runs the live demonstration. All runs use fixed seeds. Wall-clock times vary by machine.

## References

[1] C. Kaltenecker, S. Mühlbauer, A. Grebhahn, N. Siegmund, and S. Apel, “Performance evolution of configurable software systems: an empirical study,” Empirical Software Engineering, 2023. https://doi.org/10.1007/s10664-023-10338-3

[2] K. Deb, A. Pratap, S. Agarwal, and T. Meyarivan, “A fast and elitist multiobjective genetic algorithm: NSGA-II,” IEEE Transactions on Evolutionary Computation, 2002. https://doi.org/10.1109/4235.996017

[3] C. Henard, M. Papadakis, G. Perrouin, J. Klein, and Y. Le Traon, “Multi-objective test generation for software product lines,” SPLC, 2013. https://orbilu.uni.lu/bitstream/10993/9918/1/p62-henard.pdf

[4] R. M. Hierons, M. Li, X. Liu, J. A. Parejo, S. Segura, and X. Yao, “Many-objective test suite generation for software product lines,” ACM Transactions on Software Engineering and Methodology, 2020. https://doi.org/10.1145/3361146

[5] C. Laaber, T. Yue, and S. Ali, “Evaluating search-based software microbenchmark prioritization,” 2022. https://arxiv.org/abs/2211.13525

[6] R. T. Lange, Y. Tian, and Y. Tang, “Large Language Models As Evolution Strategies,” 2024. https://arxiv.org/abs/2402.18381
