"""Freeze ordered cohort groups and summarize their saved coverage."""

from itertools import pairwise
from math import isfinite

from .workflow import Context, digest
from .workflow_runtime import frozen_index


def validate_groups(frozen, samples, samples_sha256):
    if frozen.get("version") != 1 or frozen.get("samples_sha256") != samples_sha256:
        raise ValueError("Groups do not match the frozen sample manifest")
    dimensions = set()
    for dimension in frozen["dimensions"]:
        key = dimension["id"]
        if not key or key in dimensions or not dimension["groups"]:
            raise ValueError(f"Invalid or duplicate grouping dimension: {key}")
        dimensions.add(key)
        seen = set()
        for group in dimension["groups"]:
            ids = group["sample_ids"]
            if not group["id"] or group["id"] in seen:
                raise ValueError(f"Invalid or duplicate group: {key}/{group['id']}")
            if len(set(ids)) != len(ids) or set(ids) - samples.keys():
                raise ValueError(f"Invalid membership: {key}/{group['id']}")
            seen.add(group["id"])
    return frozen


def freeze_groups(ctx: Context, *, revision: str, dimensions: list[dict]):
    samples = frozen_index(ctx.input("samples.lock"))
    analysis = None
    metrics = {}
    if any("metric" in dimension for dimension in dimensions):
        rows = ctx.input("metrics")
        metrics = {row["id"]: row for row in rows}
        if (
            len(rows) != len(metrics)
            or metrics.keys() != samples.keys()
            or any(
                row["prompt_sha256"] != samples[key]["prompt_sha256"]
                for key, row in metrics.items()
            )
        ):
            raise ValueError("Grouping metrics do not match the frozen prompts")
        analyzer = ctx.input("stage-analyze")
        analysis = {
            "metrics_sha256": digest((ctx.workspace / "metrics.json").read_bytes()),
            "implementation": analyzer["implementation"],
            "implementation_sha256": analyzer["implementation_sha256"],
        }

    resolved = []
    for dimension in dimensions:
        metric = dimension.get("metric")
        if metric is None:
            resolved.append(dimension)
            continue
        values = {key: row.get(metric) for key, row in metrics.items()}
        if any(
            type(value) not in (int, float) or not isfinite(value)
            for value in values.values()
        ):
            raise ValueError(f"Missing or nonnumeric grouping metric: {metric}")
        groups = []
        for group in dimension["groups"]:
            lower, upper = group["interval"]
            if not lower < upper or "sample_ids" in group:
                raise ValueError(f"Invalid half-open interval for {group['id']}")
            groups.append(
                {
                    **group,
                    "sample_ids": [
                        key for key, value in values.items() if lower <= value < upper
                    ],
                }
            )
        if any(
            left["interval"][1] > right["interval"][0]
            for left, right in pairwise(groups)
        ):
            raise ValueError(
                f"Intervals overlap or are out of order: {dimension['id']}"
            )
        if (
            set().union(*(set(group["sample_ids"]) for group in groups))
            != samples.keys()
        ):
            raise ValueError(
                f"Intervals do not cover the frozen cohort: {dimension['id']}"
            )
        resolved.append({**dimension, "groups": groups})

    samples_sha256 = digest((ctx.workspace / "samples.lock.json").read_bytes())
    frozen = validate_groups(
        {
            "version": 1,
            "revision": revision,
            "samples_sha256": samples_sha256,
            "analysis": analysis,
            "dimensions": resolved,
        },
        samples,
        samples_sha256,
    )
    output = ctx.workspace / "groups.json"
    if output.exists() and ctx.input("groups") != frozen:
        raise ValueError(
            "Frozen groups differ; use a new workspace for a grouping revision"
        )
    if not output.exists():
        ctx.output("groups", frozen)
    return {
        "revision": revision,
        "instances": len(samples),
        "dimensions": len(resolved),
    }


def coverage(sample_ids, scores):
    members = set(sample_ids)
    attempts = [row for row in scores if row["sample_id"] in members]
    recorded = {row["sample_id"] for row in attempts}
    return {
        "instances": len(members),
        "recorded_instances": len(recorded),
        "no_recorded_result": sorted(members - recorded),
        "observations": len(attempts),
        "correct": sum(row["correct"] is True for row in attempts),
        "incorrect": sum(row["correct"] is False for row in attempts),
        "unscored": sum(row["correct"] is None for row in attempts),
    }


def group_coverage(frozen, scores, cohort=None):
    return {
        dimension["id"]: {
            group["id"]: coverage(
                group["sample_ids"]
                if cohort is None
                else set(group["sample_ids"]).intersection(cohort),
                scores,
            )
            for group in dimension["groups"]
        }
        for dimension in frozen["dimensions"]
    }
