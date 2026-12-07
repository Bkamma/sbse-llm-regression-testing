# VP8 regression-test suite selection

This project compares random search, NSGA-II, LLM-seeded NSGA-II, preference-guided LLM-seeded NSGA-II, and a coverage-greedy baseline on measured VP8 release pairs. Regression recall uses a retrospective oracle containing later-release measurements. It is an experimental upper-information setting, not a deployable predictor of future regressions.

## Setup

Use Python 3.14, run all commands from this directory, and create a virtual environment.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` locally to set `OPENAI_API_KEY` and `OPENAI_MODEL` to an API model available to your account. Never commit `.env`. Dataset source and license are in `data/`. The VP8 source README does not specify runtime units, so cost uses source units.

## Inspect and run

```powershell
.\.venv\Scripts\python -m vp8sbse audit --output results/data_audit.json
.\.venv\Scripts\python -m vp8sbse run --old v0.9.1 --new v0.9.2 --method nsga2 --budget 120 --population 40 --mutation-rate 0.0004 --output results/demo.json
```

Generate an LLM seed cache for one pair or all pairs. Each request sends configuration feature values and release names, not measured performance. This makes API calls that may incur charges.

```powershell
.\.venv\Scripts\python -m vp8sbse seed --old v0.9.1 --new v0.9.2 --output seeds/v0.9.1__v0.9.2.json
.\.venv\Scripts\python -m experiments.generate_seeds
```

For the live human review, run this command. At the midpoint enter a positive cost target in source runtime units and numerical recall and coverage weights. The display uses retrospective recall, which would be unknown before testing a future release.

```powershell
.\.venv\Scripts\python -m vp8sbse run --old v0.9.1 --new v0.9.2 --method interactive --budget 120 --population 40 --mutation-rate 0.0004 --seed-file seeds/v0.9.1__v0.9.2.json --output results/demo_interactive.json
```

## Reproduce experiments

Each objective evaluation is counted, including rejected greedy candidates and initialization. Each batch output directory must be fresh. Results are stored as per-run JSON with fronts, evaluation histories, timings, and suite indices. Budget, thresholds, pairs, seeds, parameters, and preference settings are in the configuration files.

```powershell
.\.venv\Scripts\python -m vp8sbse batch experiments/non_llm_main.json results/reproduction_non_llm
.\.venv\Scripts\python -m vp8sbse analyze results/reproduction_non_llm results/reproduction_non_llm_analysis
.\.venv\Scripts\python -m vp8sbse batch experiments/llm_main.json results/reproduction_llm
```

The LLM batch requires the cached seed files for every release pair. To analyze all five recorded methods together, run `.\.venv\Scripts\python -m experiments.analyze_all`. For newly reproduced runs, pass their folders using `--baseline`, `--llm`, and `--output`. The command creates temporary hard links on the output volume and validates both batch manifests. Keep the saved seed responses and run configurations to reproduce the same initialization. Results from independent stochastic runs will reproduce objective trajectories with the same seed, while execution times vary by machine.

The existing `results/non_llm_main` contains 30 seeds per stochastic non-LLM method, all 14 adjacent pairs, and 2%, 5%, and 10% thresholds. Greedy is deterministic and runs once per instance. `results/tuning` records a preliminary grid on two pairs, which must be treated as exploratory. The `results/llm_main` folder contains 30 runs per seeded and interactive method for each pair and threshold. The recorded model is GPT-5.6 Luna. All 30 runs for an instance reuse the same cached LLM response, so they measure search variability conditional on that response. Read `results/combined_analysis` for regenerated per-run metrics, statistical comparisons, and charts. Hypervolume comparisons omit instances with undefined recall. Holm correction is applied across method pairs within each instance and metric.

The preference proxy uses a test-cost target of 10% of full-suite cost and weights recall twice as much as coverage. It is a reproducible simulation of stated preferences, not a human study. The live review lets a person choose these values. Fitness and review use retrospective data, so this does not validate prospective decision-making.

The report and slides summarize the recorded experiments. The interactive example is a demonstration, while the experiment matrix uses a fixed preference proxy.
