"""Persist evaluator-produced point outcomes separately from provider attempts."""

import tempfile
from pathlib import Path

from .runner import json_write
from .workflow import Context, implementation, read_json
from .workflow_results import checked_points, score_digest
from .workflow_runtime import execute


def invoke_run(ctx, entry, **controls):
    settings = entry["execution"]
    runtime = entry["runtime"]
    arguments: dict = dict(
        crystal=runtime["crystal"],
        agent=runtime["agent"],
        model=entry["conditions"]["model"],
        effort=entry["conditions"]["effort"],
        overrides=runtime["overrides"],
        use_job_settings=False,
        repeats=settings["repeats"],
        concurrency=settings["concurrency"],
        requests_per_minute=settings["requests_per_minute"],
        timeout=settings["timeout_seconds"],
        auth_mode=settings.get("expected_auth_mode"),
        service_tier=settings.get("expected_service_tier"),
        **controls,
    )
    if "request_builder" in entry:
        arguments["request_builder"] = entry["request_builder"]
    stage = entry.get("run_stage")
    if stage is None:
        return execute(ctx, **arguments)
    function, _ = implementation(stage["use"], ctx)
    return function(ctx, **arguments, **stage.get("options", {}))


def point_provenance(entry, sample_path, plan_path, hashes):
    return {
        "evaluation": entry["id"],
        "plan_sha256": hashes[str(plan_path)],
        "samples_sha256": hashes[str(sample_path)],
        "measurement_revision": entry["measurement_revision"],
        "run_stage": entry["run_stage"],
        **(
            {"selection_sha256": entry["selection_sha256"]}
            if "selection_sha256" in entry
            else {}
        ),
        "implementation_sha256": entry["run_sha256"],
    }


def point_snapshot(entry, samples, sample_path, plan_path, hashes, *, saved_only):
    provenance = point_provenance(entry, sample_path, plan_path, hashes)
    path = (
        Path(entry["results_dir"])
        / "point-results"
        / f"{score_digest(provenance)}.json"
    )
    if path.is_file():
        document = read_json(path)
        if document.get("provenance") != provenance:
            raise ValueError(
                f"Point result provenance differs from the selected inputs: {path}"
            )
        rows = document["points"]
    elif saved_only:
        raise ValueError(
            f"Prepare evaluator point results for {entry['id']} with execute --param prepare_only=true before rebuilding this report"
        )
    else:
        # The same run stage handles preview and real execution. The preparation
        # mode ends before connecting to the provider or creating a request journal.
        with tempfile.TemporaryDirectory() as tmp:
            ctx = Context(plan_path, Path(tmp))
            ctx.output("samples.lock", list(samples.values()))
            ctx.output("selection", list(samples))
            rows = invoke_run(ctx, entry, prepare_only=True)["point_results"]
    points = checked_points(rows, samples)
    return {
        "point_results": points,
        "point_results_path": str(path),
        "point_provenance": provenance,
    }


def save_points(entry):
    if not entry.get("run_stage"):
        return
    path = Path(entry["point_results_path"])
    document = {
        "provenance": entry["point_provenance"],
        "points": list(entry["point_results"].values()),
    }
    if path.exists():
        if read_json(path) != document:
            raise ValueError(f"Conflicting evaluator point results: {path}")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        json_write(path, document)
