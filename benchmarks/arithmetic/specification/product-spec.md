# Arithmetic Grid Benchmark product specification

An arithmetic evaluation gives a model a grid of numbers and formulas and asks for an ordered tuple of integers. Each measured attempt is tool-free. A **setting** defines generator parameters, a **seed** selects a puzzle at that setting, and a **presentation** determines the text or code the model sees. Each model condition has its own results. A comparison selects which measurements to show.

The grid benchmark adopts the [shared workflow](../../../docs/development/specifications/benchmark-workflow/product-spec.md) for dispatch and the scored facilities for model-backed comparisons. Its generators, keys, workload metrics, repeat rules and charts are arithmetic contracts. A generation-only workload report requires neither model observations nor a score file.

## Task families and comparisons

An arithmetic grid consists of given values, formulas, and an ordered list of
requested outputs. Each formula reads operands from earlier logical rows or
from givens. A binary operation combines two values. A modular result is a residue from zero through one less than the modulus. The reduction point depends on the family. The solver returns the requested values in order. The scorer
compares that tuple with the frozen answer key.

| Grid family | Parameters and role |
| --- | --- |
| Arithmetic expression grid | Generated rows, width, available row lags, starting rows and value range, operations per cell, operator set, modulus, and expression fold order. The configured left or right fold is evaluated before the completed cell is reduced modulo the modulus. An unreduced intermediate can exceed the cell’s final value. |
| Repeated sliding-window grid | Width, window height, calculations per cell, rule phases, repeats, optional partial final cycle, and modulus. A rule phase specifies one row of formulas. Each phase reads the current window, appends a complete row, and advances the window. The family folds operands left to right and reduces after each binary operation. The final row supplies outputs in column order. Size specifies a square window. |
| Output-connected rectangular grid | Width, generated rows, lookback, calculations per formula, requested outputs, modulus, and wiring profile. Every computed formula reaches an output structurally. Wider internal rows can merge toward a fixed number of requested outputs. |

The benchmark supports mixed samples across the available workload range and controlled comparisons of shapes.

**Historical experiment setup — focused sliding-window comparison.** This study uses the mixed shuffled cutoff cohort as its historical control. Its directions vary repeat, width,
height with calculations per cell, size with calculations per cell, width with
repeat, or height with both repeat and calculations per cell. The frozen plan identifies contributing settings and seeds and specifies the selected work or density range when another property varies. The natural-height
comparison matches work while changing the window height. A source-placement
comparison can vary how far the same definitions appear apart in the prompt.
Each comparison identifies the properties held fixed and those that change with the generator parameter.

### Sliding-window parameters and bounds

The sliding-window generator accepts integer settings. The following limits apply to this family. They do not constrain other benchmark handlers.

| Configuration | Symbol | Interpretation |
| --- | --- | --- |
| `width` | W | Number of columns, 2 through 256 inclusive. |
| `height` | H | Positive number of starting rows. It must exceed `calculations`. |
| `size` | — | Square shorthand. An explicit width or height takes precedence for that dimension. If `size` is null, both dimensions are required. |
| `calculations` | K | Binary operations per cell, with `1 ≤ K < H` so each phase can draw distinct input positions. |
| `rule_rows` | P | Positive number of rule phases. A null or omitted value uses H. |
| `repeat` | R | Number of complete cycles, at least zero. This changes the puzzle, independently of model measurement repeats. |
| `tail` | Q | Additional rows after the complete cycles, default zero, with `0 ≤ Q < P`. |
| `modulus` | M | Integer from 2 through 2²⁶ inclusive, default 7, preserving exact JavaScript arithmetic. |

