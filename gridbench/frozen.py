"""Prepare a frozen JavaScript cohort in one ordered generation stage."""

from pathlib import Path
from tempfile import TemporaryDirectory

from recallbench.workflow import Context, digest, read_json
from recallbench.workflow_groups import freeze_groups

from . import workflow


def prepare(ctx, *, instances, groups, node="node"):
    # A failed render or changed grouping must leave every published input intact.
    with TemporaryDirectory(dir=ctx.output_dir) as tmp:
        staging = Context(ctx.config, Path(tmp))
        build(staging, instances, groups, node)
        membership = ctx.output_dir / "groups.json"
        if membership.exists() and read_json(membership) != staging.input("groups"):
            raise ValueError(
                "Frozen groups differ. Use a new generation directory for a new revision."
            )
        for path in staging.workspace.iterdir():
            path.replace(ctx.output_dir / path.name)


def build(ctx, instances, groups, node):
    workflow.render_instances(ctx, instances=instances, node=node)
    workflow.analyze(ctx)
    ctx.output(
        "stage-analyze",
        {
            "implementation": "gridbench.workflow:analyze",
            "config_sha256": digest(ctx.config.read_bytes()),
            "implementation_sha256": digest(Path(workflow.__file__).read_bytes()),
            "metrics_sha256": digest((ctx.workspace / "metrics.json").read_bytes()),
            "samples_sha256": digest(
                (ctx.workspace / "samples.lock.json").read_bytes()
            ),
        },
    )
    freeze_groups(ctx, **groups)
