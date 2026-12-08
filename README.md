# VP8 SBSE: LLM-seeded regression-test suite selection

This repository implements and evaluates multi-objective search for selecting VP8 configurations to test across releases. The final study asks how replacing random NSGA-II initial suites with 1, 20, or 40 history-informed LLM suggestions changes held-out regression recall, feature-pair coverage, test cost, and search time.

## Final submission files

- **Report (PDF):** [`report/VP8_Final_Report.pdf`](report/VP8_Final_Report.pdf), 6–10-page conference-style study.
- **Slides:** [`report/VP8_Final_Comparative_Presentation_v3.pptx`](report/VP8_Final_Comparative_Presentation_v3.pptx), 12-slide comparative presentation with execution-flow diagrams, statistical examples, and speaker notes.
- **Presenter guide:** [`report/presenter_guide.md`](report/presenter_guide.md), plain-English definitions, slide talk track, demo notes, and likely questions.
- **Report source:** [`report/report_final.md`](report/report_final.md); rebuild with `python report/build_report.py`.
- **Authoritative experiment:** `experiments/llm_population_study.json` and `results/llm_population_study/`.
- **Earlier studies:** preserved separately in `results/`; see [Study map](#study-map).

## Main study at a glance

| Method | Initial population of 40 suites |
| --- | --- |
| Random NSGA-II | 40 random |
| LLM-1 | 1 LLM + 39 random |
| LLM-20 | 20 LLM + 20 random |
| LLM-40 | 40 LLM |

All methods use the same eligibility rules, fitness objectives, NSGA-II operators, population size, 400 objective evaluations, 13 chronological release transitions, and 30 paired stochastic search seeds per transition. This is 1,560 searches. The 30 searches on a transition reuse one cached LLM pool; they do not represent 30 separate LLM generations.

The main result is mixed. On the nine transitions with target regressions, the median of transition-level median recall was 0.0278 for random NSGA-II, 0.0191 for LLM-1, 0.0184 for LLM-20, and 0 for LLM-40. More LLM suites generally lowered final test cost, while feature-pair coverage stayed close to complete. LLM API pool-generation time was much longer than the local search time. See the report for per-transition significance, effect sizes, confidence intervals, and limitations.

## Project structure

```text
data/VP8/                       VP8 dataset and source documentation
vp8sbse/                        data, fitness, search, CLI modules
experiments/                    experiment runners, configs, and analysis scripts
results/llm_population_study/    authoritative 1/20/40 raw runs, pools, stats, charts
results/single_seed_study_delivery/ earlier Random Search/single-seed comparison
results/                         other preserved pilot, tuning, and follow-up studies
report/                          final report, deck, presenter guide, build scripts
seeds/                           cached per-pair LLM seeds for CLI demonstrations
.env.example                     safe template; contains no credentials
requirements.txt                 Python dependency list
```

## Setup

Use Python 3.11 or newer. From the repository root:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Most reproductions use the committed cached inputs and do not need an API key. To generate new LLM proposals, copy `.env.example` to `.env` and set `OPENAI_API_KEY` and (optionally) `OPENAI_MODEL`. `.env` is ignored by Git; never commit or display it. The recorded study used `gpt-5.6-luna`. New model requests may incur API charges and may not reproduce the same wording or exact candidate pool.

## Reproduce the authoritative analysis

The raw run histories, prompts, and validated LLM pools are already under `results/llm_population_study`. Recompute summaries and statistical comparisons from the saved runs and regenerate plots:

```powershell
.\.venv\Scripts\python.exe -m experiments.llm_population_study --analyze-only --output results/llm_population_study
.\.venv\Scripts\python.exe -m experiments.plot_llm_population_study --input results/llm_population_study
```

The fixed configuration is `experiments/llm_population_study.json`. It records threshold (5%), budget (400 evaluations per run), population (40), mutation probability (0.0004), search seeds (501–530), LLM population sizes, and the paired-population rule. Raw per-transition JSON is in `results/llm_population_study/runs/`; model pool prompts/responses and validation are in `llm_pools/`; generated figures are in `figures/`. The analysis uses paired Wilcoxon signed-rank tests, paired bootstrap intervals, Vargha–Delaney A12, and Holm correction.

To rerun the complete 1,560-search experiment without fresh model calls, copy the validated LLM pools to a new output folder first. The runner uses the pool files already present under the output directory:

```powershell
New-Item -ItemType Directory -Force results/llm_population_reproduction/llm_pools
Copy-Item results/llm_population_study/llm_pools/* results/llm_population_reproduction/llm_pools/
.\.venv\Scripts\python.exe -m experiments.llm_population_study --output results/llm_population_reproduction --seed-cache results/single_seed_study_delivery/seeds --model gpt-5.6-luna
.\.venv\Scripts\python.exe -m experiments.plot_llm_population_study --input results/llm_population_reproduction
```

If any pool file is missing, the runner will request new model output; check `.env` and API billing before running. The saved analysis and figures can be regenerated without API calls using the analysis commands above.

## Fitness and algorithm

A suite is a non-empty binary vector over eligible configurations: 1 means include the configuration; 0 means leave it out. On each training transition the optimizer:

- maximizes (R(S)=|S\cap G|/|G|), the fraction of threshold-defined prior regressions detected;
- maximizes (Q(S)=|\cup_{i\in S}P_i|/|P|), the fraction of eligible feature-value pairs represented;
- minimizes (C(S)=\sum_{i\in S}t_i), the sum of prior later-release runtimes.

The target transition is loaded only after the search suite has been chosen and locked. Recall is undefined if the target has no qualifying regression. Full definitions, operators, study design, and caveats are in the report.

## Single-search CLI and live demo

Inspect available commands:

```powershell
.\.venv\Scripts\python.exe -m vp8sbse --help
```

Example standard NSGA-II run:

```powershell
.\.venv\Scripts\python.exe -m vp8sbse run --old v0.9.1 --new v0.9.2 --method nsga2 --budget 120 --population 40 --mutation-rate 0.0004 --output results/demo.json
```

Example cached LLM seed run, if the cache exists:

```powershell
.\.venv\Scripts\python.exe -m vp8sbse run --old v0.9.1 --new v0.9.2 --method seeded --budget 120 --population 40 --mutation-rate 0.0004 --seed-file seeds/v0.9.1__v0.9.2.json --output results/demo_llm.json
```

Check `python -m vp8sbse run --help` for the current method names and options. The talk track and definitions for the live run are in `report/presenter_guide.md`. Do not describe local evaluator time as VP8 binary test-execution time.

## Study map

- `results/llm_population_study/` is the authoritative final 1/20/40 population ablation. Use this for main claims about how many LLM suggestions start the population.
- `results/single_seed_study_delivery/` is a separate earlier comparison that included Random Search and a one-seed condition. Its methods and study purpose differ; do not merge its metrics into the 1/20/40 summaries.
- `results/prospective/`, `results/pool_size_study/`, `results/expanded_pool_study/`, `results/matched_seed_study/`, and budget/tuning folders are exploratory or supplementary. They are preserved for transparency and are not pooled into the primary results.
- `report/report_final.md` explains the final population study and caveats. `report/presenter_guide.md` explains the story in simple terms.

## Reproducibility and security

All reported stochastic runs use fixed seeds. Search randomness is repeatable under the same code and configuration; wall-clock timings vary by machine. The local API key belongs in `.env`, which is ignored. Cached prompts and responses are retained for audit. Do not upload `.env` or paste its contents into slides, logs, or reports.

The statistical unit for the paired tests is the stochastic search run within a release transition. Since one LLM pool is reused within a transition, inference is conditional on that pool. The report explicitly avoids treating all 390 runs per method as 390 independent model responses or treating related transitions as independent projects.
