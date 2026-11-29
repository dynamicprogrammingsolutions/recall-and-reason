# Arithmetic-grid generator

`gridbench` is an offline benchmark authoring tool, separate from the
Dependency Graph and Rulebook generators. It samples a grid of arithmetic
formulas, evaluates them, and reports what the instance actually requires
under a row-by-row evaluation. No provider setup or model calls are needed.

From the repository root:

```bash
python -m gridbench.cli freeze --plan examples/grid-work/pilot.json \
  --out results/grid-work/my-pilot
```

The output directory must be new. The example generates five profiles,
including an equal-work near/far pair. Each profile has a `prompt.txt`
(the only file to give a model) and a private `analysis.json` with the
answer and measured metrics. `manifest.json` indexes all prompts. At seed
100 both eight-row cases use 48 binary operations; the near and far
cases peak at six and ten live computed values, respectively. The
24-row case extends that same far grid to 144 operations with the same
maximum lookback, although its observed peak is 13.

To preview one seed from a standalone spec such as
`examples/grid-work/starter.json`:

```bash
python -m gridbench.cli sample --spec examples/grid-work/starter.json \
  --seed 18 --analysis /tmp/grid-analysis.json
```

## Controls and measured targets

- `rows` counts only computed rows. `width` is the number of cells per row.
- `operations` sets the number of binary operators per cell. The cell
  reads `operations + 1` distinct operands. `operators` chooses the
  allowable `+`, `-`, and `*` operators. `fold` sets left or right
  parenthesization. A separate modulo reduction follows every formula.
- `lags` lists allowed distances in rows, including `1`. It is a pool of
  choices, not a promise that every lag is used. `seed_rows` defaults to
  the largest allowed lag; set it explicitly on both profiles to keep
  the number of given rows fixed when comparing lag ranges. If a lag
  reaches farther back than the rows that exist at that point, it only
  becomes available in later rows. Every
  computed row consumes every slot of the previous row once through a
  randomized permutation, so all computed cells have a dependency path
  to the final row. Other operands are sampled from the allowed lags.
- `modulus` bounds stored values. `seed_min` and `seed_max` control the
  supplied values; by default they run from zero through `modulus - 1`.
  Before reduction, the arithmetic uses exact integers.
- Each profile can request a `count` of accepted prompts. The generator
  examines consecutive seeds starting at `first_seed`, up to
  `max_candidates`, and retains instances satisfying every inclusive
  `targets` interval. It fails without writing a set if a band is not
  filled. Wiring, supplied values and operators draw from separate
  streams; the same seed with only a lag change preserves the values
  (if seed-row count is fixed), operator sequence, and immediate-row
  permutation.

`analysis.json` distinguishes operations on the answer's dependency paths
from listed arithmetic and counts final reductions separately. It records
actual lookback, longest chain, the number of distinct earlier rows read,
and peak live values at row boundaries. A live value has been supplied or
computed and is still read by a future formula; the final answer itself is
not counted. `peak_live_computed_values` excludes supplied rows. These counts
describe the given evaluation order, not an estimate of model memory usage.

Look at both `max_abs_pre_mod_intermediate` and
`pre_mod_intermediate_digits` to distinguish one unusually large
intermediate from sustained large-number arithmetic. The analyzer also
records the largest value read from another cell, the largest operand
(including arithmetic subresults), and the largest stored value.

Sensitivity probes individually increment up to four cells in the oldest
used seed row and up to four cells in the first computed row, wrapping at
the modulus. They count how many changes affect the final tuple. A positive
result rules out full insensitivity to those particular changes; it does
not guarantee that all earlier values matter or that no other shortcut
exists. Changing function bindings is not part of this version.

## Run a fixed-work liveness sweep

`gridbench.sweep` is an optional Crystal Lattice runner. The generator
and analyzer do not use it. The broad example freezes 40 prompts sampled
across row-count and measured-liveness bands. The follow-up narrows the
work range to 96, 114, and 132 binary operations and varies measured
liveness within each exact count. The prompt files and score files keep
the answer keys separate from the text sent to the model.

