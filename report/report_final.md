# Interactive LLM-Seeded NSGA-II for VP8 Configuration Regression Testing

**Nishanth Patri and Bharath Kamma**  
Search-Based Software Engineering project · 8 December 2026

## Abstract

This project studies regression-test suite selection for configurable VP8 software and follows the central contribution promised in the submitted proposal: an engineer reviews an initial Pareto front and guides an LLM-seeded NSGA-II search. Standard NSGA-II and a carefully defined fitness function form the study foundation; LLM initialization and preference-guided continuation are the novelty. A suite is a non-empty binary vector over the eligible VP8 configurations. Search maximizes a composite regression-detection score and feature-value-pair coverage while minimizing measured execution cost. We evaluate six conditions, including the four proposal methods plus matched-random-seed and no-review controls, over 13 chronological release transitions, 30 paired stochastic runs per method and transition, and a common 600-objective-evaluation budget. A cached, full-context LLM suggestion supplies one member of a 40-suite starting population; the remaining 39 are random. The engineer-preference condition applies its preference at the midpoint. Across the 5% primary threshold, LLM-seeded NSGA-II did not significantly outperform standard NSGA-II in hypervolume, IGD, held-out coverage, held-out recall, severity recall, cost, or preference satisfaction after Holm correction. Median selected held-out recall was zero for every method. This is evidence against a reliable recall gain in this design, not evidence that the abstract's hybrid idea is invalid. It also shows why the engineer's Pareto review matters: it is a decision policy over fixed objectives and does not change the fitness function. The full run histories, cached LLM pools, analysis and scripts are retained in the repository.

## 1. Motivation and proposal alignment

A configurable system can have thousands of valid configurations, each combining feature choices. Running every configuration after every change can be expensive. Choosing a small suite manually is difficult because tests overlap in the feature interactions they exercise, and the configurations that expose past regressions may differ from those that provide broad feature coverage at low execution cost.

The submitted proposal promised an **interactive LLM-seeded NSGA-II for VP8 configuration regression testing**. It proposed learning from historical measurements, presenting an initial Pareto front to an engineer, accepting a testing-time trade-off, and continuing search under that preference. It also promised standard algorithms as controls, equal evaluation budgets, independent runs, hypervolume and IGD, threshold sensitivity, and preference attainment. The professor's emphasis on mainstream NSGA-II and a rigorous self-defined fitness function is reflected in the first half of this study: formulation, operators, landscape and controlled baseline results. The second half evaluates the proposal's LLM seed and review contribution.

The main question is therefore: **does the history-informed initialization and engineer-preference continuation help the standard search find better VP8 suites under a fixed evaluation budget?** We do not assume that it does. The study reports the observed result, including null or adverse outcomes.

## 2. Related work and the gap

Kaltenecker et al. [1] analyze how performance changes as configurable software evolves, including the VP8 measurements used here. Their work motivates regression testing based on historical performance, but does not evaluate an interactive LLM-seeded NSGA-II suite selector. Feature-interaction testing provides a second foundation: Henard et al. [3] use similarity and t-wise reasoning to generate and prioritize configurations for software product lines. Pair coverage is a meaningful structural objective, but pairwise coverage alone does not predict which configurations will regress after a specific change.

NSGA-II, introduced by Deb et al. [2], is an established multi-objective evolutionary algorithm for retaining non-dominated alternatives. We use it as the mainstream search baseline and construct the representation, objectives and operators for this VP8 task. Recent LLM-plus-evolutionary work such as EvoGPT [4] combines language-model test generation with genetic optimization, but focuses on robust unit-test generation rather than selecting measured configurable-system tests across release transitions. The gap motivating this project is a controlled study of a historical-data-informed LLM seed plus an engineer review of the Pareto front for VP8 configuration regression testing, while keeping the fitness definition and NSGA-II engine explicit and testable.
## 3. Dataset and chronological evaluation

We use the public VP8 performance-evolution dataset [1]. It provides configuration feature values and measured execution performance across releases. A transition is an adjacent source and target release pair. The search receives eligible configuration identity, feature values and the earlier (training) release's measurements. It does not receive target-release regression labels or target performance values while searching. Once a suite is locked, it is scored against the later release as a retrospective holdout. This simulates how historical engineering knowledge could inform test selection while keeping the evaluation outcome separate.

