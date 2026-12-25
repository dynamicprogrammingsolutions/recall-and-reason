# Benchmark workflow requirements

The [product specification](product-spec.md) defines the public contracts. The [technical specification](technical-spec.md) defines their implementation. Requirements for a reusable facility apply to the workflows that adopt it. The final section tracks the separately approved study publications. Partial verification identifies evidence for a narrower case than the full outcome.

## Workflow and handler contracts

| ID | Required outcome or constraint | Implementation | Verification | Documentation | Evidence |
| --- | --- | --- | --- | --- | --- |
| <a id="bwf-002"></a>BWF-002 | Authors can select shared or custom stages with handler-owned options. Every experiment supplies `generation.json`. Generation and evaluation stages run in order. With zero generation stages, evaluation receives the input configuration unchanged. | Implemented | Automated | Documented | [Generation stages][generation-test], [ordered evaluation and zero-stage pass-through][evaluation-test], [paired-grid instructions][paired-grid]. |
| <a id="bwf-016"></a>BWF-016 | Evaluators control when and how inputs become requests. They can select different presentations of the same structured input, batch items, or run ordered calls in one trial without a compulsory prompt or score format. | Implemented | Verified | Documented | [Paired rendering][evaluation-test], [model-backed execution][paired-grid], [two-call trial][local-pair] and [ordered batch replay][recall-test]. |
| <a id="bwf-019"></a>BWF-019 | Configuration determines conventional stage and report directories. Handlers can write per-evaluation or shared artifacts, read other stages and define their own layouts without per-file declarations. | Implemented | Automated | Documented | [Generation directories][generation-test], [shared or separate outputs][evaluation-test] and [named report paths and previews][named-report-test]. [Example configuration][paired-grid]. |
| <a id="bwf-021"></a>BWF-021 | A stage or comparison can declare zero or more independent named reports. Analysis can be reported before a model call. Omitting reports leaves subsequent stages usable. A cross-evaluation report belongs to its comparison. | Implemented | Automated | Documented | [Analysis report][generation-test], [execution with reports skipped][evaluation-test], [independent named reports][named-report-test] and [offline rebuild instructions][paired-reports]. |
| <a id="bwf-023"></a>BWF-023 | A contributor can run a configured experiment outside Git. | Implemented | Automated | Documented | [Outside-Git inspection][plan-test], [preparation][generation-test] and [ordered evaluation][evaluation-test]. [Grid][paired-grid] and [recall][recall-example] examples. |
| <a id="bwf-024"></a>BWF-024 | A caller can supply invocation-specific JSON parameters to evaluation handlers without editing a plan. The handler owns their names, meaning, validation and effect on reuse. Generic dispatch requires no model, effort, authentication or provider fields. | Implemented | Automated | Documented | [Typed CLI inputs and custom stages][evaluation-test], [parameter guide](../../../benchmark-workflow.md#pass-evaluation-parameters). |
| <a id="bwf-025"></a>BWF-025 | Each plan entry explicitly references a definition. Authors can add an independently identified evaluation by overriding shared settings in that entry alone. Selection, execution, merge and reporting use the same resolved configuration. Standalone references, earlier evidence and pinned selections remain valid. | Implemented | Automated | Documented | [Shared and standalone definitions](../../../../tests/test_shared_evaluations.py), [plan-only extension][combined-test] and [author guide](../../creating-benchmarks.md#share-an-evaluation-definition). |
| <a id="bwf-026"></a>BWF-026 | Contributors can inspect the same resolved selection as default JSON or readable text without submissions or changes to evidence. Structural inspection works without a custom handler. A benchmark inspector controls its text and options without a mandatory table format. | Implemented | Automated | Documented | [Structural, custom and legacy inspections](../../../../tests/test_shared_evaluations.py), [run guide](../../../benchmark-workflow.md#rebuild-a-result-offline) and [inspector contract](../../creating-benchmarks.md#provide-a-text-inspection). |

## Model execution and scored evidence

| ID | Required outcome or constraint | Implementation | Verification | Documentation | Evidence |
| --- | --- | --- | --- | --- | --- |
| <a id="bwf-003"></a>BWF-003 | An evaluator offering recovery can resume the same interrupted invocation at its own trial boundary while retaining the actual attempts. | Implemented | Automated | Documented | [Frozen-prompt recovery][run-test], [interrupted submission/export and ordered-pair recovery][measure-test] and [local example][local-pair]. |
| <a id="bwf-004"></a>BWF-004 | The scored executor appends attempts and provenance to a shared or per-evaluation destination. Run and result paths are independently configurable. Concurrent remaining-work requests avoid duplicate submissions and exports recover from interruption. Discarding the exported run workspace preserves inspection, further execution and offline reports. | Implemented | Automated | Documented | [Execution and recovery checks][run-test] and [durable evidence][pilot-files]. |
| <a id="bwf-007"></a>BWF-007 | Each model-backed evaluation has independent configuration and evidence and can produce a standalone report. Adding a condition preserves prior measurements, resolved revisions and published run selections across comparisons. | Implemented | Automated | Documented | [Plan extension][increment-test], [comparison selection][comparison-test] and [example][pilot-compare]. |
| <a id="bwf-008"></a>BWF-008 | A Crystal Lattice evaluation identifies its title, credential-free configuration, agent, overrides and execution settings, including the requested model and effort where applicable. Runs retain the resolved condition and available evidence of actual routing. | Implemented | Verified | Documented | [Recorded conditions][luna-conditions], [observed attempts][luna-attempts], [paired-grid route and score][js-score] and [configuration][pilot-files]. |
| <a id="bwf-013"></a>BWF-013 | The scored workflow supports selected and remaining evaluations, full-plan reporting, and incremental coverage when instances or repeats increase. Completed measurements count toward the target. Independent runs and explicit replacements remain distinguishable. | Implemented | Automated | Documented | [Combined and API plan checks][combined-test], [remaining coverage][run-test], [increments and replacements][increment-test] and [full-plan reports][comparison-test]. |
| <a id="bwf-015"></a>BWF-015 | Compatible scored executions combine without losing the originals. Identical reimports count once. Complementary coverage combines and independent overlaps require explicit aggregation. | Implemented | Automated | Documented | [Plan merge, execution reuse and conflict tests][merge-test], [plan commands][merge-guide], [comparison selection][comparison-test] and [historical snapshot replay][parity]. |
| <a id="bwf-022"></a>BWF-022 | For request accounting, each measured item or trial is traceable to its actual requests and order. A scored batch retains individual outcomes. Usage and cost count once per actual request, including in overlapping views. | Implemented | Verified | Documented | [Full effort-study checks][effort-test], [single-prompt accounting][measure-test], [observed routing and usage][table-obs], [interrupted pair][local-pair], [six archived requests and 60 item outcomes][recall-comparison], [batch checks][recall-test] and [overlapping group coverage][model-test]. |

## Scored reporting facilities

| ID | Required outcome or constraint | Implementation | Verification | Documentation | Evidence |
| --- | --- | --- | --- | --- | --- |
| <a id="bwf-006"></a>BWF-006 | A published statistic or chart identifies the selected evidence, metric definition, units, denominator, coverage and treatment of outcomes. Historical and invalidated results retain their publication status. | In progress | Partial | Partial | [Pilot summary][measured-report] and [presentation coverage][paired-summary]. Historical review pending. |
| <a id="bwf-009"></a>BWF-009 | The scored report profiles independently configure per-model and summary fields, charts, grouping roles, titles, static commentary and computed statistics or commentary. A copied profile rebuilds into another directory without provider calls or score changes. | Implemented | Automated | Documented | [Copied profile][model-test], [summary override][comparison-test] and [pilot guide][pilot]. |
| <a id="bwf-010"></a>BWF-010 | Frozen cohort reports support named, ordered, overlapping groups including skipped instances. A point can contribute to multiple views, counts once overall and retains its evidence when filtered out. Backfill preserves membership until an explicit revision. | Implemented | Automated | Documented | [Backfill and overlap][plan-test], [filtering][increment-test] and [group examples][pilot-groups]. |
| <a id="bwf-011"></a>BWF-011 | The scored workflow can store evaluator-defined assumed pass, assumed fail or unclassified skips. Scored evidence takes precedence. Comparisons distinguish measured, assumed, unknown and unresolved points and support measured and combined views. Only actual attempts contribute tokens or cost. | Implemented | Automated | Documented | [Both classifications, unclassified skips and denominators][skip-test] and [example][pilot-skips]. |

## Reproduction, documentation and publication

| ID | Required outcome or constraint | Implementation | Verification | Documentation | Evidence |
| --- | --- | --- | --- | --- | --- |
| <a id="bwf-001"></a>BWF-001 | Published experiments retain their generation and evaluation definitions, applicable runtime configuration, and recoverable versioned inputs, whether prompts, structured instances or trial parameters. | In progress | Partial | Partial | [Frozen cohort][pilot-freeze], [structured grid][paired-grid] and [parameter-only trial][local-pair]. Final clean-checkout reproduction pending. |
| <a id="bwf-005"></a>BWF-005 | Offline historical import and metric backfill preserve recorded outcomes, verify available sample and request identities, and disclose the analysis revision and covered, unmatched, and excluded records. | In progress | Partial | Partial | [Cutoff replay and coverage][cutoff-evidence], [execution provenance][cutoff-map] and [offline checks][cutoff-test]. Further studies pending. |
| <a id="bwf-012"></a>BWF-012 | Historical migration preserves original mixed runs and reports in an ignored archive, raw evidence in ignored final execution storage, and a reconciled mapping to per-evaluation results and provenance. Retiring a duplicate working copy preserves this evidence. | In progress | Partial | Partial | [Extended mapping][extended-map], [cutoff mapping][cutoff-map], [archive procedure][cutoff-procedure] and [portable checks][cutoff-test]. Remaining studies and retirement review pending. |
| <a id="bwf-017"></a>BWF-017 | User documentation explains how to run existing benchmarks. Development documentation teaches creating and changing benchmarks with small runnable grid and recall examples. Each published benchmark and experiment has standalone instructions in its own directory. | Implemented | Verified | Documented | [Run a plan][run-guide], [create or change a benchmark][authoring], [walkthrough test][authoring-test], [grid][paired-grid], [recall][recall-example], [ordered pair][local-pair] and [pilot][pilot]. |
| <a id="bwf-018"></a>BWF-018 | Publications of the selected historical grid and recall studies preserve the substance of the original reports and their limitations, identify later analyses or corrections, and explain each study's role in benchmark development. | In progress | Partial | Partial | [Mixed recall][mixed], [strict recall][strict], [balanced plans][combined] and [source-to-draft checks][parity]. Further studies and publication pending. |
| <a id="bwf-020"></a>BWF-020 | The finalized study publishes the credential-free setup, instructions, per-model results, and cross-model summary. From a clean checkout a reader can rebuild those reports offline and rerun the procedure with new observations. Raw responses, provider messages, request journals, and sessions remain private. | In progress | Partial | Partial | [Model report rebuild][model-test] and [pilot summary][measured-report]. Final clean-checkout reproduction pending. |

<a id="bwf-014"></a>Earlier references to **BWF-014** resolve to [additional coverage](#bwf-013) and [preservation of earlier model results and selections](#bwf-007).

[Task 240][task] records the approved sequence and remaining design decisions. The [pilot instructions][pilot] describe the existing frozen-prompt workflow.

[pilot]: ../../../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md
[pilot-files]: ../../../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md#files-and-ownership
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
[task]: ../../../../tasks/20261126-llm-recall-and-reasoning-benchmarks/240-standardize-reasoning-reports-and-charts.md
[generation-test]: ../../../../tests/test_workflow_generation.py
[paired-grid]: ../../../../benchmarks/arithmetic/experiments/paired-grid/README.md
[cutoff-evidence]: ../../../../benchmarks/arithmetic/shuffled-cutoff/experiment.md#inputs-and-coverage
[luna-conditions]: ../../../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/evaluations/gpt-6-luna-medium/results/conditions.json
[luna-attempts]: ../../../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/evaluations/gpt-6-luna-medium/results/scores.json
[measured-report]: ../../../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/comparisons/luna-terra/report/report.md
[evaluation-test]: ../../../../tests/test_workflow_evaluation.py
[measure-test]: ../../../../tests/test_workflow_measurements.py
[local-pair]: ../../../../examples/ordered-pair/README.md
[table-obs]: ../../../../benchmarks/arithmetic/experiments/paired-grid/evaluations/table-medium/results/execute/observations.json
[js-score]: ../../../../benchmarks/arithmetic/experiments/paired-grid/evaluations/javascript-medium/results/score/scores.json
[named-report-test]: ../../../../tests/test_named_reports.py
[paired-reports]: ../../../../benchmarks/arithmetic/experiments/paired-grid/README.md#rebuild-the-saved-reports-offline
[paired-summary]: ../../../../benchmarks/arithmetic/experiments/paired-grid/comparisons/table-and-javascript/reports/summary/report.md
[recall-test]: ../../../../tests/test_batched_recall.py
[recall-comparison]: ../../../../benchmarks/recall/experiments/batched-recall/comparisons/luna-terra/reports/summary/report.md
[recall-example]: ../../../../benchmarks/recall/experiments/batched-recall/README.md
[run-guide]: ../../../benchmark-workflow.md
[authoring]: ../../creating-benchmarks.md
[authoring-test]: ../../../../tests/test_benchmark_guide.py
[parity]: ../../../../tasks/20261126-llm-recall-and-reasoning-benchmarks/240-standardize-reasoning-reports-and-charts.md#checkpoint-3f-compatibility-review
[merge-test]: ../../../../tests/test_workflow_merge.py
[merge-guide]: ../../../benchmark-workflow.md#merge-independent-results-offline
[cutoff-map]: ../../../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/executions/historical.json
[cutoff-test]: ../../../../tests/test_historical_cutoff.py
[cutoff-procedure]: ../../benchmark-handlers.md#historical-cutoff-migration
[combined-test]: ../../../../tests/test_combined_cutoff.py
[effort-test]: ../../../../tests/test_effort_studies.py
[combined]: ../../../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/README.md
[extended-map]: ../../../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/executions/extended.json
[mixed]: ../../../../benchmarks/recall/experiments/mixed-efforts/README.md
[strict]: ../../../../benchmarks/recall/experiments/paper-depth-strict/README.md
