# Create or change a benchmark

A **benchmark** defines a task and how to interpret an outcome. An **experiment** fixes a particular set of inputs and evaluations. A **plan** lists the evaluations to run. The same plan can have local, replayed or hosted work. Start by identifying three things for your task.

1. What must be identical across evaluations? Save that input once, or supply it directly in `generation.json`.
2. What completes one trial? The evaluation handler decides which calls belong together, what counts as an answer and when earlier work can be reused.
3. What can be skipped? Put a computation needed downstream in a stage. Put optional views of saved evidence in reports.

The [run guide](../benchmark-workflow.md) covers existing plans. The [handler reference](benchmark-handlers.md) maps the interfaces to working code. Use the [workflow specification](specifications/benchmark-workflow/product-spec.md) for the full public contract.

## Build a local benchmark from scratch

This example grades a set of saved labels. Its first evaluation is case-sensitive. A second evaluation will use the same input with a different grading rule. No provider, Git checkout metadata, plugin registration or packaging step is needed for a local handler.

Install from the repository root in an activated Python 3.10+ environment with `python -m pip install -e .`. Create an empty directory such as `scratch/labels` and work **inside that directory** for this walkthrough. Save the following files together. For a maintained benchmark, put the experiment under `benchmarks/<benchmark>/experiments/<experiment>/` and include its own instructions.

### Declare the shared input

**`experiment.json`**

```json
{
  "version": 1,
  "kind": "experiment",
  "id": "labels",
  "title": "Compare label graders",
  "workflows": {"generation": "generation.json"}
}
```

**`generation.json`**

```json
{
  "cases": [
    {"id": "a", "expected": "Paris", "actual": "Paris"},
    {"id": "b", "expected": "Lima", "actual": "lima"},
    {"id": "c", "expected": "Rome", "actual": "Milan"}
  ],
  "stages": []
}
```

The empty list means no transformation is needed. The evaluation receives the document in `ctx.generation_config`. The `cases` key belongs to this benchmark. Another handler could read a seed, a file reference or parameters for constructing a request.

### Choose one evaluation

**`plan.json`**

```json
{
  "version": 1,
  "kind": "evaluation-plan",
  "id": "labels",
  "experiment": "experiment.json",
  "evaluations": {"exact": "exact.json"}
}
```

**`exact.json`**

```json
{
  "version": 1,
  "kind": "evaluation",
  "id": "exact",
  "title": "Exact match",
  "stages": [{
    "id": "grade",
    "use": "labels.py:grade",
    "options": {"ignore_case": false},
    "reports": [{"id": "accuracy", "use": "labels.py:accuracy"}]
  }]
}
```

For a standalone file reference, the plan key must match the evaluation’s `id`. A plan uses explicit membership. A new file has no effect until it is referenced. A local `use` such as `labels.py:grade` is resolved from the declaring file. An installed module can use `package.module:grade`. Both execute ordinary Python with the caller's permissions. Review configurations and handlers before running them.

### Write a stage and a report

**`labels.py`**

```python
import json
from hashlib import sha256


def revision(ctx):
    inputs = [ctx.generation_config["cases"], ctx.evaluation_config["stages"][0]["options"]]
    return sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()


def grade(ctx, *, ignore_case):
    if type(ignore_case) is not bool:
        raise ValueError("ignore_case must be a boolean")
    path = ctx.output_dir / "grades.json"
    if ctx.remaining and path.exists() and ctx.input("grades")["revision"] == revision(ctx):
        return
    normalize = str.casefold if ignore_case else str
    rows = [
        {"id": case["id"], "correct": normalize(case["actual"]) == normalize(case["expected"])}
        for case in ctx.generation_config["cases"]
    ]
    ctx.output("grades", {"revision": revision(ctx), "rows": rows})


def accuracy(ctx):
    key = ctx.evaluation_config["id"]
    source = ctx.stage_dir("grade", evaluation=key) / "grades.json"
    grades = json.loads(source.read_text(encoding="utf-8"))
    if grades["revision"] != revision(ctx):
        raise ValueError("Inputs changed. Run the grade stage again.")
    rows = grades["rows"]
    hits = sum(row["correct"] for row in rows)
    title = ctx.evaluation_config["title"]
    (ctx.output_dir / "report.md").write_text(
        f"# {title}\n\n{hits}/{len(rows)} correct labels\n", encoding="utf-8"
    )
```

