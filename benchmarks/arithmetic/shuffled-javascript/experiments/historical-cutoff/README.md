# Shuffled JavaScript cutoff

How far can a model follow a shuffled arithmetic program as the amount of work grows? Each puzzle asks for the comma-separated integers printed by JavaScript. The balanced panel gives every evaluation the same 40 programs, five in each of eight difficulty bands. An **evaluation** pairs a model with a requested reasoning effort. A **plan** chooses the evaluations and prompts to run together.

[Read the comparison](comparisons/combined/report/report.md) · [Ten-band extension](#run-the-ten-band-extension) · [GPT findings from December 25, 2026](findings.md) · [Choose a plan](#choose-a-plan) · [Run selected evaluations](#run-selected-evaluations) · [Add a model or effort](#add-a-model-or-effort) · [Find reports](#find-the-results-and-reports) · [Historical studies](#how-the-panels-relate)

## Run the final selection across all models

Run the examples from the repository root in an activated Python 3.10+ environment. Keep `study` and `plan` set for the examples below. First, rebuild the reports offline from the supplied scores. This requires no credentials, Node.js or private journals.

```bash
python -m pip install -e '.[plots]'
study=benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff
plan="$study/plans/combined.json"
benchmark-workflow report --plan "$plan" --with-summary --output scratch/combined
```

Open `scratch/combined/comparisons/combined/report.md`. Its **Evidence** section links to the individual reports. The balanced plan requests 1,480 repeats across 37 evaluations. The saved evidence includes attempts for all 1,480 requested measurements, including 40 each for Claude Sonnet, Opus and Fable. Invalid-format replies are unscored and remain open. Inspect the live valid coverage before running `--remaining`. `--remaining` submits work only when there are gaps. For an independent reproduction, select a [fresh results directory](#change-agents-or-collect-an-independent-sample).

**Hosted execution can cost money.** Follow [Crystal Lattice setup](../../../../../docs/crystal-lattice.md). The [combined plan](plans/combined.json) defaults to API keys for all models. Set `OPENAI_API_KEY` for GPT, `ZAI_API_KEY` for GLM, and `ANTHROPIC_API_KEY` for Claude in `~/.crystal/.env` or export them in the shell. Exported values take precedence. Only the API providers you run need their keys. To use a saved Claude login for selected evaluations, see [Claude login](#claude-login). Check model and effort access on each account. Inspection and reporting run offline.

| Shared definition | Agent for new requests | Concurrency | Starts per minute | Timeout |
| --- | --- | ---: | ---: | ---: |
| [GPT default](evaluations/gpt.json) | [OpenAI Flex](crystal.json) · `api-flex-reason` | 10 | 60 | 900 s |
| [GPT entries with a tier override](plans/combined.json) | [OpenAI Standard](crystal.json) · `api-standard-reason` | 10 | 60 | 900 s |
| [GLM](evaluations/glm.json) | [Z.ai coding endpoint](crystal-zai.json) · `glm-zai` | 3 | 30 | 900 s |
| [Claude](evaluations/anthropic.json) | [Anthropic API](crystal-anthropic.json) · `claude-api` | 10 | 60 | 900 s |

**One execution fills the selected providers’ gaps.** The combined plan selects Standard at every included effort for GPT-6.2 Sol, GPT-6.2 Astra and GPT-6.3 Astra. The other GPT entries inherit Flex. Check `Agent`, `Tier` and `Remaining` before submitting. Leave off `--param agent=...` to preserve the per-entry choices. Both OpenAI agents use the same API key.

```bash
benchmark-workflow inspect --plan "$plan" --format text
benchmark-workflow execute --plan "$plan" --remaining
benchmark-workflow report --plan "$plan" --with-summary
```

`execute` appends evidence. `report` reads it offline, even if some evaluations are incomplete. [Check completion](#check-completion) and open the updated [combined report](comparisons/combined/report/report.md). The earlier preview in `scratch/combined` stays unchanged until you repeat the command with `--output`.

### Claude login

Install the [pinned Crystal Lattice revision](../../../../../docs/crystal-lattice.md) (both packages) in the environment that runs `benchmark-workflow`. It includes the Anthropic OAuth plugin. The [Claude configuration](crystal-anthropic.json) opens the saved login at `~/.crystal/auth/anthropic-oauth.json`. To sign in on a new machine, run:

```bash
crystal-lattice --config "$study/crystal-anthropic.json" auth login anthropic --method browser
```

Use `--evaluation` once per model and `--param 'agent="claude-login"'` to run that selection with the saved login. Omit the agent override to use the Anthropic API key. Both agents use the same prompts, model IDs and medium effort, so either route can fill the remaining repeats in the same results directory. To run Sonnet and Opus via login and Fable via API:

```bash
benchmark-workflow execute --plan "$plan" --remaining \
  --evaluation claude-sonnet-5-6-medium --evaluation claude-opus-5-6-medium \
  --param 'agent="claude-login"'
benchmark-workflow execute --plan "$plan" --remaining --evaluation claude-fable-5-2-medium
benchmark-workflow report --plan "$plan" --with-summary
```

To preview either command offline, use `inspect --format text` in place of `execute --remaining`, keeping the same `--plan`, `--evaluation` and `--param` arguments. The `Auth` column shows `oauth` for login and `api` for the API key.

## Run the ten-band extension

The [50-prompt plan](plans/combined-50.json) selects all 37 reviewed GPT, GLM and Claude evaluations and reuses their scores from the [40-prompt baseline](plans/combined.json). Each entry in the expanded plan specifies its own model and effort. [Per-model and cross-model preview](comparisons/combined-50/report/report.md).

From the repository root in the activated environment, inspect the schedule and rebuild the reports offline. The frozen inputs and saved decisions are included. `prepare_only` also refreshes the decisions after a plan edit.

```bash
study=benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff
plan="$study/plans/combined-50.json"
benchmark-workflow inspect --plan "$plan" --format text
benchmark-workflow execute --plan "$plan" --param prepare_only=true
benchmark-workflow report --plan "$plan" --with-summary
```

The comparison is in `comparisons/combined-50/report/report.md`. Each individual report is in `evaluations/<id>/results/reports/combined-50/report.md`. Pass `--output scratch/ten-band` to `report` for a separate output directory. With Node.js available, `benchmark-workflow prepare --plan "$plan"` regenerates the 50 prompts, checks their answers and rebuilds the same frozen files.

**Saved coverage.** At one repeat, the 37 evaluations have 1,471 valid measured points, 90 assumed failures, 55 held points and 234 eligible gaps. The gaps include nine baseline invalid-format slots and 225 new points. Measured evidence takes precedence over skip assignments. Use `inspect` for current counts after collecting more evidence. Starting from a fresh store needs additional measurements.

```bash
benchmark-workflow execute --plan "$plan" --remaining
benchmark-workflow report --plan "$plan" --with-summary
```

### Band assignments and review

The [frozen groups](generation/balanced-50/groups.json) list five puzzle IDs per band. We selected the original 40 puzzles in their original order and added ten shuffled JavaScript puzzles with the same prompt format, generator and exact-answer grader. Effective calculations informed selection. The ranges below document this study's choices. The [recipe](balanced-50/generation.json) declares membership explicitly, independently of metrics and chart axes.

| Groups | Effective calculations used for selection, inclusive |
| --- | --- |
| `band1`–`band4` | 8–23, 24–47, 48–79, 80–127 |
| `band5`–`band8` | 128–199, 200–319, 320–511, 512–799 |
| `band9` | 800–1,279. The five selected workloads are 835, 903, 1,030, 1,202 and 1,219. |
| `band10` | 1,280–2,047. The five selected workloads are 1,299, 1,447, 1,659, 1,780 and 1,924. |

Review each model and effort independently. Two consecutive bands with five **measured** failures each justify assigning assumed failures to unmeasured prompts in later bands. Count distinct prompts with completed grades. Repeats, errors, timeouts and previous assumptions cannot supply the five failures. The plan records the reviewed assignments and the executor follows them on each replay.

Nine evaluations already qualify. Seven others ended band8 at 0/5 and have `run.options.skip.unclassified` set to `["band10"]` while band9 is measured. In the comparison's **Assigned bands** tables, review those evaluations after the first pass. For a complete band9 at 0/5, change `unclassified` to `assume_fail`. For a complete band9 with any pass, remove the entry's `run` selection to release band10. Leave an incomplete band on hold. Then repeat `inspect`, `execute --remaining`, and `report --with-summary`. Each release adds up to five requests. An absent skip declaration leaves all selected puzzles eligible, including for a newly added evaluation. To revise frozen memberships, copy the generation recipe to a new revision with a new stage ID, point the expanded experiment at its generated files and run `prepare`. Keep the original puzzle IDs and keys to reuse their scores. GLM 5.2 max and GLM 5.3 max have both band9 and band10 held until their baseline grades support two consecutive complete 0/5 bands. Invalid-format replies do not supply a failure. Review the measured baseline: if it supports the documented cutoff, change the two held bands to `assume_fail`; otherwise remove that entry’s `run` selection to measure them.

Claude Sonnet 5.6, Opus 5.6 and Fable 5.2 are scheduled for both new bands. Consult the [baseline measured results](comparisons/combined/report/workload-bands.csv) for the current scores and valid coverage; invalid-format replies are excluded from measured failures.

The held model and effort pairs in the initial plan are GPT-5.6 Sol medium, GPT-5.4 high, GPT-5.5 high, GPT-6 Sol high, GPT-6.2 Astra medium, GPT-6.3 Astra high and GLM 5.4 high for band10, plus GLM 5.2 max and GLM 5.3 max for both band9 and band10. The reports distinguish held points within the undecided population. Assumptions add no attempts, cost or tokens. The [baseline comparison](comparisons/combined/report/report.md) provides the common measured 40-prompt view.

### Reproduce the measured coverage in a fresh store

To collect the original 40 measured answers per evaluation before applying the published skips, use the same results root and evaluation IDs for both plans. This selects only the baseline entries included in the expanded plan. The commands submit hosted requests and the answers may vary on replay.

```bash
root='scratch/reproduce-ten-band/{evaluation}/results'
python -c 'import json,sys; print("\n".join(json.load(open(sys.argv[1]))["evaluations"]))' "$plan" |
  while IFS= read -r id; do
    benchmark-workflow execute --plan "$study/plans/combined.json" --evaluation "$id" --results-dir "$root" --remaining || exit 1
  done
benchmark-workflow execute --plan "$plan" --results-dir "$root" --remaining
benchmark-workflow report --plan "$plan" --results-dir "$root" --with-summary --output scratch/reproduce-ten-band/reports
```

Running just the expanded plan in an empty store also skips the 30 original points past the reviewed cutoffs. The combined denominator remains 50 per evaluation and the reports disclose the resulting measured coverage.

## Output validity

The exact-tuple grader accepts only the requested number of comma-separated integers (with its documented whitespace and parentheses allowances). Extra text, an incomplete list, an empty reply or an inability statement is `invalid_format` and supplies no correctness grade. Reports show correct / valid answers, invalid-format counts and valid coverage. Request usage remains included. This corrects the original benchmark, which incorrectly counted format errors as failures. Old raw score rows are preserved; their condition catalogs declare the corrected interpretation.

The shared [GPT](evaluations/gpt.json), [GLM](evaluations/glm.json) and [Claude](evaluations/anthropic.json) definitions now contain full count-specific system instructions in their evaluation stage options. The system text also requires: “If uncertain, still provide your best numeric answer in that format.” The user message contains the question and unchanged program. `{expected_count}` is filled for each instance. Edit `options.system_message` and `options.user_message` to customize the complete text; there is no wording-name parameter.

Rerun the original plan’s open invalid-format slots with the current instructions:

```bash
benchmark-workflow inspect --plan "$plan" --format text
benchmark-workflow execute --plan "$plan" --remaining
benchmark-workflow report --plan "$plan" --with-summary
```

Existing valid grades remain eligible. The [wording pilot](../answer-format-pilot/README.md) keeps the tested requests in separate stores, with explicit full-text configurations for each arm. The archived per-evaluation definitions retain their original instructions for historical reproduction.

## Choose a plan

**The table counts only the [original archived observations](executions/extended.json).** It shows how much each plan could reuse before the later measurements. Use `inspect --format text` for the live counts after collecting more evidence. **Open** counts repeats without a scored answer, including cancellations. An empty results directory needs the full target. Plans reuse compatible answers by evaluation ID, so their totals overlap. The other plans retain their original per-evaluation files and agent defaults. Check their settings with `inspect --format text` before running them.

| Plan | Prompts | Evaluations | Target | Scored | Open | Comparison |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| [Combined](plans/combined.json) | 40 | 37 | 1,480 | 533 | 947 | [All selected models and efforts](comparisons/combined/report/report.md) |
| [Medium](plans/medium.json) | 40 | 14 | 560 | 496 | 64 | [One medium effort per GPT model](comparisons/medium/report/report.md) |
| [Balanced medium](plans/balanced-medium.json) | 40 | 7 | 280 | 280 | 0 | [Corrected seven-model panel](comparisons/balanced-medium/report/report.md) |
| [Sol extension](plans/sol-extension.json) | 73 | 4 | 292 | 292 | 0 | [Three Sol models](comparisons/sol-extension/report/report.md) |
| [Full coverage](plans/full-coverage.json) | 80 | 15 | 1,200 | 800 | 400 | [Historical evaluations on the complete prompt union](comparisons/full-coverage/report/report.md) |
| [Original cutoff](plans/cutoff.json) | 77 | 4 | 230 | 228 | 2 | [Original selection](comparisons/cutoff/report/report.md) |

The combined plan contains 30 GPT evaluations across 15 models, four GLM evaluations across three models, and three Claude medium evaluations. The archived medium scores include 280 API and 216 ChatGPT answers. Those historical ChatGPT requests specified medium effort without provider confirmation of the effective effort. The seven-model view uses corrected explicit-medium API runs.

## Run selected evaluations

Use the keys in the plan's `evaluations` mapping as IDs. Repeat `--evaluation` to select several. Omitting it selects the whole plan. The first example runs one entry. The second finishes all outstanding entries, skipping completed repeats including incorrect answers.

```bash
benchmark-workflow execute --plan "$plan" --evaluation glm-5.4-high --remaining
benchmark-workflow execute --plan "$plan" --remaining
benchmark-workflow report --plan "$plan" --with-summary
```

For GPT only, the [medium subset](plans/medium.json) covers the original 14 models. This example runs those entries on Standard, then selects two more GPT evaluations from the combined plan.

```bash
benchmark-workflow execute --plan "$study/plans/medium.json" --remaining --param 'agent="api-standard-reason"'
benchmark-workflow execute --plan "$plan" --evaluation gpt-6.2-sol-xhigh --evaluation gpt-6.3-astra-medium --remaining
```

### Check completion

Repeat the offline preview with the same plan and results directory. `--output` also saves the displayed text.

```bash
benchmark-workflow inspect --plan "$plan" --format text --output scratch/coverage.txt
```

**Scored** counts requested repeats with an eligible grade, including wrong answers. **Remaining** counts gaps. The route columns show the configuration for future requests. A dash means the setting is unavailable. The report's execution evidence describes the routes actually recorded. For the individual prompt IDs and repeat numbers, look at `evaluations.<id>.missing_measurements` in the default JSON output.

```bash
benchmark-workflow inspect --plan "$plan" --output scratch/coverage.json > /dev/null
```

A complete combined plan has zero open repeats. Confirm that the summary lists every intended evaluation. With the supplied plan each needs 40 scored answers. Old cancelled attempts can still appear in the report after successful retries. If execution ends with `unscored-attempts`, check credentials, model access and service limits, then repeat `execute --remaining`.

After an interruption, rerun `execute --remaining` with the same run and results directories. You can change the agent, including switching from Claude login to API by omitting the login override. When settings change, the runner first exports verifiable journaled attempts under their original settings. It then uses the selected agent for failures and missing repeats. Correct and incorrect answers both satisfy a repeat. A changed prompt, answer or measurement condition needs a compatible grade of its own.

With the original settings, the runner resumes the same batch and submits only the jobs absent from its journal. Until export, `inspect` can count journaled replies as remaining. A request interrupted before its reply was saved may be charged again. If a legacy journal’s original settings or grader cannot be verified, the runner reports its location, retains it and proceeds using the durable scores.

## Add a model or effort

Add **one member** to `evaluations` in [plans/combined.json](plans/combined.json) for each new model and effort pair. The key is its evaluation ID. Keep existing keys to preserve earlier measurements. For an extra effort on a subset of models, add only the pairs absent from the plan. There is no directory to create or comparison list to maintain.

For example, the following fragment adds a high-effort entry. Replace `my-model` with a supported model and choose a unique ID and title. The provider model ID can contain slashes. The evaluation ID starts with a letter or digit and can include dots, underscores and hyphens.

```json
{
  "my-model-high": {
    "evaluation": "../evaluations/gpt.json",
    "title": "My model · high",
    "runtime": {
      "overrides": {"model": "my-model", "reasoning_effort": "high"}
    }
  }
}
```

- [GPT](evaluations/gpt.json) supplies `reasoning_effort` of `medium` by default. For that effort, just set `model`. To use Standard instead of Flex, put `"agent": "api-standard-reason"` alongside `overrides` inside `runtime`.
- For [GLM](evaluations/glm.json), reference `../evaluations/glm.json` and use `"overrides": {"model": "glm-5.4", "request_options": {"reasoning_effort": "high"}}`. The [provider configuration](crystal-zai.json) declares `"$merge": {"deep": ["request_options"]}`. The [pinned Crystal Lattice revision](../../../../../docs/crystal-lattice.md) keeps other agent options such as `thinking` when the plan sets effort.
- For [Claude](evaluations/anthropic.json), set `model` to the Messages API model ID. The shared definition sets `anthropic_reasoning_effort` to `medium`.
- Each shared file declares `condition_paths` once. The grid reads `model` and `reasoning_effort` for GPT, or `model` and `request_options.reasoning_effort` for GLM, from the effective agent settings. The title is a display label. Check the `Model` and `Effort` columns before executing.
- A preconfigured agent can supply both values. Omit `runtime.overrides` when neither the definition nor the entry needs to override them. An entry inherits any settings already in the shared file, including the GPT medium default. Use a separate shared definition without that default to let the agent choose the effort.
- To change just the scheduling, add `"execution": {"concurrency": 3}` inside the entry. Other nested defaults remain in effect. An array such as `stages` replaces the whole list.
- `evaluation` is relative to the plan. Paths inside the resolved evaluation, including an inline `runtime.crystal`, are relative to the referenced definition. Command-line paths start in your working directory.
- Only plans you edit gain the entry. The [combined comparison](comparisons/combined/comparison.json) uses every entry because it omits `runs`. Leave the pinned historical comparisons unchanged.

A new pair at one repeat should show 40 remaining. Inspect and run that ID, then rebuild the entire panel.

```bash
id=my-model-high
benchmark-workflow inspect --plan "$plan" --evaluation "$id" --format text
benchmark-workflow execute --plan "$plan" --evaluation "$id" --remaining
benchmark-workflow report --plan "$plan" --with-summary
```

### Increase repeats

Set `execution.repeats` in the shared definition to change its default, or add `"execution": {"repeats": 3}` to individual plan entries. Inspect the targets, run `execute --remaining` and rebuild with `report --with-summary`. Raising a fully measured 40-prompt evaluation from one to three repeats adds 80 calls. A change to a shared file affects every entry that inherits the setting. Changing a model, effort, prompt, answer key, system instruction or grading revision can require new measurements.

## Find the results and reports

The [combined comparison](comparisons/combined/report/report.md) shows accuracy alongside reasoning tokens per normative action. It divides total reasoning tokens by the reference actions for the same correct, measured attempts with usage. Models can solve different subsets. Read the effective-work table and the experimental normative-action table to compare within a band. The reasoning chart places each eligible prompt at its exact normative workload. The vertical lines and range labels use the [combined report profile](reports/combined-summary.json). The detailed CSV retains unscored attempts, including failed requests followed by a graded retry.

The `report` command prints the paths it wrote. For the balanced plans, paths below start in this directory. `<id>` is an evaluation ID. The combined plan and its comparison both use `combined` as their ID.

```text
plans/combined.json                  # membership, titles and individual settings
evaluations/gpt.json                 # shared GPT definition
evaluations/glm.json                 # shared GLM definition
evaluations/anthropic.json           # shared Claude definition
evaluations/<id>/
  results/
    scores.json                      saved attempts and grades after execution
    conditions.json                  agent, request and scoring revisions
    reports/<plan-id>/
      report.md                      individual report
      tables.csv
      charts/
comparisons/<comparison-id>/report/
  report.md                          cross-model summary
  tables.csv                         coverage and totals per evaluation
  points.json                        outcomes and associated observation IDs
  workload-bands.csv
  charts/
runs/<plan-id>/                      private journals and recovery files
```

- `--output DIR` on `report` writes `DIR/<id>/report.md` and `DIR/comparisons/<comparison-id>/report.md`. The saved scores stay in place.
- `--results-dir 'scratch/trial/{evaluation}'` selects a different store per evaluation. Use the same template on `inspect`, `execute` and `report`. Command-line paths start in your working directory. Without `--output`, individual reports follow the selected store and the comparison keeps its configured destination.
- `--run-dir DIR` moves only execution workspaces. Keep them private and retain them until pending work has been exported. The scores and conditions support later execution and reporting after `runs/` is discarded.

To customize tables or charts, copy the [model profile](reports/extended-model.json) or [summary profile](reports/extended-summary.json). Pass `--profile FILE` on `report` for individual reports or alongside `--comparison "$study/comparisons/combined/comparison.json"` for the summary. `--with-summary` uses both configured profiles.

## Change agents or collect an independent sample

For the GPT entries, `--param 'agent="codex-reason"'` uses a ChatGPT login at `~/.crystal/auth/chatgpt-auth.json`. `--param 'agent="api-flex-reason"'` selects Flex using `OPENAI_API_KEY`. `--param 'crystal="./my-config.json"'` selects a file relative to your working directory. Supply either or both to `inspect` and `execute`. Evaluation overrides and tool restrictions still apply. Values inherited from the agent can change with the selection. **An override applies to every selected evaluation.** Use `--evaluation` or a compatible subplan when agents differ across providers.

Changing only the agent name, authentication, endpoint or service tier reuses completed repeats. To collect an independent sample, select an empty results directory. This example can submit **560 requests** across the medium panel. Keep external files with credentials private. If custom plugins generate instructions or read them from other files, isolate changed inputs in a new store. For offline reports on changed instructions, reference the corresponding agent and file in the evaluation entry.

```bash
medium="$study/plans/medium.json"
fresh='scratch/api-reproduction/{evaluation}'
benchmark-workflow execute --plan "$medium" --remaining --results-dir "$fresh" --param 'agent="api-standard-reason"'
benchmark-workflow report --plan "$medium" --results-dir "$fresh" --with-summary --output scratch/api-reports
```

### Merge independent results

For two contributors who measured different evaluations or prompts, give `merge` their result directories and a separate destination. Here each contributor supplied a tree of `<evaluation-id>/scores.json` and `conditions.json`. Use `--from-results '.../evaluations/{evaluation}/results'` for a copy of a default tree. The merge and report steps run offline.

```bash
joined='scratch/joined/{evaluation}'
benchmark-workflow merge --plan "$plan" --from-results 'scratch/a/{evaluation}' \
  --from-results 'scratch/b/{evaluation}' --results-dir "$joined"
benchmark-workflow inspect --plan "$plan" --results-dir "$joined"
benchmark-workflow report --plan "$plan" --results-dir "$joined" --with-summary --output scratch/joined-reports
```

To repeat the same measurements in one store, pass `--param new_run=true` to `execute` in place of `--remaining`. Two observations of repeat 1 still cover only repeat 1. When independent runs overlap, select invocation IDs with `report --evaluation ID --run INVOCATION` for one model and `runs` in a separate comparison file for the summary. Use `"overlap": "pool-attempts"` only for intentional pooling in a comparison. The [workflow guide](../../../../../docs/benchmark-workflow.md#merge-independent-results-offline) covers merge behavior.

## How the panels relate

[The extended revision](extended.json) preserves the same experiment and evaluation stores. Its [80-prompt recipe](extended/generation.json) adds three prompts to the original 77. The Sol study used 73 of the original prompts. The balanced panel reused 37 of those and added the three new ones. The [frozen groups](generation/extended/groups.json) identify each population and the 8–23 through 512–799 effective bands. Every extended plan uses `sample_group` to select a population. The original 77-prompt revision, its original bands and its per-model omissions remain in [experiment.json](experiment.json) and [cutoff.json](plans/cutoff.json).

New plans can reference additional evaluation files or choose another frozen group. Keep a distinct plan ID and comparison path for each report set. The shared `scores.json` stores are independent of plan and group membership.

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
cutoff="$study/plans/cutoff.json"
benchmark-workflow report --plan "$cutoff" --with-summary --output scratch/cutoff
```

Open `scratch/cutoff/comparisons/cutoff/report.md` and `scratch/cutoff/<evaluation-id>/report.md`. The check totals are 94 correct, 134 incorrect and two cancelled requests. Omit `--output` to replace the generated reports here. The comparison uses the [original invocation selection](comparisons/cutoff/comparison.json). Its checks reject a partial or changed historical sample.

To inspect the request selection and preview a shorter, table-only report for one model, run

```bash
benchmark-workflow inspect --plan "$cutoff" --execution "$study/executions/historical.json"
benchmark-workflow report --plan "$cutoff" --evaluation gpt-5.6-terra-medium \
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
benchmark-workflow execute --plan "$cutoff" --remaining --results-dir "$fresh" \
  --evaluation gpt-6-luna-medium
benchmark-workflow execute --plan "$cutoff" --remaining --results-dir "$fresh"
benchmark-workflow report --plan "$cutoff" --results-dir "$fresh" --output scratch/fresh-reports
benchmark-workflow report --plan "$cutoff" --results-dir "$fresh" \
  --comparison "$study/comparisons/current/comparison.json" --output scratch/fresh-reports
```

The fresh comparison is `scratch/fresh-reports/comparisons/current/report.md`. Reusing the same `--results-dir` appends evidence and skips completed repeats. **With the included scores and no override, `execute --remaining` would retry the two cancelled GPT-5.6 Terra requests.** The 78 unscheduled combinations remain outside execution. The default summary stays pinned to the original invocations. Use the [current comparison](comparisons/current/comparison.json) to include additional results.

To change conditions, copy the experiment, edit the evaluation definition and its plan entry, and select the current comparison. `run.options.omit` gives explicit instance IDs grouped by reason. Removing an ID makes it eligible. For offline reporting after changing a selection, use `execute --param prepare_only=true` with the revised plan and results directory to save the new classifications. See the [plan guide](../../../../../docs/benchmark-workflow.md) for merge and path options.

## Historical scope and verification

The original study combined earlier GPT-6 Luna observations with a staged sweep. Terra started at 29 listed calculations. Later stages could stop after a whole upper band had at least five measured failures, no successes and no unresolved requests. The plan preserves the resulting assignments regardless of the order or outcomes of fresh requests.

The [execution record](executions/historical.json) maps every evaluation and phase to its source and checksums. The import checked the exact prompt and expected answer, regraded each available reply, and reconciled usage, elapsed time and all 52 original model-band rows. The earlier paired study supplied 32 additional ordered prompts. Those are outside the shuffled study. The scored exports retain original request IDs and timestamps. Raw replies and sessions stay local.

For the original cutoff plan, each `evaluations/<id>/results/` contains `scores.json`, `conditions.json`, saved unclassified omissions and `report/`. The two cancellations have no usage or route data. Invalid answer formats count as wrong. Unscheduled prompts carry no assumed pass or fail. The [comparison data](comparisons/cutoff/report/points.json) distinguishes those omissions from attempted but unresolved prompts.

The [original study and archived plots](../../../shuffled-cutoff/experiment.md) and [historical release guide](../../../../../docs/results.md) describe earlier evidence. The [migration workflow](migration.json) is for maintainers with access to the private journals. It is separate from all public reproduction commands above.
