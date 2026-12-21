# Mixed factual recall

[Cross-model comparison](comparisons/efforts/reports/summary/report.md) · [Effort table](comparisons/efforts/reports/summary/efforts.csv) · [Evaluation plan](plans/efforts.json) · [Source checksums](archive.json)

The 20 questions cover eight PopQA facts and twelve facts about research papers. A pass has two requests of ten questions. The first includes all eight PopQA questions and two paper questions. The second includes ten paper questions. The PopQA-only and paper tables filter the very same grades, so neither subset incurs extra requests. An isolated-question study changes the context and cannot isolate a change in subject matter alone.

The original low-effort runs used separate sources for Astra and the other seven models. One GPT-5.6 Terra request succeeded on the third attempt. Both cancellations are preserved with no item grades. The [reviewed answer aliases](aliases/verified-answer-aliases.json) apply to all four efforts. The question text and order are identical across efforts.

Nine models answered each question three times at each of four requested reasoning settings. The historical evidence covers 2,160 graded answers, 216 successful requests and 218 attempts. A successful response receives one grade per question, including a miss for a missing or duplicate answer ID. Usage and cost accrue once per actual request. Low-effort records lack usage. The archived configurations set the requested effort, and the provider did not confirm the effective effort.

## Rebuild the comparison offline

From the repository root, install in a Python 3.10+ virtual environment. The included grades support report generation without credentials, the SDK, raw responses or the historical download.

```bash
python -m pip install -e .
study=benchmarks/recall/experiments/mixed-efforts
plan="$study/plans/efforts.json"
benchmark-workflow report --plan "$plan" --report summary
```

Open `comparisons/efforts/reports/summary/report.md` under this experiment. [The comparison](comparisons/efforts/comparison.json) sets the effort columns and notes. Each model and effort has a separate `evaluation.json`, `results/score/scores.json`, and `results/score/reports/accuracy/report.md`. The reports retain per-question and per-repeat outcomes, group counts, reviewed alias credits, and request usage with coverage. For example, inspect [GPT-6 Luna at medium effort](evaluations/gpt-6-luna-medium/results/score/reports/accuracy/report.md).

To regenerate the [prepared prompts](generation/prepare/batches.json) from [the questions](questions.json), check evaluation IDs and preview one report, run

```bash
benchmark-workflow prepare --plan "$plan"
benchmark-workflow inspect --plan "$plan"
benchmark-workflow report --plan "$plan" --stage evaluations/gpt-6-luna-medium/score --report accuracy --output scratch/mixed-efforts
```

`prepare` uses the [generation recipe](generation.json). It saves only the ordered question IDs, prompts, grouping by request and checksums. The answer keys stay local to the grader. An alternative `--output` changes the report destination and leaves the stored scores alone.

## Collect fresh answers

**These commands can submit 216 successful requests plus retries for the full selection.** Follow [Crystal Lattice setup](../../../../docs/crystal-lattice.md) and supply `RECALL_CHATGPT_CREDENTIALS` for your existing login. Verify model access for the configured `codex-recall` agent. The original account, model availability, effective reasoning settings and responses cannot be guaranteed.

```bash
fresh='scratch/mixed-efforts-fresh/{evaluation}'
benchmark-workflow execute --plan "$plan" --remaining --results-dir "$fresh" --evaluation gpt-6-luna-medium
benchmark-workflow execute --plan "$plan" --remaining --results-dir "$fresh"
benchmark-workflow report --plan "$plan" --results-dir "$fresh" --report summary --output scratch/mixed-efforts-reports
```

The first command selects one model and effort. The second fills the remaining requests. Each request starts a fresh tool-free session. Keep `{evaluation}` in the path because this scorer writes one file per evaluation. Private request journals go under ignored `runs/`. The included scores already cover all repeats. Running `--remaining` against the originals requires no further submissions.

To extend the plan, copy an evaluation directory's configuration and update its ID, model and override, title and runtime reference. Add it to `plans/efforts.json`. Use matching effort settings in the runtime and evaluation. Use a fresh results directory when changing an answer key, the request grouping or the condition. Increasing `execution.repeats` preserves the previously collected repeats.
