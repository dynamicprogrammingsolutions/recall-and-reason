# Shuffled JavaScript cutoff

[Balanced comparison](comparisons/combined/report/report.md) · [Explicit-medium API comparison](comparisons/api-medium/report/report.md) · [Original historical observations](comparisons/historical/report/report.md) · [Shared prompts](comparisons/matched/report/report.md)

## Run the final selection across all models

The [combined plan](plans/combined.json) gives every evaluation the same 40 shuffled programs, five in each of eight effective-work bands. It includes 14 different models. GPT-6.2 Sol appears twice, once at requested medium through ChatGPT and once with explicit xhigh through the API. For one explicit-medium API evaluation per model, choose [api-medium.json](plans/api-medium.json).

From the repository root with Python 3.10+ and an activated virtual environment, install the plotting extra. **The following report command runs offline.** It uses the included scored evidence. Each summary links to the standalone reports, raw counts and coverage. Missing answers are never inferred from other models.

```bash
python -m pip install -e '.[plots]'
study=benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff
plan="$study/plans/combined.json"
benchmark-workflow report --plan "$plan" --with-summary --output scratch/combined
```

Open `scratch/combined/comparisons/combined/report.md`. Omit `--output` to write the default reports under `evaluations/<id>/results/reports/combined/` and `comparisons/combined/report/`.

**Hosted execution can cost money.** Follow [Crystal Lattice setup](../../../../../docs/crystal-lattice.md) first. The combined plan needs an existing ChatGPT login through `RECALL_CHATGPT_CREDENTIALS` and an API key through `OPENAI_API_KEY`. The API-only plan requires only the latter. Verify access to the named models and requested tiers on your account. The implementation and local verification do not establish live model availability.

```bash
benchmark-workflow execute --plan "$plan" --remaining
benchmark-workflow report --plan "$plan" --with-summary
```

To use a separate results directory for a fresh run, give both commands the same override. The example uses the API-only plan. You can substitute `combined.json` to run the historical conditions on the same panel.

```bash
plan="$study/plans/api-medium.json"
fresh='scratch/api-reproduction/{evaluation}'
benchmark-workflow execute --plan "$plan" --remaining --results-dir "$fresh"
benchmark-workflow report --plan "$plan" --results-dir "$fresh" --with-summary --output scratch/api-reports
```

The first command can also take `--evaluation ID`. Running it again without that filter fills the rest. The second command selects the plan's default comparison automatically. A repeated `--remaining` uses the full compatible score history. A wrong answer completes its repeat. A cancelled request stays eligible. Supply `--results-dir` consistently when inspecting or continuing a separate run.

### Which plan to choose

Counts describe the included evidence at one repeat. `Open` counts both unmeasured prompts and operationally unscored attempts. An empty results directory needs the full target. The totals below overlap because several plans use the same evaluations.

| Plan | Frozen prompts | Conditions | Target | Scored | Open | Comparison |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| [Combined](plans/combined.json) | 40 | 15 | 600 | 533 | 67 | [Balanced panel, original conditions](comparisons/combined/report/report.md) |
| [API medium](plans/api-medium.json) | 40 | 14 | 560 | 280 | 280 | [Uniform requested effort](comparisons/api-medium/report/report.md) |
| [Balanced medium](plans/balanced-medium.json) | 40 | 7 | 280 | 280 | 0 | [Corrected seven-model panel](comparisons/balanced-medium/report/report.md) |
| [Sol extension](plans/sol-extension.json) | 73 | 4 | 292 | 292 | 0 | [Three Sol models](comparisons/sol-extension/report/report.md) |
| [Full coverage](plans/full-coverage.json) | 80 | 15 | 1,200 | 800 | 400 | [Complete prompt union](comparisons/full-coverage/report/report.md) |
| [Original cutoff](plans/cutoff.json) | 77 | 4 | 230 | 228 | 2 | [Original selection](comparisons/cutoff/report/report.md) |

The combined plan has 66 missing requests and one unscored GPT-5.6 Terra attempt. In the API plan the seven historical explicit-medium conditions are complete. The other seven conditions have no qualifying measurements. Flex is selected for GPT-6 Luna, GPT-6.1 Terra and GPT-6.1 Sol. Standard is configured for the three GPT-5.6 models and GPT-6.2 Sol. These are presets for new measurements. Historical ChatGPT scores and the structure pilot remain separate. Provider-confirmed effort is unavailable in the archived evidence.

## How the panels relate

