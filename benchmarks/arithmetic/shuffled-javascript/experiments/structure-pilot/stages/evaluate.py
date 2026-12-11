"""The pilot's run stage can classify selected prompts before submitting the rest."""

from recallbench.workflow_runtime import execute


def evaluate(ctx, *, skip=None, **execution):
    instances = {row["id"]: row for row in ctx.input("samples.lock")}
    outcomes = {
        "assume_pass": ("assumed", "pass"),
        "assume_fail": ("assumed", "fail"),
        "unclassified": ("unclassified", None),
    }
    results = {}
    for name, match in (skip or {}).items():
        if (
            name not in outcomes
            or not isinstance(match, dict)
            or not match
            or set(match) - {"difficulty", "instance_ids"}
        ):
            raise ValueError(f"Invalid pilot skip selector: {name} {match}")
        ids = match.get("instance_ids", [])
        levels = match.get("difficulty", [])
        if (
            not isinstance(ids, list)
            or not isinstance(levels, list)
            or not all(isinstance(s, str) for s in [*ids, *levels])
            or set(ids) - instances.keys()
        ):
            raise ValueError(
                f"Invalid pilot instance IDs or difficulty labels: {match}"
            )
        basis, outcome = outcomes[name]
        for key, row in instances.items():
            if key in ids or row.get("metadata", {}).get("difficulty") in levels:
                if key in results:
                    raise ValueError(f"Conflicting classifications for {key}")
                results[key] = {"sample_id": key, "basis": basis, "outcome": outcome}
    return execute(ctx, point_results=results.values(), **execution)
