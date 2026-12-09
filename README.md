# VP8 SBSE: which configurations to retest after a release

This repository selects VP8 encoder configurations for regression testing with multi-objective search (NSGA-II). It evaluates the selection chronologically: each search sees only the previous release transition, and the chosen suite is locked and then scored on the next transition. Following instructor feedback, standard NSGA-II is the main method. LLM seeding is a separate, controlled comparison: one gpt-5.6-luna suite in the initial population, against a size-matched random suite drawn from the same candidates.

## Final submission files

| What | File |
|---|---|
| Report (PDF, 8 pages) | [`report/VP8_Final_Report.pdf`](report/VP8_Final_Report.pdf), built from [`report/report_final.md`](report/report_final.md) by `python report/build_report.py` |
| Slides (12, with speaker notes) | [`report/VP8_SBSE_Final_Presentation.pptx`](report/VP8_SBSE_Final_Presentation.pptx), PDF preview next to it, built by `report/deck/` |
| Presenter guide (split, live-run steps, Q&A) | [`report/presenter_guide.md`](report/presenter_guide.md) |
| Live search run | `python -m experiments.live_demo` (about 5 s); saved output in `results/live_demo_output.txt` |
| Main study results | `results/abstract_aligned_study/` (raw runs, analysis tables, figures, `final_numbers.json`) |

The other `report/VP8_Project_Presentation*.pptx` files and `report/report_draft.md` are earlier drafts, kept for history.

## Main result

- **Size of the study:** 6 methods × 30 seeds × 13 chronological transitions = 2,340 runs at a 5% regression threshold, with the same 640-evaluation budget for every method. A sensitivity study at 2% and 10% adds 1,080 runs.
- **NSGA-II works on the formulated problem.** Median training hypervolume over the 9 transitions with training regressions is 0.883, against 0.696 for random search and 0.062 for coverage-greedy. NSGA-II is better on 9 of 9 transitions after Holm correction (median A12 0.97).
- **LLM seeding gives no significant gain.** It is better than plain NSGA-II on 0 of 9 transitions, and a size-matched random seed performs the same (0.902 vs 0.902).
- **The midpoint preference works as designed.** It lowers front spread and picks higher-coverage suites under the 10% cost cap.
- **Chosen suites don't carry over to the next release.** Next-release recall is at or below chance for every method. The reason: in VP8, no configuration regressed in two consecutive transitions, and last release's regressors almost always got faster.

## Setup

Python 3.11 or newer.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt          # Windows: py -m venv .venv ; .venv\Scripts\pip install -r requirements.txt
.venv/bin/pip install pytest && .venv/bin/python -m pytest -q tests   # 10 tests
```

No API key is needed. The LLM responses are cached in `seeds/`, and `results/abstract_aligned_study/llm_pools/` is rebuilt from them with `python -m experiments.build_llm_pools_from_seeds`. Only `python -m vp8sbse seed` calls the OpenAI API: copy `.env.example` to `.env` and set `OPENAI_API_KEY`. Never commit `.env`.

## Reproduce the main study

```bash
python -m experiments.build_llm_pools_from_seeds
python -m experiments.abstract_aligned_study --config experiments/abstract_aligned_main.json --output results/abstract_aligned_study/main
python -m experiments.abstract_aligned_study --config experiments/abstract_aligned_sensitivity.json --output results/abstract_aligned_study/sensitivity
python -m experiments.slim_runs results/abstract_aligned_study/main results/abstract_aligned_study/sensitivity
python -m experiments.analyze_abstract_aligned_study --input results/abstract_aligned_study/main --input results/abstract_aligned_study/sensitivity --output results/abstract_aligned_study/analysis
python -m experiments.export_final_numbers
python -m experiments.plot_landscape
python report/make_report_figures.py && python report/build_report.py
cd report/deck && npm install && python export_deck_data.py && node build_deck.js
```

The committed deck is final. Rebuilding it without the optional `PPTX_SKILL` theme step uses Office's default colours.

- **Runtime:** the study takes about 0.6–2 s per run, about 40 minutes on 8 cores. `--only-targets <pair> ...` splits the work across parallel workers, and finished run files are skipped. The analysis streams the run files, uses about 250 MB of memory, and takes about 30 minutes.
- **Disk:** raw runs are written at about 1.5 MB each. `slim_runs` drops only the suite lists inside history snapshots (5.3 GB → 0.8 GB), keeping every objective value and held-out score.
- **Determinism:** all searches are seeded and give the same results on rerun. Wall-clock times vary.

## Formulation in one paragraph

A suite is a bit vector over the 2,256 eligible configurations. The rtQuality=1 & twoPass=1 rows, which the dataset documents as invalid from v1.4.0 on, are removed from every release. NSGA-II maximizes the detection score D = (recall + severity recall)/2 of >5% runtime regressions, maximizes pairwise feature-value coverage Q, and minimizes summed runtime C. Settings: population 40, binary tournament, uniform crossover, bit-flip mutation 0.0004, elitist replacement, 640 evaluations. One suite is chosen from the final front under a 10% cost cap, by the coverage+cost preference or by training detection, and is then scored on the next transition. Full details are in the report.

## Project structure

```text
data/VP8/                         VP8 dataset and its documentation
vp8sbse/                          data loading, fitness, NSGA-II and baseline search, CLI (python -m vp8sbse --help)
experiments/abstract_aligned_*    main study runner, configs and analysis (final study)
experiments/live_demo.py          live search run for the presentation
experiments/human_preference_demo.py  interactive midpoint-preference demo (--auto for a scripted run)
experiments/build_llm_pools_from_seeds.py, export_final_numbers.py, plot_landscape.py, slim_runs.py
experiments/*.py (others)         earlier and supplementary studies
results/abstract_aligned_study/   final study: llm_pools/, main/, sensitivity/, analysis/, figures_extra/, final_numbers.json
results/ (others)                 earlier studies (tuning, budget, retrospective matrix, matched-seed, pool-size, prospective)
seeds/                            cached gpt-5.6-luna responses, one per adjacent release pair
report/                           report, slides, presenter guide, builders (report/deck/ for the slides)
tests/                            search-control and study-protocol tests
```

## Study map

- `results/abstract_aligned_study/` is the final study and the source of every number in the report and slides.
- `results/tuning/`, `results/budget_*`, `results/non_llm_main/`, `results/llm_main/`, `results/combined_analysis/`, `results/matched_seed_study/`, `results/pool_size_study/` and `results/prospective/` are earlier or supplementary studies. They use different budgets, tests or protocols and are summarized in Section 7 of the report. They are not pooled with the final study.
- `results/abstract_aligned_study/main_600/`, `sensitivity_2_10/`, `sensitivity_analysis/` and `report/VP8_Interactive_LLM_NSGA_Aligned_v6.pptx` are the earlier 600-evaluation run of the same study (commit dd91529). The 640-evaluation rerun in `main/` and `sensitivity/` replaces them for the report and slides.
- `results/final_study/` and `report/supplementary_llm8/` are the separate three-transition LLM-initialization study described below.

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
