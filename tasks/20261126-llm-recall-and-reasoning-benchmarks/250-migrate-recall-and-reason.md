# Migrate Recall & Reason to a standalone repository

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Move the factual-recall and procedural-reasoning benchmarks to
`../recall-and-reason` and publish the standalone open-source repository
as `dynamicprogrammingsolutions/recall-and-reason` on GitHub. The first
delivery is a verified transfer that lets Crystal Lattice retire its local
benchmark copy. Reorganization follows the transfer.

## Requirements checklist

- [x] The standalone repository contains both benchmark workstreams, their
  tests, examples, frozen inputs, documentation, and task history, including
  this migration task. Retained experiment evidence is recoverable from
  the destination repository or its documented archive.
- [x] The new repository installs and runs independently of the original
  workspace. Hosted runs use Crystal Lattice as an external dependency.
- [x] The new repository includes an adapted `AGENTS.md` and maintained
  documentation guidance derived from the current Crystal Lattice guides.
- [x] The verified handoff makes the original benchmark copy safe to
  retire and leaves a pointer to its new home. Preserve the current
  benchmark and results layout through this transfer, with path and setup
  changes needed for standalone operation. Schedule broader organization
  and reporting changes separately.

## Supporting details

- `tools/closed-book-recall/` contains the untracked `recallbench`,
  `reasonbench`, and `gridbench` packages, `pyproject.toml`, `.gitignore`,
  tests, examples, README, and docs. Preserve the `recall-bench`,
  `reason-bench`, and `grid-bench` entry points.
- `tools/closed-book-recall/results/` is Git-ignored. Inventory it separately
  for frozen prompts and answers, scores, usage, reports, charts, audits,
  and helper scripts stored beside results. Preserve measured versus
  inferred outcomes and corrected versus invalidated runs. Give each
  retained file a destination or archive entry.
- Transfer the entire benchmark task directory. Existing tasks retain
  their status and IDs. Task 240 owns the later reporting redesign,
  including the report tree, linking, tables, and chart atlases.
  See `tasks/20261126-llm-recall-and-reasoning-benchmarks/240-standardize-reasoning-reports-and-charts.md`.
- The existing adapter uses `agent_terminal_app.open_runtime`. The
  Crystal Lattice revision used locally was unavailable on public GitHub
  during the inventory. The public candidates inspected at that time
  exposed the SDK and request-options feature, with a different model
  catalog. Historical plans retain their recorded model IDs.

## Execution plan
Status: Approved

Stage the sibling repository from a manifest covering the untracked
benchmark sources, ignored evidence, and task files. Preserve relative
paths within the benchmark and its results. Record the destination,
archive location, or reason for excluding local runtime material such
as caches. Verify frozen inputs and retained evidence against the
manifest before retiring the source copy.

Install the benchmark package from its new root. Keep offline generation,
scoring, and analysis usable without the hosted runtime. For hosted
runs, test `agent-core`, `crystal-lattice-cli`, and the built-in plugins
from the same public Crystal Lattice revision. Record the tested
dependency pin and check plugin resolution, tools disabled, explicit
effort, service tier, and usage capture through the existing adapter.

Publish the reviewed source and reproducibility evidence under the
agreed GitHub name. Keep credentials and private runtime state local.
Review data attribution and redistribution before publishing evidence.
Verify a fresh clone and confirm the archive can be restored before
removing the inventoried source copies and updating surviving references.

### Implementation decisions and open questions

- Select the public Crystal Lattice pin through the clean-install and
  runtime checks. Record any compatibility fix that must land upstream.
- Determine which evidence can ship directly in Git and which needs a
  versioned archive. Keep its paths and checksums available to maintainers.
- Carry forward the license and notices applicable to the migrated code
  and data, with specific attribution for third-party datasets.

### Documentation

