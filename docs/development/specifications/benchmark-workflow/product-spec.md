# Benchmark workflow product specification

A workflow connects an experiment’s inputs, its evaluations and the reports that readers can reproduce. An author may supply every handler or reuse a facility for a particular operation. A handler that reads a grid and produces a workload table needs only the stage contract. A handler that also uses the frozen-prompt scorer adopts that scorer’s input and evidence conventions.

The [requirements](requirements.md) track delivery and verification.

## Concepts and ownership

| Owner | Contract |
| --- | --- |
| Workflow | Resolves configuration references and paths, selects evaluations, calls stages in order, and locates optional named reports. |
| Reusable facilities | Supply particular services such as Crystal Lattice execution, request journals, incremental measurements, scoring, grouping, or report profiles. Each defines what its callers must supply and what they can rely on. |
| Benchmark or experiment | Defines the task, instance representation, trial boundary, request construction, artifact formats, and interpretation of its measurements. Its handlers own their options and may reuse facilities independently. |

A **benchmark** defines a family of tasks. An **experiment** is one versioned study within a benchmark. An **instance** is an input identified by that study. It may be a prompt, a structured puzzle or a set of parameters. A **presentation** is the form shown to a model when one is used.

An **evaluation definition** describes a procedure and its defaults. A **plan** selects evaluations for one experiment. An **evaluation** is the named, configured use of a definition under one plan key. A **run** identifies an invocation and its evidence. A **comparison** selects evidence across evaluations. A run can contribute to multiple comparisons.

A **stage** performs work whose output may be required downstream. A **report** is independently selectable and reads saved evidence. Omitting every report leaves the stage sequence usable. Required analysis belongs to a stage even if it emits a human-readable table.

<a id="define-an-experiment-and-its-plan"></a>

## Experiment configuration and plan membership