The stage owns `grades.json`. `ctx.input("grades")` and `ctx.output("grades", value)` are convenience methods for JSON in the current output directory. A handler can instead use normal file operations, write a tree of arbitrary files or use a different format. The report locates the stage by ID because its own `ctx.output_dir` is a separate directory. This example replaces a local calculation on change. Its revision covers the cases and options. A measured benchmark should also bind the scoring implementation and retain previous measurements.

### Run the first evaluation

```bash
benchmark-workflow inspect --plan plan.json
benchmark-workflow prepare --plan plan.json
benchmark-workflow execute --plan plan.json --evaluation exact --remaining
benchmark-workflow report --plan plan.json --stage evaluations/exact/grade --report accuracy
```

`prepare` has no stages to run. The files are `evaluations/exact/results/grade/grades.json` and `evaluations/exact/results/grade/reports/accuracy/report.md`. The report shows **1/3**. Repeat `execute --remaining` to exercise the handler's reuse check. A title edit needs only a report rebuild.

### Add a second grader and a comparison

Copy `exact.json` to `folded.json`. Set its `id` to `folded`, its title to `Case-insensitive match` and `stages[0].options.ignore_case` to `true`. Add `"folded": "folded.json"` beside `exact` in `plan.json`, and set the plan's top-level `comparison` to `"comparison.json"`. The original evaluation and its evidence remain in place.

**`comparison.json`**

```json
{
  "version": 1,
  "kind": "comparison",
  "id": "graders",
  "experiment": "experiment.json",
  "reports": [{
    "id": "summary",
    "use": "labels.py:compare",
    "options": {"order": ["exact", "folded"]}
  }]
}
```

Append the following function to `labels.py`.

```python
def compare(ctx, *, order):
    lines = ["# Label graders", ""]
    for key in order:
        evaluation = ctx.evaluations[key]
        source = ctx.stage_dir("grade", evaluation=key) / "grades.json"
        grades = json.loads(source.read_text(encoding="utf-8"))
        if grades["revision"] != revision(evaluation):
            raise ValueError(f"Stale grades for {key}")
        rows = grades["rows"]
        hits = sum(row["correct"] for row in rows)
        lines.append(f"- {evaluation.evaluation_config['title']} scored {hits}/{len(rows)}")
    (ctx.output_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
```

```bash
benchmark-workflow execute --plan plan.json --remaining
benchmark-workflow report --plan plan.json --report summary --output preview
```

`preview/comparisons/graders/reports/summary/report.md` shows **1/3** and **2/3**. The second evaluation's own report has never run. The comparison reads both grade files directly. Change `order` to reverse the rows and rebuild just the summary. Change the expected label in case `c` to `Milan` and the summary will reject stale grades. Rerunning the last two commands yields **2/3** and **3/3**.

## Choose where work belongs

Return to the repository root for the remaining examples. All walkthrough commands below run offline. Structural inspection reads ordered declarations without importing their handlers. An experiment can also run its own inspection code. Keep the distinction between *inspecting* a path and *validating* the data at that path. The selected handler knows which artifacts must agree.

