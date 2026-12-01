# Six shuffled arithmetic scaling directions

The archived pilot compares six parameter directions on 81 frozen puzzles under
GPT-6 Luna at medium effort via API Flex. The historical control is the
[Task 180 shuffled cutoff](../shuffled-cutoff/experiment.md). The
[arithmetic specification](../specification/product-spec.md) defines the
measurements and comparison conventions.

`settings.json` selects the generation settings and seeds. `crystal.json`
records the runtime setup, and `workflow.json` selects the stages and their
options. `stages/replay.py` joins regenerated renderings to the corrected
wave IDs via presentation, prompt checksum, and answer key.

With the historical evidence restored and plotting dependencies installed,
run from the repository root. Node.js verifies the regenerated JavaScript
answers in the render stage.

```bash
for stage in generate render select import analyze report; do
  python -m recallbench.workflow "$stage" \
    --config benchmarks/arithmetic/six-directions/workflow.json \
    --workspace runs/task-240/six-directions
done
```

Build the Task 180 workspace first so the report can read its scored control.
The command writes `report/report.md` and its data and figures to the workspace.
The `run` stage makes new requests in a fresh invocation workspace. The steps
above replay the historical results offline.

The same report includes the corrected state-efficiency and natural-height
follow-ups. Each follow-up has model-level and per-band results, setting
tables, and charts. Its archive sources are selected in `workflow.json`.
