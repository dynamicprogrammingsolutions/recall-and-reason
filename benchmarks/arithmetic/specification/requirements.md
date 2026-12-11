# Arithmetic Grid Benchmark requirements

This record tracks the scientific and technical outcomes for the arithmetic
benchmark. The specification distinguishes evidence for existing components
from the evidence needed for the reorganized publication workflow.

| ID | Required outcome | Implementation | Verification | Documentation | Primary evidence |
| --- | --- | --- | --- | --- | --- |
| AGB-001 | A frozen grid resolves to the same answer key across its selected mathematical, table, or JavaScript presentations. Each example retains its parameters, seed, and presentation identity. | Existing renderers implemented; independent plan-level family/presentation selection pending | Component tests; paired table/JavaScript example through reports pending | Format semantics documented; example guide pending | `tests/test_gridbench.py`, `tests/test_loop_render_suite.py`, `tests/test_grid_rectangle.py`, Task 240 phase 3 |
| AGB-002 | The analyzer distinguishes listed, traced, and effective arithmetic. It reports masking and the declared dependency, state, and action measures with reproducible scopes. | Implemented for the existing trace | Component tests | Documented | `tests/test_loop_trace.py`, `tests/test_loop_grid.py`, and `tests/test_grid_rectangle.py` |
| AGB-003 | Arithmetic default report profiles provide the compact setting/model table, band summaries, agreed charts and units/denominators; configurable profiles select visible fields and charts while full evidence remains available. Reports distinguish measured, inferred, and missing outcomes and their populations. | Standalone and summary profiles with manual assumed-outcome presentation implemented | Compact/band tables, alternate profile, and six chart views verified; user review pending | Target specified; pilot documented | Task 180 and focused-direction tables, figures, and source rows |
| AGB-004 | A published historical cutoff report preserves original scores, labels the listed and effective work views, and records its replay and backfill coverage. | Draft rebuilt | Reconciled 230 observations and 52 model-band rows | Pilot documented | Task 180 replay coverage and local review export |
| AGB-005 | Frozen arithmetic groupings identify bands, directions, presentations, and control/treatment cohorts, support overlapping memberships without another request, and preserve classifications across metric backfills. | Frozen group inspection and standalone grouped tables/charts implemented; summary grouping implemented; user review pending | Historical/effective bands reproduced for the pilot | Pilot documented | Structure-pilot grouping and coverage |
| AGB-006 | The cleaned historical comparison includes the selected Luna, Terra, Sol and final seven-model cohorts, including corrected xhigh and post-direction follow-ups in their proper experiments. It preserves presentation, run condition, measured/inferred coverage, and original-score reconciliation. | Historical draft reports available | Final per-model/comparison migration pending | Specified | Task 240: report coverage and historical comparisons |

The [product specification](product-spec.md) defines the benchmark and its
reports. The [technical specification](technical-spec.md) gives the formulas
and stage ownership. The
[shared workflow requirements](../../../docs/development/specifications/benchmark-workflow/requirements.md)
cover local execution and publishing. [Task 240](../../../tasks/20261126-llm-recall-and-reasoning-benchmarks/240-standardize-reasoning-reports-and-charts.md)
tracks the reviewed pilot and updates to these records.
