# Benchmark workflow requirements

This record covers the shared workflow for creating, running, and publishing benchmarks. The [product specification](product-spec.md) describes the public behavior. The [technical specification](technical-spec.md) describes its implementation. The status columns refer to the specific outcome in each row. “Pilot” refers to the frozen-prompt arithmetic experiment.

## Define and run an experiment

| ID | Required outcome or constraint | Implementation | Verification | Documentation |
| --- | --- | --- | --- | --- |
| <a id="bwf-001"></a>BWF-001 | A contributor can locate the generation, plan, and runtime configurations and recover the same versioned experiment inputs, whether they are prompts, structured instances, or trial parameters. | Frozen prompts and prepared grid programs supported | Archived prompts matched. Structured program and key reproduce from the published recipe. | [Pilot reproduction][pilot-freeze] and [paired grid][paired-grid] |
| <a id="bwf-002"></a>BWF-002 | Authors can select shared or custom stages and handler-owned options through the standard commands. Every experiment has `generation.json`. Generation and evaluation stages run in declared order. An empty generation stage list passes its instance configuration through unchanged. | Ordered generation and legacy configured dispatch implemented. Ordered evaluation dispatch pending. | [Generation CLI][generation-test] verifies order, empty generation and custom options. Execution-time pass-through pending. | [Paired grid][paired-grid] and target contracts |
| <a id="bwf-023"></a>BWF-023 | A contributor can run a configured experiment outside Git. | Frozen-prompt pilot and ordered generation supported | [Outside-Git inspection][plan-test] and [generation CLI][generation-test] exercised outside the checkout | [Pilot guide][pilot] and [paired grid][paired-grid] |
| <a id="bwf-019"></a>BWF-019 | From configuration, a contributor can locate each stage or report directory. Its handler receives its own directory, can read relevant saved stages, and controls its artifact layout without having to declare individual inputs, outputs, or an entry file. | Generation and generation-report directories implemented. Evaluation-stage directories pending. | [Generation CLI][generation-test] verifies inspection, read-only discovery, nested outputs and separate preview. | [Paired grid][paired-grid] and [stage contracts][stage-spec] |
| <a id="bwf-016"></a>BWF-016 | An evaluation can choose how and when to turn generated or curated inputs into requests. Different evaluations may present the same input differently, batch items in one request, or issue several ordered calls in one trial. | Fixed-prompt plan execution | Paired presentations, batched recall, and a multi-call trial through the general plan pending | Target specified |
| <a id="bwf-022"></a>BWF-022 | Each scored item or trial is traceable to its exact request context, including presentation and order where relevant. A batch retains each item's score. Usage and cost count once per actual request, including when a report reuses item scores. | Single-item pilot | Single-item results available. End-to-end batched and multi-call accounting unverified. | Single-item pilot documented. Batch contract specified. |
| <a id="bwf-003"></a>BWF-003 | A contributor can resume the same interrupted invocation at the evaluation-defined trial boundary, retaining its actual attempts. | Frozen-prompt recovery | [Interrupted export and resume][run-test] verified. Custom trial recovery pending. | [Pilot execution][pilot-run] |
| <a id="bwf-008"></a>BWF-008 | An evaluation identifies its title, model, effort, Crystal Lattice config and agent, overrides, and execution settings. A run retains its resolved settings and available evidence of the settings actually delivered. | Config snapshots and override forwarding | Live Luna/Terra runs recorded the API/Flex route and requested medium effort. Historical unknowns remain identified. | [Evaluation configuration][pilot-files] |

## Manage coverage and evidence

| ID | Required outcome or constraint | Implementation | Verification | Documentation |
| --- | --- | --- | --- | --- |
| <a id="bwf-013"></a>BWF-013 | A contributor can run selected evaluations from a preset plan, fill remaining coverage, and build full-plan reports. Adding instances or increasing repeats requests only the additional compatible coverage. Deliberate independent runs and explicit replacements remain distinguishable. | Pilot scheduling and incremental execution | [Selected and remaining runs][run-test] and [repeat, cohort, and replacement cases][increment-test] verified | [Pilot execution][pilot-run] |
| <a id="bwf-007"></a>BWF-007 | Each model condition has its own configuration, results, and standalone report. A contributor can add a condition and select its runs in one or more comparisons while preserving existing measurements, resolved plan/config revisions, and previously published run selections. | Independent evaluations and comparison selection | [Model addition and run selection][comparison-test] and [plan extension][increment-test] verified in pilot | [Pilot comparison][pilot-compare] |
| <a id="bwf-004"></a>BWF-004 | Separate invocations can append results and provenance to the same configured or overridden results directory. A contributor can also override the run directory independently. Concurrent requests for remaining work avoid duplicate submissions and interrupted exports are recoverable. Deleting the disposable run directory after export preserves inspection, further execution, and offline reporting. | Durable pilot results | [Scratch deletion, concurrent submission and interrupted export][run-test] verified | [Pilot file ownership][pilot-files] |
| <a id="bwf-015"></a>BWF-015 | A contributor can combine compatible independent executions and retain both originals. Reimporting an observation counts it once. Complementary coverage combines, and independent overlapping observations stay distinct until an explicit aggregation is chosen. | Pilot import and comparison pooling | [Import][stage-test] and [overlap selection][comparison-test] exercised separately. Full execution merge pending. | Target specified |
| <a id="bwf-005"></a>BWF-005 | Offline historical import and metric backfill preserve recorded outcomes, verify available sample and request identities, and disclose the analysis revision and covered, unmatched, and excluded records. | Pilot replay and backfill | Archived cutoff counts and corrected-wave inputs reconciled in [Task 240][task] | Pilot evidence recorded |

