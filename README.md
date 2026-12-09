# VP8 SBSE: Interactive LLM-Seeded NSGA-II

This repository implements the project promised in the submitted abstract: use standard NSGA-II to select VP8 configuration regression-test suites, then study whether an LLM-informed initial suite and engineer preference at a Pareto review improve the results.

## Final submission artifacts

- **Report:** [`report/VP8_Final_Report.pdf`](report/VP8_Final_Report.pdf), eight-page abstract-aligned report.
- **Slides:** [`report/VP8_Interactive_LLM_NSGA_Aligned_v6.pptx`](report/VP8_Interactive_LLM_NSGA_Aligned_v6.pptx), 12-slide deck with editable execution flow diagrams, charts, speaker notes, and a live-demo handoff.
- **Presenter guide:** [`report/presenter_guide.md`](report/presenter_guide.md), plain-English terms, slide talk track, stats and questions.
- **Report source:** [`report/report_final.md`](report/report_final.md); rebuild with `python report/build_report.py`.
- **Slide source:** [`report/build_abstract_aligned_presentation.mjs`](report/build_abstract_aligned_presentation.mjs).
- **Main study configuration:** [`experiments/abstract_aligned_main.json`](experiments/abstract_aligned_main.json).
- **Sensitivity configuration:** [`experiments/abstract_aligned_sensitivity.json`](experiments/abstract_aligned_sensitivity.json).

## Study in one view

The problem is selecting a non-empty suite of VP8 configurations. Each suite is a binary vector over the configurations eligible for that release transition. The fitness function maximizes detection (50% regression recall, 50% severity recall) and feature-value-pair coverage, while minimizing measured execution cost.

The six methods are Random Search, sampled coverage-greedy, standard NSGA-II, matched-random-seed NSGA-II, LLM-seeded NSGA-II, and interactive LLM-seeded NSGA-II. The four proposal-level methods are Random Search, coverage-greedy, standard NSGA-II, and interactive LLM-seeded NSGA-II. In the two LLM methods, one cached full-context LLM suite occupies one of 40 starting slots and the other 39 suites are random. The interactive method applies a preference after the search shows its initial Pareto front at evaluation 300. The preference changes selection, not the fitness equations.

The primary study has 13 chronological transitions, 30 paired random seeds per method and transition, and 600 complete suite fitness evaluations per run (2,340 runs). Threshold sensitivity uses 2% and 10% on three representative transitions (1,080 runs). The same cached LLM suggestion is reused across 30 stochastic runs for each transition; these do not represent 30 distinct LLM responses.

At 5%, standard NSGA-II and LLM-seeded NSGA-II did not differ significantly after Holm correction on hypervolume, IGD, held-out recall, severity recall, coverage, cost fraction or preference satisfaction. Median selected held-out recall was zero across methods. Interactive preference-guided NSGA-II increased coverage and reduced cost as intended, but did not improve recall and had lower general Pareto quality. The report gives the paired tests, effect sizes, confidence intervals and transition-level results. The result does not establish an accuracy gain or end-to-end speedup from LLM seeding.

## Project structure

```text
data/VP8/                                  VP8 dataset and source documentation
vp8sbse/                                   data, fitness, search and CLI modules
experiments/abstract_aligned_study.py      chronological holdout experiment runner
experiments/analyze_abstract_aligned_study.py analysis and charts from raw run JSON
experiments/abstract_aligned_*.json        primary and sensitivity experiment settings
results/abstract_aligned_study/main_600/   primary per-run histories (local)
results/abstract_aligned_study/sensitivity_2_10/ sensitivity per-run histories (local)
results/abstract_aligned_study/analysis/   per-run metric CSV, statistics and figures
results/abstract_aligned_study/sensitivity_analysis/ sensitivity tables and charts
results/llm_population_study/llm_pools/    cached LLM prompts, responses and validated suites
report/                                    final PDF, PPTX, sources and presenter guide
requirements.txt                           Python dependencies
.env.example                               safe API-key template
```

Per-run JSON preserves the candidate fronts and convergence history and is several gigabytes. The compact `run_metrics.csv`, transition summaries, comparison tables and charts record outcomes for all 2,340 primary searches and 1,080 sensitivity searches. To keep GitHub manageable, the large full-history JSON folders are retained locally and can be regenerated with the fixed configs and cached LLM pools.

