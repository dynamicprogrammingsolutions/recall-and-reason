"""Build standalone model reports from durable measurements and a selected profile."""

import argparse
import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from .workflow import Context, digest, dispatch_stage, read_json
from .workflow_plan import inspect_plan
from .workflow_results import exclusive_directory, matching_rows, read_scores
from .workflow_runtime import frozen_index


@dataclass(frozen=True)
class ModelReportContext(Context):
    destination: Path
    evaluation: dict
    samples: dict
    groups: dict
    active_scores: list
    all_attempts: list
    sources: dict

    def link(self, label, name):
        path = self.sources[name]
        return (
            f"[{label}]({quote(os.path.relpath(path, self.destination), safe='/.-_')})"
        )


def build_reports(
    plan, *, evaluations=(), invocations=(), profile=None, output=None, results_dir=None
):
    plan = Path(plan).resolve()
    resolved = inspect_plan(
        plan,
        evaluation_ids=evaluations,
        results_dir=results_dir,
        discover_results=False,
    )
    exp = resolved["experiment"]
    experiment_path = Path(exp["config"])
    experiment = read_json(experiment_path)
    profile = (
        Path(profile).resolve()
        if profile
        else experiment_path.parent / experiment["reports"]["per_model"]
    )
    samples = frozen_index(read_json(Path(exp["samples"])))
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
    paths = {}
    for key in resolved["selected_evaluations"]:
        entry = resolved["evaluations"][key]
        results = Path(entry["results_dir"])
        destination = Path(output).resolve() / key if output else results / "report"
        if not output and any(
            other["id"] != key and other["results_dir"] == str(results)
            for other in resolved["evaluations"].values()
        ):
            destination = results / "report" / key
        sources = {
            **inputs,
            "evaluation": Path(entry["config"]),
            "crystal": Path(entry["runtime"]["crystal"]),
        }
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
        raw = read_scores(results)
        if invocations:
            raw = [r for r in raw if r["invocation"] in invocations]
        revision = entry["condition_revision"]
        attempts = matching_rows(raw, revision, samples, include_superseded=True)
        active = matching_rows(raw, revision, samples)
        if set(invocations) - {r["invocation"] for r in attempts}:
            raise ValueError(f"Unknown or incompatible selected invocation for {key}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
            staging = Path(tmp) / "report"
            context = ModelReportContext(
                profile,
                staging,
                destination,
                entry,
                samples,
                groups,
                active,
                attempts,
                sources,
            )
            dispatch_stage(context, "report")
            if not (staging / "report.md").is_file():
                raise ValueError("The selected report stage must write report.md")
            stage_record = context.input("stage-report")
            (staging / "stage-report.json").unlink()
            context.output(
                "report-inputs",
                {
                    "evaluation": key,
                    "condition_revision": revision,
                    "report_stage": stage_record,
                    "invocations": sorted({r["invocation"] for r in attempts}),
                    "sources_sha256": source_hashes,
                },
            )
            if any(
                digest(path.read_bytes())
                != source_hashes[os.path.relpath(path, destination)]
                for path in sources.values()
            ) or ("scores" not in sources and (results / "scores.json").exists()):
                raise ValueError(
                    "Report inputs changed during rendering; rerun the report"
                )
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
        paths[key] = str(destination / "report.md")
    return paths


def report_main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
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
        "--output", type=Path, help="Write each model report under this directory"
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        help="Read measurements from this alternative destination",
    )
    args = parser.parse_args(argv)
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
