# Agent guidance

Read [README.md](README.md) for installation and entry points. The benchmark
packages are `recallbench` for question scoring and shared execution,
`reasonbench` for seeded procedural tasks, and `gridbench` for arithmetic
generation, rendering, analysis, and evaluation. Tests are in `tests/`.

## Benchmark work

Keep runtime configuration (agent, provider, and plugins) separate from the
evaluation plan (cohort, model, effort, repeats, and pacing). Use explicit output
directories. Reuse exact frozen prompts for matched comparisons and keep the
reference answers out of model requests. Use one fresh tool-free session per
attempt. Record effort and provider-reported routing. Keep measured and inferred
outcomes distinct, and preserve prompt identities when backfilling metrics.

Run `python -m unittest discover -s tests` after changes. Have Node.js on `PATH`
for independent verification of the generated JavaScript answers. Select the
smallest verification that crosses the behavior being changed. For hosted
changes, a targeted smoke run can verify the real SDK and provider boundary.
Keep credentials in the local environment or provider credential store.

## Documentation and tasks

Use the [documentation and specification guide](docs/development/documentation.md)
before creating, moving, or materially restructuring documentation. Put current
behavior in user or developer documentation and proposed behavior in a
specification when it needs a durable design. Requirements track approved
outcomes and evidence. Tasks record approval, execution, and completion.
Change report generators or maintained sources to refresh generated reports.

Keep commits scoped to requested work. Check the commands and links affected by
changes, and report what verification actually ran.