<a id="bwf-014"></a>Earlier references to **BWF-014** (plan extensions) resolve to [additional coverage](#bwf-013) and [preservation of earlier model results and selections](#bwf-007).

## Produce reports

| ID | Required outcome or constraint | Implementation | Verification | Documentation |
| --- | --- | --- | --- | --- |
| <a id="bwf-021"></a>BWF-021 | An author can attach zero or more named reports to a stage or comparison. A report runs independently on its selected saved stage data, including analysis available before model execution. Skipping all reports leaves later stages usable. A cross-model report belongs to its comparison. | Named generation reports implemented. Evaluation-stage and named comparison reports pending. | [Generation CLI][generation-test] exercises report-free preparation and offline rebuild from analysis. | [Paired grid][paired-grid] and [stage contracts][stage-spec] |
| <a id="bwf-009"></a>BWF-009 | Separate per-model and summary profiles configure fields, charts, grouping roles, titles, static commentary, and computed statistics or commentary. A copied profile rebuilds from saved evidence into another directory without provider calls or changes to the original scores. | Pilot model and comparison profiles | [Copied model profile][model-test] and [custom comparison profile][comparison-test] verified | [Pilot reports][pilot] |
| <a id="bwf-010"></a>BWF-010 | The complete selected cohort, including skipped points, supports frozen, named, ordered, overlapping group memberships. A report can reuse a point across views, count it once in the overall total, or filter it out while preserving its scores. Backfill preserves group membership until an explicit revision. | Frozen pilot groups and grouped reports | [Overlap and backfill][plan-test] and [report filtering][increment-test] verified | [Pilot grouping][pilot-groups] |
| <a id="bwf-011"></a>BWF-011 | An evaluation can skip individual instances and record an assumed pass, assumed fail, or unclassified outcome with its basis. Measured evidence takes precedence. Reports retain distinct measured, assumed, unknown, and unresolved counts and can show measured or combined accuracy. Only actual attempts contribute usage and cost. | Pilot evaluator-owned classifications | [Both assumed outcomes, measured precedence, and combined denominators][skip-test] verified | [Pilot skip example][pilot-skips] |
| <a id="bwf-006"></a>BWF-006 | A reader can trace a published statistic or chart to its selected evidence, metric definition, units, denominator, coverage, and treatment of outcomes. Historical and invalidated results retain their publication status. | Pilot reports and historical drafts | Pilot model and comparison reports exercised. Final historical report review pending. | [Reporting specification][report-spec] and pilot reports |

## Publish and preserve studies

| ID | Required outcome or constraint | Implementation | Verification | Documentation |
| --- | --- | --- | --- | --- |
| <a id="bwf-020"></a>BWF-020 | The finalized study publishes the credential-free setup, instructions, per-model results, and cross-model summary. From a clean checkout a reader can rebuild those reports offline and rerun the procedure with new observations. Raw responses, provider messages, request journals, and sessions remain private. | Pilot setup and reports available. Final publication pending. | Final clean-checkout reproduction pending | [Publication target][publication] |
| <a id="bwf-012"></a>BWF-012 | Historical migration preserves original mixed runs and reports in an ignored archive, raw evidence in ignored final execution storage, and a reconciled mapping to per-evaluation results and provenance. Retiring a duplicate working copy preserves this evidence. | Pilot replay only | Final source-to-export reconciliation pending | [Migration specification][migration] |
| <a id="bwf-018"></a>BWF-018 | Publications of the selected historical grid and recall studies preserve the substance of the original reports and their limitations, identify later analyses or corrections, and explain each study's role in benchmark development. | Historical arithmetic drafts | Cross-family comparison with original reports pending | [Historical studies][history] |
| <a id="bwf-017"></a>BWF-017 | User documentation explains how to run existing benchmarks. Development documentation teaches creating and changing benchmarks with small runnable grid and recall examples. Each published benchmark and experiment has standalone instructions in its own directory. | Existing run guides. Cross-family authoring guide pending. | Pilot commands exercised. Author walkthroughs pending. | [Pilot guide][pilot] and [documentation target][authoring] |

The [implementation plan][task] places review of the paired-grid and batched-recall examples before historical migration. Stage-directory rerun behavior is still [open for review][stage-spec].

[pilot]: ../../../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md
[pilot-files]: ../../../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md#files-and-ownership
[pilot-run]: ../../../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md#run-the-four-prompt-example
[pilot-freeze]: ../../../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md#verify-frozen-prompt-and-group-regeneration
[pilot-compare]: ../../../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md#rebuild-or-extend-the-cross-model-comparison
[pilot-skips]: ../../../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md#skip-individual-prompts
[pilot-groups]: ../../../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md#groups-and-coverage
[stage-test]: ../../../../tests/test_workflow.py
[plan-test]: ../../../../tests/test_workflow_plan.py
[run-test]: ../../../../tests/test_workflow_execute.py
[increment-test]: ../../../../tests/test_incremental_measurements.py
[comparison-test]: ../../../../tests/test_comparison_reports.py
[skip-test]: ../../../../tests/test_manual_instance_skips.py
[model-test]: ../../../../tests/test_model_reports.py
[stage-spec]: technical-spec.md#configuration-and-stage-boundaries
[report-spec]: product-spec.md#configurable-reports
[publication]: product-spec.md#publication-migration-and-reproduction
[migration]: technical-spec.md#migration-publication-and-verification
[history]: product-spec.md#historical-studies
[authoring]: product-spec.md#reader-and-contributor-documentation
[task]: ../../../../tasks/20261126-llm-recall-and-reasoning-benchmarks/240-standardize-reasoning-reports-and-charts.md
[generation-test]: ../../../../tests/test_workflow_generation.py
[paired-grid]: ../../../../benchmarks/arithmetic/experiments/paired-grid/README.md
