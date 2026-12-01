# Arithmetic Grid Benchmark requirements

This record tracks the scientific and technical outcomes for the arithmetic
benchmark. The specification distinguishes evidence for existing components
from the evidence needed for the reorganized publication workflow.

| ID | Required outcome | Implementation | Verification | Documentation | Primary evidence |
| --- | --- | --- | --- | --- | --- |
| AGB-001 | A frozen grid resolves to the same answer key across its selected mathematical, table, or JavaScript presentations. Each example retains its parameters, seed, and presentation identity. | Implemented for existing formats | Component tests | Documented | `tests/test_gridbench.py`, `tests/test_loop_render_suite.py`, and `tests/test_grid_rectangle.py` |
| AGB-002 | The analyzer distinguishes listed, traced, and effective arithmetic. It reports masking and the declared dependency, state, and action measures with reproducible scopes. | Implemented for the existing trace | Component tests | Documented | `tests/test_loop_trace.py`, `tests/test_loop_grid.py`, and `tests/test_grid_rectangle.py` |
| AGB-003 | Arithmetic reports provide the compact setting/model table, applicable band summaries, full scored and metric data, agreed charts, and their units and denominators. They distinguish recorded observations and usage from inference or missing data. | Pilot reports generated | Pending user report review | Pilot documented | Task 180 and focused-direction tables, figures, and source rows |
| AGB-004 | A published historical cutoff report preserves original scores, labels the listed and effective work views, and records its replay and backfill coverage. | Draft rebuilt | Reconciled 230 observations and 52 model-band rows | Pilot documented | Task 180 replay coverage and local review export |

The [product specification](product-spec.md) defines the benchmark and its
reports. The [technical specification](technical-spec.md) gives the formulas
and stage ownership. The
[shared workflow requirements](../../../docs/development/specifications/benchmark-workflow/requirements.md)
cover local execution and publishing. [Task 240](../../../tasks/20261126-llm-recall-and-reasoning-benchmarks/240-standardize-reasoning-reports-and-charts.md)
tracks the reviewed pilot and updates to these records.