The dataset includes 13 usable chronological transitions after cleaning. Configuration rows are joined by configuration identity and only consistently represented, valid configurations are eligible. The known `rtQuality=1` and `twoPass=1` measurement discrepancy is excluded consistently. For every target transition, the effective search vector is defined over that transition's eligible intersection; the proposal described the full encoding as 2,736 bits, while data cleaning can make the number of eligible bits smaller. The per-transition manifest records the exact count. Search operates over suites, not by altering all configurations as one indivisible action.

The historical LLM pool was generated using the `gpt-5.6-luna` model and cached for repeatability. The selected seed is the first newly generated suggestion from the full eligible feature/configuration context (not the older 128-configuration-limited suggestion). One suggestion occupies one of 40 initial NSGA-II slots, and the other 39 slots are random. The model pool is fixed per transition: the 30 repetitions estimate the variability of stochastic search conditional on that cached suggestion, not the variability of repeated LLM responses. The source code repository was not included in the LLM prompt; the model had dataset and configuration context, so this work does not claim code-aware source inspection.

## 4. Search-space representation and fitness

Let an instance contain n eligible configurations. A candidate test suite is a binary vector x in {0,1}^n, with x_i=1 when configuration i is included. The all-zero vector is invalid. The possible non-empty suites number 2^n - 1, which makes exhaustive enumeration impractical even for a modest n.

For configuration i, let t_old,i and t_new,i be its earlier and later measured runtimes. Define relative change r_i = t_new,i/t_old,i - 1. At threshold tau, configuration i is a regression when r_i > tau. The primary threshold is 5%; sensitivity thresholds are 2% and 10%.

For a suite S:

- **Regression recall:** R(S) = |S intersect G| / |G|, where G is the set of qualifying training-release regressions. It is undefined if G is empty.
- **Severity recall:** W(S) = sum over i in S intersect G of r_i, divided by sum over i in G of r_i. This gives more weight to larger slowdowns and is undefined when there are no qualifying regressions.
- **Detection score:** D(S) = 0.5 R(S) + 0.5 W(S). This combines finding more regressed configurations with finding more severe regressions.
- **Feature-pair coverage:** Q(S) is the fraction of distinct eligible feature-value pairs represented by at least one selected configuration. Feature values are categorical/binary levels as encoded by the VP8 data.
- **Execution cost:** C(S) = sum over selected configurations of their later-release measured runtime. It is minimized.

NSGA-II maximizes D and Q and minimizes C. If training has no qualifying regression, detection is unavailable; that instance still contributes the two meaningful objectives Q and C, and recall comparisons are excluded. Severity is also reported as a separate outcome. This three-objective formulation makes the engineering trade-off visible rather than hiding it in a single weighted score. At the 5% threshold, 9 of 13 target transitions have qualifying held-out regressions; the remaining transitions cannot inform recall on the target.

The target metrics are retrospective outcome measures. Future target regressions are unknown at selection time. An operational system would need to use only training and change-context information, then measure actual recall after the release. We do not present held-out recall as an available pre-release signal.

## 5. Standard NSGA-II and search landscape

NSGA-II [2] ranks candidate suites by non-dominance. A solution is non-dominated when no other solution is at least as good on every objective and strictly better on one. Crowding distance favors spread across each front, preserving alternatives for engineers who value different trade-offs. Tournament selection uses rank and crowding distance. Uniform crossover exchanges suite bits between parents, and bit-flip mutation changes selected configuration memberships. The offspring and parent populations are combined, ranked, and truncated to the next population. Empty suites are repaired or rejected. The initial population counts toward the evaluation budget.

The landscape is rugged and highly degenerate. Many subsets share the same or nearly the same feature coverage; suites differ in detection overlap and runtime; and one additional configuration may improve coverage or detection while increasing cost. Regression labels are sparse, and a large number of subsets miss all regressions. The three objectives conflict, so a single scalar optimum is not the right output. NSGA-II is suitable because it retains a diverse Pareto set and is a mainstream, interpretable multi-objective evolutionary baseline.

The main settings are population size 40, mutation rate 0.0004, and 600 objective evaluations, including initial population evaluation. Population size and mutation rate were selected in earlier exploratory tuning runs; the 600 budget was chosen after 120/600/3000 pilot comparisons showed 120 too small for the front to develop while 3,000 materially increased execution without being necessary for the final controlled study. All six methods use the same 600 evaluation budget. The sampled coverage-greedy baseline evaluates a fixed candidate sample per move and is not an exhaustive combinatorial greedy oracle.

