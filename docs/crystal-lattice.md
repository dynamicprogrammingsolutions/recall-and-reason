# Run with Crystal Lattice

Create and activate the benchmark virtual environment as shown in the
[README](../README.md). For hosted runs, install both Python packages from the
same Crystal Lattice checkout. The checkout also supplies the built-in plugins
resolved by `${env:BUILTIN_PLUGINS}` in the example configs.

```bash
mkdir -p .deps
git clone https://github.com/dynamicprogrammingsolutions/crystal-lattice.git .deps/crystal-lattice
git -C .deps/crystal-lattice checkout --detach 88d1ce24b200650e868214e63a8e4d483f64e961
python -m pip install -e .deps/crystal-lattice/core/python -e .deps/crystal-lattice/application/python
```

For OpenAI API runs, set `OPENAI_API_KEY` in your environment. To inspect the
models exposed by the runtime, use the Standard API example:

```bash
crystal-lattice --config examples/reasoning/crystal-api-standard.json \
  models --agent api-standard-reason --format json
```

Select a model available to your account, and set the effort explicitly in the
plan. The API configs include `feature-request-options` for the reasoning
extension. Use `examples/reasoning/crystal-api-flex.json` with `api-flex-reason`
for models that support Flex. Check the returned tier and usage on a small run
before launching a batch. The bundled historical plans record the model IDs
used in the original experiments. Model access and catalog entries can differ
across provider accounts and Crystal Lattice revisions.

Older recall and reasoning configs use the `RECALL_CHATGPT_CREDENTIALS`
variable to reference an existing local Crystal Lattice login. The benchmark
stores run results under the selected output directory. For the upstream SDK
and credential setup, see [Crystal Lattice headless agent runs](https://docs.crystallattice.dev/packages/application-python/headless-agent-runs/).
