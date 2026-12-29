# Answer-format wording pilot

This matched pilot tests whether count-specific output instructions in the system message improve valid response rates without changing the arithmetic program. It uses GPT-6 Luna and GPT-6.1 Terra, both at explicit medium effort through the API. Each model gets eight preselected prompts and two fresh attempts per wording: 96 requests in total.

The [Luna](plans/luna.json) and [Terra](plans/terra.json) plans store the full system and user message templates in each evaluation stage. The names are experimental labels, not execution modes. Three wordings are compared: `baseline` retains the historical system and user messages; `system-format` moves the exact integer-count requirement into the system message; `best-answer` additionally asks for the best numeric answer even when uncertain. Neither new wording prescribes an abstention token. The expected count is derived from output arity; the answer values are never sent. [Handler and exact wording](../../../../../gridbench/answer_format.py) · [Frozen selection](generation.json) · [Original observation IDs](selection.json).

The four selection roles each contain two prompts per model: earlier invalid format, earlier correct controls, the model’s observed solveability boundary (a valid pass and a valid failure), and workloads from bands where it previously solved 0/5. Roles are frozen before collection. Some prompts occur in both models’ selections.

Run commands from the repository root with the Python environment activated. Install the [Crystal Lattice revision](../../../../../docs/crystal-lattice.md) and define `OPENAI_API_KEY` in `~/.crystal/.env` or export it. Rebuild saved reports offline:

```bash
pilot=benchmarks/arithmetic/shuffled-javascript/experiments/answer-format-pilot
benchmark-workflow report --plan "$pilot/plans/luna.json" --with-summary
benchmark-workflow report --plan "$pilot/plans/terra.json" --with-summary
```

Open [Luna’s comparison](comparisons/luna/report/report.md) and [Terra’s comparison](comparisons/terra/report/report.md). They show correct / valid answers, valid / requested trials and invalid formats by wording and selection role. Read [findings](findings.md) for the pilot’s limits. A high format-compliance rate alone does not establish reasoning ability: a valid guess on an overly hard puzzle can still be wrong.

For an independent collection, use a fresh destination. These commands submit up to 96 hosted requests:

```bash
fresh='scratch/answer-format/{evaluation}/results'
benchmark-workflow prepare --plan "$pilot/plans/luna.json"
benchmark-workflow execute --plan "$pilot/plans/luna.json" --results-dir "$fresh"
benchmark-workflow execute --plan "$pilot/plans/terra.json" --results-dir "$fresh"
benchmark-workflow report --plan "$pilot/plans/luna.json" --results-dir "$fresh" --with-summary --output scratch/answer-format/reports
benchmark-workflow report --plan "$pilot/plans/terra.json" --results-dir "$fresh" --with-summary --output scratch/answer-format/reports
```

Regular `execute` makes one attempt per requested repeat. Invalid formats are unscored and cause a nonzero exit; inspect the saved evidence before retrying. An explicit later `execute --remaining` can retry those open repeats. It is not needed to finish this fixed-attempt pilot. Generated results are in `evaluations/<id>/results/`; private actual requests, raw replies and journals are in disposable `runs/`. `request-inputs.json` records actual sent messages keyed by the canonical job ID. Score exports carry request hashes without publishing raw replies.
