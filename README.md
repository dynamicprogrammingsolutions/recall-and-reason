# Recall & Reason

Tool-free LLM benchmarks for factual recall and procedural reasoning. Recall
uses frozen questions and reviewed answer keys. Procedural tasks generate
self-contained puzzles from seeds and grade the answers locally. Hosted runs
use the Crystal Lattice SDK to give each attempt an isolated session.

## Start offline

With Python 3.10 or newer, install the package from the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
reason-bench sample --family dependency --depth 3 --width 5 --seed 49321 --with-key
grid-bench freeze --plan examples/grid-work/pilot.json --out results/my-grid-pilot
```

The first command that runs a benchmark prints a seeded graph and its reference
answer. The second writes five arithmetic-grid prompts with answer keys and
measured metrics. Both commands run locally.

- [Run a benchmark plan and rebuild saved reports](docs/benchmark-workflow.md)
- [Create or change a benchmark](docs/development/creating-benchmarks.md)
- [Crystal Lattice setup for hosted runs](docs/crystal-lattice.md)
- [Procedural reasoning](docs/reasoning.md)
- [Arithmetic benchmarks](benchmarks/arithmetic/README.md) and [grid generators](docs/grid-work.md)
- [Rebuild paired-grid reports offline or collect new measurements](benchmarks/arithmetic/experiments/paired-grid/README.md)
- [Rebuild the batched recall comparison offline](benchmarks/recall/experiments/batched-recall/README.md)
- [Run a deterministic two-call trial with local recovery](examples/ordered-pair/README.md)
- [Run all 14 models on the balanced JavaScript panel](benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/README.md#run-the-final-selection-across-all-models)
- [Rebuild the four-model shuffled JavaScript cutoff](benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/README.md)
- [Inspect the evaluation-plan structure pilot](benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md)
- [Download and verify the historical results](docs/results.md)
- [Benchmark workflow specification](docs/development/specifications/benchmark-workflow/product-spec.md) and [handler implementations](docs/development/benchmark-handlers.md)
- [Contributor documentation guide](docs/development/documentation.md)

## Factual recall

The [recall benchmark](benchmarks/recall/README.md) includes an offline ten-question example with saved model reports and a comparison.

Screen short-answer questions, freeze a question set, and compare models across repeated closed-book passes. The runner uses the public Crystal Lattice Python SDK and takes the question manifest, model matrix, and agent configuration as separate inputs. It does not require an LLM judge.

## Run

Use the Python environment with Crystal Lattice (`agent_terminal_app`) and its built-in plugins available. The example config reuses an existing Crystal Lattice ChatGPT login by path; it does not copy or store credentials. Run from this directory, or install this package into that environment with `python -m pip install -e .` to use the `recall-bench` command.

```bash
export RECALL_CHATGPT_CREDENTIALS="$HOME/.crystal/auth/chatgpt-auth.json"
python -m recallbench.cli run --agent codex-recall \
  --config examples/crystal.json --plan examples/final.json \
  --questions examples/frozen-20.json --out results/final
```

The config contains one agent, one sentence of system instructions, no tool plugins, outbound tool gating, no web search, and low reasoning effort. A request opens a fresh ephemeral session. The example splits each 20-question pass into two batches of ten, with precisely the same prompt text and order for each repeat and model. Use `batch_size: 1` for individually isolated questions. The plan also controls concurrency, repeats, timeout, maximum attempts per job, and optional `requests_per_minute` pacing.

The runner appends raw prompts, answers, and failures to `requests.jsonl`. It writes per-answer CSV/JSON and a model summary in the output directory. Use the same command to resume only missing jobs; do not run two processes against the same output directory. Transport failures remain missing, not incorrect. An `UNKNOWN`, an incorrect value, or a missing/duplicate answer ID in a successful response is a miss. A `rescore` command can apply a reviewed alias file offline without changing prompts. Scores are not advertised as complete when a job fails.

When Crystal Lattice supplies usage metadata, the runner saves session-level token
counts and the reported USD estimate in `requests.jsonl`. The `costs.csv` and
`costs.json` reports distinguish estimates for completed sessions from estimates
for all attempts, including any failed attempts that reported usage. Check the
counts of sessions and attempts with estimates before comparing totals. A missing
estimate is not zero. ChatGPT-backed estimates are API-equivalent comparisons,
not subscription charges.

To reproduce the reported scores from the saved responses, apply the reviewed answer aliases. These include numeric formats such as `28M` and both coauthors of *Trust Territory*, Janet Morris and Chris Morris, as credited by [Perseid Press](https://theperseidpress.com/books/trust-territory/). The original PopQA key listed only Janet Morris.

```bash
python -m recallbench.cli rescore --plan examples/final.json \
  --questions examples/frozen-20.json --out results/final \
  --add-answers examples/verified-answer-aliases.json
