# Shuffled JavaScript cutoff

[Balanced comparison](comparisons/combined/report/report.md) · [Medium comparison](comparisons/medium/report/report.md) · [Original historical observations](comparisons/historical/report/report.md) · [Shared prompts](comparisons/matched/report/report.md)

## Run the final selection across all models

The [combined plan](plans/combined.json) gives all 14 models the same 40 shuffled programs, five in each of eight effective-work bands. GPT-6.2 Sol appears at medium and xhigh. The [medium plan](plans/medium.json) selects just the 14 medium evaluations. The plans share those scores. Completing the medium plan first leaves only the open xhigh measurements in the combined plan.

From the repository root with Python 3.10+ and an activated virtual environment, install the plotting extra. **The following report command runs offline.** It uses the included scored evidence. Each summary links to the standalone reports, raw counts and coverage. Missing answers are never inferred from other models.

```bash
python -m pip install -e '.[plots]'
study=benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff
plan="$study/plans/combined.json"
benchmark-workflow report --plan "$plan" --with-summary --output scratch/combined
```

Open `scratch/combined/comparisons/combined/report.md`. Omit `--output` to write the default reports under `evaluations/<id>/results/reports/combined/` and `comparisons/combined/report/`.

**Hosted execution can cost money.** Complete [Crystal Lattice setup](../../../../../docs/crystal-lattice.md) and check account access. The [Crystal Lattice configuration](crystal.json) defines `codex-reason` for a ChatGPT login at `~/.crystal/auth/chatgpt-auth.json` and `api-standard-reason` and `api-flex-reason` for an `OPENAI_API_KEY`. The defaults follow the original routes. Only new requests need credentials.

```bash
benchmark-workflow inspect --plan "$plan"
benchmark-workflow execute --plan "$plan" --remaining
benchmark-workflow report --plan "$plan" --with-summary
```

### Change agents or collect an independent sample

To fill gaps using a single API agent, add `--param 'agent="api-standard-reason"'` to `execute`. The same option works on `inspect` for this study. `--param 'crystal="./my-config.json"'` selects a different file relative to your working directory. Supply either parameter or both. The chosen agent must exist in the selected file. The evaluation still sets the model and reasoning effort and disables tools.

Changing the route alone reuses completed repeats, including incorrect answers. To collect an API-only sample, start with an empty result directory and use the same path for subsequent commands. This example can submit **560 requests**. The first execution selects Luna. The second completes the panel.

```bash
plan="$study/plans/medium.json"
fresh='scratch/api-reproduction/{evaluation}'
benchmark-workflow execute --plan "$plan" --remaining --results-dir "$fresh" --param 'agent="api-standard-reason"' --evaluation gpt-6-luna-medium
benchmark-workflow execute --plan "$plan" --remaining --results-dir "$fresh" --param 'agent="api-standard-reason"'
benchmark-workflow report --plan "$plan" --results-dir "$fresh" --with-summary --output scratch/api-reports
```

For an intentional independent repeat in the **same** store use `--param new_run=true` in place of `--remaining`. Both attempts survive. Select the desired invocations with `report --run ID` or the comparison’s `runs`, or explicitly pool them. A second observation of repeat 1 does not fill repeat 2. A new system instruction, prompt, reference answer or grading revision can require new measurements. Reports use the saved execution evidence. A local configuration containing credentials must stay private. The offline matcher reads declared settings. If a custom plugin generates instructions dynamically or reads them from other files, use a separate results directory when those inputs change. To reproduce a different set of instructions in a standalone report, set the corresponding agent and file in a copy of the evaluation configuration.

### Which plan to choose

Counts describe the included evidence at one repeat. `Open` counts both unmeasured prompts and operationally unscored attempts. An empty results directory needs the full target. The totals below overlap because several plans use the same evaluations.

| Plan | Frozen prompts | Conditions | Target | Scored | Open | Comparison |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| [Combined](plans/combined.json) | 40 | 15 | 600 | 533 | 67 | [Balanced panel, original conditions](comparisons/combined/report/report.md) |
| [Medium](plans/medium.json) | 40 | 14 | 560 | 496 | 64 | [One effort per model](comparisons/medium/report/report.md) |
| [Balanced medium](plans/balanced-medium.json) | 40 | 7 | 280 | 280 | 0 | [Corrected seven-model panel](comparisons/balanced-medium/report/report.md) |
| [Sol extension](plans/sol-extension.json) | 73 | 4 | 292 | 292 | 0 | [Three Sol models](comparisons/sol-extension/report/report.md) |
| [Full coverage](plans/full-coverage.json) | 80 | 15 | 1,200 | 800 | 400 | [Complete prompt union](comparisons/full-coverage/report/report.md) |
| [Original cutoff](plans/cutoff.json) | 77 | 4 | 230 | 228 | 2 | [Original selection](comparisons/cutoff/report/report.md) |

