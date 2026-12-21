"""Preserve the historical survey's per-model selection without assuming outcomes."""

from recallbench.workflow_runtime import execute


def evaluate(ctx, *, omit, **execution):
    points = [
        {"sample_id": sample_id, "basis": "unclassified", "outcome": None}
        for ids in omit.values()
        for sample_id in ids
    ]
    return execute(ctx, point_results=points, **execution)
