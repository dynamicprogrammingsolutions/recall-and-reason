# Procedural reasoning benchmark

This benchmark generates and solves fresh problems from seeds. The model receives only a rendered prompt, never its answer or generator state. Each effort level runs the same prompts in independent, tool-free Crystal Lattice sessions. Predictions are graded locally as integers; abstentions, format errors, and execution failures are recorded separately.

## Preview and run

Set up the [Crystal Lattice runtime](crystal-lattice.md) for hosted runs.
The pilot below uses a configured ChatGPT login.

```bash
python -m reasonbench.cli sample --family dependency --depth 3 --width 5 --seed 49321

export RECALL_CHATGPT_CREDENTIALS="$HOME/.crystal/auth/chatgpt-auth.json"
python -m reasonbench.cli run --agent codex-reason \
  --config examples/reasoning/crystal.json --plan examples/reasoning/luna-pilot.json \
  --out results/reasoning/luna-pilot
```

`sample --with-key` also prints the answer and structural metrics. `sample --format javascript --family registers` renders the same register instance as deterministic JavaScript. Set `matrix.javascript_pairs` in a plan to compare both presentations, using the same seeds and separate sessions. It was off for the first pilot. `reason-bench` is an equivalent entry point when the package is installed.

`tasks.json` records the frozen prompts, keys, and structural metrics. `requests.jsonl` records each attempt and any reported usage. `scores.csv` and `summary.json` report exact accuracy, operational failures, and reasoning-token medians. A missing token count is not zero. Resume with the original config and plan, or use a different output directory; do not run two processes against one output directory.

Reasoning runs and calibration waves default to `requests_per_minute: 60`.
Set this key in the run plan or calibration design to choose a different
positive integer. The scheduler spaces attempt starts across all workers
in one run, including scheduler-managed retries, without banking capacity
for bursts. This is separate from `concurrency` and from the per-attempt
timeout, which starts after pacing. Each new attempt logs its Unix start
time and the configured cap. This does not count internal provider retries
or requests from other processes. Keep a timeout unscored unless there
is a separate policy for comparing under a fixed wall-clock deadline.

## Difficulty knobs

| Family | Depth | Width | Verifier |
| --- | --- | --- | --- |
| `registers` | Synchronous rounds | Register count | Simulate each round from the prior state |
| `dependency` | Layers of dependent gates | Gates per layer | Evaluate the acyclic graph |
| `constraints` | Number of constrained slots | Values allowed per slot | Backtracking verifies a unique assignment |
| `planning` | Number of move layers | Rooms per intermediate layer; indirectly more key types | Shortest-path search over room and held keys |
| `rulebook` | Layers of default, override, and exception rules | Slots per layer | Apply priority rules to the preceding layer |

These knobs describe the generator, not independently measured model capacities. Width and depth often change both the work and the prompt length. A problem can also admit shortcuts despite having many syntactically connected operations. The rulebook currently tests **explicit rules**, not discovering an unstated rule.

Rulebook depth counts listed layers, not how many layers the final checksum
depends on. Overrides can make different preceding states converge. For
example, the final eight layers of the frozen depth-920, width-2 extension
instance produce the same checksum from all nine possible entering states.
The first 912 layers therefore cannot affect its scored answer. Keep this
distinction in mind when interpreting the depth plots.

## Compare shapes at fixed update counts

`examples/reasoning/fixed-updates.json` uses explicit `matrix.shapes` instead
of a Cartesian `depths`/`widths` grid. Each of the 12-, 24-, and 48-update
bands has width 1, 2, and 4, with depth chosen to keep
`depth × width` constant in that band. The register variant adds a seeded
offset each round so a one-register chain isn't just repetition of one
fixed transition. Dependency graphs use the existing shuffled-row format.

```bash
python -m reasonbench.cli run --agent codex-reason \
  --config examples/reasoning/crystal.json \
  --plan examples/reasoning/fixed-updates.json \
  --out results/reasoning/fixed-updates
python -m reasonbench.charts \
  --scores results/reasoning/fixed-updates/scores.csv \
  --out results/reasoning/fixed-updates/charts
```

The chart directory contains two **separate** SVG views and individual plots
for each model, effort, and test. Depth is horizontal in both. In
`depth-updates.svg`, an equal-update comparison runs along a horizontal row.
In `depth-width.svg`, it runs diagonally. Green circles are correct, red
squares are incorrect, and hollow gray circles are unscored attempts.
Neither view equates prompt length, branching behavior, or actual live
memory use across shapes.

## Preview a log-stratified sweep

Use `reasonbench.preview` to generate runnable plans and gray-dot plots
without making model requests:

```bash
python -m reasonbench.preview \
  --design examples/reasoning/log-sweep/design.json \
  --plans examples/reasoning/log-sweep \
  --out results/reasoning/log-sweep-preview
```

The design draws separately for Dependency Graph and Rulebook. It places
two distinct shapes in each of 20 depth-by-width bands per task, sampling
approximately uniformly in log space within each band and rejecting
shapes over that task's evaluation cap. The two previews use common axes
for visual comparison; they don't imply common sampling ranges. Each
runnable plan uses explicit `matrix.samples`: a depth, width, and seed per
problem, reused for both models. No previous scores enter the draw.

## Adaptive threshold sweeps

`examples/reasoning/adaptive-medium.json` defines six variants, including
separate text and JavaScript register prompts. `reasonbench.calibrate` samples
fresh seeded instances at preset shapes, starts with Luna, then refines the
edges in batches of up to 20 per variant. Finish the exploration waves before
starting selected Terra comparisons. The example permits at most 59 Luna
prompts per variant. Requests are not repeated after a recorded failure.

```bash
python -m reasonbench.calibrate --agent codex-reason \
  --config examples/reasoning/crystal.json \
  --design examples/reasoning/adaptive-medium.json \
  --stage explore --wave 1 --out results/reasoning/adaptive-medium
```

Use `--wave 2` or `--wave 3` for Luna refinements. Use `--stage compare
--wave 1 --include graph` to start Terra at Luna's observed range for the
graph variant; repeat `--include` to add categories. `--wave 2` refines the
Terra range. Run waves sequentially against a given output directory.

The depth sweep fixes width. The workload sweep fixes depth and varies width;
the recorded workload is the actual count of state updates, dependency gates,
rule evaluations, listed constraint pairs, or listed directed moves, as
appropriate. The two sweeps do not measure a single shared workload unit.

`thresholds.csv` reports an all-pass prefix and an all-fail suffix of the
sampled range, and their arithmetic midpoint if both exist. A supported
endpoint uses at least four fresh observations at its selected shape.
Missing endpoints, provisional endpoints with fewer observations, and
operational failures are recorded explicitly. An endpoint describes sampled
behavior, not a guarantee for unsampled instances or a fitted 50% accuracy
point.

The generator checks for identical rendered prompts across waves. The
observation export flags any repeats in prior logs; they do not count
toward the thresholds.

## Extend an existing log sweep

`reasonbench.followup` reads a two-family sweep directory and retries only
logged deadline cancellations, once, using the exact frozen prompts. It
keeps the source journal intact. Use `--source`, `--config`, `--out`
and optionally `--timeout` (default 240 seconds).

`reasonbench.tail` reads a tiered design such as
`examples/reasoning/log-sweep/rulebook-extension.json`, the earlier results
(`--history`, repeatable), and the separate follow-up `scores.json`
(`--retries`). It freezes all new prompts before the first wave. The width
bands and equal samples per band are unchanged from the original Rulebook
sweep. The evaluation caps rise with depth. Models listed in
`full_wave_models` run every point in a wave until every point in one wave
is measured incorrect. An unscored request blocks that stopping condition.
Smaller models may skip points supported by a same-width-band run of
observed passes or misses in both depth and evaluation count. A later
point inferred from a stopped wave is never used to stop another model.

`reasonbench.tail_report` takes the same `--history`, `--spec`, and `--retries`
inputs, plus `--extension` pointing to the new `results.json` and `--out`.
It exports observed-only and observed-plus-inferred counts and thresholds,
and separate depth–width and depth–evaluations charts. Inferred results
are shown with lighter diamonds and are not promoted to observations.
The measured sample is selected adaptively; its accuracy is not a
head-to-head aggregate on a common set. Compare within bands or on paired
measured prompts. Do not interpret an all-fail wave as a universal limit.

## Calibration plan

1. Run multiple unseen seeds per cell and bracket a useful range for each family and model. A cell with one item is a smoke test. Expand ranges for families near ceiling and add intermediate settings around accuracy drop-offs.
2. For registers and dependency graphs, compare equal-operation shapes such as depth × width `24 × 1`, `12 × 2`, and `6 × 4`. Match prompt size separately and check answer sensitivity to changes in the relevant inputs. Measure how many values remain live, rather than treating all visible values as relevant.
3. Add paired conditions: rename or reorder independent rows without changing the answer; change an input so the answer must change; provide a verified midpoint; and compare explicit rules against a uniquely inferable rule. Verify each pair before running it. Hold out both seeds and some structural templates.
4. Compare models and requested effort settings on the same frozen holdout tasks. Report correctness by family and shape, paired consistency, and token usage for correct and incorrect answers separately. Raw reasoning-token counts do not identify the strategy used, and effort settings are not fixed token budgets.