Version 1 plan, experiment and comparison documents have an `id` and `kind`. A plan uses `kind: "evaluation-plan"`. Evaluation definitions use `version: 1` and `kind: "evaluation"`. Their identity rules depend on the reference form below. Paths in definitions resolve from their declaring files. The [evaluation reference rules](#evaluation-references-and-overrides) also govern paths in inline overrides. Relative CLI paths resolve from the working directory. Experiments may live outside Git. [BWF-023](requirements.md#bwf-023)

| Document | Fields interpreted by the workflow |
| --- | --- |
| Plan | `experiment` references the study. `evaluations` maps IDs to explicit references, optionally with overrides. Only these entries belong to the plan. An empty mapping permits preparation alone. `comparison` can reference a default comparison. |
| Experiment | `id` and `title` identify the study. `workflows.generation` points to the required `generation.json`. `paths` is optional. Optional `inspection.use` and `inspection.options` select and configure a benchmark inspector. |
| Generation | `stages` is an ordered list. Other input keys and their structure belong to the author. With `stages: []`, preparation performs no transformation and evaluation consumes the original configuration. |
| Evaluation | The resolved `id` is the plan key. The resolved `title` is a nonempty display name. The ordered `stages` list defines the procedure. An optional `merge` declaration selects the handler for combining independently stored results. Model, agent, scoring and execution settings depend on the handlers selected. |
| Comparison | `experiment` identifies the study. Its optional `reports` list declares independent readers of the saved evidence. Selection of specific scored runs and samples is part of the scored comparison facility. |

### Evaluation references and overrides

Every entry in `evaluations` explicitly names a definition file. Multiple entries may name the same file. Both reference forms can coexist in one plan. [BWF-025](requirements.md#bwf-025)

| Value at `evaluations[ID]` | Resolution |
| --- | --- |
| A path string | Selects a standalone evaluation file. Its declared `id` must match `ID`. |
| An object with an `evaluation` path | Selects a definition and supplies overrides. A shared definition can omit `id`. A standalone definition that declares an `id` retains the matching-ID check. |

Both reference forms resolve relative to the plan. Within the composed evaluation, all relative paths resolve from the referenced definition’s directory, including local `use` references and paths supplied by inline overrides. A plan-owned `run` declaration retains the plan as its base. The key `ID` identifies the evaluation for selection, `{evaluation}` in result paths and comparisons. Renaming a file or changing a display title preserves that identity. Each entry can select a different definition with its own handlers.

The `evaluation` reference and optional plan-owned `run` declaration stay outside the override fields. The entry supplies settings such as `title`, `stages` and handler options. The definition supplies the document kind and version. If an entry repeats `id`, `kind` or `version`, those values must agree with the plan key and definition. Objects merge recursively, omitted fields retain their defaults, and an array or scalar replaces the earlier value in full. Overriding `stages` therefore supplies the entire ordered list. The resulting configuration must contain a nonempty `title` and an ordered `stages` list. The file and other entries remain unchanged. Invocation parameters stay separate from this composition.

**Example of two evaluations sharing a definition.** The following `evaluations/local.json` uses a benchmark-defined `settings` object.

```json
{
  "version": 1,
  "kind": "evaluation",
  "settings": {"threads": 2, "sizes": [8, 16]},
  "stages": [{"id": "measure", "use": "local_bench:measure"}]
}
```

The corresponding `plans/sample.json` selects two configurations of that stage.

```json
{
  "version": 1,
  "kind": "evaluation-plan",
  "id": "sample",
  "experiment": "../experiment.json",
  "evaluations": {
    "small": {"evaluation": "../evaluations/local.json", "title": "Small"},
    "large": {
      "evaluation": "../evaluations/local.json",
      "title": "Large",
      "settings": {"sizes": [32]}
    }
  }
}
```

`small` sees sizes `[8, 16]` and `large` sees `[32]`. Both see `threads: 2`. The default measurement directories are `evaluations/small/results/measure/` and `evaluations/large/results/measure/`. An additional configuration of this procedure needs only another plan entry. No copy of the definition or existing results is required.

### Trust and external effects

A `use` reference can load an installed Python module or a local Python file. Configurations, profiles, and referenced code require the same trust as a Python program run by the caller. The workflow provides no sandbox. An offline operation may execute Python and access local files. The no-provider-call guarantees below assume conforming handlers. Structural inspection reads declarations without running handlers. An optional `inspection.use` can execute trusted Python to inspect coverage. The grid inspector can run classification logic when a saved classification is absent. Report generation runs the selected reporter.

<a id="obtain-fresh-measurements"></a>
<a id="use-separate-output-locations"></a>

### Path resolution and defaults

`paths` and both keys within it are optional. Each command-line override takes precedence over its corresponding configuration field. An omitted setting uses the experiment-relative default.

| Root | CLI override | Experiment field | Default |
| --- | --- | --- | --- |
| Disposable workspace | `--run-dir` | `paths.run_dir` | `runs/{plan}` |
| Retained results | `--results-dir` | `paths.results_dir` | `evaluations/{evaluation}/results` |

Templates expand `{plan}` to the plan ID and `{evaluation}` to the evaluation ID in either settings or CLI overrides. The run workspace is shared across plan entries, so its path cannot contain `{evaluation}`. The two roots must be disjoint. The frozen-prompt executor also accepts `--workspace` for `--run-dir`.

A results path without `{evaluation}` can deliberately point several evaluations at the same directory. The workflow preserves the specified path. A handler writing shared data owns naming, coordination of concurrent writes and preservation of earlier evidence. A benchmark can also keep per-evaluation defaults while writing a shared artifact under `ctx.experiment_dir / "results"` by convention. A comparison can read either location. No extra nesting is required solely to prevent potential name collisions. [BWF-004](requirements.md#bwf-004) · [BWF-019](requirements.md#bwf-019)

<a id="configure-generation-and-evaluation-stages--proposed"></a>
<a id="generation-evaluation-and-report-stages--proposed"></a>

## Generation, evaluation and report stages

An ordered stage declaration contains `id`, `use`, optional `options` and optional `reports`. A report declaration has its own `id`, `use` and optional `options`. Stage and comparison `reports` lists may be empty. Report declarations cannot themselves contain `reports`. Stage IDs are unique within their sequence. Report IDs are unique within their owner. Identifiers start with an ASCII letter or digit and may also contain underscores, dots and hyphens after the first character. The callable reference is `package.module:function` or `relative/file.py:function`. Each callable defines and validates its options.

Generation stages run in declaration order. Evaluation stages run in declaration order for each selected evaluation. A single stage can perform several related operations. An author can construct requests during execution, preserve their order within one trial, or use an earlier stage’s prepared requests. The framework requires no common instance list, prompt, reference key, parser, score file or trial record. [BWF-002](requirements.md#bwf-002) · [BWF-016](requirements.md#bwf-016)

<a id="output-directories-after-a-staged-run--proposed"></a>

### Output directories after a staged run

The default layout places each report with its owner. A report can read several stages without affecting its location.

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

For a named report, `--results-dir` changes the source evaluation roots and the default destination of reports attached to their stages. The comparison destination remains under the experiment, identified by comparison ID. `--output DIR` redirects the report to the corresponding default tree under `DIR` without redirecting reads. An evaluation preview therefore uses `DIR/evaluations/<id>/results/<stage>/reports/<report>/` even if its input is stored elsewhere. A comparison preview uses `DIR/comparisons/<id>/reports/<report>/`.

The runner creates or reuses the selected directory. A handler controls its files and may append, regenerate or replace its own outputs. The runner performs no automatic cleanup, dependency discovery or stale-report detection. Rerunning a producer does not rebuild its reports. An earlier report can therefore describe an earlier revision. Retained measurements and their identities survive incremental work. The disposable workspace can be discarded after export.

<a id="implement-a-stage-or-report-handler"></a>

### Handler interface

The stage invocation is `handler(ctx, **options)`. An artifact-producing handler may return `None`. Files can have any format and nesting. A raised exception fails the operation and stops the sequence. A successful return establishes that the handler ran successfully. Only an evaluator can establish which measurements are complete.

| Context member | Meaning |
| --- | --- |
| `ctx.output_dir` | The current stage or report’s writable directory. |
| `ctx.experiment_dir` | The directory containing `experiment.json`. |
| `ctx.stage_dir(stage_id, *, evaluation=None)` | The directory of a generation stage, or of the specified evaluation’s stage under its resolved results root. Two intentionally shared roots and equal stage IDs give the same path. |
| `ctx.generation_config` | The parsed generation document, including all author-defined keys. |

`inputs`, `outputs`, and `entry` are optional naming conventions. An implementation may accept them in its options. The dispatcher does not require an inventory of files or an entry document.

An evaluation stage also receives the following members. A `use` reference declared in the evaluation file and paths from that file passed to `ctx.path(...)` resolve relative to the evaluation file, even when the generation and plan files live elsewhere.

| Evaluation context member | Meaning |
| --- | --- |
| `ctx.evaluation_config` | The resolved evaluation after composition, including the plan key as `id`, the effective `title`, ordered declarations and handler-owned settings. |
| `ctx.results_dir` | The resolved results root for this evaluation. `ctx.output_dir` is the stage’s directory beneath it. |
| `ctx.run_dir` | The resolved disposable plan workspace. A stage can create it if required. Resolving the path alone creates no run journal. |
| `ctx.plan` | The resolved ordered plan with the selected evaluation declarations, plan path and shared generation workflow. |
| `ctx.parameters` | Invocation parameters supplied to `execute`, separate from stage options. |
| `ctx.remaining` | Boolean set by `execute --remaining`. The handler decides which work remains and what earlier evidence can be reused. |

An evaluation can read a saved generation artifact through `ctx.stage_dir("generate")`, an earlier evaluation stage through `ctx.stage_dir("render", evaluation=ctx.evaluation_config["id"])`, or custom parameters through `ctx.generation_config` even with zero generation stages. `ctx.stage_dir` honors configured roots and overrides. The caller owns the meaning and existence of files it reads. A successful stage call does not imply a completed model trial. Structural inspection does not run handlers or infer trial completion. A declared inspector may additionally calculate coverage.

An evaluation handler can return `StageResult(summary, failed=False)` from `recallbench.workflow_evaluation`. The JSON-compatible summary appears under the stage’s `result`. `failed=True` marks that stage and causes a nonzero command exit after the recorded results are printed. Returning no summary is valid.

### Evaluation parameters

`benchmark-workflow execute --plan PLAN --param NAME=JSON` supplies an invocation parameter. The option is repeatable for multiple names and works with `--evaluation` and `--remaining`. Each selected evaluation handler receives the mapping as `ctx.parameters`, empty when no parameters are supplied. Names must be nonempty and distinct. A value retains its JSON type. For example, `--param 'device="cpu"' --param 'threads=8'` supplies a string and a number to a handler that accepts those names.

Parameters are separate from the stage’s `options` and the stored configuration. The handler defines accepted names, precedence, validation, measurement equivalence and completion. A report interprets saved evidence under its own contract. No parameter name has a workflow-wide meaning. The [arithmetic selection contract](../../../../benchmarks/arithmetic/specification/product-spec.md#agent-selection-and-measurement-reuse) is one application. [BWF-024](requirements.md#bwf-024)

### Named report context

A report uses the same `handler(ctx, **options)` contract as a stage. `ctx.output_dir` is the report directory. Its `use` and `ctx.path(...)` references are relative to the declaring generation, evaluation or comparison file. A stage report retains that stage’s context members, with `ctx.remaining` false for evaluation reports. `ctx.stage_dir(...)` continues to refer to the producer’s saved data even for a preview.

A comparison reporter receives the common context and two additional members. It can read shared files through `ctx.experiment_dir` or select arbitrary evaluation stages. The reporter defines selection and aggregation. A reporting operation has no dependency on another report.

| Comparison context member | Meaning |
| --- | --- |
| `ctx.comparison_config` | The selected comparison document, including its ID and any handler-owned keys. |
| `ctx.evaluations` | Plan evaluation IDs mapped to evaluation contexts. Each resolves its own configuration and evidence roots. All write to the selected comparison report directory. |

<a id="select-a-stage-or-named-report"></a>

### Stage and report selectors

The CLI form is `benchmark-workflow COMMAND --plan PLAN`. `PLAN` denotes a plan file, `ID` an evaluation ID, and `STAGE` and `REPORT` the declared local IDs.

| Operation | Effect |
| --- | --- |
| `inspect --plan PLAN [--format json\|text]` | Resolves the plan without invoking producers. Structural inspection includes IDs, run and result paths, stages, named report directories and any default comparison. A configured inspector controls its own text presentation and may supply evaluation-specific coverage. `--comparison FILE` selects a different comparison for inspection. `--evaluation`, `--results-dir` and `--run-dir` resolve the same selection and paths as execution. |
| `prepare --plan PLAN` | Runs generation in order. With an empty list it creates no stage artifacts. |
| `execute --plan PLAN --evaluation ID` | Runs only the selected evaluation’s declared stages. The selector may be repeated. With no selector, all plan entries run. Preparation and reports are separate operations. The returned `evaluations` map identifies the dispatched stages and output paths. |
| `execute --plan PLAN --through STAGE` | Runs the declared stages from the start through the named stage, inclusive. The ID must exist in every selected evaluation before dispatch begins. The result describes only the dispatched prefix. A prefix can include paid work if any included handler submits requests. |
| `execute --plan PLAN --remaining` | Passes the remaining-work request to every selected stage within the execution prefix. A producer may regenerate its artifacts while a measurement stage skips completed trials. |
| `report --plan PLAN --stage generation/STAGE --report REPORT` | Builds the named report from saved generation artifacts, even before model execution. `--output DIR` redirects it to `DIR/generation/STAGE/reports/REPORT/`. |
| `report --plan PLAN --stage evaluations/ID/STAGE --report REPORT` | Selects a report owned by an evaluation stage. |
| `report --plan PLAN --comparison FILE --report REPORT` | Selects a report declared by the comparison. Its `experiment` reference must resolve to the plan’s experiment file. |
| `report --plan PLAN --report REPORT` | Selects a named report on the default comparison referenced by `plan.comparison`. |

`execute` invokes each selected evaluation’s sequence. `--through` stops at the requested stage. Progress goes to standard error. `execute` writes its JSON result to standard output.

`--stage` and `--comparison` are mutually exclusive. The named report selector resolves within one owner. A missing owner or report fails without invoking a producer. `--profile`, `--run`, `--evaluation` and `--with-summary` belong to the separate scored profile commands and cannot accompany `--report`. Successful named reporting returns the selected `report` ID and its resolved `output_dir`.

Named reports are optional and independently runnable from saved data. They make no provider requests. The reporter chooses the layout and any supporting files. A named report such as `accuracy` has no implicit link to a per-model profile. A handler may interpret a `profile` option or accept its own fields directly. [BWF-021](requirements.md#bwf-021)

### Inspection formats and handler contract

`benchmark-workflow inspect --plan PLAN` resolves the selected entries without submitting requests or modifying their evidence. Both formats use the same selection, path overrides and applicable invocation parameters. An inspector must keep credentials out of either output. [BWF-026](requirements.md#bwf-026)

| Format | Without `inspection.use` | With `inspection.use` |
| --- | --- | --- |
| `--format json` or omitted | Structured plan description with IDs, stages, resolved paths and available file hashes. | The inspector's JSON object including `files` and `evaluations`. Existing JSON callers retain the same interface. |
| `--format text` | A readable description of selected IDs, stages and paths. Structural inspection makes no coverage claim. | The string returned by the inspector, written verbatim to standard output. The inspector can choose prose, a table or another text layout. |

The optional `inspection.use` reference selects a callable relative to the experiment. The first argument is the resolved ordered plan, including evaluation settings and paths, generation configuration and document hashes. The keyword arguments `evaluation_ids`, `execution_path`, `comparison_path` and `parameters` carry the requested selection and invocation parameters. `--param` on `inspect` applies to plans with a configured inspector.

A text-capable inspector receives `format="text"` for text output. The optional `inspection.options` object supplies handler-defined keyword options separately from the invocation parameters. The `format` keyword belongs to the CLI. The workflow defines no column names or common table shape. An example callable signature is `inspect(plan, *, evaluation_ids, execution_path, comparison_path, parameters, format="json", **options)`. The [arithmetic example](../../../../benchmarks/arithmetic/specification/product-spec.md#grid-inspection) illustrates one handler's options.

Default and explicit JSON inspection without configured options use the original arguments. Existing JSON-only inspectors need no signature change for those calls. Structured consumers such as report handlers continue to receive data independently of the text presentation.

`--output FILE` also saves the resolved JSON object in JSON mode or exactly the text written to standard output in text mode. Neither format may overwrite inspected inputs or point evidence. Inspectors register additional inputs with `plan.documents.file(owner, reference)` and can reserve optional evidence paths with `plan.documents.protect(path)`.

<a id="example--one-grid-two-presentations"></a>

<a id="example--paired-grid-preparation"></a>

### Example — paired-grid preparation and rendering

The [paired-grid experiment](../../../../benchmarks/arithmetic/experiments/paired-grid/README.md) uses the following configuration. The `instance`, `source_stage` and `presentation` keys belong to its Python handlers. Both evaluations render a prompt, submit it to a model and grade the reply. The `--through render` prefix ends before model access.

`plans/grid.json`

```json
{
  "version": 1,
  "kind": "evaluation-plan",
  "id": "grid",
  "experiment": "../experiment.json",
  "evaluations": {
    "table-medium": "../evaluations/table-medium/evaluation.json",
    "javascript-medium": "../evaluations/javascript-medium/evaluation.json"
  },
  "comparison": "../comparisons/table-and-javascript/comparison.json"
}
```

`experiment.json`

```json
{
  "version": 1,
  "kind": "experiment",
  "id": "paired-grid",
  "title": "One grid, two presentations",
  "workflows": {"generation": "generation.json"}
}
```

`generation.json`

```json
{
  "instance": {
    "id": "square-4-seed-42076",
    "seed": 42076,
    "spec": {"size": 4, "calculations": 1, "repeat": 1, "modulus": 7}
  },
  "stages": [
    {"id": "generate", "use": "stages/grid.py:generate"},
    {
      "id": "analyze",
      "use": "stages/grid.py:analyze",
      "options": {"source_stage": "generate"},
      "reports": [{"id": "workload", "use": "stages/grid.py:workload", "options": {"source_stage": "analyze"}}]
    }
  ]
}
```

`benchmark-workflow prepare --plan plans/grid.json` produces `generation/generate/puzzle.json` and `generation/analyze/metrics.json`. The independent command `benchmark-workflow report --plan plans/grid.json --stage generation/analyze --report workload` reads that saved analysis. The report handler owns the nested output `generation/analyze/reports/workload/tables/workload.md`.

```python
from recallbench.workflow import read_json


def workload(ctx, *, source_stage):
    metrics = read_json(ctx.stage_dir(source_stage) / "metrics.json")
    path = ctx.output_dir / "tables" / "workload.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "# Prepared grid workload\n\n"
        "| Puzzle | Listed calculations | Traced calculations | Effective calculations |\n"
        "| --- | ---: | ---: | ---: |\n"
        f"| {metrics['id']} | {metrics['listed']} | {metrics['traced']} | {metrics['effective']} |\n",
        encoding="utf-8",
    )
```

<a id="example--evaluation-extension-for-review"></a>

### Example — evaluation declarations and rendered evidence

The example table and JavaScript evaluations use the same [grid condition paths](../../../../benchmarks/arithmetic/specification/product-spec.md#grid-condition-paths) and ordered stage handlers. The JavaScript entry differs from the table definition below in `id`, `title` and `render.options.presentation`. The adjacent `crystal.json` files declare the provider, plugin configuration, instructions and tool restrictions. The handler references resolve from the individual evaluation files.

`evaluations/table-medium/evaluation.json`

```json
{
  "version": 1,
  "kind": "evaluation",
  "id": "table-medium",
  "title": "GPT-6 Luna · medium · positional table",
  "condition_paths": {
    "model": "model",
    "effort": "reasoning_effort"
  },
  "runtime": {
    "crystal": "crystal.json",
    "agent": "api-flex-reason",
    "overrides": {
      "model": "gpt-6-luna",
      "reasoning_effort": "medium"
    }
  },
  "execution": {
    "repeats": 1,
    "concurrency": 1,
    "requests_per_minute": 60,
    "timeout_seconds": 900
  },
  "stages": [
    {
      "id": "render",
      "use": "../../stages/grid.py:render",
      "options": {
        "presentation": "positional-table"
      }
    },
    {
      "id": "execute",
      "use": "../../stages/grid.py:submit"
    },
    {
      "id": "score",
      "use": "../../stages/grid.py:score",
      "reports": [
        {
          "id": "accuracy",
          "use": "../../stages/grid.py:accuracy",
          "options": {
            "fields": [
              "accuracy",
              "coverage",
              "unscored",
              "reasoning",
              "cost"
            ],
            "overlap": "pool-attempts"
          }
        }
      ]
    }
  ],
  "scoring": {
    "grader": "gridbench.sweep:grade"
  },
  "merge": {
    "use": "../../stages/grid.py:merge"
  }
}
```

`comparisons/table-and-javascript/comparison.json`

```json
{
  "version": 1,
  "kind": "comparison",
  "id": "table-and-javascript",
  "title": "One grid, two presentations",
  "experiment": "../../experiment.json",
  "reports": [
    {
      "id": "summary",
      "use": "../../stages/grid.py:compare",
      "options": {
        "evaluations": ["table-medium", "javascript-medium"],
        "fields": ["accuracy", "coverage", "unscored", "span", "reasoning", "cost"],
        "overlap": "pool-attempts",
        "note": "These presentations share one puzzle. The sample is too small to rank the formats."
      }
    }
  ]
}
```

| Paired-grid operation | Effect |
| --- | --- |
| `execute --plan plans/grid.json --through render` | Regenerates both prompts from the same prepared program without provider calls. |
| `execute --plan plans/grid.json --through execute` | Includes hosted submissions. A subsequent execution on the same inputs and paths recovers the submitted batch from its private journal for scoring. |
| `execute --plan plans/grid.json` | Completes a pending batch or starts fresh measurements. Each selected evaluation can incur provider charges. |
| `execute --plan plans/grid.json --remaining` | Reuses compatible scored repeats. An operational failure leaves work open. A completed wrong answer fills the repeat. |
| `report --plan plans/grid.json --stage evaluations/table-medium/score --report accuracy` | Builds the table evaluation’s report from compatible scored attempts. |
| `report --plan plans/grid.json --report summary` | Builds the default comparison directly from saved evidence. Neither evaluation report needs to exist. |

The grid handler writes the following artifacts per evaluation. These names belong to this example and the single-prompt facility it adopts.

```text
evaluations/<evaluation-id>/
  evaluation.json
  crystal.json
  results/
    render/
      prompt.txt
      presentation.json
    execute/
      observations.json
    score/
      scores.json
      conditions.json
      reports/accuracy/     when selected
        report.md
        data.json
comparisons/table-and-javascript/
  comparison.json
  reports/summary/          when selected
    report.md
    data.json
runs/grid/                  private pending batches, requests and replies
```

The grid renderer preserves a shared puzzle identity and checksum and records a distinct presentation ID and prompt checksum. Its fixed filenames require separate destinations. An existing `presentation.json` with a different evaluation ID prevents this renderer from overwriting the prompt. Other handlers remain free to use a deliberately shared destination.

**Alternative example — ordered local calls.** The [ordered-pair experiment](../../../../examples/ordered-pair/README.md) has a generation document with a prefix, two suffixes and `stages: []`. The trial handler constructs both inputs at execution time, recording each input hash, byte count and prefix reuse. The two calls must share one local cache. An interrupted pair retains its partial evidence and starts both calls again when resumed. A completed pair satisfies one repeat. This evaluator needs no grader, hosted provider, or scored record.

### Example — one request with several item grades

The [batched recall example](../../../../benchmarks/recall/experiments/batched-recall/README.md) selects one complete source batch. The recall handler owns the item and request formats. The generation options `manifest`, `aliases` and `source_plan` identify the public input files. `batch` is the one-based batch ordinal in the source plan. The generation document’s `archive` field gives the experiment-relative directory for private replay.

| Operation on `plans/replay.json` | Observable result |
| --- | --- |
| `prepare` | `generation/select/prompt.txt` preserves the exact source order and request text. `batch.json` holds question identities, answer keys, reviewed aliases, repeat target and source checksums. |
| `execute` | The `score` stage verifies the private archive and grades each recorded response locally. Each evaluation saves `results/score/scores.json` with one usage record per request and an ordered list of item outcomes. |
| `execute --remaining` | A verified complete evaluation needs no replay. Rebuilding an absent export requires the original private journal. |
| `report --stage evaluations/ID/score --report accuracy` | Builds a model report from the saved export. |
| `report --report summary` | The [comparison](../../../../benchmarks/recall/experiments/batched-recall/comparisons/luna-terra/comparison.json) chooses the evaluation order. The summary reads scored exports directly. |

Each named report writes `report.md` and `data.json` in its owner’s report directory. Its `show_groups` option controls the source-group table. Grouping and item views never multiply a request’s usage. The reports preserve missing costs separately from reported zeroes and distinguish configured effort from observed routing. Neither report needs original replies. The replay example supports a single successful attempt per selected repeat and rejects an ambiguous or incomplete source. This limitation belongs to the example handler. [BWF-016](requirements.md#bwf-016) · [BWF-022](requirements.md#bwf-022)

### Example — full recall effort comparisons

The [mixed](../../../../benchmarks/recall/experiments/mixed-efforts/README.md) and [isolated](../../../../benchmarks/recall/experiments/paper-depth-strict/README.md) studies prepare ordered request batches with `manifest` and `batch_size`. Each condition selects a runtime, requested effort, repeat count, retry settings and alias file. The handler treats the entire ordered batch within one repeat as the unit of completion. A failed submission produces no item grades. An answer with a missing or invalid ID is a measured miss for that question. `execute --remaining` submits missing batches and can reuse private replies after interrupted scoring. `report --report summary` reads the saved request and item evidence. Each `score` stage also has an `accuracy` report. The request identity includes the original source for historical evidence, even where independent source runs reuse a local batch ordinal. [BWF-022](requirements.md#bwf-022)

<a id="rebuild-a-published-experiment"></a>
<a id="run-a-plan-and-find-its-results"></a>
<a id="inspect-extend-and-combine-measurements"></a>

## Reusable execution and scoring facilities

The following contracts apply to the model-backed, scored workflow. An author can reuse its runtime adapter, scheduling, scoring or reporting functions independently. A custom stage receives the guarantees of the facilities it uses. A custom format needs a compatible handler or adapter to participate in the corresponding coverage, merge or reporting operation.

### Runtime and measurement identity

A **trial** is the evaluator’s unit of completion. A **repeat** requests another measurement of that unit. An **attempt** is an actual submission, including a retry or operational failure. A **request** can carry several items and a trial can issue several requests. A **point** is one instance in an evaluation’s selected population, resolved according to its repeat policy.

| Facility | Configuration and interpretation |
| --- | --- |
| Frozen prompts | Experiment `inputs.samples` identifies the prepared sample manifest. `inputs.groups` optionally references group memberships. `analysis.metrics`, `analysis.analysis_provenance` and `scoring.grader` identify supporting analysis and the grader as applicable. |
| Frozen-prompt Crystal Lattice adapter | `runtime.crystal` and `runtime.agent` select a configuration and agent. Optional `runtime.overrides` supplies Crystal Lattice request settings. The evaluator supplies the requested model and effort as measurement metadata, for example through [grid condition paths](../../../../benchmarks/arithmetic/specification/product-spec.md#grid-condition-paths). A run retains requested settings and available provider observations separately. The title is a label. |
| Shared scheduling | `execution.repeats`, `concurrency`, `requests_per_minute` and `timeout_seconds` control the number of measurements, concurrent requests, pacing and timeout. `expected_auth_mode` and `expected_service_tier` check observed routing. Failed checks are operationally unscored. |
| Comparison selection | `runs` maps evaluation IDs to invocation IDs. Omission selects compatible plan evidence. An empty list selects no measured runs for that entry. `sample_ids` restricts the cohort without deleting scores. Independent overlapping observations require an explicit selection or aggregation such as `overlap: "pool-attempts"`. |

A frozen-prompt plan can set `sample_group` to an object containing `dimension` and `group`, the IDs of a frozen dimension and one of its nonempty groups. The group supplies the ordered prompt population for every evaluation. An absent selector means the whole manifest. Invalid selectors fail before submission. A comparison's `sample_ids` may narrow this population. Selection determines the targets, independent of which prompts have historical answers. It does not change measurement identity or delete evidence outside the selected population. `inspect` exposes `sample_ids`, `manifest_instances` and the selected `instances` count for a grouped plan. [BWF-010](requirements.md#bwf-010) · [BWF-013](requirements.md#bwf-013)

In addition to the [evaluation overrides](#evaluation-references-and-overrides), a frozen-prompt object entry may carry a `run` declaration. `run.use` selects the evaluator for that entry. `run.options` passes its custom keyword arguments. In this adapter, a handler such as `evaluate(ctx, *, skip=None, **execution)` reads the frozen cohort through `ctx.input("samples.lock")`. The `skip` key in this example belongs to the [pilot evaluator](../../../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/stages/evaluate.py).

The adapter supplies `crystal`, `agent`, `model`, `effort`, `overrides`, `repeats`, `concurrency`, `requests_per_minute`, `timeout`, `auth_mode`, `service_tier` and applicable preparation or job-selection controls. The grid passes `use_job_settings=False` so `model` and `effort` describe the measurement without adding provider overrides. A standalone low-level run defaults to `use_job_settings=True` and supplies its model and reasoning effort as request settings. A handler can delegate to `recallbench.workflow_runtime.execute(ctx, point_results=points, **execution)`. Shared execution applies scheduling, submits the model requests and journals their evidence. The configured grader and scored export supply the rows consumed by incremental coverage. A handler consuming a different instance format can own these operations itself. [BWF-007](requirements.md#bwf-007) · [BWF-008](requirements.md#bwf-008)

### Single-prompt measurements in ordered stages

The optional `PromptMeasurement` facility connects a rendered sample to the shared Crystal Lattice runtime and grader. The evaluation supplies the model condition, runtime, execution settings and `scoring.grader`. `PromptMeasurement.from_sample(ctx, sample, identity=identity, provenance=provenance)` consumes `id`, `prompt`, `prompt_sha256`, `input_sha256`, `presentation` and `answer`. The caller supplies `identity(condition)`, returning a measurement revision, and `provenance(condition, grader_path)`, returning the publishable record. Only the rendered prompt is sent as the model's task. The reference answer stays with the grader.

`collect()` submits the selected repeats and records allowlisted observations. `export_scores()` grades journaled responses, exports scored attempts and records the condition revision. Each observation and corresponding score share one attempt ID. Their token and cost fields describe the same request and count once. Missing cost or observed effort remains unavailable. An operational failure is retained as an unscored attempt and reported as a failed operation. A successful score export releases the dependency on disposable run storage. [Request accounting](requirements.md#bwf-022) · [Recovery](requirements.md#bwf-003)

### Command interface and measurement lifecycle

For the shuffled grid panel, `inspect --plan PLAN` returns resolved conditions, targets and missing measurements. The [grid inspector](../../../../benchmarks/arithmetic/specification/product-spec.md#grid-inspection) defines their text presentation. `--evaluation ID`, `--execution FILE` or `--comparison FILE` narrows inspection. Hosted submissions require access to the configured agent. The following parameters belong to that evaluator. Independent, replacement, retry, preparation and remaining modes are mutually exclusive.

| Operation after `benchmark-workflow` | Selection and observable effect |
| --- | --- |
| `execute --plan PLAN` | Starts or resumes the invocation. After recovery of any pending batch it submits compatible missing work that has no attempt in the current invocation. |
| `execute --plan PLAN --remaining` | Fills every missing compatible measurement in the selection, including operationally unscored gaps. A scored incorrect answer completes a repeat. A complete selection generates zero submissions. |
| `execute --plan PLAN --param retry_unscored=true` | Retries eligible unscored attempts and preserves their history. |
| `execute --plan PLAN --param new_run=true` | Appends independent observations under a fresh invocation ID, including previously completed points. |
| `execute --plan PLAN --evaluation ID --param 'replace="OBSERVATION_ID"'` | A scored replacement supersedes the designated observation. Both remain inspectable. |
| `execute --plan PLAN --param prepare_only=true` | Saves evaluator classifications without provider calls. This operation concerns the selection of measurement points. The separate `prepare` command runs ordered generation. |

`--evaluation ID` restricts execution to plan entries. Increasing repeat targets or adding instances requests only additional compatible coverage. Changed answer keys or measured conditions can require new observations. Relabeling an evaluation or editing report groupings preserves compatible measurements. Concurrent runs filling gaps in the same score destination avoid duplicate submissions. An interrupted export is recoverable. [BWF-003](requirements.md#bwf-003) · [BWF-013](requirements.md#bwf-013)

### Independent evidence stores

`benchmark-workflow merge --plan PLAN --from-results A --from-results B --results-dir DEST` combines compatible results for the selected plan. `--from-results` accepts one or more result roots or templates, one per occurrence. Each supplied source must contribute to the selected population, including identical reimports. `--evaluation ID` may be repeated. The default population is the full plan. The optional destination uses the normal `--results-dir` rules, including the configured default and `{plan}` and `{evaluation}` substitutions. Source and destination trees must be disjoint. A single external source can extend an existing destination. [BWF-015](requirements.md#bwf-015)

The operation preserves original observations and their invocation IDs. Identical records count once. Complementary measurements fill gaps. Conflicting records under one identity and incompatible incoming evidence fail before publication. Independent observations covering the same repeat survive separately. A merge neither selects a winning response nor changes report selections. Raw replies, run journals and generated reports stay outside the merged evidence. The operation returns the evaluation destinations and `files_written`. An unchanged reimport writes zero files.

| Evidence format | Compatibility and coverage |
| --- | --- |
| Frozen-prompt scores | The evaluator determines compatible measured conditions. The grid panel checks its measurement revision, presentation, model, effort and exact prompt and answer hashes. Each observation retains its execution provenance. Attempt and replacement identities survive. The current saved point classifications are merged separately when the selected evaluation uses them. |
| Paired-grid example | The grid handler verifies the shared puzzle, rendered bytes and version, presentation, request observations and matching scores. Each evaluation needs its own destination for the fixed artifact names. |
| Batched-recall example | The recall handler reconciles request keys, ordered item grades, usage, batch and evaluation identity. Complementary sources must together cover all repeats of the original batch. |

An ordered evaluation opts in with `merge.use` and optional `merge.options`. The invocation is `handler(ctx, sources=paths, **options)`. The read-only paths start with the destination, which may be absent, followed by distinct source directories. The handler writes its complete merged artifacts relative to `ctx.output_dir`, a temporary directory. `ctx.results_dir` still identifies the actual destination. Omitted destination files are retained. The handler may return the set of paths consumed, or return `None` when all supplied paths apply. An unsupported evaluation fails without running its evaluation stages. Reporters and evaluators retain their own artifact contracts.

The separate `benchmark-workflow import --config WORKFLOW --workspace DIR --from-run RUN_A --from-run RUN_B` command collects historical low-level scored workspaces. A [worked plan merge](../../../benchmark-workflow.md#merge-independent-results-offline) illustrates the distinction.

### Files after execution

A shuffled grid panel run that exports measurements produces the following entries under the default roots. Placeholders denote IDs from the plan or completed execution. Files listed under the batch are local recovery artifacts.

```text
<experiment>/
  evaluations/<evaluation-id>/results/
    scores.json                       accumulated measured attempts, across invocations
    conditions.json                   configuration and scorer revisions used by those attempts
    point-results/<revision>.json     only for an evaluator that exports classifications
  runs/<plan-id>/
    execution.json                    current invocation and participating evaluations
    <evaluation-id>/<destination-hash>/
      execution.json                  per-evaluation recovery state
      <invocation-id>/<batch-id>/
        invocation.json               resolved settings for this batch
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

With `sample_group`, standalone reports use `evaluations/<evaluation-id>/results/reports/<plan-id>/` to preserve other plans' views over the same scores. A shared results directory adds the evaluation ID after the plan ID. The comparison still owns `comparisons/<comparison-id>/report/`. An explicit `--output` retains the ordinary preview layout.

When several evaluations resolve to one results directory, their standalone reports occupy `report/<evaluation-id>/` within it. A profile may add tables, charts and supporting data. A successful report rebuild replaces the selected bundle. Execution leaves earlier reports at their last build. With `--output DIR`, standalone entry files resolve to `DIR/<evaluation-id>/report.md` and the summary to `DIR/comparisons/<comparison-id>/report.md`. A copied profile can produce a preview from the same scores. [Report profiles](requirements.md#bwf-009)

### Example — published arithmetic pilot

The example plan is `benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/plans/luna-terra.json`. `benchmark-workflow report --plan PLAN --with-summary` produces its pinned comparison at `comparisons/luna-terra/report/report.md` beneath the experiment. For `--evaluation gpt-6-luna-medium --profile PROFILE --output preview`, the pilot's `reports/measured-accuracy.json` profile produces `preview/gpt-6-luna-medium/report.md`. The example selects `api-flex-reason` from the evaluation’s `crystal.json`. Its evaluation supplies the model and effort overrides. Its agent selects Flex. The pilot uses Python 3.10+ and the `plots` package extra. Hosted measurements additionally require its Crystal Lattice plugins and `OPENAI_API_KEY`. These prerequisites and selections are scoped to this example. [Pilot plan](../../../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/plans/luna-terra.json) · [Installation and runnable examples](../../../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md) · [Hosted setup](../../../../docs/crystal-lattice.md)

## Configurable reports

A profile chooses what readers see without changing the saved evidence. The grid panel selects `reports.per_model` for each evaluation and `reports.summary` for the comparison. Each profile selects its own `stages.report.use` callable. The configured reporter owns its `options`, including metric IDs, visible labels, charts, scales, grouping roles, titles, and commentary. A calculation-dependent finding is recomputed from the selected measurements. A static note remains author text. Per-model and summary choices are independent. [Report profiles](requirements.md#bwf-009) · [Interpretable statistics](requirements.md#bwf-006)

The frozen cohort includes skipped points. In `groups.json`, a dimension can identify workload bands and a second dimension experimental directions. For example, an integer workload band `[8,24)` includes values 8 through 23. A report can show one table per direction and one row per band. One instance may appear in multiple tables. Overall totals count the instance once. Attempts retain their own identities. Backfilling metrics leaves frozen membership intact until a different grouping revision is selected. [Frozen membership](requirements.md#bwf-010)

The scored profile convention uses the experiment’s `reports` object. Named stage reports use a list of independent declarations. The two mechanisms coexist. In the scored CLI, `report --plan PLAN` selects standalone reports. `--evaluation ID` and `--run ID` restrict those reports. Independent active answers on the same repeat require explicit `--run` selection in standalone reports. Repeated `--run` options pool the selected invocations. `--comparison FILE` builds only the selected summary. `--profile FILE` overrides the per-model profile or, with `--comparison`, the summary profile. Its callable resolves from the copied profile, while experiment inputs remain bound to the experiment. `--with-summary` requires a default comparison and rejects `--profile`, `--evaluation` and `--run`. All report modes read saved evidence without submitting requests or modifying scores. [BWF-009](requirements.md#bwf-009)

### Measured and assumed outcomes

The optional point-classification facility preserves an evaluator’s explicit decision for a skipped instance. `basis: "assumed"` carries `outcome: "pass"` or `"fail"`. `basis: "unclassified"` carries `outcome: null`. Each record identifies its `sample_id`. Selection by instance ID, difficulty or other metadata is handler-defined. The runner supplies no automatic model-ranking rule. Classifications can change in a later revision without discarding compatible measurements.

The scored comparison distinguishes **unknown** (no active attempt and no applicable assumption) from **unresolved** (attempts exist but do not decide the point). An unclassified skip alone is unknown. A scored observation takes priority over an assumption, even when additional repeats are needed. An assumption contributes no attempts, usage or cost. Existing `inference` and `inferred_*` fields refer to assumed outcomes. `inference: "off"` excludes assumptions from the comparison view.

Measured point accuracy divides measured passes by resolved measured points. Combined success divides measured plus assumed passes by the full unique cohort. A hypothetical cohort with 10 measured passes, 40 measured failures, 10 assumed passes and 10 assumed failures yields **10/50 measured** and **20/70 combined**. Reports can display either statistic while preserving all counts. [BWF-011](requirements.md#bwf-011)

## Publication, migration, and reproduction

The selected arithmetic and recall studies have a publication contract in addition to the general stage interface. Each publication contains the generation inputs or reproducible recipe, cohort and group revisions where applicable, required handlers, model and runtime definitions, plan, comparison selections, scored or statistical exports, report profiles, and final per-model and summary reports. Each report identifies source revisions, evidence coverage, units, and available cost estimates. A reader can reproduce the report offline or repeat the procedure with local credentials. Newly obtained answers may vary. Raw replies, provider messages, request journals, sessions, and credentials remain outside the publication. [Reproducible inputs](requirements.md#bwf-001) · [Publication package](requirements.md#bwf-020)

Batch evidence preserves the ordered request context and its mapping to each item score. Multi-call trial evidence records the calls in order, their status and their usage. Cost and tokens accrue once per actual request, including in overlapping report views. Reference keys stay outside model requests. [Request accounting](requirements.md#bwf-022) · [Execution recovery](requirements.md#bwf-003)

## Historical studies

An offline backfill verifies available identities, preserves original scores, and identifies its analysis revision and matched, unmatched, and excluded records. Historical migration retains the original mixed evidence in an ignored archive, raw copies in local execution storage, and a reconciled mapping to per-evaluation results. Historical publications explain the study question, original populations, units and limitations, and identify later corrections. Reconciliation precedes retirement of duplicate working copies. [Backfill](requirements.md#bwf-005) · [Migration](requirements.md#bwf-012) · [Historical comparability](requirements.md#bwf-018)

<a id="reader-and-contributor-documentation"></a>

<a id="run-and-authoring-instructions"></a>

## Documentation deliverables

Each published benchmark and experiment has standalone instructions in its own directory covering prerequisites, commands, outputs and interpretation. The [run guide](../../../benchmark-workflow.md) explains how to execute existing plans. The [authoring guide](../../creating-benchmarks.md) covers a new local benchmark, changing a grader, and the grid, batched-recall and ordered-pair examples. [Documentation requirement](requirements.md#bwf-017)
