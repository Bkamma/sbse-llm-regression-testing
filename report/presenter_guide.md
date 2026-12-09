# Presenter guide: VP8 regression-test selection with NSGA-II

The format the course asks for is a presentation of 8–12 slides, then a live run of the search, then questions. Every team member must be able to answer questions about the formulation, the code and the results.

Deck: `report/VP8_SBSE_Final_Presentation.pptx`, 12 slides. The full talk track is in each slide's speaker notes. Aim for about 1 minute per slide plus 2 minutes for the live run.

## Suggested split

| Slides | Topic | Suggested speaker |
|---|---|---|
| 1–3 | Task, data, genotype, fitness, evaluation protocol | Nishanth |
| 4–6 | Operators, landscape, novelty and controls | Bharath |
| 7 | Live run | Bharath types, Nishanth narrates |
| 8–9 | Convergence, comparison and statistics | Nishanth |
| 10–12 | Why it failed on the next release, instances, conclusions | Bharath |

Swap the split freely, but both of you should rehearse every slide. Questions go to whoever the instructor picks.

## Plain-English definitions

- **Configuration:** one combination of VP8 encoder options, for example rtQuality=1, threads=2, tokenParts=1. The dataset has 2,736 per release; we use 2,256 after removing the documented invalid rtQuality+twoPass rows.
- **Suite:** the set of configurations we choose to re-run. Encoded as a 2,256-bit string; 1 means run it.
- **Regression:** a configuration whose runtime rose by more than 5% from one release to the next.
- **Detection score D:** half recall (fraction of regressions caught) plus half severity recall (the same, weighted by how big each slowdown was).
- **Pairwise coverage Q:** the fraction of feature-value pairs, such as "rtQuality=1 together with threads_2=1", that at least one chosen configuration exercises. There are 1,077 pairs.
- **Cost C:** the summed measured runtime of the chosen configurations, in the dataset's units.
- **Pareto front:** suites that no other suite beats on all three objectives at once.
- **Hypervolume (HV):** the size of the objective-space region the front dominates. Higher is better, and it rewards both quality and spread. With the reference point 1.01, values can go slightly above 1 when a front is near-perfect.
- **A12:** the probability that a random run of method A beats a random run of method B. 0.5 means no difference; 0.97 means A almost always wins.
- **Holm correction:** adjusts p-values because we run many tests: 195 per metric, covering 13 transitions × 15 method pairs.
- **Training vs next release:** the search only sees transition A→B. We lock one suite, then score it on B→C.

## Live run (slide 7)

Before the talk, from the repo root:
```
python -m venv .venv && .venv/bin/pip install -r requirements.txt     # Windows: py -m venv .venv; .venv\Scripts\pip ...
python -m experiments.build_llm_pools_from_seeds                      # only if results/abstract_aligned_study/llm_pools is missing
python -m experiments.live_demo                                       # about 5 seconds; run it once to warm up
```
During the talk, run `python -m experiments.live_demo`. Point out:
1. The header: 2,256 configurations, 2^2256 suites, 8 training regressions.
2. The per-generation lines: HV climbs from about 0.56 to about 0.998 in 16 generations, and the front grows.
3. The two locked suites. The detection rule picks 205 configurations at 8.6% cost with training detection 1.0. On the next release it catches only 2 of 17 regressions. That leads into slide 10.
4. The same is then repeated with the LLM seed (4 configurations in slot 1). The result is very similar.

Other options: `--target v1.3.0__v1.4.0 --seed 7` runs a different instance. `python -m experiments.human_preference_demo` is the interactive version: at evaluation 320 it shows the front and asks you to choose a preference. `--auto` runs it without input.
Fallback: if anything breaks, slide 7 already shows the saved output of the same command (`results/live_demo_output.txt`), and the convergence chart is in `results/live_demo/`.

## Key numbers to know

- **Size of the study:** 6 methods × 30 seeds × 13 transitions = 2,340 runs at a 5% threshold, plus 1,080 sensitivity runs at 2% and 10%.
- **Budget:** 640 evaluations = 16 generations of 40, the same for every method.
- **Training HV:** median over the 9 transitions with training regressions. NSGA-II 0.883, random search 0.696, coverage-greedy 0.062, LLM seed 0.902, size-matched random seed 0.902, LLM + preference 0.805.
- **NSGA-II vs random:** significantly better on 9 of 9 transitions after Holm correction, median A12 0.97.
- **LLM seed vs NSGA-II:** 0 of 9 significant (A12 0.49). LLM vs size-matched seed: 0 of 9 (A12 0.53).
- **Next-release recall** (detection rule, 7–8% cost): 0 to 0.019 for all methods, against about 0.075 by chance.
- **Why:** zero configurations regressed in two consecutive transitions, across all 13. Last release's regressors get faster next time (median 100%). The correlation between consecutive changes is negative in 12 of 13 transitions.