```bash
mkdir -p results/grid-work/liveness
python -m gridbench.sweep freeze --plan examples/grid-work/scan.json \
  --out results/grid-work/liveness/suite.json

export RECALL_CHATGPT_CREDENTIALS="$HOME/.crystal/auth/chatgpt-auth.json"
python -m gridbench.sweep run --settings examples/grid-work/scan-settings.json \
  --config examples/reasoning/crystal.json --out results/grid-work/liveness/scan \
  --suite medium=results/grid-work/liveness/suite.json \
  --suite xhigh=results/grid-work/liveness/suite.json

python -m gridbench.plot --scores results/grid-work/liveness/scan/scores.json \
  --out results/grid-work/liveness/scan.svg --title 'Broad scan' --log-work
```

Freeze `examples/grid-work/scan-focus.json` separately to reproduce the
follow-up. Reusing a suite at two efforts pairs the prompts exactly.
The runner sends one request per prompt and effort, in isolated sessions
with tools disabled. The example settings cap concurrency at 10, pace
starts at 60 per minute, and allow 80 requests per stage. Timeouts and
other operational failures are unscored. The plot offsets coincident
markers slightly so neither observation hides the other. Its reasoning
token numbers come from provider usage; an effort label is not a measured
budget.

## Hold more computed values live

```bash
mkdir -p results/grid-work/frontier
python -m gridbench.frontier --plan examples/grid-work/frontier.json \
  --out results/grid-work/frontier/suite.json
```

The plan freezes three variants per seed: near reads, ordinary spread
reads, and a rewired variant that schedules a later read for every
computed cell before a chosen boundary. The variants share starting
values, the sequence of operators, and the immediate-row dependency of
each cell. They differ in auxiliary operands. The example reaches
structural peaks of 36, 48, and 63 live computed values at 108, 144, and
192 binary operations. Modulo reductions are counted separately.

The live count describes which cells the suffix reads, not which values
can independently affect the final tuple. To audit that distinction,
hold the computed prefix fixed at the peak, replace one live value
with each other value in its domain, and evaluate only the suffix. In
the 45-prompt example, the rewired variant's median structural peak was
48, but the median number of individually sensitive values was 19.
Individual substitutions can miss effects that require changing more
than one value.

## Preview repeating rule tables

The separate `gridbench.loop` generator executes a square window one row
at a time. Each phase's reference and operator tables are sampled once,
then cycled in the same order. A phase reads only the previous window;
its full output row is appended before the next phase runs. References
are sampled without replacement within a phase, and modulo is applied
after every binary operation. Changing only `repeat` preserves both the
starting window and the phase tables.

```bash
python -m gridbench.loop_preview --plan examples/grid-work/loop-preview.json \
  --out results/grid-work/my-loop-preview
```

The preview enumerates every integer repeat in the configured inclusive
operation range. It writes a table prompt, equivalent clean and compact
JavaScript, and a private answer and metrics for each preset. The two
SVGs plot density and peak live computed values separately against
listed binary operations. Density counts distinct references per
phase, divided by the number of cells in the window. Live values count
only earlier computed cells still needed by the structural dependency
graph of the final row.

Hollow plot markers indicate that the analyzer observed a repeated
window at the same phase, so later complete periods can be skipped.
In the example plan, all 11 size-3, one-calculation presets share a
rule table whose window becomes all zeros after 11 generated rows.
The preview keeps them visible rather than discarding them or replacing
the fixed seed. A filled marker does not rule out other shortcuts.

### Compare prompt presentations

```bash
python -m gridbench.loop_suite --plan examples/grid-work/loop-render-suite.json \
  --out results/grid-work/my-loop-render-suite
```

The suite samples up to two different size/calculation combinations per
logarithmic band, allows the final cycle to stop partway through, and
excludes detected cycles. `coverage.csv` shows which bands were empty or
had limited coverage. The example freezes 32 puzzles across 17 occupied
bands, including a 396-operation puzzle with 61 peak live computed values.

`gridbench.loop_render` unrolls each puzzle in four ways. The ordered
matrix has one numbered row for every starting or generated row and
one column per value. In the shuffled matrix, the starting constants
and intermediate formulas move individually; the row labels stay in
order and every formula reference is rewritten to its target's new
position (`r1v1` denotes row 1, value column 1). The final row remains
in place, with outputs labeled `OUT_A`, `OUT_B`, and so on.

