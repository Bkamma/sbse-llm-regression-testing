# Presenter guide: Interactive LLM-Seeded NSGA-II for VP8

## The one-minute story

We need to choose which VP8 configurations to run after a software release. There are thousands of configurations and far too many possible test suites to check manually. We use NSGA-II to search for suites that catch past slowdowns, cover feature combinations and cost less to run. Our proposal adds two things: an LLM suggests a starting suite from historical configuration data, and an engineer reviews the first Pareto front and guides the second half of the search. We tested this on 13 release transitions, 30 paired searches per method per transition, with the same 600 suite evaluations. The LLM seed did not reliably improve held-out regression recall over ordinary NSGA-II. The engineer preference did what it was designed to do: it shifted results toward more coverage and lower cost, while recall stayed unchanged. That is a useful result, even though it is not an accuracy win.

## Slide-by-slide talk track

1. **Title:** This is the idea in the submitted abstract. NSGA-II is the foundation; LLM initialization and engineer review are the proposed extension.
2. **Why search:** Each valid setting is a configuration. A suite is a set of configurations. With n configurations there are 2ⁿ−1 non-empty suites, so we need search rather than manual enumeration.
3. **Fitness:** A suite is a row of zeroes and ones. We maximize detection and feature-pair coverage, and minimize measured execution cost. Detection is half recall and half severity recall.
4. **NSGA-II flow:** Start with 40 suites. Score them, rank them, select parents, mix and mutate the bits, then keep a diverse set. Stop at 600 complete suite evaluations. An evaluation is not an iteration or a single configuration edit.
5. **Landscape:** Many suites have similar scores, and adding a test can improve coverage or detection while increasing cost. NSGA-II keeps multiple trade-offs for an engineer.
6. **Fair comparison:** The four proposal methods are Random Search, coverage-greedy, standard NSGA-II and interactive LLM-seeded NSGA-II. Matched-random-seed and no-review LLM runs are controls to isolate seed and review effects. All use the same objective budget and data conditions.
7. **LLM seeding:** The model sees eligible configuration context and earlier historical data, not target-release results. One LLM suite enters a population of 40; the other 39 are random. The same cached LLM response is reused across the 30 stochastic runs.
8. **Engineer review:** At evaluation 300, we show the initial Pareto menu. The engineer chooses what trade-off to favor. Search resumes for 300 more evaluations. The fitness equations do not change; the preference changes which candidates are favored.
9. **Convergence:** This chart follows the three training objectives during search. It is not held-out recall. Target-release data is used after the suite is locked.
10. **Results:** The typical selected held-out recall is zero for every method. LLM seeding and standard NSGA-II have close results and no statistically significant differences. Coverage is around 0.97, but coverage is not the same as detecting a regression.
11. **Why transitions matter:** Results vary because some transitions have no regressions at the threshold and others have only one or a few. Preference-guided search raises coverage and lowers cost, but does not raise recall. The live human choice is a demonstration; the repeated experiments use a fixed preference proxy.
12. **Conclusion/demo:** We tested the submitted idea and did not force a positive result. The current evidence supports the interaction as a way to select a cost-coverage trade-off, not as a way to improve regression accuracy or end-to-end speed.

## Key terms in everyday language

- **Software configuration:** One valid combination of VP8 feature settings.
- **Test suite:** The set of configurations selected to run.
- **Search space:** Every possible non-empty set of configurations.
- **Genotype / representation:** The computer's encoding of a candidate. Here, one bit per eligible configuration: 1 includes it and 0 leaves it out.
- **Fitness / objective:** A number that scores what a suite achieves. We have three objectives, not one overall grade.
- **Regression:** A configuration runs more slowly in the later version than in the earlier one by more than the threshold.
- **Recall:** Out of all known regressions in the evaluation transition, what fraction are in the chosen suite? Higher means more regressions detected.
- **Severity recall:** The fraction of total measured slowdown captured; larger regressions contribute more weight.
- **Feature-pair coverage:** The fraction of distinct pairs of feature values represented in the suite. Broad coverage does not guarantee regression detection.
- **Execution cost:** The sum of measured runtimes for the selected configurations, in the dataset's runtime units.
- **Pareto front:** A menu of suites where improving one objective requires giving something up on another.
- **NSGA-II:** A genetic search that ranks suites by Pareto quality and keeps a diverse set of strong alternatives.
- **Mutation / crossover:** Mutation flips some inclusion bits; crossover combines parts of two suites.
- **Evaluation budget:** How many complete suites can be scored. 600 means 600 suite scores, not 600 generations or edits.
- **Release transition:** One move between consecutive measured software releases, such as v1.3.0 to v1.4.0.
- **30 stochastic runs:** Each method is repeated 30 times with different random seeds for each transition. It does not mean 30 different LLM answers.
- **Held-out result:** Target-release outcome kept hidden while search runs and used only after locking a suite.
- **Preference proxy:** A saved rule representing balanced coverage and cost under a 10% cost cap. It makes runs repeatable; it is not a validated model of all engineers.
- **Hypervolume (HV):** A summary of how much useful objective space a method's Pareto front covers. Higher is better.
- **IGD:** Average distance from a reference Pareto front to the method's front. Lower is better.
- **Wilcoxon signed-rank test:** A paired, non-parametric test asking whether the differences between two methods are consistently away from zero.
- **p-value:** How surprising the observed differences would be if there were no systematic difference. A high p-value does not prove the methods are identical.
- **Holm correction:** A conservative adjustment for testing many comparisons, reducing false discoveries.
- **A12 effect size:** The chance that a randomly selected result from one method beats a randomly selected result from another, with cost/IGD direction reversed so lower counts as better.

