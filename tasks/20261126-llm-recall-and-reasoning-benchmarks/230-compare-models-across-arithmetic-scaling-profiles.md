# Compare model performance across arithmetic scaling profiles

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Run model evaluations on ordered JavaScript puzzles to see how performance
changes with more output-sensitive work, longer chains, or wider
dependencies. Use the measured profiles below as a guide, including
the original square generator as the baseline scaling method.

## Requirements checklist

- [ ] Compare the legacy scaling controls with the rectangular baseline,
  more-work, deeper, and wider profiles. Keep the number of requested
  final values fixed, and use identical prompts for models compared
  within each condition. Arithmetic work need not be equal across profiles.
- [ ] Report what changes in accuracy and reasoning-token usage across
  models and profiles. Show measured workload and dependency shape
  alongside scores. Keep unscored attempts separate and include available
  cost estimates without treating absent usage as zero.

## Open scope

- Confirm the first model/effort/backend matrix and run budget before
  launching new model calls. Ordered JavaScript is the starting format;
  the saved shuffled comparison is background, not a combined cohort.

Depends On: tasks/20261126-llm-recall-and-reasoning-benchmarks/220-scale-ordered-arithmetic-and-dependencies.md

## Supporting details

### Offline workload and dependency profiles

The table averages three seed families (`3429775924803422`, `67103`,
`94117`) per row. Each sample scores two final values. The legacy
examples use the original square generator's wiring and limit scoring
to the first two final cells; the historical benchmark scored the
whole final row. The one-knob controls start from legacy `size = 4`,
`repeat = 2`, `tail = 0`. With the default cycle length, generated rows
equal `size × repeat + tail`.

| Profile | Width × generated rows | Lookback | Ops per formula | Mean listed / traced ops | Mean sensitive ops (x) | Mean open formulas (y) | Mean longest chain: formulas / ops | Mean peak breadth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Rectangular baseline | 4 × 8 | 3 | 1 | 30 / 30 | 22.3 | 4.32 | 8 / 8 | 4 |
| Legacy scaling, tuned to 2× rectangular baseline (`size = 6`, `repeat = 3`, `tail = 3`) | 6 × 21 | 6 | 1 | 126 / 71.7 | 44.7 | 5.47 | 12 / 12 | 11.7 |
| Legacy starting point | 4 × 8 | 4 | 1 | 32 / 18.7 | 16.3 | 3.35 | 6 / 6 | 6 |
| Double legacy `size` only | 8 × 16 | 8 | 1 | 128 / 38 | 28.7 | 4.60 | 8 / 8 | 13 |
| Double legacy `repeat` only | 4 × 16 | 4 | 1 | 64 / 45.7 | 43.3 | 5.21 | 11.7 / 11.7 | 6.3 |
| More work | 4 × 8 | 3 | 3 | 90 / 90 | 70.3 | 4.34 | 8 / 23 | 4 |
| Deeper | 2 × 24 | 3 | 1 | 48 / 48 | 45.3 | 12.20 | 24 / 24 | 2 |
| Wider | 8 × 8 | 5 | 1 | 54 / 54 | 44.7 | 4.82 | 8 / 8 | 8 |

The tuned legacy, deeper, and wider rows provide a comparison near
45 sensitive operations despite different dependency shapes. More-work
vs. rectangular baseline illustrates how work can rise while mean open
formulas changes little. These are small offline samples, not model
performance observations. Open formulas measures the active reference
trace, not graph breadth; output sensitivity measures whether a single
wrong intermediate residue can reach the answer.

### Reference slots and unique coverage

The legacy sampler chooses operands without replacement across a phase.
The rectangular sampler prevents duplicates within a formula but
permits overlap between formulas. The example below uses seed `67103`,
four formulas with four operands each, and the first full generated row.
The hypothetical 4 × 8 legacy window illustrates the sampling rule;
the legacy generator itself ties width and lookback.

