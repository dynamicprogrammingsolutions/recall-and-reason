# Two ordered calls with a shared prefix

This small offline example shows how an evaluator defines its own recovery boundary. The two calls use a process-local set to remember a common prefix. Input bytes and reused prefix bytes are measured locally. They are not provider token usage or a measurement of a remote cache.

From the repository root with Python 3.10+ and the project installed (`python -m pip install -e .`), run:

```bash
plan=examples/ordered-pair/plan.json
benchmark-workflow inspect --plan "$plan"
benchmark-workflow execute --plan "$plan" --remaining
```

[Generation](generation.json) has no stages. The [trial handler](pair.py) consumes the prefix and suffixes directly, constructs two requests in order, and saves an entry after each call in `examples/ordered-pair/evaluations/local-pair/results/trial/trials.json`. The first call sees an empty cache. The second reuses the same prefix.

Repeating `--remaining` skips completed pairs for the same recipe. If execution stops between calls, the first call remains visible, and the next invocation starts both calls again with a fresh cache. Plain `execute` records another pair. Increase `options.repeats` in [evaluation.json](evaluation.json) and use `--remaining` to add only missing pairs. The [interruption test](../../tests/test_workflow_measurements.py) checks call order, exact byte counts and the absence of further calls after completion.