```

For the Astra follow-up, use `examples/astra.json` and `results/astra` in both commands. The config, question manifest, and verified answer aliases stay the same.

### PopQA mixed-set effort comparison

The [portable mixed study](benchmarks/recall/experiments/mixed-efforts/README.md) includes all four effort settings and their [reports](benchmarks/recall/experiments/mixed-efforts/comparisons/efforts/reports/summary/report.md). The following references describe the earlier source runs.

`examples/frozen-20.json` contains eight PopQA items and twelve paper questions.
The original low-effort runs are `results/final/` and `results/astra/`.
For medium, high, or xhigh, keep that manifest and use
`examples/popqa-mixed/plan.json` with the matching `crystal-<effort>.json`.
This preserves the original two batches of ten per pass. Rescore each run
with `examples/verified-answer-aliases.json`.

The full and PopQA-only matrices are in `results/popqa-mixed/`. The latter
filters the same responses to the eight PopQA items; it is not a separate
run. Do not compare the scores against the isolated paper-depth set as if
only the source of the questions had changed: the batch size differs too.

The plans in `examples/zai/` use the configured `glm-zai` agent and the
same frozen manifests and batches. They use plan-level `request_overrides`
to request Z.ai's `high` or `max` effort and match the recall system prompt.
Do not put credentials in plan overrides. The runner sets the plan's model
and enforces tool gating after applying these overrides. If the provider
rate-limits a run, retry the same output directory with lower
`--concurrency` or `--requests-per-minute` to resume missing requests
without changing the plan or prompts.

## Build a custom set

A question has `id`, `prompt`, `answers` (accepted aliases), `group`, `source`, and optional `kind` (`text`, `number`, `sequence`). Numeric keys use the units in the question; ordered sequences must contain exactly the specified values. Avoid ambiguous titles, unsupported premises, and questions that reveal answers to other items in the same batch. See `examples/candidates.json` for PopQA (Mallen et al., ACL 2023, anthology ID `2023.acl-long.546`) and paper-derived examples. Each key names its source row or table.

The included 20-question set was frozen after screening 44 candidates three times on GPT-5.6 Luna and Sol. A question had to be answerable from a documented source and missed by Luna in at least one of the three screening runs. Six slots were reserved for Sol misses; the other slots favored facts Sol retrieved, with group balance used to break ties. The six exclusions below include disambiguation concerns and a valid name spelling variant missing from a candidate key.

```bash
python -m recallbench.cli run --agent codex-recall \
  --config examples/crystal.json --plan examples/screen.json \
  --questions examples/candidates.json --out results/screen
python -m recallbench.cli select --questions examples/candidates.json \
  --scores results/screen/scores.json --out results/new-frozen-20.json \
  --filter-model gpt-5.6-luna --challenge-model gpt-5.6-sol \
  --count 20 --min-challenges 6 \
  --exclude-id Q01 --exclude-id Q03 --exclude-id Q12 \
  --exclude-id Q21 --exclude-id Q23 --exclude-id Q24