## 6. Conditions and experimental design

We use the following six conditions. The proposal's core contrast is emphasized in bold.

- Random Search: generates valid random suites and retains the non-dominated archive.
- Coverage-greedy: a sampled greedy baseline that adds configurations using coverage gain and cost.
- **Standard NSGA-II:** random initialization and the standard operators above.
- Matched-random-seed NSGA-II: the same NSGA-II engine and seed position, but a random first suite; this isolates effects attributable to the specific LLM suite.
- **LLM-seeded NSGA-II:** one cached LLM suite plus 39 random suites; no preference feedback.
- **Interactive LLM-seeded NSGA-II:** same initialization, with a preference applied after the midpoint Pareto checkpoint.

We run 30 fixed stochastic seeds (101–130) for each method and each of 13 transitions at the primary 5% threshold: 2,340 primary runs. At 2% and 10%, we run 30 seeds across three designated early, middle and late transitions for all six methods: 1,080 sensitivity runs. Each search is given 600 objective evaluations. It is not 600 iterations or 600 individual configuration edits: it is 600 complete candidate-suite fitness evaluations. An evolutionary generation evaluates a batch of offspring, so generations are fewer than evaluations divided by the population size, depending on initialization and checkpoint details.

The preference condition pauses after half of the evaluation budget, displays representative Pareto candidates, and then changes the survivor/parent selection policy for the remaining search. The fixed repeated-run profile is a 10% maximum cost relative to the full training suite and an equal 50/50 preference weighting for feature coverage and low cost; regression and severity weights are zero in this preference policy. The fitness objectives remain unchanged. A live engineer may choose another preference during the presentation. Automated repetitions use a saved profile because asking different human reviewers would create an uncontrolled human-subject experiment. The repeated profile is a preference proxy, not evidence of user preference validity.

## 7. Measures and statistics

We report held-out recall, severity recall, feature-pair coverage and cost fraction (suite cost divided by full-suite cost), plus training-front hypervolume (HV), inverted generational distance (IGD), search wall-clock time and preference satisfaction. HV uses fixed normalization and a 1.01 reference point in each minimization dimension; transitions with undefined detection use a two-dimensional coverage-cost HV. IGD measures average distance from points on a pooled non-dominated reference front to the run's front; lower is better. Equal transition weighting is used for descriptive transition summaries.

Run seeds are paired across methods within each transition. The main inferential tests are two-sided Wilcoxon signed-rank tests over matched transition/seed observations, with paired median-difference bootstrap confidence intervals, Vargha–Delaney A12, and Holm correction within threshold-by-metric families. A12 is interpreted in the stated direction; for cost and IGD, lower values are favorable. We report the number of valid pairs because recall is undefined for transitions with no target regressions. Statistical significance is not treated as practical importance, and practical magnitude is read alongside confidence intervals and per-transition plots.

## 8. Results

### Main comparison

At the 5% threshold, the median across transition-level medians of selected held-out recall is 0 for all six methods. This means the typical selected suite missed every qualifying target regression on a transition. It does not mean every run had zero recall: some runs and transitions detected regressions, but outcomes were sparse and highly transition-dependent. Median held-out severity recall is likewise zero. The dataset's training labels therefore provided only a weak predictor of which later-release configurations regressed, and a preference favoring coverage and cost does not directly favor recall.

