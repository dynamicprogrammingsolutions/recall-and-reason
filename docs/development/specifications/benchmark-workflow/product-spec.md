# Benchmark workflow product specification

The benchmark workflow defines how an experiment binds versioned inputs to evaluations, records model observations, and publishes reproducible reports. The frozen-prompt workflow, ordered generation, and named generation reports are implemented. Ordered evaluation execution and its trial-completion interface are proposed. Examples illustrate a particular configuration or handler.

## Concepts and ownership

| Term | What it identifies |
| --- | --- |
| Benchmark | A family of tasks, such as arithmetic grids or factual recall. |
| Experiment | A versioned definition of the inputs, preparation stages, and available comparisons for a particular study. It can live outside Git. |
| Instance | One identifiable input to the study. It can be a finished prompt, a structured puzzle, or parameters for constructing a trial. A presentation identifies the form shown to a model. |
| Evaluation | One named procedure and model condition. Its ID is the plan selector. Its title is the label readers see. |
| Plan | An explicit selection of evaluations for one experiment, with an optional default comparison. Adding an evaluation file alone does not enroll it. |
| Trial and repeat | A trial is the evaluation's unit of completion. A repeat is another intended measurement of that unit. An arithmetic trial can consist of one question. A cache experiment can require two calls in sequence. |
| Request and attempt | A request is the input submitted to the model. An attempt records an actual submission, including a retry or operational failure. A single request can contain several scored items. |
| Run and comparison | A run identifies an invocation and its evidence. A comparison selects evaluations, invocations and a cohort for a report. One run can appear in several comparisons. |

<a id="define-an-experiment-and-its-plan"></a>

## Experiment configuration and plan membership

| Document or field | Public contract |
| --- | --- |
| Plan | `experiment` references one experiment. `evaluations` maps explicit evaluation IDs to their configuration files. `comparison` optionally references the default comparison. An evaluation file participates only when its ID appears in this mapping. |
| Experiment | `id` and `title` identify the study. `workflows.generation` references `generation.json`. The frozen-prompt workflow binds the cohort, groups, metrics, provenance, and scorer through `inputs.samples`, `inputs.groups`, `analysis.metrics`, `analysis.analysis_provenance`, and `scoring.grader`. `reports.per_model` and `reports.summary` select independent profiles. |
| Evaluation | `id` matches the plan key. `title` labels the result. `conditions.model` and `conditions.effort` declare the condition. `runtime.crystal`, `runtime.agent`, and `runtime.overrides` select and configure the runtime. `execution` defines repeat count, concurrency, pacing and timeout. |
| Runtime and routing | The Crystal configuration supplies the provider, agent, instructions and tool restrictions. The runtime receives supported overrides, including `model`, `reasoning_effort` and `enable_flex_processing` where applicable. `execution.expected_auth_mode` and `execution.expected_service_tier` check observed routing. Failed checks are operationally unscored. Reports distinguish the display title, requested settings and available delivery evidence. |
| Comparison | `experiment` identifies the study. `runs` selects invocation IDs by evaluation. `sample_ids` optionally narrows the cohort. `overlap` specifies how to aggregate independent observations of the same point. `profile` overrides the experiment's summary profile. An explicit CLI `--profile` takes precedence. |