The combined plan has 66 missing requests and one unscored GPT-5.6 Terra attempt. The medium subset has 280 API and 216 ChatGPT scores, 63 missing requests and the same cancellation. These are comparisons of **requested** effort. The historical records lack confirmation of effective effort. The seven-model view uses the corrected explicit-medium API runs. The structure pilot remains a separate experiment.

## How the panels relate

[The extended revision](extended.json) preserves the same experiment and evaluation stores. Its [80-prompt recipe](extended/generation.json) adds three prompts to the original 77. The Sol study used 73 of the original prompts. The balanced panel reused 37 of those and added the three new ones. The [frozen groups](generation/extended/groups.json) identify each population and the 8–23 through 512–799 effective bands. Every extended plan uses `sample_group` to select a population. The original 77-prompt revision, its original bands and its per-model omissions remain in [experiment.json](experiment.json) and [cutoff.json](plans/cutoff.json).

The [combined comparison](comparisons/combined/comparison.json) uses compatible current measurements. The [model](reports/extended-model.json) and [summary](reports/extended-summary.json) profiles control the tables and charts. New plans can reference additional evaluation files or choose another frozen group. Keep a distinct plan ID and comparison path for each report set. The shared `scores.json` stores are independent of plan and group membership.

The [original execution](executions/extended.json) records the source files and selection checksums. The two fixed comparisons use `full-coverage.json` and the original run IDs. Subsequent invocations cannot change their selected observations. These commands rebuild both offline.

```bash
study=benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff
all="$study/plans/full-coverage.json"
benchmark-workflow report --plan "$all" --comparison "$study/comparisons/historical/comparison.json" --output scratch/archive
benchmark-workflow report --plan "$all" --comparison "$study/comparisons/matched/comparison.json" --output scratch/archive
```

The [historical view](comparisons/historical/report/report.md) covers 802 observations, including two cancellations. The [shared view](comparisons/matched/report/report.md) retains all 555 model–prompt combinations across 37 prompts. Its [coverage file](comparisons/matched/report/prompt-coverage.csv) includes 513 recorded requests and 42 gaps. Charts include the 11 conditions with complete request coverage. The historical API xhigh condition uses the corrected Standard run. The seven-model panel uses `explicit-medium-reruns` for all seven models. The pre-retry GPT-5.4 cancellation, superseded effort runs, older `verified-medium` snapshot and 95 ordered observations from the extension remain outside the selected scores.

With Node.js on `PATH`, `benchmark-workflow prepare --plan "$all"` regenerates the 80 prompts, checks their answers and freezes the memberships in `generation/extended/`. The [recipe](extended/generation.json) declares the stage and its options. The original 77 prompts remain separate.

## Original Luna and Terra study

How far could four Luna and Terra models get as arithmetic puzzles grew? Each prompt asks for the comma-separated integers printed by a JavaScript program. The definitions appear out of order. A solver has to follow dependencies, and some calculations can have no effect on the output.

[Read the comparison](comparisons/cutoff/report/report.md) · [Compare bands](comparisons/cutoff/report/workload-bands.csv) · [Inspect all 308 model–prompt combinations](comparisons/cutoff/report/points.json)

| Evaluation and report | Selected | Correct / scored | Unscored | Outside schedule |
| --- | ---: | ---: | ---: | ---: |
| [GPT-6 Luna](evaluations/gpt-6-luna-medium/results/report/report.md) | 62 | 19/62 | 0 | 15 |
| [GPT-5.6 Luna](evaluations/gpt-5.6-luna-medium/results/report/report.md) | 44 | 22/44 | 0 | 33 |
| [GPT-5.6 Terra](evaluations/gpt-5.6-terra-medium/results/report/report.md) | 67 | 26/65 | 2 | 10 |
| [GPT-6.1 Terra](evaluations/gpt-6.1-terra-medium/results/report/report.md) | 57 | 27/57 | 0 | 20 |

The models received different subsets of 77 puzzles. Overall fractions therefore describe different workloads. The [listed-work view](comparisons/cutoff/report/charts/historical-liveness.png) reproduces the original axes. The [effective-work view](comparisons/cutoff/report/charts/open-formulas.png) counts calculations where changing the result can change the final answer. For example, GPT-5.6 Luna scored 4/6 in the 108–141 listed band and 0/6 in the corresponding effective band. Changing the metric changes which prompts fall into the band. The answers are the same.

## Rebuild the saved reports offline

Run these commands from the repository root with Python 3.10 or later in an activated virtual environment. The reports use the included scores and analysis. You can rebuild them without credentials, private journals, the historical download or Node.js.

```bash
python -m pip install -e '.[plots]'
study=benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff
plan="$study/plans/cutoff.json"
benchmark-workflow report --plan "$plan" --with-summary --output scratch/cutoff
```

