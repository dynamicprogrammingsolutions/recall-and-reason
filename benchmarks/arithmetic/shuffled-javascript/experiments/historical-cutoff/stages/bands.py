"""Expand a reviewed group assignment into point results for the selected cohort."""

from recallbench.workflow import read_json
from recallbench.workflow_runtime import execute


def evaluate(ctx, *, dimension, skip, **execution):
    plan = read_json(ctx.config)
    if "sample_group" not in plan:
        raise ValueError("Band selection requires a plan with a frozen sample group")
    experiment = ctx.path(plan["experiment"])
    groups = read_json(experiment.parent / read_json(experiment)["inputs"]["groups"])
    dimensions = {d["id"]: d for d in groups["dimensions"]}
    if dimension not in dimensions:
        raise ValueError(f"Unknown grouping dimension: {dimension}")
    members = {g["id"]: g["sample_ids"] for g in dimensions[dimension]["groups"]}
    cohort = {sample["id"] for sample in ctx.input("samples.lock")}
    outcomes = {
        "assume_fail": ("assumed", "fail"),
        "unclassified": ("unclassified", None),
    }
    points = {}
    for decision, names in skip.items():
        if (
            decision not in outcomes
            or not isinstance(names, list)
            or not all(isinstance(n, str) and n in members for n in names)
        ):
            raise ValueError(f"Invalid band decision: {decision} {names}")
        basis, outcome = outcomes[decision]
        for name in names:
            for key in members[name]:
                if key not in cohort:
                    continue
                if key in points and points[key]["basis"] != basis:
                    raise ValueError(f"Conflicting band decisions for {key}")
                points[key] = {"sample_id": key, "basis": basis, "outcome": outcome}
    return execute(ctx, point_results=points.values(), **execution)
