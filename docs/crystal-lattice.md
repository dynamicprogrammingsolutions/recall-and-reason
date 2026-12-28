# Run with Crystal Lattice

Create and activate the benchmark virtual environment as shown in the
[README](../README.md). For hosted runs, install both Python packages from the
same Crystal Lattice checkout. The checkout also supplies the built-in plugins
resolved by `${env:BUILTIN_PLUGINS}` in the example configs.

```bash
mkdir -p .deps
git clone https://github.com/dynamicprogrammingsolutions/crystal-lattice.git .deps/crystal-lattice
git -C .deps/crystal-lattice checkout --detach f966e42419be8a8b5915fedfb835f2b1c7c95595
python -m pip install -e .deps/crystal-lattice/core/python -e .deps/crystal-lattice/application/python
```

The pinned revision inherits `$merge` policies from the provider and agent.
The [Z.ai configuration](../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/crystal-zai.json)
uses `"$merge": {"deep": ["request_options"]}` so a nested effort override
keeps the agent’s other request options. When changing configuration files,
check the selected provider or agent for this policy. Without it, an override
replaces the whole object.

The [combined arithmetic panel](../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/README.md#run-the-final-selection-across-all-models)
reads `OPENAI_API_KEY` for Standard and Flex, and `ZAI_API_KEY` for the
Z.ai coding endpoint. Define these in `~/.crystal/.env` or export them in
your shell. Claude uses `ANTHROPIC_API_KEY` by default. To run selected Claude evaluations with a saved login, follow the [experiment’s login instructions](../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/README.md#claude-login).

Crystal Lattice resolves `${env:NAME}` placeholders in the selected JSON
configuration. It checks exported variables first, then `.env` beside the
configuration, `./.crystal/.env`, `~/.crystal/.env` and the nearest `.env`
from the working directory upward. Reading a dotenv file leaves the shell
environment unchanged. For example, an OpenAI API provider can use
`"api_key": "${env:OPENAI_API_KEY}"` to use this lookup. A provider that
only checks its process environment needs an exported key.

To inspect the models exposed by the standalone Standard API example,
export `OPENAI_API_KEY` and run the following command.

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