Standard NSGA-II's median transition-level held-out feature-pair coverage was 0.969 and its median cost fraction was 0.0053. LLM-seeded NSGA-II had 0.970 coverage and 0.0052 cost fraction. These are practically very close. Across 390 matched transition/seed pairs, the standard-vs-LLM-seeded contrast was not significant after Holm correction for HV (paired median difference 0.000026; adjusted p=0.872), IGD (A12 0.486; adjusted p=0.536), held-out recall (270 valid pairs; adjusted p=1.000), severity recall (270 valid pairs; adjusted p=1.000), coverage (adjusted p=1.000), cost fraction (adjusted p=1.000), or preference satisfaction (adjusted p=1.000). The confidence intervals for the paired median differences include zero. The data do not establish that LLM initialization improves or harms standard NSGA-II overall. For the standard NSGA-II versus LLM-seeded contrast, A12 was 0.500 for HV (raw p=0.291; Holm p=0.872), 0.486 for IGD (p=0.268; Holm p=0.536), 0.499 for recall (p=0.757; Holm p=1.000), 0.502 for coverage (p=0.704; Holm p=1.000), and 0.491 for cost (p=0.500; Holm p=1.000). By contrast, the interactive preference policy has a clear, expected trade-off against standard NSGA-II: median transition-level coverage rises from 0.969 to 0.978, median cost fraction falls from 0.00527 to 0.00484, and preference satisfaction rises from 0.958 to 0.965. Paired tests show these differences are statistically significant after Holm correction (adjusted p < 0.001). General front quality is lower under the preference policy (HV 0.860 vs 0.900; IGD 0.0289 vs 0.0191; adjusted p < 0.001 for both), while held-out recall and severity recall remain unchanged at a zero median (adjusted p=1.000). This is the human-review contribution: it changes which coverage-cost compromise the search favors, not the regression fitness equation, and it does not improve target recall in this experiment. For the standard-versus-interactive comparison, A12 in the standard-first direction was 0.578 for HV, 0.630 for IGD, 0.310 for coverage, 0.379 for cost and 0.170 for preference satisfaction (all Holm p<0.001); recall A12 was 0.513 with Holm p=1.000.

LLM-seeded NSGA-II's median training-front HV was 0.949 compared with 0.900 for standard NSGA-II, while standard NSGA-II had slightly lower median IGD (0.0191 compared with 0.0212). These descriptive summaries do not override the paired tests. HV and IGD capture how well a run approximates a front, not whether the preference-selected suite catches future regressions. High feature coverage near 1.0 is also not proof of high regression recall.

![](../results/abstract_aligned_study/analysis/figures/objective_convergence.png)

### Initial LLM suite, evolution and preference

The run records score the initial LLM suite on both the training transition and the locked target transition before NSGA-II runs. This allows the study to ask whether evolution improves the seed rather than merely comparing final methods. Across the 13 transitions, the typical initial LLM suite had 0 target recall, 0.726 feature-pair coverage, and cost equal to about 1.55% of the full training suite. After evolution, LLM-seeded NSGA-II had typical held-out coverage of 0.970 and cost fraction of 0.00521, while the median selected recall remained zero. In simple terms, NSGA-II improved the seed on coverage and cost (0.726 to 0.970 coverage; 1.55% to 0.52% cost), but it did not improve its typical held-out regression recall. The cached full-pool suggestion is not automatically a good test suite: its coverage and cost vary by transition, and the LLM had no access to target regression labels. LLM-seeded NSGA-II is not better than matched-random-seed NSGA-II in the paired outcomes, which means this particular seed did not demonstrate reliable added value over an equally sized random initial population.

Interactive continuation is the proposal's distinctive mechanism. Its saved review front is shown below. A preference changes which solutions are favored during continuation and later selected; it does not rewrite D, Q or C. Thus, the balanced coverage/cost choice affects the final selected outcome by design. It should be explained as an engineer making a decision among objective trade-offs, not as the engineer changing what counts as regression fitness.

![Midpoint Pareto front and preference-guided continuation](../results/abstract_aligned_study/analysis/figures/midpoint_preference_example.png)

### Transition and threshold analysis

Results vary by transition. Some transitions contain very few regressions or none at the chosen threshold, so a single missed configuration has a large effect on recall. Other transitions have more regression cases and offer more opportunity for training history to transfer. This variation is visible in the transition comparison figure. It is a key reason that one average cannot tell the story.

![Held-out objective outcomes by method](../results/abstract_aligned_study/analysis/figures/heldout_metric_distributions.png)

![Method outcomes across the 13 transitions](../results/abstract_aligned_study/analysis/figures/transition_case_comparison.png)

Sensitivity runs use 2% and 10% regression thresholds on three representative transitions. At 2%, paired tests still show no reliable LLM-seed advantage (Holm-adjusted p=1.000 for held-out recall, 0.803 for hypervolume, and 0.854 for IGD). At 10%, none of the three selected target transitions has a qualifying held-out regression, so recall cannot be compared at that threshold. A lower threshold counts more small runtime differences, while a higher threshold leaves fewer cases; both changes affect what “regression” means. The sensitivity tables are generated from the raw files under `results/abstract_aligned_study/sensitivity_analysis/`. Threshold choice changes the measured task and must therefore be reported rather than selected after looking for a favorable result.

