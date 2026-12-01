# Benchmark workflow requirements

This review draft records the outcomes authorized in Task 240. The pilot will
supply evidence for the workflow as a whole. Existing family tools and a local
archive replay provide inputs for that work.

| ID | Required outcome | Implementation | Verification | Documentation | Primary evidence |
| --- | --- | --- | --- | --- | --- |
| BWF-001 | A contributor can regenerate or recover the committed frozen inputs, verify the sample and presentation identities, and locate the generation, run, and runtime configs used to evaluate them. | Pilot implemented | 162 pilot renderings matched | Pilot documented | Six-direction workflow, archived ID map, runtime config hash |
| BWF-002 | The same commands support shared and benchmark-owned implementations for each stage. Each implementation owns validation of its options. | Pilot implemented | Mixed stages replayed | Pilot documented | Both arithmetic workflows and `tests/test_workflow.py` |
| BWF-003 | A contributor can run an experiment outside Git, resume the same invocation from its journal, and record the requested settings and available observed runtime metadata. | Pilot implemented | Outside-Git adapter test passed with a simulated runtime | Pilot documented | `tests/test_workflow.py`. The local Crystal Lattice echo returned interrupted. |
| BWF-004 | A contributor can publish a scored export, provenance, and a canonical linked report from an existing run, with local storage for raw requests, messages, sessions, and credentials. | Pilot implemented | Local review export and artifact-only rebuild | Pilot documented | Task 240 review bundles. Canonical publication and clean-checkout verification pending. |
| BWF-005 | A historical import and offline metric backfill preserve recorded outcomes, verify available sample evidence, and report covered, unmatched, and excluded rows. | Pilot implemented | Archived cohorts reconciled | Pilot documented | Task 180 original counts and replay coverage, corrected wave manifest comparison |
| BWF-006 | Reports present the selected statistics and charts with their inputs, metric definitions, coverage, and measured or inferred status. Historical and invalidated evidence retains the applicable publication status. | Draft reports generated | Pending user report review | Pilot documented | Task 180 and six-direction report drafts |

The [product specification](product-spec.md) defines the workflow for users.
The [technical specification](technical-spec.md) records the proposed
contracts. [Task 240](../../../../tasks/20261126-llm-recall-and-reasoning-benchmarks/240-standardize-reasoning-reports-and-charts.md)
tracks sequencing and report review. New requirements and material changes
are recorded here after user confirmation.