- Adapt [the upstream documentation and specification guide](https://github.com/dynamicprogrammingsolutions/crystal-lattice/blob/88d1ce24b200650e868214e63a8e4d483f64e961/docs/development/documentation.md)
  and the applicable parts of [Crystal Lattice documentation conventions](https://github.com/dynamicprogrammingsolutions/crystal-lattice/blob/88d1ce24b200650e868214e63a8e4d483f64e961/docs/development/crystal-lattice-documentation.md)
  into maintained contributor guidance for the standalone repository.
  Preserve document roles, audience and ownership rules, specifications,
  requirements, tasks, verification evidence, and generated-report
  ownership. Update examples and publication guidance for Recall & Reason.
- Write a concise root `AGENTS.md` that points to the adapted guide.
  Use the relevant documentation and testing sections of
  [Crystal Lattice's agent guide](https://github.com/dynamicprogrammingsolutions/crystal-lattice/blob/88d1ce24b200650e868214e63a8e4d483f64e961/AGENTS.md) and the distinction
  between runtime configs and evaluation plans in the
  [evaluations agent guide](https://github.com/dynamicprogrammingsolutions/crystal-lattice/blob/88d1ce24b200650e868214e63a8e4d483f64e961/evaluations/AGENTS.md).
- Update the carried README and docs for standalone installation,
  dependency setup, and evidence retrieval. Rewrite links in the
  transferred task files, including this task, so the handoff can be
  followed from the new repository.

### Task checklist

- [x] Reconcile the manifest against the untracked file tree and ignored
  results, including the helpers stored alongside results.
- [x] Stage the sibling repository with both workstreams, recoverable
  evidence, and the full task directory.
- [x] Adapt the documentation guidance and `AGENTS.md`, and update
  standalone setup and links.
- [x] Validate the standalone install, historical replay, and Crystal
  Lattice dependency.
- [x] Publish the public repository and verify the fresh clone and
  reviewed evidence archive.
- [x] Update the source repository's references and retire its migrated
  copies after the handoff checks. Record completion in the transferred
  copy of this task.

### Requirement verification

- Reconcile the source manifest with the staged and archived files. From
  the destination, resolve the transferred tasks and reproduce one
  historical report from frozen evidence. Check that original run
  classifications and prompt hashes survive the transfer.
- From a fresh environment, install the benchmark, run its three CLI
  entry points and existing tests, and regenerate a seeded cohort.
  Exercise a hosted smoke run through the pinned Crystal Lattice adapter
  and inspect its effective effort, tier, tool settings, and usage.
- Check that the new root `AGENTS.md` leads to the adapted guide and
  that contributor instructions and documentation references resolve.
- Verify that a fresh public clone reaches the setup docs and published
  evidence, that retained local evidence can be restored, and that the
  original repository points readers to Recall & Reason.

## Implementation Notes

- Preserve 2,650 historical files under their original `results/` paths in
  the sibling checkout. The public release includes 2,453 files with a
  checksum manifest. Raw journals, logs, and paper downloads stay in the
  local copy and support the historical commands that consume them.
- Pin Crystal Lattice to `88d1ce24b200650e868214e63a8e4d483f64e961`.
  A GPT-6 Luna Standard API smoke run returned the correct answer and
  nonzero reasoning usage. Use the request-scoped `reasoning_effort`
  setting for the OpenAI adapter.
- The 71-test suite passed with Node.js available. Recomputed the 52
  Task 180 workload-band rows from the 230 exported scores.
  See [the results guide](../../docs/results.md) for the archive.


## Completion Notes

- Published `dynamicprogrammingsolutions/recall-and-reason` with both
  benchmark families, their code and tests, the adapted documentation
  guide, and the complete benchmark task directory. The checkout beside
  Crystal Lattice retains the existing code and results layout.
- A fresh public clone installed successfully, passed all 71 tests with
  Node.js available, and generated the expected seeded examples. The
  `historical-results-v1` release archive and all 2,453 per-file checksums
  verified after download. All 2,650 retained evidence files matched
  their source hashes at handoff.
- Standard and Flex API smoke requests returned correct replies, their
  respective provider-reported service tiers, and nonzero reasoning
  usage. Both requested medium explicitly. The provider response did
  not expose the exact effective effort for independent verification.
- Retired the original local benchmark and task copies after
  verification. The Crystal Lattice checkout has a pointer at
  `tools/closed-book-recall/README.md`. The originals are recoverable
  from the sibling checkout's private `.migration/source-checkout/`.
- Task 240 tracks reporting and layout changes after this transfer.
