"""Build standalone model reports from durable measurements and a selected profile."""

import argparse
import json
import os
import tempfile
from dataclasses import dataclass, replace
from pathlib import Path
from urllib.parse import quote

from .workflow import Context, digest, dispatch_stage, read_json
from .workflow_plan import inspect_plan
from .workflow_results import (
    check_overlap,
    exclusive_directory,
    matching_rows,
    scored_rows,
)
from .workflow_runtime import frozen_index


@dataclass(frozen=True)
class ReportContext(Context):
    destination: Path
    samples: dict
    groups: dict
    sources: dict

    def link(self, label, name):
        path = self.sources[name]
        return (
            f"[{label}]({quote(os.path.relpath(path, self.destination), safe='/.-_')})"
        )


@dataclass(frozen=True)
class ModelReportContext(ReportContext):
    evaluation: dict
    active_scores: list
    all_attempts: list


@dataclass(frozen=True)
class ComparisonReportContext(ReportContext):
    definition: dict
    models: dict[str, ModelReportContext]


def report_inputs(resolved, profile, role):
    plan = Path(resolved["plan"]["config"])
    exp = resolved["experiment"]
    experiment_path = Path(exp["config"])
    experiment = read_json(experiment_path)
    profile = (
        Path(profile).resolve()
        if profile
        else experiment_path.parent / experiment["reports"][role]
    )
    manifest = frozen_index(read_json(Path(exp["samples"])))
    samples = {k: manifest[k] for k in exp.get("sample_ids", manifest)}
    inputs = {
        "plan": plan,
        "experiment": experiment_path,
        "samples": Path(exp["samples"]),
        "profile": profile,
    }
    groups = {}
    if "groups" in exp:
        inputs["groups"] = Path(exp["groups"]["file"])
        groups = {dim["id"]: dim for dim in exp["groups"]["dimensions"]}
    for key, path in experiment.get("analysis", {}).items():
        inputs[key] = (experiment_path.parent / path).resolve()
    return profile, samples, groups, inputs


def model_destination(resolved, key, output=None):
    if output:
        return Path(output).resolve() / key
    results = Path(resolved["evaluations"][key]["results_dir"])
    # Several plans can reuse an evaluation without overwriting its original report.
    destination = (
        results / "reports" / resolved["plan"]["id"]
        if "sample_group" in resolved["experiment"]
        else results / "report"
    )
    if any(
        other["id"] != key and other["results_dir"] == str(results)
        for other in resolved["evaluations"].values()
    ):
        destination /= key
    return destination


def build_reports(
    plan, *, evaluations=(), invocations=(), profile=None, output=None, results_dir=None
):
    plan = Path(plan).resolve()
    resolved = inspect_plan(
        plan,
        evaluation_ids=evaluations,
        results_dir=results_dir,
        discover_results=False,
        saved_points_only=True,
    )
    profile, samples, groups, inputs = report_inputs(resolved, profile, "per_model")
    paths = {}
    for key in resolved["selected_evaluations"]:
        entry = resolved["evaluations"][key]
        results = Path(entry["results_dir"])
        destination = model_destination(resolved, key, output)
        sources = {
            **inputs,
            "evaluation": Path(entry["config"]),
            "crystal": Path(entry["runtime"]["crystal"]),
        }
        if entry.get("point_results_path"):
            sources["point_results"] = Path(entry["point_results_path"])
        for name in ("scores", "conditions"):
            if (results / f"{name}.json").exists():
                sources[name] = results / f"{name}.json"
        # Never publish over an input tree, even with a custom output root.
        if any(
            path.is_relative_to(destination)
            for path in [*sources.values(), *(Path(p) for p in resolved["files"])]
        ):
            raise ValueError(
                f"Report destination contains a source input: {destination}"
            )
        # Hash the files before reading scores, and verify again before promoting
        # the report. Concurrent edits must not be attributed to an earlier read.
        source_hashes = {
            os.path.relpath(path, destination): resolved["files"].get(str(path))
            or digest(path.read_bytes())
            for path in sources.values()
        }
        raw = scored_rows(results, key, entry["measurement_revision"])
        if invocations:
            raw = [r for r in raw if r["invocation"] in invocations]
        revision = entry["measurement_revision"]
        attempts = matching_rows(raw, revision, samples, include_superseded=True)
        active = matching_rows(raw, revision, samples)
        if set(invocations) - {r["invocation"] for r in attempts}:
            raise ValueError(f"Unknown or incompatible selected invocation for {key}")
        check_overlap(key, active, pool=bool(invocations))
        context = ModelReportContext(
            profile,
            destination,
            destination,
            samples,
            groups,
            sources,
            entry,
            active,
            attempts,
        )
        publish_report(
            context,
            source_hashes,
            {
                "evaluation": key,
                **(
                    {
                        "sample_ids": list(samples),
                        "attempt_ids": [r["id"] for r in attempts],
                    }
                    if "sample_group" in resolved["experiment"]
                    else {}
                ),
                "measurement_revision": revision,
                "condition_revisions": sorted(
                    {r["condition_revision"] for r in attempts}
                ),
                "invocations": sorted({r["invocation"] for r in attempts}),
            },
            [results / "scores.json"] if "scores" not in sources else [],
        )
        paths[key] = str(destination / "report.md")
    return paths