## Likely questions and answers

**Formulation**
- *Why a bit string and not a permutation?* We select a subset; order doesn't matter in this task. A permutation would suit prioritization, which is a different problem.
- *Why these three objectives?* They are the three things a tester trades off: catching slowdowns, exercising option combinations, and test time. Detection blends recall and severity, so one huge slowdown counts more than a borderline one.
- *Why not a single weighted objective?* The weights would be arbitrary, and the landscape (slide 5) shows strong conflict between recall and cost. A Pareto front lets the tester choose afterwards.
- *What if a transition has no regressions?* D is undefined. The search then optimizes coverage and cost only, and hypervolume becomes 2-D. We never average 2-D and 3-D hypervolumes together.
- *Is there leakage from the next release?* No. Search and suite choice use only A→B. `common_genome` aligns configurations by ID, and B→C is read only in `score_holdout` after the suite is locked. `tests/test_study_protocol.py` checks the choice rules.
- *Why remove the rtQuality+twoPass rows from every release?* The dataset README says those runs were wrong from v1.4.0 on. Removing them everywhere keeps one consistent set of 2,256 configurations across all transitions.

**Algorithm and code**
- *Where is NSGA-II?* `vp8sbse/search.py`. Look at `_fronts` (non-dominated sorting), `_crowding`, `run_search` (tournament, uniform crossover, bit-flip mutation, elitist replacement, archive), and `_random_suite` (log-uniform initial sizes).
- *Where is the fitness?* `vp8sbse/fitness.py`, in `Fitness.__call__`. Coverage uses packed bit arrays, so one evaluation is fast.
- *Why is mutation so small (0.0004)?* With 2,256 bits, the textbook 1/n gives about one flip per child, and 0.0004 is close to that (0.9 flips). Bigger rates add hundreds of configurations at once and destroy small, cheap suites. The tuning grid confirmed 0.0004.
- *Why population 40 and budget 640?* Population 40 won the tuning grid. 640 is close to the 600 that an earlier budget study found practical, and 640 / 2 = 320 is a generation boundary, so all methods run identical generation schedules.
- *How do you count the budget?* Every call to the evaluator counts, including the initial population and greedy's trial additions. The tests check that NSGA-II, the seeded engine and random search use exactly 640, and that sampled greedy stays within budget.
- *How does the LLM seed get in?* `experiments/build_llm_pools_from_seeds.py` turns the cached gpt-5.6-luna responses in `seeds/` into per-transition pools. `load_llm_seed` maps the first suite into slot 1, and the other 39 suites are random.
- *What is the control?* `matched_random_suite`: a random suite with the same number of configurations as the LLM seed, drawn from the same 128 candidates the model saw. It shares the seeded engine and random stream, so the comparison is paired.
- *How is the preference applied?* After evaluation 320, within each Pareto rank, candidates are sorted by whether they are under the 10% cost cap and by 0.5·coverage + 0.5·cost saving (`_preference_score`). The objectives themselves don't change.

**Results**
- *Did the search succeed?* On the problem we formulated, yes. It is clearly and consistently better than random search and greedy, and its fronts keep improving across generations.
- *Did the LLM help?* Not significantly on any transition. The size-matched random seed does just as well, so any small edge comes from injecting a small suite, not from the model's choice. Also, each transition uses one cached response, so we can't speak to the model's variability.
- *Why is next-release recall so low, and below chance?* In this dataset, regressions never repeat. Configurations that regressed last time almost always get faster next time, so optimizing for last release's regressions points the search at the wrong configurations. Slide 10 shows this.
- *Then is the project a failure?* The optimizer works. What we learned is that regression history is not a predictive signal for VP8. A practical tool would need a different signal, for example code-change information or a learned model.
- *Why does the preference variant have lower HV?* By design. After the midpoint it focuses on cheap suites instead of spreading out the front. In return it picks higher-coverage suites under the cap (higher by A12 on all 13 transitions, significant on 3).
- *Which statistical tests?* Mann–Whitney U for independent methods, and Wilcoxon signed-rank for the three seeded variants that share a random stream. A12 for effect size. Holm correction across 195 tests per metric.
- *Why do some HV values exceed 1?* Because the reference point is 1.01 in each dimension. When a transition has no or almost no regressions, the problem is nearly trivial and fronts sit next to the ideal point.
- *What would you do with more time?* Use a predictive objective instead of history, test several independent LLM responses per transition, run a real study with testers, and add more systems than VP8.
