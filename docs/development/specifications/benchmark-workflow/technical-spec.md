# Benchmark workflow technical specification

Status: Draft for review

The workflow connects the existing family generators, renderers, and scorers
to a shared stage dispatcher, execution adapter, publication boundary, and
reporting interface. The [product specification](product-spec.md) describes
the contributor and reader workflows.

## Ownership and file layout

| Location | Owns |
| --- | --- |
| Installed Python packages | Shared workflow types, scheduling, providers, export checks, and reporting primitives. Existing family packages own their reusable task logic. |
| `benchmarks/<family>/<benchmark>/` | Generation config, frozen sample manifest, credential-free Crystal Lattice configs, and any stage code reused within the benchmark. |
| `benchmarks/<family>/<benchmark>/experiments/<experiment>/` | Run config, experiment-local stages, reviewed scored data and metrics, canonical `report.md`, and charts. |
| Explicit local workspace or ignored `runs/` | Invocation manifest, generated working files, attempt journal, and runtime sessions. |
| Local scratch space | Exploratory configs, stage code, and optional one-off scripts. |

Published paths resolve from the config that declares them. The standard
workflow accepts explicit config and output paths, including a workspace
outside the repository. Existing family entry points remain usable for their
current commands while the new workflow is introduced.

## Configuration and stage boundaries

The proposed common command exposes preparation, execution, scoring, analysis,
report generation, and publication. It also exposes historical import and
metric backfill for saved runs. One stage interface connects shared and custom
implementations at each boundary. The stage declaration selects an
implementation and supplies an `options` object. The common layer validates
the declaration and passes the options to the stage for validation.

The pilot proposes named references for shared implementations and explicit
config-relative Python file and callable references for benchmark-owned stages.
Custom stages use the same input and output contracts as their shared
counterparts and can call shared functions. Python stage code runs locally
with the permissions of the workflow process. Published configs refer to
reviewed code included with the experiment or its installed dependencies.

| Stage responsibility | Contract to verify in the pilot |
| --- | --- |
| Generate, render, and select | Structured sample inputs produce a frozen cohort with rendered prompt identities and expected answers. A selection stage can name exact IDs and waves. |
| Execute | The frozen cohort and resolved runtime settings produce a local invocation manifest and per-attempt journal. The Crystal Lattice adapter records requested settings and available provider-reported metadata. Each evaluation uses an isolated tool-free session. |
| Score | Local attempts and frozen answer keys produce structured outcomes and usage records. Reporters consume scored data. |
| Import, analyze, and backfill | Historical or current inputs and score identities produce versioned metric records and coverage, preserving the observed outcomes. |
| Report and publish | Scored data, metrics, and configuration produce Markdown, tables, figures, and provenance. The publication boundary validates the scored export and navigation links. |

The pilot entry point is `benchmark-workflow STAGE --config PATH --workspace PATH`.
The module command `python -m recallbench.workflow` exposes the same interface.
A version 1 JSON config has `stages` whose declarations may specify `use`
and `options`. Use `package.module:callable` for installed code or
`relative/stage.py:callable` for a config-relative stage file. A stage accepts
`Context` as its first parameter and its own keyword options. It reads and
writes stage artifacts in the workspace. Shared stages cover Crystal Lattice
execution, score export with a selected grader, and copying reviewed artifacts.
The pilot's arithmetic stages define the sample, metrics, and report artifacts.
Family-specific option validation stays with the selected implementation.

## Identity and evidence

- A generated sample has an identifier, resolved parameters, and an answer
  key. Its presentation has a separate identity and a hash of the exact prompt
  bytes. Freeze the selected seeds and IDs, generator and renderer versions,
  and configuration and code references. Keep available frozen prompt bytes
  or a checksum-addressed archive when regeneration differs.
- An invocation records its selected samples, requested conditions, runtime
  configuration and revision, stage implementations, and resolved options.
  Each attempt links the invocation, sample and presentation, condition, and
  repeat or retry identity. Before resuming, check the saved invocation against
  the resolved inputs. Record requested effort and service tier separately
  from provider-reported metadata. Preserve unavailable metadata as missing.
- Historical imports preserve original IDs or provide a documented mapping
  after verifying prompt hashes, presentations, and answer keys. Distinguish
  verification against frozen prompts from verification against saved request
  journals. Preserve unmatched and excluded rows with coverage reasons.
- Published score rows carry identity, outcome and status, recorded token
  counts, estimated cost, and available route and effort evidence. Keep an
  explicit field allowlist for this export. Publication copies the reviewed
  results of an invocation. Its input boundary includes frozen benchmark
  prompts and keys, and raw attempt journals and provider messages remain in
  run storage.

## Combine scored runs

The standard import stage accepts `--from-run PATH` multiple times. It
copies each scored export and the frozen prompts used by that export into
`imported-runs.json` in a new workspace. Additional imports can target the
same workspace. Source IDs default to the source directory name. The stage
also accepts a `sources` mapping from explicit IDs to config-relative paths.

Observations retain their source, invocation, and score identity. A repeated
import can add rows and preserves identical rows as a single observation.
Conflicting changes to an existing row are rejected before saving. The
readers join prompts by presentation and prompt hash and verify the answer
key. A combined report reads this workspace without opening its source runs.
Its config controls any matched subset or model-condition grouping.

## Report reproduction and metric versions

Published reports read committed scored data and analysis inputs. A metric
backfill records the analyzer version, source identities, join and exclusion
counts, and any missing metadata. It adds metric data independently of
rescoring. Rescoring uses the local attempt evidence and records the scoring
configuration used for the resulting export.

The pilot proposes a small sidecar manifest for generated chart definitions.
Record the axes and units, numerator and denominator scopes, scale transforms,
cohort and aggregation, outcome treatment, source references, and status. Use
raw values when computing products of axes. Reports give coverage for missing
or undefined ratios. Benchmark-local report code or configuration supplies
its own chart selections and analysis settings. Preserve the chosen statistic
and unit of analysis with each comparison.

The [requirements record](requirements.md) identifies the pilot acceptance
evidence for these contracts.