Search wall time is local fitness/search computation and excludes LLM pool generation and actual codec execution. The median NSGA-II run time is around 0.43 seconds in this local environment; random search is around 0.18 seconds. The LLM API pool was generated in advance and cached, so LLM latency is not part of those search timings. This study therefore does not show that LLM seeding reduces end-to-end processing time. A deployment comparison would need to include API latency, retries, prompt preparation and cache policy.

## 9. Interpretation and novelty

The result does not support the claim that an LLM seed improves VP8 regression recall in this implementation. Standard NSGA-II performs well because its 40 random suites explore diverse regions and its Pareto selection preserves coverage-cost alternatives. The LLM contributes one suite to that population; the representation is already broad, and the seed is selected from historical feature/configuration context rather than a learned predictor trained on many independent release transitions. If the seed is only average or has high cost, the evolutionary operators can remove its influence. If it is useful, the Pareto archive may retain its useful descendants. The matched-random-seed control tests whether any difference comes from the LLM suggestion or simply from reserving a first-suite slot.

Novelty is the end-to-end application of the proposed interaction pattern to VP8's measured configuration history, with a formal three-objective fitness, chronological held-out outcomes, a saved Pareto review point, and preference-guided continuation. The project also makes a useful negative result reproducible. It is not a human-subject study and does not claim a new NSGA-II operator. It shows how an LLM can be placed at the engineer decision point while keeping the objective definitions fixed.

## 10. Threats to validity

**Internal validity:** only one cached LLM response per transition was used in the primary comparison, so the results cannot estimate variability across model generations. Configuration cleaning and runtime measurements can affect both labels and costs. Search randomness is addressed with 30 paired seeds, but several transitions share the same software history and are not independent projects.

**Construct validity:** runtime increase is used as the regression label; a 2%, 5% or 10% threshold is a practical definition, not a universal notion of a defect. Feature-pair coverage is a proxy for interaction coverage and does not guarantee that a regression is detected. The balanced preference proxy is not a validated model of all engineers' trade-offs.

**External validity:** this is one configurable system, one dataset, one LLM model family and one cached pool design. It does not prove how LLM seeding performs on other projects, future code changes, or actual test execution. The LLM prompt uses configuration and historical dataset context, not the source repository.

**Conclusion validity:** 30 stochastic runs per transition support within-instance comparisons, but recall denominators can be small and many observations tie at zero. Holm correction is conservative, and null significance is not proof of equivalence. Confidence intervals, effect sizes and transition-level plots are therefore reported alongside p-values.

## 11. Conclusion

The project delivers the proposal's core study: mainstream NSGA-II with a rigorous fitness formulation, followed by a controlled investigation of an LLM seed and an engineer preference applied after Pareto review. On 13 VP8 transitions with 30 paired searches per method and equal 600-evaluation budgets, the study found no statistically reliable overall improvement from the LLM seed, and the typical selected held-out recall was zero across methods. The interactive profile changes which coverage-cost trade-off is preferred, but does not change the underlying fitness function. No end-to-end speed advantage is demonstrated.

The measured conclusion is that the interactive approach was implemented and evaluated, but this dataset and one cached suggestion per transition do not establish an accuracy gain. Follow-up work should vary LLM responses, use richer change context, and test another configurable system.

## References

[1] C. Kaltenecker, S. Mühlbauer, A. Grebhahn, N. Siegmund, and S. Apel. “Performance evolution of configurable software systems: an empirical study.” *Empirical Software Engineering*, 28, 152, 2023. DOI: 10.1007/s10664-023-10338-3.

[2] K. Deb, A. Pratap, S. Agarwal, and T. Meyarivan. “A fast and elitist multiobjective genetic algorithm: NSGA-II.” *IEEE Transactions on Evolutionary Computation*, 6(2), 182–197, 2002. DOI: 10.1109/4235.996017.

[3] C. Henard, M. Papadakis, G. Perrouin, J. Klein, P. Heymans, and Y. Le Traon. “Bypassing the combinatorial explosion: using similarity to generate and prioritize t-wise test configurations for software product lines.” *IEEE Transactions on Software Engineering*, 2015. DOI: 10.1109/TSE.2014.2327020.

[4] “EvoGPT: Enhancing Test Suite Robustness via LLM-Based Generation and Genetic Optimization.” arXiv:2505.12424, 2025. This recent preprint studies LLM test generation with genetic optimization for a different task and is background motivation, not a direct VP8 regression-selection baseline.






