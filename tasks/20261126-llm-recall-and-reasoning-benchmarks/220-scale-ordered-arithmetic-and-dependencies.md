# Generate ordered puzzles with more work or deeper or wider dependencies

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Generate ordered JavaScript puzzle samples that make the solver do more
work, trace longer dependency chains, or follow wider dependency graphs
without asking for more final values.

## Requirements checklist

- [x] Produce samples that increase output-sensitive arithmetic work and
  samples that exhibit longer or wider dependencies leading to the
  requested outputs. Added unrelated work does not meet this goal.
- [x] Keep the number of requested final values fixed across the samples.
  Neither total arithmetic work nor operations per formula is required to
  stay constant. Report measured work, depth, and breadth so coupled
  changes remain visible.

Depends On: tasks/20261126-llm-recall-and-reasoning-benchmarks/200-trace-analyzer-and-existing-run-analysis.md

## Supporting details

Distinguish the starting lookback window from the number of generated rows,
and distinguish computed grid width from the number of values requested.
A repeated rule can extend a chain when it reads the immediately previous
computed row. More starting rows alone do not add arithmetic or lengthen a
chain. Extra columns can add work at the same depth if they feed the same
final values. Extra operations within a formula can increase arithmetic
depth without increasing formula depth. More references do not guarantee
less masking. Track listed, traced, and output-sensitive work separately.

The existing [trace analyzer](../../docs/grid-work.md#analyze-archived-javascript-runs-offline)
measures arithmetic depth and sensitivity. Mean open formulas is a measure
of the active stack in the reference traversal, not dependency breadth.

## Execution plan
Status: Approved

Run an offline pilot of ordered JavaScript puzzles with two requested
outputs. Use a separate experimental generator for rectangular shapes
so the existing square generator, its seeds, and its archived prompts
remain unchanged. Specify internal column count, number of generated
rows, starting lookback height, and operations per formula independently.
The scored output count is separate from internal width. Build earlier
references from the same structured definitions used by the existing
renderer and trace analyzer.

Freeze four profiles for each of three independent seeds:

| Profile | Generator change | What the measurements should show |
| --- | --- | --- |
| Baseline | Small rectangular grid with simple formulas | A per-seed reference for the other profiles |
| More work | Add useful intermediate calculations that feed the same outputs | More output-sensitive operations; report any depth or breadth increase |
| Deeper | Reserve a prior-row chain that survives to a scored output | Greater measured depth, including a greater depth-to-work ratio than in the broad profile |
| Wider | Keep more distinct branches through intermediate levels and merge them toward the same outputs | Greater measured breadth, including a greater breadth-to-size ratio than in the deep profile |

Reuse the ordered renderer and existing analyzer for listed, traced, and
output-sensitive work, arithmetic depth, retrieval, and open-formula
statistics. Add a small structural measurement on the output-reachable
formula graph: count formulas by dependency level, where a formula's
level is one plus the largest level of its operands and given values
have level zero. Report the deepest formula level and the largest number
of formulas at a single level. Report arithmetic depth divided by traced
operations and peak formula breadth divided by the number of traced
formulas alongside the raw values. These ratios describe the shape;
they do not define one composite difficulty score or a model's memory
requirements.

Export deterministic inputs, rendered sample prompts, answer keys, and a
table comparing all profiles per seed. Include a work-versus-depth plot
and a work-versus-breadth plot. Verify that the additional work reaches
the outputs, rather than padding the prompt with unrelated arithmetic.
Select presets using measured graph properties before any future model
evaluation. Record any rejected candidates and the reasons if the
planned profiles cannot be achieved within a bounded search.

### Implementation decisions and open questions

- Use two outputs, modulus 7, and three published seeds for this pilot.
  Keep output format and renderer consistent. Calculations may rise
  in any profile; the goal is contrast in relative depth and breadth,
  not exact matching of arithmetic counts.
- Count structural breadth on the output-reachable formula graph,
  not from the number of displayed columns or the open stack in one
  traversal. Retain output sensitivity separately so an increase in
  references is not mistaken for an increase in consequential work.
- This step generates and analyzes test cases locally. Model calls,
  a new model cutoff sweep, and distractor interleaving are out of scope.

### Documentation

Document the experimental generator's independent controls and how to
reproduce the sample set in `docs/grid-work.md`.
Define formula depth, arithmetic depth, and measured breadth there.
Put preset-specific findings in the experiment output.

### Task checklist

- [x] Add independent shape controls and output-connected wiring for
  the experimental generator.
- [x] Measure formula depth and breadth beside the existing trace
  metrics, and select the four profiles across three seeds.
- [x] Freeze and verify the sample prompts, answers, tables, and plots.
- [x] Document reproduction and report the measured tradeoffs.

### Requirement verification

- Through the actual generator, ordered renderer, and analyzer, verify
  that the work profile increases output-sensitive operations, the
  deeper profile lengthens the measured formula chain, and the wider
  profile increases measured formula breadth. Check the two relative
  metrics distinguish the deep and wide profiles instead of just
  ranking them by total work.
- Execute each frozen JavaScript prompt locally against the analyzer's
  answer key and confirm exactly two requested and returned values for
  each profile. Verify that any stated increase in useful work is
  supported by the single-error sensitivity counts, not listed work
  alone. Keep the legacy generator's regression tests unchanged.

## Implementation Notes

- The prototype connects every computed cell through a consumer in
  the next row. It tapers only where the fixed number of requested
  outputs would otherwise have too few operands to merge all columns.
  Extra operands can read any row in the configured lookback.

## Completion Notes

- Froze 12 ordered prompts, four profiles for each of three seed
  families, with two scored outputs in every case. All listed
  operations were traced. The more-work profile raised sensitive work
  from 21–24 to 44–88 operations across the three seed families.
- The deep profile tripled formula depth (8 to 24), while the wide
  profile doubled peak breadth (4 to 8) without lengthening the
  formula or arithmetic chain. The deep and wide profiles had
  different depth-to-work ratios (0.500 vs. 0.148) and
  breadth-to-formula ratios (0.042 vs. 0.148).
- Verified outputs independently with Node, reproduced the preset
  export, and passed 61 local tests plus formatting, lint, and type
  checks on the new Python modules. No hosted calls were made for
  this task.
- Evidence: [presets and measured values](../../results/grid-work/rectangle-pilot/presets.csv),
  [rejected seeds](../../results/grid-work/rectangle-pilot/rejections.csv),
  [arithmetic depth](../../results/grid-work/rectangle-pilot/work-vs-depth.svg),
  [breadth](../../results/grid-work/rectangle-pilot/work-vs-breadth.svg),
  and [reproduction](../../docs/grid-work.md#preview-rectangular-ordered-javascript-puzzles).