def publish_report(context, source_hashes, selection, missing_sources):
    destination, sources = context.destination, context.sources
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        staging = Path(tmp) / "report"
        context = replace(context, workspace=staging)
        if isinstance(context, ComparisonReportContext):
            context = replace(
                context,
                models={
                    key: replace(model, workspace=staging)
                    for key, model in context.models.items()
                },
            )
        dispatch_stage(context, "report")
        if not (staging / "report.md").is_file():
            raise ValueError("The selected report stage must write report.md")
        stage_record = context.input("stage-report")
        (staging / "stage-report.json").unlink()
        context.output(
            "report-inputs",
            {
                **selection,
                "report_stage": stage_record,
                "sources_sha256": source_hashes,
            },
        )
        if any(
            digest(path.read_bytes())
            != source_hashes[os.path.relpath(path, destination)]
            for path in sources.values()
        ) or any(path.exists() for path in missing_sources):
            raise ValueError("Report inputs changed during rendering; rerun the report")
        # Replace a previously generated report bundle only after staging succeeds.
        with exclusive_directory(destination.parent):
            backup = Path(tmp) / "previous"
            if destination.exists():
                if (
                    any(destination.iterdir())
                    and not (destination / "report-inputs.json").is_file()
                ):
                    raise ValueError(f"Report output is occupied: {destination}")
                destination.rename(backup)
            try:
                staging.rename(destination)
            except OSError:
                if backup.exists():
                    backup.rename(destination)
                raise


def report_main(argv):
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Use --report ID with --stage for an ordered stage, or with a comparison file or plan default.",
    )
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument(
        "--report", metavar="ID", help="Build one named report from saved artifacts"
    )
    parser.add_argument(
        "--evaluation",
        action="append",
        default=[],
        help="Select a model condition; repeat to select several",
    )
    parser.add_argument(
        "--run",
        action="append",
        default=[],
        help="Select a saved invocation ID; repeat to combine runs",
    )
    parser.add_argument("--profile", type=Path, help="Use a different report workflow")
    parser.add_argument(
        "--output", type=Path, help="Write reports to a separate directory"
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        help="Read measurements from this alternative destination",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--stage", metavar="SELECTOR", help="generation/STAGE or evaluations/ID/STAGE"
    )
    mode.add_argument(
        "--comparison",
        type=Path,
        help="Build the summary from this comparison selection",
    )
    mode.add_argument(
        "--with-summary",
        action="store_true",
        help="Rebuild all model reports and the plan’s default comparison",
    )
    args = parser.parse_args(argv)
    if args.stage is not None and args.report is None:
        parser.error("--stage requires --report ID")
    if args.report is not None:
        from .workflow_named_reports import build_named_report

        if args.evaluation or args.run or args.profile or args.with_summary:
            parser.error(
                "Use --stage or --comparison to select the owner of a named report"
            )
        result = build_named_report(
            args.plan,
            args.report,
            selector=args.stage,
            comparison_path=args.comparison,
            output=args.output,
            results_dir=args.results_dir,
        )
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    if args.comparison or args.with_summary:
        from .workflow_comparison import build_comparison

        if args.evaluation or args.run:
            parser.error("The comparison file selects evaluations and invocations")
        if args.with_summary and args.profile:
            parser.error(
                "Use --comparison with --profile to override the summary profile"
            )
        reference = args.comparison
        if args.with_summary:
            configured = read_json(args.plan).get("comparison")
            if not configured:
                parser.error("The plan needs a default comparison for --with-summary")
            reference = args.plan.parent / configured
        reports = {}
        if args.with_summary:
            reports["evaluations"] = build_reports(
                args.plan, output=args.output, results_dir=args.results_dir
            )
        summary = build_comparison(
            args.plan,
            reference,
            profile=args.profile,
            output=args.output,
            results_dir=args.results_dir,
        )
        reports["summary"] = str(summary)
        print(json.dumps(reports, indent=2))
        return
    print(
        json.dumps(
            build_reports(
                args.plan,
                evaluations=args.evaluation,
                invocations=args.run,
                profile=args.profile,
                output=args.output,
                results_dir=args.results_dir,
            ),
            indent=2,
        )
    )
