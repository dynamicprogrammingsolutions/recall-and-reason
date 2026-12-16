# Ten questions in one request

This small offline example compares GPT-6 Luna and GPT-5.6 Terra on the second batch of the historical mixed recall study. The ten questions in this batch all ask about research papers. The model received them together, in the same order, on each of three repeats. This subset demonstrates batch scoring and accounting. It cannot establish a general model ranking.

| Evaluation | Item outcomes | Completed requests | Report |
| --- | ---: | ---: | --- |
| [GPT-6 Luna](evaluations/gpt-6-luna-medium/evaluation.json) | 13/30 correct | 3 | [Accuracy](evaluations/gpt-6-luna-medium/results/score/reports/accuracy/report.md) |
| [GPT-5.6 Terra](evaluations/gpt-5.6-terra-medium/evaluation.json) | 15/30 correct | 3 | [Accuracy](evaluations/gpt-5.6-terra-medium/results/score/reports/accuracy/report.md) |
| Both models | 28/60 correct | 6 | [Summary](comparisons/luna-terra/reports/summary/report.md) |

## Rebuild the comparison offline

From the repository root in an activated Python 3.10+ environment, install with `python -m pip install -e .`. The [plan](plans/replay.json) uses the shipped scores. No historical download, model credentials or Crystal Lattice installation is needed for these reports.

```bash
plan=benchmarks/recall/experiments/batched-recall/plans/replay.json
benchmark-workflow report --plan "$plan" --report summary
```

The command writes `comparisons/luna-terra/reports/summary/report.md` and `data.json` under this experiment. Either model report can be built independently. To keep the saved comparison unchanged, supply a separate output directory.

```bash
benchmark-workflow report --plan "$plan" --stage evaluations/gpt-6-luna-medium/score --report accuracy
benchmark-workflow report --plan "$plan" --stage evaluations/gpt-5.6-terra-medium/score --report accuracy
benchmark-workflow report --plan "$plan" --report summary --output preview
```

The preview goes to `preview/comparisons/luna-terra/reports/summary/`. The [comparison configuration](comparisons/luna-terra/comparison.json) selects the evaluation order. Set `show_groups` to `false` on a report to hide its paper-level table. The other tables and the accounting totals are unchanged.

## Reproduce the exact request

```bash
benchmark-workflow inspect --plan "$plan"
benchmark-workflow prepare --plan "$plan"
```

[Generation](generation.json) selects batch 2 by its original position in the [20-question manifest](../../../../examples/frozen-20.json), using the [source plan](../../../../examples/popqa-mixed/plan.json). The [saved prompt](generation/select/prompt.txt) contains the instructions and ten questions, with the original IDs and no extra final newline. The [batch record](generation/select/batch.json) stores the ordered question data, answer keys, applicable [reviewed aliases](../../../../examples/verified-answer-aliases.json) and checksums. The reviewed Q38 alias changed one Terra grade to correct. The prompt stayed identical.

## Interpret request usage

The [Luna export](evaluations/gpt-6-luna-medium/results/score/scores.json) and [Terra export](evaluations/gpt-5.6-terra-medium/results/score/scores.json) each contain three request records. Each record links one usage object to ten ordered item grades. Per-paper, per-question and per-repeat views reuse those grades. Token and cost totals come from requests exactly once. A missing measurement is shown as a dash and a reported zero is retained.

The [original runtime configuration](../../../../examples/popqa-mixed/crystal-medium.json) requested medium effort through the `codex-recall` agent. The journal recorded ChatGPT authentication and the default tier. Observed effort is unavailable. The USD estimates represent API-equivalent usage for these ChatGPT sessions, not subscription charges.

## Verify against a private archive

Only the original local journal permits replay of the actual replies. The [public historical release](../../../../docs/results.md) omits that journal. `execute --remaining` validates and reuses complete saved exports without reading the archive. Plain `execute` runs the [local replay handler](stages/recall.py). It makes no model requests.

With the original `requests.jsonl`, `provenance.json`, `scoring.json` and `scores.json` in `results/popqa-mixed/medium/`, the following commands replay and compare the archived grades in a separate directory. Both commands use the same result root.

```bash
benchmark-workflow execute --plan "$plan" --results-dir 'replay/{evaluation}'
benchmark-workflow report --plan "$plan" --report summary --results-dir 'replay/{evaluation}' --output preview
```

This replay covers complete batches with one successful attempt per repeat. It rejects a different prompt, incompatible source hashes, duplicate requests or disagreement with the original item records. The exported scores omit raw answers and provider messages. To collect new responses, use the [hosted recall runner](../../../../README.md#popqa-mixed-set-effort-comparison).

## Combine scored batches

The replay handler can reunite complete request records for the same original
batch, including complementary subsets of its three repeats. Every request
must retain its item order and grades. The combined set must cover the original
repeats. A duplicate request key counts once when its data agrees. Conflicting
grades or usage fail the merge.

```bash
recall=benchmarks/recall/experiments/batched-recall
benchmark-workflow merge --plan "$recall/plans/replay.json" \
  --from-results "$recall/evaluations/gpt-6-luna-medium/results" \
  --from-results "$recall/evaluations/gpt-5.6-terra-medium/results" \
  --results-dir 'scratch/merged-recall/{evaluation}'
benchmark-workflow report --plan "$recall/plans/replay.json" --report summary \
  --results-dir 'scratch/merged-recall/{evaluation}' --output scratch/merged-preview
```

The summary under `scratch/merged-preview/comparisons/luna-terra/reports/summary/`
should show the same six calls and 60 item outcomes. No private journal is needed.