A new condition has its own evaluation ID, configuration and evidence. Adding its reference to a plan makes it eligible for execution. Comparisons pinned to earlier invocation IDs retain their selections. [Independent evaluations](requirements.md#bwf-007) · [Runtime evidence](requirements.md#bwf-008)

<a id="obtain-fresh-measurements"></a>
<a id="use-separate-output-locations"></a>

### Path resolution and defaults

An experiment can run outside Git. A reference in a configuration file resolves relative to that file. [Outside-Git execution](requirements.md#bwf-023) A relative CLI path resolves from the working directory. `paths` and its two keys are optional. Each root resolves independently. A CLI override takes precedence over an experiment setting, which in turn takes precedence over the default.

| Root | CLI override | Experiment setting | Default relative to the experiment |
| --- | --- | --- | --- |
| Disposable execution state | `--run-dir` (also `--workspace` in the frozen-prompt workflow) | `paths.run_dir` | `runs/{plan}` |
| Durable evaluation evidence | `--results-dir` | `paths.results_dir` | `evaluations/{evaluation}/results` |

The run and results directories must be disjoint. A literal shared results directory holds `scores.json` and `conditions.json` directly. Rows retain their evaluation IDs. A report's `--output` changes the report destination independently of the evidence selected by `--results-dir`. [Durable results](requirements.md#bwf-004)

<a id="rebuild-a-published-experiment"></a>
<a id="run-a-plan-and-find-its-results"></a>
<a id="inspect-extend-and-combine-measurements"></a>

## Command interface and measurement lifecycle

The current plan interface uses `benchmark-workflow COMMAND --plan PLAN`. `PLAN` is a plan file path. `ID` in `--evaluation ID` denotes a plan entry. The configured agent and its credentials are required for hosted submissions. Inspection and report generation operate on local definitions and saved evidence.

| Operation | Selection and observable effect |
| --- | --- |
| `inspect --plan PLAN` | Returns resolved evaluations, conditions, coverage targets, and missing measurements without provider calls. `--evaluation ID`, `--execution FILE`, or `--comparison FILE` narrows inspection. |
| `execute --plan PLAN --remaining` | Submits missing compatible measurements. `--evaluation ID` restricts the selection. A scored incorrect answer completes its repeat. Complete coverage results in zero submissions. `--retry-unscored` specifically retries operationally unscored attempts. |
| `execute --plan PLAN --new-run` | Appends independent observations under a fresh invocation ID, including for previously completed points. |
| `execute --plan PLAN --evaluation ID --replace OBSERVATION_ID` | A scored replacement supersedes the designated observation. The original remains inspectable. |
| `execute --plan PLAN --prepare-only` | Saves the selected evaluator's non-measured point classifications without provider calls. Ordinary execution uses the same decisions. |
| `report --plan PLAN` | Rebuilds standalone model reports offline. `--evaluation ID` and `--run ID` restrict evidence. `--profile FILE` selects an alternate reporting profile. |
| `report --plan PLAN --comparison FILE` | Rebuilds the specified comparison offline. Its definition selects evaluations, invocations and cohort. |
| `report --plan PLAN --with-summary` | Rebuilds the standalone reports and the plan's default comparison offline. A published experiment with retained inputs and results supports this operation without a preceding execution. |

Increasing repeats or extending the cohort adds only missing compatible measurements. A changed answer key or measured condition can require new observations. Relabeling an evaluation or editing report groupings preserves compatible measurements. Concurrent submissions to the same destination must avoid purchasing the same missing measurement twice. A failed export is recoverable. [Plan coverage](requirements.md#bwf-013) · [Result durability](requirements.md#bwf-004)

**Example — two independent destinations.** With `--run-dir fresh/runs --results-dir fresh/results`, selected and remaining executions share those roots. `report --plan PLAN --results-dir fresh/results --output fresh/reports` then reads the new observations and writes standalone reports under `fresh/reports/<evaluation-id>/`. A comparison over these observations must select the corresponding invocation IDs or compatible unpinned evidence.

**Import and merge.** The current low-level command `benchmark-workflow import --config WORKFLOW --workspace DIR --from-run RUN_A --from-run RUN_B` collects historical evidence through a declared standard import stage. The target plan-level merge reconciles inputs, requests, evaluation conditions, and scoring identities across independent result stores. It preserves complementary coverage, counts identical reimports once, and retains independent overlapping observations until an explicit selection or aggregation such as `overlap: "pool-attempts"`. The plan-level merge command spelling is open. [Independent executions](requirements.md#bwf-015)

### Files after execution

A frozen-prompt run that exports measurements produces the following entries under the default roots. Placeholders denote IDs from the plan or completed execution. Files listed under the batch are local recovery artifacts.

```text
<experiment>/
  evaluations/<evaluation-id>/results/
    scores.json                       accumulated measured attempts, across invocations
    conditions.json                   configuration and scorer revisions used by those attempts
    point-results/<revision>.json     only for an evaluator that exports classifications
  runs/<plan-id>/
    execution.json                    current invocation and participating evaluations
    <invocation-id>/<evaluation-id>/<batch-id>/
      invocation.json                 resolved settings for this batch
      selection.json                  selected instance IDs
      samples.lock.json               local copy of the frozen input
      requests.jsonl                  private request and response journal
      scores.json                     this batch's local scored rows
```

`evaluations/<evaluation-id>/results/scores.json` accumulates measured attempts across invocations. Each row identifies the evaluation, invocation, input, repeat, attempt, outcome and its revision in `conditions.json`. When present, `point-results/` stores evaluator classifications separately. Offline reports and subsequent coverage checks read the durable results. An interrupted invocation uses its local workspace for recovery. The complete `runs/` tree is disposable after export. Raw messages and journals remain private. [Durable results](requirements.md#bwf-004)

### Files after report generation

With separate default evaluation result directories, `report --plan PLAN --with-summary` produces the following additional files.

```text
<experiment>/
  evaluations/<evaluation-id>/results/report/
    report.md                         standalone model report
    report-inputs.json                source revisions and selection used in this build
  comparisons/<comparison-id>/report/
    report.md                         cross-evaluation summary
    report-inputs.json                source revisions and comparison selection
```

A profile may add tables, charts and supporting data. A successful report rebuild replaces the selected bundle. Execution leaves earlier reports at their last build. With `--output DIR`, standalone entry files resolve to `DIR/<evaluation-id>/report.md` and the summary to `DIR/comparisons/<comparison-id>/report.md`. A copied profile can produce a preview from the same scores. [Report profiles](requirements.md#bwf-009)

### Example — published arithmetic pilot

The example plan is `benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/plans/luna-terra.json`. `benchmark-workflow report --plan PLAN --with-summary` produces its pinned comparison at `comparisons/luna-terra/report/report.md` beneath the experiment. For `--evaluation gpt-6-luna-medium-flex --profile PROFILE --output preview`, the pilot's `reports/measured-accuracy.json` profile produces `preview/gpt-6-luna-medium-flex/report.md`. The example selects `api-flex-reason` from the evaluation’s `crystal.json`. Its published configuration supplies the model, reasoning effort and Flex overrides. The pilot uses Python 3.10+ and the `plots` package extra. Hosted measurements additionally require its Crystal Lattice plugins and `OPENAI_API_KEY`. These prerequisites and selections are scoped to this example. [Pilot plan](../../../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/plans/luna-terra.json) · [Installation and runnable examples](../../../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md) · [Hosted setup](../../../../docs/crystal-lattice.md)

<a id="configure-generation-and-evaluation-stages--proposed"></a>

## Generation, evaluation and report stages

| Declaration | Contract |
| --- | --- |
| `generation.json` | Required for every experiment. Its `stages` list declares generation order. With `stages: []`, the evaluation receives the declared instance configuration unchanged. Inputs may be structured instances, ready-to-send prompts, or trial parameters. |
| Evaluation `stages` | Ordered, author-defined operations for one evaluation. The evaluation controls request construction and the completion boundary of its trials, including trials requiring multiple ordered requests. |
| Stage `id`, `use`, `options` | The ID identifies the stage within its owner. `use` identifies a callable as `package.module:function` or `relative/file.py:function` relative to the declaring file. The optional `options` object belongs to that callable. |
| `reports` | A stage or comparison may declare zero or more named reports. A report reads saved stage artifacts independently of execution. All later stages remain runnable when every report is skipped. |

The plan and experiment retain their version 1 document headers. An array in the generation recipe’s `stages` field selects ordered preparation; existing version 1 stage mappings retain their named low-level dispatch. The recipe version may be omitted or set to `1`. A preparation-only plan may have an empty `evaluations` mapping. `inspect --plan PLAN` lists ordered stage and report directories even before preparation. [Configurable stages](requirements.md#bwf-002) · [Request construction](requirements.md#bwf-016) · [Optional reports](requirements.md#bwf-021)

<a id="output-directories-after-a-staged-run--proposed"></a>

### Output directories after a staged run

Generation stages and their reports write the generation portion of this layout. Evaluation-stage and comparison-report locations below are the proposed extension. Building a named report produces its own directory. Paths below are relative to the experiment root.

```text
<experiment>/
  generation/<generation-stage-id>/
    <generation handler's artifacts>
    reports/<report-id>/                  when this stage report is built
  evaluations/<evaluation-id>/results/<evaluation-stage-id>/
    <evaluation handler's artifacts>
    reports/<report-id>/                  when this stage report is built
  comparisons/<comparison-id>/reports/<report-id>/
    <comparison report's artifacts>       when this comparison report is built
  runs/<plan-id>/                         disposable execution state, when used
```

The handler defines the filenames, formats and nesting within its directory. The configuration identifies the owning directory even when filenames depend on the input. The existing frozen-prompt adapter retains its `results/scores.json` and `report/report.md` paths. [Artifact locations](requirements.md#bwf-019)

<a id="implement-a-stage-or-report-handler"></a>

### Handler interface

A stage or report is a Python callable invoked as `handler(ctx, **options)`. An artifact-producing handler may return `None`. Its files carry the result. A raised exception fails the operation. Generation handlers and their reports receive the following context. Evaluation-stage dispatch remains proposed.

| Member | Contract |
| --- | --- |
| `ctx.output_dir` | Writable `Path` for this stage or report. |
| `ctx.experiment_dir` | Path to the owning experiment root. |
| `ctx.stage_dir(stage_id, *, evaluation=None)` | Path to the named generation stage, or to the named stage of the specified evaluation, under the configured roots. |
| `ctx.generation_config` | Parsed generation document, including all author-defined keys. Available to the evaluator with zero generation stages. |

The handler may read multiple saved stages and produce an arbitrary file tree. `inputs`, `outputs`, and `entry` are optional author conventions. An execution handler defines what completes a trial. How it exposes completion to `inspect` and `--remaining` remains open. Inspection must remain provider-free.

<a id="select-a-stage-or-named-report"></a>

### Stage and report selectors

| Command form | Observable effect and availability |
| --- | --- |
| `benchmark-workflow prepare --plan PLAN` | Runs the declared generation sequence in order. With `stages: []` there are no stage outputs. |
| `benchmark-workflow report --plan PLAN --stage generation/STAGE --report REPORT` | Builds the named report from saved generation artifacts. With `--output DIR`, the destination is `DIR/generation/STAGE/reports/REPORT/`. |
| `benchmark-workflow report --plan PLAN --stage evaluations/ID/STAGE --report REPORT` | Proposed. Builds the report owned by the selected evaluation stage. |
| `benchmark-workflow report --plan PLAN --comparison FILE --report REPORT` | Proposed. Builds the named comparison report from its selected evidence. |

A report rebuild writes its own output. Durable measurement identities survive reruns. The treatment of obsolete derived files and previously generated nested reports when a stage reruns is an open product decision. Generation dispatch creates or reuses its output directory and leaves updates to the handler. Reports rebuild on explicit selection. The runner does not delete obsolete files or claim that all existing reports are current.

### Example — one grid, two presentations

The following illustrative target configuration uses benchmark-owned stage names, handlers, options, and report names. The runnable [paired-grid preparation example](../../../../benchmarks/arithmetic/experiments/paired-grid/README.md) implements the generation portion and provides the saved program, analysis and workload report. Its `generation.json` prepares **one** structured puzzle, then analyzes it. The named report can run immediately after analysis.

```json
{
  "stages": [
    {"id": "generate", "use": "stages/grid.py:generate", "options": {"seed": 42076, "size": 4}},
    {"id": "analyze", "use": "stages/grid.py:analyze", "reports": [
      {"id": "difficulty-coverage", "use": "stages/grid.py:coverage"}
    ]}
  ]
}
```

The version 1 `experiment.json` binds the study to its generation recipe.

```json
{"version":1,"kind":"experiment","id":"paired-grid","title":"One grid, two presentations",
 "workflows":{"generation":"generation.json"},
 "paths":{"run_dir":"runs/{plan}","results_dir":"evaluations/{evaluation}/results"}}
```

`plans/grid.json` selects the two evaluations.

```json
{"version":1,"kind":"evaluation-plan","id":"grid","experiment":"../experiment.json",
 "evaluations":{"table-medium":"../evaluations/table-medium/evaluation.json",
                "javascript-medium":"../evaluations/javascript-medium/evaluation.json"},
 "comparison":"../comparisons/table-and-javascript/comparison.json"}
```

`comparisons/table-and-javascript/comparison.json` defines a report across the two presentations. This example omits `runs`, so its selection follows compatible plan evidence.

```json
{"version":1,"kind":"comparison","id":"table-and-javascript","title":"One grid, two presentations",
 "experiment":"../../experiment.json",
 "reports":[{"id":"model-comparison","use":"../../stages/grid.py:compare"}]}
```

`evaluations/table-medium/evaluation.json` declares the table evaluation. Its adjacent `crystal.json` supplies the agent. The `stages/grid.py` references in this example denote author-provided callables.

```json
{
  "version": 1, "kind": "evaluation", "id": "table-medium", "title": "Luna · medium · positional table",
  "conditions": {"model": "gpt-6-luna", "effort": "medium"},
  "runtime": {"crystal": "crystal.json", "agent": "api-flex-reason", "overrides": {
    "model": "gpt-6-luna", "reasoning_effort": "medium", "enable_flex_processing": true}},
  "execution": {"repeats": 1},
  "stages": [
    {"id": "render", "use": "../../stages/grid.py:render", "options": {"presentation": "positional-table"}},
    {"id": "execute", "use": "../../stages/grid.py:evaluate"},
    {"id": "score", "use": "../../stages/grid.py:score", "reports": [
      {"id": "accuracy", "use": "../../stages/grid.py:accuracy"}]}
  ]
}
```

The second evaluation changes its ID and title and sets `options.presentation` to `javascript`. Either can use a different rendering function. Both read `generation/generate/`, and each produces separate prompt identities and scores under its evaluation directory.

**Example — an ordered request pair.** An experiment that constructs requests during execution can use `{"instances": [{"id": "pair-01", "seed": 7}], "stages": []}` as its entire generation file. Preparation leaves this instance configuration unchanged. Its delivery to an execution-time trial handler is the proposed evaluation behavior. `instances` in this example is author-defined input. The workflow imposes no frozen prompt, key, parser, or universal scoring record on those stages. [Configurable stages](requirements.md#bwf-002) · [Request construction](requirements.md#bwf-016)

**Example — report handler.** In the paired-grid configuration, `coverage` consumes its owner's `counts.json` and emits one text file per populated label. Given `{"easy": 2}`, its output includes `generation/analyze/reports/difficulty-coverage/bands/easy.txt`. No file declaration is required.

```python
import json

def coverage(ctx):
    source = ctx.stage_dir("analyze") / "counts.json"
    counts = json.loads(source.read_text(encoding="utf-8"))
    for label, count in counts.items():
        if count:
            page = ctx.output_dir / "bands" / f"{label}.txt"
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text(f"{count} instances\n", encoding="utf-8")
```

## Configurable reports

A profile chooses what readers see without changing the saved evidence. The pilot opens `reports.per_model` for each evaluation and `reports.summary` for the comparison. Each profile selects its own `stages.report.use` callable. The configured reporter owns its `options`, including metric IDs, visible labels, charts, scales, grouping roles, titles, and commentary. A calculation-dependent finding is recomputed from the selected measurements. A static note remains author text. Per-model and summary choices are independent. [Report profiles](requirements.md#bwf-009) · [Interpretable statistics](requirements.md#bwf-006)

The frozen cohort includes skipped points. In `groups.json`, a dimension can identify workload bands and a second dimension experimental directions. For example, an integer workload band `[8,24)` includes values 8 through 23. A report can show one table per direction and one row per band. One instance may appear in multiple tables. Overall totals count the instance once. Attempts retain their own identities. Backfilling metrics leaves frozen membership intact until a different grouping revision is selected. [Frozen membership](requirements.md#bwf-010)

**Measured and assumed results.** The frozen-prompt pilot supports a plan entry with `evaluation` and `run` instead of a plain file reference. Its `run.use` accepts options that can select instance IDs or metadata labels for one evaluation. It emits assumed pass, assumed fail or unclassified records. Reports read the saved decision. The public point record uses `sample_id`, `basis` (`assumed` or `unclassified`) and `outcome` (`pass`, `fail` or `null`). Actual measured evidence takes precedence. An unknown point lacks evidence. An unresolved point has insufficient evidence for the evaluation’s resolution rule. Measured point accuracy divides measured passes by resolved measured points. Combined success divides measured plus assumed passes by the unique selected cohort. **Hypothetical counting example.** 10 measured passes, 40 measured fails, 10 assumed passes and 10 assumed fails give **10/50 measured** and **20/70 combined**. An assumed point contributes zero model attempts and no observed usage or cost. A changed evaluator option can make it eligible for measurement later. [Measured and assumed outcomes](requirements.md#bwf-011)

## Publication, migration, and reproduction

A publication contains the generation inputs or reproducible recipe, cohort and group revisions where applicable, required handlers, model and runtime definitions, plan, comparison selections, scored or statistical exports, report profiles, and final per-model and summary reports. Each report identifies source revisions, evidence coverage, units, and available cost estimates. A reader can reproduce the report offline or repeat the procedure with local credentials. Newly obtained answers may vary. Raw replies, provider messages, request journals, sessions, and credentials remain outside the publication. [Reproducible inputs](requirements.md#bwf-001) · [Publication package](requirements.md#bwf-020)

Batch evidence preserves the ordered request context and its mapping to each item score. Multi-call trial evidence records the calls in order, their status and their usage. Cost and tokens accrue once per actual request, including in overlapping report views. Reference keys stay outside model requests. [Request accounting](requirements.md#bwf-022) · [Execution recovery](requirements.md#bwf-003)

## Historical studies

An offline backfill verifies available identities, preserves original scores, and identifies its analysis revision and matched, unmatched, and excluded records. Historical migration retains the original mixed evidence in an ignored archive, raw copies in local execution storage, and a reconciled mapping to per-evaluation results. Historical publications explain the study question, original populations, units and limitations, and identify later corrections. Reconciliation precedes retirement of duplicate working copies. [Backfill](requirements.md#bwf-005) · [Migration](requirements.md#bwf-012) · [Historical comparability](requirements.md#bwf-018)

<a id="reader-and-contributor-documentation"></a>

<a id="run-and-authoring-instructions"></a>

## Documentation deliverables

Each published benchmark and experiment has standalone instructions in its own directory covering prerequisites, commands, outputs and interpretation. The general run guide explains how to execute existing plans. The development guide teaches creating or changing benchmarks with small grid and batched-recall examples. [Documentation requirement](requirements.md#bwf-017)
