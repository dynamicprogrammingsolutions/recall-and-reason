# Closed-book recall

A recall evaluation presents factual questions in a fixed order and grades each short answer against a reviewed key. Questions can share a request. Each question has its own outcome, while the call has one token record and one cost estimate.

## Historical effort comparisons

- [Mixed factual recall](experiments/mixed-efforts/README.md) preserves two ten-question requests per pass. The [comparison](experiments/mixed-efforts/comparisons/efforts/reports/summary/report.md) also shows the PopQA and paper subsets.
- [Strict paper-depth recall](experiments/paper-depth-strict/README.md) uses twenty isolated questions per pass. The [comparison](experiments/paper-depth-strict/comparisons/efforts/reports/summary/report.md) describes the low-effort selection and effort-specific reviews.

Both studies include the full scored evidence, per-evaluation results, and instructions for independent measurements on the same questions.

## Start with the offline example

From the repository root in an activated Python 3.10+ environment, install with `python -m pip install -e .` and run

```bash
plan=benchmarks/recall/experiments/batched-recall/plans/replay.json
benchmark-workflow report --plan "$plan" --report summary
```

Open the [comparison](experiments/batched-recall/comparisons/luna-terra/reports/summary/report.md) to see how ten questions across three repeats and two models yield 60 item outcomes from six requests. The [experiment instructions](experiments/batched-recall/README.md) cover regenerating the prompt, building each model report and checking the original grades when private records are available.

## Reading a recall score

The model sees question IDs and text. The answer key stays local. A successful response is parsed by question ID. An incorrect value, `UNKNOWN`, or a missing or duplicate answer ID counts as a miss for that question. A failed request has no measured item outcomes. Reviewed aliases can change grades without changing the prompt. Changing the other questions in the same request, their order or the batch size changes the request context.

The original [recall runner](../../README.md#factual-recall) supports new hosted runs, question screening, and rescoring saved responses. The [historical catalog](../../docs/results.md) describes the evidence available for older studies.
