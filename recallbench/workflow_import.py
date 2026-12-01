"""Collect scored run exports in a local workspace for offline analysis."""

from __future__ import annotations

from pathlib import Path

from .runner import json_write
from .workflow import Context, read_json
from .workflow_runtime import checked_scores, frozen_index

IMPORTS_FILE = "imported-runs.json"


def read_imports(workspace: Path) -> dict:
    path = workspace / IMPORTS_FILE
    if not path.exists():
        return {}
    manifest = read_json(path)
    if manifest.get("version") != 1:
        raise ValueError(f"Unsupported run import format: {path}")
    return manifest["sources"]


def source_export(workspace: Path) -> dict:
    samples = frozen_index(read_json(workspace / "samples.lock.json"))
    scores = checked_scores(read_json(workspace / "scores.json"), samples)
    used = {row["sample_id"] for row in scores}
    return {
        "samples": [row for key, row in samples.items() if key in used],
        "scores": scores,
    }


def combine(sources: dict) -> tuple[dict, list]:
    samples, identities, scores = {}, {}, []
    for source_id, export in sources.items():
        if not source_id or "/" in source_id:
            raise ValueError(f"Invalid source run name: {source_id}")
        source_samples = frozen_index(export["samples"])
        sample_ids = {}
        for source_key, sample in source_samples.items():
            identity = (sample.get("presentation"), sample["prompt_sha256"])
            sample_id = identities.setdefault(identity, source_key)
            if sample_id in samples and identity != (
                samples[sample_id].get("presentation"),
                samples[sample_id]["prompt_sha256"],
            ):
                sample_id = identities[identity] = f"{source_id}/{source_key}"
                if sample_id in samples:
                    raise ValueError(f"Sample identity collision: {sample_id}")
            previous = samples.setdefault(sample_id, {**sample, "id": sample_id})
            if previous["answer"] != sample["answer"]:
                raise ValueError(f"Conflicting frozen answer for {sample_id}")
            sample_ids[source_key] = sample_id
        for row in checked_scores(export["scores"], source_samples):
            scores.append(
                {
                    **row,
                    "id": f"{source_id}/{row['id']}",
                    "sample_id": sample_ids[row["sample_id"]],
                    "source_run": source_id,
                    "source_sample_id": row["sample_id"],
                    "source_score_id": row["id"],
                }
            )
    checked_scores(scores, samples)
    return samples, scores


def read_scored_run(
    workspace: Path, *, scores_required: bool = True
) -> tuple[dict, list]:
    imports = read_imports(workspace)
    if imports:
        return combine(imports)
    samples = frozen_index(read_json(workspace / "samples.lock.json"))
    scores_path = workspace / "scores.json"
    scores = (
        checked_scores(read_json(scores_path), samples)
        if scores_required or scores_path.exists()
        else []
    )
    return samples, scores


def merge_snapshot(current: dict, incoming: dict, source_id: str) -> dict:
    previous = {
        key: {row["id"]: row for row in current[key]} for key in ("samples", "scores")
    }
    for key, existing in previous.items():
        for row in incoming[key]:
            if existing.setdefault(row["id"], row) != row:
                raise ValueError(f"Imported {key} changed for {source_id}/{row['id']}")
    return {**incoming, **{key: list(rows.values()) for key, rows in previous.items()}}


def collect(
    ctx: Context, *, sources: dict[str, str] | None = None, from_runs: list[str] = ()
):
    import fcntl

    configured = [(name, ctx.path(path)) for name, path in (sources or {}).items()]
    paths = [Path(value).resolve() for value in from_runs]
    configured.extend((path.name, path) for path in paths)
    if not configured:
        raise ValueError("Specify at least one scored source run")
    if any(not name or "/" in name for name, _ in configured):
        raise ValueError("Source names must be nonempty and may not contain a slash")
    if any(path == ctx.workspace for _, path in configured):
        raise ValueError("Choose a destination workspace distinct from the source runs")
    if (ctx.workspace / "samples.lock.json").exists() and not (
        ctx.workspace / IMPORTS_FILE
    ).exists():
        raise ValueError("Choose a fresh workspace for the combined report")
    with (ctx.workspace / ".import.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        imports = read_imports(ctx.workspace)
        for name, path in configured:
            incoming = read_imports(path) or {name: source_export(path)}
            for source_id, export in incoming.items():
                if any(
                    other != source_id and snapshot == export
                    for other, snapshot in imports.items()
                ):
                    continue
                imports[source_id] = (
                    merge_snapshot(imports[source_id], export, source_id)
                    if source_id in imports
                    else export
                )
        samples, scores = combine(imports)
        json_write(ctx.workspace / IMPORTS_FILE, {"version": 1, "sources": imports})
    return {
        "sources": len(imports),
        "frozen_prompts": len(samples),
        "observations": len(scores),
    }