| Decision | Configuration or code | Working example |
| --- | --- | --- |
| Define a problem or curate a source | `generation.json` plus any stages needed to prepare it | [One grid seed and shape](../../benchmarks/arithmetic/experiments/paired-grid/generation.json), [one batch from a manifest](../../benchmarks/recall/experiments/batched-recall/generation.json) |
| Choose a request representation | A generation handler for shared text, an evaluation stage for per-model text, or the execution handler itself | [Grid renderer](../../benchmarks/arithmetic/experiments/paired-grid/stages/grid.py), [two local calls](../../examples/ordered-pair/pair.py) |
| Decide what counts as a trial | The evaluator, including any optional `ctx.remaining` behavior | [Ordered pair](../../examples/ordered-pair/evaluation.json) |
| Configure a provider | Evaluation settings interpreted by its handler and a credential-free Crystal Lattice config | [Model settings](../../benchmarks/arithmetic/experiments/paired-grid/evaluations/table-medium/evaluation.json), [provider and agent](../../benchmarks/arithmetic/experiments/paired-grid/evaluations/table-medium/crystal.json) |
| Define grading and measurement identity | The grader, expected answer and compatibility checks of the chosen evaluator | [Single-prompt facility](../../recallbench/workflow_measurements.py), [batch replay](../../benchmarks/recall/experiments/batched-recall/stages/recall.py) |
| Select groups, fields, charts and commentary | Report `use` and its `options`. The older frozen pilot selects a report profile. | [Grid comparison](../../benchmarks/arithmetic/experiments/paired-grid/comparisons/table-and-javascript/comparison.json), [frozen profile](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/reports/per-model.json) |

### Handler paths and options

`use` selects a Python callable. `options` becomes keyword arguments to `handler(ctx, **options)`. Validate only what your handler consumes. Use unique local IDs within each stage list or report list. A report can write nested artifacts. `inputs`, `outputs` and `entry` are optional conventions.

| Expression | Meaning |
| --- | --- |
| `ctx.path("file.json")` | An evaluation resolves paths from its referenced definition, including inline overrides. Generation and comparisons use their own files. |
| `ctx.experiment_dir` | Experiment root. A shared file can live under `ctx.experiment_dir / "results"` by convention. |
| `ctx.generation_config` | Original generation document, including the author’s own parameters. |
| `ctx.output_dir` | Writable directory for the current stage or report. |
| `ctx.stage_dir("select")` | Generation output, even from a report written elsewhere. |
| `ctx.stage_dir("grade", evaluation=key)` | Retained output of an evaluation stage under its resolved results root. |
| `ctx.evaluation_config`, `ctx.results_dir`, `ctx.run_dir` | Evaluation definition, retained root and disposable plan workspace for an evaluation or its report. |
| `ctx.remaining` | Request to fill gaps during ordered execution. The handler implements the policy. |
| `ctx.comparison_config`, `ctx.evaluations[key]` | A comparison’s own definition and the evaluation context for a plan entry. |

The default retained root is `evaluations/{evaluation}/results`. A literal shared results directory is allowed. When multiple evaluations write to the same stage path, the handler must distinguish their records and coordinate updates. The grid handler protects its fixed `prompt.txt` from replacement by another evaluation. The framework creates or reuses directories and leaves existing files alone. `--output` changes where reports write. `--results-dir` changes which evidence they read.

## Change a real example and check reuse

### Shared generation and separate presentations

```bash
grid=benchmarks/arithmetic/experiments/paired-grid
plan="$grid/plans/grid.json"
benchmark-workflow prepare --plan "$plan"
benchmark-workflow execute --plan "$plan" --through render
benchmark-workflow report --plan "$plan" --report summary --output scratch/grid-preview
```

Compare the two `results/render/presentation.json` files. `puzzle_sha256` must match, while `prompt_sha256` differs. The shared `generate` stage freezes a program and answer. `analyze` supplies the workload metrics. `render.options.presentation` chooses a positional table or JavaScript. The same program can be presented differently without placing a renderer in the general runner. Only the exact prompt goes to the model as the task. The expected answer stays with the grader.

To try a different representation, work in a copy of the experiment. Extend the grid handler’s presentation choices and add an evaluation ID to the plan. First verify the new prompt and independently check the expected tuple. The [paired rendering test](../../tests/test_workflow_evaluation.py) checks every displayed cell reference and executes the JavaScript with Node. If you reuse an existing ID in a copy, rerender before comparing. The report rejects a saved presentation that disagrees with the configuration.

### Change the recall source without losing the request boundary

```bash
recall=benchmarks/recall/experiments/batched-recall
plan="$recall/plans/replay.json"
benchmark-workflow prepare --plan "$plan"
benchmark-workflow report --plan "$plan" --report summary --output scratch/recall-preview
```