| Width × lookback | Available cells | 16 distinct references across the row | Actual rectangular example |
| --- | ---: | ---: | ---: |
| 4 × 8 | 32 | 16/32 (50%) | 12/32 (37.5%) |
| 4 × 4 | 16 | 16/16 (100%, no overlap) | 11/16 (68.75%) |

Slot density is references divided by available cells. Unique coverage
counts distinct referenced cells instead; neither establishes output
sensitivity. Later merge rows can have fewer formulas and operand slots.

### References

- [Rectangular pilot presets and prompts](../../results/grid-work/rectangle-pilot/presets.csv),
  [work vs. formula depth](../../results/grid-work/rectangle-pilot/work-vs-formula-depth.svg),
  and [work vs. breadth](../../results/grid-work/rectangle-pilot/work-vs-breadth.svg).
- [Legacy generator](../../gridbench/loop.py),
  [rectangular generator](../../gridbench/rectangle.py),
  and [trace definitions and pilot reproduction](../../docs/grid-work.md#preview-rectangular-ordered-javascript-puzzles).
- [Ordered medium-effort benchmark](../../results/grid-work/loop-js-sol-and-ordered-medium/ordered-expanded/ordered-workload-bands.csv),
  [shuffled medium-effort Sol scores](../../results/grid-work/loop-js-sol-and-ordered-medium/shuffled-sol-bands.csv),
  and [GPT‑6.2 Sol xhigh Standard API replay](../../results/grid-work/loop-js-sol-and-ordered-medium/xhigh/api-standard/batch/scores.csv).
  That replay used a different backend from medium; it cannot isolate effort.

### Reasoning usage is an observation, not a fixed budget

On the [corrected explicit-medium balanced shuffled panel](../../results/grid-work/loop-js-sol-and-ordered-medium/shuffled-balanced-five/balanced-report-explicit-medium.md),
GPT‑5.2 medium averaged 8,619 recorded reasoning tokens per scored response
and solved 35/40. GPT‑6.2 Sol does not show a universal 5,000-token ceiling:
13/60 ordered `xhigh` responses exceeded 5,000, with a maximum of 41,847.
Test how accuracy and token usage change together. Do not infer a training
constraint, internal search length, or model-wide cap from aggregate usage.

## Execution plan
Status: Approved

Generalize the original sliding-window generator while preserving its
square `size` shorthand and archived behavior. Width and window height
can be specified independently; output count remains equal to width.
`repeat` produces complete height-row cycles and `tail` remains available
but is not used in the first sweeps. Ordered, unrolled JavaScript,
modulus 7, and the deterministic scorer remain fixed.

Keep block-to-block reference semantics for a later experiment. With the
current sliding window, 100% phase density structurally references every
cell before the window advances, but modular arithmetic can still mask
its effect. Below 100%, cells may also leave the window unused. Therefore
this experiment enforces at least 50% density and reports structural,
traced, and output-sensitive work separately. A future low-density
experiment can study added context without proportionate effective work.

The first phase does not force prompts into target x bands or assume
fixed parameter ranges. Start from width/lookback/output size 4 and four
generated rows, then include the row-doubled 4×8 example as an anchor.
From there, run a small logarithmic-style reconnaissance along each
control. Use the measured curves to decide how far and how densely to
extend each direction. Use the same seed families across settings. Keep
all valid points except all-zero outputs, recording any replacement
seed. Matching five instances per x band is postponed until these natural
distributions show which parameter ranges are useful.

Keep all analyzer measurements, including listed/traced/sensitive work,
mean and peak open formulas, formula and arithmetic depth, peak breadth,
source and solution span, retrieved-result counts, unique prior-cell
coverage, prompt length, and error masking. Do not collapse these into
one complexity score.

### Experiment 1 — Observe natural parameter sweeps

The first authorized step is **offline generation and analysis only**.
Use three seed families for every exploratory setting:

| Sweep | Fixed reference | Initial reconnaissance |
| --- | --- | --- |
| Rows/depth | width = lookback = outputs = 4; one operation per formula | begin with 4 and 8 rows, then grow multiplicatively |
| Width | lookback 4, generated rows 8, one operation per formula | grow width and output count from 4 |
| Lookback | width = outputs = 4, generated rows 8, one operation per formula | grow lookback from 4 |
| Formula calculations | width = lookback = outputs = 4, generated rows 8 | grow operations per formula from 1 |
| Coupled square size | one operation per formula and a fixed generated-row/size ratio | grow width, lookback, output count, and rows together from size 4 |

Do not freeze the final cohort from the first guesses. Extend or insert
settings until each useful curve has reasonably spaced points, reaches
the relevant workload region, and overlaps other curves enough for
comparison. Stop extending a direction when it becomes infeasible,
ceases to change its intended shape metric, or moves outside the useful
prompt/workload range. Publish the exploratory prompts and answers,
selection/rejection audit, a profile table, and shared-axis panels with
output-sensitive operations on logarithmic x and mean open formulas on
y. Connect per-setting means while retaining individual seed points.
Review that evidence before freezing ranges or designing the
five-per-band model evaluation.

### Experiment 2 — Increase repeat depth at controlled density

Choose **repeat** as the focused complexity direction. Hold width,
height, calculations, output count, density, and wiring fixed per seed,
then increase full cycles. This necessarily adds arithmetic as well as
depth, so compare it with width sweeps at overlapping effective work:
width raises breadth while repeat raises dependency depth.

Use the natural sweeps to select overlapping repeat and width settings,
then freeze five seeds per setting. Start with Luna, then run the exact
same prompts on GPT‑6.2 Sol. Report the last fully solved repeat level,
the mixed region, and the first fully scored 0/5 level above the last
observed solve, if present. Confirm a candidate 0/5 endpoint with five
fresh seeds. Do not lower density or introduce block-to-block behavior
to manufacture a cutoff.

### Shuffled six-direction execution proposed for approval

Use GPT‑6 Luna medium with verified API Flex, three shared seeds, and
three isolated runs per prompt. A point passes when at least two of
three runs are correct. Stop a direction after two consecutive settings
where none of its three seed points passes.

Run these six directions:

1. repeat;
2. width;
3. height plus calculations at density ≥50%;
4. size plus calculations at density ≥50%;
5. width plus repeat;
6. height plus repeat plus calculations at density ≥50%.

The common size-4/repeat-2/calculation-1 baseline is deduplicated.
The frozen suite has 32 direction memberships but 27 unique settings,
three seeds, and therefore 81 unique shuffled prompts. At three runs
each, the hard maximum is **243 model requests**. Stage them as:

- Wave 1: common baseline plus the next two settings in every direction,
  13 unique settings, **117 requests**.
- Wave 2: up to two additional settings for each unresolved direction,
  at most 12 settings, **108 requests**.
- Wave 3: the sixth repeat and width settings if still unresolved,
  at most 2 settings, **18 requests**.

Stop resolved directions between waves, so actual requests may be lower.
Ordered counterparts are already frozen for later use but are not
authorized for hosted execution in this plan.

### State-efficiency and natural-height follow-up

Status: Approved by the user's request to execute.

Run two shuffled directions:

1. a denser height/repeat/calculation transition around `6/3/2` through
   `8/4/3`, keeping four outputs and at least 50% density;
2. a naturally generated height side experiment that adjusts repeat and
   rule-cycle settings to keep normative and output-sensitive work in a
   comparable band without padding or mechanically preserving a graph.

Calibrate all twelve settings on GPT‑6 Luna medium with three seeds and
three isolated attempts. Select the informative boundary settings for
GPT‑6.2 Sol medium (API Standard), GPT‑6.1 Sol medium (API Flex), and
GPT‑5.2 medium (API Flex). Calculate reasoning-budget relationships from
correct attempts only. Failed-answer tokens remain diagnostic and do not
estimate required work.

### Implementation decisions and open questions

- No model requests are authorized in the current offline phase. Set the
  hosted request ceiling after reviewing the natural sweep distributions.
- The shuffled suite described above is awaiting explicit approval.
  Its hard ceiling is 243 requests; no ordered model calls are included.
- Request and verify medium effort and the service tier on the
  normal API path. Prefer verified Flex for Luna if supported and
  Standard for GPT‑6.2 Sol, whose earlier Flex probe was rejected.
  Keep the tier fixed within each model. Verify the request envelope
  does not impose an artificially low output cap; record completion
  status, output-limit reasons when available, latency, input/output
  usage, and estimates. An earlier wrong-effort attempt stays
  outside quality comparisons and is included in cost accounting
  as a diagnostic.

### Documentation

Place the frozen design, pairing audit, plots, band tables, and
reproduction notes in a new results directory. Keep archived ordered
and shuffled results unchanged. Report the established per-band
accuracy and mean reasoning-token cells, an overall row, and total
estimated cost with coverage per model and effort. Split wide reports
into family-level tables. Keep output-sensitive operations on x and
produce separate charts for mean open formulas, formula depth, arithmetic
depth, and peak breadth. For Experiment 2, plot accuracy and reasoning
tokens against measured formula depth at the fixed workload band.

### Task checklist

- [x] Generate and analyze the natural parameter sweeps, then review
  their distributions before freezing band-matched model cohorts.
- [ ] Run the band-matched profile comparison on Luna, then Sol, with fresh
  tool-free sessions and verified routes.
- [x] Run the shuffled six-direction Luna matrix with three seeds and
  three isolated attempts per point, retrying only transport failures.
- [x] Run the state-efficiency and natural-height follow-up on Luna and
  the three selected comparison models.
- [ ] Run the fixed-workload depth sweep and any in-budget
  boundary confirmation; produce separate reports for the experiments.

### Requirement verification

- Execute the frozen JavaScript locally and verify both output keys.
  Verify five points per profile per band at the shared x targets and
  audit that each treatment satisfies its declared depth, breadth,
  formula-complexity, or legacy-control separation.
- Join the hosted journal to the frozen prompt hashes. Verify effort,
  tier, absence of tools, scored/unscored status, and cost coverage.
  Publish per-family band tables, pair-direction counts where seeds are
  matched, and depth-ladder counts from those records.

## Implementation Notes

- Added independent width and height to the original sliding-window
  specification while retaining `size` as the square shorthand and
  preserving legacy seeded output when no overrides are supplied.
- Added reference density, structural dead-cell fraction, traced/listed
  fractions, and sensitive/listed fractions. Density is phase-local
  unique references divided by current window cells.
- Generated 111 verified ordered prompts across 37 settings and three
  shared seeds. All settings have at least 50% reference density, no
  detected cycles, and nonzero outputs. See the
  [natural-sweep chart](../../results/grid-work/loop-shape-natural-sweeps/work-vs-open-formulas.svg)
  and [setting means](../../results/grid-work/loop-shape-natural-sweeps/setting-means.csv).
- Selected repeat, width, and density-preserving height/calculations as
  the three primary directions from the common size-4 baseline. Retained
  size-2, calculations-only, and coupled size/repeat sweeps as later
  extension points. See the
  [focused chart](../../results/grid-work/loop-shape-natural-sweeps/primary-directions.svg).
- GPT‑6 Luna medium was run three times per point on the three primary
  directions. The first confirmed all-fail settings were repeat 32
  (confirmed at 48), width 64 (confirmed at 96), and height 10 with
  four calculations per cell (confirmed at height 12). See the
  [Luna report](../../results/grid-work/loop-shape-luna-medium/report.md).
- A GLM‑5.3‑Flash max-reasoning probe on a medium repeat prompt solved
  the problem but evaluated the ordered definitions forward and then
  repeated most of the calculation for verification. This indicates
  that ordered prompts elicit symbol-table execution rather than minimal
  backward dependency tracing. See the
  [reasoning summary](../../results/grid-work/loop-shape-glm-5.3-flash-reasoning-probe/report.md).
- A smaller shuffled GLM‑5.3‑Flash probe switched to output-first
  dependency resolution, cached and reused thunk results, and skipped
  unneeded definitions. See the
  [shuffled reasoning summary](../../results/grid-work/loop-shape-glm-5.3-flash-shuffled-reasoning-probe/report.md).
- The observed strategies motivate a presentation-aware required-work
  vector rather than one raw operation count:
  evaluated formula definitions, binary arithmetic, operand reads,
  result bindings/cache writes, cached-result retrievals, pending-goal
  maintenance, continuation/resume actions, and output assembly.
  Ordered prompts may use listed definitions; shuffled memoized prompts
  may use only output-reachable definitions. Verification/recomputation
  is observed strategy overhead and remains separate from minimum work.
- Added cumulative retrieval distance as a diagnostic: each actual
  computed-result read contributes its age in arithmetic steps. Keep it
  outside the work estimate until the separate distance experiment is
  executed.
- Added unweighted, presentation-specific work vectors. Ordered work
  sums formula evaluations, binary operations, operand reads, result
  bindings, computed-result ledger retrievals, and output writes.
  Shuffled work additionally sums dependency expansions, first-use
  continuation resumes, and memoized cache retrievals while evaluating
  only output-reachable formulas. Constant/computed read splits remain
  diagnostic and are not added twice.
- Frozen the [six-direction suite](../../results/grid-work/loop-shape-six-directions-suite/summary.json):
  27 unique settings, 81 abstract seed points, and 162 verified prompt
  files (ordered plus shuffled). See [all metrics](../../results/grid-work/loop-shape-six-directions-suite/points.csv)
  and [direction memberships](../../results/grid-work/loop-shape-six-directions-suite/memberships.csv).
- Keep the goals separate: first correlate observed reasoning work and
  task complexity; second find settings that increase failure rates
  without requiring reasoning lengths that newer models decline to
  produce. The latter is not equivalent to maximizing operations,
  depth, or estimated work.
- Completed the shuffled GPT‑6 Luna medium matrix: 243/243 scored API
  Flex responses, 106 exact answers, 909,508 reasoning tokens, and
  estimated cost $0.2652648875. Ten temporary Flex-capacity failures
  were retried and were never scored as model errors. The earlier local
  missing-key attempts did not reach the provider and are archived
  outside the scored run.
- Full results and per-direction metric tables:
  [report](../../results/grid-work/loop-shape-six-directions-luna-medium/combined/report.md),
  [setting results](../../results/grid-work/loop-shape-six-directions-luna-medium/combined/combined-setting-results.csv),
  [point results](../../results/grid-work/loop-shape-six-directions-luna-medium/combined/combined-point-results.csv),
  [correlations](../../results/grid-work/loop-shape-six-directions-luna-medium/combined/metric-correlations.csv),
  [work/reasoning chart](../../results/grid-work/loop-shape-six-directions-luna-medium/combined/work-vs-reasoning.png),
  and [sensitive-work/reasoning chart](../../results/grid-work/loop-shape-six-directions-luna-medium/combined/sensitive-vs-reasoning.png).
- Stable all-fail pairs occurred at height+calculations 10 and 12,
  size+calculations 8 and 10, width+repeat 12/6 and 16/8, and
  height+repeat+calculations from 8/4/3 onward. Repeat was
  non-monotonic (all fail at 6, recovery at 8, all fail at 12), and
  width still had one of three seed points pass at 24, so those two
  directions need higher settings for a confirmed stable boundary.
- Pooled exploratory correlations support counting retrieval actions and
  cumulative pending work: cache retrievals had accuracy Spearman
  −0.809, cumulative open formulas −0.802, and cumulative retrieved
  results −0.799. Cumulative open formulas was substantially more
  informative than mean open formulas (−0.641) or peak open formulas
  (−0.628). Output-sensitive operations remained the strongest token
  correlate among interpreted metrics (0.869); the unweighted shuffled
  total was close but weaker (0.855), so the initial unit sum is not yet
  a superior token estimator.
- At nearly identical unweighted work, width 16 averaged 741 work units
  and passed all three seed points, while height+calculations 8 averaged
  739 and passed one of three. The latter had much greater cumulative
  open-formula and retrieval work. This confirms that work shape matters
  and that one unweighted total cannot replace the vector.
- Corrected interpretation: low emitted tokens on failed answers are not
  a target. They indicate abandonment or a shortcut and do not estimate
  the work required for a correct solution. The goal is to keep
  successful-solution reasoning within a chosen budget while structural
  complexity still separates models. When Luna has no correct attempt,
  required reasoning tokens are unknown and must be estimated
  structurally or measured on a model that solves the setting.
- Recomputed reasoning correlations using correct attempts only and
  exported [per-direction correlations](../../results/grid-work/loop-shape-six-directions-luna-medium/combined/direction-correlations.csv).
  Cumulative open formulas best predicted height+calculation accuracy;
  cumulative retrieved results or normative action work best predicted
  size+calculation accuracy; sensitive operations was strongest for
  repeat and for successful-token use in width.
- Keep `normative_action_work` as the GLM-observed action sum: formula
  evaluations, dependency expansions, binary operations, operand reads,
  result bindings, cache retrievals, continuation resumes, and output
  writes. Do not add cumulative retrieved results because its reads
  overlap those action counts, and do not add retrieval distance pending
  its controlled experiment. Keep cumulative open formulas as a separate
  state-burden axis. If one exploratory scalar is required, use
  `normative_action_work + cumulative_open_formulas`, while retaining
  both components in reports so the sum does not hide work shape.
- Cumulative retrieval distance remains recorded but excluded from these
  interpretations pending the separate controlled-distance experiment.
- Reasoning-control audit found that the minimal OpenAI API configs
  omitted the request-options feature required by the reasoning
  extension. Runs could silently use model defaults. Added the feature
  to both API configs, archived affected outputs, and reran the ordered
  Luna matrix, shuffled six-direction Luna matrix, GPT‑6.2 Sol xhigh
  batch, state-efficiency comparison, and affected balanced-model
  comparisons. See the
  [audit](../../results/grid-work/reasoning-control-audit.md).
- Corrected state-efficiency report:
  [tables](../../results/grid-work/loop-state-efficiency-models/combined/report.md),
  [CSV](../../results/grid-work/loop-state-efficiency-models/combined/setting-results.csv),
  and [chart](../../results/grid-work/loop-state-efficiency-models/combined/model-comparison.png).
- The first padded-context side slice was rejected because it
  mechanically preserved the graph. Its attempts are excluded. The
  replacement uses ordinary generation with normative work 883–1,077
  and sensitive work 90–110 while height rises from 4 to 24:
  [tables](../../results/grid-work/loop-natural-height-matched-work-models/combined/report.md),
  [CSV](../../results/grid-work/loop-natural-height-matched-work-models/combined/setting-results.csv),
  and [chart](../../results/grid-work/loop-natural-height-matched-work-models/combined/model-comparison.png).
- The state-combination direction produced the desired efficiency
  separation at `8/4/3`: Luna and GPT‑6.2 Sol scored 0/9, GPT‑6.1 Sol
  scored 8/9 with 2,639 correct-only reasoning tokens, and GPT‑5.2
  scored 8/9 with 11,062 tokens. GPT‑6.1 Sol therefore solved the same
  state-heavy graph with about one quarter of GPT‑5.2's reasoning.
- The natural-height side experiment held normative work within
  883–1,077 and sensitive work within 90–110 while height rose from 4
  to 24. Accuracy was non-monotonic for Luna, GPT‑6.2 Sol, and GPT‑6.1
  Sol; GPT‑5.2 remained nearly perfect. Larger height/source span alone
  did not produce a reproducible difficulty increase in this sample.
- Corrected explicit-medium balanced comparison:
  [report](../../results/grid-work/loop-js-sol-and-ordered-medium/shuffled-balanced-five/balanced-report-explicit-medium.md).