[The extended revision](extended.json) preserves the same experiment and evaluation stores. Its [80-prompt recipe](extended/generation.json) adds three prompts to the original 77. The Sol study used 73 of the original prompts. The balanced panel reused 37 of those and added the three new ones. The [frozen groups](extended/groups.json) identify each population and the 8–23 through 512–799 effective bands. Every extended plan uses `sample_group` to select a population. The original 77-prompt revision, its original bands and its per-model omissions remain in [experiment.json](experiment.json) and [cutoff.json](plans/cutoff.json).

The [combined comparison](comparisons/combined/comparison.json) uses compatible current measurements. The [model](reports/extended-model.json) and [summary](reports/extended-summary.json) profiles control the tables and charts. New plans can reference additional evaluation files or choose another frozen group. Keep a distinct plan ID and comparison path for each report set. The shared `scores.json` stores are independent of plan and group membership.

The [original execution](executions/extended.json) records the source files and selection checksums. The two fixed comparisons use `full-coverage.json` and the original run IDs. Subsequent invocations cannot change their selected observations. These commands rebuild both offline.

```bash
study=benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff
all="$study/plans/full-coverage.json"
benchmark-workflow report --plan "$all" --comparison "$study/comparisons/historical/comparison.json" --output scratch/archive
benchmark-workflow report --plan "$all" --comparison "$study/comparisons/matched/comparison.json" --output scratch/archive
```

The [historical view](comparisons/historical/report/report.md) covers 802 observations, including two cancellations. The [shared view](comparisons/matched/report/report.md) retains all 555 model–prompt combinations across 37 prompts. Its [coverage file](comparisons/matched/report/prompt-coverage.csv) includes 513 recorded requests and 42 gaps. Charts include the 11 conditions with complete request coverage. The historical API xhigh condition uses the corrected Standard run. The seven-model panel uses `explicit-medium-reruns` for all seven models. The pre-retry GPT-5.4 cancellation, superseded effort runs, older `verified-medium` snapshot and 95 ordered observations from the extension remain outside the selected scores.

To verify the extended inputs with Node.js available, run the three generation commands below. Each `cmp` succeeds silently for identical files.

```bash
work=scratch/extended-check
benchmark-workflow render --config "$study/extended/generation.json" --workspace "$work"
benchmark-workflow analyze --config "$study/extended/generation.json" --workspace "$work"
benchmark-workflow select --config "$study/extended/generation.json" --workspace "$work"
cmp "$work/samples.lock.json" "$study/extended/samples.lock.json"
cmp "$work/metrics.json" "$study/extended/metrics.json"
cmp "$work/groups.json" "$study/extended/groups.json"
```

## Original Luna and Terra study

How far could four Luna and Terra models get as arithmetic puzzles grew? Each prompt asks for the comma-separated integers printed by a JavaScript program. The definitions appear out of order. A solver has to follow dependencies, and some calculations can have no effect on the output.

[Read the comparison](comparisons/cutoff/report/report.md) · [Compare bands](comparisons/cutoff/report/workload-bands.csv) · [Inspect all 308 model–prompt combinations](comparisons/cutoff/report/points.json)

| Evaluation and report | Selected | Correct / scored | Unscored | Outside schedule |
| --- | ---: | ---: | ---: | ---: |
| [GPT-6 Luna](evaluations/gpt-6-luna-medium-chatgpt/results/report/report.md) | 62 | 19/62 | 0 | 15 |
| [GPT-5.6 Luna](evaluations/gpt-5.6-luna-medium-chatgpt/results/report/report.md) | 44 | 22/44 | 0 | 33 |
| [GPT-5.6 Terra](evaluations/gpt-5.6-terra-medium-chatgpt/results/report/report.md) | 67 | 26/65 | 2 | 10 |
| [GPT-6.1 Terra](evaluations/gpt-6.1-terra-medium-chatgpt/results/report/report.md) | 57 | 27/57 | 0 | 20 |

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
benchmark-workflow report --plan "$plan" --evaluation gpt-5.6-terra-medium-chatgpt \
  --profile "$study/reports/measured-accuracy.json" --output scratch/accuracy
