# Arithmetic grid benchmark requirements

These outcomes cover arithmetic puzzle identity, work measurement, and the published comparisons. The [shared workflow requirements][workflow] cover execution, report configuration, and evidence storage across benchmarks.

## Puzzle and workload

| ID | Required outcome or constraint | Implementation | Verification | Documentation |
| --- | --- | --- | --- | --- |
| <a id="agb-001"></a>AGB-001 | An author can evaluate different presentations of the same structured grid. Its seed, parameters, puzzle identity, and ordered answer key are shared across the selected mathematical, positional-table, and JavaScript forms. Each result identifies its own presentation and exact request. | Shared structured program and key prepared. Rendering it through two configured evaluations pending. | [Address rewriting and matched renderings][render-test] checked at component level. End-to-end paired evaluation pending. | [Grid presentations][presentations] |
| <a id="agb-002"></a>AGB-002 | A reader can distinguish listed, traced, and effective calculations, quantify masking, and reproduce the grid's dependency, state, and action measures for the stated presentation and trace strategy. | Existing trace implemented | [Worked trace and masking checks][trace-test] | [Worked example][metrics] and [action-count conventions][actions] |
| <a id="agb-005"></a>AGB-005 | Arithmetic comparisons identify the workload bands, experimental directions, presentations, and control or treatment cohorts to which an instance belongs. Historical listed-work bands remain distinguishable from effective-work bands when metrics are backfilled. Overlap and reuse follow [BWF-010][membership]. | Frozen groups and grouped pilot views | [Pilot memberships][groups] and [backfill checks][group-test]. Final historical views pending. | [Arithmetic grouping rules][grouping] |

## Reports and historical studies

| ID | Required outcome or constraint | Implementation | Verification | Documentation |
| --- | --- | --- | --- | --- |
| <a id="agb-003"></a>AGB-003 | The default model and comparison tables identify the setting and workload and report point and attempt outcomes, correct/all reasoning usage, and estimated costs with their denominators. Compact and band views use the [specified measures and fields][tables]. A reduced profile leaves full evidence accessible. | Pilot tables and configurable profiles | [Compact tables and alternate profile][table-test] exercised. Final historical tables pending review. | [Table definitions][tables] |
| <a id="agb-007"></a>AGB-007 | The default reports provide the [primary charts][primary] and applicable [secondary diagnostics][secondary] with their specified directions, controls, presentation splits, outcome distinctions, and analysis populations. A reader can interpret both axes, their product, and the units and denominator of each normalization. Successful-work efficiency uses measured correct attempts. | Pilot chart views and historical drafts | Pilot chart output exercised. Full direction/control panels and historical diagnostics pending review. | [Chart definitions][primary] |
| <a id="agb-004"></a>AGB-004 | The focused comparison has a published shuffled cutoff control traceable to the original study. It preserves the original scores, distinguishes listed-work and effective-work views, and discloses replay and backfill coverage. | Cutoff draft rebuilt | 230 observations and 52 model-band rows reconciled. Final publication pending. | [Cutoff study and sample results][cutoff] |
| <a id="agb-006"></a>AGB-006 | Final reports cover the selected Luna, Terra, Sol and seven-model cohorts, including corrected xhigh and post-direction follow-ups in their owning experiments. Readers can identify the original presentation, run condition, reconciled scores, and measured or inferred coverage. Invalidated or superseded evidence stays identifiable in the archive and excluded from current comparisons. | Historical drafts | Final per-model and cross-model reconciliation pending | [Selected historical scope][scope] |

The [pilot guide][pilot] contains the working example. [Task 240][task] records migration and publication progress.

[workflow]: ../../../docs/development/specifications/benchmark-workflow/requirements.md
[membership]: ../../../docs/development/specifications/benchmark-workflow/requirements.md#bwf-010
[presentations]: product-spec.md#presentations
[metrics]: product-spec.md#metrics-and-interpretation
[actions]: technical-spec.md#normative-action-work-and-cache-conventions
[grouping]: product-spec.md#frozen-groupings-and-comparison-outcomes
[tables]: product-spec.md#statistics-and-report-tables
[primary]: product-spec.md#primary-charts
[secondary]: product-spec.md#secondary-and-historical-charts
[render-test]: ../../../tests/test_loop_render_suite.py
[trace-test]: ../../../tests/test_loop_trace.py
[group-test]: ../../../tests/test_workflow_plan.py
[table-test]: ../../../tests/test_model_reports.py
[groups]: ../shuffled-javascript/experiments/structure-pilot/groups.json
[pilot]: ../shuffled-javascript/experiments/structure-pilot/README.md
[cutoff]: ../shuffled-cutoff/experiment.md
[scope]: ../../../tasks/20261126-llm-recall-and-reasoning-benchmarks/240-standardize-reasoning-reports-and-charts.md#scope-and-open-design-questions
[task]: ../../../tasks/20261126-llm-recall-and-reasoning-benchmarks/240-standardize-reasoning-reports-and-charts.md