Both JavaScript versions use named declarations and call `F(...)` and
`G(...)` directly, without a loop or an array. In the ordered code a
formula assigns its numeric result immediately, using cells that were
already assigned. The shuffled code defers and caches formulas so
forward references work. Its definitions use the same permutation as
the shuffled matrix, with outputs pinned. The JavaScript comparison
therefore varies both declaration order and evaluation style; the two
tables vary only placement and its corresponding cell addresses.
JavaScript names are seeded and unique: up to 260 logical cells use
one letter and one digit; larger puzzles use the shortest fitting shape
(for example `q07` or `mz4`). `F` adds and `G` multiplies, each followed
by modulo reduction. The analysis file is separate from the four
model-facing prompts.

To evaluate the paired JavaScript formats from a frozen suite:

```bash
python -m gridbench.loop_eval --suite results/grid-work/my-loop-render-suite \
  --out results/grid-work/my-loop-evaluation \
  --settings examples/grid-work/scan-settings.json \
  --config examples/reasoning/crystal.json --effort medium --expect-runs 64 \
  --variant ordered-compact-js --variant shuffled-compact-js

python -m gridbench.plot --scores results/grid-work/my-loop-evaluation/scores.json \
  --out results/grid-work/my-loop-evaluation/results.svg \
  --title "Ordered vs. shuffled JavaScript" --panel-by condition --log-work --log-live
```

The adapter uses exported prompts verbatim, records one response for each
declared preset and format, and keeps operational failures unscored.

`examples/grid-work/loop-shuffled-low.json` previews only shuffled
JavaScript below 108 binary operations and below 13 peak live computed
values. The example selects 21 distinct presets. It excludes detected
cycles and requires at least one supplied value whose one-step
perturbation changes the answer (`min_sensitive_initial_cells`). The
`variants` list limits the prompts written for each preset; it does not
change the underlying arithmetic or selection.
When plotting this extension with the paired run, the ordered panel
has no lower-range observations. Aggregate scores across the expanded
panels are not a head-to-head format comparison.

### Interpreting nominal work

`answer_path_binary_operations` counts every operation on a structural
path to the output. It does not remove arithmetic identities. An offline
audit of the six frozen 108–141-operation prompts found, for example, a
27-operation derivation for the 130-operation prompt after following
known zero factors and simplifying zero/one identities. That count
excludes the cost of finding definitions and applying identities, and
is not a minimum. Each of the six outputs (scored as a tuple) can change
under at least one single supplied-cell perturbation, so none has a
suffix that forces the entire answer independently of the prefix.
Chronological peak liveness does not count how far a reader of the
shuffled prompt has to look for those definitions.

A separate offline probe forced each arithmetic result in the same six
prompts to each other residue, one operation at a time, and recomputed
the output. Of the 130-operation prompt's 64 operations whose errors
were always masked under this test, 12 had no structural path to the
answer and 52 were on a path. This measures single-error propagation
for the frozen inputs, not which operations a solver skips or what
happens when several values are wrong. The probe also compared
chronological and output-first, memoized evaluation schedules. Peak
and mean live-value counts are properties of the specified schedule,
not observations of a model's memory use.

Text lookup distance can also be accumulated along a dependency chain
by summing the absolute line gap at each reference. The longest chain
by number of links need not have the largest cumulative gap. In the
112-operation prompt, the largest observed chain distance was 127
lines in the ordered rendering and 1,014 in the shuffled rendering.
This pilot metric uses fixed locations in the prompt; it does not
measure actual navigation or account for an index built by the solver.

A different layout metric is the active definition window at one
evaluation step: the minimum and maximum displayed positions of the
open formulas, optionally including the source positions of completed
values still needed. A toy output-first trace held a value from line 10
for reuse at line 100 even after the open-formula span had shrunk from
90 to 20 lines. The source span, number of retained values, and age
of those values in evaluation steps describe different properties.

### Analyze archived JavaScript runs offline