```

This is a targeted challenge set, not a random sample of knowledge. In particular, the models used to select it are part of the final matrix: fresh responses help check repeatability, but do not remove selection bias. Batches can also change how a model retrieves facts compared with individually isolated prompts.

## Paper-depth set

`examples/paper-depth/` contains five prompts per paper from a seeded draw:
[MobileNetV2](https://openaccess.thecvf.com/content_cvpr_2018/papers/Sandler_MobileNetV2_Inverted_Residuals_CVPR_2018_paper.pdf),
[AlexNet](https://proceedings.neurips.cc/paper_files/paper/2012/file/c399862d3b9d6b76c8436e924a68c45b-Paper.pdf),
[ConvNeXt](https://openaccess.thecvf.com/content/CVPR2022/papers/Liu_A_ConvNet_for_the_2020s_CVPR_2022_paper.pdf)
([appendices](https://arxiv.org/abs/2201.03545)), and
[ShuffleNet V1](https://openaccess.thecvf.com/content_cvpr_2018/papers/Zhang_ShuffleNet_An_Extremely_CVPR_2018_paper.pdf).
The manifest records the intended depth and source location. The depth is an authoring label, not an empirical difficulty rating. The papers are plausible training material; the test does not establish whether a model saw the originals.

```bash
python -m recallbench.cli run --agent codex-recall \
  --config examples/crystal.json --plan examples/paper-depth/plan.json \
  --questions examples/paper-depth/questions.json --out results/paper-depth
python -m recallbench.cli rescore --plan examples/paper-depth/plan.json \
  --questions examples/paper-depth/questions.json --out results/paper-depth \
  --add-answers examples/paper-depth/reviewed-aliases.json
```

This plan asks one question per fresh session, three times per model. The reviewed aliases cover alternate ways to write `conv3` and `channel concatenation`.

### Strict paper-depth set

The [portable strict study](benchmarks/recall/experiments/paper-depth-strict/README.md) preserves the four effort settings, reviewed aliases and [isolated results](benchmarks/recall/experiments/paper-depth-strict/comparisons/efforts/reports/summary/report.md).

`examples/paper-depth-strict/questions.json` is a separate 20-question set.
It retains only items GPT‑5.6 Luna missed on all three isolated confirmation
attempts. GPT‑5.6 Sol got 15 items right all three times and missed at least
once on the remaining five. `examples/paper-depth-strict/selection.json`
records the per-item confirmation counts. The questions span eight CNN
papers because the original four did not yield enough consistent splits.

Use the existing `run` command with `examples/paper-depth-strict/plan.json`
and write to a fresh output directory. The reviewed answers are already in
the manifest. The reported selection scores come from the same attempts
used to choose the items, not a holdout run. A new run can yield different
scores without invalidating the recorded selection.

For the `xhigh` comparison, use `examples/paper-depth-strict/crystal-xhigh.json`
and `examples/paper-depth-strict/xhigh-plan.json`. This plan runs nine models
with one question per fresh session, 60 sessions per model. The question manifest
is unchanged; use `examples/paper-depth-strict/xhigh-reviewed-aliases.json`
with `rescore` to reproduce the reviewed scores. The same aliases leave the
low-effort scores unchanged.

## Procedural reasoning

The separate [reasoning benchmark](docs/reasoning.md) generates self-contained
problems and compares accuracy and reasoning-token usage across effort levels.

The standalone [arithmetic-grid generator](docs/grid-work.md) freezes seeded
prompts and measures work, lookback, and arithmetic offline. It does not use
or modify the existing reasoning task generators.

## Layout and tests

- `recallbench/benchmark.py`: question schema, stable prompt rendering, parsing, scoring, and selection.
- `recallbench/runner.py`: bounded scheduling, retry/resume, and artifacts; can take any backend implementing the small `Job -> Reply` callable.
- `recallbench/crystal.py`: Crystal Lattice SDK adapter.
- `recallbench/cli.py`: command-line interface.
- `examples/`: configuration, plans, and question data, with no credentials or machine-specific model logic in the runner.

Run `python -m unittest discover -s tests -v` to verify the runner without provider calls.
