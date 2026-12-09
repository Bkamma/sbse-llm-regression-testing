# VP8 presentation and Q&A guide

## Your opening

“After a VP8 update, running every encoder configuration can take too long. We search for a smaller test suite with good option coverage and a chance of catching slowdowns. We optimize using the previous upgrade's measurements, lock one suite, then see how it performs on the next upgrade. Our main method is standard NSGA-II. We also tested whether cached LLM suggestions were better starting points.”

## Live demo

From the extracted project root, after installing the dependencies in the README:

```sh
.venv/bin/python -m experiments.final_study demo --output demo-class
```

1. Point out the training upgrade (v0.9.2 to v0.9.5) and the target upgrade (v0.9.5 to v0.9.6). The target is the next upgrade after training.
2. Watch the three evaluation checkpoints. **40** is the initial population. **80** and **120** follow the two offspring batches. Show the growing dominated hypervolume. It measures the quality of the archived historical tradeoffs.
3. Read the outcomes. With seed 501, NSGA-II chooses 177 tests and misses the only target regression. LLM-8 chooses 201 and catches it. Both cover all eligible feature-value pairs. Their held-out cost shares are about 7.7% and 9.7%. One demo run and one regression can produce a dramatic percentage difference. The study uses 30 search seeds per method at 400 evaluations each.
4. Show `demo-class/runs.json`. Each chosen suite contains stable configuration IDs and both training and held-out measurements. The IDs are feature strings, with column order defined by the measurement CSV.

If you rerun, change the output directory. If the room is offline, install NumPy beforehand. The demo uses local data and the recorded LLM response. It can finish quickly, so keep the terminal output visible while explaining the checkpoints.

## Where the code does the work

- **`data.py`** reads the measurement CSV, sorts releases, matches configuration IDs and applies the dataset compatibility rule.
- **`fitness.py`** computes each suite's historical objectives. It builds a packed bit mask of feature-value pairs per configuration. Bitwise OR across selected masks gives the union.
- **`search.py`** initializes suites, evaluates candidates, ranks fronts, calculates crowding distance, and creates offspring. Its archive stores nondominated points from the whole run, including points no longer in the working population.
- **`final_study.py`** validates cached historical inputs, creates comparable populations, calls the existing search, chooses and locks one suite, scores it on the next upgrade, then writes results.
- **`analysis.py`** computes exact three-dimensional hypervolume from the archive. The study uses one fixed normalization per training transition.

## Questions you may get

**What is one bit?** One bit is one eligible whole VP8 configuration. A bit set to 1 includes that configuration in the suite. Feature bits inside a configuration ID are a different representation. For example, a toy suite `[1, 0, 1, 0]` chooses configurations 1 and 3.

**Why are there 2,736 and 2,256 configurations on different slides?** The dataset contains 2,736 configurations. In later releases, 480 configurations combining `rtQuality` with `twoPass` were executed with two-pass disabled. We exclude that combination uniformly across every study release so historical and target indices refer to the same eligible tests.

**What exactly is a regression?** A configuration qualifies if `new_runtime / old_runtime - 1 > 0.05`. A precisely 5% change is below the strict cutoff. The threshold defines an experimental label. It is not a test of statistical significance.

**How do recall and severity differ?** Recall is the share of qualifying configurations selected. Severity recall is the share of their total relative slowdowns represented by the suite. If a suite catches one of two regressions and the slowdowns were 10% and 30%, catching the larger one gives recall 1/2, severity recall 30/40, and detection score 0.625.

**Why NSGA-II?** Adding a test always increases positive runtime cost and can leave coverage and recall unchanged. Pair coverage saturates when many configurations exercise the same pairs. NSGA-II keeps multiple tradeoffs via Pareto rank and crowding distance. Suite A dominates B when A is at least as good on all three objectives and strictly better on at least one.

**How does it evolve a suite?** Two-way tournaments pick parents by rank and crowding. Each child bit comes from a randomly chosen parent, then each bit flips independently with probability 0.0004. With 2,256 bits, that averages about 0.90 flips per child. Empty children are repaired by adding one eligible configuration. Parents and offspring compete for the next population.

**What is hypervolume?** Convert each archive point to three minimization coordinates: 1 − detection, 1 − coverage, and summed runtime divided by full-suite runtime. Measure the union of boxes from those points to a common worse reference, (1.01, 1.01, 1.01). A larger union means the archive covers more of the objective space. An improving training archive can still miss new target regressions.

**How do you choose one suite?** Among archived points within 10% of the full suite's prior runtime, maximize twice prior recall plus pair coverage, breaking ties by lower estimated cost. If none fit, choose the cheapest archived suite. This decision rule turns a Pareto archive into one test plan. Target cost can differ because runtime changes across releases.

**How did you prevent target leakage?** A-to-B measurements supply the fitness and match the cached prompt rows. We lock selected configurations before using B-to-C runtimes in scoring. All eligibility decisions use the benchmark compatibility rule. The experiment replays existing measurements to simulate what was known before testing C.

**What did the LLM do?** One archived model response per target supplied eight initial suites. We reused its recorded repairs and checked the candidate identities, historical changes, runtime values, and suite sizes. All conditions then use the same measured objectives. The size-matched random control replaces the same eight slots with random configurations at the same eight suite sizes. Within each search seed, the other 32 initial suites and the evolutionary random seed are shared.

**Why an exact sign test?** Held-out recall is discrete and tied frequently. Pair the two methods by random seed within a release. Count wins and losses, set ties aside for the test, and compare with a fair coin. Holm adjustment accounts for the 12 planned tests. The test describes variation across search seeds conditional on the cached model response. It cannot turn 30 searches into 30 model responses.

**What result should I lead with?** The LLM condition improved held-out recall over both evolutionary controls on two of three upgrades after Holm adjustment. On the first upgrade that means 20 of 30 searches caught the *one* regression, versus 3 of 30 for standard NSGA-II. On the middle upgrade, all three evolutionary arms had a median of 1 out of 13. On the last upgrade, standard NSGA-II caught a median of 1 out of 54, while LLM-8 and Random Search each caught a median of 2. Random Search used a higher median target cost than LLM-8 on that upgrade. Those outcomes support a comparison on these releases and responses.

**What is novel?** The study is a controlled evaluation of initialization on measured VP8 revisions. The chronological holdout separates optimization from evaluation, and the size-matched control tests whether changing the size distribution alone explains an apparent effect. The method uses the established NSGA-II algorithm.

**What would you change next?** Evaluate more upgrade transitions and independent LLM responses, use more workloads or systems, and compare stronger historical risk predictors under the same cost constraints. The study's regression labels and cost rule use one fixed threshold and source workload.

**Where is the proposal's interactive search?** The original `interactive` CLI can still ask for a cost and objective preferences midway through a retrospective search. The reported experiment holds the selection rule fixed to isolate initialization. The slides and study report use the new held-out comparison.
