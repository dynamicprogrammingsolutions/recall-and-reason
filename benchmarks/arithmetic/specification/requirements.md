# Arithmetic grid benchmark requirements

These outcomes apply to the arithmetic family, its reporting defaults and the selected historical publications. The [shared workflow requirements][workflow] distinguish general dispatch from reusable scoring and reporting contracts. The [product specification](product-spec.md) defines grid behavior. The [technical specification](technical-spec.md) defines how it is calculated.

## Puzzle and workload

| ID | Required outcome or constraint | Implementation | Verification | Documentation | Evidence |
| --- | --- | --- | --- | --- | --- |
| <a id="agb-001"></a>AGB-001 | An author can evaluate different presentations of the same structured grid. Its seed, parameters, puzzle identity, and ordered answer key are shared across the selected mathematical, positional-table, and JavaScript forms. Each result identifies its own presentation and exact request. | Implemented | Verified | Documented | [Prepared key][grid-generation], [exact prompt and answer checks][grid-evaluation] [live scores by presentation][paired-scores] and [paired comparison][paired-summary]. |
| <a id="agb-002"></a>AGB-002 | A reader can distinguish listed, traced, and effective calculations, quantify masking, and reproduce the grid's dependency, state, and action measures for the stated presentation and trace strategy. | Implemented | Automated | Documented | [Worked trace and masking][trace-test] and [metric definitions][metrics]. |
| <a id="agb-005"></a>AGB-005 | Arithmetic comparisons identify the workload bands, experimental directions, presentations, and control or treatment cohorts to which an instance belongs. Historical listed-work bands remain distinguishable from effective-work bands when metrics are backfilled. Overlap and reuse follow [BWF-010][membership]. | In progress | Partial | Partial | [Frozen groups][groups], [backfill][group-test] and [grouping contract][grouping]. Final historical views pending. |

## Arithmetic reporting defaults

| ID | Required outcome or constraint | Implementation | Verification | Documentation | Evidence |
| --- | --- | --- | --- | --- | --- |
| <a id="agb-003"></a>AGB-003 | The default model and comparison tables identify the setting and workload and report point and attempt outcomes, correct/all reasoning usage, and estimated costs with their denominators. Compact and band views use the [specified measures and fields][tables]. A reduced profile leaves full evidence accessible. | In progress | Partial | Partial | [Compact tables and profile filters][table-test] and [comparison tables][grid-coverage]. Final historical review pending. |
| <a id="agb-007"></a>AGB-007 | The default reports provide the [primary charts][primary] and applicable [secondary diagnostics][secondary] with their specified directions, controls, presentation splits, outcome distinctions, and analysis populations. A reader can interpret both axes, their product, and the units and denominator of each normalization. Successful-work efficiency uses measured correct attempts. | In progress | Partial | Partial | [Pilot chart metadata][grid-chart-series]. Full direction panels and historical diagnostics pending. [Empty-panel regression][empty-panel]. |

## Selected historical publications

| ID | Required outcome or constraint | Implementation | Verification | Documentation | Evidence |
| --- | --- | --- | --- | --- | --- |
| <a id="agb-004"></a>AGB-004 | The focused comparison has a published shuffled cutoff control traceable to the original study. It preserves the original scores, distinguishes listed-work and effective-work views, and discloses replay and backfill coverage. | In progress | Partial | Partial | [Cutoff replay][grid-cutoff-evidence] reconciled 230 observations and 52 model-band rows. Final publication pending. |
| <a id="agb-006"></a>AGB-006 | Final reports cover the selected Luna, Terra, Sol and seven-model cohorts, including corrected xhigh and post-direction follow-ups in their owning experiments. Readers can identify the original presentation, run condition, reconciled scores, and measured or assumed coverage. Invalidated or superseded evidence stays identifiable in the archive and excluded from current comparisons. | In progress | Unverified | Pending | [Approved cohorts][scope]. Final comparison reconciliation pending. |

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
[groups]: ../shuffled-javascript/experiments/structure-pilot/groups.json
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
