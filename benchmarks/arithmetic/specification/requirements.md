# Arithmetic grid benchmark requirements

These outcomes apply to the arithmetic family, its reporting defaults and the selected historical publications. The [shared workflow requirements][workflow] distinguish general dispatch from reusable scoring and reporting contracts. The [product specification](product-spec.md) defines grid behavior. The [technical specification](technical-spec.md) defines how it is calculated.

## Puzzle and workload

| ID | Required outcome or constraint | Implementation | Verification | Documentation | Evidence |
| --- | --- | --- | --- | --- | --- |
| <a id="agb-001"></a>AGB-001 | An author can evaluate different presentations of the same structured grid. Its seed, parameters, puzzle identity, and ordered answer key are shared across the selected mathematical, positional-table, and JavaScript forms. Each result identifies its own presentation and exact request. | Implemented | Verified | Documented | [Prepared key][grid-generation], [exact prompt and answer checks][grid-evaluation] [live scores by presentation][paired-scores] and [paired comparison][paired-summary]. |
| <a id="agb-002"></a>AGB-002 | A reader can distinguish listed, traced, and effective calculations, quantify masking, and reproduce the grid's dependency, state, and action measures for the stated presentation and trace strategy. | Implemented | Automated | Documented | [Worked trace and masking][trace-test] and [metric definitions][metrics]. |
| <a id="agb-005"></a>AGB-005 | Arithmetic comparisons identify the workload bands, experimental directions, presentations, and control or treatment cohorts to which an instance belongs. Historical listed-work bands remain distinguishable from effective-work bands when metrics are backfilled. Overlap and reuse follow [BWF-010][membership]. | In progress | Partial | Partial | [Frozen groups][groups], [backfill][group-test] and [grouping contract][grouping]. [Ten-band membership, scheduling and reporting tests](../../../tests/test_ten_band_panel.py) and [standalone instructions](../shuffled-javascript/experiments/historical-cutoff/README.md#run-the-ten-band-extension). Final historical views pending. |



## Execution and measurement reuse

| ID | Required outcome or constraint | Implementation | Verification | Documentation | Evidence |
| --- | --- | --- | --- | --- | --- |
| <a id="agb-008"></a>AGB-008 | Contributors can edit or select a Crystal Lattice configuration and choose its agent independently while retaining evaluation overrides. By default an equivalent scored grid repeat satisfies coverage across endpoints, login methods and service tiers. Changing system instructions or user-message wording around an unchanged canonical puzzle preserves eligible observations and records the exact request. A deliberate independent rerun preserves both observations. | Implemented | Automated | Documented | [Grid agent and reuse checks](../../../tests/test_grid_agents.py), [medium plan checks][combined-test], [agent selection](../shuffled-javascript/experiments/historical-cutoff/README.md#change-agents-or-collect-an-independent-sample). |
| <a id="agb-009"></a>AGB-009 | Grid reports identify execution differences in the selected evidence, including mixed routes and missing observations of routing or effort. Reuse preserves original conditions and pinned historical results. | Implemented | Automated | Documented | [Grid agent and reuse checks](../../../tests/test_grid_agents.py), [medium plan checks][combined-test], [agent selection](../shuffled-javascript/experiments/historical-cutoff/README.md#change-agents-or-collect-an-independent-sample). |
| <a id="agb-010"></a>AGB-010 | A contributor can declare a supported model and effort once and run the combined panel's remaining GPT and GLM evaluations in one invocation. The combined plan preserves the shared GPT Flex default, selects Standard per entry where Flex is unsupported and uses Z.ai for GLM. Each uses its own agent, provider options and scheduling while retaining compatible earlier answers. | Implemented | Verified | Documented | [Combined scheduling and effort checks][combined-test], [SDK loopback verification of the original agents][grid-task-check] and [one-command run][panel-guide]. |
| <a id="agb-011"></a>AGB-011 | Before submission, contributors can see the resolved model, requested effort, agent, available route settings, execution limits and scored and open repeats for each selected evaluation. The grid inspector controls the text columns and distinguishes configured routing from historical observations. | Implemented | Automated | Documented | [Column, selection and coverage checks][combined-test], [route calculation](../../../gridbench/identity.py) and [inspection guide](../shuffled-javascript/experiments/historical-cutoff/README.md#check-completion). |
| <a id="agb-012"></a>AGB-012 | Grid authors can identify the requested model and effort by paths in the effective agent configuration, including agent defaults and plugin-specific overrides, without provider-specific request translation in the grid. Equivalent configurations preserve earlier measurement coverage and provenance. | Implemented | Verified | Documented | [Agent defaults, SDK resolution and merge](../../../tests/test_grid_agents.py), [paired measurements][measure-condition], [request and archive checks][condition-check] and [author guide][condition-guide]. |
| <a id="agb-014"></a>AGB-014 | Grid authors can configure complete system and user message text with per-instance substitutions. Ordinary remaining-work execution applies that configuration while preserving custom skip decisions and earlier valid coverage. | Implemented | Automated | Documented | [Request templates](product-spec.md#request-message-templates), [template, retry and recovery tests](../../../tests/test_answer_format.py), [shared GPT configuration](../shuffled-javascript/experiments/historical-cutoff/evaluations/gpt.json). |

## Arithmetic reporting defaults

| ID | Required outcome or constraint | Implementation | Verification | Documentation | Evidence |
| --- | --- | --- | --- | --- | --- |
| <a id="agb-003"></a>AGB-003 | The default model and comparison tables identify the setting and workload and report point and attempt outcomes, correct/all reasoning usage, and estimated costs with their denominators. Compact and band views use the [specified measures and fields][tables]. A reduced profile leaves full evidence accessible. | In progress | Partial | Partial | [Compact tables and profile filters][table-test] and [comparison tables][grid-coverage]. Final historical review pending. |
| <a id="agb-007"></a>AGB-007 | The default reports provide the [primary charts][primary] and applicable [secondary diagnostics][secondary] with their specified directions, controls, presentation splits, outcome distinctions, and analysis populations. A reader can interpret both axes, their product, and the units and denominator of each normalization. Successful-work efficiency uses measured correct attempts. | In progress | Partial | Partial | [Pilot chart metadata][grid-chart-series]. Full direction panels and historical diagnostics pending. [Empty-panel regression][empty-panel]. |
| <a id="agb-013"></a>AGB-013 | Invalid answer formats and arity do not count as correct or incorrect. Results identify invalid-format attempts and valid coverage while retaining request usage. | Implemented | Automated | Documented | [Answer grammar](product-spec.md#answer-grammar-and-scoring), [format and request tests](../../../tests/test_answer_format.py), [wording pilot](../shuffled-javascript/experiments/answer-format-pilot/README.md). |

## Selected historical publications

| ID | Required outcome or constraint | Implementation | Verification | Documentation | Evidence |
| --- | --- | --- | --- | --- | --- |
| <a id="agb-004"></a>AGB-004 | The focused comparison has a published shuffled cutoff control traceable to the original study. It preserves the original scores, distinguishes listed-work and effective-work views, and discloses replay and backfill coverage. | In progress | Partial | Partial | [Migrated report][cutoff-report], [standalone reproduction][cutoff-guide] and [offline checks][cutoff-test] preserve the original 52 model-band rows. Human review and publication pending. |
| <a id="agb-006"></a>AGB-006 | Final reports cover the selected Luna, Terra, Sol and seven-model cohorts, including corrected xhigh and post-direction follow-ups in their owning experiments. Readers can identify the original presentation, run condition, reconciled scores, and measured or assumed coverage. Invalidated or superseded evidence stays identifiable in the archive and excluded from current comparisons. | In progress | Partial | Partial | [Combined plans][combined-test], [fixed history][history], [shared coverage][shared] and [medium selection][api]. Scaling follow-ups and publication pending. |

The [pilot guide][grid-pilot] records the existing experiment. [Task 240][grid-task] tracks the remaining historical work.

[workflow]: ../../../docs/development/specifications/benchmark-workflow/requirements.md
[membership]: ../../../docs/development/specifications/benchmark-workflow/requirements.md#bwf-010
[metrics]: product-spec.md#metrics-and-interpretation
[grouping]: product-spec.md#frozen-groupings-and-comparison-outcomes
[tables]: product-spec.md#statistics-and-report-tables
[primary]: product-spec.md#primary-charts
[secondary]: product-spec.md#secondary-and-historical-charts
[grid-evaluation]: ../../../tests/test_workflow_evaluation.py
[trace-test]: ../../../tests/test_loop_trace.py
[group-test]: ../../../tests/test_workflow_plan.py
[table-test]: ../../../tests/test_model_reports.py
[groups]: ../shuffled-javascript/experiments/structure-pilot/generation/freeze/groups.json
[scope]: ../../../tasks/20261126-llm-recall-and-reasoning-benchmarks/240-standardize-reasoning-reports-and-charts.md#scope-and-open-design-questions
[grid-generation]: ../../../tests/test_workflow_generation.py
[grid-cutoff-evidence]: ../shuffled-cutoff/experiment.md#inputs-and-coverage
[grid-chart-series]: ../shuffled-javascript/experiments/structure-pilot/comparisons/luna-terra/report/chart-metadata.json
[grid-coverage]: ../shuffled-javascript/experiments/structure-pilot/comparisons/luna-terra/report/report.md
[grid-pilot]: ../shuffled-javascript/experiments/structure-pilot/README.md
[grid-task]: ../../../tasks/20261126-llm-recall-and-reasoning-benchmarks/240-standardize-reasoning-reports-and-charts.md
[paired-scores]: ../experiments/paired-grid/README.md#read-the-saved-demonstration
[paired-summary]: ../experiments/paired-grid/comparisons/table-and-javascript/reports/summary/report.md
[empty-panel]: ../../../tests/test_model_reports.py
[cutoff-report]: ../shuffled-javascript/experiments/historical-cutoff/comparisons/cutoff/report/report.md
[cutoff-guide]: ../shuffled-javascript/experiments/historical-cutoff/README.md
[cutoff-test]: ../../../tests/test_historical_cutoff.py
[combined-test]: ../../../tests/test_combined_cutoff.py
[history]: ../shuffled-javascript/experiments/historical-cutoff/comparisons/historical/report/report.md
[shared]: ../shuffled-javascript/experiments/historical-cutoff/comparisons/matched/report/prompt-coverage.csv
[api]: ../shuffled-javascript/experiments/historical-cutoff/plans/medium.json
[grid-task-check]: ../../../tasks/20261126-llm-recall-and-reasoning-benchmarks/240-standardize-reasoning-reports-and-charts.md#shared-evaluation-definitions-and-inspection
[panel-guide]: ../shuffled-javascript/experiments/historical-cutoff/README.md#run-the-final-selection-across-all-models
[measure-condition]: ../../../tests/test_workflow_measurements.py
[condition-check]: ../../../tasks/20261126-llm-recall-and-reasoning-benchmarks/240-standardize-reasoning-reports-and-charts.md#grid-condition-resolution-and-comparison-baselines
[condition-guide]: ../../../docs/development/creating-benchmarks.md#map-grid-conditions-to-agent-settings
