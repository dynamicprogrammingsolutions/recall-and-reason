"""Resolve an offline comparison and dispatch its experiment-owned report stage."""

import os
from pathlib import Path

from .workflow import digest, read_json
from .workflow_plan import inspect_plan
from .workflow_report import (
    ComparisonReportContext,
    ModelReportContext,
    model_destination,
    publish_report,
    report_inputs,
)
from .workflow_results import check_overlap
from .workflow_runtime import SCORE_FIELDS


def distinct_attempts(rows):
    indexed = {}
    for row in rows:
        key = row["id"]
        if key in indexed and any(
            indexed[key].get(f) != row.get(f) for f in SCORE_FIELDS
        ):
            raise ValueError(f"Conflicting selected observation: {key}")
        indexed[key] = row
    return list(indexed.values())


def build_comparison(plan, comparison, *, profile=None, output=None, results_dir=None):
    comparison = Path(comparison).resolve()
    definition = read_json(comparison)
    resolved = inspect_plan(
        Path(plan).resolve(),
        comparison_path=comparison,
        results_dir=results_dir,
        include_comparison_rows=True,
        saved_points_only=True,
        evaluation_ids=list(definition.get("runs", {})),
    )
    selection = resolved["comparison"]
    has_point_results = any(
        resolved["evaluations"][key]["point_results"] for key in selection["runs"]
    )
    inference = definition.get("inference", "evaluator" if has_point_results else "off")
    if (
        inference not in ("manual", "evaluator", "off")
        or "inferred_outcomes" in definition
    ):
        raise ValueError(
            "Unknown inference policy: select evaluator point results or off"
        )
    aggregation = definition.get("overlap")
    if aggregation not in (None, "pool-attempts"):
        raise ValueError(f"Unknown overlap aggregation: {aggregation}")
    if profile is None and "profile" in definition:
        profile = comparison.parent / definition["profile"]
    profile, samples, groups, sources = report_inputs(resolved, profile, "summary")
    samples = {k: samples[k] for k in selection["sample_ids"]}
    if not samples or not selection["runs"]:
        raise ValueError(
            "Select at least one frozen prompt and evaluation for the comparison"
        )
    sources["comparison"] = comparison
    destination = (
        (Path(output).resolve() / "comparisons" / definition["id"])
        if output
        else comparison.parent / "report"
    )
    models = {}
    records = {}
    missing = []
    for key, runs in selection["runs"].items():
        entry = resolved["evaluations"][key]
        evidence = selection["observations"][key]
        attempts = distinct_attempts(evidence["all_attempts"])
        active = distinct_attempts(evidence["active_scores"])
        check_overlap(key, active, pool=aggregation == "pool-attempts")
        local = {
            "evaluation": Path(entry["config"]),
            "crystal": Path(entry["runtime"]["crystal"]),
        }
        if entry.get("point_results_path"):
            local["point_results"] = Path(entry["point_results_path"])
        directory = Path(entry["results_dir"])
        for name in ("scores", "conditions"):
            path = directory / f"{name}.json"
            if path.exists():
                local[name] = path
            else:
                missing.append(path)
        standalone = model_destination(resolved, key) / "report.md"
        if output and (Path(output) / key / "report.md").is_file():
            standalone = (Path(output) / key / "report.md").resolve()
        if standalone.is_file() and "sample_group" not in resolved["experiment"]:
            local["standalone"] = standalone
        elif standalone.is_file() and "runs" not in definition:
            metadata = standalone.with_name("report-inputs.json")
            saved = read_json(metadata) if metadata.is_file() else {}
            if (
                saved.get("sample_ids") == list(samples)
                and saved.get("evaluation") == key
                and saved.get("attempt_ids") == [r["id"] for r in attempts]
            ):
                local["standalone"] = standalone
        for index, run in enumerate(runs):
            for name in ("scores", "manifest", "provenance"):
                if name in run:
                    local[f"run-{index}-{name}"] = Path(run[name])
        sources.update({f"{key}/{name}": path for name, path in local.items()})
        models[key] = ModelReportContext(
            profile,
            destination,
            destination,
            samples,
            groups,
            local,
            entry,
            active,
            attempts,
        )
        records[key] = {
            "measurement_revision": entry["measurement_revision"],
            "condition_revisions": sorted({r["condition_revision"] for r in attempts}),
            "runs": [r["id"] for r in runs],
            "active_score_ids": [r["id"] for r in active],
            "attempt_ids": [r["id"] for r in attempts],
        }
    if any(
        path.is_relative_to(destination)
        for path in [*sources.values(), *(Path(k) for k in resolved["files"])]
    ):
        raise ValueError(
            f"Comparison destination contains a source input: {destination}"
        )
    hashes = {
        os.path.relpath(path, destination): resolved["files"].get(str(path))
        or digest(path.read_bytes())
        for path in sources.values()
    }
    context = ComparisonReportContext(
        profile, destination, destination, samples, groups, sources, definition, models
    )
    publish_report(
        context,
        hashes,
        {
            "comparison": definition["id"],
            "sample_ids": list(samples),
            "models": records,
            "inference": inference,
            **(
                {
                    "point_results": {
                        k: {
                            i: v
                            for i, v in m.evaluation["point_results"].items()
                            if i in samples
                        }
                        for k, m in models.items()
                    }
                }
                if has_point_results
                else {}
            ),
            "overlap": aggregation,
        },
        missing,
    )
    return destination / "report.md"