```

The [model profile](reports/per-model.json) selects fields, tables and charts. The [summary profile](reports/summary.json) controls the comparison independently. Copy a profile, change its options and pass its path with `--profile`. For a summary, combine that option with `--comparison "$study/comparisons/cutoff/comparison.json"`.

## Reproduce the puzzles and bands

The [generation recipe](generation.json) contains the seed, grid parameters and JavaScript variant for every selected puzzle. With Node.js available on `PATH`, run the following offline checks in a fresh workspace. The renderer executes the generated JavaScript under Node and checks the answer against the Python evaluator. The analyzer verifies the text, answer and generator versions again. The final stage freezes group membership.

```bash
work=scratch/cutoff-check
benchmark-workflow render --config "$study/generation.json" --workspace "$work"
benchmark-workflow analyze --config "$study/generation.json" --workspace "$work"
benchmark-workflow select --config "$study/generation.json" --workspace "$work"
cmp "$study/samples.lock.json" "$work/samples.lock.json"
cmp "$study/analysis/metrics.json" "$work/metrics.json"
cmp "$study/groups.json" "$work/groups.json"
```

The [frozen inputs](samples.lock.json) include exact prompts and keys. Only the prompt is submitted. The [metrics](analysis/metrics.json) and [analysis revision](analysis/provenance.json) support offline backfill. The [groups](groups.json) preserve the original 13 listed bands and 14 effective bands including 8–11. The upper endpoint in each JSON interval is exclusive. A new analysis can be reviewed independently of the frozen grouping.

## Collect fresh answers

**These commands can submit up to 230 model requests on a fresh run.** Complete [Crystal Lattice setup](../../../../../docs/crystal-lattice.md) and supply `RECALL_CHATGPT_CREDENTIALS` for an existing local login. Check model availability on that account. The [original configuration](crystal.json) uses the `codex-reason` agent. Each evaluation requests medium effort by override. All 228 scored records reported ChatGPT authentication and the default tier. The provider did not report effective effort. New answers, timing, costs and routing can differ.

The [plan](plans/cutoff.json) preserves the exact historical schedule. Run one evaluation first, then fill the rest. The last two commands generate standalone reports and an unpinned comparison for these new invocations.

```bash
fresh='scratch/fresh-cutoff/{evaluation}'
benchmark-workflow execute --plan "$plan" --remaining --results-dir "$fresh" \
  --evaluation gpt-6-luna-medium-chatgpt
benchmark-workflow execute --plan "$plan" --remaining --results-dir "$fresh"
benchmark-workflow report --plan "$plan" --results-dir "$fresh" --output scratch/fresh-reports
benchmark-workflow report --plan "$plan" --results-dir "$fresh" \
  --comparison "$study/comparisons/current/comparison.json" --output scratch/fresh-reports
```

The fresh comparison is `scratch/fresh-reports/comparisons/current/report.md`. Reusing the same `--results-dir` appends evidence and skips completed repeats. **With the included scores and no override, `execute --remaining` would retry the two cancelled GPT-5.6 Terra requests.** The 78 unscheduled combinations remain outside execution. The default summary stays pinned to the original invocations. Use the [current comparison](comparisons/current/comparison.json) to include additional results.

To change conditions, copy the experiment, edit the evaluation definition and its plan entry, and select the current comparison. `run.options.omit` gives explicit instance IDs grouped by reason. Removing an ID makes it eligible. For offline reporting after changing a selection, use `execute --prepare-only` with the revised plan and results directory to save the new classifications. See the [plan guide](../../../../../docs/benchmark-workflow.md) for merge and path options.

## Historical scope and verification

The original study combined earlier GPT-6 Luna observations with a staged sweep. Terra started at 29 listed calculations. Later stages could stop after a whole upper band had at least five measured failures, no successes and no unresolved requests. The current schedule preserves the resulting choices directly. The original randomized submission order and adaptive decisions are historical context. The new plan does not recalculate those decisions from fresh answers.

The [execution record](executions/historical.json) maps every evaluation and phase to its source and checksums. The import checked the exact prompt and expected answer, regraded each available reply, and reconciled usage, elapsed time and all 52 original model-band rows. The earlier paired study supplied 32 additional ordered prompts. Those are outside the shuffled study. The scored exports retain original request IDs and timestamps. Raw replies and sessions stay local.

Each `evaluations/<id>/results/` contains `scores.json`, `conditions.json`, saved unclassified omissions and `report/`. The two cancellations have no usage or route data. Invalid answer formats count as wrong. Unscheduled prompts carry no assumed pass or fail. The [comparison data](comparisons/cutoff/report/points.json) distinguishes those omissions from attempted but unresolved prompts.

The [original study and archived plots](../../../shuffled-cutoff/experiment.md) and [historical release guide](../../../../../docs/results.md) describe earlier evidence. The [migration workflow](migration.json) is for maintainers with access to the private journals. It is separate from all public reproduction commands above.