The `select` stage uses the original batch size, ordinal and order. The ten question IDs in `generation/select/batch.json` must agree with `prompt.txt` and every scored request. The summary distinguishes six calls from sixty graded answers. `show_groups` changes the paper-level display without changing usage totals. Check the `requests` and `estimated_cost_usd_n` fields in `data.json` after any regrouping.

To select another batch, change `select.options.batch` in a separate experiment that retains the relative references to `examples/`. Prepare it and compare prompt hashes. Keep the batch number and question order even when only some answers will be reported. A changed question can affect every answer in its request. A reviewed alias changes the grading key and permits local rescoring if the corresponding original replies exist. The supplied replay checks those grades against the archive. A new grading policy needs its own revision and evidence. The [experiment instructions](../../benchmarks/recall/experiments/batched-recall/README.md#verify-against-a-private-archive) explain the private replay boundary.

### Build requests during execution and recover a trial

```bash
plan=examples/ordered-pair/plan.json
benchmark-workflow execute --plan "$plan" --remaining --results-dir 'scratch/pairs/{evaluation}'
benchmark-workflow execute --plan "$plan" --remaining --results-dir 'scratch/pairs/{evaluation}'
```

On an empty destination, `scratch/pairs/local-pair/trial/trials.json` now contains one complete pair. The [handler](../../examples/ordered-pair/pair.py) reads the recipe directly, constructs each request at the time of the call and checkpoints its real local byte counts. If only one call survives, the shared in-memory cache is gone. The next invocation retains that evidence and restarts the pair. Increase `options.repeats` in a copy to add a pair. This works because the recipe identity excludes the target count. The local measurements say nothing about a hosted cache.

## Share an evaluation definition

For entries that differ in only a few settings, put the common settings and ordered stages in a file with `version: 1` and `kind: "evaluation"`. Omit its `id` and use an object for each plan entry. Each object supplies an `evaluation` path relative to the plan. The key supplies the ID. The resolved `title` can come from either place.

The [combined panel](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/plans/combined.json) demonstrates the pattern. Two entries can reference the same [GPT definition](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/evaluations/gpt.json), while another selects a different procedure. Entries share defaults and keep their own result directories.

Nested objects merge recursively. Arrays and scalars replace earlier values. In particular, an inline `stages` list replaces the entire sequence. A plan-owned `run` stays relative to the plan. The `evaluation` locator and `run` stay outside the composed settings. Read `ctx.evaluation_config` in your stage, report and merge handlers. Reopening `ctx.config` would read only the source file and miss the overrides.

## Provide a text inspection

Without `inspection.use`, the CLI can show the structure of the plan in JSON or text. For a custom view, put a callable reference in the experiment, for example `"inspection": {"use": "labels.py:inspect", "options": {"label": "Graders"}}`. The options become keyword arguments. This inspector works with the label example above.

```python
def inspect(plan, *, evaluation_ids, execution_path, comparison_path,
            parameters, format="json", label="Evaluations"):
    if format == "text":
        keys = evaluation_ids or plan.evaluations
        return label + " — " + ", ".join(keys) + "\n"
    return plan.description()
```

`benchmark-workflow inspect --plan plan.json --format text` prints the returned string verbatim. `--output FILE` saves the same text. JSON calls retain the original keyword arguments and need no `format` parameter. Return structured data with `files` and `evaluations` for JSON consumers. Keep inspection offline and free of credentials. Use `plan.documents.file(owner, reference)` for additional inputs or `plan.documents.protect(path)` for optional evidence so that `--output` cannot overwrite them. The [grid inspector](../../gridbench/inspection.py) illustrates a configurable table.

## Accept per-invocation values

`execute --param 'device="cpu"' --param 'threads=8'` makes `ctx.parameters` available to each selected evaluation stage. It contains a string and an integer here. With no parameters the mapping is empty. Stage `options` still arrive as keyword arguments. Decide in the handler which keys to accept, how to apply defaults, and which changes invalidate completed work. Validate inputs before making requests. Keep private values out of report data and CLI output.

For arbitrary groups, declare `id`, `label` and `sample_ids` for each group in a frozen dimension. A selection handler can translate an author's named groups into individual decisions. For example, the [ten-band handler](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/stages/bands.py) expands `{"dimension": "bands", "skip": {"unclassified": ["band10"]}}` for the selected cohort. A report can use the same dimension for table rows and any available metric for a chart. Tie saved decisions to the group revision so a reassignment refreshes scheduling while previously graded prompts keep their measurement identities. [Working recipe and explicit memberships](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/balanced-50/generation.json)

The [grid implementation](../../gridbench/identity.py) defines how `agent` and `crystal` select the request configuration. Its `measurement_revision` function identifies the parts of a request that matter for the answer. `provenance` describes how the request ran. A benchmark comparing endpoints can include endpoint identity in its own key. A local evaluator can work entirely without agents. The [parameter tests](../../tests/test_workflow_evaluation.py) exercise that case.

## Connect a model and preserve evidence

A new evaluator can use [Crystal Lattice](../crystal-lattice.md) through the existing adapter. Start from the [paired-grid evaluation](../../benchmarks/arithmetic/experiments/paired-grid/evaluations/table-medium/evaluation.json). Keep the display title, `runtime.agent`, the path `runtime.crystal`, optional `runtime.overrides` and `execution` settings together. Use local environment variables or a provider credential store for secrets. For this adapter, `expected_auth_mode` and `expected_service_tier` check observed routing. If a required route is absent or different, the attempt is unscored. A title cannot establish which route the provider used.

### Map grid conditions to agent settings

The grid handlers read two public strings from the effective configuration of the selected agent. For example, a plugin might use `deployment` and `inference.level`. The following fragment lets the agent provide both defaults.

```json
{
  "runtime": {"crystal": "../crystal.json", "agent": "my-agent"},
  "condition_paths": {"model": "deployment", "effort": "inference.level"}
}
```

To vary only the deployment, add `"runtime": {"overrides": {"deployment": "other"}}` to one plan entry. `condition_paths` stays in the shared definition. Paths start at the effective settings root. Each dot selects a nested field. Use only public identifiers here because the grid publishes the resolved model and effort. Missing, empty or non-string values fail before submission. The paths never produce request settings. The grid applies its tool restrictions and passes the overrides to Crystal Lattice unchanged.

The [GPT definition](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/evaluations/gpt.json) reads `reasoning_effort`. The [GLM definition](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/evaluations/glm.json) reads `request_options.reasoning_effort`. The GLM plan sets `request_options.reasoning_effort` in a nested object. Declare `"$merge": {"deep": ["request_options"]}` on the Crystal Lattice provider or agent to preserve siblings such as `thinking` through request overrides. Without an inherited policy, the override replaces the object. The request-options plugin also accepts flat `request_options__reasoning_effort` settings and gives them precedence over nested fields.

Grid JSON inspection exposes the requested pair as `conditions`. It can differ from provider-reported evidence. Check `inspect --format text` and `--remaining` against the same agent and file. Changing the title alone preserves coverage. For an evaluation that has no model or effort concept, choose handlers that define their own trial identity. The ordered workflow imposes no `condition_paths` requirement.

### Measure a rendered prompt

For one prompt per repeat, the [grid stage code](../../benchmarks/arithmetic/experiments/paired-grid/stages/grid.py) demonstrates the optional `PromptMeasurement` facility.

1. Construct a sample with `id`, `input_sha256`, `presentation`, exact UTF-8 `prompt`, its `prompt_sha256`, and a local `answer`. Configure `scoring.grader` as a callable taking the response and expected answer and returning `(correct, status)`.
2. In the submitting stage, call `PromptMeasurement.from_sample(ctx, sample, identity=measurement_revision, provenance=provenance).collect()`. The facility uses the configured repeat count, concurrency, pacing and timeout. It journals the pending batch and runs isolated, tool-free sessions. `--through execute` in this plan **can spend money**. Use `--through render` for an offline preview.
3. In the scoring stage, reconstruct the same sample and call `export_scores()` on the facility. The default score stage ID is `score`. Pass `score_stage` consistently if you change the ID. Keep the run workspace through export. A recorded reply can be recovered after interruption. A crash before any reply is journaled leaves the provider outcome uncertain.
4. A reader can call `compatible_scores()` to select observations with the same evaluation, input, presentation, prompt, answer and condition. `observations.json` and `scores.json` share attempt IDs. Count each call once. Display missing usage as unavailable. Preserve the observed route separately from requested settings.

`execute --remaining` on the paired grid submits only missing compatible repeats. A scored miss is complete. Plain `execute` can append independent attempts. If two independent answers cover the same repeat, the grid reports require an explicit pooling policy. A custom evaluator can instead define its own grouping, trial boundary, result format and checks. The recall example illustrates why one job per question would be wrong for a batched request.

## Change grid request wording without discarding puzzle measurements

The grid’s canonical frozen sample identifies the puzzle. Set `system_message` and `user_message` in the `gridbench.panel:evaluate` stage’s `options` to supply complete request templates. `{expected_count}` supplies output arity, `{program}` supplies the unchanged JavaScript and `{prompt}` supplies the canonical full prompt. Literal braces use `{{` and `}}`. Omitting either option preserves the agent’s system message or the canonical user prompt respectively.

The [pilot plans](../../benchmarks/arithmetic/shuffled-javascript/experiments/answer-format-pilot/plans/luna.json) demonstrate separate evaluations with explicit full message text. Their human-readable labels do not select built-in wording modes. The grid handler renders each request and the existing executor records the rendered messages privately and exports their hashes. Custom run handlers still apply their skip/classification logic before submission. A different benchmark handler owns its own configuration keys and can construct its requests differently.

The grid-owned `measurement_identity` descriptor excludes instruction text and grader source bytes. It retains resolved model/effort and other declared experimental settings. Use a new declared scoring revision for a substantive change to the correctness rule. Condition and request fingerprints continue to identify the actual collection procedure. Separate evaluation stores make each wording a fresh pilot condition without altering the historical comparison.

Invalid grammar or arity returns `correct: null` with `status: invalid_format`. Reports show the invalid count and valid coverage; no numeric substring is extracted. Legacy catalogs can declare `unscored_statuses` while retaining original score bytes for source verification. Valid responses still compare every integer with the frozen answer.

## Change groups, charts or scoring rules

The four-prompt [structure pilot](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md) freezes its prompts, metrics and group membership inside one ordered generation stage. With Node.js and the plotting extra installed, rebuild the inputs offline.

```bash
pilot=benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot
benchmark-workflow prepare --plan "$pilot/plans/luna-terra.json"
mkdir -p scratch
```

In [generation.json](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/generation.json), `stages[0].options.groups.dimensions` declares the groups. An interval `[8, 24]` includes values from 8 through 23. Explicit `sample_ids` allow the same baseline to appear in two directions. To regroup, copy the recipe, change the dimension rules and revision, refreeze in a new workspace, and check the new `groups.json` against the same sample and metric hashes. Point a copy of the experiment's `inputs.groups` at that file. Keep the previous revision available for reproducing earlier reports.

The [model profile](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/reports/per-model.json) chooses fields and charts through `stages.report.options`. `rows` assigns members to table rows, `sections` separates tables and `panels` separates plots. The [summary profile](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/reports/summary.json) independently defines cross-model views. To show only measured accuracy, try a copied profile with no charts.

```bash
plan="$pilot/plans/luna-terra.json"
cp "$pilot/reports/measured-accuracy.json" scratch/accuracy.json
benchmark-workflow report --plan "$plan" --evaluation gpt-6-luna-medium \
  --profile scratch/accuracy.json --output scratch/accuracy-preview
```

The output is `scratch/accuracy-preview/gpt-6-luna-medium/report.md`. Change the visible label in the copied profile, rebuild, and compare the underlying `tables.csv` and source scores. The measured values must stay the same. With a custom profile, resolve local `use` paths from the copy. A named report on an ordered stage instead gets its options from that stage’s `reports` list.

For a [shared definition](#share-an-evaluation-definition), add the model and effort under a new ID in the plan. For a standalone grid evaluation, copy only the configuration files and set the matching ID, title, agent, condition paths and any request overrides. Run `inspect` before submitting work. In a copy of the four-prompt pilot, adding the existing Sol evaluation to the Luna/Terra plan gives four open Sol repeats while both original evaluations stay complete. A comparison with pinned `runs` also needs an explicit entry for the new evaluation. An empty selection `[]` shows it with zero measured coverage. The [standalone Sol preview](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md#read-or-rebuild-the-model-reports) shows how the chart handles missing measurements.

The [skip example](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md#skip-individual-prompts) uses handler-defined metadata and plan options. A saved assumed pass or fail contributes to the combined result only when no measured grade takes precedence. It generates no usage or repeat observations. Preserve unknown and unresolved outcomes when changing the display.

| Change | Evidence check |
| --- | --- |
| Title, note, field list or chart scale | Rebuild a preview. Compare score hashes, raw series and denominators before and after the edit. |
| Group membership or cohort filter | Verify the selected IDs, distinguish listed and effective bands, and deduplicate overall totals. A filter must preserve the stored measurements. |
| Increased repeat count | Inspect the frozen plan’s missing slots, or exercise the ordered evaluator's own `--remaining` behavior. Existing matching repeats remain valid. |
| Different prompt, answer or grading implementation | Require matching identities. The single-prompt facility fingerprints the grader source and the expected answer. Keep evidence for both versions. |
| Changed grid model, effort or agent instructions | Record a new measured condition. A new evaluation ID keeps artifacts independently addressable. |
| Combining old runs | The [archived import workflow](../../benchmarks/arithmetic/balanced-panel/README.md) consumes scored source workspaces. Reimporting the same snapshot is idempotent. Use [plan merging](../benchmark-workflow.md#merge-independent-results-offline) for scored plan destinations. Preserve independent IDs and make overlap handling explicit. |

## Support merging when your evidence has a stable identity

The frozen-prompt facility supplies a merger for its own score rows. An ordered evaluation can opt in by adding `"merge": {"use": "labels.py:merge"}` to its evaluation document after implementing a handler. The label exercise above replaces local calculations and does not need this operation. The [paired-grid handler](../../benchmarks/arithmetic/experiments/paired-grid/stages/grid.py) and [recall handler](../../benchmarks/recall/experiments/batched-recall/stages/recall.py) demonstrate two different evidence formats.

- Define `merge(ctx, *, sources, **options)`. The first path is the existing destination, which may be absent. The rest are the distinct result roots resolved for this evaluation. A source may contain only another plan entry. Read all roots as immutable inputs.
- Check the evidence against the current evaluation and prepared inputs. Determine identity at the request boundary. Keep independent attempts, charge each request once, and reject conflicting copies. Reuse `combine_scores` from [workflow_merge.py](../../recallbench/workflow_merge.py) for the shared scored format.
- Write the complete merged versions of the files you own beneath `ctx.output_dir`. This is a temporary directory. `ctx.results_dir` is the actual destination. Files omitted from the output remain untouched. Exclude private run state and derived reports. Return the set of source paths you consumed if some sources may be irrelevant. Returning `None` treats all supplied sources as consumed.
- Raise an exception before publication on inconsistent inputs. Test a reversed reimport, an empty source, a conflict in the last evaluation and report rebuilding without the original runs. [Merge tests](../../tests/test_workflow_merge.py) also exercise nested custom artifacts, replacement history and shared destinations.

## Verify before sharing

- Rebuild from a clean copy without Git metadata, private runs or credentials. Verify the prompt bytes, keys, selected request IDs, totals and report links. Rebuilding saved reports is distinct from collecting new answers.
- Check one incomplete trial, one changed input and one missing usage value. Test that subsequent stages work with reports omitted. Compare chart source rows and units as well as chart appearance.
- Include the reproducible inputs, credential-free configuration, handlers, reviewed scored exports, report artifacts and standalone instructions. Keep private journals, provider messages, errors, local sessions and credentials out of the publication. Inspect generated files before staging them.
- Run `python -m unittest discover -s tests`. The [authoring walkthrough test](../../tests/test_benchmark_guide.py), [named report tests](../../tests/test_named_reports.py), [recovery tests](../../tests/test_workflow_measurements.py) and [recall replay tests](../../tests/test_batched_recall.py) show the public boundaries to preserve.