## What we held fixed and what changed

**Held fixed:** eligible configurations for a transition, dataset cleaning, fitness definitions, 40-member population, 600 objective evaluations, threshold, NSGA-II operators, and paired random seed. Target outcomes were withheld during search.

**Changed:** baseline search method, initial suite source, and whether a preference was introduced at the halfway Pareto review. The LLM-seeded and interactive methods use one fixed cached LLM suite plus 39 random suites. The interactive method changes the post-review selection preference, not the fitness values.

## Statistics to explain

The primary comparison pairs runs with the same transition and seed. At 5%, 390 paired results are available for metrics such as HV and coverage. Recall has 270 valid pairs because only 9 of the 13 target transitions have at least one qualifying regression; recall is undefined for the other four. The NSGA-II vs LLM-seeded comparison was not significant after Holm correction for recall, severity, coverage, cost, HV, IGD or preference satisfaction. A12 values were close to 0.5. This supports “no reliable difference found,” not “the methods are proven equal.”

The interactive policy did differ from ordinary NSGA-II: median transition-level coverage rose from 0.969 to 0.978, cost fraction fell from 0.00527 to 0.00484, and preference satisfaction rose from 0.958 to 0.965; these differences remained significant after Holm adjustment. HV and IGD were worse because the policy traded general Pareto quality for the stated preference. Recall and severity recall did not improve. This is the cleanest explanation of human review's effect.

## Live run

Run in PowerShell from the repository root:

```powershell
.\.venv\Scripts\python.exe -m experiments.human_preference_demo
```

At evaluation 300, present the candidates and ask the engineer to choose the stated balance or another priority, then enter a cost cap. The actual script scores the target only after the suite is locked. For a non-interactive check, use:

```powershell
.\.venv\Scripts\python.exe -m experiments.human_preference_demo --auto --output results/abstract_aligned_study/live_demo_smoke.json
```

The demo smoke run completed on v1.2.0→v1.3.0 training and v1.3.0→v1.4.0 target. It reached all 600 evaluations and printed its retrospective target score only after search.

## Likely questions

**Why did standard NSGA-II do as well as LLM-seeded NSGA-II?** The random population has 40 diverse starting suites, and evolutionary search explores the same broad space. The LLM contributes only one candidate, based on historical configuration data, and the future transition may not repeat the same regressions. In the paired results, the LLM seed did not reliably beat a matched random seed.

**Did NSGA-II improve the LLM seed or corrupt it?** It evolved the full population from the seed and random companions. We record the initial LLM suite separately and compare final results. The whole LLM-seeded method was not significantly better than the matched random-seed control; this study does not show a dependable net improvement from the seed.

**Does the engineer change fitness?** No. Fitness says what gets measured: detection, coverage, cost. The engineer chooses which non-dominated trade-off to favor. A future project could define different objectives, but this experiment kept them fixed.

**Why is recall zero so often?** Regression configurations are sparse and change from transition to transition. Training history does not reliably identify which future configurations will slow down. A high coverage score can still miss those few regressions.

**Does the LLM make the process faster?** The local search used about the same time for standard and LLM-seeded NSGA-II. The cached pool-generation call is outside that timing. We cannot claim end-to-end speedup; a fair deployment-time study must include LLM latency and retries.

**Does a non-significant p-value prove equality?** No. It means the study did not find a reliable difference under this design. A12 and confidence intervals show practical magnitude and uncertainty.

**What is the main limitation?** Only one cached model response per transition, one software system, and retrospective dataset outcomes. We cannot generalize model-response variability or actual future-release detection from this alone.