The generated row count is `R × P + Q`. The number of generated cells `W × (R × P + Q)` must be between 1 and 10,000. Starting cells are excluded. [Grid identity](requirements.md#agb-001)

## Presentations

| Presentation | What the model sees |
| --- | --- |
| Mathematical expressions | Named givens and formulas using arithmetic notation and a stated modulus. |
| Repeating rule table | A starting window and the operands and operators for each rule phase. A row lag denotes how many completed rows back to read, and a repeat advances through the phase sequence. |
| Ordered positional table | The unrolled puzzle in chronological rows. References identify their displayed row and column. |
| Shuffled positional table | Givens and intermediate formulas move within the table. References are rewritten to their displayed destinations and requested outputs stay in their stated order. |
| Ordered compact JavaScript | Unrolled declarations with numeric assignments evaluated in chronological order, followed by the output statement. |
| Shuffled compact JavaScript | Permuted declarations with deferred, cached formulas that resolve forward references when the output is requested. |

**Paired-grid example.** The [generation recipe](../experiments/paired-grid/generation.json) declares one top-level `instance` with `id`, `seed` and `spec`. The `generate` stage saves `puzzle.json`. The `analyze` stage reads it and saves `metrics.json`. The optional `workload` report consumes the stage named by its `source_stage` option and writes `tables/workload.md` inside its report directory. These filenames and options belong to the grid handlers.

**Paired-grid evaluations.** The `table-medium` and `javascript-medium` entries select the same grid-owned `render` handler with `presentation` set to `positional-table` or `javascript`. It renders the prepared program in the same shuffled placement and keeps the answer key out of both prompts. The first uses displayed cell references, the second deferred JavaScript definitions. Their `presentation.json` files identify the underlying puzzle and the distinct `shuffled-table` and `shuffled-compact-js` prompts. The two evaluations request GPT-6 Luna at medium effort through API Flex. Each uses `render`, `execute` and `score` in that order. `--through render` is the offline prefix. Full execution submits each selected prompt and grades it against the common key. `--remaining` reuses compatible scored repeats. The [example results](../experiments/paired-grid/README.md#read-the-saved-demonstration) provide one observation per presentation. [Configuration and output paths](../../../docs/development/specifications/benchmark-workflow/product-spec.md#example--evaluation-declarations-and-rendered-evidence)

**Paired-grid merging.** The evaluation’s `merge.use` selects the grid handler. It combines matching rendered prompts, request observations and graded attempts without changing source runs or report selections. [Merge example](../experiments/paired-grid/README.md#merge-completed-grid-results)

**Paired-grid reports.** The optional `accuracy` report on each `score` stage and the `summary` report on the [comparison](../experiments/paired-grid/comparisons/table-and-javascript/comparison.json) each write `report.md` and `data.json`. The comparison’s `options.evaluations` determines the order and membership of its rows. `fields` selects the visible columns from `accuracy`, `coverage`, `unscored`, `span`, `reasoning` and `cost`. A `note` adds explanatory text. The linked data preserves the attempt IDs, presentation, route, statistics and missing repeat numbers even for hidden columns.

Accuracy is correct answers over scored attempts. Coverage is distinct scored repeat numbers over the configured repeat target. Independent measurements of a repeat require explicit `overlap: "pool-attempts"` to contribute together. Missing accuracy is displayed as a dash. The comparison total combines requests across presentations of one puzzle. The `span` field gives peak source span in displayed lines for each presentation. These small reports use tables because the example has one puzzle and no distribution of workloads to plot.

Renderings of a matched puzzle share the expected ordered answer and retain
separate prompt identities. The table pair changes placement and addresses.
The current JavaScript pair changes declaration order and evaluation style.
The comparison identifies both changes. The earlier chronological
JavaScript formatter also supports a more readable layout. Each report records
which format and renderer version it used.

<a id="score-an-answer"></a>

## Answer grammar and scoring

The shipped exact-tuple grader accepts a comma-separated sequence of integers in the requested output order. Each integer has one to twelve digits and an optional sign. Whitespace around the tuple and commas and one enclosing pair of parentheses are permitted. A score requires the exact arity and values of the frozen key. Invalid-format and operationally unscored attempts remain distinct in accuracy, retry and usage statistics. A format error supplies neither a pass nor a failure. It is not repaired by extracting a numeric substring. Reports expose invalid-format attempt counts and valid repeat coverage; usage and cost retain every actual request.

| Condition | Grading status | Example for key `[2, 5]` |
| --- | --- | --- |
| Exact tuple | Scored, correct | `2,5` or `(2, 5)` |
| Correct arity, unequal values | Scored, answered miss | `5,2` |
| Invalid format or arity | Unscored, invalid format | `2`, `Answer: 2,5`, or an empty response |
| Textual abstention | Unscored, invalid format | No abstention token is prescribed; `UNKNOWN` is not a numeric answer. |
| Operational failure | Unscored | Timeout, missing model reply or rejected route |

### Request message templates

A `gridbench.panel:evaluate` stage accepts optional `system_message` and `user_message` options containing the complete text of each message. They are templates owned by the grid handler. No named wording mode or invocation selector is required.

```json
{
  "id": "evaluate",
  "use": "gridbench.panel:evaluate",
  "options": {
    "system_message": "Solve the supplied JavaScript using only the supplied data. Your entire final response must be exactly {expected_count} comma-separated integers in the order printed by the program. Include no explanations, labels, Markdown, code fences, or other text.",
    "user_message": "What does this JavaScript print?\n\n{program}"
  }
}
```

| Placeholder | Value supplied by the grid handler |
| --- | --- |
| `{expected_count}` | Number of requested output integers, without reference values. |
| `{program}` | The unchanged JavaScript body of the canonical frozen prompt. |
| `{prompt}` | The complete canonical frozen prompt. |

Unknown placeholders, conversions and format specifications are rejected. Literal braces are escaped as `{{` and `}}`. The `program` placeholder applies to the frozen grid JavaScript representation. Omitted `user_message` preserves the canonical prompt. Omitted `system_message` preserves the selected Crystal Lattice agent’s system message. A configured system template replaces that setting for the request.

Instruction templates are applied at final request construction, including when a custom run handler classifies skipped points. They do not replace the run handler or change measurement eligibility. Changing the template preserves earlier valid grades. Pending work retains its original request evidence before new submissions use the updated templates. Inspector JSON identifies each configured grid stage’s templates. The usual `execute --remaining` fills open repeats with the current configuration.

<a id="rebuild-or-run-the-four-prompt-experiment"></a>
<a id="configure-a-grid-evaluation"></a>

## Example — shipped shuffled JavaScript configuration

The four-prompt experiment uses ordered generation and evaluation stages. The following bindings describe this experiment. Other grid evaluations may select different handlers and profiles.

| Configuration | Effect in this example |
| --- | --- |
| `generation.json` → `stages[0].use` | `gridbench.frozen:prepare` reads `options.instances`. Each instance supplies `id`, `setting`, `seed`, `spec`, `variant`, and optional metadata. `variant` selects ordered or shuffled compact JavaScript. |
| Instance `spec` | Accepts `size` or explicit `width` and `height`, `calculations` per cell, `repeat`, `modulus`, `rule_rows` and `tail`. `repeat` advances through rule cycles. Evaluation `execution.repeats` counts measurements of the same instance. |
| Evaluation and scoring | The plan selects an evaluation definition with a Crystal agent, optional overrides and [paths to the model and effort](#grid-condition-paths). The `evaluate` stage selects `gridbench.panel:evaluate`. The experiment selects `gridbench.sweep:grade`. |
| Grouping and reporting | `generation/freeze/groups.json` freezes `options.groups.dimensions` memberships. `reports/per-model.json` and `reports/summary.json` each set `stages.report.use` and handler options for fields, tables and charts. In the model profile, `sections` separates groups into tables, `rows` assigns row groups, and `panels` assigns chart groups. |

For the shipped `plans/luna-terra.json`, `benchmark-workflow execute --plan PLAN --evaluation gpt-6-luna-medium --remaining` fills missing measurements for that evaluation. `--param new_run=true` collects independent observations. Durable attempts accumulate in `evaluations/<id>/results/scores.json`, with corresponding revisions in `conditions.json`. Raw journals belong to `runs/<plan-id>/`. `benchmark-workflow report --plan PLAN --with-summary` reads saved evidence offline and writes `evaluations/<id>/results/report/report.md` and `comparisons/luna-terra/report/report.md`. Prerequisites for this example are Python 3.10+ and the `plots` extra, with the configured provider and credentials additionally required for hosted submissions. [Generation configuration](../shuffled-javascript/experiments/structure-pilot/generation.json) · [Pilot instructions and reports](../shuffled-javascript/experiments/structure-pilot/README.md) · [Shared post-run layout](../../../docs/development/specifications/benchmark-workflow/product-spec.md#files-after-execution)

## Shared grid evaluations

The shuffled panel uses the [workflow’s evaluation reference rules](../../../docs/development/specifications/benchmark-workflow/product-spec.md#evaluation-references-and-overrides). The plan key identifies one model and effort pairing in this study. `title` labels the report. An additional pairing using an existing definition requires only another plan entry. [AGB-010](requirements.md#agb-010)

### Grid condition paths

A grid **condition** identifies the requested model and reasoning effort. The effective agent configuration supplies both values. It includes the selected provider and agent defaults, applicable Crystal Lattice configuration rules and the evaluation’s request overrides. Invocation parameters select the file and agent before the grid reads either value. [AGB-012](requirements.md#agb-012)

| Evaluation field | Contract |
| --- | --- |
| `runtime.crystal`, `runtime.agent` | Select the Crystal Lattice configuration file and the agent that will receive the request. |
| `runtime.overrides` | Optional Crystal Lattice request settings. The agent can supply either or both values without an override. The grid retains its tool and web restrictions. |
| `condition_paths.model` | Path to the requested model identifier in the effective agent configuration. |
| `condition_paths.effort` | Path to the requested reasoning effort in that same configuration. |

Each path starts at the effective configuration root. A dot descends into a nested object. Both paths must identify nonempty strings suitable for publication. For example, `model` can read an agent default and `request_options.reasoning_effort` can read a plugin option. The paths only read values. They never add settings to the request. A provider with different field names can use the same grid handlers by declaring its own paths and supplying its settings through Crystal Lattice.

The resulting `conditions.model` and `conditions.effort` are outputs of grid resolution. Inspection, repeat selection, scoring, merge and reports use the same pair. The pair is part of [measurement equivalence](#agent-selection-and-measurement-reuse). The evaluation ID, display title and provider observations have separate roles. The generic workflow assigns no meaning to `condition_paths`.

The shipped, self-contained grid configurations support offline inspection and report rebuilding without the Crystal Lattice SDK or credentials. Custom files with includes, mixins, overlapping settings governed by merge policies, variants or computed values, and files that supply the requested pair through placeholders, require Crystal Lattice’s configuration resolver and the referenced inputs. A missing, empty or non-string model or effort prevents submission. Inspection does not submit requests.

### Example of a mixed-provider plan

These entries illustrate the `evaluations` mapping for a mixed plan. The two Sol entries share a definition and keep separate results.

```json
{
  "gpt-6.2-sol-medium": {
    "evaluation": "../evaluations/gpt.json",
    "title": "GPT-6.2 Sol · medium",
    "runtime": {
      "agent": "api-standard-reason",
      "overrides": {"model": "gpt-6.2-sol"}
    }
  },
  "gpt-6.2-sol-xhigh": {
    "evaluation": "../evaluations/gpt.json",
    "title": "GPT-6.2 Sol · xhigh",
    "runtime": {
      "agent": "api-standard-reason",
      "overrides": {"model": "gpt-6.2-sol", "reasoning_effort": "xhigh"}
    }
  },
  "glm-5.4-high": {
    "evaluation": "../evaluations/glm.json",
    "title": "GLM 5.4 · high",
    "runtime": {
      "overrides": {"model": "glm-5.4", "request_options": {"reasoning_effort": "high"}}
    }
  }
}
```

In this example, `evaluations/gpt.json` sets a medium default for the [OpenAI agents](../shuffled-javascript/experiments/historical-cutoff/crystal.json). The first Sol entry inherits it. The second overrides it with `xhigh`.

```json
{
  "version": 1,
  "kind": "evaluation",
  "runtime": {
    "crystal": "../crystal.json",
    "agent": "api-flex-reason",
    "overrides": {"reasoning_effort": "medium"}
  },
  "condition_paths": {"model": "model", "effort": "reasoning_effort"},
  "execution": {
    "repeats": 1, "concurrency": 10, "requests_per_minute": 60, "timeout_seconds": 900
  },
  "stages": [{"id": "evaluate", "use": "gridbench.panel:evaluate"}],
  "merge": {"use": "gridbench.panel:merge"}
}
```

The example `evaluations/glm.json` selects the [Z.ai agent](../shuffled-javascript/experiments/historical-cutoff/crystal-zai.json) and independent scheduling. Its effort path reads the request-options plugin’s nested setting.

```json
{
  "version": 1,
  "kind": "evaluation",
  "runtime": {"crystal": "../crystal-zai.json", "agent": "glm-zai"},
  "condition_paths": {"model": "model", "effort": "request_options.reasoning_effort"},
  "execution": {
    "repeats": 1, "concurrency": 3, "requests_per_minute": 30, "timeout_seconds": 900
  },
  "stages": [{"id": "evaluate", "use": "gridbench.panel:evaluate"}],
  "merge": {"use": "gridbench.panel:merge"}
}
```

For the GLM entry, the plan sets the nested effort to `high`. The provider declares `"$merge": {"deep": ["request_options"]}` so Crystal Lattice can preserve any agent settings alongside the effort. Inspection reports `{"model": "glm-5.4", "effort": "high"}` in `conditions`. The grid sends no additional top-level `reasoning_effort` override. An agent already configured with those values gives the same pair when the entry omits `runtime.overrides`.

An entry can override just `runtime.agent` or `execution.concurrency` and inherit the file, repeat target, pacing and timeout. The configured limits apply within each evaluation. The panel processes selected evaluations in order. A different agent alone leaves the execution limits unchanged.

## Agent selection and measurement reuse

Grid evaluations use the resolved `runtime.crystal`, `runtime.agent` and optional `runtime.overrides`. An edited Crystal Lattice file can define several agents. The grid evaluator interprets two [invocation parameters](../../../docs/development/specifications/benchmark-workflow/product-spec.md#evaluation-parameters) independently. `crystal` selects a configuration file and `agent` selects an agent in the resulting file. Each supplied value replaces only its corresponding default for this invocation. Evaluation overrides and the tool-free constraints still apply. Crystal Lattice resolves the agent and its plugins. The selected file must declare the chosen agent. An invocation override applies to every selected evaluation. Different evaluations may use different agents, files and provider plugins within a single plan. Changing agents can change the resolved condition when a value comes from the agent.

| Example invocation | Selection |
| --- | --- |
| `benchmark-workflow execute --plan PLAN --remaining` | Evaluation defaults, including edits to the referenced file |
| `benchmark-workflow execute --plan PLAN --remaining --param 'agent="codex-reason"'` | A different agent declared in the configured file |
| `benchmark-workflow execute --plan PLAN --remaining --param 'crystal="./local.json"' --param 'agent="my-agent"'` | A file relative to the caller’s working directory and an agent declared there |

**Default equivalence.** A measurement is one repeat of the same model and reasoning effort on the same frozen puzzle, presentation and answer under equivalent answer-affecting settings. The frozen puzzle remains canonical when the evaluator changes the user-message wrapper or system-message wording. Such wording changes preserve earlier eligible observations. Exact sent messages and their hashes remain execution evidence. Grader implementation fingerprints are provenance; a substantive correctness-rule change requires an explicit scoring revision. Endpoint, login/API selection, credentials, tier and scheduling settings do not identify a measurement. Benchmark-owned identity rules apply independently of provider plugin configuration.

**Coverage and reruns.** An eligible scored answer, correct or incorrect, fills its repeat once. `--remaining` requests missing eligible measurements. `--param new_run=true` can deliberately repeat the same measurement through another agent. Both observations survive. The existing invocation selection, replacement and explicit pooling rules apply. Two observations of repeat 1 do not complete repeat 2. Unscored attempts and invalidated results cannot supply a measured answer.

**Interrupted grid panels.** Adding, editing or removing other evaluations in the same plan preserves recovery of an unchanged pending evaluation in its original workspace and results directory. Recovery retains the invocation and recorded attempts, submits only jobs missing from its journal and exports the batch once. Changing the agent or other pending inputs starts a separate invocation. The panel first exports verifiable recorded attempts under their original conditions. Remaining-work selection then reuses compatible grades and retries failed or missing repeats with the selected settings. An unverifiable historical batch stays in the private workspace. Inspection counts exported scores, so unexported replies can still appear as gaps.

**Controlled runs.** A separate empty results directory isolates measurements collected with a selected agent. The optional `expected_auth_mode` and `expected_service_tier` check newly submitted requests when explicitly configured. The supplied evaluations leave these unset. The choice of agent or tier imposes no filter on earlier answers.

**Reports.** Standalone and comparison reports disclose differing endpoints, authentication methods and service tiers among selected observations and distinguish requested settings, recorded settings and unknown values. A saved ChatGPT result retains its original provenance even when it satisfies an API caller’s request. A requested effort does not establish provider-confirmed effort. Pinned comparisons retain their original selection. [AGB-008](requirements.md#agb-008) · [AGB-009](requirements.md#agb-009)

## Grid inspection

The experiment can select `gridbench.panel:inspect` through the [inspection contract](../../../docs/development/specifications/benchmark-workflow/product-spec.md#inspection-formats-and-handler-contract). The grid handler owns the table and its column names. This example fragment of the experiment configuration selects the columns in display order. [AGB-011](requirements.md#agb-011)

```json
{
  "inspection": {
    "use": "gridbench.panel:inspect",
    "options": {
      "columns": [
        "title", "model", "effort", "agent", "auth_mode", "service_tier",
        "concurrency", "requests_per_minute", "repeats", "scored", "remaining"
      ]
    }
  }
}
```

`benchmark-workflow inspect --plan PLAN --format text` shows one row per selected evaluation. The grid table describes the settings for new requests after entry overrides and applicable invocation parameters. Its coverage uses the same eligibility rules as `execute --remaining`. The default JSON view and explicit `--format json` retain the structured detail, including `target_measurements` and the `missing_measurements` list of prompt IDs and repeat numbers. The JSON fields `configured_auth_mode` and `configured_service_tier` describe prospective routing. Column selection affects only text. The default table starts with the evaluation ID and omits the title and timeout.

| Grid columns | Meaning |
| --- | --- |
| `id`, `title`, `model`, `effort` | Evaluation ID, display title, provider model ID and requested effort. |
| `agent`, `auth_mode`, `service_tier` | Selected agent and the authentication method and tier identifiable from configuration, including Standard or Flex where specified. An unavailable value remains unknown. These fields describe intended execution. Recorded observations retain the actual route and any gaps in provider evidence. |
| `concurrency`, `requests_per_minute`, `timeout_seconds`, `repeats` | Maximum simultaneous requests, request-start rate, timeout and target repeats per selected prompt. |
| `scored`, `remaining` | Distinct requested repeats covered by an eligible graded answer and those still open. A wrong answer covers its repeat. Duplicate observations cover it once. A failed submission alone leaves it open. Omitted prompts have no requested repeats. |

## Metrics and interpretation

**Worked puzzle for the metric definitions.** The puzzle gives
`U = 0`, `V = 1`, `W = 2`, and `X = 3`. All operations reduce modulo 7. The
formulas are `A = W + X`, `B = U × A`, `C = B + V`, and `D = X + W`. The only
requested output is `C`, whose correct value is `1`.

| Metric | Meaning |
| --- | --- |
| Listed calculations | All binary operations in the expanded puzzle, including unused formulas. The example lists four. |
| Traced calculations | Binary operations reachable by following operands backward from the requested outputs. The example traces `A`, `B`, and `C`, for three. `D` is structurally unused. |
| Effective calculations | Traced operations for which replacing that operation's result with at least one other legal residue changes the final answer. The example has two, `B` and `C`. Changing only the result of `A` has no effect because `B` multiplies it by zero. Historical exports can call this output-sensitive or answer-consequential work. |
| Error masking | A traced operation is fully masked if every alternative residue preserves the answer, partly masked if only some do, and always consequential if every alternative changes the answer. The test changes one operation at a time. |
| Work fractions and answer reachability | Traced/listed, effective/listed, and effective/traced describe distinct fractions of the calculation count. The answer-path cell fraction counts computed cells structurally reachable from the outputs. Its complement is the structurally dead computed fraction. |
| Normative action work | An unweighted count of arithmetic and bookkeeping actions under a specified reference solution. The count includes formula evaluation, dependency expansion, operand reads, result bindings, reuse of computed results, resuming a suspended evaluation, and writing requested outputs. The selected strategy determines which actions apply. |
| Formula and arithmetic depth | Formula depth counts computed formulas on the longest output-reachable dependency chain. Arithmetic depth counts the longest chain in binary operations, including operations inside a formula. The primary dependency-depth chart uses arithmetic depth. |
| Dependency breadth | The largest number of output-reachable formulas at any one dependency level. Level widths give the counts at all levels. Traced formula count is their sum. |
| Open formulas | Formulas opened by the output-first traversal that are still unfinished at a step. The peak is their largest concurrent count. The cumulative value sums the count over steps. The mean divides the sum by the selected step count. |
| Cache retrievals and reuse | The output-first strategy caches named formula results and counts repeated operand reads of those results. Reuse fraction divides those repeated reads by all traced reads of computed results. The ordered reference strategy counts its ledger reads separately. |
| Retrieved results and open solution steps | Retrieved results counts distinct earlier operation results read by a step, including an intermediate within the same formula. Open solution steps counts previously computed values still needed by later steps. These counts answer different questions about what is read and what stays live. |
| Source span | At a trace step, the distance in displayed lines between the earliest and latest open formula. It applies to controlled presentation or context comparisons. |
| Solution span and retrieval distance | Solution span covers the operation steps from the earliest result read through the current step. Retrieval distance sums the ages of the distinct results read. Cumulative retrieval distance is a separate diagnostic for controlled experiments. |
| Liveness and value diagnostics | Peak live values counts the maximum number of values still needed by the answer graph at a chronological row boundary. Peak live computed values excludes givens. Historical views can also count individually sensitive live values. Maximum lookback is the largest row lag actually used. The pre-modulo peak describes the largest intermediate before reduction. Initial-cell sensitivity counts which individual changes to givens change the answer under the declared probe. |
| Reference density and cycles | Density is the fraction of the window's cells referenced by a rule phase. A repeated window at the same phase can repeat its future evolution. Cycle diagnostics record the repeated state and period. The cohort definition identifies applicable filters for cycles, all-zero answers, and minimum work. |

Reference work and trace metrics describe the puzzle under a specified solving
strategy. Model observations describe exact answers, elapsed time, token usage,
and estimated cost. Association analyses identify both the reference strategy and the model observations. The
[technical specification](technical-spec.md) gives the calculation algorithms. [Work measures](requirements.md#agb-002)

## Statistics and report tables

Each canonical report states the cohort, model, presentation, requested effort,
and available observed route and effort evidence. It links frozen sample and
configuration references, full scored data, detailed metrics, and chart inputs.
When an experiment shifts several parameters at once, the setting label names
those parameters and the supporting data preserves the actual values.

The experiment supplies independently configurable per-model and summary report
profiles. The following tables and charts specify the arithmetic defaults. A profile can select
fields, labels, grouping, charts, scales, and outcome treatment without changing
the stored data or formulas. A profile displaying only measured accuracy still links the full scores and metrics.

The default compact table has one row per puzzle setting and model. `L/T/S` stands
for listed, traced, and effective calculations. `Cum. open` is cumulative open
formulas. `Cache reads` uses the declared retrieval convention. `Depth` is
arithmetic dependency depth. [Table requirement](requirements.md#agb-003)

| Width × height, calculations, repeat | L/T/S | Normative work | Cum. open | Cache reads | Depth | Result points/raw | Reasoning correct/all | Cost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

- **Result points/raw** gives solved seed points and exact correct/scored
  attempts. Unscored counts appear separately. The experiment's repeat rule determines point resolution.
  For example, the historical three-repeat sweep calls a point solved with two or more correct attempts.
  A single-attempt point uses that score. Scored misses, unscored requests, skipped observations and assumed outcomes remain distinguishable.
- **Reasoning correct/all** includes the mean reasoning tokens among correct
  attempts with usage and a labeled diagnostic mean for the applicable set of
  attempts with usage. Each mean identifies its denominator. The historical band mean uses
  all scored attempts with reported usage. Reported zeroes participate in the mean. The report counts missing usage separately. The linked scores include input tokens, output tokens and elapsed time.
- **Cost** gives total estimated cost and the count of attempts with estimates.
  Each model/effort total identifies its scope, included retries, route and estimate coverage.
- Presentation comparisons include source span. Matched-context comparisons include density and generated rows. The report links the detailed parameters and applicable measurements.

The workload-band view groups observations by a declared workload metric and
numeric band. Listed-work and effective-work bands appear as separately labeled views. Each model and effort has its own table with the compact setting columns. The first cell identifies the band
and its observed width, height, calculations, and repeat settings. Structure metrics are averaged over distinct prompts. The table reports both point and attempt results.
A cross-model comparison table can supplement those tables. Full evidence tables retain unscored counts, usage coverage, an overall row and estimated total cost. Report profiles select displayed fields and may omit diagnostic columns. The comparison handlers accept `cost_coverage: false` to omit request-count suffixes from displayed costs while retaining the coverage data in CSV exports. Scored/planned and correct/scored keep their valid-answer denominators. Cutoffs describe the observed cohort. Reports give the sampled lower and upper bounds and midpoint where supported, mark missing or provisional endpoints, and separate wide tables by model group.

## Frozen groupings and comparison outcomes

The complete frozen cohort includes points skipped by some model evaluations.
Named grouping dimensions identify effective-work bands, experimental directions, presentations, and control or treatment cohorts. A profile can select a table
per direction and rows per band, or use these dimensions for chart panels.
Instances can belong to multiple directions and reuse their recorded answers
without another model call. Overall statistics deduplicate instance identity;
attempt statistics preserve actual repeats and retries.

A frozen group identifies its members by puzzle ID. Metric-derived bands also identify their metric definition, analyzer revision and half-open interval rule. For example, `[8, 24)` has label `8–23`.
Historical listed-work memberships remain available alongside effective-work memberships. Reanalyzing an instance does not silently move
it to another frozen band. A regrouped analysis is explicitly selected.

The arithmetic grouping contract is tracked in [AGB-005](requirements.md#agb-005).

For the scored grid comparison, a saved `basis: "assumed"` with `outcome: "pass"` or `"fail"` supplies an assumed outcome only when no scored measurement takes precedence. An explicit `basis: "unclassified"` with `outcome: null` records a skipped instance without assigning pass or fail. With no active attempts this appears as **unknown**. Active attempts that fail to decide the point are **unresolved**. The standalone pilot uses the broader label **Unresolved** for undecided points, including those without attempts. Existing `inference` and `inferred_*` configuration and data names refer to assumptions. A measured-only comparison suppresses assumptions in the displayed outcome population.

Measured attempt accuracy uses correct/scored attempts. Measured point accuracy
uses the declared repeated-attempt resolution rule. In the pilot, a point needs a strict majority of the larger of the requested repeat target and the number of active scored attempts. A point with incomplete or tied evidence can remain unresolved. A combined result counts
measured-pass points plus assumed-pass points over the unique selected cohort,
with unknown and unresolved coverage retained.

**Hypothetical counting example.** For 70 single-attempt points,
10 measured passes, 40 measured fails, 10 assumed passes, and 10 assumed fails
give `20/70` combined and `10/50` measured. No reasoning tokens, costs, or raw
attempts are invented for assumed points. A profile may show either statistic
or their breakdown with explicit labels; full data retains them all.

<a id="historical-comparison-scope"></a>

## Historical publication scope — shuffled cutoff and follow-ups

The shuffled cutoff control preserves the original scores, replay coverage and the original listed-work bands alongside effective-work bands. The selected historical publications include Luna, Terra, Sol and the final seven-model cohort. Corrected xhigh runs and post-direction follow-ups remain with their experiment, identified by original presentation, run condition and coverage. Superseded or invalidated observations remain available as marked historical evidence. See [cutoff control](requirements.md#agb-004), [historical coverage](requirements.md#agb-006), and the [original cutoff study](../shuffled-cutoff/experiment.md).

### Ten-band shuffled JavaScript panel

The [ten-band revision](../shuffled-javascript/experiments/historical-cutoff/balanced-50.json) selects 50 distinct prompts, five per named group. The first 40 preserve the baseline order and measurement identities. Group assignment, effective-work measurement and chart axes are independent. Each plan entry may classify specified groups as assumed failures or hold them unclassified. Membership changes refresh the affected decisions and retain compatible scores.

For this study, review uses two consecutive five-prompt bands with complete measured failures for the same model and effort. The plan records the chosen group IDs. A replay uses those assignments. Inspection distinguishes measured, assumed, held and eligible missing repeats. Per-model and summary reports expose measured accuracy, combined passes over the selected cohort, and held or undecided coverage. Observed outcomes take precedence and only attempts contribute usage and cost. The 40-prompt comparison remains independently reproducible. [Grouping requirement](requirements.md#agb-005)

### Historical cutoff selection and reports

The [historical cutoff](../shuffled-javascript/experiments/historical-cutoff/README.md) preserves the actual per-model sample selections. Each plan entry supplies lists of omitted instance IDs grouped by reason under `run.options.omit`. The handler assigns no assumed outcome. Report populations distinguish unscheduled instances from selected instances with no evidence, attempts without a decision, measured passes and measured failures. Unscheduled prompts stay in the coverage export and outside measured chart panels. Unscored attempts retain their cost coverage and appear as unresolved in the outcome panels.

The `cutoff` comparison selects the original invocation IDs and verifies the recorded cohort before displaying historical findings. The `current` comparison reads compatible active observations and omits the historical findings. A separate model or comparison profile can change fields, grouping and charts. Summary `transition_axes` selects reported workload bounds. The optional `efficiency` view selects a frozen band dimension for accuracy and correct-answer reasoning. [Historical coverage](requirements.md#agb-004)

### Balanced comparison and historical conditions

The [combined selection](../shuffled-javascript/experiments/historical-cutoff/plans/combined.json) gives all included model and effort combinations the same ordered set of balanced prompts. For this plan, `benchmark-workflow execute --plan PLAN --remaining` uses the shared Flex agent for eligible GPT entries and the Z.ai agent for GLM. Each GPT-6.2 Sol, GPT-6.2 Astra and GPT-6.3 Astra entry selects the Standard API agent through `runtime.agent`. No global agent override is needed. A completed compatible ChatGPT or Flex answer still covers its repeat. `benchmark-workflow report --plan PLAN --with-summary` includes new entries in the unpinned comparison and preserves the earlier observations. [AGB-010](requirements.md#agb-010)

The [medium selection](../shuffled-javascript/experiments/historical-cutoff/plans/medium.json) selects one medium evaluation per included GPT model. Shared evaluation IDs reuse compatible grades from the same stores even when their plans use different definitions. An entry without scores appears with open coverage in the combined report. Each supports selected execution followed by `report --with-summary`. The [seven-model selection](../shuffled-javascript/experiments/historical-cutoff/plans/balanced-medium.json) retains the original corrected panel. Route-specific reruns use a separate results root.

The extended revision preserves the original 77-prompt control and adds a union, a balanced panel, a Sol population and a shared-source intersection. The pinned historical views preserve their original observations across later runs. The shared-prompt view reports all coverage cells and limits its charts to complete request series. `columns` in a summary band table limits the number of evaluation columns displayed together. [Historical coverage](requirements.md#agb-006)

## Reporting charts

### Primary charts

A scatter panel with no eligible coordinate pairs displays “No eligible measurements” and contributes no plotted rows. The missing-point count still includes the selected prompts. A missing outcome can remain visible in a structure plot when both structure coordinates are available.

The primary charts use comparable axis scales for the control and each focused direction, a panel per model and direction, and separate ordered and shuffled views. Procedural evidence retains its family-specific units. Dependency Graph and Rulebook keep separate depth × width and depth × gate evaluations or updates views. [Chart requirement](requirements.md#agb-007)

| Chart | x | y | Interpretation |
| --- | --- | --- | --- |
| Open formulas | Effective calculations | Cumulative open formulas / traced calculations | Their product is cumulative open formulas weighted by effective/traced calculations. This preserves the historical mean-open axis. |
| Retrieval intensity | Effective calculations | Traced cache retrievals / traced calculations | Their product is traced cache retrievals weighted by effective/traced calculations. |
| Action-work intensity | Effective calculations | Normative action work / traced calculations for the traced reference strategy | Their product is traced action work weighted by effective/traced calculations. Historical views using listed action work identify the strategy and scope. |
| Dependency structure | Effective calculations | Arithmetic dependency depth | The product is a depth-weighted workload heuristic. |
| Exact accuracy | Effective calculations or the declared workload metric | Correct/scored attempts | Each model and direction has a sample count. |
| Reasoning efficiency | Effective calculations or normative action work | Reasoning tokens from correct attempts | Usage coverage is explicit. Settings with no correct answer remain in the accuracy view. A comparison can report total reasoning tokens per normative action across the same measured correct attempts with recorded usage. Each eligible repeat contributes its prompt’s action count once. Workload-band tables and charts can use the same half-open intervals on the selected reference metric. |
| Prompt-level reasoning | Effective calculations | Mean reported reasoning tokens from correct attempts on that prompt | One dot represents a prompt with a correct attempt and reported usage. Prompts without a y value remain in the outcome charts. |

The default arithmetic charts use circular dots for observations. Outcome colors are dark green for
measured pass, red for measured fail, light
green for assumed pass, orange for assumed fail, and gray for unknown or
unscored. When approved assumptions apply, the profiles support measured-only and separately labeled combined views and correlations. The selected profile decides which to
show and records its choice. Each assumption retains its evidence and policy.
Additional quantitative metrics normally use their own panels. An optional third encoding uses a common marker outline scale.

The pilot reports use Spearman rank correlation for eligible series. The statistical method for a historical analysis remains the one specified for that study. The choice of Spearman for newly calculated historical comparisons remains under review. Association statistics use the raw x and y values and their product, grouped by the applicable cohort, model, effort, presentation and direction. Each view identifies the statistic, analysis unit, counts and unavailable values. Near the sampled transition, the comparison reports pass/fail workload overlap, the role of masking, and reasoning usage among correct attempts. Paired claims require verified matching samples and compatible
conditions. The Task 180 comparison labels the different execution routes.

### Secondary and historical charts

| Chart | x | y or companion view |
| --- | --- | --- |
| Traced-work state | Traced calculations | Cumulative open formulas / traced calculations |
| Normative-work state | Normative work | Cumulative open formulas / normative work |
| Cache reuse | Traced computed-result reads | Repeated cache retrievals / traced computed-result reads |
| Effective-step state | Effective calculations | Open-formula sum over effective steps / effective calculations |
| Effective-step retrieval | Effective calculations | Retrieved-result sum over effective steps / effective calculations |
| Controlled parameter or context | Varied parameter, source span, prompt size, or height | Exact accuracy and correct-only reasoning usage in separate panels. The view specifies workload matching or controls. |
| Historical liveness or density | Listed calculations | Peak live values, individually sensitive live values, or reference density, with their original definitions |
| Profile structure | Effective calculations | Formula depth, arithmetic depth, or peak dependency breadth, in separate views. Offline profiles use neutral points. |

Each chart retains its original file, source table, and axis definitions. Its metadata identifies units, ratio and product, scale, aggregation, model, route, outcome treatment, and current, diagnostic, historical or invalidated status. The archive retains the raw normative work × cumulative open formulas view, legacy views superseded by effort or denominator corrections or separated presentations, and efficiency views that used failed-answer tokens.

Task 180's exact cohort, original bands, and reconciliation evidence belong
with the experiment. [Shuffled cutoff experiment](../shuffled-javascript/experiments/historical-cutoff/README.md)