## Setup

Use Python 3.11 or newer. From the project root:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The cached experiment pools allow reproduction without an API call. To request fresh LLM suggestions, copy `.env.example` to `.env` and set `OPENAI_API_KEY`; optionally set `OPENAI_MODEL`. The `.env` file is ignored by Git. Never commit or print the key. The stored pool used `gpt-5.6-luna`. New model responses may differ and can incur API charges.

## Reproduce the primary and sensitivity studies

The configs use the VP8 dataset and cached pools already in this repository. Existing outputs are skipped, so use a fresh output directory to reproduce a complete matrix:

```powershell
.\.venv\Scripts\python.exe -m experiments.abstract_aligned_study --config experiments/abstract_aligned_main.json --output results/abstract_aligned_study/reproduction_main
.\.venv\Scripts\python.exe -m experiments.abstract_aligned_study --config experiments/abstract_aligned_sensitivity.json --output results/abstract_aligned_study/reproduction_sensitivity
```

Regenerate per-run metrics and figures from the saved JSON histories:

```powershell
.\.venv\Scripts\python.exe -m experiments.analyze_abstract_aligned_study --input results/abstract_aligned_study/reproduction_main --output results/abstract_aligned_study/reproduction_analysis
.\.venv\Scripts\python.exe -m experiments.analyze_abstract_aligned_study --input results/abstract_aligned_study/reproduction_sensitivity --output results/abstract_aligned_study/reproduction_sensitivity_analysis
```

Outputs include `run_metrics.csv` (one row per independent search run), `transition_summary.csv`, `method_summary.csv`, paired `comparisons.csv`, convergence data, and figures. Statistics use paired Wilcoxon signed-rank tests, paired median-difference bootstrap intervals, Vargha–Delaney A12 and Holm correction. Recall is excluded when the target has no qualifying regressions.

Parameters such as population size, mutation probability, thresholds, evaluation budget, run seeds and preference profile are in the JSON configs. Do not change them for an exact reproduction. A shorter development run can use `--max-targets 1 --max-runs 6`.

## Live preference review demo

The actual interactive demo uses a real cached VP8 LLM suite and pauses at evaluation 300 to show the initial Pareto candidates. Run:

```powershell
.\.venv\Scripts\python.exe -m experiments.human_preference_demo
```

Choose a preference and cost cap when prompted. The target result is scored only after search ends and the suite is locked. A non-interactive smoke run is:

```powershell
.\.venv\Scripts\python.exe -m experiments.human_preference_demo --auto --output results/abstract_aligned_study/live_demo_smoke.json
```

The smoke run was completed successfully. It reached all 600 evaluations and printed the held-out target metrics after the search. The demo requires no fresh API call because it reuses a validated cached suggestion.

## Fitness and interpretation

For a suite S and qualifying prior regressions G, recall is `|S ∩ G| / |G|`. Severity recall weights each regression by its relative runtime increase. Detection score is their equal-weight mean. Coverage is the fraction of distinct eligible feature-value pairs represented in S. Cost is the sum of later-release measured runtimes for configurations in S. NSGA-II maximizes detection and coverage while minimizing cost. The fitness remains fixed when an engineer provides a preference; the preference only guides selection among trade-offs.

Target-release labels are unavailable to the search and are used only after locking a suite. The study is retrospective. Search wall-clock timings measure local evaluation and algorithm work, not actual VP8 codec execution, API generation latency, or end-to-end deployment time.

## Security and reproducibility

All stochastic runs use fixed search seeds 101–130. The cached LLM response is held constant within each transition; repeated runs estimate search randomness conditional on that response. Local wall-clock time varies by machine. Do not upload `.env`; it is ignored and does not appear in the Git history.



## Supplementary study of eight LLM starting suites

A separate held-out experiment compares standard NSGA-II, eight cached LLM
starting suites, a size-matched random initialization, Random Search, and
sampled coverage-greedy. It covers three VP8 release transitions and 450
searches. See the [supplementary report](report/supplementary_llm8/STUDY.md)
and [results](results/final_study/). Reproduce it with the repository's
archived full-pool responses and a fresh output directory:

```sh
python -m experiments.final_study demo --output results/llm8_demo
python -m experiments.final_study study --output results/llm8_reproduction
```