Open `scratch/cutoff/comparisons/cutoff/report.md` and `scratch/cutoff/<evaluation-id>/report.md`. The check totals are 94 correct, 134 incorrect and two cancelled requests. Omit `--output` to replace the generated reports here. The comparison uses the [original invocation selection](comparisons/cutoff/comparison.json). Its checks reject a partial or changed historical sample.

To inspect the request selection and preview a shorter, table-only report for one model, run

```bash
benchmark-workflow inspect --plan "$plan" --execution "$study/executions/historical.json"
benchmark-workflow report --plan "$plan" --evaluation gpt-5.6-terra-medium \
  --profile "$study/reports/measured-accuracy.json" --output scratch/accuracy
```

The [model profile](reports/per-model.json) selects fields, tables and charts. The [summary profile](reports/summary.json) controls the comparison independently. Copy a profile, change its options and pass its path with `--profile`. For a summary, combine that option with `--comparison "$study/comparisons/cutoff/comparison.json"`.

## Reproduce the puzzles and bands

The [generation recipe](generation.json) contains the seed, grid parameters and JavaScript variant for every selected puzzle. With Node.js available on `PATH`, run the following command offline.

```bash
benchmark-workflow prepare --plan "$study/plans/cutoff.json"
```

The `freeze` stage checks the executable JavaScript against the Python answer. Its [frozen inputs](generation/freeze/samples.lock.json) include exact prompts and keys. Only the prompt is submitted. The [metrics](generation/freeze/metrics.json) and [analysis revision](generation/freeze/stage-analyze.json) support offline backfill. The [groups](generation/freeze/groups.json) preserve 13 listed bands and 14 effective bands including 8–11. The upper endpoint of each interval is exclusive.

## Collect fresh answers

**These commands can submit up to 230 model requests on a fresh run.** Complete [Crystal Lattice setup](../../../../../docs/crystal-lattice.md) and use your existing local login or select an API agent. Check model availability on that account. The default agent for these four evaluations is `codex-reason` in [crystal.json](crystal.json). Each evaluation requests medium effort by override. All 228 scored records reported ChatGPT authentication and the default tier. The provider did not report effective effort. New answers, timing, costs and routing can differ.

The [plan](plans/cutoff.json) preserves the exact historical schedule. Run one evaluation first, then fill the rest. The last two commands generate standalone reports and an unpinned comparison for these new invocations.

```bash
fresh='scratch/fresh-cutoff/{evaluation}'
benchmark-workflow execute --plan "$plan" --remaining --results-dir "$fresh" \
  --evaluation gpt-6-luna-medium
benchmark-workflow execute --plan "$plan" --remaining --results-dir "$fresh"
benchmark-workflow report --plan "$plan" --results-dir "$fresh" --output scratch/fresh-reports
benchmark-workflow report --plan "$plan" --results-dir "$fresh" \
  --comparison "$study/comparisons/current/comparison.json" --output scratch/fresh-reports
```

The fresh comparison is `scratch/fresh-reports/comparisons/current/report.md`. Reusing the same `--results-dir` appends evidence and skips completed repeats. **With the included scores and no override, `execute --remaining` would retry the two cancelled GPT-5.6 Terra requests.** The 78 unscheduled combinations remain outside execution. The default summary stays pinned to the original invocations. Use the [current comparison](comparisons/current/comparison.json) to include additional results.

To change conditions, copy the experiment, edit the evaluation definition and its plan entry, and select the current comparison. `run.options.omit` gives explicit instance IDs grouped by reason. Removing an ID makes it eligible. For offline reporting after changing a selection, use `execute --param prepare_only=true` with the revised plan and results directory to save the new classifications. See the [plan guide](../../../../../docs/benchmark-workflow.md) for merge and path options.

## Historical scope and verification

The original study combined earlier GPT-6 Luna observations with a staged sweep. Terra started at 29 listed calculations. Later stages could stop after a whole upper band had at least five measured failures, no successes and no unresolved requests. The current schedule preserves the resulting choices directly. The original randomized submission order and adaptive decisions are historical context. The new plan does not recalculate those decisions from fresh answers.

The [execution record](executions/historical.json) maps every evaluation and phase to its source and checksums. The import checked the exact prompt and expected answer, regraded each available reply, and reconciled usage, elapsed time and all 52 original model-band rows. The earlier paired study supplied 32 additional ordered prompts. Those are outside the shuffled study. The scored exports retain original request IDs and timestamps. Raw replies and sessions stay local.

Each `evaluations/<id>/results/` contains `scores.json`, `conditions.json`, saved unclassified omissions and `report/`. The two cancellations have no usage or route data. Invalid answer formats count as wrong. Unscheduled prompts carry no assumed pass or fail. The [comparison data](comparisons/cutoff/report/points.json) distinguishes those omissions from attempted but unresolved prompts.

The [original study and archived plots](../../../shuffled-cutoff/experiment.md) and [historical release guide](../../../../../docs/results.md) describe earlier evidence. The [migration workflow](migration.json) is for maintainers with access to the private journals. It is separate from all public reproduction commands above.