From the repository root, provide the frozen suite directories
and the corresponding run directories (`--run`) or a tree of runs
(`--run-tree`). Pick a new output directory:

```bash
python -m gridbench.loop_trace_archive \
  --suite results/grid-work/loop-render-suite-eager \
  --suite results/grid-work/loop-shuffled-low-preview \
  --run results/grid-work/loop-js-luna-medium \
  --run results/grid-work/loop-js-luna-medium-low \
  --run-tree results/grid-work/loop-js-cutoff-models-medium/runs \
  --out results/grid-work/my-loop-trace-analysis
```

The command regenerates the dependency graph and has the renderer
record each definition's prompt line. It checks the complete rendered
text against the frozen input and logged request, and verifies the
computed answer against the saved key. It does not parse arbitrary
JavaScript or make model requests. `coverage.json` lists unmatched
observations, which are excluded from the metric comparison.

- `traces.jsonl` has one record per binary operation in the output-first
  reference trace. It includes open formulas, their line span, operand
  origins and retrieved steps, and the inclusive solution span (zero if
  no prior result is read). `retrieval_distance` is the sum, for that
  step, of the arithmetic-step ages of results actually read. Its sum
  over the puzzle is `cumulative_retrieval_distance`. This is retained
  as a separate diagnostic and is not part of the current work estimate.
  Held-but-unread results are separate.
- `puzzle-metrics.csv` and `summaries.jsonl` report sum, mean, and peak
  across all traced steps and across output-sensitive steps. The latter
  are steps where replacing the result with at least one other legal
  residue changes the final tuple. Untraced operations are separate
  from traced steps whose single errors are masked. The JSONL also
  includes the per-row error profile.
- `observations.csv` joins these measures to archived scores.
  `comparisons.csv` compares scores and reported reasoning tokens
  within each model, effort, format, and workload band. Pooled ranks
  only combine pairs from the same band. For accuracy, a score above
  0.5 means the passed puzzle usually had the lower metric, with half
  credit for ties. For tokens, above 0.5 means larger metric values
  tended to accompany larger token counts, excluding token ties.
  Unscored replies are not treated as misses.

The output-first trace is a reference strategy even for ordered code,
not an observation of how a model solved a puzzle. The error test changes
one operation at a time; it does not establish that a solver skipped
the operation or that multiple mistakes would be masked.

The trace also reports unweighted work vectors based on the strategies
observed in reasoning probes:

- `ordered_work_*` assumes forward evaluation of every listed formula.
  Its total sums formula evaluations, binary operations, operand reads,
  result bindings, computed-result ledger retrievals, and output writes.
- `shuffled_work_*` assumes memoized output-first resolution of only
  output-reachable formulas. Its total additionally includes dependency
  expansions, first-use continuation resumes, and repeated cache
  retrievals.

`constant_reads` and `computed_result_reads` partition `operand_reads`
and are diagnostic, so they are not added again. These totals use unit
weights and are hypotheses, not calibrated token estimates.
Verification and recomputation are observed strategy overhead and are
not part of minimum estimated work.

For JavaScript workload-band reports, pair the plot with a table showing
correct/scored and mean reasoning tokens for each model and band.
`gridbench.loop_bands.summarize_workload_bands` reports the arithmetic
mean over scored responses with recorded usage, including incorrect
answers and reported zeroes. It also exports the number of responses
with recorded usage. Missing usage and unscored or inferred outcomes
do not contribute to the mean.

### Choose a backend for a JavaScript replay

The ChatGPT configuration uses `codex-reason` in
`examples/reasoning/crystal.json`. The API configurations use
`api-standard-reason` in `examples/reasoning/crystal-api-standard.json`
and `api-flex-reason` in `examples/reasoning/crystal-api-flex.json`.
Supply `RECALL_CHATGPT_CREDENTIALS` for ChatGPT or `OPENAI_API_KEY` for API.
Choose a backend before running. The replay keeps backend-specific
results in subdirectories of the original experiment, with the original
medium-effort results unchanged.

With the benchmark package installed and the [historical result archive](results.md)
restored, run one pilot per format before the batch:

```bash
python results/grid-work/loop-js-sol-and-ordered-medium/run_xhigh.py \
  --backend chatgpt --smoke-only
```

Choose `--backend api-standard` for Standard, or `--backend api-flex`
to request Flex. Remove `--smoke-only` to continue after both pilots
pass. Both API routes verify the reported auth and service tier;
`default` is accepted for Standard. A rejection or tier mismatch
stops the pilot instead of switching backends.

The grid runner writes per-response usage to `scores.csv` and
`requests.jsonl`. The shared recall cost exporter writes `costs.csv`
and `costs.json`, distinguishing completed-request totals from
all-attempt totals and counting how many attempts have estimates.
These are provider-derived estimates, not billed amounts; a missing
estimate is not zero, and ChatGPT estimates are API equivalents.

### Preview rectangular ordered JavaScript puzzles

The experimental generator separates internal width, number of
generated rows, starting lookback height, and binary operations per
formula. The output count is independent of internal width. Every
computed formula feeds the requested outputs; rows taper near the
end only where the available operands require a merge. Additional
operands may read any allowed row. The original square generator and
its presets are unchanged.

From the benchmark package directory, choose a fresh output directory
and generate the pilot. It runs Node.js locally to verify each answer;
it does not contact a model provider.

```bash
python -m gridbench.rectangle_pilot \
  --plan examples/grid-work/rectangle-pilot.json \
  --out results/grid-work/my-rectangle-pilot
```

The plan compares baseline, more-work, deeper, and wider profiles
with two outputs each. `presets.csv` records the original seed,
accepted seed, dimensions, and answer; the prompt `.txt` files omit
the answer. `rejections.csv` records candidate families excluded by
the bounded search. In this plan, all-zero answers or fewer than
one-third output-sensitive operations exclude a family.

- **Formula depth** is the longest chain of computed formulas;
  supplied values are level zero. **Arithmetic depth** counts binary
  operations on the longest chain, including nested operations inside
  a single formula.
- **Peak breadth** counts the most output-reachable formulas at one
  dependency level, where a formula's level is one greater than its
  deepest operand. It is not the open stack or a memory requirement.
- `depth_per_operation` divides arithmetic depth by traced operations.
  `breadth_per_formula` divides peak breadth by traced formulas. Read
  these alongside the raw measurements, not as standalone difficulty
  scores.

The plots use **output-sensitive operations** on x. A traced operation
is output-sensitive if at least one wrong residue changes the answer
when injected alone. Structural reachability does not guarantee this
kind of sensitivity.

### Sweep sliding-window width, height, repeat, and density

`LoopSpec.size` remains the square shorthand. Set `width` or `height`
to override either dimension while retaining the original row-sliding
evaluation. With no overrides, archived seeds and prompts are unchanged.
Output count equals width. The default rule-phase count equals window
height, so one full `repeat` generates `height` rows; `tail` adds a
partial cycle.

For one generated row:

```text
reference density =
  unique operand references / (width × height)
```

The built-in generator samples references without replacement across
the row, so this is also `(calculations + 1) / height`. At 100% every
current-window cell is structurally consumed before the window advances.
This does not guarantee output sensitivity: modular arithmetic can mask
a structurally connected error. At lower density, computed cells may
also leave the window without reaching an output.

The analyzer reports `mean_density`, `min_density`, `max_density`,
`answer_path_cell_fraction`, `structurally_dead_computed_fraction`,
and the trace fractions `traced_fraction_of_listed`,
`sensitive_fraction_of_listed`, and
`sensitive_fraction_of_traced`.

Generate the maintained natural-sweep example locally:

```bash
python -m gridbench.loop_shape_sweep \
  --plan examples/grid-work/loop-shape-sweeps.json \
  --out results/grid-work/my-loop-shape-sweeps
```

It makes no hosted requests. Node independently verifies the ordered
JavaScript outputs. `points.csv` contains per-prompt metrics,
`setting-means.csv` aggregates the shared seeds, and
`work-vs-open-formulas.svg` uses the established output-sensitive-work
and mean-open-formula axes. The maintained result and interpretation are
in `results/grid-work/loop-shape-natural-sweeps/`.
